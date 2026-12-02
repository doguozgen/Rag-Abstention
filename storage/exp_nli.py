"""Doğal dil çıkarımı karşılaştırma yöntemi (model önbelleklerini yalnızca okur; yerel çok dilli bir NLI modeli çalıştırır). Yalnızca ekleme yapar.

"Hazır bir çıkarım modeli de aynı işi görür" itirazını yanıtlar.
Modelin kendi başına yanıtladığı her vaka için şu puanlanır:
    öncül    = bulunan kanıt (modelin gördüğü biçimiyle bütün parçalar)
    hipotez  = "<soru> Cevap: <modelin kendi yanıtı>"
Çok dilli bir XNLI modeliyle; çıkarım olasılığı exp_stats.py'deki hakem puanıyla tamamen aynı
biçimde kullanılır: en yüksek k tanesi tutulur, k = doğrulayıcının yanıtladığı soru sayısı.
Puanlar exp_stats.py okuyabilsin diye nli_scores_2026-11-17.json dosyasında önbelleğe alınır.

Kullanım:  python exp_nli.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "nli_scores_2026-11-17.json"
MODEL = os.getenv("NLI_MODEL", "MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli")   # 6 katmanlı; temel boyutlu
# mDeBERTa XNLI modeli bu ortak işlemcide örnek başına ~23 sn gerektirdiği için bırakıldı
ONLY = set(filter(None, os.getenv("NLI_LABELS", "qwen3.5:4b,gemma3:4b,qwen3.5:9b").split(",")))

def cases_for(model: str, shard: str, sets: list[str]) -> list[dict]:
    """Soru, kanıt ve modelin kendi yanıtı; exp_tiers üzerinden model önbelleğinden okunur (yalnızca okuma)."""
    code = (
        "import json,sys,exp_placebo as E\n"
        "E.call=lambda k,f,*a:E.RUNS.get(k,{})\n"
        "import exp_blind3 as B3, exp_fresh4\n"
        "for name in sys.argv[1:]:\n"
        "    if name=='xquad':\n"
        "        import exp_xquad; cs=exp_xquad.build_cases()\n"
        "    else:\n"
        "        cs=exp_fresh4.load_set() if name=='fresh4' else B3.load_set(name)\n"
        "    for c in cs:\n"
        "        s=E.RUNS.get('self|'+c['id'],{})\n"
        "        if 'answer' in s:\n"
        "            print(json.dumps({'id':c['id'],'q':c['question'],'ev':' '.join(e['text'] for e in c['evidence']),'a':s['answer']},ensure_ascii=False))\n")
    env = {**os.environ, "PLACEBO_MODEL": model, "PYTHONIOENCODING": "utf-8"}
    env.pop("PLACEBO_SHARD", None)
    if shard:
        env["PLACEBO_SHARD"] = shard
    p = subprocess.run([sys.executable, "-c", code, *sets], cwd=HERE, env=env, capture_output=True, text=True, encoding="utf-8")
    return [json.loads(l) for l in p.stdout.splitlines() if l.startswith("{")]

if __name__ == "__main__":
    os.environ.pop("HF_HUB_OFFLINE", None)
    os.environ.setdefault("HF_HOME", str(HERE.parent / ".cache" / "huggingface"))
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    torch.set_num_threads(8)
    tok = AutoTokenizer.from_pretrained(MODEL)
    nli = AutoModelForSequenceClassification.from_pretrained(MODEL).eval()
    ent = [k for k, v in nli.config.id2label.items() if v.lower().startswith("entail")][0]
    scores = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    sys.path.insert(0, str(HERE))
    from exp_stats import JOBS
    for label, model, shard, sets in JOBS:
        if label not in ONLY:
            continue
        key = f"{model}|{shard}"
        have = scores.setdefault(key, {})
        todo = [c for c in cases_for(model, shard, sets) if c["id"] not in have]
        for k in range(0, len(todo), 8):
            batch = todo[k:k + 8]
            enc = tok([c["ev"] for c in batch], [f"{c['q']} Cevap: {c['a']}" for c in batch],
                      truncation="only_first", max_length=384, padding=True, return_tensors="pt")
            with torch.no_grad():
                probs = torch.softmax(nli(**enc).logits, dim=-1)[:, ent].tolist()
            for c, pr in zip(batch, probs):
                have[c["id"]] = round(pr, 5)
        print(f"{label:24s} {shard or 'own':6s} scored {len(todo)} new, {len(have)} total", flush=True)
        OUT.write_text(json.dumps(scores, ensure_ascii=False, indent=1), encoding="utf-8")
