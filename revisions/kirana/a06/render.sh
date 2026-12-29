set -eu
for id in 05 06;do
 file=Kirana06.blend
 if [ "$id" = 05 ];then file=../Kirana05.blend;fi
 blender -b --factory-startup --disable-autoexec "$file" -t 2 --python-exit-code 1 --python-expr 'import bpy as b;s=b.context.scene;s.cycles.device="CPU";s.cycles.samples=2;s.render.resolution_percentage=50' -o "$PWD/$id/####" -a > "$id.log"
done
ffmpeg -loglevel error -y -framerate 30 -i 05/%04d.png -framerate 30 -i 06/%04d.png -filter_complex "hstack,drawtext=text='05':x=8:y=8:fontsize=15:fontcolor=black,drawtext=text='06':x=188:y=8:fontsize=15:fontcolor=black" -pix_fmt yuv420p -crf 15 Poles.mp4
ffmpeg -loglevel error -y -i Poles.mp4 -f framemd5 video.md5
