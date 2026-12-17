"""Prepare mono/stereo CC0 field sounds for the in-game spatial mix."""
from pathlib import Path
import sys,requests,soundfile as sf,numpy as np,scipy.signal as sig
from bs4 import BeautifulSoup
from urllib.parse import urljoin

SRC=['small-waves-and-beach-1-s1446','forest-wind-in-the-trees-s0904','shoes-in-the-water-s0690','feet-on-pebbles-s0839']
PATH=Path(__file__).resolve().parents[2]/'Content/Field'
R=48000

def load(d,i):
    p=d/f'sound{i}.ogg';url=f'https://bigsoundbank.com/{SRC[i]}.html'
    if not p.exists():
        d.mkdir(exist_ok=True,parents=True)
        link=requests.get(url,timeout=25);link.raise_for_status(); page=BeautifulSoup(link.content,'lxml');assert 'CC0' in page.get_text()
        audio=requests.get(urljoin(url,page.select_one('audio source[type*=ogg]')['src']),timeout=90);audio.raise_for_status();p.write_bytes(audio.content)
    x,r=sf.read(p,always_2d=True,dtype='float32');assert r==R
    return x


def cut(x,lo,hi):
    return sig.sosfilt(sig.butter(3,[lo,hi],fs=R,btype='bandpass',output='sos'),x,axis=0).astype('f')


def save(name,x):
    PATH.mkdir(exist_ok=True,parents=True)
    (np.clip(x,-.97,.97)*32767.).astype('<i2').tofile(PATH/(name+'.pcm'))


def loop(x,start,seconds,rms):
    a=x[start*R:(start+seconds+3)*R].copy()
    fade=np.linspace(0,np.pi/2,3*R)[:,None].astype('f')
    a[-3*R:]=a[-3*R:]*np.cos(fade)+a[:3*R]*np.sin(fade)
    a=a[3*R:];return np.tanh(a*(rms/a.std()))


def steps(x,times,wet):
    segments=[]
    for t in times:
        start=int((t-.108)*R);n=R//2;f=np.arange(n)/R
        q=x[start:start+n,0].copy()
        if not wet:
            # Damp the hard click of a pebble and keep the sandy scuff and low heel impact.
            q=cut(q,90,3300)+cut(q,110,740)*1.25
        else:q=cut(q,74,10800)
        envelope=np.minimum(np.clip(f/.034,0,1),np.clip((.47-f)/.25,0,1))**1.5
        q*=envelope
        q=.75*np.tanh(q*(.144/q.std()))
        segments.append(np.stack([q,q],axis=1))
    return np.vstack(segments)

if __name__=='__main__':
    d=Path(sys.argv[1]);ocean=load(d,0)
    save('Swash',loop(cut(ocean,44,15400),28,83,.096))
    wind=load(d,1)[:,0]; wind=np.column_stack([wind,np.roll(wind,R*7)])
    save('Filao',loop(cut(wind,145,11600),61,56,.072))
    save('Wade',steps(load(d,2),[.83,1.81,2.64,3.55,4.4,5.43,6.20,7.24],True))
    save('Grit',steps(load(d,3),[.33,1.,1.90,3.13,4.43,5.,5.82,6.62],False))
