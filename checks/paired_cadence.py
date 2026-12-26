"""Compare portable ZIPs on the same machine using the SDK simulator and loopback HTTPS.
Pass paths to dist/<version>/Starlemetry-Windows-x64.zip. No game or public network.
Measures inter-request times on a foreground browser, not input or in-game latency.
"""
import argparse
import hashlib
import os
import socket
import ssl
import statistics
import ctypes
import time
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright, expect
from integration import CHROME, child, bridge_url
from portable import check_files, extracted_build

def bridge_cost(app):
    # The only process sampled is the temporary launcher started by this test.
    # https://learn.microsoft.com/windows/win32/api/psapi/ns-psapi-process_memory_counters_ex
    # https://learn.microsoft.com/windows/win32/api/processthreadsapi/nf-processthreadsapi-getprocesstimes
    class Counters(ctypes.Structure):
        _fields_=[('size',ctypes.c_uint32),('faults',ctypes.c_uint32)]+[
            (name,ctypes.c_size_t) for name in ('peak','working','peakPaged','paged',
            'peakNonPaged','nonPaged','pagefile','peakFile','private')]
    h=ctypes.c_void_p(int(app._handle))
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    info=Counters()
    info.size=ctypes.sizeof(info)
    times=[ctypes.c_uint64() for _ in range(4)]
    if not kernel.GetProcessTimes(h,*(ctypes.byref(t) for t in times)):
        raise ctypes.WinError(ctypes.get_last_error())
    if not kernel.K32GetProcessMemoryInfo(h,ctypes.byref(info),info.size):
        raise ctypes.WinError(ctypes.get_last_error())
    return time.perf_counter(),(times[2].value+times[3].value)/1e7,info.working/2**20,info.private/2**20

def browser_metrics(client):
    # TaskDuration is main-thread time for this target, not total browser CPU.
    return {item['name']:item['value'] for item in client.send('Performance.getMetrics')['metrics']}

def renderer_summary(before,after):
    elapsed=after['Timestamp']-before['Timestamp']
    tasks=100*(after['TaskDuration']-before['TaskDuration'])/elapsed
    heap=after['JSHeapUsedSize']/2**20
    return f'{tasks:.1f}% busy {heap:.1f} MiB JS'

def measure(browser,archive,resources=False,parked=False,sustained=False):
    version=archive.parent.name
    with extracted_build() as tmp,patch.dict(os.environ,TEMP=tmp,TMP=tmp,
            DOTNET_BUNDLE_EXTRACT_BASE_DIR=str(Path(tmp)/'runtime')):
        check_files(tmp,archive,version=version)
        with child('checks/bin/Release/net10.0/win-x64/Simulator.exe') as sim,child(
                Path(tmp)/'Starlemetry/Starlemetry.exe','--simulator','--no-browser') as app:
            assert 'ready' in sim.stdout.readline()
            desktop=browser.new_page(viewport={'width':1360,'height':900})
            desktop.goto(bridge_url(app,expected=version))
            desktop.click('#signal')
            desktop.get_by_role('button',name='Start simulator').click()
            def phase(name):
                sim.stdin.write(name+chr(10))
                sim.stdin.flush()
            phase('parked')
            for _ in range(60):
                if desktop.evaluate("online==='online' && recent?.game===3"):break
                desktop.wait_for_timeout(100)
            else:raise AssertionError('Missing simulator data')
            desktop.click('#flightSettings')
            desktop.click('#quickPair')
            desktop.select_option('#touchTransport','local')
            desktop.uncheck('#touchRemember')
            desktop.click('#touchStart')
            expect(desktop.locator('#touchQr svg')).to_be_visible()
            info=desktop.evaluate("""async()=> (await (await fetch('/api/touch',
                {headers:{'X-Starlemetry':key}})).json()).session""")
            url=info['url']
            assert url.startswith('https://127.0.0.1:')
            with socket.create_connection(('127.0.0.1',urlparse(url).port),timeout=5) as sock:
                with ssl._create_unverified_context().wrap_socket(sock,server_hostname='127.0.0.1') as tls:
                    assert hashlib.sha256(tls.getpeercert(True)).hexdigest().upper()==info['fingerprint']
            phone=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,ignore_https_errors=True)
            errors=[]
            phone.on('pageerror',lambda e:errors.append(str(e)))
            phone.add_init_script("""{
                const original=window.fetch;
                window.samples=[];
                window.fetch=function(path,init){
                  if(path==='/api/vehicle'||path==='/api/navigation')samples.push(performance.now());
                  if(path==='/api/actions/trigger')throw Error('Unexpected command');
                  return original(path,init);
                };
            }""")
            phone.goto(url)
            phone.fill('#mfCode',info['code'])
            phone.tap('#mfJoin')
            expect(phone.locator('#mfShip')).to_contain_text('Light freighter')
            assert not phone.evaluate('document.hidden')
            renderers=[]
            if sustained:
                resources=True
                # Return to the normal cockpit rather than leaving the pairing
                # dialogs covering the flight display during extended profiling.
                for _ in range(3):
                    if not desktop.locator('dialog[open]').count():break
                    desktop.keyboard.press('Escape')
                expect(desktop.locator('dialog[open]')).to_have_count(0)
                for page in (desktop,phone):
                    assert not page.evaluate("document.hidden")
                    c=page.context.new_cdp_session(page)
                    c.send('Performance.enable')
                    renderers.append(c)
            def sample(mode,duration=5000):
                phone.wait_for_timeout(850)
                before=[browser_metrics(c) for c in renderers]
                if resources:
                    start,cpu,_,_=bridge_cost(app)
                phone.evaluate('samples.length=0')
                phone.wait_for_timeout(duration)
                times=phone.evaluate('samples.slice()')
                spans=sorted(b-a for a,b in zip(times,times[1:]))
                assert len(spans)>=3 and not errors,(mode,errors,len(spans))
                detail=''
                if resources:
                    end,now,working,private=bridge_cost(app)
                    reading=desktop.evaluate('''async()=> {
                        const r=await fetch('/api/diagnostics',{headers:{'X-Starlemetry':key}});
                        const {hz,interruptions,gaps}=await r.json();
                        return {hz,interruptions,gaps};
                    }''')
                    detail=f'bridge CPU {100*(now-cpu)/(end-start):.1f}% of one core, working {working:.1f} MiB, private {private:.1f} MiB, SDK {reading}'
                    if sustained:
                        assert reading['hz'] and reading['gaps']==0 and reading['interruptions']==0,reading
                        detail+=' PC / MFD '+' / '.join(renderer_summary(b,browser_metrics(c)) for b,c in zip(before,renderers))
                print(version,mode,'n',len(spans),'median',round(statistics.median(spans),1),
                      'ms, max',round(max(spans),1),'ms',detail,flush=True)
            sample('MFD parked')
            if sustained:
                phone.wait_for_timeout(12000)
                for i in range(3):sample('Parked '+str(i+1),15000)
            if parked:
                phone.wait_for_timeout(12000)
                sample('MFD settled')
                phone.close();desktop.close()
                return
            phone.tap('#mfd [data-screen=flight]')
            phase('cruise')
            sample('Flight cruise',15000 if sustained else 5000)
            phase('low')
            if phone.locator('#mfMode').count():expect(phone.locator('#mfLanding')).to_be_visible()
            sample('Flight approach',15000 if sustained else 5000)
            phase('wiley')
            if phone.locator('#mfMode').count():
                expect(phone.locator('#mfVista')).to_have_attribute('data-model','Wala',timeout=18000)
            sample('Flight quantum',15000 if sustained else 5000)
            phone.tap('#mfd [data-screen=map]')
            phone.fill('#mapSearch','Wiley Flats')
            phone.press('#mapSearch','Enter')
            expect(phone.locator('#mapOverlay')).to_have_attribute('data-loaded','Models/Wala.glb',timeout=18000)
            sample('Map Wala',15000 if sustained else 5000)
            if phone.locator('#mineOpen').count():
                phone.tap('#mineOpen')
                phone.fill('#mineSearch','Laranite')
                phone.tap('#mineShow')
                sample('Map Wala with mining')
                phone.tap('#mineOpen')
                sample('Mining results')
                phone.tap('#mineClose')
                phone.fill('#mapSearch','Wiley Flats')
                phone.press('#mapSearch','Enter')
            if phone.locator('#planOpen').is_visible():
                phone.tap('#planOpen')
                expect(phone.locator('#planStatus')).to_contain_text('Advisory')
                sample('Map planner')
            phone.close()
            desktop.close()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives',type=Path,nargs='+')
    parser.add_argument('--resources',action='store_true',help='Also sample the Windows bridge process and SDK diagnostics.')
    parser.add_argument('--parked-only',action='store_true',help='Compare startup and steady parked MFD costs without a flight.')
    parser.add_argument('--sustained',action='store_true',help='Close the setup panels, repeat warm measurements and profile both renderers.')
    args=parser.parse_args()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=CHROME,headless=True,args=['--disable-background-networking'])
        for path in args.archives:measure(browser,path.resolve(),args.resources,args.parked_only,args.sustained)
        browser.close()
