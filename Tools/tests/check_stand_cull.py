"""Check stand distances before Plant narrows them to float, then int32."""
from pathlib import Path
from types import SimpleNamespace
import json,math,sys,tempfile,unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
import populate


class StandCull(unittest.TestCase):
    def read(self,cull):
        row=dict(mesh='SM_Fern',folder='Plants',cull=cull,shadow=True,trace=False,
                 collision=False,poses=[[1,2,3,0,0,0,1,1,1]])
        with tempfile.TemporaryDirectory() as tmp:
            e=SimpleNamespace(art=Path(tmp),m={'meshes':[{'name':row['mesh']}]})
            (e.art/'placement.json').write_text(json.dumps(dict(stands=[row],solids=[])))
            return populate.read_plan(e)['stands'][0]['cull']

    def test_preserve(self):
        for cull in (0,-0.0,12.25,15500,2147483583,math.nextafter(2147483584.,0.)):
            with self.subTest(cull=cull):
                # Preserve the payload's numeric type and the sign of zero.
                self.assertEqual(repr(self.read(cull)),repr(cull))

    def test_reject(self):
        for cull in (2147483584,2147483647,2147483584.,2147483584.5,2**31,
                     -1,-1e-100,False,True,math.nan,math.inf,-math.inf,1e300,10**400):
            with self.subTest(cull=cull):
                with self.assertRaisesRegex(ValueError,r'^Invalid stand 0 in placement\.json$'):
                    self.read(cull)


if __name__=='__main__':unittest.main(verbosity=2)
