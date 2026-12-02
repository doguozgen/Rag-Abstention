"""Soruyu görmeyen (çift kör) doğrulayıcı (2026-11-17). Yalnızca ekleme yapar; mevcut hiçbir dosyayı değiştirmez.

Gerekçe: SORUYU ve KANITI birlikte gören her denetleyici, ikisi arasında bir bağ kurmaya çalışır.
Hakem model 27 yakın ıskalama sorusundan 10-19'unu onayladı; terim hizalama adımı (exp_align.py, arşivde)
"kesinlik" -> "Model A" eşleşmesini kabul etti.

Bu kapının kuralı: HİÇBİR DOĞRULAMA ÇAĞRISI İKİ TARAFI BİRDEN GÖRMEZ.

  kanıt tarafı (kullanıcının sorusunu hiç görmez)
      ters sorular: model yalnızca kaynak cümleyi, belgenin başlığını ve yanıt metnini görür;
      bu cümlenin bu yanıtla cevapladığı soruları yazar.
  soru tarafı (hiçbir belgeyi görmez)
      yeniden yazımlar: model yalnızca talebi görür; her koşulu koruyarak aynı şeyi farklı
      kelimelerle soran başka sorular yazar.
  karşılaştırma (yalnızca kod)
      talebin her içerik kelimesi, kanıt tarafının söz dağarcığında (kaynak cümle + başlık +
      ters sorular) bulunmalıdır; ya talebin kendisinde ya da yeniden yazımlarından birinde.
      Aksi hâlde parça reddedilir ve karşılanamayan ifadeler gösterilir.

Yönlendirici bir soru kanıt tarafına sızamaz; bu yüzden o çağrı tuzağa çekilemez.

DONDURULMUŞ YÖNTEM (yalnızca geliştirme verisinde ayarlandıktan sonra): kaynak kapısı + talep
sadakati + kanıt tarafında kör denetim, 4 ters soru. Soru tarafındaki yeniden yazım bir ablasyon
olarak tutulur, çünkü geliştirme verisinde yardımcı olmadı (dev60'ta +1 vaka, hard-test'te bir
tuzak sızdı); 8 ters soru da yardımcı olmadı (hard-dev'de bir tuzak sızdı).

Kullanım:  python exp_blind.py dev60 | hard-dev | hard-test | fresh  [-v]
Geliştirme verisi: dev60, hard-dev, hard-test (hard-test daha önce okunmuştu; bkz. fresh_cases.py).
Ayrılmış veri: fresh. Yöntem dondurulduktan sonra bir kez çalıştırılır.
Model: PLACEBO_MODEL (Ollama adı) ya da OPENROUTER_API_KEY tanımlıyken "or:<openrouter model kimliği>".
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

import exp_placebo as E
from extractive_answering import build_sentences, compose, decision as citation_decision, normalize
from fresh_cases import FRESH_CASES, FRESH_DOCUMENTS, RUBRIC_FRESH

FIDELITY_MIN = 0.3
N_INVERSE = int(__import__("os").getenv("BLIND_N", "4"))
N_REWRITE = 4
FROZEN_ARM = "blind inverse gate"   # kaynak kapısı + sadakat + kanıt tarafında kör denetim
ALL_DOCS = {**E.DOCS, **FRESH_DOCUMENTS}
E.RUBRIC_ALL.update(RUBRIC_FRESH)

# ------------------------------------------------------------------ isteğe bağlı uzak servisler (yalnızca iletim)
# "or:<kimlik>" OpenRouter (anahtar OPENROUTER_KEY_ENV ortam değişkeninden, varsayılan OPENROUTER_API_KEY);
# "nv:<kimlik>" NVIDIA API kataloğu (anahtar NVIDIA_API_KEY'den). Aynı istemler, sıcaklık 0.
_HOSTS = {"or:": ("https://openrouter.ai/api/v1/chat/completions", os.getenv("OPENROUTER_KEY_ENV", "OPENROUTER_API_KEY")),
          "nv:": ("https://integrate.api.nvidia.com/v1/chat/completions", "NVIDIA_API_KEY")}
if E.MODEL.startswith("oc:"):
    # "oc:<kimlik>": OpenCode Zen ücretsiz modelleri. OpenCode belgelerine göre ücretsiz sohbet modelleri
    # OpenCode'un kendisi üzerinden kullanılmalıdır; bu yüzden her çağrı boş bir klasörde OpenCode CLI (`opencode run`)
    # ile, sistem ve kullanıcı metni tek mesaj olarak gönderilir. Bu yolda sıcaklık ayarı yoktur.
    # Herhangi bir çağrı sıfırdan büyük ücret bildirirse kesin durdur: burada yalnızca ücretsiz modellere izin verilir.
    import subprocess
    import tempfile
    _OC_CLI = os.getenv("OPENCODE_CLI", os.path.expandvars(r"%LOCALAPPDATA%\Programs\ai.opencode.desktop\resources\opencode-cli.exe"))
    _OC_DIR = tempfile.mkdtemp(prefix="oc_empty_")

    def _opencode(model: str, system: str, prompt: str, as_json: bool = True) -> str:
        message = f"{system}\nAraç (tool) kullanma, dosya okuma; yalnızca istenen çıktıyı yaz.\n\n{prompt}"
        err = ""
        for attempt in range(4):
            try:
                proc = subprocess.run([_OC_CLI, "run", "-m", "opencode/" + model[3:], "--archived", "--format", "json", message],
                                      cwd=_OC_DIR, capture_output=True, text=True, encoding="utf-8", timeout=600)
                texts, cost = [], 0.0
                for line in proc.stdout.splitlines():
                    try:
                        ev = json.loads(line)
                    except ValueError:
                        continue
                    part = ev.get("part", {})
                    if ev.get("type") == "text" and part.get("text"):
                        texts.append(part["text"])
                    if ev.get("type") == "step_finish":
                        cost += float(part.get("cost") or 0)
                    if ev.get("type") == "error":
                        err = json.dumps(ev, ensure_ascii=False)[:200]
                if cost > 0:
                    raise SystemExit(f"opencode: model {model} reported cost {cost}; stopping (free models only)")
                content = "".join(texts).strip()
                if content:
                    if content.startswith("```"):
                        content = content.strip("`").removeprefix("json").strip()
                    return content
                err = err or (proc.stderr or "empty output")[-200:]
            except subprocess.TimeoutExpired:
                err = "timeout"
            time.sleep(5 * (attempt + 1))
        raise RuntimeError("opencode: " + err)
    E.ollama_chat = _opencode

if E.MODEL[:3] in _HOSTS:
    def _openrouter(model: str, system: str, prompt: str, as_json: bool = True) -> str:
        url, key_env = _HOSTS[model[:3]]
        body = {"model": model[3:], "temperature": 0, "max_tokens": 2000,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
        if as_json and model.startswith("or:"):
            body["response_format"] = {"type": "json_object"}
        req = urllib.request.Request(
            url, data=json.dumps(body).encode("utf-8"),
            headers={"Authorization": "Bearer " + os.environ[key_env], "Content-Type": "application/json",
                     "User-Agent": "rag-abstention-lab"})
        for attempt in range(6):
            try:
                with urllib.request.urlopen(req, timeout=300) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                if "choices" in data and data["choices"][0]["message"].get("content"):
                    content = data["choices"][0]["message"]["content"].strip()
                    if content.startswith("```"):   # kod bloğu içine alınmış JSON
                        content = content.strip("`").removeprefix("json").strip()
                    return content
                err = json.dumps(data, ensure_ascii=False)[:200]
            except urllib.error.HTTPError as exc:
                err = f"HTTP {exc.code}"
                if exc.code not in (408, 429, 500, 502, 503):
                    raise RuntimeError(err + " " + exc.read().decode("utf-8", "replace")[:200])
            except Exception as exc:  # zaman aşımları, bağlantı kopmaları
                err = str(exc)[:200]
            time.sleep((15 if "429" in err else 4) * (attempt + 1))
        raise RuntimeError(("openrouter: " if model.startswith("or:") else "nvidia: ") + err)
    E.ollama_chat = _openrouter

# ------------------------------------------------------------------ fresh seti: 12 belgenin tamamında arama
_store = None
def retrieve_all(question: str, top_k: int = 3) -> list[dict]:
    global _store
    import numpy as np
    from sentence_transformers import SentenceTransformer
    if _store is None:
        emb = SentenceTransformer("intfloat/multilingual-e5-small")
        items = [{"source": s, "chunk_index": i, "text": seg}
                 for s, t in ALL_DOCS.items() for i, seg in enumerate(E.chunk_text(t, max_words=160, overlap_words=25))]
        vecs = emb.encode(["passage: " + c["text"] for c in items], normalize_embeddings=True, show_progress_bar=False)
        _store = (emb, items, vecs)
    emb, items, vecs = _store
    q = emb.encode(["query: " + question], normalize_embeddings=True, show_progress_bar=False)[0]
    sims = vecs @ q
    return [{"text": items[i]["text"], "source": items[i]["source"], "chunk_index": items[i]["chunk_index"],
             "score": round(float(sims[i]), 5)} for i in np.argsort(-sims)[:top_k]]

def load_set(name: str) -> list[dict]:
    if name != "fresh":
        return E.load_set(name)
    cases = []
    for c in FRESH_CASES:
        key = f"evidence|{c['id']}"
        if key not in E.RUNS:
            E.RUNS[key] = retrieve_all(c["question"])
        evidence = E.RUNS[key]
        gate = E.call(f"gate|{c['id']}", E.run_gate, c["question"], evidence)
        E.call(f"self|{c['id']}", E.run_self, c["question"], evidence)
        E.call(f"judge|{c['id']}", E.run_judge, c["question"], evidence)
        cases.append({"id": c["id"], "question": c["question"], "expected": c["expected"],
                      "evidence": evidence, "parts": gate.get("parts", []), "gate_error": "error" in gate})
    return cases

# ------------------------------------------------------------------ iki kör çağrı
def run_inverse(heading: str, sentence: str, answer: str) -> dict:
    """Kanıt tarafı. İstemde kullanıcının sorusundan hiçbir iz yoktur."""
    parsed = E.chat_json(
        "Sen bir sınav sorusu yazarısın. Yalnızca verilen cümleye dayanırsın. Geçerli JSON döndür.",
        "Bir belgenin BAŞLIĞI, o belgeden bir CÜMLE ve cümleden seçilmiş bir CEVAP veriliyor.\n"
        f"Bu cümlenin yanıtladığı ve cevabı tam olarak CEVAP olan {N_INVERSE} soru yaz.\n"
        "- Her soru, cümlenin CEVAP hakkında söylediği her koşulu açıkça içersin: kim ya da ne için, hangi gün ya da dönem, "
        "en az mı en fazla mı, hangi birim.\n"
        "- Soruları birbirinden farklı kelimelerle kur: eş anlamlılar kullan ve cevabın NE olduğunu adlandır "
        "(ücret, fiyat, süre, saat, tarih, sayı, oran, yer gibi).\n"
        "- Cümlede söylenmeyen hiçbir bilgi, kişi, nesne ya da koşul ekleme.\n"
        'JSON: {"questions":["...","..."]}\n\n'
        f"BAŞLIK: {heading}\nCÜMLE: {sentence}\nCEVAP: {answer}")
    qs = parsed.get("questions", [])
    return {"questions": [str(q).strip() for q in qs if str(q).strip()][:N_INVERSE + 2] if isinstance(qs, list) else []}

def run_rewrite(need: str) -> dict:
    """Soru tarafı. İstemde hiçbir belge metni yoktur."""
    parsed = E.chat_json(
        "Sen bir Türkçe dil uzmanısın. Geçerli JSON döndür.",
        f"Bir SORU veriliyor. Aynı şeyi soran {N_REWRITE} farklı soru yaz.\n"
        "- Kalıbı ve genel kelimeleri değiştir: eş anlamlılar kullan, sorulan şeyin NE olduğunu başka adla söyle "
        "(ücret/fiyat/bedel, süre/zaman, sayı/adet, en fazla/en çok/azami, en az/asgari gibi), fiili değiştir.\n"
        "- Sorudaki her koşulu AYNEN koru: kişi grubu, nesne, yer, gün ya da dönem, yıl, sayı, harf, birim, "
        "en az / en fazla ayrımı ve olayın türü (başlama, bitme, açılma, kapanma gibi). Hiçbirini çıkarma, "
        "genelleştirme ya da başka bir şeyle değiştirme.\n"
        'JSON: {"questions":["...","..."]}\n\n'
        f"SORU: {need}")
    qs = parsed.get("questions", [])
    return {"questions": [str(q).strip() for q in qs if str(q).strip()][:N_REWRITE + 2] if isinstance(qs, list) else []}

# ------------------------------------------------------------------ yalnızca kodla karşılaştırma
STOP = set("ve veya ile icin bir bu su de da mi mu midir mudur nedir ne kac kactir kadar kadardir hangi hem en var "
           "vardir yok olan olarak gibi her daha ise ya kim kimin nasil nerede nereden zaman gore "
           "tarafindan arasinda arasindadir ait ilgili gereken gerekir olmalidir olmali olabilir olur".split())
KEEP_SHORT = {"az", "cok", "ilk", "son", "gec", "tl", "ay", "gun", "yil", "gb", "km",
              "tek", "cift", "iki", "uc", "bes", "on", "sut", "su", "is", "ic", "dis", "ev"}
SUFFIX = {"", "dir", "tir", "dur", "tur", "i", "u", "a", "e", "in", "un", "da", "de", "lik", "lar", "ler",
          "yi", "si", "lari", "leri", "ta", "te", "nin", "nun", "ya", "ye"}
PRIVATIVE = ("siz", "suz")   # normalize() sonrasında -sız/-siz/-suz/-süz: kablosuz ile kablolu ayrılır

def content_tokens(word: str, capitals: set[str]) -> list[str]:
    out = []
    for t in normalize(word).split():
        if (t in STOP and t not in KEEP_SHORT) or t.startswith("kac"):   # kaç, kaçını, kaçta: soru kelimeleri
            continue
        if any(ch.isdigit() for ch in t) or len(t) >= 4 or t in KEEP_SHORT or (len(t) == 1 and t in capitals):
            out.append(t)
    return out

SOFT = {"b": "p", "d": "t", "g": "k"}
def _stem(t: str) -> str:
    return t[:3] + SOFT.get(t[3], t[3]) if len(t) >= 4 else t

def _privative(t: str) -> bool:
    return any(p in t[3:] for p in PRIVATIVE)

def covered(t: str, vocab: list[str]) -> bool:
    if any(ch.isdigit() for ch in t) or len(t) == 1:
        return t in vocab
    if len(t) <= 3:
        return any(s.startswith(t) and s[len(t):] in SUFFIX for s in vocab)
    # 4 harflik kök ünsüz yumuşamasına dayanır (kitap/kitabı); yokluk eki iki tarafta da aynı olmalıdır
    return any(_stem(s) == _stem(t) and _privative(s) == _privative(t) for s in vocab)

def capitals_of(text: str) -> set[str]:
    return {normalize(m) for m in re.findall(r"(?<![\wçğıöşüÇĞİÖŞÜ])[A-ZÇĞİÖŞÜ](?![a-zçğıöşüA-ZÇĞİÖŞÜ])", text)}

def leftover_phrases(need: str, vocab: list[str]) -> list[str]:
    """Talepteki kelimelerden, içerik kelimelerinin hepsi söz dağarcığında bulunmayan en uzun ardışık grupları döndürür."""
    caps = capitals_of(need)
    words = need.split()
    flags = []
    for w in words:
        toks = content_tokens(w, caps)
        flags.append(bool(toks) and not all(covered(t, vocab) for t in toks))
    phrases, i = [], 0
    while i < len(words):
        if flags[i]:
            j = i
            while j + 1 < len(words) and flags[j + 1]:
                j += 1
            start = i - 1 if i > 0 and normalize(words[i - 1]) == "en" else i
            phrases.append(" ".join(words[start:j + 1]).strip(" ?.,;:"))
            i = j + 1
        else:
            i += 1
    return phrases

def heading_of(source: str) -> str:
    return next((ln.lstrip("# ").strip() for ln in ALL_DOCS.get(source, "").splitlines() if ln.startswith("#")), "")

def audit(case: dict, j: int, execute: bool, use_inverse: bool = True, use_reword: bool = True) -> list[dict]:
    """Talepte, kaynak cümlenin tek başına karşılamadığı her ifade için bir satır döndürür."""
    part = case["parts"][j]
    cited = build_sentences(case["evidence"])[part["sentence_id"] - 1]
    sentence, heading = cited["text"], heading_of(cited["source"])
    base = normalize(f"{sentence} {heading} {cited['source'].rsplit('.', 1)[0]}").split()
    if not leftover_phrases(part["need"], base):
        return []
    vocab = list(base)
    if use_inverse:
        key = f"inverse|{case['id']}|{j}" + ("" if N_INVERSE == 4 else f"|n{N_INVERSE}")
        inv = E.call(key, run_inverse, heading, sentence, part["answer"]) if execute else E.RUNS.get(key, {})
        vocab += normalize(" ".join(inv.get("questions", []))).split()
    left = leftover_phrases(part["need"], vocab)
    via = None
    if left and use_reword:
        key = f"rewrite|{case['id']}|{j}"
        rw = E.call(key, run_rewrite, part["need"]) if execute else E.RUNS.get(key, {})
        via = next((q for q in rw.get("questions", []) if not leftover_phrases(q, vocab)), None)
    return [{"phrase": ph, "via": via, "ok": via is not None} for ph in left]

def filtered(case: dict, execute: bool = False, use_inverse: bool = True, use_reword: bool = True) -> tuple[str, str]:
    parts = []
    for j, p in enumerate(case["parts"]):
        ok = bool(p.get("valid"))
        if ok and E.fidelity(p["need"], case["question"]) < FIDELITY_MIN:
            ok = False
        if ok and not all(r["ok"] for r in audit(case, j, execute, use_inverse, use_reword)):
            ok = False
        parts.append({**p, "valid": ok, "quote": p.get("quote", "") if ok else ""})
    return citation_decision(parts), compose(parts)

def arms_for(name: str, cases: list[dict]) -> dict[str, dict]:
    arms = {}
    if name != "dev60":
        arms["self-abstaining RAG"] = {c["id"]: (E.STATUS.get(E.RUNS[f"self|{c['id']}"].get("status"), "answer"),
                                                 E.RUNS[f"self|{c['id']}"].get("answer", "")) for c in cases}
        arms["LLM judge (decisions only)"] = {
            c["id"]: (E.judge_decision(E.RUNS[f"judge|{c['id']}"].get("grade", "none"),
                                       E.RUNS[f"judge|{c['id']}"].get("score", 0.0), 0.70), None) for c in cases}
    arms["citation gate"] = {c["id"]: E.filtered(c, False, ()) for c in cases}
    arms["lexical only (no model call)"] = {c["id"]: filtered(c, False, False, False) for c in cases}
    arms[FROZEN_ARM] = {c["id"]: filtered(c, False, True, False) for c in cases}
    arms["ablation: question-side rewrite only"] = {c["id"]: filtered(c, False, False, True) for c in cases}
    arms["ablation: inverse + rewrite"] = {c["id"]: filtered(c, False, True, True) for c in cases}
    return arms

if __name__ == "__main__":
    for name in [a for a in sys.argv[1:] if a in {"dev60", "hard-dev", "hard-test", "fresh"}]:
        print(f"\n######## {name}  model={E.MODEL}", flush=True)
        cases = load_set(name)
        for c in cases:   # herhangi bir kolun ihtiyaç duyduğu bütün kör çağrıları çalıştır
            filtered(c, True, True, True)
            filtered(c, True, False, True)
        arms = arms_for(name, cases)
        results = {arm: E.summarize(cases, dec) for arm, dec in arms.items()}
        for arm, res in results.items():
            print(f"{arm:38s} {json.dumps(res, ensure_ascii=False)}")
        if "-v" in sys.argv:
            for c in cases:
                for j, p in enumerate(c["parts"]):
                    if p.get("valid"):
                        rows = audit(c, j, False)
                        inv = E.RUNS.get(f"inverse|{c['id']}|{j}" + ("" if N_INVERSE == 4 else f"|n{N_INVERSE}"), {}).get("questions", [])
                        print(f"  {c['id']} [{c['expected']}] {p['need']!r} -> {p['answer']!r} | "
                              + "; ".join(f"{r['phrase']!r}->{r['via']!r}{'' if r['ok'] else ' X'}" for r in rows)
                              + (f"   INV={inv}" if rows else ""))
        errors = [k for k, v in E.RUNS.items() if isinstance(v, dict) and "error" in v]
        print("errored calls:", errors)
        E.cache.setdefault("summary_blind", {})[name] = results
        E.cache.setdefault("decisions_blind", {})[name] = {a: {c: d for c, (d, _) in dec.items()} for a, dec in arms.items()}
        E.OUT.write_text(json.dumps(E.cache, ensure_ascii=False, indent=1), encoding="utf-8")
