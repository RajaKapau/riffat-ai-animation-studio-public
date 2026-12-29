from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess
D=Path(__file__).resolve().parent
def path(f):
    return D/f'B-216-{f:03}.png'
sheet=Image.new('RGB',(920,856),'#101429')
draw=ImageDraw.Draw(sheet)
font=ImageFont.truetype("DejaVuSans.ttf",15)
for i,f in enumerate([1,27,53,56,69,81,90,120]):
    x,y=10+228*(i%4),8+426*(i//4)
    draw.text((x,y),f'B    /    {f:03d}',font=font,fill='#83ffdc')
    sheet.paste(Image.open(path(f)),(x,y+24))
sheet.save(D/'B-contact.png')
subprocess.run(['ffmpeg','-v','error','-y','-f','image2pipe','-framerate','15','-c:v','png','-i','-','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(D/'B-preview.mp4')],input=b''.join(path(f).read_bytes() for f in range(1,121,2)),check=True)
