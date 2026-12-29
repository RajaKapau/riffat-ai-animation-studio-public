"""Camera-local moving porcelain shutters. Same vertices for raster and native."""
import json
from pathlib import Path
windows=json.loads(Path(__file__).with_name('profile.json').read_text())['mask']
palette=['F4EEF6','C8C2E3','FFF9F1','8C83B3']
def cards(f):
    yield 0,(-1,-1,2,2)
    for a,b,d in windows:
        if a-4<=f<=b+4:
            for delta,col in [(0,1),(2,3),(2.6,2)]:
                if col==1:
                    lead=min(1.25,(f-a+3)/2.9);trail=max(-.1,(f-b)/3)
                else:
                    lead=1.26*(f-a+2)/(b-a+2)-(.045 if col==2 else 0)
                    trail=max(-.1,(f-b)/3)
                yield col,(trail,-1,lead,2) if d=='right' else (-1,1-lead,2,1-trail)
            return
    for col in [1,3,2]:yield col,(-3,-3,-2,-2)
