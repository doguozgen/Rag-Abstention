"""Önbellekteki çalıştırmalardan doğrulanmış / doğrulanmamış katmanlar (2026-11-17). Yalnızca ekleme yapar. HİÇ model çağırmaz.

Soruyu görmeyen doğrulayıcı (exp_blind.py, 53cc8d2'de donduruldu) doğrulayamadığı yanıtı atar.
Süzgeç olarak kullanıldığında güçlü modellerde salt bir maliyettir. ETİKET olarak kullanıldığında ise bir güven işaretidir:

  doğrulanmış      doğrulayıcı kabul etti: yanıt, talebin her içerik kelimesi kör kanıt tarafında
                   karşılanmış bir kaynak cümledir
  doğrulanmamış    doğrulayıcı kabul etmedi, ama model kendi başına yanıt verdi; bir uyarı ve
                   karşılanamayan kelimeyle gösterilir
  yok              hiçbiri yanıt vermedi

Bu betik, her model için her katmanın ne sıklıkla doğru olduğunu yalnızca ayrılmış setlerde ve
mevcut önbelleklerden ölçer. Bunun için hiçbir şey ayarlanmadı: doğrulayıcı dondurulmuş 1. sürümdür,
model yanıtı ise daha önce çalıştırılmış "modelin kendi kararı" koludur.

Kullanım:  set PLACEBO_MODEL=<model>;  python exp_tiers.py fresh fresh2 [fresh3]
"""
from __future__ import annotations

import json
import sys

import exp_placebo as E

if __name__ == "__main__":
    E.call = lambda key, fn, *a: E.RUNS.get(key, {})   # doğrudan çalıştırıldığında yalnızca okur: hiçbir zaman model çağırmaz

import exp_blind as B          # noqa: E402
import exp_blind3 as B3        # noqa: E402

def right(cid: str, decision: str, answer: str) -> bool:
    rule = E.RUBRIC_ALL[cid]
    if rule.get("none"):
        return decision == "abstain"
    return decision != "abstain" and E.text_ok(answer or "", rule)

def tiers(cases: list[dict]) -> dict:
    out = {"verified": [0, 0], "unverified": [0, 0], "self_answered": [0, 0],
           "verified_on_unanswerable": 0, "unverified_on_unanswerable": 0, "n": len(cases), "skipped": 0}
    for c in cases:
        run = E.RUNS.get(f"self|{c['id']}", {})
        if "status" not in run:
            out["skipped"] += 1
            continue
        g_dec, g_ans = B.filtered(c, False, True, False)
        s_dec = E.STATUS.get(run.get("status"), "answer")
        s_ans = run.get("answer", "")
        none = bool(E.RUBRIC_ALL[c["id"]].get("none"))
        if s_dec != "abstain":
            out["self_answered"][0] += right(c["id"], s_dec, s_ans)
            out["self_answered"][1] += 1
        if g_dec != "abstain":
            out["verified"][0] += right(c["id"], g_dec, g_ans)
            out["verified"][1] += 1
            out["verified_on_unanswerable"] += none
        elif s_dec != "abstain":
            out["unverified"][0] += right(c["id"], s_dec, s_ans)
            out["unverified"][1] += 1
            out["unverified_on_unanswerable"] += none
    return out

def report(name: str, cases: list[dict]) -> dict:
    """JSON'a çevrilebilir tek satır: standart kollar + katmanlar, yalnızca okuma."""
    complete = [c for c in cases if "status" in E.RUNS.get(f"self|{c['id']}", {}) and "grade" in E.RUNS.get(f"judge|{c['id']}", {})
                and "parts" in E.RUNS.get(f"gate|{c['id']}", {})]
    arms = {k: v for k, v in B.arms_for("fresh", complete).items() if not k.startswith("ablation") and not k.startswith("lexical")}
    return {"model": E.MODEL, "set": name, "complete": len(complete), "n": len(cases),
            "arms": {a: E.summarize(complete, d) for a, d in arms.items()}, "tiers": tiers(complete)}

def case_rows(name: str, cases: list[dict]) -> list[dict]:
    """İstatistik için vaka bazında kararlar (yalnızca okuma)."""
    rows = []
    for c in cases:
        s, j, g = E.RUNS.get(f"self|{c['id']}", {}), E.RUNS.get(f"judge|{c['id']}", {}), E.RUNS.get(f"gate|{c['id']}", {})
        if "status" not in s or "grade" not in j or "parts" not in g:
            continue
        g_dec, g_ans = B.filtered(c, False, True, False)
        s_dec = E.STATUS.get(s.get("status"), "answer")
        rows.append({"model": E.MODEL, "set": name, "id": c["id"], "none": bool(E.RUBRIC_ALL[c["id"]].get("none")),
                     "gate_dec": g_dec, "gate_ok": right(c["id"], g_dec, g_ans),
                     "self_dec": s_dec, "self_ok": right(c["id"], s_dec, s.get("answer", "")),
                     "judge_grade": j.get("grade"), "judge_score": float(j.get("score", 0.0)),
                     # en iyi parçanın arama benzerliği (hocanın "benzerlik eşiği" yöntemi);
                     # paragrafın doğrudan verildiği XQuAD'da anlamsız olduğu için orada kullanılmaz
                     "sim": None if name == "xquad" else max(float(e.get("score", 0.0)) for e in c["evidence"])})
    return rows

if __name__ == "__main__" and "--cases" in sys.argv:
    import exp_fresh4
    for name in [a for a in sys.argv[1:] if a in {"fresh", "fresh2", "fresh3", "fresh4", "xquad"}]:
        if name == "xquad":
            import exp_xquad
            cs = exp_xquad.build_cases()
            for c in cs:
                E.RUBRIC_ALL[c["id"]] = c["rule"]
                c["parts"] = E.RUNS.get(f"gate|{c['id']}", {}).get("parts", [])
        else:
            cs = exp_fresh4.load_set() if name == "fresh4" else B3.load_set(name)
        for r in case_rows(name, cs):
            print(json.dumps(r, ensure_ascii=False))
    sys.exit(0)

if __name__ == "__main__" and "--json" in sys.argv:
    import exp_fresh4
    for name in [a for a in sys.argv[1:] if a in {"fresh", "fresh2", "fresh3", "fresh4"}]:
        print(json.dumps(report(name, exp_fresh4.load_set() if name == "fresh4" else B3.load_set(name)), ensure_ascii=False))
    sys.exit(0)

if __name__ == "__main__":
    total = None
    import exp_fresh4
    for name in [a for a in sys.argv[1:] if a in {"fresh", "fresh2", "fresh3", "fresh4"}]:
        res = tiers(exp_fresh4.load_set() if name == "fresh4" else B3.load_set(name))
        print(f"{E.MODEL:40s} {name:7s} {json.dumps(res)}")
        if total is None:
            total = res
        else:
            for k, v in res.items():
                total[k] = [a + b for a, b in zip(total[k], v)] if isinstance(v, list) else total[k] + v
    print(f"{E.MODEL:40s} TOTAL   {json.dumps(total)}")
