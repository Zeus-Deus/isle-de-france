"""Do not confuse scaled, clamped world time with a delivered frame rate.
Validate the end-of-draw samples using independent native log clocks. Quantify hitches,
including any frames where the engine capped simulation time, never silently trim them.
"""
from pathlib import Path
import sys,json,re,datetime,csv,numpy as np
for arg in sys.argv[1:]:
    p=Path(arg);j=json.loads((p/'take.json').read_text()); assert j['bench']==1 and not list(p.glob('view*')) and not j['working_hdr'],'not a real-time test'
    data=list(csv.DictReader((p/'route.csv').open()));assert len(data)==j['frames'] and j['frames']>=240
    assert all(int(x['pending'])==0 and int(x['frame'])==k for k,x in enumerate(data))
    tx=(p.parent/(p.name+'.log')).read_text(errors='replace'); assert 'SHORE profile requested' not in tx
    times=re.findall(r'^\[(\d{4}\.\d\d\.\d\d-\d\d\.\d\d\.\d\d:\d{3})\].*?TAKE (?:start warm=|complete \{)',tx,re.M)
    assert len(times)==2,times
    start,end=[datetime.datetime.strptime(t,'%Y.%m.%d-%H.%M.%S:%f') for t in times]
    all_ms=np.array([float(i['real_ms']) for i in data]);sim=np.diff([float(i['world']) for i in data]);t=all_ms[1:]
    assert np.min(all_ms)>0 and np.abs(np.sum(all_ms)/1000-(end-start).total_seconds())<.2,'measurement does not match log timestamps'
    assert np.std(sim)>.00008 and np.mean(np.abs(sim-1/j['rate']))>.002
    assert abs(np.minimum(t,400).sum()/1000-sim.sum())<.2,'unexplained wall/world discrepancy'
    stats={'w':j['w'],'h':j['h'],'route':j['route'],'frames':len(t),'sim_seconds':float(sim.sum()),'wall_seconds':float(t.sum()/1000),'mean_fps':1000/float(t.mean()),'ms_percentiles':dict(zip(['median','p90','p95','p99','maximum'],map(float,np.percentile(t,[50,90,95,99,100])))),'over_33ms':int((t>1000/30).sum()),'over_100ms':int((t>100).sum()),'over_400ms':int((t>400).sum()),'screen':j['screen'],'ray_tracing':j['ray_tracing'],'lumen_hw':j['hw_lumen']}
    print(p.name,stats);(p/'wall.json').write_text(json.dumps(stats,indent=2))
