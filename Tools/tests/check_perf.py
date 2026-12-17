"""Summarise uncapped frame intervals. Never report a fixed-step capture's nominal FPS."""
from pathlib import Path
import sys,json,numpy as np,csv
for arg in sys.argv[1:]:
    p=Path(arg);j=json.loads((p/'take.json').read_text()); assert j['bench']==1 and not list(p.glob('view*')),'not a real-time test'
    data=list(csv.DictReader((p/'route.csv').open()));assert len(data)==j['frames'] and j['frames']>=240
    assert all(int(x['pending'])==0 for x in data)
    t=np.array([float(i['real_ms']) for i in data[1:]]);sim=np.diff([float(i['world']) for i in data]);assert t.min()>0 and np.abs(np.sum(t)/1000-sim.sum())<.2
    assert np.std(sim)>.00008 and np.mean(np.abs(sim-1/j['rate']))>.002
    stats={'w':j['w'],'h':j['h'],'route':j['route'],'frames':len(t),'sim_seconds':float(sim.sum()),'mean_fps':1000/float(t.mean()),'ms_percentiles':dict(zip(['median','p90','p95','p99','maximum'],map(float,np.percentile(t,[50,90,95,99,100])))),'screen':j['screen'],'ray_tracing':j['ray_tracing'],'lumen_hw':j['hw_lumen']}
    print(p.name,stats);(p/'timing.json').write_text(json.dumps(stats,indent=2))
