"""Local launch must use the installed MCP and the real offscreen game; no credential URLs."""
from pathlib import Path
import sys,subprocess,os,importlib.util
import errno,socket
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
relay=root/'Tools/relay';entry=relay/'playtest.py'
assert entry.is_file(),'no reproducible local browser launcher'
spec=importlib.util.spec_from_file_location('playtest',entry);app=importlib.util.module_from_spec(spec);spec.loader.exec_module(app)
for i in ('a','field','climb-1','9'*24):assert app.valid_slot(i)
for i in ('','x'*25,'a?','/here','../file','a b','a\n','a:b'):assert not app.valid_slot(i)
for n in (0,-1,22,80,65536):
    try:app.checked_port(n)
    except ValueError:pass
    else:raise AssertionError(n)
for port in (1024,8080,65535):assert app.checked_port(port)==port
# Have the station close first, leaving its accepted socket in TIME_WAIT.
with ThreadingHTTPServer(('127.0.0.1',0),BaseHTTPRequestHandler) as station:
    address=('127.0.0.1',station.server_port)
    try:app.probe_port(address[1])
    except OSError as e:assert e.errno==errno.EADDRINUSE
    else:raise AssertionError('live station port accepted')
    with socket.create_connection(address,timeout=2) as client:
        with station.socket.accept()[0] as peer:peer.shutdown(socket.SHUT_WR)
        assert client.recv(1)==b''
app.probe_port(address[1])
with ThreadingHTTPServer(address,BaseHTTPRequestHandler):pass
for name in ('game','station'):
    spec=(relay/(name+'.yaml')).read_text();assert 'read_only: true'in spec and 'cap_drop: [ALL]' in spec and 'no-new-privileges:true' in spec
    assert ':privileged' not in spec and 'privileged: true' not in spec and '/sys/fs/cgroup' not in spec and '/dev:/' not in spec
    assert 'network_mode: host' in spec and 'DISPLAY' not in spec
    assert ('${ADAPTER:?' in spec)==(name=='game') and ('${HUMAN:?' in spec)==(name=='station')
source=entry.read_text();assert '127.0.0.1' in source and '0.0.0.0' not in source and 'PlayRelayAuto' not in source
assert 'control' in source and 'prepare' in source and 'compose' in source
assert 'http://127.0.0.1:' in source and '?token' not in source
assert 'LemuriaSlot=' in (relay/'game.yaml').read_text()
print('Bounded slot and port, development-only native game, local station, separate roles.')
