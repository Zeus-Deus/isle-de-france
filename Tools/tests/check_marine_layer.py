"""The level in the editor should carry the same lower marine layer as the game.
Check the saved actor in a new editor process; the value in the recipe alone
would not catch a stale map or a missed set_editor_property write.
"""
from pathlib import Path
import sys,json,re,math
project=Path(__file__).resolve().parents[2]
recipe=(project/'Tools/editor/assemble.py').read_text()
game=(project/'Source/Morne/BeachWalker.h').read_text()
expected=float(re.search(r'float SeaMist=([.0-9]+)f;',game)[1]);declared=float(re.search(r'setp\(mist,fog_density=([.0-9]+),',recipe)[1])
assert 0<expected<=.016 and abs(expected-declared)<1.e-7,('Editor haze differs from game',declared,expected)
if len(sys.argv)>1:
    info=json.loads((Path(sys.argv[1])/'reopen.json').read_text());assert info['map']=='/Game/LeMorne/WestShore.WestShore' and info['lights']==[1,1,1,1]
    actual=info.get('marine_layer',[])
    assert len(actual)==3 and all(math.isclose(a,b,abs_tol=1.e-6) for a,b in zip(actual,[expected,.492,55.])),('Wrong saved marine layer',actual)
    print('Reopened saved atmosphere:',actual)
print('Game and assembly agree on lower haze:',expected)
