set -eu
cd "$(dirname "$0")"
ffmpeg -y -v error -filter_threads 2 -framerate 30 -start_number 1 -i frames/%04d.png -vf 'format=gbrp,bilateral=sigmaS=2:sigmaR=0.14:planes=7' -c:v libx264 -threads 2 -crf 15 -pix_fmt yuv420p -movflags +faststart -an T01-Dance.mp4
ffprobe -v error -count_frames -show_streams -of json T01-Dance.mp4 >probe.json
ffmpeg -y -v error -xerror -i T01-Dance.mp4 -f framemd5 decode.md5
mkdir -p decoded
ffmpeg -y -v error -xerror -i T01-Dance.mp4 -threads 2 decoded/%04d.png
/usr/bin/python3 audit.py
