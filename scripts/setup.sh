#!/usr/bin/env bash
# Build the two C550 virtual environments documented in docs/环境与卡点记录.md.
set -euo pipefail
source "$(dirname "$0")/env.sh"

# 1) GPU training env: deepmd-kit 3.1.2 matches C550's torch 2.8 C++ ABI
if [ ! -x /data/mlip_work/venv/bin/python ]; then
  /opt/conda/bin/python -m venv --system-site-packages /data/mlip_work/venv
fi
/data/mlip_work/venv/bin/pip install -q -U pip
/data/mlip_work/venv/bin/pip install -q 'deepmd-kit==3.1.2' mpich ase pymatgen

# 2) CPU env for DPA4 .pt2 freeze / inference: torch 2.11 + deepmd-kit 3.2.0
if [ ! -x /data/mlip_work/venv_dpa/bin/python ]; then
  /opt/conda/bin/python -m venv /data/mlip_work/venv_dpa
fi
/data/mlip_work/venv_dpa/bin/pip install -q -U pip
/data/mlip_work/venv_dpa/bin/pip install -q torch==2.11.0 --index-url https://download.pytorch.org/whl/cpu
/data/mlip_work/venv_dpa/bin/pip install -q 'deepmd-kit==3.2.0' e3nn mpich ase pymatgen

echo "=== verify ==="
/data/mlip_work/venv/bin/python -c 'import deepmd, torch; from deepmd.pt.cxx_op import ENABLE_CUSTOMIZED_OP; print("GPU:", deepmd.__version__, torch.__version__, ENABLE_CUSTOMIZED_OP)'
/data/mlip_work/venv_dpa/bin/python -c 'import deepmd, torch; from deepmd.pt.cxx_op import ENABLE_CUSTOMIZED_OP; print("CPU/DPA4:", deepmd.__version__, torch.__version__, ENABLE_CUSTOMIZED_OP)'

# Shared course data symlink
mkdir -p /data/mlip_work
ln -sfn /mnt/moark-models/wintercamp-2027/03-atomistic-simulation/03-atomistic-simulation/data /data/mlip_work/data
