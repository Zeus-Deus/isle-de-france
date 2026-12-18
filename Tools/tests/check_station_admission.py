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
assert 'waiting(admission)' in source and 'super().control(path,data)' in source
spec=(path/'station.yaml').read_text()
assert 'ADMISSION_DIR' in spec and ':/admission:ro' in spec and 'SUPERVISED' in spec
assert '${STORE' not in spec and 'adapter.json' not in spec
print('One empty marker; no session store in viewer. Exercise with two actual renders and one tab.')
