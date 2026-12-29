#!/usr/bin/env bash
set -euo pipefail
[[ $(uname -sm) == 'Linux x86_64' ]] || { echo "Use Linux x86_64"; exit 1; }
if [[ $(id -u) == 0 ]] && command -v apt-get >/dev/null; then
    export DEBIAN_FRONTEND=noninteractive
    apt-get update
    apt-get install -y --no-install-recommends python3 python3-venv ffmpeg ca-certificates curl xz-utils libgl1 libegl1 libx11-6 libxi6 libxrender1 libxfixes3 libxxf86vm1 libxkbcommon0 libsm6 libxext6 libxrandr2 libgomp1
fi
python3 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: -r scripts/requirements.txt
base=blender-4.3.2-linux-x64
if [[ -x ".tools/$base/blender" ]]; then exit 0; fi
if blender --version 2>/dev/null | grep '^Blender 4\.3\.2$' >/dev/null; then exit 0; fi
mkdir -p .tools
cd .tools
url=https://download.blender.org/release/Blender4.3
curl -fSL --retry 3 "$url/blender-4.3.2.sha256" -o blender.sha256
awk -v n="$base.tar.xz" '$2==n || $2=="*"n {print $1 "  " n}' blender.sha256 > linux.sha256
test "$(wc -l <linux.sha256)" = 1
curl -fSL --retry 3 "$url/$base.tar.xz" -o "$base.tar.xz"
sha256sum -c linux.sha256
tar -xf "$base.tar.xz"
