"""Generate charts from metrics.json; optional matplotlib."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path(__file__).parent / "results")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    output = args.out or args.results
    output.mkdir(parents=True, exist_ok=True)
    data = json.loads((args.results / "metrics.json").read_text())
    methods = data["methods"]
    names = ["Исходный словарь", "Контекстный словарь", "TF-IDF + LR"]
    x = np.arange(3)
    fig, ax = plt.subplots(figsize=(8, 4))
    for j, (field, title) in enumerate([("accuracy", "Accuracy"), ("macro_f1", "Macro-F1")]):
        values = [m[field] for m in methods.values()]
        bars = ax.bar(x + (j-0.5)*0.32, values, width=.32, label=title, color=["#9cb6cd","#355f91"][j])
        ax.bar_label(bars, labels=[f"{v:.3f}" for v in values], padding=3, fontsize=10)
    ax.set_xticks(x, names)
    ax.set_ylim(0, 1)
    ax.set_ylabel("Доля")
    ax.grid(axis="y", alpha=.2)
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(output / "quality.png", dpi=180)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 4))
    for j,(field,title) in enumerate([("median","Медиана"),("p95","95-й процентиль")]):
        values=[m["timing_us"][field] for m in methods.values()]
        bars=ax.bar(x+(j-.5)*.32, values, width=.32,label=title,color=["#9cb6cd","#355f91"][j])
        ax.bar_label(bars, labels=[f"{v:.1f}" for v in values], padding=3,fontsize=9)
    ax.set_xticks(x,names)
    ax.set_yscale("log")
    ax.set_ylim(1,5000)
    ax.set_ylabel("Время, мкс (логарифмическая шкала)")
    ax.legend(loc="upper left")
    ax.grid(axis="y", alpha=.2, which="both")
    fig.tight_layout()
    fig.savefig(output / "time.png",dpi=180)
    plt.close(fig)
    fig, axes=plt.subplots(1,3,figsize=(10,3.8),layout="constrained")
    labs=["negative","neutral","positive"]
    for ax, name, m in zip(axes,names,methods.values()):
        cells=np.array(m["confusion_matrix"])
        im=ax.imshow(cells,cmap="Blues",vmin=0,vmax=24)
        for i in range(3):
            for j in range(3):
                ax.text(j,i,str(cells[i,j]),ha="center",va="center",color="white" if cells[i,j]>12 else "black")
        ax.set_xticks(range(3),labs,rotation=35,ha="right",fontsize=9)
        ax.set_yticks(range(3),labs,fontsize=9)
        ax.set_title(name,fontsize=10)
        ax.set_xlabel("Прогноз",fontsize=9)
    axes[0].set_ylabel("Эталон")
    fig.colorbar(im,ax=axes,shrink=.68,label="Число текстов")
    fig.savefig(output/"matrices.png",dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
