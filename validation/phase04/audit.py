from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
p=json.load(open('probe.json'))['streams']
assert len(p)==1 and p[0]['nb_read_frames']=='120' and p[0]['avg_frame_rate']=='30/1' and float(p[0]['duration'])==4
hashes=[line.split(',')[-1].strip() for line in open('decode.md5') if not line.startswith('#')]
assert len(set(hashes))==len(hashes)==120
imgs=[Path('frames/%04d.png'%f) for f in range(1,121)]
assert len(set(hashlib.sha256(i.read_bytes()).digest() for i in imgs))==120
sheet=Image.new('RGB',(4*290+24,3*556+86),'#161430');draw=ImageDraw.Draw(sheet)
font=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',n)
draw.text((24,18),'KIRANA    /    SALSA                                  T01     +     UJI 04',font=font(28),fill='#92f4e4')
for j,f in enumerate([1,12,22,31,42,51,61,71,81,91,105,120]):
 x=24+j%4*290;y=76+j//4*556
 sheet.paste(Image.open(Path('decoded')/imgs[f-1].name).resize((279,496),Image.Resampling.LANCZOS),(x,y))
 draw.text((x,y+505),'F %03d     %.2f s'%(f,(f-1)/30),font=font(17),fill='#ffbbcb')
sheet.save('Kontak.jpg',quality=94)
