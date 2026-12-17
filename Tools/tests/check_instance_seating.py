"""Freshly reopened placement, including submerged debris on the new sand.
A count alone won't detect the previous level if the objects only moved a few mm.
"""
from pathlib import Path
import hashlib,sys,json,math
p=Path(sys.argv[1]);plan=p/'placement.json'
mapped=json.loads((p/'reopen.json').read_text());source=json.loads(plan.read_text())
report=mapped.get('seating')
assert report and report.get('plan_sha256')==hashlib.sha256(plan.read_bytes()).hexdigest(),'no in-engine comparison to this exact placement'
assert report['poses']==sum(len(s['poses']) for s in source['stands'])==sum(mapped['counts'].values())
assert report['groups']==sum((len(s['poses'])+799)//800 for s in source['stands'])
assert 0<=report['max_position_cm']<.01 and 0<=report['max_scale']<.0001 and 0<=report['max_quaternion']<.00015,report
print('Native poses, groups, worst location error in mm, rotation component and scale errors:',report['poses'],report['groups'],10*report['max_position_cm'],report['max_quaternion'],report['max_scale'])
