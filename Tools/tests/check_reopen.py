"""A disconnected renderer must never carry a human input into a new game."""
from pathlib import Path
import sys,importlib.util
entry=(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parents[2])/'Tools/relay/playtest.py'
spec=importlib.util.spec_from_file_location('playtest',entry);app=importlib.util.module_from_spec(spec);spec.loader.exec_module(app)
assert hasattr(app,'can_reopen'), 'a clean renderer disconnect leaves the viewer unattended'
clean='LEMURIA stream prewarm complete 1\nLEMURIA live admission draws=299 pending=0 clean=24 nonblocking=0\nLogExit: Exiting.'
assert app.can_reopen(clean,0,False,0)
assert not app.can_reopen('',0,False,0)
assert not app.can_reopen(clean,-9,False,0)
assert not app.can_reopen(clean,0,True,0)
assert not app.can_reopen(clean,0,False,1)
for detail in ('LEMURIA late work','VK_ERROR_DEVICE_LOST','Default Material will be used','GPU timeout','Ensure condition failed','Fatal error:','Failed to allocate Device Memory','Ray Tracing PSO is not ready'):
    assert not app.can_reopen(clean+'\n'+detail,0,False,0)
for marker in ('pending=0','clean=24','LogExit: Exiting.','stream prewarm complete 1'):
    assert not app.can_reopen(clean.replace(marker,''),0,False,0)
print('Only one clean unexpected loss can reconnect, never a stop, crash, late work or launch failure.')
