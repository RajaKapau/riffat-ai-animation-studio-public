#!/usr/bin/env bash
set -eu
: "${OIDN:?Set OIDN to the verified oidnDenoise executable}"
export MAGICK_THREAD_LIMIT=2
tmp=$(mktemp -d)
trap 'rm -f "$tmp/i.pfm" "$tmp/o.pfm" "$tmp/log" && rmdir "$tmp"' EXIT
for f in "$@";do
 dest=soft/$f;mkdir -p "$(dirname "$dest")"
 if [[ -f "$dest" ]];then continue;fi
 magick "$f" -alpha off -set colorspace RGB -endian LSB "$tmp/i.pfm"
 "$OIDN" --device cpu --threads 3 --ldr "$tmp/i.pfm" --srgb -o "$tmp/o.pfm" -q high > "$tmp/log"
 magick "$tmp/o.pfm" -set colorspace sRGB -depth 8 "$dest"
done
