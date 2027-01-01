"""Static review boards with identical crops and neutral matte across columns."""
import json
from pathlib import Path
import sys
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair04'))
import review04 as art
from review04 import BG, GOLD, CYAN, MUTED, text, panel, crop

art.NAMES=['A   HAIR-04 B','B   Enhancement','C   Partial rebuild','D   Full rebuild']


def sheet(root,dest,index):
    cfg=json.loads((root/'mapping.json').read_text())
    design=json.loads((root/'design.json').read_text())
    calibrated={row[0]:row for row in cfg['views_render']}
    labels={'front':'Front','left':'Left oblique','right':'Right oblique','back':'Rear',
            'profileR':'Right profile','eyes':'Fringe and eyes','detail':'Face-framing locks',
            'L45':'Left 45°','R45':'Right 45°','L90':'Left profile','R90':'Right profile',
            'Temple':'Temple and side layers','Plait':'Crown and braid',
            'Sweep':'Ponytail layers','Tips':'Taper and fine strands'}
    titles=['Neutral geometry','Reference alignment','Lock detail']
    names=['Neutral','Reference','Detail']
    rows=[[r[0] for r in design['clay']],
          ['front','left','right','profileR','back'],
          ['eyes','detail']+[r[0] for r in design['detail']]][index]
    cols=(['Owner reference'] if index==1 else [])+art.NAMES
    dims=[Image.open(root/'A'/(r+'.png')).size for r in rows]
    stride=max(w for w,h in dims)+12
    W=80+len(cols)*stride
    H=260+sum(58+h for w,h in dims)
    board=Image.new('RGB',(W,H),BG)
    text(board,40,37,'RIFFAT   /   HAIR 05     •     0%d    /    PRIVATE REVIEW'%(index+1),21,GOLD,True)
    text(board,40,94,titles[index],44,bold=True)
    for j,c in enumerate(cols):
        text(board,40+j*stride,163,c,24,CYAN,True)
    y=190
    for name,(w,h) in zip(rows,dims):
        text(board,40,y+22,labels.get(name,name),20,GOLD,True)
        y+=45
        for j,col in enumerate(cols):
            if col.startswith('Owner'):
                _,i,rect,_,_=calibrated[name]
                image=Image.open(root/cfg['views'][i]['image']).convert('RGB')
                tile=crop(image,rect,w,h)
            else:
                tile=panel(root/col[0]/(name+'.png'))
            if tile.size!=(w,h):
                raise ValueError('camera or resolution mismatch')
            board.paste(tile,(40+j*stride+(stride-12-w)//2,y))
        y+=h+13
    note=['Clay override','Approximate cameras   /   HAIR-03 B','HAIR-03 B'][index]
    text(board,40,H-37,'Cycles CPU    /    '+note+'    /    '+cfg.get('credit',''),20,MUTED)
    board.save(dest/(names[index]+'.png'))


if __name__=='__main__':
    root,dest=map(Path,sys.argv[1:3])
    dest.mkdir(exist_ok=True)
    for i in range(3):
        sheet(root,dest,i)
    art.movie(root,dest,json.loads((root/'mapping.json').read_text()),sys.argv[3])
