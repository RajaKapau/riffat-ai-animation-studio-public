"""Distinguish exact grid times from D2 integer pose anchors."""
import json,csv,sys
from pathlib import Path
import numpy as np
from retime import mapping

d,w=map(Path,sys.argv[1:3])
beats=json.loads((w/'beats.json').read_text())
maps=json.loads((w/'maps.json').read_text())
cues=json.loads((d.parent/'cues.json').read_text())
turns=maps['A']
labels={'musical_accent':cues['music']['accents'],'offbeat_legacy':cues['music']['beats'],
        'key_pose':[16,87,110,240,350,385,500],**cues['motion']}
grid=np.array([g*30+1 for i,g,*_ in beats['beats']])
labels['beat']=np.rint(grid).astype(int)
with (w/'anchors.csv').open('w') as f:
    tab=csv.writer(f)
    tab.writerow(['frame','cue','inside_D2_turn','A_source_minus_target','B_source_minus_target','C_source_minus_target'])
    for n in sorted(set().union(*labels.values())):
        kinds=[k for k,v in labels.items() if n in v]
        moved=[round(float(mapping([n],p)[0]-n),4) for p in maps.values()]
        in_turn=any(a<=n<=b for a,b,_,_ in turns)
        tab.writerow([n,' '.join(kinds),int(in_turn),*moved])
        if any(moved) and not in_turn:print(n,kinds,moved)
with (w/'beats.csv').open('w') as f:
    tab=csv.writer(f)
    tab.writerow(['index','time_s','grid_frame','nearest_frame','onset_frame','offset_frames','flux','bass','possible_bar_start'])
    for i,g,t,a,b in beats['beats']:
        tab.writerow([i,round(g,6),round(grid[i],4),round(grid[i]),round(t*30+1,4) if t else '',
                      round((t-g)*30,4) if t else '',round(a,5),round(b,6),int(i%4==beats['downbeat_hypothesis'])])
