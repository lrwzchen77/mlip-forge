#!/usr/bin/env python3
"""Export disp.csv + phonon_summary.json (+ optional PNG) from MLIP/DFT disp.npz."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mlip", required=True)
    ap.add_argument("--dft", default="")
    ap.add_argument("--out-csv", required=True)
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--out-png", default="")
    a = ap.parse_args()
    z = np.load(a.mlip)
    x, freq, ticks, labels = z["x"], np.asarray(z["freq"]), z["ticks"], z["labels"]
    dft = np.load(a.dft)["freq"] if a.dft and Path(a.dft).exists() else None

    with open(a.out_csv, "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["x", "q_path"] + [f"branch_{i}_cm-1" for i in range(freq.shape[1])])
        for i in range(freq.shape[0]):
            seg = int(np.searchsorted(ticks, i, side="right") - 1)
            seg = max(0, min(seg, len(labels) - 2))
            frac = (x[i] - x[ticks[seg]]) / max(x[ticks[seg + 1]] - x[ticks[seg]], 1e-12)
            q = f"{labels[seg]}-{labels[seg+1]}:{frac:.4f}"
            wr.writerow([f"{x[i]:.6f}", q] + [f"{v:.4f}" for v in freq[i]])

    summary = {
        "mlip": str(a.mlip),
        "dft": str(a.dft) or None,
        "min_cm1": float(freq.min()),
        "n_imag_lt_minus1": int((freq < -1.0).sum()),
        "gamma_max_cm1": float(freq[0].max()),
        "M_max_cm1": float(freq[ticks[1]].max()),
        "K_max_cm1": float(freq[ticks[2]].max()),
    }
    if dft is not None:
        summary.update({
            "dft_gamma_max_cm1": float(dft[0].max()),
            "dft_M_max_cm1": float(dft[ticks[1]].max()),
            "dft_K_max_cm1": float(dft[ticks[2]].max()),
            "gamma_E2g_delta_cm1": float(freq[0].max() - dft[0].max()),
            "gamma_E2g_rel_err_pct": float((freq[0].max() - dft[0].max()) / dft[0].max() * 100),
        })
    Path(a.out_json).write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    print(json.dumps(summary, indent=2, ensure_ascii=False))

    if a.out_png:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.figure(figsize=(8, 4.6))
        for b in range(freq.shape[1]):
            plt.plot(x, freq[:, b], color="#1f77b4", lw=1.6,
                     label="MLIP (se_e2_a)" if b == 0 else None)
            if dft is not None:
                plt.plot(x, dft[:, b], "--", color="#d62728", lw=1.2,
                         alpha=0.8, label="DFT reference" if b == 0 else None)
        plt.axhline(0, color="gray", lw=0.8)
        plt.xticks(ticks, labels)
        plt.xlim(x[0], x[-1])
        plt.ylabel("Frequency (cm$^{-1}$)")
        plt.title("4x4 Graphene phonon dispersion: se_e2_a MLIP vs DFT")
        plt.legend()
        plt.tight_layout()
        plt.savefig(a.out_png, dpi=160)
        print("wrote", a.out_png)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
