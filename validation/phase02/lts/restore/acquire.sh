set -eu
mkdir -p deps
while read -r digest file; do
 url=https://extensions.blender.org/download/sha256:$digest/$file
 echo "$url"
 if ! test -f "deps/$file"; then
 curl --proto '=https' --max-time 100 -fsS -w '%{http_code}\n' "$url" -o "deps/$file.part" || continue
 echo "$digest  deps/$file.part" | sha256sum -c - && mv "deps/$file.part" "deps/$file"
 fi
done <pins
(cd deps && sha256sum --strict -c ../pins)
