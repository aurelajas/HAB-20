#!/bin/bash
# TRELLIS.2 on a fresh RunPod PyTorch pod (A40 48 GB). Official repo + its own setup.sh inside a conda env.
# Usage: nohup bash 01_setup.sh > /workspace/setup.log 2>&1 &
set -x
mkdir -p /workspace && cd /workspace
date; nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
nvcc --version | tail -1; df -h / /workspace | cat
if [ ! -d /workspace/miniconda3 ]; then
  wget -q https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh -O /tmp/mc.sh && bash /tmp/mc.sh -b -p /workspace/miniconda3
fi
source /workspace/miniconda3/etc/profile.d/conda.sh
conda config --set always_yes true
conda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/main 2>/dev/null || true
conda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/r 2>/dev/null || true
[ -d TRELLIS.2 ] || git clone -b main https://github.com/microsoft/TRELLIS.2.git --recursive
cd TRELLIS.2
export CUDA_HOME=${CUDA_HOME:-/usr/local/cuda}
echo "=== STAGE setup.sh start $(date)"
. ./setup.sh --new-env --basic --flash-attn --nvdiffrast --nvdiffrec --cumesh --o-voxel --flexgemm
echo "=== STAGE setup.sh done rc=$? $(date)"
conda activate trellis2
python - <<'PY'
import importlib, torch
print('torch', torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0))
for m in ['flash_attn', 'nvdiffrast', 'cumesh', 'o_voxel', 'flex_gemm', 'trellis2']:
    try:
        importlib.import_module(m); print('OK  ', m)
    except Exception as e:
        print('FAIL', m, repr(e)[:300])
PY
echo "=== SETUP FINISHED $(date)"
