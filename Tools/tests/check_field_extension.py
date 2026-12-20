"""Check stock ownership and the field contract against the installed launcher and (optionally) a running game."""
from pathlib import Path
import sys,asyncio,json,hashlib,subprocess
root=Path(__file__).resolve().parents[2]
code=Path(sys.argv[1]).resolve();sys.path[:0]=[str(code),str(root/'Tools/relay')]
from playrelay.projects import configuration,detect,read_extensions,synchronize
from playrelay.contracts import verify_extensions, actions
from playrelay.version import RELEASE
from playrelay.wire import RelayError
project=detect(root);lock=configuration(project)
assert lock['mode']=='extension', 'legacy custom fork is not a managed game extension'
assert lock['policy']=='follow' and lock['release']==RELEASE and not synchronize(root,action='check')['changes']
for name,sha in lock['files'].items():assert hashlib.sha256((root/name).read_bytes()).hexdigest()==sha,name
manifest=read_extensions(project)
assert len(manifest)==1 and manifest[0]['id']=='fieldwork'
contract={x['name']:x for x in manifest[0]['actions']}
assert manifest[0]['version']==3 and contract.get('signal',{}).get('choices')==['open','first','second','close']
assert set(contract)==set('walk face crouch guide approach interact follow use read signal dive rise gauge lamp light return'.split())
assert set(contract['follow']['choices'])==set('inland shore boat case wheel bottle rail pass reef'.split())
assert contract['approach']['target_kind']=='entity' and contract['approach']['completion']=='completed'
assert contract['interact']['target_kind']=='entity' and contract['face']['target_kind']=='choice'
assert all(contract[name]['target_kind']=='none' for name in 'read use dive rise gauge lamp'.split())
# `look` also accepts an arbitrary bounded yaw:pitch. Do not mark a bearing as a visible actor.
source=(root/'Source/Morne/SurveyRelay.cpp').read_text();web=root/'Tools/relay'
assert 'SupportsFirstPerson()' in source and 'HumanInput(' in source and 'Session.SubmitAudio(' in source
assert 'virtual void FirstPerson('not in source and 'FBase64' not in source
assert 'PlayRelayAuto' not in (web/'game.yaml').read_text() and '-PlayRelayAudio' in (web/'game.yaml').read_text()
assert 'def adapt(' not in (web/'prepare.py').read_text()
print('Verified',RELEASE,'managed files',len(lock['files']),'declared',len(contract),'mode',lock['mode'],lock['policy'])
async def live(path):
    from control import player
    async with player(code,path) as call:
        info=await call('describe');assert info['adapter_release']==RELEASE and info['game']=='LEMURIA'
        assert verify_extensions(manifest,info)==['fieldwork']
        legal=actions(info);assert set(legal)==set(contract)|{'look'}
        assert legal['look']['target'] and 'target_kind' not in legal['look']
        assert {'first_person','frame','audio','events','play','takeover'}<=set(info['capabilities'])
        assert not set(info['capabilities'])&{'tune','sim','profile','inspect','checkpoint'}
        try:verify_extensions([dict(manifest[0],version=manifest[0]['version']+1)],info)
        except RelayError as e:assert e.code=='extension_mismatch'
        else:raise AssertionError('contract mismatch accepted')
        print('Live registration',len(legal),'player actions, video, audio, first person. Mismatched declaration rejected.')
if len(sys.argv)>2:asyncio.run(live(Path(sys.argv[2])))
