#!/usr/bin/env python3
"""Plot se_e2_a ablation: Force MAE vs Gamma E2g and training/evaluation cost."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.summary, encoding="utf-8")))
    rows = [r for r in rows if r.get("e_mae_meV_atom") and r.get("f_mae_eV_A")]
    if len(rows) < 2:
        print("not enough ablation rows")
        return 1
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    colors = {"base5000": "#1f77b4", "nostatic5000": "#d62728",
              "steps2000": "#2ca02c", "steps10000": "#9467bd", "rcut40_5000": "#ff7f0e"}
    for r in rows:
        c = colors.get(r["name"], "#555555")
        axes[0].scatter(float(r["f_mae_eV_A"]), float(r["ph_gamma_max"]),
                        s=90, color=c, label=r["name"])
        axes[0].annotate(r["name"], (float(r["f_mae_eV_A"]), float(r["ph_gamma_max"])),
                         xytext=(5, 5), textcoords="offset points", fontsize=8)
        axes[1].bar(r["name"], float(r["f_mae_eV_A"]), color=c, alpha=0.85)
    axes[0].axhline(1618.4, ls="--", color="gray", lw=1, label="DFT E2g 1618.4")
    axes[0].set_xlabel("Force MAE (eV/A)")
    axes[0].set_ylabel("Gamma E2g (cm^-1)")
    axes[0].set_title("Force accuracy vs phonon quality")
    axes[0].legend(fontsize=7)
    axes[1].set_ylabel("Force MAE (eV/A)")
    axes[1].set_title("Force MAE by training config")
    axes[1].tick_params(axis="x", rotation=25)
    fig.tight_layout()
    fig.savefig(a.out, dpi=160)
    print("wrote", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
