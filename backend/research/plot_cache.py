"""Generate the coursework cache benchmark plot from recorded measurements."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).parent / "results"
data = json.loads((root / "cache_benchmark.json").read_text())["results"]
fig, ax = plt.subplots(figsize=(8, 4))
x = [0, 1]
for shift, metric, name, color in [(-.18, "median", "Медиана", "#345c71"),
                                  (.18, "p95", "95-й процентиль", "#9aaeb8")]:
    values = [data[k][metric] for k in ("cold", "warm")]
    bars = ax.bar([i + shift for i in x], values, .32, label=name, color=color)
    ax.bar_label(bars, labels=[f"{v:.2f}".replace(".", ",") for v in values], padding=3)
ax.set_xticks(x, ["Промах кэша", "Попадание в кэш"])
ax.set_ylabel("Время ответа, мс")
ax.set_ylim(0, 155)
ax.grid(axis="y", alpha=.2)
ax.legend()
fig.tight_layout()
fig.savefig(root / "benchmark.png", dpi=180)
