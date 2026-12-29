"""Orthographic hair review. Colour comes from carrier-local surface samples."""
import os
os.environ.update(LIBGL_ALWAYS_SOFTWARE='1',LP_NUM_THREADS='1')
import numpy as np,moderngl as gl,sys
from PIL import Image,ImageDraw,ImageFont
from hair import graph,profile
from pathlib import Path
w=Path(sys.argv[1])
g=dict(np.load(w/'geometry.npz'))
fields={k:dict(np.load(w/f'qc/{k}-field.npz'))for k in 'ABCDE'}
h=fields['A']['ids']
x=g['base'][h]*1000
t,_,_=graph(g,h)
ctx=gl.create_standalone_context(backend='egl')
ctx.enable(gl.DEPTH_TEST)
pr=ctx.program(vertex_shader="""#version 330
in vec3 p,rgb;
out vec3 color, pos;
void main(){
    pos=p; color=rgb;
    gl_Position=vec4(p,1.);
}""",fragment_shader="""#version 330
in vec3 color,pos;
out vec4 outCol;
void main(){
    vec3 n=normalize(cross(dFdx(pos),dFdy(pos)));
    float k=.72+.28*abs(dot(n,normalize(vec3(.25,.55,-.8))));
    outCol=vec4(color*k,1.);
}""")
vb=ctx.buffer(reserve=len(h)*24)
vao=ctx.vertex_array(pr,[(vb,'3f 3f','p','rgb')],index_buffer=ctx.buffer(t.astype('u4')))
s=720
fb=ctx.simple_framebuffer((s,s))
def render(c,a):
    X,Y,Z=(x-[0,4,1600]).T/171
    d=np.deg2rad(a)
    data=np.c_[X*np.cos(d)+Y*np.sin(d),Z,Y*np.cos(d)-X*np.sin(d),c]
    fb.use()
    vb.write(data.astype('f'))
    fb.clear(17/255,27/255,43/255)
    vao.render()
    return Image.frombytes('RGB',(s,s),fb.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((360,360),Image.Resampling.LANCZOS)
def font(n):return ImageFont.truetype('DejaVuSans-Bold.ttf',n)
palette=['#B897FF','#5479CC','#48DDC7','#FFAA58']
def sheet(rows,title,sub,legend,file):
    im=Image.new('RGB',(1280,245+364*len(rows)),'#0D1422')
    pen=ImageDraw.Draw(im)
    pen.text((34,32),'RIFFAT    /    BENTHAM      +      R5.4B.1',fill='#7DE9CA',font=font(18))
    pen.text((32,65),title,fill='white',font=font(42))
    pen.text((34,126),sub,fill='#C0CEE3',font=font(20))
    for i,name in enumerate(legend):
        xx=36+304*i
        pen.rounded_rectangle((xx,176,xx+24,200),6,fill=palette[i])
        pen.text((xx+36,176),name,fill='white',font=font(19))
    for j,(key,text,index) in enumerate(rows):
        y=230+364*j
        pen.text((26,y+124),key,font=font(34),fill='#F5F7FF')
        pen.text((26,y+178),text,font=font(20),fill='#FFAA58')
        colors=np.array([list(bytes.fromhex(h[1:])) for h in palette])[index]/255
        for k,a in enumerate([0,90,180]):im.paste(render(colors,a),(176+k*364,y))
    im.save(w/'Review'/file,quality=95,subsampling=0)
rows=[]
for key,data in fields.items():
    avg=data['avg']; anchor=data['anchor']
    ix=np.where(anchor,0,1+(avg>=1).astype(int)+(avg>=5))
    rows.append((key,f'{100*(avg[~anchor]>=5).mean():.1f}% ≥5',ix))
sheet(rows,'Sebaran gerak rambut','Depan, samping dan belakang   /   Rata-rata jarak lokal per verteks pada 454 frame tanpa putaran',
     ['Akar tertahan','Di bawah 1 mm','1 hingga <5 mm','5 mm atau lebih'],'Coverage.jpg')
q=fields['E']
a=fields['A']
rows=[('A','Bobot',np.where(a['anchor'],0,np.where(a['rigid'],1,np.where(a['avg']<1,2,3))))]
sheet(rows,'Mengapa ada bagian diam?','Bobot kepala dan gerak lokal pada kontrol C-bebas. Titik dihitung pada mesh, termasuk lapisan tersembunyi.',
      ['Akar','Kaku ke kepala','Lentur, <1 mm','Lentur, ≥1 mm'],'Weights.jpg')
rows=[]
for text,field in [('Orbita','correction'),('Pelipis','temple'),('Proyeksi','surface')]:
    f=q[field]
    rows.append(('E',text,np.where(q['anchor'],0,1+(f>=.1).astype(int)+(f>=2))))
sheet(rows,'Lokasi koreksi sebelum bake','Besaran koreksi maksimum. Koreksi dapat mengalihkan arah helai. Warna bukan kedalaman penetrasi.',
      ['Akar','<0,1 mm','0,1 hingga <2 mm','2 mm atau lebih'],'Corrections.jpg')
# Separate sheet makes the hidden scalp protections visible in a through-section.
u=q['shell']
cut=t[np.all(x[t,0]<60,axis=1) & np.all(x[t,1]>-50,axis=1)]
vao=ctx.vertex_array(pr,[(vb,'3f 3f','p','rgb')],index_buffer=ctx.buffer(cut.astype('u4')))
sheet([('E','Potongan',np.where(q['anchor'],0,np.where(u==0,1,np.where(u<.9999,2,3))))],
      'Peredaman lokal','Potongan digital untuk melihat penyangga dalam. Bobot ini hanya mengatur gerak tambahan.',
      ['Akar','Kontrol asli','Transisi','Gerak penuh'],'Support.jpg')
