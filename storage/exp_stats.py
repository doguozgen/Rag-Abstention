"""Ayrılmış çalıştırmalar üzerinde istatistik (yalnızca okur; model çağırmaz). Yalnızca ekleme yapar.

Temel itirazı yanıtlar: "doğrulayıcı yalnızca daha çok reddettiği için daha iyi görünüyor".
Her model için, doğrulayıcının yanıtladığı soru sayısıyla AYNI sayıda yanıtta şunlar karşılaştırılır:
  doğrulayıcı          dondurulmuş soruyu görmeyen doğrulayıcının kendi yanıtları
  hakem eşiği          modelin kendi yanıtlarından hakem puanı en yüksek k tanesi
  rastgele reddetme    modelin kendi yanıtlarından rastgele tutulan k tanesi (beklenen değer)
ölçütler: seçici doğruluk (yanıtlananlar içinde doğru olanlar) ve yanıtlanan cevapsız soru sayısı.
Ayrıca: kesin McNemar testi (doğrulayıcı ile tek başına model, soru bazında eşleştirilmiş doğruluk)
ve bootstrap %95 aralıkları (soruların 2000 kez yeniden örneklenmesi).

Kullanım:  python exp_stats.py            (heldout_stats_2026-11-17.json yazar, Markdown basar)
"""
from __future__ import annotations

import json
import math
import os
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOBS = [  # (etiket, model, parça adı, setler)
    ("qwen3.5:4b", "qwen3.5:4b", "", ["fresh", "fresh2", "fresh3", "fresh4"]),
    ("qwen3.5:9b", "qwen3.5:9b", "", ["fresh", "fresh2", "fresh3", "fresh4"]),
    ("gemma3:4b", "gemma3:4b", "", ["fresh", "fresh2", "fresh3", "fresh4"]),
    ("particle-1", "or:particle-ai/particle-1:free", "", ["fresh", "fresh2"]),
    ("ernie-5.5-flash", "or:baidu/ernie-5.5-flash-preview:free", "", ["fresh", "fresh2"]),
    ("nemotron-3-ultra-550B", "nv:nvidia/nemotron-3-ultra-550b-a55b", "", ["fresh", "fresh2", "fresh3", "fresh4"]),
    ("minimax-m3.1-flash", "nv:minimaxai/minimax-m3.1-flash", "", ["fresh", "fresh2", "fresh3", "fresh4"]),
    ("qwen3.5:4b", "qwen3.5:4b", "xquad", ["xquad"]),
    ("gemma3:4b", "gemma3:4b", "xquad", ["xquad"]),
    ("nemotron-3-ultra-550B", "nv:nvidia/nemotron-3-ultra-550b-a55b", "xquad", ["xquad"]),
    ("minimax-m3.1-flash", "nv:minimaxai/minimax-m3.1-flash", "xquad", ["xquad"]),
]

def collect() -> list[dict]:
    nli_file = HERE / "nli_scores_2026-11-17.json"
    nli = json.loads(nli_file.read_text(encoding="utf-8")) if nli_file.exists() else {}
    rows = []
    for label, model, shard, sets in JOBS:
        env = {**os.environ, "PLACEBO_MODEL": model, "PYTHONIOENCODING": "utf-8"}
        env.pop("PLACEBO_SHARD", None)
        if shard:
            env["PLACEBO_SHARD"] = shard
        p = subprocess.run([sys.executable, "exp_tiers.py", *sets, "--cases"], cwd=HERE, env=env,
                           capture_output=True, text=True, encoding="utf-8")
        for line in p.stdout.splitlines():
            if line.startswith("{"):
                r = json.loads(line)
                r["label"] = label
                r["nli"] = nli.get(f"{model}|{shard}", {}).get(r["id"])
                rows.append(r)
    return rows

def mcnemar(b: int, c: int) -> float:
    """Kesin, iki yönlü McNemar p değeri; b = doğrulayıcı doğru ve model yanlış, c = doğrulayıcı yanlış ve model doğru."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)

def topk(pool: list[dict], key: str, k: int) -> tuple[float, float]:
    """Puanı en yüksek k yanıtı tutar; EŞİT puanlı yanıtlar rastgele sırayla alınır, bu yüzden
    kısmen tutulan bir eşitlik grubu beklenen değeri kadar katkı yapar (dosya sırasına bağlı değildir).
    (tutulanlar içinde doğruluk, tutulanlar içindeki cevapsız soru sayısı) döndürür; mümkün değilse NaN."""
    k = min(k, len(pool))
    if not pool or k == 0:
        return float("nan"), float("nan")
    srt = sorted(pool, key=lambda r: -r[key])
    ok = un = 0.0
    taken, i = 0, 0
    while taken < k:
        j = i
        while j < len(srt) and srt[j][key] == srt[i][key]:
            j += 1
        grp = srt[i:j]
        f = min(1.0, (k - taken) / len(grp))
        ok += f * sum(r["self_ok"] for r in grp)
        un += f * sum(r["none"] for r in grp)
        taken += min(len(grp), k - taken)
        i = j
    return ok / k, un

def matched(rows: list[dict]) -> dict:
    answered = [r for r in rows if r["gate_dec"] != "abstain"]
    k = len(answered)
    gate_acc = sum(r["gate_ok"] for r in answered) / k if k else float("nan")
    gate_unans = sum(r["none"] for r in answered)
    pool = [r for r in rows if r["self_dec"] != "abstain"]
    judge_acc, judge_unans = topk(pool, "judge_score", k)
    nli_pool = [r for r in pool if r.get("nli") is not None]
    nli_acc, nli_unans = topk(nli_pool, "nli", k) if len(nli_pool) == len(pool) else (float("nan"), float("nan"))
    sim_pool = [r for r in pool if r.get("sim") is not None]
    sim_acc, sim_unans = topk(sim_pool, "sim", k) if len(sim_pool) == len(pool) else (float("nan"), float("nan"))
    rand_acc = sum(r["self_ok"] for r in pool) / len(pool) if pool else float("nan")
    rand_unans = k * sum(r["none"] for r in pool) / len(pool) if pool else float("nan")
    return {"n": len(rows), "k_answered": k, "self_answered": len(pool),
            "gate_acc": gate_acc, "judge_acc_at_k": judge_acc, "random_acc_at_k": rand_acc,
            "nli_acc_at_k": nli_acc, "nli_unans_at_k": nli_unans,
            "sim_acc_at_k": sim_acc, "sim_unans_at_k": sim_unans,
            "gate_unans": gate_unans, "judge_unans_at_k": judge_unans, "random_unans_at_k": rand_unans}

def boot(rows: list[dict], stat, n: int = 2000, seed: int = 7) -> tuple[float, float]:
    rng = random.Random(seed)
    vals = []
    for _ in range(n):
        s = [rows[rng.randrange(len(rows))] for _ in rows]
        v = stat(s)
        if not math.isnan(v):
            vals.append(v)
    vals.sort()
    return (vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]) if vals else (float("nan"), float("nan"))

def summary(rows: list[dict]) -> dict:
    m = matched(rows)
    b = sum(r["gate_ok"] and not r["self_ok"] for r in rows)
    c = sum(r["self_ok"] and not r["gate_ok"] for r in rows)
    m["self_unans"] = sum(r["none"] and r["self_dec"] != "abstain" for r in rows)
    m["judge_unans_total"] = sum(r["none"] and r["judge_grade"] in ("full", "partial") and r["judge_score"] >= 0.70 for r in rows)
    m["n_unans"] = sum(r["none"] for r in rows)
    m["gate_correct"] = sum(r["gate_ok"] for r in rows)
    m["self_correct"] = sum(r["self_ok"] for r in rows)
    m["mcnemar_b_gate_only"], m["mcnemar_c_self_only"], m["mcnemar_p"] = b, c, mcnemar(b, c)
    m["diff_correct_ci95"] = boot(rows, lambda s: (sum(r["gate_ok"] for r in s) - sum(r["self_ok"] for r in s)) / len(s))
    m["gate_minus_judge_acc_ci95"] = boot(rows, lambda s: matched(s)["gate_acc"] - matched(s)["judge_acc_at_k"])
    return m

if __name__ == "__main__":
    rows_file = HERE / "heldout_rows_2026-11-17.json"
    if "--from-rows" in sys.argv:   # toplanmış vaka satırlarını yeniden kullan (alt süreç çalıştırmaz)
        rows = json.loads(rows_file.read_text(encoding="utf-8"))
    else:
        rows = collect()
        rows_file.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    groups: dict[tuple[str, str], list[dict]] = {}
    for r in rows:
        kind = "XQuAD-TR (real)" if r["set"] == "xquad" else "own held-out sets"
        groups.setdefault((r["label"], kind), []).append(r)
    out = {f"{k[0]} | {k[1]}": summary(v) for k, v in groups.items()}
    (HERE / "heldout_stats_2026-11-17.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    pct = lambda x: "–" if isinstance(x, float) and math.isnan(x) else f"{100 * x:.0f}%"
    print("| Model | Data | n | correct: self → gate (95% CI of diff) | McNemar p | answered k | precision at k: gate / judge / NLI / random | unanswerable answered at k: gate / judge / NLI / random |")
    print("|---|---|---|---|---|---|---|---|")
    for key, m in out.items():
        lo, hi = m["diff_correct_ci95"]
        print(f"| {key.replace(' | ', ' | ')} | {m['n']} | {m['self_correct']} → {m['gate_correct']} ({100*lo:+.0f} … {100*hi:+.0f} pts) | "
              f"{m['mcnemar_p']:.3g} | {m['k_answered']} | {pct(m['gate_acc'])} / {pct(m['judge_acc_at_k'])} / {pct(m['nli_acc_at_k'])} / {pct(m['random_acc_at_k'])} | "
              f"{m['gate_unans']} / {m['judge_unans_at_k']} / {m['nli_unans_at_k']} / {m['random_unans_at_k']:.1f} |")
