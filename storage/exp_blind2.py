"""Soruyu görmeyen doğrulayıcı, 2. sürüm: yalıtılmış eş anlamlı denetimi (2026-11-17). Yalnızca ekleme yapar.

1. sürüm (exp_blind.py, 53cc8d2'de donduruldu) ayrılmış veride hiçbir yakın ıskalama sorusunu
yanıtlamaz; ancak ifadesi kanıttan farklı olan bazı cevaplanabilir soruları hâlâ reddeder
("geri ödenir" / "iade edilir", "azami hız" / "hız sınırı").

2. sürüm bilgi akışı kuralını korur ve daha da az şey gören bir çağrı ekler:

  yalıtılmış eş anlamlı denetimi
      girdi: talepte karşılanamayan TEK bir ifade ve kanıt tarafından (kaynak cümle + kör ters
      sorular) alınmış numaralı bir kelime listesi. Soru yok, cümle yok, yanıt yok, belge yok.
      çıktı: ifadeyle aynı anlama gelen adayların numaraları.
  En az bir aday seçilirse ifade karşılanmış sayılır.

Görünürde soru ve yanıt olmadığı için modelin bağ kurmaya çalışacağı bir şey yoktur;
ona yalnızca bir sözlük sorusu sorulur.

1. sürümden diğer farklar: üç harfli içerik kelimeleri tutulur ("kuş", "süt") ve kesme işaretinden
sonraki ekler ayrıştırmadan önce atılır ("10'una" -> "10").

GELİŞTİRME VERİSİNDEKİ SONUÇ: yalıtılmış eş anlamlı denetimi BAŞARISIZ oldu. Tuzak kelimeleri eş
anlamlı olarak seçti ve yakın ıskalama sorularını yeniden içeri aldı (gemma3:4b fresh: 0/25 -> 20/25
yanıtlandı; qwen3.5:4b fresh: 0/25 -> 7/25). Burada olumsuz sonuç olarak tutulur ve fresh2'de
çalıştırılmaz. 2. sürüm ayrıştırıcı tek başına geliştirme verisinde hiçbir kararı değiştirmedi.
Bu yüzden betik fresh2'de yalnızca dondurulmuş 1. sürümü ve 2.
sürüm ayrıştırıcılı 1. sürümü raporlar.

Kullanım:  python exp_blind2.py dev60 | hard-dev | hard-test | fresh | fresh2  [-v]
2. sürüm için geliştirme verisi: dev60, hard-dev, hard-test, fresh.  Ayrılmış veri: fresh2.
"""
from __future__ import annotations

import json
import re
import sys

import exp_placebo as E
import exp_blind as B
from extractive_answering import build_sentences, compose, decision as citation_decision, normalize
from fresh_cases2 import FRESH2_CASES, FRESH2_DOCUMENTS, RUBRIC_FRESH2

V2_ARM = "blind inverse gate v2 (+ isolated synonyms)"
MAX_CANDIDATES = 40
E.RUBRIC_ALL.update(RUBRIC_FRESH2)
B.ALL_DOCS.update(FRESH2_DOCUMENTS)   # fresh2 için arama 17 belgenin tamamında yapılır

def load_set(name: str) -> list[dict]:
    if name != "fresh2":
        return B.load_set(name)
    cases = []
    for c in FRESH2_CASES:
        key = f"evidence|{c['id']}"
        if key not in E.RUNS:
            E.RUNS[key] = B.retrieve_all(c["question"])
        evidence = E.RUNS[key]
        gate = E.call(f"gate|{c['id']}", E.run_gate, c["question"], evidence)
        E.call(f"self|{c['id']}", E.run_self, c["question"], evidence)
        E.call(f"judge|{c['id']}", E.run_judge, c["question"], evidence)
        cases.append({"id": c["id"], "question": c["question"], "expected": c["expected"],
                      "evidence": evidence, "parts": gate.get("parts", []), "gate_error": "error" in gate})
    return cases

# ------------------------------------------------------------------ ayrıştırma (2. sürüm)
STOP2 = B.STOP | set("ile her ise ama hem kim den dan ten tan dir dur tir tur mis mus bir iki_ ben sen biz siz ona onu "
                     "var yok mi mu ne de da ki ya bu su o ve en icin gibi daha olan tum bazi".split())
KEEP2 = {"az", "tl", "ay", "gb", "km", "uc", "on", "su", "is", "ic", "ev"}
APOS = re.compile(r"['’`][A-Za-zçğıöşüÇĞİÖŞÜ]+")

def strip_suffix(text: str) -> str:
    return APOS.sub("", text)

def tokens2(word: str, capitals: set[str]) -> list[str]:
    out = []
    for t in normalize(strip_suffix(word)).split():
        if t.startswith("kac") or (t in STOP2 and t not in KEEP2):
            continue
        if any(ch.isdigit() for ch in t) or len(t) >= 3 or t in KEEP2 or (len(t) == 1 and t in capitals):
            out.append(t)
    return out

def leftover2(need: str, vocab: list[str]) -> list[str]:
    caps = B.capitals_of(need)
    words = need.split()
    flags = []
    for w in words:
        toks = tokens2(w, caps)
        flags.append(bool(toks) and not all(B.covered(t, vocab) for t in toks))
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

# ------------------------------------------------------------------ yalıtılmış eş anlamlı denetimi
def candidates(need: str, texts: list[str]) -> list[str]:
    """Kanıt tarafındaki, talepte zaten bulunmayan kelimeler ve kelime çiftleri."""
    need_tokens = normalize(strip_suffix(need)).split()
    seen, out = set(), []
    for text in texts:
        words = [w.strip(" ?.,;:()\"“”") for w in strip_suffix(text).split()]
        words = [w for w in words if w]
        keep = [bool(tokens2(w, set())) and not all(B.covered(t, need_tokens) for t in tokens2(w, set())) for w in words]
        for i, w in enumerate(words):
            grams = []
            if keep[i]:
                grams.append(w)
            if i + 1 < len(words) and (keep[i] or keep[i + 1]) and (keep[i] or normalize(w) == "en"):
                grams.append(f"{w} {words[i + 1]}")
            for g in grams:
                k = normalize(g)
                if k and k not in seen and not any(ch.isdigit() for ch in k):
                    seen.add(k)
                    out.append(g)
    return out[:MAX_CANDIDATES]

def run_synonym(phrase: str, cands: list[str]) -> dict:
    """Bir ifade ve bir kelime listesi görür. Soru yok, cümle yok, yanıt yok."""
    listing = "\n".join(f"{i + 1}. {c}" for i, c in enumerate(cands))
    parsed = E.chat_json(
        "Sen bir Türkçe sözlük uzmanısın. Geçerli JSON döndür.",
        "Bir İFADE ve numaralı ADAYLAR veriliyor. İFADE ile AYNI anlama gelen adayların numaralarını döndür.\n"
        "Aynı anlam: eş anlamlı kelime ya da aynı kavramın başka söylenişi "
        "(ör. 'azami' = 'en fazla' = 'maksimum'; 'bedel' = 'ücret' = 'fiyat'; 'geri ödenir' = 'iade edilir'; "
        "'yatırılmalı' = 'ödenmeli').\n"
        "Aynı anlam DEĞİL: yalnızca aynı türden ya da ilgili olan şeyler — başka bir kişi grubu "
        "('mezun' ile 'öğrenci'), başka bir nesne ya da yer ('otobüs' ile 'tramvay'), başka bir olay "
        "('başlar' ile 'biter'), zıt anlam ('en az' ile 'en fazla'), daha genel ya da daha özel kavram.\n"
        "Hiçbiri aynı anlama gelmiyorsa boş liste döndür. Emin değilsen ekleme.\n"
        'JSON: {"same":[numaralar]}\n\n'
        f"İFADE: {phrase}\nADAYLAR:\n{listing}")
    same = parsed.get("same", [])
    picked = []
    for x in same if isinstance(same, list) else []:
        try:
            i = int(x)
        except (TypeError, ValueError):
            continue
        if 1 <= i <= len(cands) and cands[i - 1] not in picked:
            picked.append(cands[i - 1])
    return {"same": picked}

# ------------------------------------------------------------------ denetim + karar (2. sürüm)
def audit2(case: dict, j: int, execute: bool, use_synonym: bool = True) -> list[dict]:
    part = case["parts"][j]
    cited = build_sentences(case["evidence"])[part["sentence_id"] - 1]
    sentence, heading = cited["text"], B.heading_of(cited["source"])
    base = normalize(strip_suffix(f"{sentence} {heading} {cited['source'].rsplit('.', 1)[0]}")).split()
    if not leftover2(part["need"], base):
        return []
    key = f"inverse|{case['id']}|{j}"
    inv = E.call(key, B.run_inverse, heading, sentence, part["answer"]) if execute else E.RUNS.get(key, {})
    questions = inv.get("questions", [])
    vocab = base + normalize(strip_suffix(" ".join(questions))).split()
    rows = []
    for phrase in leftover2(part["need"], vocab):
        via = None
        if use_synonym:
            cands = candidates(part["need"], [sentence] + questions)
            if cands:
                key = f"synonym|{case['id']}|{j}|{phrase}"
                run = E.call(key, run_synonym, phrase, cands) if execute else E.RUNS.get(key, {})
                via = "; ".join(run.get("same", [])) or None
        rows.append({"phrase": phrase, "via": via, "ok": via is not None})
    return rows

def filtered2(case: dict, execute: bool = False, use_synonym: bool = True) -> tuple[str, str]:
    parts = []
    for j, p in enumerate(case["parts"]):
        ok = bool(p.get("valid"))
        if ok and E.fidelity(p["need"], case["question"]) < B.FIDELITY_MIN:
            ok = False
        if ok and not all(r["ok"] for r in audit2(case, j, execute, use_synonym)):
            ok = False
        parts.append({**p, "valid": ok, "quote": p.get("quote", "") if ok else ""})
    return citation_decision(parts), compose(parts)

if __name__ == "__main__":
    for name in [a for a in sys.argv[1:] if a in {"dev60", "hard-dev", "hard-test", "fresh", "fresh2"}]:
        print(f"\n######## {name}  model={E.MODEL}", flush=True)
        cases = load_set(name)
        run_v2 = name != "fresh2" or "--v2" in sys.argv   # 2. sürüm geliştirme verisinde başarısız oldu; fresh2'de çalıştırılmaz
        for c in cases:
            B.filtered(c, True, True, False)   # 1. sürüm çağrıları
            filtered2(c, True, run_v2)
        arms = {k: v for k, v in B.arms_for(name, cases).items() if not k.startswith("ablation") and not k.startswith("lexical")}
        arms["v2 tokeniser, no synonyms"] = {c["id"]: filtered2(c, False, False) for c in cases}
        if run_v2:
            arms[V2_ARM] = {c["id"]: filtered2(c, False, True) for c in cases}
        results = {arm: E.summarize(cases, dec) for arm, dec in arms.items()}
        for arm, res in results.items():
            print(f"{arm:44s} {json.dumps(res, ensure_ascii=False)}")
        if "-v" in sys.argv:
            for c in cases:
                for j, p in enumerate(c["parts"]):
                    if p.get("valid"):
                        rows = audit2(c, j, False)
                        if rows:
                            print(f"  {c['id']} [{c['expected']}] {p['need']!r} -> {p['answer']!r} | "
                                  + "; ".join(f"{r['phrase']!r}->{r['via']!r}{'' if r['ok'] else ' X'}" for r in rows))
        errors = [k for k, v in E.RUNS.items() if isinstance(v, dict) and "error" in v]
        print("errored calls:", errors)
        E.cache.setdefault("summary_blind2", {})[name] = results
        E.cache.setdefault("decisions_blind2", {})[name] = {a: {c: d for c, (d, _) in dec.items()} for a, dec in arms.items()}
        E.OUT.write_text(json.dumps(E.cache, ensure_ascii=False, indent=1), encoding="utf-8")
