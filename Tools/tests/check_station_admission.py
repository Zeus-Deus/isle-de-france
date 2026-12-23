"""Don't pass browser authority to a warming replacement. No session data in the shared directory."""
from pathlib import Path
import sys,importlib.util,tempfile
path=(Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2])/'Tools/relay'
spec=importlib.util.spec_from_file_location('station',path/'station.py');app=importlib.util.module_from_spec(spec);spec.loader.exec_module(app)
assert hasattr(app,'waiting'), 'takeover available before replacement passes admission'
with tempfile.TemporaryDirectory() as work:
    root=Path(work)
    assert app.waiting(root) and not app.waiting(None)
    (root/'open').touch();assert not app.waiting(root)
    (root/'open').unlink();assert app.waiting(root)
source=(path/'station.py').read_text()
assert 'waiting(admission)' in source and 'super().control(path,data,session)' in source
# The page overrides methods of the installed viewer. When a release changes
# one, every key press fails while the page still loads: compare them here.
if len(sys.argv)>2:
    import ast
    def methods(file):
        return {(f.name,tuple(a.arg for a in f.args.args)) for c in ast.walk(ast.parse(file.read_text())) if isinstance(c,ast.ClassDef)
                for f in c.body if isinstance(f,ast.FunctionDef)}
    stock=dict(methods(Path(sys.argv[2])/'playrelay/viewer/__init__.py'))
    for name,args in methods(path/'station.py'):
        if name!='__init__' and name in stock:assert args==stock[name],(name,args,stock[name])
spec=(path/'station.yaml').read_text()
assert 'ADMISSION_DIR' in spec and ':/admission:ro' in spec and 'SUPERVISED' in spec
assert '${STORE' not in spec and 'adapter.json' not in spec
print('One empty marker; no session store in viewer. Exercise with two actual renders and one tab.')
