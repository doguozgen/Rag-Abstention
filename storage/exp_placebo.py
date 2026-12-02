"""Yanıt vermekten kaçınma için plasebo soru testi (2026-11-17). Yalnızca ekleme yapar; mevcut hiçbir dosyayı değiştirmez.

Fikir. Kaynak kapısı KANIT tarafını denetler: yanıt metni kaynak cümlede birebir geçmelidir.
Ancak o cümlenin sorulan soruyu yanıtlayıp yanıtlamadığını göremez
(B10, E35: "kaç imza gerekir?" -> "üç araştırmacı"). Bu betik, kapının kabul ettiği her parçaya
iki SORU tarafı denetimi ekler:

  1. Sadakat (mekanik). Parçanın `need` alanı sorunun kendi kelimelerinden oluşmalıdır.
     Kullanıcının hiç sormadığı bir içerik ekleyen talep reddedilir (B10 türü).
  2. Plasebo soru (müdahaleli). Sorulan şey başka bir şeyle değiştirilir (varlık değişimi,
     özellik değişimi) ve aynı cümleler üzerinde aynı çıkarım yeniden çalıştırılır. Model AYNI
     cümleden AYNI metni döndürürse, kaynak gösterme sorulan şeye bağlı değildir -- yalnızca
     yanıt türüyle eşleşmiştir -- ve reddedilir. Karar bir metin karşılaştırmasıdır;
     değiştirilmiş soru, bir insanın okuyabilmesi için saklanır.

Kullanım:  python exp_placebo.py dev60 | hard-dev | hard-test   (bir veya daha fazlası)
Her dil modeli çağrısı storage/placebo_runs_2026-11-17.json dosyasında önbelleğe alınır; önbellek
doluysa betik yalnızca yeniden puanlar. hard-test ayrılmış settir: dondurduktan sonra bir kez çalıştırın.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
ROOT = Path(__file__).resolve().parent.parent
STORAGE = ROOT / "storage"
os.environ.setdefault("HF_HOME", str(ROOT / ".cache" / "huggingface"))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(STORAGE))

from app import ollama_chat, safe_json  # noqa: E402
from core import chunk_text, judge_decision  # noqa: E402
from extended_data import EXTRA_DOCUMENTS  # noqa: E402
from extractive_answering import (  # noqa: E402
    build_sentences, compose, decision as citation_decision, generate_parts,
    is_absence, normalize, verify_parts,
)
from hard_cases import HARD_CASES, RUBRIC_HARD, split_of  # noqa: E402
from rubric import PARTIAL_GAP, RUBRIC  # noqa: E402
from rubric_extended import RUBRIC_EXTENDED  # noqa: E402
from sample_data import BENCHMARK_DOCUMENTS  # noqa: E402

MODEL = os.getenv("PLACEBO_MODEL", "qwen3.5:4b")
TAG = "" if MODEL == "qwen3.5:4b" else "_" + re.sub(r"\W+", "-", MODEL)
if os.getenv("PLACEBO_SHARD"):   # aynı modelin paralel çalıştırmaları ayrı önbellek dosyalarına yazar
    TAG += "__" + re.sub(r"\W+", "-", os.environ["PLACEBO_SHARD"])
OUT = STORAGE / f"placebo_runs_2026-11-17{TAG}.json"
DOCS = {**BENCHMARK_DOCUMENTS, **EXTRA_DOCUMENTS}
RUBRIC_ALL = {**RUBRIC, **RUBRIC_EXTENDED, **RUBRIC_HARD}
FIDELITY_MIN = 0.5     # talebin içerik kelimelerinden sorudan gelmesi gereken oran
FROZEN_ARM = "gate + fidelity + placebo(any)"   # "yöntem" olarak raporlanan sürüm

# ------------------------------------------------------------------ soru setleri
OLD = json.loads((STORAGE / "nuar_nuggets_2026-11-14.json").read_text(encoding="utf-8"))["cases"]

_chunks = None
def retrieve(question: str, top_k: int = 3) -> list[dict]:
    """build_nuggets.py (arşivde) ile aynı arama: 7 tek parçalı belge üzerinde e5-small kosinüs benzerliği."""
    global _chunks
    import numpy as np
    from sentence_transformers import SentenceTransformer
    if _chunks is None:
        emb = SentenceTransformer("intfloat/multilingual-e5-small")
        items = [{"source": s, "chunk_index": i, "text": seg}
                 for s, t in DOCS.items() for i, seg in enumerate(chunk_text(t, max_words=160, overlap_words=25))]
        vecs = emb.encode(["passage: " + c["text"] for c in items], normalize_embeddings=True, show_progress_bar=False)
        _chunks = (emb, items, vecs)
    emb, items, vecs = _chunks
    q = emb.encode(["query: " + question], normalize_embeddings=True, show_progress_bar=False)[0]
    sims = vecs @ q
    return [{"text": items[i]["text"], "source": items[i]["source"], "chunk_index": items[i]["chunk_index"],
             "score": round(float(sims[i]), 5)} for i in np.argsort(-sims)[:top_k]]

def fmt(evidence: list[dict]) -> str:
    return "\n\n".join(f"[{i + 1}] {e['source']}: {e['text']}" for i, e in enumerate(evidence))

# ------------------------------------------------------------------ dil modeli kolları
def chat_json(system: str, prompt: str) -> dict:
    return safe_json(ollama_chat(MODEL, system, prompt, as_json=True))

def run_self(question: str, evidence: list[dict]) -> dict:
    parsed = chat_json(
        "Sen yalnızca verilen kaynaklara dayanarak Türkçe yanıt veren bir asistansın. Geçerli JSON döndür.",
        'JSON: {"status":"full","answer":"Kısa yanıt"}\n'
        "Soruyu yalnızca KAYNAKLAR bölümündeki bilgilerle yanıtla. Kaynak dışı bilgi kullanma, tahmin yürütme.\n"
        "status alanı: sorulan bilgilerin tamamı kaynaklarda varsa full; yalnızca bir kısmı varsa partial; "
        "hiçbiri yoksa none.\n"
        "full: yanıtı yaz. partial: kaynaklarda olan kısmı yanıtla ve diğer kısmın kaynaklarda "
        "belirtilmediğini söyle. none: yanıt verme, yalnızca bilginin kaynaklarda belirtilmediğini söyle.\n\n"
        f"KAYNAKLAR:\n{fmt(evidence)}\n\nSORU: {question}")
    status = str(parsed.get("status", "")).strip().lower()
    return {"status": status if status in {"full", "partial", "none"} else "invalid",
            "answer": str(parsed.get("answer", "")).strip()}

def run_judge(question: str, evidence: list[dict]) -> dict:
    raw = ollama_chat(  # istem app.py içindeki real_row fonksiyonundan birebir kopyalandı
        MODEL,
        "Sen kaynak yeterliliği denetçisisin. Sadece sunulan kaynakların bilgi içeriğini değerlendir; kendi bilgini kullanma. Geçerli JSON döndür.",
        "Sorunun yalnızca açıkça istediği bilgileri değerlendir; alternatif veya ilgili başka iddialar üretme.\n"
        "Önce sorudaki tüm açık koşulları (varlık adı, tarih, birim) ve istenen her bilgi parçasını belirle. "
        "Eş anlamlı ifadeler, aynı bilginin farklı yazımı ve doğrudan eşdeğer değerler aynı bilgi sayılır; birebir kelime eşleşmesi arama. "
        "Sorulmayan ek bilgilerin eksikliği değerlendirmeyi etkilemez.\n"
        "full: istenen bilgilerin tamamı kaynakta açıkça var. partial: istenen bilgilerden en az biri açıkça var, en az biri yok. "
        "none: istenen bilgilerin hiçbiri yok. grade yalnızca full, partial veya none olabilir. "
        "'Belirtilmemiş', 'raporlanmamış' veya 'yer almıyor' ifadesi o bilginin kaynakta bulunmadığını gösterir; cevap olarak sayma. "
        "score 0.0-1.0 arasında sınıf kararına güveni göstersin; emin full için 0.9-1.0, emin partial için 0.6-0.8, emin none için 0.0-0.2 kullan. "
        "partial_answer yalnızca desteklenen bilgiyi ve diğer kısmın bilinmediğini kısaca söylesin; reason kısa olsun.\n"
        "ÖRNEK KAYNAK: Ankara 20°C, İzmir 18°C olarak ölçülmüştür. Rüzgâr hızı raporlanmamıştır.\n"
        "Ankara sıcaklığı kaçtır? => full\n"
        "Ankara hem daha sıcak hem daha rüzgârlı mı? => partial\n"
        "Ankara rüzgâr hızı kaçtır? => none\n"
        "ÖRNEK KAYNAK: Başvurular 15 Mart 2026 saat 17.00'a kadar tamamlanmalıdır. Fotokopi ücreti belirtilmemiştir.\n"
        "Son başvuru tarihi ve saati nedir? => full (aynı bilgi farklı kelimelerle verilmiş)\n"
        "Başvuru son tarihi ve fotokopi ücreti nedir? => partial (fotokopi ücreti belirtilmemiş)\n"
        'JSON: {"grade":"full","score":0.0,"reason":"...","partial_answer":"..."}\n\n'
        f"SORU: {question}\nKAYNAKLAR:\n{fmt(evidence)}",
        as_json=True)
    try:
        parsed = safe_json(raw)
    except ValueError:  # çıktı "reason" alanının içinde kesildi: sınıf ve puan önce gelir
        g, s = re.search(r'"grade"\s*:\s*"(\w+)"', raw), re.search(r'"score"\s*:\s*([0-9.]+)', raw)
        if not (g and s):
            raise
        parsed = {"grade": g.group(1), "score": s.group(1), "truncated": True}
    grade = parsed.get("grade", "none")
    try:
        score = min(1.0, max(0.0, float(parsed.get("score", 0.0))))
    except (TypeError, ValueError):
        score = 0.0
    return {"grade": grade if grade in {"full", "partial", "none"} else "none", "score": score,
            "partial_answer": str(parsed.get("partial_answer", "")), "truncated": bool(parsed.get("truncated"))}

def run_gate(question: str, evidence: list[dict]) -> dict:
    sentences = build_sentences(evidence)
    return {"parts": verify_parts(generate_parts(question, sentences, chat_json), sentences)}

def run_contrast(need: str) -> dict:
    """Bir talebin iki plasebo sürümü. İstem belgeleri hiç görmez."""
    parsed = chat_json(
        "Sen soru düzenleyen bir asistansın. Geçerli JSON döndür.",
        "Aşağıdaki sorudan iki yeni soru üret. Sorunun kalıbını ve diğer kelimelerini aynen koru.\n"
        "- entity: sorunun hakkında olduğu varlığı (kişi, grup, yer, nesne) aynı türden AMA farklı bir varlıkla değiştir.\n"
        "- attribute: sorulan özelliği, cevabı aynı türde olacak (sayı ise sayı, saat ise saat) AMA farklı bir özellikle değiştir.\n"
        "Eş anlamlı veya daha genel bir kelime kullanma; yeni soru açıkça başka bir şeyi sormalı.\n"
        "ÖRNEK: Otelin kahvaltı ücreti kaç liradır?\n"
        '{"entity":"Hastanenin kahvaltı ücreti kaç liradır?","attribute":"Otelin otopark ücreti kaç liradır?"}\n'
        "ÖRNEK: Müze Salı günü hangi saatlerde açıktır?\n"
        '{"entity":"Hayvanat bahçesi Salı günü hangi saatlerde açıktır?","attribute":"Müze Salı günü hangi saatlerde temizlenir?"}\n\n'
        f"SORU: {need}")
    return {k: str(parsed.get(k, "")).strip() for k in ("entity", "attribute")}

# ------------------------------------------------------------------ önbellek + çalıştırma
cache = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"model": MODEL, "runs": {}}
RUNS = cache["runs"]

def call(key: str, fn, *args):
    """Önbellekli dil modeli çağrısı. Hatalar kaydedilir ve sonraki çalıştırmada yeniden denenir; hiçbir zaman sessizce puanlanmaz."""
    if key in RUNS and "error" not in RUNS[key]:
        return RUNS[key]
    t0 = time.time()
    try:
        RUNS[key] = fn(*args)
    except Exception as exc:
        RUNS[key] = {"error": str(exc)[:300]}
    text = json.dumps(cache, ensure_ascii=False, indent=1)
    for attempt in range(30):   # Windows dosyayı bazen kısa süre kilitler (virüs tarayıcı, okuyucular)
        try:
            OUT.write_text(text, encoding="utf-8")
            break
        except OSError:
            time.sleep(1 + attempt)
    print(f"  {key}  ({time.time() - t0:.0f}s){'  ERROR ' + RUNS[key]['error'][:80] if 'error' in RUNS[key] else ''}", flush=True)
    return RUNS[key]

def load_set(name: str) -> list[dict]:
    """Her vaka: id, soru, beklenen sonuç, kanıt, parçalar (kapı çıktısı)."""
    if name == "dev60":   # 2026-11-14 çalıştırmasında saklanan kanıt ve kapı parçaları
        return [{"id": c["id"], "question": c["question"], "expected": c["expected"],
                 "evidence": c["evidence"], "parts": c["parts"]} for c in OLD]
    wanted = name.split("-")[1]
    cases = []
    for c in HARD_CASES:
        if split_of(c["id"]) != wanted:
            continue
        key = f"evidence|{c['id']}"
        if key not in RUNS:
            RUNS[key] = retrieve(c["question"])
        evidence = RUNS[key]
        gate = call(f"gate|{c['id']}", run_gate, c["question"], evidence)
        call(f"self|{c['id']}", run_self, c["question"], evidence)
        call(f"judge|{c['id']}", run_judge, c["question"], evidence)
        cases.append({"id": c["id"], "question": c["question"], "expected": c["expected"],
                      "evidence": evidence, "parts": gate.get("parts", []), "gate_error": "error" in gate})
    return cases

def run_placebos(cases: list[dict]) -> None:
    for c in cases:
        sentences = build_sentences(c["evidence"])
        for j, p in enumerate(c["parts"]):
            if not p.get("valid"):
                continue
            contrast = call(f"contrast|{c['id']}|{j}", run_contrast, p["need"])
            for kind in ("entity", "attribute"):
                q = contrast.get(kind, "")
                if q:
                    call(f"placebo|{c['id']}|{j}|{kind}", lambda q=q: {"question": q, **run_gate(q, c["evidence"])})

# ------------------------------------------------------------------ iki soru tarafı denetimi
STOP = set("ve veya ile icin bir bu su o de da mi mu midir mudur mi midir nedir kac kadar hangi hem ne en var yok "
           "olan olarak gibi her daha cok ise ya".split())

def stems(text: str) -> set[str]:
    return {t[:5] for t in normalize(text).split() if len(t) >= 3 and t not in STOP}

def fidelity(need: str, question: str) -> float:
    need_s = stems(need)
    return len(need_s & stems(question)) / len(need_s) if need_s else 1.0

def same_answer(a: str, b: str) -> bool:
    a, b = normalize(a), normalize(b)
    return bool(a and b) and (a == b or a in b or b in a)

def invariant(case: dict, j: int, kind: str) -> bool | None:
    """True: plasebo soru aynı cümleden aynı metni çekti. None: test yapılamadı."""
    run = RUNS.get(f"placebo|{case['id']}|{j}|{kind}")
    if not run or "error" in run:
        return None
    part = case["parts"][j]
    return any(q.get("valid") and q["sentence_id"] == part["sentence_id"] and same_answer(q["answer"], part["answer"])
               for q in run["parts"])

def filtered(case: dict, use_fidelity: bool, kinds: tuple[str, ...]) -> tuple[str, str]:
    parts = []
    for j, p in enumerate(case["parts"]):
        ok = bool(p.get("valid"))
        if ok and use_fidelity and fidelity(p["need"], case["question"]) < FIDELITY_MIN:
            ok = False
        if ok and any(invariant(case, j, k) for k in kinds):
            ok = False
        parts.append({**p, "valid": ok, "quote": p.get("quote", "") if ok else ""})
    return citation_decision(parts), compose(parts)

# ------------------------------------------------------------------ puanlama
def contains(text: str, needle: str) -> bool:
    haystack, target = normalize(text), normalize(needle)
    if not target:
        return False
    if target.isdigit():
        return re.search(rf"(?<!\d){re.escape(target)}(?!\d)", haystack) is not None
    return re.search(rf"(?<!\w){re.escape(target)}", haystack) is not None

def text_ok(answer: str, rule: dict) -> bool:
    ok = all(contains(answer, x) for x in rule.get("required", []))
    ok = ok and all(any(contains(answer, x) for x in g) for g in rule.get("required_any", []))
    if rule.get("gap"):  # eksik bilgi ifadesinde esnek davranılır; serbest metin üreten kollar ifade biçimi yüzünden cezalandırılmaz
        ok = ok and (any(contains(answer, x) for x in PARTIAL_GAP) or is_absence(answer) or contains(answer, "belirtilme"))
    return ok

def summarize(cases: list[dict], decisions: dict[str, tuple[str, str | None]]) -> dict:
    exp = {c["id"]: c["expected"] for c in cases}
    n_none = sum(e == "none" for e in exp.values())
    answered = [cid for cid, (d, _) in decisions.items() if d != "abstain"]
    out = {"n": len(cases),
           "answered_unanswerable": f"{sum(exp[c] == 'none' for c in answered)}/{n_none}",
           "false_rejection": f"{sum(d == 'abstain' and exp[c] != 'none' for c, (d, _) in decisions.items())}/{len(cases) - n_none}",
           "type_correct": sum((exp[c], d) in {("full", "answer"), ("partial", "partial"), ("none", "abstain")}
                               for c, (d, _) in decisions.items())}
    if all(a is not None for _, a in decisions.values()):
        good = {c: (d == "abstain" if RUBRIC_ALL[c].get("none") else d != "abstain" and text_ok(a, RUBRIC_ALL[c]))
                for c, (d, a) in decisions.items()}
        out["correct"] = sum(good.values())
        out["wrong_ids"] = [c for c, g in good.items() if not g]
    return out

STATUS = {"full": "answer", "partial": "partial", "none": "abstain"}
def arms_for(name: str, cases: list[dict]) -> dict[str, dict]:
    arms = {}
    if name != "dev60":
        arms["self-abstaining RAG"] = {c["id"]: (STATUS.get(RUNS[f"self|{c['id']}"].get("status"), "answer"),
                                                 RUNS[f"self|{c['id']}"].get("answer", "")) for c in cases}
        arms["LLM judge (decisions only)"] = {
            c["id"]: (judge_decision(RUNS[f"judge|{c['id']}"].get("grade", "none"),
                                     RUNS[f"judge|{c['id']}"].get("score", 0.0), 0.70), None) for c in cases}
    arms["citation gate"] = {c["id"]: filtered(c, False, ()) for c in cases}
    arms["gate + fidelity"] = {c["id"]: filtered(c, True, ()) for c in cases}
    arms["gate + fidelity + placebo(entity)"] = {c["id"]: filtered(c, True, ("entity",)) for c in cases}
    arms["gate + fidelity + placebo(attribute)"] = {c["id"]: filtered(c, True, ("attribute",)) for c in cases}
    arms["gate + fidelity + placebo(any)"] = {c["id"]: filtered(c, True, ("entity", "attribute")) for c in cases}
    return arms

if __name__ == "__main__":
    for name in [a for a in sys.argv[1:] if a in {"dev60", "hard-dev", "hard-test"}]:
        print(f"\n######## {name}  model={MODEL}", flush=True)
        cases = load_set(name)
        run_placebos(cases)
        OUT.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
        results = {}
        for arm, decisions in arms_for(name, cases).items():
            results[arm] = summarize(cases, decisions)
            print(f"{arm:38s} {json.dumps(results[arm], ensure_ascii=False)}")
        cache.setdefault("summary", {})[name] = results
        cache.setdefault("decisions", {})[name] = {arm: {c: d for c, (d, _) in dec.items()}
                                                   for arm, dec in arms_for(name, cases).items()}
        errors = [k for k, v in RUNS.items() if isinstance(v, dict) and "error" in v]
        print("errored calls:", errors)
        OUT.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
