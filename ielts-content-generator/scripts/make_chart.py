#!/usr/bin/env python3
"""Draw the Task 1 png from writing.task1DataSummary.

  make_chart.py test-pkg-04.json [--out FOLDER]

Writes <id>-task1.png. Supports bar, line, table, mixed (bar plus table) and process.
A map cannot be drawn from rows. Supply that png by hand, following task1ImageInstructions.
Needs matplotlib.
"""
import argparse, json, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("package"); ap.add_argument("--out")
    a = ap.parse_args()
    pkg = json.load(open(a.package, encoding="utf-8"))
    ds = (pkg.get("writing") or {}).get("task1DataSummary")
    if not ds: sys.exit("no task1DataSummary in this package")
    ct, hd, rows, title = ds["chartType"], ds["headers"], ds["rows"], ds["title"]
    out = os.path.join(a.out or os.path.dirname(os.path.abspath(a.package)), f"{pkg['id']}-task1.png")
    if ct == "map": sys.exit("map: draw the image by hand from task1ImageInstructions, then save it as " + os.path.basename(out))
    cats = [str(r[0]) for r in rows]
    fig = plt.figure(figsize=(10, 6), dpi=120)
    if ct in ("bar", "line", "mixed"):
        ax = fig.add_axes([0.08, 0.30 if ct == "mixed" else 0.12, 0.88, 0.58 if ct == "mixed" else 0.74])
        n = len(hd) - 1; w = 0.8 / max(n, 1)
        for j in range(n):
            ys = [r[j + 1] for r in rows]
            if ct == "line": ax.plot(cats, ys, marker="o", label=hd[j + 1])
            else: ax.bar([i + (j - (n - 1) / 2) * w for i in range(len(cats))], ys, width=w, label=hd[j + 1])
        if ct != "line": ax.set_xticks(range(len(cats))); ax.set_xticklabels(cats)
        ax.set_xlabel(hd[0]); ax.grid(axis="y", alpha=0.3); ax.legend(frameon=False)
        for s in ("top", "right"): ax.spines[s].set_visible(False)
        fig.suptitle(title, fontsize=13, y=0.97)
        if ct == "mixed":
            tab = fig.add_axes([0.08, 0.02, 0.88, 0.2]); tab.axis("off")
            t = tab.table(cellText=[[str(c) for c in r] for r in rows], colLabels=hd, loc="center")
            t.auto_set_font_size(False); t.set_fontsize(9)
    elif ct == "table":
        ax = fig.add_axes([0.04, 0.05, 0.92, 0.8]); ax.axis("off")
        t = ax.table(cellText=[[str(c) for c in r] for r in rows], colLabels=hd, loc="center")
        t.auto_set_font_size(False); t.set_fontsize(11); t.scale(1, 1.8)
        fig.suptitle(title, fontsize=13, y=0.95)
    elif ct == "process":
        ax = fig.add_axes([0, 0, 1, 0.88]); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 6)
        per = 4; n = len(rows)
        for i, (step, desc) in enumerate(rows):
            r, c = divmod(i, per); y = 4.4 - r * 2.2; x = 0.4 + c * 2.4
            ax.add_patch(FancyBboxPatch((x, y), 2.1, 1.3, boxstyle="round,pad=0.05", fc="#eef3fb", ec="#33507a"))
            ax.text(x + 1.05, y + 0.95, str(step), ha="center", fontsize=10, weight="bold")
            ax.text(x + 1.05, y + 0.45, str(desc)[:40], ha="center", fontsize=8, wrap=True)
            if i < n - 1 and c < per - 1: ax.annotate("", xy=(x + 2.4, y + 0.65), xytext=(x + 2.1, y + 0.65), arrowprops=dict(arrowstyle="->"))
        fig.suptitle(title, fontsize=13, y=0.95)
    fig.savefig(out, facecolor="white"); print("wrote", out)

if __name__ == "__main__":
    main()
