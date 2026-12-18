"""Check every input bit against the actual game decoder and the JS sender, with no engine installation."""
from pathlib import Path
import sys,subprocess,re,json,tempfile
p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
h=(p/'Source/Morne/SurveyRelay.h').read_text();js=(p/'Tools/relay/web/field.js').read_text()
assert 'FromAux(' in h and 'auxiliary('in js,'no standard aux mapping for the human controls'
body=h[h.index('struct FSurveyInput'):h.index('class ISurveyRelay')]
case={'KeyW':'Forward','KeyS':'Back','KeyA':'West','KeyD':'East','KeyE':'Use','KeyN':'Notes','KeyR':'Home','KeyC':'Low','ControlLeft':'Low','ShiftLeft':'Brisk','ShiftRight':'Brisk','Space':'Secondary','KeyQ':'Focus','KeyP':'Guide','KeyG':'Bounce','KeyT':'Hold','BracketRight':'Earlier','BracketLeft':'Later','ArrowLeft':'Left','ArrowRight':'Right','ArrowUp':'Up','ArrowDown':'Down','KeyL':'HitLight','KeyJ':'Resume'}
fn=js[js.index('function auxiliary('):].split('\n}',1)[0]+'\n}'
head=re.search(r'^const bits=.*?;',js,re.M)[0]
run=head+'\n'+fn+'\nconsole.log(JSON.stringify(Object.entries(bits).map(([k,b])=>[k,b&127,auxiliary(b)])));'
values=json.loads(subprocess.check_output(['node','-e',run],text=True));assert set(k for k,_,_ in values)==set(case)
unit='#include <cstdint>\nusing uint32=uint32_t;using uint16=uint16_t;\n'+body+'\nusing K=FSurveyInput;\n'
for key,b,a in values:
    assert 0<=a<=65535 and 0<=b<=127
    unit+='static_assert(('+str(b)+'|K::FromAux('+str(a)+'))==K::'+case[key]+');\n'
for aux,key in [(1,'Low'),(2,'Secondary'),(4,'Brisk'),(8,'Use'),(16,'Focus'),(32772,'Resume|K::Brisk')]:unit+=f'static_assert(K::FromAux({aux})==(K::{key}));\n'
unit+='static_assert(K::FromAux(0)==0);\nint main(){}\n'
subprocess.run(['g++','-std=c++17','-Wall','-Werror','-x','c++','-fsyntax-only','-'],input=unit,text=True,check=True)
assert 'audio:sound.cursor' not in js and 'epoch:'in js and "send('audio'"in js
print(len(values),'keys, both directions, five stock first-person actions and simultaneous return modifier verified.')
