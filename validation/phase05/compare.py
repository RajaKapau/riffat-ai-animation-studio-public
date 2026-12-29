import json
from PIL import Image,ImageChops,ImageStat
for f,n in [('reference',120),('samples',3)]:
 v,=json.load(open(f+'.json'))['streams']
 print(f,[(k,v.get(k)) for k in 'codec_name pix_fmt color_space color_transfer color_primaries width height r_frame_rate nb_read_frames'.split()])
 assert (v['codec_name'],v['pix_fmt'],v['width'],v['height'],v['r_frame_rate'],int(v['nb_read_frames']))==('h264','yuv420p',360,640,'30/1',n)
grid=Image.new('RGB',(1080,1280))
for i,f in enumerate([1,61,120]):
 a,b=[Image.open(k+str(i+1)+'.png').convert('RGB') for k in ['ref','local']]
 for j,p in enumerate([a,b]):grid.paste(p,(360*i,640*j))
 print(f,'mean absolute error RGB /255',ImageStat.Stat(ImageChops.difference(a,b)).mean)
grid.resize((540,640)).save('pairs.jpg',quality=94)
