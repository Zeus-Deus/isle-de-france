"""Review a warmed full-path wall trace and compare it with the original capture.
Aggregate all frames, include initial stalls, and name the explicit path cut separately."""
from pathlib import Path
import sys,json,re,datetime,csv,numpy as np
for arg in sys.argv[1:]:
    p=Path(arg);j=json.loads((p/'take.json').read_text()); assert j['bench']==1 and j['route']=='ramble' and not list(p.glob('view*'))
    dat=list(csv.DictReader((p/'route.csv').open()));a=np.array([[float(i[k]) for k in ('world','real_ms','yaw','pitch','x','y','z')]for i in dat]);t=a[:,0]-a[0,0];assert np.all(np.diff(t)>0)
    prof=[]
    for i,start in enumerate([0,5,10,15,20,25,30,35,40]):
        part=(t>=start)&(t<min(start+5,42));part[0]=False
        if not part.any():continue
        ts=a[part,1];prof.append({'start':start,'n':len(ts),'fps':round(1000/float(ts.mean()),1),'p50_p95_p99_max':np.round(np.percentile(ts,[50,95,99,100]),1).tolist()})
    samples=p.parent/(p.name+'-samples.csv');stats={}
    if samples.exists():
        arr=np.array([[float(k) for k in r[1:]] for r in list(csv.reader(samples.open()))[1:] if len(r)==6]);stats={'n':len(arr),'peak_system_gpu_MiB':float(arr[:,0].max()),'peak_temp':float(arr[:,2].max()),'mean_GPU_pct':float(arr[:,1].mean()),'peak_watts':float(arr[:,-1].max())}
    src=(p.parent/(p.name+'.log')).read_text(errors='replace'); report={'camera_bins':prof,'world_duration':float(t[-1]),'hitches_over_100ms':int((a[1:,1]>100.).sum()),'gpu':stats,'allocation_warnings':src.count('Out of memory on Vulkan')}
    (p/'path.json').write_text(json.dumps(report,indent=2));print(p.name,round(t[-1],1),'s',prof,'GPU',stats,'allocation warnings',report['allocation_warnings'])
