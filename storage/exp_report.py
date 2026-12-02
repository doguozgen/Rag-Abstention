"""Her modelin her ayrılmış setteki sonucunu tek tabloda toplar (yalnızca okur; model çağırmaz). Yalnızca ekleme yapar.

storage/heldout_report_2026-11-17.json dosyasını yazar ve Markdown tabloları basar.
Kullanım:  python exp_report.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable
RUNS = [  # (model, parça adı ya da "", setler)
    ("qwen3.5:4b", "", ["fresh", "fresh2", "fresh3", "fresh4"]),
    ("qwen3.5:9b", "", ["fresh", "fresh2", "fresh3", "fresh4"]),
    ("gemma3:4b", "", ["fresh", "fresh2", "fresh3", "fresh4"]),
    ("or:particle-ai/particle-1:free", "", ["fresh", "fresh2"]),
    ("or:baidu/ernie-5.5-flash-preview:free", "", ["fresh", "fresh2"]),
    ("nv:nvidia/nemotron-3-ultra-550b-a55b", "", ["fresh", "fresh2", "fresh3", "fresh4"]),
    ("nv:minimaxai/minimax-m3.1-flash", "", ["fresh", "fresh2", "fresh3", "fresh4"]),
] + [(f"oc:{m}", s, [s]) for m in ("hy4-flash-free", "glm-5.3-flash-free", "deepseek-v4.1-flash-free")
     for s in ("fresh", "fresh2", "fresh3", "fresh4")]

rows = []
for model, shard, sets in RUNS:
    env = {**os.environ, "PLACEBO_MODEL": model, "PYTHONIOENCODING": "utf-8"}
    env.pop("PLACEBO_SHARD", None)
    if shard:
        env["PLACEBO_SHARD"] = shard
    proc = subprocess.run([PY, "exp_tiers.py", *sets, "--json"], cwd=HERE, env=env, capture_output=True, text=True, encoding="utf-8")
    for line in proc.stdout.splitlines():
        if line.startswith("{"):
            rows.append(json.loads(line))
    if proc.returncode:
        print(f"!! {model} {shard}: {proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else proc.returncode}", file=sys.stderr)

(HERE / "heldout_report_2026-11-17.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")

def frac(s: str) -> tuple[int, int]:
    a, b = s.split("/")
    return int(a), int(b)

print("| Model | Set | complete | self: unans. answered | judge: unans. answered | citation gate: unans. / FR / correct | blind gate: unans. / FR / correct | self correct | verified right | unverified right |")
print("|---|---|---|---|---|---|---|---|---|---|")
for r in rows:
    a, t = r["arms"], r["tiers"]
    s, j, c, g = a.get("self-abstaining RAG", {}), a.get("LLM judge (decisions only)", {}), a.get("citation gate", {}), a.get("blind inverse gate", {})
    print(f"| {r['model']} | {r['set']} | {r['complete']}/{r['n']} | {s.get('answered_unanswerable')} | {j.get('answered_unanswerable')} | "
          f"{c.get('answered_unanswerable')} / {c.get('false_rejection')} / {c.get('correct')} | "
          f"{g.get('answered_unanswerable')} / {g.get('false_rejection')} / {g.get('correct')} | {s.get('correct')} | "
          f"{t['verified'][0]}/{t['verified'][1]} | {t['unverified'][0]}/{t['unverified'][1]} |")
