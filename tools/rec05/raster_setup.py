from pathlib import Path
import os
p=Path(os.environ['B'])/'r54c1/render.py'
s=p.read_text()
s=s[:s.index('def get(')]
s=s.replace('home=Path(__file__).parent','home=Path(os.environ["B"])/"r54c1"')
s=s[:s.index('cfg=load_config()')]+'dec=configuration()\n'+s[s.index('def ptr('):]
Path('raster.py').write_text(s)
