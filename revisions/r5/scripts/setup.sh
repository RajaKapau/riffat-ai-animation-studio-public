#!/usr/bin/env bash
set -euo pipefail
if [[ $(id -u) == 0 ]] && command -v apt-get >/dev/null; then
    export DEBIAN_FRONTEND=noninteractive
    apt-get update
    apt-get install -y --no-install-recommends python3 python3-venv ffmpeg ca-certificates libgl1 libegl1 libx11-6 libxi6 libxrender1 libxfixes3 libxxf86vm1 libxkbcommon0 libsm6 libxext6 libxrandr2 libgomp1 libxkbcommon-x11-0 libglib2.0-0
fi
command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null || { echo "Need FFmpeg and ffprobe"; exit 1; }
if ! command -v uv >/dev/null; then
    python3 -m venv .bootstrap
    .bootstrap/bin/python -m pip install --only-binary=:all: uv==0.13.9
    export PATH="$PWD/.bootstrap/bin:$PATH"
fi
# PyPI Blender wheel includes CUDA and OptiX kernels, no desktop or add-ons.
uv venv --allow-existing --python 3.13 .venv
uv pip install --only-binary :all: --python .venv/bin/python -r scripts/requirements.txt
.venv/bin/python -c "import bpy, PIL; assert bpy.app.version==(5,2,6)"
touch .venv/.ready
