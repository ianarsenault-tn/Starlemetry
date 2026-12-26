"""Check a trusted local Windows release and its staged phone bundle. Never contacts a live MFD."""
import argparse, gzip, hashlib, os, shutil, socket, subprocess, sys, time, urllib.request
from contextlib import contextmanager
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PY=[sys.executable,'-B','-u']

def require(ok,reason):
    if not ok:raise SystemExit('PREREQUISITE: '+reason)

@contextmanager
def emulator(wrangler,folder,env):
    origin='http://127.0.0.1:52789'
    for port in [52789,52890]:
        with socket.socket() as s:
            require(s.connect_ex(('127.0.0.1',port))!=0,f'Close the previous local emulator on port {port}.')
    args=['node',str(wrangler),'dev','--local','--var','EMULATOR:1','--ip','127.0.0.1',
          '--port','52789','--inspector-port','52890','--config','pairing/wrangler.jsonc',
          '--persist-to',str(folder/'state'),'--show-interactive-dev-session=false']
    settings=dict(env,WRANGLER_SEND_METRICS='false',WRANGLER_LOG='warn',WRANGLER_LOG_PATH=str(folder))
    with subprocess.Popen(args,env=settings,cwd=ROOT,stdin=subprocess.DEVNULL) as proc:
        try:
            local=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            for _ in range(100):
                if proc.poll() is not None:raise RuntimeError('Local Wrangler stopped before startup')
                try:
                    with local.open(origin+'/',timeout=2) as r:
                        if r.status==200:break
                except OSError:pass
                time.sleep(.3)
            else:raise RuntimeError('Timed out waiting for local Wrangler')
            for pattern in ('atlas-*.js','thumbs-*.json'):
                assets=sorted((ROOT/'pairing/public').glob(pattern))
                require(assets,'Missing '+pattern)
                for asset in assets:
                    verify_asset(local,origin,asset)
            yield
        finally:
            if proc.poll() is None:
                # Wrangler launches a workerd child. Stop only this disposable tree.
                subprocess.run(['taskkill.exe','/PID',str(proc.pid),'/T','/F'],check=True,stdout=subprocess.DEVNULL)

def verify_asset(local,origin,asset):
    req=urllib.request.Request(origin+'/'+asset.name,headers={'Accept-Encoding':'gzip'})
    with local.open(req,timeout=10) as r:
        data=r.read()
        assert 'immutable' in r.headers['Cache-Control'] and r.headers['Content-Encoding']=='gzip'
        body=gzip.decompress(data)
        assert body==asset.read_bytes()
        assert asset.stem.split('-')[-1]==hashlib.sha256(body).hexdigest()
        print('PASS emulator compressed',asset.suffix,len(data),'bytes from',asset.stat().st_size,flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path,help='Local ZIP with adjacent .zip.sha256 file')
    parser.add_argument('--wrangler',type=Path,default=ROOT/'pairing/node_modules/wrangler/bin/wrangler.js')
    args=parser.parse_args()
    require(os.name=='nt','Run on Windows for the self-contained launcher and remembered-device storage.')
    require(__debug__ and not os.getenv('PYTHONOPTIMIZE'),'Run Python with assertions enabled.')
    require(sys.version_info>=(3,11),'Python 3.11 or newer')
    require(shutil.which('node') and args.wrangler.is_file(),'Install Node and pass --wrangler PATH to Wrangler 4 bin/wrangler.js.')
    try:
        from playwright.sync_api import sync_playwright
        import portable
        from integration import CHROME,VERSION
    except ImportError as e:require(False,str(e))
    archive=(args.archive or portable.DEFAULT_ARCHIVE).resolve()
    require(archive.is_file() and archive.with_suffix('.zip.sha256').is_file(),'Missing ZIP or checksum for '+str(archive))
    require(Path(CHROME).is_file(),'Set CHROME to a Chrome executable.')
    with sync_playwright() as pw:
        for engine in (pw.chromium,pw.webkit):
            require(Path(engine.executable_path).is_file(),'Run python -m playwright install chromium webkit.')
    require((ROOT/'checks/bin/Release/net10.0/win-x64/Simulator.exe').is_file(),'Build the Windows simulator first.')
    require((ROOT/'Starlemetry.html').is_file() and (ROOT/'Offline').is_dir(),'Build the dashboard and offline assets first.')
    require((ROOT/'pairing/public/app.js').is_file(),'Run python -B pairing/build.py first.')
    def suite(home):
        folder=home.parent
        env=dict(os.environ,STARLEMETRY_CHECK_TRANSFERS='1',STARLEMETRY_EXE=str(home/'Starlemetry.exe'),SL_MFD_LIVE='0',
                 TEMP=str(folder),TMP=str(folder),DOTNET_BUNDLE_EXTRACT_BASE_DIR=str(folder/'runtime'))
        env.pop('SL_MFD_TEST_ADDRESS',None)
        def check(*args):
            print('Checking',args[-1],flush=True)
            subprocess.run(args,cwd=ROOT,env=env,check=True)
        for name in ['flight_modes.js','adaptive.cjs','workspaces.cjs','mining.cjs','moments.cjs','instrument_rates.js','operations.js','worker.mjs','mobile_recovery.mjs']:
            check('node','checks/'+name)
        check(*PY,'checks/mobile_catalog.py')
        with emulator(args.wrangler.resolve(),folder,env):
            check(*PY,'checks/direct_mfd.py')
        for name in ['mfd','mfd_motion','operations','flight_deck','workspaces','plan','display_access','settings_transfer','update_ui','recorder','rail','companion']:
            check(*PY,'checks/'+name+'.py')
    portable.run(archive,after=suite)
    print('PASS Starlemetry',VERSION,'isolated Windows release checks',flush=True)

if __name__=='__main__':
    os.environ.setdefault('STARLEMETRY_PROOF',str(ROOT/'output/playwright/release'))
    main()
