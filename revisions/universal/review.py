"""Render the two numerical meshes with the same fixed local view via software EGL."""
from pathlib import Path
import os
import subprocess
import sys

import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from motion_fixture import FPS, STOP, norm

BG, PANEL, INK, MUTED = '#091321', '#101f33', '#f2f7ff', '#a6bbd3'
CYAN, AMBER = '#54e6d6', '#ffae67'
SIZE = 352
FONT = Path('/usr/share/fonts/truetype/dejavu')


def renderer(v, t):
    os.environ['LIBGL_ALWAYS_SOFTWARE'] = '1'
    os.environ['MESA_SHADER_CACHE_DISABLE'] = 'true'
    ctx = gl.create_standalone_context(backend='egl')
    print(ctx.info['GL_RENDERER'])
    ctx.enable(gl.DEPTH_TEST)
    fb = ctx.simple_framebuffer((2*SIZE, 2*SIZE))
    fb.use()
    program = ctx.program(vertex_shader="""#version 330
        in vec3 p, n, base;
        out vec3 normal, rest;
        out float d;
        void main(){
            vec3 right=vec3(.96,.28,0), up=vec3(-.0392,.1344,.99015);
            mat3 view=transpose(mat3(right,up,cross(right,up)));
            normal=view*n; rest=base; d=length(p-base)/.14;
            gl_Position=vec4((view*p)*vec3(.86,.86,-.5),1);
        }""", fragment_shader="""#version 330
        in vec3 normal,rest;
        in float d;
        out vec4 color;
        void main(){
            vec3 n=normalize(normal), r=normalize(rest);
            vec3 teal=vec3(.19,.88,.79), gold=vec3(1.,.60,.23);
            vec3 c=mix(vec3(.2,.32,.68),teal,smoothstep(0,.45,d));
            c=mix(c,gold,smoothstep(.45,1.,d));
            vec2 uv=vec2(atan(r.x,-r.y),asin(r.z))*3.81972;
            vec2 grid=abs(fract(uv+.5)-.5)/max(fwidth(uv),vec2(.001));
            c*=.94+.45*dot(n,normalize(vec3(-.6,.6,.5)));
            c+=.21*(1.-smoothstep(.25,1.3,min(grid.x,grid.y)));
            c+=.38*pow(1.-abs(n.z),3.)+.48*pow(max(0.,dot(n,normalize(vec3(-.35,.42,.85)))),48.);
            color=vec4(c,1);
        }""")
    buf = ctx.buffer(reserve=len(v)*36)
    vao = ctx.vertex_array(program, [(buf, '3f 3f 3f', 'p','n','base')],
                           ctx.buffer(t.astype('i4').tobytes()))

    def draw(p):
        n = np.zeros_like(v)
        a,b,c = p[t.T]
        face = np.cross(b-a,c-a)
        for col in t.T:
            np.add.at(n, col, face)
        buf.write(np.column_stack((p, n/norm(n)[:,None], v)).astype('f4').tobytes())
        fb.clear(16/255,31/255,51/255)
        vao.render()
        image = Image.frombytes('RGB', fb.size, fb.read(components=3))
        return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((SIZE,SIZE),Image.Resampling.LANCZOS)
    return draw


def review(folder):
    data = dict(np.load(folder/'review.npz'))
    v = data['vertices']
    render = renderer(v, data['faces'])
    track = data['controls']
    length = len(track)
    panels = [data[k] for k in ('legacy', 'adaptive')]
    peaks = [norm(seq-v).max(axis=1) for seq in panels]
    still = np.argmax(peaks[1])
    pipe = subprocess.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24',
                             '-s','1280x720','-framerate',str(FPS),'-i','-', '-c:v','libx264',
                             '-crf','16','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',
                             folder/'comparison.mp4'],stdin=subprocess.PIPE)
    def frame(i):
        image = Image.new('RGB',(1280,720),BG)
        pen = ImageDraw.Draw(image)
        def label(x,y,title,size=18,color=INK,bold=False):
            name = 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
            pen.text((x,y),title,font=ImageFont.truetype(str(FONT/name),size),fill=color)
        label(36,18,'RIFFAT    /    DEV 02     +     UJI SINTETIS',15,CYAN,True)
        label(34,43,'Respons elastis dalam ruang lokal',32,INK,True)
        label(1012,28,'TRANSLASI + ROTASI' if i < STOP else 'PEMULIHAN',16,AMBER,True)
        label(1012,53,f'{i/FPS:.2f} s     /     {i+1:03d}  dari  {length}',17)
        for x in (32,442,852):
            pen.rounded_rectangle((x,104,x+394,550),18,PANEL)
        for k,(x,title) in enumerate([(32,'F  /  Sebelumnya'),(442,'Adaptif  /  Kandidat B')]):
            label(x+20,122,title,21,INK,True)
            image.paste(render(panels[k][i]),(x+21,155))
            label(x+20,512,f'Pergeseran puncak    {peaks[k][i]*100:5.2f}% R',17,MUTED)
        label(872,122,'Jejak dua penggerak',21,INK,True)
        label(872,156,'Posisi relatif terhadap titik diam',16,MUTED)
        for a,col in enumerate([CYAN,AMBER]):
            cx,cy = 956+a*185,300
            pen.line((cx-80,cy,cx+80,cy),'#38516a')
            pen.line((cx,cy-80,cx,cy+80),'#38516a')
            label(cx+66,cy+4,'X',13,MUTED)
            label(cx+6,cy-80,'Z',13,MUTED)
            pts = track[:i+1,a]
            path = np.c_[cx+540*pts[:,0],cy-540*pts[:,2]]
            if i:
                pen.line(list(map(tuple,path)),fill='#39536f',width=2)
                pen.line(list(map(tuple,path[-16:])),fill=col,width=3)
            u,w = path[-1]
            pen.ellipse((u-6,w-6,u+6,w+6),fill=col)
            label(cx-26,392,'Kiri' if not a else 'Kanan',16,col,True)
            label(cx-59,420,f'Y  {pts[-1,1]*100:+5.1f}% R',16,MUTED)
        label(874,462,'Skala warna   /   jarak dari posisi awal',15,MUTED)
        for j in range(321):
            rgb = [int(np.interp(j,[0,144,320],p)) for p in [(51,48,255),(82,224,153),(173,201,59)]]
            pen.line((880+j,491,880+j,499),tuple(rgb))
        label(879,506,'0',15)
        label(1160,506,'14% R',15)
        label(34,578,'PUNCAK',15,MUTED,True)
        label(34,608,'F',17,AMBER,True)
        label(34,635,'Adaptif',17,CYAN,True)
        xx = np.linspace(152,1238,length)
        for y in (576,620,664):
            pen.line((152,y,1238,y),'#24374d')
        for seq,col in zip(peaks,[AMBER,CYAN]):
            pen.line(list(zip(xx,664-620*seq)),col,3)
        pen.line((xx[i],571,xx[i],669),INK,2)
        label(152,678,'0 s',14,MUTED)
        label(xx[STOP]-35,678,'3 s  /  berhenti',14,MUTED)
        label(1214,678,'5 s',14,MUTED)
        return image

    with pipe:
        for i in range(length):
            image = frame(i)
            pipe.stdin.write(image.tobytes())
            if i == still:
                image.save(folder/'distribution.png')
    if pipe.returncode:
        raise RuntimeError('FFmpeg encode failed')


if __name__ == '__main__':
    review(Path(sys.argv[1]))
