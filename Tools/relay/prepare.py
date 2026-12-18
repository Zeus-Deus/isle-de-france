"""Preflight the installed PlayRelay against this game. Never generate a fork.

Default: read-only. With --build, the installed launcher owns the transaction:
prepare managed sources, build, run, verify the live extensions, or roll back.
"""
from pathlib import Path
import argparse,json,subprocess,sys

ROOT=Path(__file__).resolve().parents[2]

def prepare(code,build=False):
    start=[sys.executable,'-IB',str(code.resolve(strict=True))]
    def run(*args):
        reply=subprocess.run([*start,*args],stdout=subprocess.PIPE,text=True)
        if reply.returncode:
            if reply.stdout:print(reply.stdout,file=sys.stderr)
            raise SystemExit(reply.returncode)
        return json.loads(reply.stdout)
    lock=ROOT/'.playrelay/project.json'
    if json.loads(lock.read_text())['mode']!='extension':
        raise SystemExit('Expected the managed Unreal extension. Do not overwrite a custom adapter.')
    if not (ROOT/'.playrelay/extensions/fieldwork.json').is_file():raise SystemExit('Missing game contract')
    if build:
        live=run('run',ROOT,'--compose','--check')
        if not (live['ready'] and live['ticks']>0 and live['game']=='LEMURIA' and 'fieldwork' in live['extensions']
                and live['adapter_release']==live['sync']['framework']):
            raise SystemExit('PlayRelay did not reach the fieldwork player')
        print('Live',live['engine'],'fieldwork verified:',len(live['actions']),'player actions')
    current=run('sync',ROOT,'--check')
    if current['release']!=current['framework'] or current['changes'] or current['local_broker']:
        raise SystemExit('Use the corresponding PlayRelay installation and rebuild before starting the game')
    print('PlayRelay',current['release'],'managed fieldwork,',current['policy'])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('installation',type=Path,help='installed PlayRelay plugin directory')
    parser.add_argument('--build',action='store_true',help='apply stock updates and check live game in a trusted, idle development copy')
    args=parser.parse_args();prepare(args.installation,args.build)
