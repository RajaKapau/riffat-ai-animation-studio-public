set -eu
sha256sum -c scene.sha256
zip -X -q ../T01-LOCAL.zip Dance.blend scene.sha256 inspect_scene.py sample.sh
unzip -t ../T01-LOCAL.zip
stat -c%s ../T01-LOCAL.zip
sha256sum ../T01-LOCAL.zip
