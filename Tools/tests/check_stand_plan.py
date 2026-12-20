"""Join actual libraries and stop at the editor boundary, before any RPC."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
import json,sys,tempfile,unittest

tools=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(tools/'editor'),str(tools/'expedition')]
import author,assemble,populate
from assets import Assets


class Contact(Exception):pass


class Plan(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.coast=self.root/'coast';self.out=self.root/'joined'
        self.file=self.coast/'placement.json'
        self.row=dict(mesh='SM_Fern',folder='Plants',cull=1200,shadow=True,trace=False,
                      collision=False,poses=[[1,2,3,0,0,0,1,1,1]])
        self.plan=dict(stands=[self.row],solids=['SM_Rock'])
        lib=Assets(self.coast)
        for name in ('SM_Fern','SM_Rock'):
            lib.mesh(name,'M_Stone');(self.coast/(name+'.bin')).write_bytes(b'test mesh')
        lib.commit();self.file.write_text(json.dumps(self.plan,indent=2)+'\n')
        self.extra=self.root/'extra';add=Assets(self.extra);add.texture('T_Leaf');add.commit()
        (self.extra/'T_Leaf.png').write_bytes(b'test texture')

    def test_join(self):
        lib=Assets(self.out);lib.join(self.coast);lib.join(self.extra);lib.commit()
        target=self.out/'placement.json'
        self.assertTrue(target.is_file(),'join dropped the coast placement')
        self.assertEqual(target.read_bytes(),self.file.read_bytes())
        self.assertEqual(set(json.loads((self.out/'manifest.json').read_text())),{'meshes','textures','materials'})
        self.assertTrue((self.out/'T_Leaf.png').is_file())

    def test_in_place(self):
        for directory in (self.coast,self.extra):
            before={p.name:p.read_bytes() for p in directory.iterdir()}
            lib=Assets(directory);lib.join(directory);lib.commit()
            self.assertEqual(before,{p.name:p.read_bytes() for p in directory.iterdir()})
        lib=Assets(self.out);lib.join(self.extra);lib.commit()
        self.assertFalse((self.out/'placement.json').exists())

    def test_conflict(self):
        lib=Assets(self.coast);lib.join(self.coast)
        (self.extra/'placement.json').write_text('{}')
        before=self.file.read_bytes()
        with self.assertRaisesRegex(ValueError,'placement'):lib.join(self.extra)
        self.assertEqual(self.file.read_bytes(),before)
        self.assertFalse(lib.textures or (self.coast/'T_Leaf.png').exists())

    def test_stale(self):
        # A fresh asset-only manifest must not inherit a prior output's plan.
        lib=Assets(self.out);target=self.out/'placement.json';target.write_bytes(self.file.read_bytes())
        with self.assertRaisesRegex(ValueError,'placement'):lib.join(self.extra)
        self.assertEqual(target.read_bytes(),self.file.read_bytes())
        self.assertFalse(lib.textures or (self.out/'T_Leaf.png').exists())

    def enter(self,stage):
        args=SimpleNamespace(art=self.coast,stage=stage,only=None,root=self.root,port=0)
        with patch.object(author,'connect',side_effect=Contact):author.Editor(args)

    def test_admit(self):
        for stage in ('all','scene','verify'):
            with self.assertRaises(Contact):self.enter(stage)
        self.file.unlink()
        for stage in ('assets','textures','materials','meshes','figures'):
            with self.assertRaises(Contact):self.enter(stage)

    def test_veto(self):
        rows=[dict(poses=[]),dict(poses=[[1]*8]),dict(poses=[[1]*8+[0]]),dict(poses=[[1]*8+[float('nan')]]),
              dict(poses=[[True]*9]),dict(mesh='SM_Missing'),dict(folder=''),dict(cull=-1),dict(shadow=1)]
        bad=[None,'{','[]','{}','{"stands":[],"solids":[]}',json.dumps(dict(stands=[self.row])),
             json.dumps(dict(self.plan,solids=['T_Leaf'])),json.dumps(dict(self.plan,solids='SM_Rock'))]
        bad.extend(json.dumps(dict(self.plan,stands=[dict(self.row,**change)])) for change in rows)
        bad.extend(json.dumps(dict(self.plan,stands=[row])) for row in ({},None,{'mesh':'SM_Fern','poses':[[1]*9]}))
        contacted=[]
        for i,raw in enumerate(bad):
            if raw is None:self.file.unlink()
            else:self.file.write_text(raw)
            for stage in ('all','scene','verify'):
                try:self.enter(stage)
                except Contact:contacted.append((stage,i))
                except ValueError as err:self.assertIn('placement',str(err))
                else:self.fail('Invalid placement accepted')
        self.assertFalse(contacted,('contact before placement veto',contacted))

    def test_direct(self):
        self.file.unlink()
        for visit in (assemble.build,populate.reopen):
            e=SimpleNamespace(art=self.coast,m=json.loads((self.coast/'manifest.json').read_text()),
                              lookup=Mock(side_effect=Contact),py=Mock(side_effect=Contact))
            try:visit(e)
            except Contact:self.fail('touched editor without a plan: '+visit.__name__)
            except ValueError as err:self.assertIn('placement',str(err))
            else:self.fail('Missing placement accepted')
            e.lookup.assert_not_called();e.py.assert_not_called()


if __name__=='__main__':unittest.main(verbosity=2)
