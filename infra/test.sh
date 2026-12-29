#!/bin/bash
set -eu
d=$(mktemp -d)
printf 'Synthetic only\n' > "$d/sample"
printf '[{"source":"%s/sample","folder":6,"phase":"test","character":"Synthetic","candidate":"probe","commit":"%s"}]' "$d" "$(git rev-parse HEAD)" >"$d/input"
run() { python3 infra/artifacts.py "$1" "$d/$2" --local "$d/remote" --dest "$d/$3"; }
run plan input .
run upload plan.json .
run upload plan.json .
run verify recovery.json .
run list recovery.json .
run restore recovery.json recovered
cmp "$d/sample" "$(find "$d/recovered" -name sample)"
printf 'corrupt' >> "$(find "$d/remote" -name sample)"
if run verify recovery.json . 2>/dev/null; then exit 1; fi
echo 'Synthetic local round trip and corruption rejection OK'
