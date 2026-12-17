"""Collect a set of real route views for manual inspection. No tone or colour edits."""
from pathlib import Path
import argparse,sys,csv,json
from proof import contact
ap=argparse.ArgumentParser();ap.add_argument('dest',type=Path);ap.add_argument('takes',type=Path,nargs='+');ap.add_argument('--width',type=int,default=760);ap.add_argument('--cols',type=int,default=2)
a=ap.parse_args();images=[]
for p in a.takes:
    row=next(csv.DictReader((p/'route.csv').open()));m=json.loads((p/'take.json').read_text());assert not m['bench'];r=m['route']
    label=f"{p.name}  ·  {r}    /    {float(row['yaw']):.1f}°   {float(row['pitch']):.1f}°    /    sun {float(row['sun']):.1f}°"
    images.append((p/'view_00000.png',label))
assert not a.dest.exists();contact(images,a.dest,a.width,a.cols)
print('Review board',a.dest,len(images),'images')
