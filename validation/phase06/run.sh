set -eu
python assets.py
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P seq.py > build.log
blender -b --disable-autoexec Pop.blend -t 2 -o //frames/ -a > render.log
ffmpeg -loglevel error -y -framerate 30 -i frames/%04d.png -i pulse.wav -c:v libx264 -crf 15 -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart T03-Pop.mp4
python qa.py
