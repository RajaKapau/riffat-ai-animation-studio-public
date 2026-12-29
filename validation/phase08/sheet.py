from PIL import Image,ImageDraw,ImageFont
import json
sheet=Image.new('RGB',(1160,800),'#101026');d=ImageDraw.Draw(sheet)
def label(x,y,t,size,color):
 d.text((x,y),t,font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',size),fill=color)
label(24,20,'KIRANA   /   SENJA',32,'#ffe2c6');label(853,30,'T02     •     UJI KAMERA    08',18,'#92effa')
for i,(row,title) in enumerate(zip(json.load(open('shots.json')),['Langkah silang','Telapak terbuka','Detail wajah'])):
 im=Image.open(row['shot']+'.png').convert('RGB');assert im.size==(360,640)
 print(row['shot'],round(row['seconds'],2),im.getextrema(),sum(max(p)==255 for p in im.getdata()))
 x=24+376*i;sheet.paste(im,(x,82));label(x,740,row['shot']+'    '+title,19,'#f3eaff');label(x+292,744,'F %03d'%row['frame'],15,'#92effa')
sheet.save('T02-Senja.png')
