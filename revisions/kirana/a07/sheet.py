from PIL import Image,ImageDraw
from pathlib import Path
import sys
sheet=Image.new('RGB',(6*184,350),'#102030')
for i,f in enumerate([16,42,53,83,105,107]):
 sheet.paste(Image.open(Path(sys.argv[1])/('%04d.png'%f)),(i*184+2,28))
 ImageDraw.Draw(sheet).text((i*184+6,6),'A06   F%03d'%f,fill='white')
sheet.save('Worst.png')
sheet=Image.new('RGB',(6*184,350),'#102030')
for i,f in enumerate([15,16,17]):
 for j,d in enumerate([sys.argv[1],'preview']):
  x=(2*i+j)*184+2
  sheet.paste(Image.open(Path(d)/('%04d.png'%f)),(x,28))
  ImageDraw.Draw(sheet).text((x+5,6),'A0%d   F%03d'%(6+j,f),fill='white')
sheet.save('Cross.png')
