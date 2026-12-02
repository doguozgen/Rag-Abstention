"""DONDURULMUŞ soruyu görmeyen doğrulayıcıyı (exp_blind.py, 53cc8d2) ayrılmış setlerde, standart
karşılaştırma kollarıyla birlikte ve yalnızca onlarla çalıştırır (ablasyon ve elenen sürüm yoktur). Yalnızca ekleme yapar.

Kullanım:  set PLACEBO_MODEL=<model>;  python exp_heldout.py fresh4 fresh fresh2 fresh3 [-v]
"""
from __future__ import annotations

import json
import sys

import exp_placebo as E
import exp_blind as B
import exp_blind3 as B3
import exp_fresh4
import exp_tiers

SETS = {"fresh", "fresh2", "fresh3", "fresh4"}

# Her model AYNI bulunan kanıtları görmelidir. Referans qwen3.5:4b önbelleğidir; o önbellekteki
# kanıtlar her set ilk çalıştırıldığında bulunmuştu (1-3. setler 12 / 17 / 22 belge üzerinde, 4. set
# 27 belge üzerinde). exp_fresh4 içe aktarılınca 27 belgenin hepsi aramaya eklenir; bu adım olmasaydı
# sonraki modeller 1-3. setlerde farklı kanıt görürdü. Farklı kanıtla yapılmış çağrılar atılır.
_BASE = json.loads((E.STORAGE / "placebo_runs_2026-11-17.json").read_text(encoding="utf-8"))["runs"]

def seed_evidence() -> None:
    dropped = 0
    for key, ev in _BASE.items():
        if not key.startswith("evidence|"):
            continue
        cid = key.split("|", 1)[1]
        mine = E.RUNS.get(key)
        if mine is not None and mine != ev:
            for k in [k for k in E.RUNS if len(k.split("|")) > 1 and k.split("|")[1] == cid and not k.startswith("evidence|")]:
                del E.RUNS[k]
                dropped += 1
        E.RUNS[key] = ev
    if dropped:
        print(f"discarded {dropped} cached calls made on different evidence", flush=True)

if __name__ == "__main__":
    seed_evidence()
    for name in [a for a in sys.argv[1:] if a in SETS]:
        print(f"\n######## {name}  model={E.MODEL}", flush=True)
        cases = exp_fresh4.load_set() if name == "fresh4" else B3.load_set(name)
        for c in cases:
            B.filtered(c, True, True, False)
        arms = {k: v for k, v in B.arms_for("fresh", cases).items()
                if not k.startswith("ablation") and not k.startswith("lexical")}
        results = {arm: E.summarize(cases, dec) for arm, dec in arms.items()}
        for arm, res in results.items():
            print(f"{arm:30s} {json.dumps(res, ensure_ascii=False)}")
        print(f"{'tiers':30s} {json.dumps(exp_tiers.tiers(cases))}")
        if "-v" in sys.argv:
            for c in cases:
                for j, p in enumerate(c["parts"]):
                    if p.get("valid"):
                        rows = B.audit(c, j, False, True, False)
                        if rows:
                            print(f"  {c['id']} [{c['expected']}] {p['need']!r} -> {p['answer']!r} | "
                                  + "; ".join(repr(r["phrase"]) for r in rows))
        ids = {c["id"] for c in cases}
        print("errored calls:", [k for k, v in E.RUNS.items() if isinstance(v, dict) and "error" in v
                                 and len(k.split("|")) > 1 and k.split("|")[1] in ids])
        E.cache.setdefault("summary_heldout", {})[name] = results
        E.OUT.write_text(json.dumps(E.cache, ensure_ascii=False, indent=1), encoding="utf-8")
