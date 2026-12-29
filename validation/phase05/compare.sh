set -eu
v=../ref/T01-Dance.mp4
ffprobe -v error -count_frames -show_streams -of json "$v" > reference.json
ffmpeg -v error -xerror -i "$v" -vf "select='eq(n,0)+eq(n,60)+eq(n,119)'" -fps_mode passthrough ref%01d.png
printf "file 'samples/%s.png'\n" 0001 0061 0120 >list.txt
ffmpeg -v error -xerror -f concat -i list.txt -filter_threads 2 -vf 'format=gbrp,bilateral=sigmaS=2:sigmaR=0.14:planes=7' -c:v libx264 -threads 2 -crf 15 -pix_fmt yuv420p -r 30 -frames:v 3 -an samples.mp4
ffprobe -v error -count_frames -show_streams -of json samples.mp4 > samples.json
ffmpeg -v error -xerror -i samples.mp4 local%d.png
python compare.py
