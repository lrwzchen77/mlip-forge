#!/usr/bin/env bash
# One-command reproduction of the mlip-train-phonon regression sample on C550.
# Usage:
#   bash scripts/run_all.sh                 # full retrain (~90 s on C550)
#   bash scripts/run_all.sh --check-only    # reuse existing logs/weights and check acceptance
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$HERE/.." && pwd)"
CAMP_ROOT="${CAMP_ROOT:-/data/mlip_work/camp}"
source "$HERE/env.sh"

EX="$CAMP_ROOT/examples"
WORK_DATA="$CAMP_ROOT/data"

if [ ! -e "$WORK_DATA" ]; then
  mkdir -p "$(dirname "$WORK_DATA")"
  ln -sfn /mnt/moark-models/wintercamp-2027/03-atomistic-simulation/03-atomistic-simulation/data "$WORK_DATA"
fi

if [[ "${1:-}" != "--check-only" ]]; then
  echo "=== ex0 environment ==="
  (cd "$EX/ex0_env" && bash run.sh && python3 check.py)

  echo "=== ex1 data ==="
  (cd "$EX/ex1_data" && bash run.sh && python3 check.py)

  echo "=== ex2 train se_e2_a 5000 steps ==="
  (cd "$EX/ex2_train" && time bash run.sh)

  echo "=== ex3 freeze + dp test ==="
  (cd "$EX/ex3_freeze_test" && bash run.sh && python3 check.py)

  echo "=== ex7 phonon ==="
  (cd "$EX/ex7_phonon" && bash run.sh && python3 check.py)

  echo "=== collect acceptance inputs ==="
  mkdir -p "$REPO_ROOT/results/examples/ex7_phonon"
  cp -f "$EX/ex3_freeze_test/work/test.log" "$REPO_ROOT/results/examples/ex3_test.log"
  cp -f "$EX/ex2_train/work/train.log" "$REPO_ROOT/results/examples/ex2_train.log"
  cp -f "$EX/ex2_train/work/lcurve.out" "$REPO_ROOT/results/examples/ex2_lcurve.out"
  cp -f "$EX/ex7_phonon/work/disp.npz" "$REPO_ROOT/results/examples/ex7_phonon/disp.npz"
  cp -f "$EX/ex7_phonon/work/disp.csv" "$REPO_ROOT/results/examples/ex7_phonon/disp.csv" 2>/dev/null || true
  python3 "$REPO_ROOT/scripts/analyze_phonon.py" \
    --mlip "$EX/ex7_phonon/work/disp.npz" \
    --dft "$WORK_DATA/dft/reference/phonon_hex4g/disp.npz" \
    --out-csv "$REPO_ROOT/results/examples/disp.csv" \
    --out-json "$REPO_ROOT/results/examples/phonon_summary.json" \
    --out-png "$REPO_ROOT/figs/fig_disp_vs_dft.png"
  cp -f "$REPO_ROOT/results/examples/disp.csv" "$REPO_ROOT/results/examples/ex7_phonon/disp.csv"

  echo "=== se_e2_a own phonon (ex7 default uses DPA3, so recompute explicitly) ==="
  SE2A="$REPO_ROOT/results/examples/se2a_phonon"
  mkdir -p "$SE2A/work"
  dp --pt freeze -c "$EX/ex2_train/work/model.ckpt-5000.pt" -o "$SE2A/work/frozen.pth"
  (cd "$SE2A/work" && \
    python3 "$EX/ex7_phonon/dp_phi_hex.py" --model frozen.pth --N 4 --a0 2.4670 --disp 0.04 --tag phihex --device cuda && \
    python3 "$EX/ex7_phonon/hex_disp.py" --tag phihex --N 4 --out disp.npz --nq 61)
  cp -f "$SE2A/work/disp.npz" "$SE2A/disp.npz"
  python3 "$REPO_ROOT/scripts/analyze_phonon.py" \
    --mlip "$SE2A/disp.npz" \
    --dft "$WORK_DATA/dft/reference/phonon_hex4g/disp.npz" \
    --out-csv "$SE2A/disp.csv" \
    --out-json "$SE2A/phonon_summary.json"
fi

echo "=== skill acceptance ==="
python3 "$REPO_ROOT/skills/mlip-train-phonon/accept.py" \
  --results-dir "$REPO_ROOT/results/examples" \
  --expected "$REPO_ROOT/acceptance/expected.json" \
  --out "$REPO_ROOT/acceptance/report.json"
