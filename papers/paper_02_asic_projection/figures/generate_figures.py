"""
Figures for Paper 02 — ASIC LLM Projection.

Reproduces:
  fig1_radar_inference.png       — 6-axis radar across 6 platforms
  fig2_cost_per_mtokens.png      — bar chart, $/M tokens, amortized
  fig3_energy_per_token.png      — bar chart, J/token
  projections_table.csv          — full projection table

All numbers documented in-file with source. Ranges reflect honest uncertainty;
midpoints are used in charts, ranges preserved in CSV.

Run: python figures/generate_figures.py
"""

from __future__ import annotations
import csv
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib import rcParams

rcParams["font.family"] = "DejaVu Sans"
rcParams["figure.dpi"] = 150

OUT_DIR = Path(__file__).parent

# -----------------------------------------------------------------------------
# Platform data. Each entry carries ranges; charts use geometric midpoint.
# Sources cited inline; update `last_reviewed` when refreshing.
# -----------------------------------------------------------------------------

# last_reviewed = 2026-04-22
PLATFORMS = {
    "H100 (BF16)": dict(
        tok_s_single=(28, 35),             # NVIDIA MLPerf v4.1, Llama-70B BF16
        tok_s_batch64=(400, 900),          # vLLM benchmarks, community
        energy_j_per_token=(21, 25),       # 700W / midpoint throughput
        cost_per_m_tokens=(20, 40),        # cloud list ($3-4/hr / throughput)
        context_k=(128, 128),              # practical, KV limited
        software_maturity=10,              # reference baseline
    ),
    "B200 (FP8)": dict(
        tok_s_single=(120, 180),           # NVIDIA launch benchmarks
        tok_s_batch64=(1500, 3000),        # projected from launch kit
        energy_j_per_token=(6, 8),         # 1000W / midpoint
        cost_per_m_tokens=(8, 18),         # assumed 1.5x H100 hourly
        context_k=(200, 200),
        software_maturity=9,
    ),
    "Groq LPU (cluster)": dict(
        tok_s_single=(700, 800),           # Groq public API, Llama-70B
        tok_s_batch64=(700, 800),          # cluster already maxes parallelism
        energy_j_per_token=(180, 240),     # ~150-180 kW / 750 tok/s (counter-intuitive: high J/token)
        cost_per_m_tokens=(0.3, 0.8),      # Groq public pricing Llama-70B
        context_k=(32, 32),
        software_maturity=6,
    ),
    "Cerebras WSE-3": dict(
        tok_s_single=(2000, 2200),         # Cerebras inference launch, Llama-70B
        tok_s_batch64=(2000, 2200),        # single-stream optimized
        energy_j_per_token=(10, 12),       # ~23 kW / 2100 tok/s
        cost_per_m_tokens=(0.5, 1.5),      # Cerebras public pricing
        context_k=(128, 128),
        software_maturity=5,
    ),
    "Etched Sohu (claimed)": dict(
        tok_s_single=(50000, 75000),       # claim per chip, UNAUDITED
        tok_s_batch64=(60000, 80000),
        energy_j_per_token=(0.015, 0.030), # claim, UNAUDITED
        cost_per_m_tokens=(0.05, 0.20),    # claim, UNAUDITED
        context_k=(128, 128),
        software_maturity=3,
    ),
    "Custom ASIC (projected)": dict(
        tok_s_single=(300, 800),           # projection §4.1 (Claude-class MoE)
        tok_s_batch64=(12000, 40000),
        energy_j_per_token=(0.3, 1.5),
        cost_per_m_tokens=(0.2, 1.5),
        context_k=(200, 500),
        software_maturity=4,               # assumed MLIR-based, trails CUDA
    ),
}

AXIS_LABELS = [
    "Throughput\n(single req)",
    "Throughput\n(batch=64)",
    "Energy eff.\n(1 / J/token)",
    "Cost eff.\n(1 / $/Mtok)",
    "Context\n(K tokens)",
    "SW maturity\n(0-10)",
]


def midpoint(lo: float, hi: float) -> float:
    """Geometric midpoint — appropriate for log-distributed quantities."""
    return float(np.sqrt(lo * hi))


def extract_axes(p: dict) -> np.ndarray:
    return np.array([
        midpoint(*p["tok_s_single"]),
        midpoint(*p["tok_s_batch64"]),
        1.0 / midpoint(*p["energy_j_per_token"]),
        1.0 / midpoint(*p["cost_per_m_tokens"]),
        midpoint(*p["context_k"]),
        float(p["software_maturity"]),
    ])


RADAR_PLATFORMS = [
    # Etched Sohu is intentionally excluded from the radar — its numbers are
    # vendor-claimed and unaudited, and including them visually saturates every
    # axis, undermining the chart's role as a calibrated comparison.
    "H100 (BF16)",
    "B200 (FP8)",
    "Groq LPU (cluster)",
    "Cerebras WSE-3",
    "Custom ASIC (projected)",
]


def radar_chart() -> None:
    raw = np.stack([extract_axes(PLATFORMS[n]) for n in RADAR_PLATFORMS])

    baseline = raw[RADAR_PLATFORMS.index("H100 (BF16)")].copy()
    normalized = raw.copy()
    for col in range(raw.shape[1]):
        if col == 5:
            normalized[:, col] = raw[:, col] / 10.0
        else:
            normalized[:, col] = raw[:, col] / baseline[col]

    radar = np.log10(normalized + 1e-6) + 1.0
    radar = np.clip(radar, 0, None)

    n_axes = len(AXIS_LABELS)
    angles = np.linspace(0, 2 * np.pi, n_axes, endpoint=False).tolist()
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(11, 9), subplot_kw=dict(polar=True))

    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#17becf"]
    line_styles = ["-", "-", "-", "-", "--"]
    for platform, row, color, ls in zip(RADAR_PLATFORMS, radar, colors, line_styles):
        values = row.tolist() + [row[0]]
        label = f"{platform} (projection)" if "Custom ASIC" in platform else platform
        ax.plot(angles, values, color=color, linewidth=2, linestyle=ls, label=label)
        ax.fill(angles, values, color=color, alpha=0.08)

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(AXIS_LABELS, fontsize=10)
    ax.set_yticklabels([])
    ax.set_title(
        "Claude-class Inference: Platform Capability Radar\n"
        "(log scale; H100 = unit on ratios, 1.0 on SW axis)",
        fontsize=12,
        pad=24,
    )
    ax.legend(loc="upper right", bbox_to_anchor=(1.38, 1.08), fontsize=9)

    note = (
        "Etched Sohu excluded — vendor-claimed numbers (~62,500 tok/s/chip) are\n"
        "unaudited and would saturate every axis if included. See Table 1 footnote.\n"
        "Custom ASIC projection (dashed) is a 2027-feasibility envelope, not a measurement."
    )
    fig.text(0.5, 0.02, note, ha="center", fontsize=8, style="italic", color="#555")

    plt.tight_layout()
    out = OUT_DIR / "fig1_radar_inference.png"
    plt.savefig(out, bbox_inches="tight", dpi=150)
    plt.close()
    print(f"wrote {out}")


def bar_chart(metric_key: str, title: str, ylabel: str, fname: str, log: bool = True) -> None:
    platforms = list(PLATFORMS.keys())
    lows = np.array([PLATFORMS[p][metric_key][0] for p in platforms])
    highs = np.array([PLATFORMS[p][metric_key][1] for p in platforms])
    mids = np.sqrt(lows * highs)

    fig, ax = plt.subplots(figsize=(11, 6))
    x = np.arange(len(platforms))
    err = np.array([mids - lows, highs - mids])
    base_colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#17becf"]
    edge_colors = ["#000000"] * len(platforms)
    hatches = [""] * len(platforms)
    for i, p in enumerate(platforms):
        if "Etched" in p:
            hatches[i] = "////"
            edge_colors[i] = "#aa0000"
        if "Custom ASIC" in p:
            hatches[i] = "...."

    bars = ax.bar(x, mids, yerr=err, capsize=5, alpha=0.82,
                  color=base_colors, edgecolor=edge_colors, linewidth=1.2,
                  hatch=hatches)

    ax.set_xticks(x)
    labels = []
    for p in platforms:
        if "Etched" in p:
            labels.append(f"{p}\n(unaudited claim)")
        elif "Custom ASIC" in p:
            labels.append(f"{p}\n(projection)")
        else:
            labels.append(p)
    ax.set_xticklabels(labels, rotation=20, ha="right", fontsize=9)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    if log:
        ax.set_yscale("log")
    ax.grid(axis="y", linestyle=":", alpha=0.4)

    for bar, m in zip(bars, mids):
        ax.text(bar.get_x() + bar.get_width() / 2, m * 1.1, f"{m:.2f}",
                ha="center", fontsize=8, color="#333")

    fig.text(0.5, 0.005,
             "Hatched red = vendor claim, unaudited.  Dotted = projection (paper §3-4).  "
             "Solid = published vendor benchmarks.",
             ha="center", fontsize=8, style="italic", color="#555")

    plt.tight_layout()
    out = OUT_DIR / fname
    plt.savefig(out, bbox_inches="tight", dpi=150)
    plt.close()
    print(f"wrote {out}")


def emit_csv() -> None:
    out = OUT_DIR / "projections_table.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "platform",
            "tok_s_single_lo", "tok_s_single_hi",
            "tok_s_batch64_lo", "tok_s_batch64_hi",
            "J_per_token_lo", "J_per_token_hi",
            "USD_per_Mtok_lo", "USD_per_Mtok_hi",
            "context_K_lo", "context_K_hi",
            "sw_maturity_0_10",
        ])
        for name, p in PLATFORMS.items():
            w.writerow([
                name,
                *p["tok_s_single"],
                *p["tok_s_batch64"],
                *p["energy_j_per_token"],
                *p["cost_per_m_tokens"],
                *p["context_k"],
                p["software_maturity"],
            ])
    print(f"wrote {out}")


def main() -> None:
    radar_chart()
    bar_chart(
        "energy_j_per_token",
        "Energy per decoded token (J/token, log scale)",
        "J / token",
        "fig3_energy_per_token.png",
    )
    bar_chart(
        "cost_per_m_tokens",
        "Amortized cost per million decoded tokens (USD, log scale)",
        "$ / million tokens",
        "fig2_cost_per_mtokens.png",
    )
    emit_csv()


if __name__ == "__main__":
    main()
