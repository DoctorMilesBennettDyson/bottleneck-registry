"""
Figures for Paper_03_Musk_Integration_Blueprint.

Outputs:
  fig1_three_flywheels.png   — Conceptual diagram of the three meta-flywheels
  fig2_capex_multiplier.png  — Optimus capex multiplier on fab + datacenter
  fig3_recapitalization.png  — 5-year revenue / FCF projection by entity
"""

from __future__ import annotations
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from matplotlib.patches import FancyArrowPatch, Circle
from matplotlib import rcParams

rcParams["font.family"] = "DejaVu Sans"
rcParams["figure.dpi"] = 150

OUT = Path(__file__).parent


def three_flywheels() -> None:
    fig, axes = plt.subplots(1, 3, figsize=(16, 6))
    fig.suptitle("Three Meta-Flywheels of the Musk Operating System", fontsize=14, weight="bold", y=1.02)

    flywheels = [
        ("I. Compute - Robot - Manufacturing",
         ["Compute\n(xAI Colossus,\n1M GPU)", "Robot\n(Optimus brain\n trained)",
          "Manufacturing\n(fab + DC + Megapack\nbuilt 5-10x cheaper)", "More Compute\n(loop)"],
         "#1f77b4"),
        ("II. Energy - AI - Energy",
         ["Energy\n(Megapack + Solar\n+ Autobidder)", "AI\n(xAI optimizes\ngrid arbitrage)",
          "Revenue\n(20-50% uplift\non managed assets)", "More Energy\n(loop)"],
         "#2ca02c"),
        ("III. Cash - Moonshot - Cash",
         ["Cash\n(Tesla auto +\nStarlink subs)", "Moonshot\n(Starship, xAI,\nOptimus, fab)",
          "Mature Cash\n(new cash cows\nemerge)", "More Cash\n(loop)"],
         "#d62728"),
    ]

    for ax, (title, nodes, color) in zip(axes, flywheels):
        ax.set_xlim(-1.5, 1.5)
        ax.set_ylim(-1.5, 1.5)
        ax.axis("off")
        ax.set_title(title, fontsize=11, weight="bold", color=color, pad=10)

        positions = [
            (0, 1.0), (1.0, 0), (0, -1.0), (-1.0, 0),
        ]
        for (x, y), label in zip(positions, nodes):
            circle = Circle((x, y), 0.42, color=color, alpha=0.20, ec=color, lw=2)
            ax.add_patch(circle)
            ax.text(x, y, label, ha="center", va="center", fontsize=8.5, weight="bold", color="#222")

        # arrows clockwise
        for i in range(4):
            x0, y0 = positions[i]
            x1, y1 = positions[(i + 1) % 4]
            dx, dy = x1 - x0, y1 - y0
            norm = np.sqrt(dx**2 + dy**2)
            ux, uy = dx / norm, dy / norm
            sx, sy = x0 + ux * 0.45, y0 + uy * 0.45
            ex, ey = x1 - ux * 0.45, y1 - uy * 0.45
            arrow = FancyArrowPatch(
                (sx, sy), (ex, ey),
                arrowstyle="->,head_width=0.20,head_length=0.30",
                color=color, lw=2, alpha=0.85,
                connectionstyle="arc3,rad=0.18",
            )
            ax.add_patch(arrow)

    fig.text(0.5, -0.02,
             "Each flywheel reinforces the next. No competitor controls more than 1 of the 3.",
             ha="center", fontsize=9, style="italic", color="#555")
    plt.tight_layout()
    out = OUT / "fig1_three_flywheels.png"
    plt.savefig(out, bbox_inches="tight", dpi=150)
    plt.close()
    print(f"wrote {out}")


def capex_multiplier() -> None:
    """How Optimus deployment compounds capex savings across portfolio capex categories."""
    categories = ["3nm Fab\nconstruction", "200MW DC\nbuild", "Megapack\nfactory line",
                  "Starship\nproduction", "Optimus\nproduction\n(recursive)"]
    baseline = np.array([20.0, 2.0, 0.5, 0.3, 0.02])  # USD billions per unit
    optimus_share = np.array([0.45, 0.30, 0.40, 0.50, 0.55])  # labor share of capex
    reduction = 0.75  # 75% labor cost reduction at scale

    saved = baseline * optimus_share * reduction
    remaining = baseline - saved

    x = np.arange(len(categories))
    width = 0.55

    fig, ax = plt.subplots(figsize=(11, 6))
    p1 = ax.bar(x, remaining, width, label="Cost remaining after Optimus", color="#2ca02c", alpha=0.85)
    p2 = ax.bar(x, saved, width, bottom=remaining, label="Cost eliminated by Optimus", color="#d62728", alpha=0.55, hatch="///")

    for i, (b, s) in enumerate(zip(baseline, saved)):
        ax.text(i, b + 0.5, f"-{s/b*100:.0f}%", ha="center", fontsize=10, color="#d62728", weight="bold")

    ax.set_ylabel("Capex per unit (USD B)")
    ax.set_xticks(x)
    ax.set_xticklabels(categories, fontsize=9)
    ax.set_title("Optimus Capex Multiplier: Per-Unit Cost Reduction at Scale\n"
                 "(Assumes 70-80% labor cost reduction vs human technicians at saturation)", fontsize=11)
    ax.legend(loc="upper right", fontsize=9)
    ax.grid(axis="y", linestyle=":", alpha=0.4)
    fig.text(0.5, 0.01,
             "Last column ('Optimus production') is the recursive case — Optimus building Optimus.",
             ha="center", fontsize=8, style="italic", color="#555")

    plt.tight_layout()
    out = OUT / "fig2_capex_multiplier.png"
    plt.savefig(out, bbox_inches="tight", dpi=150)
    plt.close()
    print(f"wrote {out}")


def recapitalization() -> None:
    years = [2026, 2027, 2028, 2029, 2030]
    streams = {
        "Tesla Automotive":   [95, 105, 115, 125, 135],
        "Tesla Energy":       [9, 14, 21, 30, 38],
        "Starlink + SpaceX":  [13, 19, 27, 38, 48],
        "xAI (Grok + edge)":  [1, 3, 8, 16, 25],
        "Optimus":            [0.2, 1, 4, 9, 14],
        "Fab venture":        [0, 0, 1, 4, 8],
    }
    colors = ["#1f77b4", "#2ca02c", "#ff7f0e", "#d62728", "#9467bd", "#17becf"]

    fig, ax = plt.subplots(figsize=(11, 6))
    bottoms = np.zeros(len(years))
    for (name, vals), color in zip(streams.items(), colors):
        v = np.array(vals)
        ax.bar(years, v, bottom=bottoms, label=name, color=color, alpha=0.85, width=0.7)
        bottoms += v

    for i, y in enumerate(years):
        ax.text(y, bottoms[i] + 4, f"${bottoms[i]:.0f}B", ha="center", fontsize=10, weight="bold")

    ax.set_xlabel("Year")
    ax.set_ylabel("Aggregate revenue (USD B)")
    ax.set_title("5-Year Recapitalization Sequence: Revenue by Entity\n"
                 "(Cash cow rotation: Tesla auto -> Starlink -> Optimus + xAI + Fab)", fontsize=11)
    ax.legend(loc="upper left", fontsize=9, framealpha=0.95)
    ax.grid(axis="y", linestyle=":", alpha=0.4)
    ax.set_ylim(0, max(bottoms) * 1.15)

    plt.tight_layout()
    out = OUT / "fig3_recapitalization.png"
    plt.savefig(out, bbox_inches="tight", dpi=150)
    plt.close()
    print(f"wrote {out}")


def main() -> None:
    three_flywheels()
    capex_multiplier()
    recapitalization()


if __name__ == "__main__":
    main()
