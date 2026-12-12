"""Projedeki tüm grafikler için ortak matplotlib stili ve renkler."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt

# Kategorik sıra sabittir; renk varlığı izler, sırasını değil.
BLUE = "#257de0"      # 1. seri / tek seri
ORANGE = "#f47230"    # 2. seri (ör. pozitif sınıf)
AQUA = "#00b894"      # 3. seri
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
REF = "#9c9c9c"       # referans çizgileri (genel oran vb.)

FIG_DIR = Path(__file__).resolve().parents[1] / "reports" / "figures"


def apply() -> None:
    plt.rcParams.update({
        "figure.dpi": 110,
        "savefig.dpi": 150,
        "savefig.bbox": "tight",
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": GRID,
        "axes.labelcolor": TEXT_2,
        "axes.titlecolor": TEXT,
        "axes.titlesize": 12,
        "axes.titleweight": "semibold",
        "axes.titlelocation": "left",
        "axes.labelsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": TEXT_2,
        "ytick.color": TEXT_2,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.frameon": False,
        "legend.fontsize": 9,
        "lines.linewidth": 2,
        "font.family": "DejaVu Sans",
    })


def save(fig, name: str) -> Path:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    path = FIG_DIR / f"{name}.png"
    fig.savefig(path)
    return path
