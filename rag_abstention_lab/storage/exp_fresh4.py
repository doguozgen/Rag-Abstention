"""Dördüncü ayrılmış set (fresh_cases4.py) için yükleyici. Yalnızca ekleme yapar.

Önceki ayrılmış setlerle aynı kollar ve arama; arama 27 belgenin tamamında yapılır.
"""
from __future__ import annotations

import exp_placebo as E
import exp_blind as B
import exp_blind3  # noqa: F401  (fresh2/fresh3 belgelerini aramaya kaydeder)
from fresh_cases4 import FRESH4_CASES, FRESH4_DOCUMENTS, RUBRIC_FRESH4

E.RUBRIC_ALL.update(RUBRIC_FRESH4)
B.ALL_DOCS.update(FRESH4_DOCUMENTS)

def load_set() -> list[dict]:
    cases = []
    for c in FRESH4_CASES:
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

if __name__ == "__main__":
    # Dondurulmuş soruyu görmeyen doğrulayıcı (53cc8d2), bu sette bir kez çalıştırılır.
    import json
    import sys
    print(f"\n######## fresh4  model={E.MODEL}", flush=True)
    cases = load_set()
    for c in cases:
        B.filtered(c, True, True, False)
    arms = {k: v for k, v in B.arms_for("fresh", cases).items()
            if not k.startswith("ablation") and not k.startswith("lexical")}
    results = {arm: E.summarize(cases, dec) for arm, dec in arms.items()}
    for arm, res in results.items():
        print(f"{arm:30s} {json.dumps(res, ensure_ascii=False)}")
    if "-v" in sys.argv:
        for c in cases:
            for j, p in enumerate(c["parts"]):
                if p.get("valid"):
                    rows = B.audit(c, j, False, True, False)
                    if rows:
                        print(f"  {c['id']} [{c['expected']}] {p['need']!r} -> {p['answer']!r} | " + "; ".join(repr(r["phrase"]) for r in rows))
    print("errored calls:", [k for k, v in E.RUNS.items() if isinstance(v, dict) and "error" in v and k.split("|")[1:2] and k.split("|")[1].startswith("V")])
    E.cache.setdefault("summary_blind", {})["fresh4"] = results
    E.OUT.write_text(json.dumps(E.cache, ensure_ascii=False, indent=1), encoding="utf-8")
