"""Generate aligned contact sheets and corresponding telemetry for visual review. No grading."""
from pathlib import Path
import sys,json,argparse,csv
from PIL import Image,ImageDraw,ImageFont
from fractions import Fraction

def contact(pics,out,w=640,cols=2):
    h=round(w*9/16);rows=(len(pics)+cols-1)//cols
    frame=Image.new('RGB',(cols*w,rows*(h+26)),(20,21,21));draw=ImageDraw.Draw(frame);font=ImageFont.load_default(size=15)
    for i,(path,label) in enumerate(pics):
        x,y=i%cols*w,i//cols*(h+26)
        with Image.open(path) as a:
            a.thumbnail((w,h),Image.Resampling.LANCZOS);frame.paste(a,(x,y))
        draw.text((x+10,y+h+4),str(label),fill=(234,235,230),font=font)
    frame.save(out,quality=95,subsampling=0)

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('take',type=Path);a.add_argument('output',type=Path);a.add_argument('indices',nargs='+',type=int);a.add_argument('--width',type=int,default=540);a.add_argument('--cols',type=int,default=3);args=a.parse_args()
    p=args.take;meta=json.loads((p/'take.json').read_text());tracks=list(csv.DictReader((p/'route.csv').open()));pics=[]
    for i in args.indices:
        f=tracks[i];assert i==int(f['frame']);pics.append((p/f'view_{i:05d}.png',f"{i/meta['rate']:.2f} s   /   {i:04d}   {f['key']}"))
    contact(pics,args.output,args.width,args.cols)
