import numpy as np,json,subprocess as sp
from PIL import Image,ImageDraw
file='T03-Pop.mp4'
probe=sp.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',file])
open('probe.json','wb').write(probe)
def decode(args):return sp.check_output(['ffmpeg','-v','error','-xerror','-i',file]+args.split()+['-'])
v=np.frombuffer(decode('-an -pix_fmt rgb24 -f rawvideo'),np.uint8).reshape(-1,640,360,3)
a=np.frombuffer(decode('-vn -f f32le'),'<f4')
assert len(v)==120
e=np.sqrt(np.mean(a[:192000].reshape(-1,48)**2,axis=1))
hits=[]
for i in np.where(e>.045)[0]:
 if not hits or i-hits[-1]>300:hits.append(int(i))
r=v[:,601:631,40:320].astype(float)
score=((r[:,:, :,1]>170)&(r[:,:,:,0]<110)).sum((1,2))
peaks=[i for i in range(1,119) if score[i]>score[i-1] and score[i]>score[i+1] and score[i]>500]
c=json.load(open('config.json'));b=c['beats']
delta=(np.array(peaks)*1000/30-hits).round(3)
margin=np.min(np.array(json.load(open('bounds.json')))[:,1:3],axis=0)
x,y=np.floor((.5-(.5-margin)*c['scale'])*[360,640]).astype(int)
sheet=Image.new('RGB',(720,1360),'#1c083a')
for i in range(120):
 mask=np.asarray(Image.open('fx/%03d.png'%i))[:,:,3]
 assert not mask[y:640-y,x:360-x].any()
for j,i in enumerate(sum(([z,z+8] for z in b),[])):
 X=j%4*180;Y=j//4*340
 sheet.paste(Image.fromarray(v[i]).resize((180,320)),(X,Y))
 ImageDraw.Draw(sheet).text((X+6,Y+322),'F%03d   %s'%(i,'HIT' if i in b else '+8'),'white')
sheet.save('Sheet.jpg',quality=93)
result=dict(frames=len(v),samples=len(a),peakDBFS=float(20*np.log10(abs(a).max())),hits_ms=hits,fx_frames=peaks,visual_minus_audio_ms=delta.tolist(),safe_px=[int(x),int(y)],meter_px=score.tolist())
print(str(result)[:380]);json.dump(result,open('qa.json','w'),indent=2)
assert peaks==b and max(abs(delta))<1000/30 and abs(a).max()<.5
