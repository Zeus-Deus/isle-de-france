"""An editor exit 0 does NOT rule out a default shader fallback."""
from pathlib import Path
import sys,re,json
for s in sys.argv[1:]:
    p=Path(s);content=p.read_text(errors='replace')
    failures=re.findall(r'^.*(?:Failed to compile Material|Default Material will be used|: error: |LogMaterial: Error:|LogShaderCompilers: Error:|Ensure condition failed|Fatal error:|LogCore: Error:|LogPython: Error:).*$',content,re.I|re.M)
    assert not failures,(len(failures),failures[:2])
    # A zero pending-asset count does not cover a ray-tracing pipeline
    # requested by a newly visible mesh. Do not waive a one-frame fallback.
    if 'TAKE start warm=' in content:
        assert content.count('TAKE start warm=')==1
        active=content.split('TAKE start warm=',1)[1]
        assert 'Ray Tracing PSO is not ready' not in active,'fallback after the first real draw'
        assert not re.search('DisableAllScreenMessages|RayTracing.ShowOnScreenWarnings[ :=]+0',content,re.I)
    if p.with_name(p.stem+'-result.json').is_file():
        data=json.loads(p.with_name(p.stem+'-result.json').read_text()); assert data['exit_code']==0 and data['reason']=='ok' and not data['log']['errors'],data['log']
    assert 'LogExit: Exiting.' in content or 'UE_RUN DONE 0' in content,'no clean exit'
    print('No shader fallback or critical errors in',p.name)
