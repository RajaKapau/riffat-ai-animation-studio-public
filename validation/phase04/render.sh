set -eu
cd "$(dirname "$0")"
mkdir -p frames
blender -b --factory-startup --disable-autoexec Dance.blend -t 2 -o //frames/ -a >render.log 2>&1
test "$(ls frames/*.png|wc -l)" = 120
ffmpeg -v error -framerate 30 -start_number 1 -i frames/%04d.png -c:v libx264 -threads 2 -crf 15 -pix_fmt yuv420p -movflags +faststart -an T01-Dance.mp4
ffprobe -v error -count_frames -show_streams -of json T01-Dance.mp4 >probe.json
ffmpeg -v error -xerror -i T01-Dance.mp4 -f framemd5 decode.md5
