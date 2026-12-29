set -eu
for side in A B; do
 file=p/Dance.blend
 if [ "$side" = B ];then file=Kirana05.blend;fi
 blender -b --factory-startup --disable-autoexec "$file" -t 2 --python-exit-code 1 --python-expr 'import bpy as b;s=b.context.scene;s.cycles.samples=2;s.render.resolution_percentage=50' -o "$PWD/$side/####" -a > "$side.log"
done
ffmpeg -loglevel error -y -framerate 30 -i A/%04d.png -framerate 30 -i B/%04d.png -filter_complex "hstack,drawtext=text='04':x=8:y=8:fontsize=15:fontcolor=black,drawtext=text='05':x=188:y=8:fontsize=15:fontcolor=black" -pix_fmt yuv420p -crf 15 Compare.mp4
ffmpeg -loglevel error -y -i Compare.mp4 -vf "select='eq(n,0)+eq(n,21)+eq(n,40)+eq(n,60)+eq(n,92)+eq(n,119)',tile=3x2:padding=4" -frames:v 1 Sheet.png
