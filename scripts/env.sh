#!/usr/bin/env bash
# C550 / MACA environment for topic 03 MLIP trial run.
export HOME=/root
export MACA_PATH=/opt/maca
export PATH=/data/mlip_work/venv/bin:/opt/conda/bin:/opt/conda/condabin:/opt/maca/mxgpu_llvm/bin:/opt/maca/ompi/bin:/opt/maca/ucx/bin:/opt/mxdriver/bin:$PATH
export LD_LIBRARY_PATH=/opt/maca/lib:/opt/maca/ompi/lib:/opt/maca/ucx/lib:/opt/mxdriver/lib:${LD_LIBRARY_PATH:-}
export LIBRARY_PATH=/opt/mxdriver/lib:${LIBRARY_PATH:-}
export TORCHDYNAMO_DISABLE=1
export TORCH_ALLOW_TF32_CUBLAS_OVERRIDE=1
export TORCHINDUCTOR_CACHE_DIR=/data/mlip_work/torchinductor_cache
export HF_ENDPOINT=https://hf-mirror.com
export HF_HOME=/data/mlip_work/hf_home
export DATA_ROOT="${DATA_ROOT:-/mnt/moark-models/wintercamp-2027/03-atomistic-simulation/03-atomistic-simulation/data/dft}"
