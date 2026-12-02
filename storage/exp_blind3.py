"""Soruyu görmeyen doğrulayıcı, 3. sürüm: kanıt tarafında kör açıklama (2026-11-17). Yalnızca ekleme yapar.

Önceki sürümlerin geliştirme ve ayrılmış verideki dersleri:
  - bir modelin iki şeyin aynı anlama gelip gelmediğine KARAR VERDİĞİ her adım yakın ıskalama
    açığını yeniden açtı: hakem model, doğrulanmış hizalama (exp_align.py, arşivde), yalıtılmış eş
    anlamlı denetimi (exp_blind2.py);
  - modelin yalnızca bir taraftan ÜRETTİĞİ ve kodun karşılaştırdığı adım dayandı: kör ters
    sorular (exp_blind.py) ayrılmış veride hiçbir yakın ıskalama sorusunu yanıtlamadı;
  - SORU tarafında üretim yardımcı olmadı (belgenin ifadesini tahmin edemez).

Bu yüzden 3. sürüm kanıt tarafına yalnızca bir üretim adımı daha ekler:

  kör açıklama
      girdi: belge başlığı ve kaynak cümle. Soru yok, yanıt yok.
      çıktı: cümlenin kelime ve ifadeleri için tam olarak aynı anlamı veren başka söyleyişler
      ("sona erer" -> "biter"; "en az" -> "asgari"; "ödenmelidir" -> "yatırılmalıdır").
  Açıklama kelimeleri kanıt tarafının söz dağarcığına eklenir. Karşılaştırma yine koddur.

Model kullanıcının sorusundaki hangi kelimenin eksik olduğunu hiç öğrenmez; bu yüzden onu
istek üzerine üretemez, yalnızca cümlenin kendisinin ne anlattığını söyleyebilir.

Burada ayrıca değerlendirilen: daha katı bir kök kuralı (dört yerine önek ya da beş ortak harf);
böylece "öğretmen" artık "öğrenci" ile eşleşmez.

GELİŞTİRME VERİSİNDEKİ SONUÇ: 3. sürüm BAŞARISIZ oldu. Açıklama çok az hatalı reddi giderdi ve
gemma3:4b'de tuzak kelimeleri sağladı (hard-test 1/27 -> 4/27 yanıtlandı, fresh 0/25 -> 3/25). Katı
kök kuralı karışık sonuç verdi (dev60'ta daha kötü). İkisi de benimsenmedi. Dondurulmuş yöntem 1.
sürüm olarak kalır (exp_blind.py, 53cc8d2). Bu betik fresh3'te yalnızca 1. sürümü raporlar; fresh3
böylece 1. sürüm için üçüncü, kasıtlı olarak zorlayıcı yazılmış bir ayrılmış set olur.

Kullanım:  python exp_blind3.py dev60 | hard-dev | hard-test | fresh | fresh2 | fresh3  [-v]
3. sürüm için geliştirme verisi: dev60, hard-dev, hard-test, fresh, fresh2.  Ayrılmış veri: fresh3.
"""
from __future__ import annotations

import json
import sys

import exp_placebo as E
import exp_blind as B
import exp_blind2 as B2
from extractive_answering import build_sentences, compose, decision as citation_decision, normalize
from fresh_cases3 import FRESH3_CASES, FRESH3_DOCUMENTS, RUBRIC_FRESH3

E.RUBRIC_ALL.update(RUBRIC_FRESH3)
B.ALL_DOCS.update(FRESH3_DOCUMENTS)   # fresh3 için arama 22 belgenin tamamında yapılır

def load_set(name: str) -> list[dict]:
    if name != "fresh3":
        return B2.load_set(name)
    cases = []
    for c in FRESH3_CASES:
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

# ------------------------------------------------------------------ kör açıklama
def run_gloss(heading: str, sentence: str) -> dict:
    """Kanıt tarafı. Başlığı ve tek bir cümleyi görür; soru ve yanıt yoktur."""
    parsed = E.chat_json(
        "Sen bir Türkçe sözlük uzmanısın. Yalnızca verilen cümleye bakarsın. Geçerli JSON döndür.",
        "Bir belgenin BAŞLIĞI ve o belgeden bir CÜMLE veriliyor.\n"
        "Cümledeki her fiil, niteleyici ve genel kelime ya da kelime grubu için, cümledeki anlamını TAM OLARAK koruyan "
        "en çok 4 başka söyleyiş yaz.\n"
        "Örnek: 'sona erer' -> biter, tamamlanır. 'en az' -> asgari, minimum. 'en fazla' -> azami, en çok, maksimum. "
        "'ödenmelidir' -> yatırılmalıdır. 'ücreti' -> fiyatı, bedeli, tutarı. 'iade edilir' -> geri ödenir, geri verilir. "
        "'kalkar' -> hareket eder, yola çıkar.\n"
        "YAZMA: cümlede geçen kişi gruplarının, nesnelerin, yerlerin, günlerin, sayıların ve özel adların başka türlerini "
        "ya da benzerlerini; zıt anlamlıları; cümlede söylenmeyen yeni bilgi. Bunlar için hiçbir şey yazma.\n"
        'JSON: {"gloss":{"cümledeki ifade":["başka söyleyiş","..."]}}\n\n'
        f"BAŞLIK: {heading}\nCÜMLE: {sentence}")
    raw = parsed.get("gloss", {})
    out = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            if isinstance(v, list):
                out[str(k)] = [str(x).strip() for x in v if str(x).strip()][:4]
    return {"gloss": out}

# ------------------------------------------------------------------ karşılaştırma (3. sürüm)
SOFT = str.maketrans("bdg", "ptk")
PREFIX3 = {"yil", "gun"}

def covered_strict(t: str, vocab: list[str]) -> bool:
    if any(ch.isdigit() for ch in t) or len(t) <= 3:
        return B.covered(t, vocab)
    a = t.translate(SOFT)
    for s in vocab:
        if B._privative(s) != B._privative(t) or any(ch.isdigit() for ch in s):
            continue
        b = s.translate(SOFT)
        if (len(b) >= 4 or s in PREFIX3) and a.startswith(b):
            return True
        if len(b) > len(a) and b.startswith(a):
            return True
        n = 0
        while n < min(len(a), len(b)) and a[n] == b[n]:
            n += 1
        if n >= 5:
            return True
    return False

def leftover3(need: str, vocab: list[str], strict: bool) -> list[str]:
    cov = covered_strict if strict else B.covered
    caps = B.capitals_of(need)
    words = need.split()
    flags = []
    for w in words:
        toks = B2.tokens2(w, caps)
        flags.append(bool(toks) and not all(cov(t, vocab) for t in toks))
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

def audit3(case: dict, j: int, execute: bool, use_gloss: bool = True, strict: bool = True) -> list[dict]:
    part = case["parts"][j]
    cited = build_sentences(case["evidence"])[part["sentence_id"] - 1]
    sentence, heading = cited["text"], B.heading_of(cited["source"])
    tok = lambda text: normalize(B2.strip_suffix(text)).split()
    vocab = tok(f"{sentence} {heading} {cited['source'].rsplit('.', 1)[0]}")
    if not leftover3(part["need"], vocab, strict):
        return []
    key = f"inverse|{case['id']}|{j}"
    inv = E.call(key, B.run_inverse, heading, sentence, part["answer"]) if execute else E.RUNS.get(key, {})
    vocab = vocab + tok(" ".join(inv.get("questions", [])))
    if use_gloss and leftover3(part["need"], vocab, strict):
        key = "gloss|" + normalize(sentence)[:120]
        gl = E.call(key, run_gloss, heading, sentence) if execute else E.RUNS.get(key, {})
        vocab = vocab + tok(" ".join(x for v in gl.get("gloss", {}).values() for x in v))
    return [{"phrase": ph, "via": None, "ok": False} for ph in leftover3(part["need"], vocab, strict)]

def filtered3(case: dict, execute: bool = False, use_gloss: bool = True, strict: bool = True) -> tuple[str, str]:
    parts = []
    for j, p in enumerate(case["parts"]):
        ok = bool(p.get("valid"))
        if ok and E.fidelity(p["need"], case["question"]) < B.FIDELITY_MIN:
            ok = False
        if ok and audit3(case, j, execute, use_gloss, strict):
            ok = False
        parts.append({**p, "valid": ok, "quote": p.get("quote", "") if ok else ""})
    return citation_decision(parts), compose(parts)

VARIANTS = {
    "v3: inverse, strict stem": (False, True),
    "v3: inverse + gloss, 4-letter stem": (True, False),
    "v3: inverse + gloss, strict stem": (True, True),
}

if __name__ == "__main__":
    for name in [a for a in sys.argv[1:] if a in {"dev60", "hard-dev", "hard-test", "fresh", "fresh2", "fresh3"}]:
        print(f"\n######## {name}  model={E.MODEL}", flush=True)
        cases = load_set(name)
        variants = VARIANTS if name != "fresh3" or "--v3" in sys.argv else {}   # 3. sürüm geliştirme verisinde başarısız oldu
        for c in cases:
            B.filtered(c, True, True, False)          # 1. sürüm çağrıları
            for use_gloss, strict in variants.values():
                filtered3(c, True, use_gloss, strict)
        arms = {k: v for k, v in B.arms_for(name, cases).items() if not k.startswith("ablation") and not k.startswith("lexical")}
        for label, (use_gloss, strict) in variants.items():
            arms[label] = {c["id"]: filtered3(c, False, use_gloss, strict) for c in cases}
        results = {arm: E.summarize(cases, dec) for arm, dec in arms.items()}
        for arm, res in results.items():
            print(f"{arm:38s} {json.dumps(res, ensure_ascii=False)}")
        if "-v" in sys.argv:
            for c in cases:
                for j, p in enumerate(c["parts"]):
                    if p.get("valid"):
                        rows = audit3(c, j, False) if variants else B.audit(c, j, False, True, False)
                        if rows:
                            print(f"  {c['id']} [{c['expected']}] {p['need']!r} -> {p['answer']!r} | " + "; ".join(repr(r["phrase"]) for r in rows))
        errors = [k for k, v in E.RUNS.items() if isinstance(v, dict) and "error" in v]
        print("errored calls:", errors)
        E.cache.setdefault("summary_blind3", {})[name] = results
        E.cache.setdefault("decisions_blind3", {})[name] = {a: {c: d for c, (d, _) in dec.items()} for a, dec in arms.items()}
        E.OUT.write_text(json.dumps(E.cache, ensure_ascii=False, indent=1), encoding="utf-8")
