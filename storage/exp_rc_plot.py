"""Risk-kapsama grafiği (yalnızca okur; heldout_rows_2026-11-17.json dosyasından). Yalnızca ekleme yapar.

Türkçe ayrılmış setlerde her küçük yerel model için: modelin kendi yanıtları (a) hakem puanı,
(b) doğal dil çıkarımı olasılığı, (c) arama benzerliği sırasına göre tutulduğunda seçici doğruluğun
(yanıtlananlar içinde doğru olanlar) kapsamaya (yanıtlanan soruların oranı) göre değişimi;
ayrıca dondurulmuş doğrulayıcı ve tek başına model birer nokta olarak.

Okunabilirlik tercihleri (raporlanan hiçbir sayıyı etkilemez):
  * bir eğri noktası yalnızca en az MIN_K yanıt tutulduğunda çizilir (daha az yanıt yalnızca
    gürültüdür: 3 yanıtta tek bir hata doğruluğu 33 puan oynatır);
  * eşit puanlı yanıtlar birlikte girer (noktalar yalnızca eşitlik gruplarının sınırlarındadır);
    böylece eğri, eşit puanların rastgele sırasına bağlı olmaz.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import PercentFormatter  # noqa: E402

HERE = Path(__file__).resolve().parent
rows = json.loads((HERE / "heldout_rows_2026-11-17.json").read_text(encoding="utf-8"))
MODELS = [("qwen3.5:4b", "K1"), ("qwen3.5:9b", "K2"), ("gemma3:4b", "K3")]
MIN_K = 10
CURVES = (("judge_score", "LLM-hakem puanına göre sıralama", "-", "#1f77b4"),
          ("nli", "NLI olasılığına göre sıralama", "--", "#ff7f0e"),
          ("sim", "Erişim benzerliğine göre sıralama", ":", "#2ca02c"))


def curve(rs, key):
    pool = [r for r in rs if r["self_dec"] != "abstain" and r.get(key) is not None]
    pool.sort(key=lambda r: -r[key])
    xs, ys, ok = [], [], 0
    for i, r in enumerate(pool, 1):
        ok += r["self_ok"]
        last_of_tie = i == len(pool) or pool[i][key] != r[key]
        if i >= MIN_K and last_of_tie:
            xs.append(i / len(rs)); ys.append(ok / i)
    return xs, ys


fig, axes = plt.subplots(1, 3, figsize=(12, 4.6), sharey=True)
for ax, (label, code) in zip(axes, MODELS):
    rs = [r for r in rows if r["label"] == label and r["set"] != "xquad"]
    n = len(rs)
    g = [r for r in rs if r["gate_dec"] != "abstain"]
    s = [r for r in rs if r["self_dec"] != "abstain"]
    gx, gy = len(g) / n, sum(r["gate_ok"] for r in g) / len(g)
    sx, sy = len(s) / n, sum(r["self_ok"] for r in s) / len(s)
    ax.axvline(gx, color="0.75", linewidth=1, zorder=0)
    for key, name, style, color in CURVES:
        xs, ys = curve(rs, key)
        if xs:
            ax.plot(xs, ys, style, linewidth=1.8, color=color, label=name)
    ax.plot(gx, gy, "o", markersize=9, color="black", zorder=5, label="Önerilen yöntem (kör doğrulayıcı)")
    ax.plot(sx, sy, "s", markersize=8, color="gray", zorder=5, label="Model tek başına (filtre yok)")
    ax.annotate(f"Yöntem: {len(g)} cevap,\n%{100 * gy:.0f} doğru", (gx, gy), xytext=(8, 8),
                textcoords="offset points", fontsize=8, fontweight="bold")
    ax.annotate(f"Model: {len(s)} cevap,\n%{100 * sy:.0f} doğru", (sx, sy), xytext=(-4, -28),
                textcoords="offset points", fontsize=8, ha="right", color="0.3")
    ax.set_title(f"{code}: {n} soru ({sum(r['none'] for r in rs)} tanesinin cevabı belgelerde yok)", fontsize=9.5)
    ax.set_xlabel("Cevaplanan soru oranı (sağa = daha çok cevap)", fontsize=8.5)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1.05); ax.grid(alpha=0.3)
    ax.xaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
axes[0].set_ylabel("Verilen cevapların doğruluk oranı\n(yukarı = daha iyi)", fontsize=8.5)
fig.suptitle("Aynı sayıda soru cevaplanırken hangisi daha çok doğru cevap veriyor? "
             "(Gri dikey çizgi: yöntemin cevapladığı oran; eğriler en az 10 cevaptan başlar)", fontsize=9.5)
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=3, fontsize=8, frameon=False)
fig.tight_layout(rect=(0, 0.1, 1, 0.95))
out = HERE.parent.parent.parent / "risk_kapsama_egrisi.png"
fig.savefig(out, dpi=200)
print("wrote", out)
