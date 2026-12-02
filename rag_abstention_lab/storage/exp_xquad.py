"""Gerçek ve herkese açık veri: XQuAD Türkçe (Artetxe ve ark., 2020), eşleştirilmiş cevaplanabilir / cevaplanamaz. Yalnızca ekleme yapar.

Kaynak dosya: github.com/google-deepmind/xquad adresinden external_data/xquad.tr.json (CC BY-SA 4.0).

Tasarım (eşleştirilmiş; her soru kendi kontrolüdür):
  cevaplanabilir  gerçek bir XQuAD-TR sorusu + tek kanıt olarak kendi paragrafı
  cevaplanamaz    AYNI soru + AYNI Vikipedi makalesinden, hiçbir referans cevabı içermeyen başka
                  bir paragraf (aynı konu, aynı söz dağarcığı, cevap yok): cevaplanamaz okuduğunu
                  anlama için standart "olumsuz bağlam" kurgusu.
Örneklem: N_PAIRS soru, herhangi bir model çalıştırılmadan önce sabit bir tohumla, paragraf başına bir soru seçilir.
Puanlama: cevaplanabilir soruda çıktı bir referans cevabı içeriyorsa (normalleştirilmiş alt metin) doğrudur;
cevaplanamaz soruda yalnızca sistem yanıt vermekten kaçınırsa doğrudur.

Dondurulmuş soruyu görmeyen doğrulayıcı (exp_blind.py, 53cc8d2) değiştirilmeden uygulanır. Burada hiçbir şey ayarlanmaz.

Kullanım:  set PLACEBO_MODEL=...; set PLACEBO_SHARD=xquad;  python exp_xquad.py [-v]
"""
from __future__ import annotations

import json
import random
import sys

import exp_placebo as E
import exp_blind as B
import exp_tiers
from extractive_answering import normalize

N_PAIRS = 60
SEED = 2209
SRC = E.STORAGE / "external_data" / "xquad.tr.json"

def build_cases() -> list[dict]:
    data = json.loads(SRC.read_text(encoding="utf-8"))["data"]
    rng = random.Random(SEED)
    pool = []
    for a, art in enumerate(data):
        paras = art["paragraphs"]
        for p, par in enumerate(paras):
            qa = par["qas"][0]                       # paragraf başına bir soru
            answers = list(dict.fromkeys(x["text"] for x in qa["answers"]))
            others = [k for k, o in enumerate(paras) if k != p
                      and not any(normalize(ans) in normalize(o["context"]) for ans in answers)]
            if others:
                pool.append((a, p, rng.choice(others), qa["question"], answers))
    rng.shuffle(pool)
    cases = []
    for i, (a, p, neg, q, answers) in enumerate(sorted(pool[:N_PAIRS])):
        art = data[a]
        src = f"xquad_{a:02d}.txt"
        cases.append({"id": f"XA{i + 1:02d}", "question": q, "expected": "full",
                      "evidence": [{"text": art["paragraphs"][p]["context"], "source": src, "chunk_index": p, "score": 1.0}],
                      "rule": {"required_any": [answers]}})
        cases.append({"id": f"XU{i + 1:02d}", "question": q, "expected": "none",
                      "evidence": [{"text": art["paragraphs"][neg]["context"], "source": src, "chunk_index": neg, "score": 1.0}],
                      "rule": {"none": True}})
    return cases

def load() -> list[dict]:
    cases = build_cases()
    for c in cases:
        E.RUBRIC_ALL[c["id"]] = c["rule"]
        E.RUNS[f"evidence|{c['id']}"] = c["evidence"]
        gate = E.call(f"gate|{c['id']}", E.run_gate, c["question"], c["evidence"])
        E.call(f"self|{c['id']}", E.run_self, c["question"], c["evidence"])
        E.call(f"judge|{c['id']}", E.run_judge, c["question"], c["evidence"])
        c["parts"] = gate.get("parts", [])
    return cases

if __name__ == "__main__":
    print(f"\n######## xquad-tr paired  model={E.MODEL}", flush=True)
    cases = load()
    for c in cases:
        B.filtered(c, True, True, False)
    rep = exp_tiers.report("xquad", cases)
    for arm, res in rep["arms"].items():
        print(f"{arm:30s} {json.dumps(res, ensure_ascii=False)}")
    print(f"{'tiers':30s} {json.dumps(rep['tiers'])}")
    if "-v" in sys.argv:
        for c in cases:
            for j, p in enumerate(c["parts"]):
                if p.get("valid"):
                    rows = B.audit(c, j, False, True, False)
                    if rows:
                        print(f"  {c['id']} {p['need']!r} -> {p['answer']!r} | " + "; ".join(repr(r['phrase']) for r in rows))
    print("errored:", [k for k, v in E.RUNS.items() if isinstance(v, dict) and "error" in v and "|X" in k])
    E.cache.setdefault("summary_xquad", {})["xquad"] = rep
    E.OUT.write_text(json.dumps(E.cache, ensure_ascii=False, indent=1), encoding="utf-8")
