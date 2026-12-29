from PIL import Image,ImageDraw,ImageFont
out=Image.new('RGB',(1152,1088),'#152336')
draw=ImageDraw.Draw(out)
for i,f in enumerate([1,25,33,56,69,90,110,120]):
    x,y=(i%4)*288,(i//4)*544
    out.paste(Image.open(f'frame{f}.png'),(x,y))
    draw.text((x+12,y+517),f'CMU 61_01    /    {f:03d}',font=ImageFont.truetype('DejaVuSans.ttf',15),fill='#c2f3ff')
out.save('Contact.jpg',quality=94)
