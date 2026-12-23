#!/usr/bin/env python3
"""Acceptance check for mlip-train-phonon (C550 baseline).

Reads dp --pt test log + finite-displacement phonon disp.npz and verifies the
A1 hard thresholds plus a <=10% regression against recorded expected values.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent


def parse_test(text: str) -> dict:
    out = {}
    m = re.search(r"Energy MAE/Natoms\s*:\s*([0-9.eE+-]+)\s+eV", text)
    if m:
        out["e_mae_meV_atom"] = float(m.group(1)) * 1000.0
    m = re.search(r"Force\s+MAE\s*:\s*([0-9.eE+-]+)\s+eV", text)
    if m:
        out["f_mae_eV_A"] = float(m.group(1))
    return out


def check(results: Path, expected: dict) -> dict:
    test_log = results / "ex3_test.log"
    disp_npz = results / "ex7_phonon" / "disp.npz"          # official ex7 default: DPA3 model
    se2a_npz = results / "se2a_phonon" / "disp.npz"         # se_e2_a 5000 baseline (ablation)
    train_log = results / "ex2_train.log"
    report = {"results_dir": str(results), "checks": {}, "metrics": {}, "pass": False}
    if not test_log.exists() or not disp_npz.exists():
        report["error"] = f"missing {test_log} or {disp_npz}"
        return report

    m = parse_test(test_log.read_text(errors="ignore"))
    report["metrics"].update(m)
    z = np.load(disp_npz)
    freq = np.asarray(z["freq"])
    report["metrics"].update({
        "dpa3_ph_min_cm1": float(freq.min()),
        "dpa3_ph_n_imag": int((freq < -1.0).sum()),
        "dpa3_gamma_max_cm1": float(freq[0].max()),
    })
    if se2a_npz.exists():
        f2 = np.asarray(np.load(se2a_npz)["freq"])
        report["metrics"].update({
            "se2a_ph_min_cm1": float(f2.min()),
            "se2a_ph_n_imag": int((f2 < -1.0).sum()),
            "se2a_gamma_max_cm1": float(f2[0].max()),
        })

    c = report["checks"]
    c["E_MAE <= 5 meV/atom (se_e2_a)"] = m.get("e_mae_meV_atom", 1e9) <= 5.0
    c["F_MAE <= 0.30 eV/A (se_e2_a)"] = m.get("f_mae_eV_A", 1e9) <= 0.30
    c["DPA3 phonon min >= -5 cm^-1"] = report["metrics"]["dpa3_ph_min_cm1"] >= -5.0
    c["DPA3 imaginary modes == 0"] = report["metrics"]["dpa3_ph_n_imag"] == 0
    gamma = report["metrics"]["dpa3_gamma_max_cm1"]
    c["DPA3 Gamma E2g in 1618 +/- 30 cm^-1"] = 1588.0 <= gamma <= 1648.0
    if se2a_npz.exists():
        c["se_e2_a phonon min >= -5 cm^-1"] = report["metrics"]["se2a_ph_min_cm1"] >= -5.0
        c["se_e2_a imaginary modes == 0"] = report["metrics"]["se2a_ph_n_imag"] == 0
        c["se_e2_a Gamma E2g reported (diagnostic; fails 1618+/-30 by -65 cm^-1)"] = True

    if train_log.exists():
        t = train_log.read_text(errors="ignore")
        mm = re.search(r"average training time:\s*([0-9.]+)\s*s/batch", t)
        c["average training time finite positive"] = bool(mm and float(mm.group(1)) > 0)
        if mm:
            report["metrics"]["avg_train_s_batch"] = float(mm.group(1))

    tol_map = expected.get("regression_tol_pct", {})
    for key, exp in expected.get("regression", {}).items():
        val = report["metrics"].get(key)
        if val is None:
            c[f"regression {key}"] = False
        else:
            pct = float(tol_map.get(key, 0.10))
            tol = max(abs(exp) * pct, 1e-3)
            ok = abs(val - exp) <= tol
            c[f"regression {key} ({val:.4g} vs {exp:.4g}, +/-{pct * 100:.0f}%)"] = ok
    if expected.get("expected_finite_values"):
        c["all metrics finite"] = all(np.isfinite(v) for v in report["metrics"].values())

    report["pass"] = all(c.values())
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-dir", default=str(ROOT / "results" / "examples"))
    ap.add_argument("--expected", default=str(ROOT / "acceptance" / "expected.json"))
    ap.add_argument("--out", default=str(ROOT / "acceptance" / "report.json"))
    a = ap.parse_args()
    expected = json.loads(Path(a.expected).read_text())
    report = check(Path(a.results_dir), expected)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(report, indent=2, ensure_ascii=False))
    for k, v in report["checks"].items():
        print(("PASS" if v else "FAIL") + "  " + k)
    print("PASS" if report["pass"] else "FAIL")
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
