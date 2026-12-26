"""Exercise PC-only assist tools and sharing. All writes, including removal,
are confined to a new simulator profile, never to a player's library."""
import os, re, time, shutil
from pathlib import Path
from unittest.mock import patch
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from integration import CHROME,PROOF,child,bridge_url
from portable import extracted_build
from upgrade import session
from rail import geometry

def run(browser,tmp):
    errors=[]
    root=Path(tmp)/'Starlemetry-simulator'
    folder=root/'Flights'
    folder.mkdir(parents=True,exist_ok=True)
    def phase(name):
        sim.stdin.write(name+'\n')
        sim.stdin.flush()
    def ready(fn,timeout=7):
        end=time.monotonic()+timeout
        while not fn():
            assert time.monotonic()<end,pc('diagnostics')
            p.wait_for_timeout(100)
    with child('checks/bin/Release/net10.0/win-x64/Simulator.exe') as sim,child(os.environ['STARLEMETRY_EXE'],'--no-browser','--simulator') as app:
        assert 'ready' in sim.stdout.readline()
        Thread(target=lambda:[line for line in sim.stdout],daemon=True).start()
        base=bridge_url(app)
        p=browser.new_page(viewport={'width':1440,'height':900},device_scale_factor=.8)
        p.on('pageerror',lambda e:(errors.append(e),print(e.stack)))
        p.set_default_timeout(4200)
        p.goto(base)
        pc=session(p,base)
        item=p.locator
        click=p.click
        def close(id):
            click('#'+id+' .close')
        def pick(name):
            p.fill('#mapSearch',name)
            p.press('#mapSearch','Enter')
            expect(item('#mapTitle')).to_have_text(name)
        assert not pc('companion')['autoRecord']
        assert pc('record/storage')['used']==0
        click('#flightSettings');click('#openAssist')
        expect(item('#assistOptions')).to_be_enabled()
        item('#assistPanel').screenshot(path=PROOF/'assistant.png')
        click('#streamer')
        expect(item('body')).to_have_class(re.compile('streamer'))
        p.reload()
        assert 'streamer' in item('body').get_attribute('class')
        p.keyboard.press('m')
        expect(item('#starMap')).not_to_be_visible()
        click('#flightSettings');click('#openAssist');click('#streamer')
        ready(lambda:not pc('companion')['streamer'])
        p.evaluate("""() => {
          window.callsForTest=[];
          Object.defineProperty(window,'speechSynthesis',{value:{
            speaking:false,getVoices:()=>[{localService:true,lang:'en-US'}],
            speak:u=>callsForTest.push(u.text),cancel:()=>{}
          }});
          window.SpeechSynthesisUtterance=class {constructor(text){this.text=text}};
          updateVoices();
        }""")
        for field in ['fuel','shields','hull','gear']:
            click('#'+field)
            ready(lambda:pc('companion')[field])
        warnings=p.evaluate("""() => {
          const s={status:'online',game:3,role:1,seated:true,vehicleType:1,ship:'Test',
            flight:{gear:1,radar:95,vsi:-4,landed:false,h2:.05,qfuel:.6},systems:{health:.3,shield:.2}};
          const step=t=>companion.observe(s,{mode:'approach'},t);
          s.menuOpen=true;step(1000);s.menuOpen=false;
          for (const t of [1100,2000,6500,12000,18000,24000])step(t);
          s.flight.gear=3;step(24500);s.flight.gear=1;step(26000);
          return callsForTest;
        }""")
        assert warnings==['Landing gear up','Hull below fifty percent','Shields low','Hydrogen fuel low','Landing gear up'],warnings
        print('PASS voice priority, suppression and rearming with a speech stub')
        click('#autoRecord')
        ready(lambda:pc('companion')['autoRecord'])
        p.select_option('#budgetMiB','256')
        ready(lambda:pc('companion')['budgetMiB']==256)
        close('assistPanel');close('preferences')
        print('PASS readiness, saved preferences, streamer guard')
        click('#openMap');pick('Wiley Flats');click('#mapJournal')
        note='<b>private discovery</b> 🪨'
        p.fill('#journalNote',note);click('#noteSave')
        expect(item('#noteResult')).to_contain_text('Saved')
        recorded=pc('journal')[0]
        assert recorded['note']==note
        assert not item('#noteList small b').count()
        pc('journal','POST',dict(id=recorded['id'],note='conflict',expected=None),409)
        pc('journal','POST',dict(id='unknown',note='bad'),400)
        close('journalPanel')
        click('#mapPin');ready(lambda:pc('plan')['stops'])
        click('#planOpen');click('#planShare');click('#shareCopy')
        code=item('#shareCode').input_value()
        assert code.startswith('SL1-') and note not in code
        click('#shareClose');click('#planClose')
        pick('Area18');click('#mapPin')
        ready(lambda:pc('plan')['stops'][0]!=recorded['id'])
        click('#planOpen');click('#planShare')
        before=pc('plan')
        for bad in ('https://invalid.test', 'SL1-W10', 'SL1-WyJhIiwiYSJd'):
            p.fill('#routeInput',bad)
            expect(item('#routeAccept')).to_be_disabled()
        p.fill('#routeInput',code)
        expect(item('#routePreview')).to_contain_text('Wiley Flats')
        assert pc('plan')==before
        expect(item('#routeAccept')).to_contain_text('Replace')
        click('#routeAccept')
        ready(lambda:pc('plan')['stops']==[recorded['id']])
        click('#planClose');click('#starMap .mapBar .close')
        print('PASS note safety, route copy, invalid input, preview and explicit replacement')
        slots=[dict(name='v_lights',label='',holdMs=0,color='mint')]+[None]*11
        ship='GRIN_ROC'
        snap=pc('workspace/read','POST',dict(ship=ship))
        pages=[dict(title='Main',slots=slots),dict(title='Industry',slots=slots)]
        pc('workspace/save','POST',dict(ship=ship,revision=snap['revision'],pages=pages))
        phase('foot')
        click('#signal');p.get_by_role('button',name='Start simulator').click()
        ready(lambda:pc('diagnostics')['received']>20)
        rec=lambda:pc('diagnostics')['recording']
        assert not rec()['active']
        phase('mine')
        ready(lambda:rec()['active'])
        assert rec()['automatic']
        click('#openMap');click('#mineOpen');click('#mineSuggest')
        assert item('#mineGear').input_value()=='Vehicle'
        click('#mineClose');click('#starMap .mapBar .close')
        click('.top [data-screen=vehicle]')
        click('#mfSuggest')
        expect(item('#mfPage')).to_have_value('1')
        click('#mfClose')
        print('PASS automatic pilot recording, ROC equipment and manual MFD page switch')
        for width in (3001,2516,2081,1920,1901,1900,1551,1440,1439,1401,1366,1024,390):
            p.set_viewport_size(dict(width=width,height=900))
            p.wait_for_timeout(180)
            if width>1400:expect(item('#recMini')).to_be_visible()
            layout=item('.top .viewBar').evaluate(geometry)
            assert not layout['outside'],(width,layout['outside'])
        p.set_viewport_size(dict(width=1440,height=900))
        phase('foot');p.wait_for_timeout(1300);assert rec()['active']
        ready(lambda:not rec()['active'])
        assert rec()['reason']=='stopped'
        first=pc('flights')['flights'][0]
        assert first['bytes']>0
        archive=Path(tmp)/'Downlink-simulator'/'Flights'/first['file']
        archive.parent.mkdir(parents=True)
        shutil.copy2(folder/first['file'],archive)
        pc('record/start','POST')
        p.wait_for_timeout(600)
        pc('record/stop','POST')
        phase('mine')
        ready(lambda:rec()['active'])
        paths=pc('flights')['flights']
        current=folder/rec()['file']
        info=current.stat()
        active=dict(file=current.name,bytes=info.st_size,revision=str(info.st_mtime_ns//100+621355968000000000))
        def remove(f,status=200):
            return pc('flights/remove','POST',[{k:f[k] for k in ['file','bytes','revision']}],status)
        assert remove(active)==dict(removed=0)
        assert remove(dict(first,revision='bad'))==dict(removed=0)
        remove(dict(first,file='../'+first['file']),400)
        assert p.request.post(base+'api/flights/remove',data=[]).status==403
        click('#quickFlights');click('#historyOpen')
        expect(item('#historyStatus')).to_contain_text('3 of 3 flights compared')
        close('historyPanel');click('#manageFlights')
        expect(item('#cleanupList input')).to_have_count(2)
        item('#cleanupList input').last.check()
        item('#cleanupPanel').screenshot(path=PROOF/'manage-flights.png',animations='disabled')
        click('#removeSelected');click('#keepFlights')
        assert (folder/first['file']).exists()
        click('#removeSelected');click('#confirmRemove')
        expect(item('#cleanupStatus')).to_contain_text('1 of 1 deleted')
        assert not (folder/first['file']).exists()
        assert archive.exists()
        click('#removeAll');click('#confirmRemove')
        expect(item('#cleanupStatus')).to_contain_text('1 of 1 deleted')
        assert list(folder.glob('*.ndjson'))==[folder/active['file']]
        assert rec()['active'] and pc('journal')==[recorded] and pc('companion')['autoRecord']
        pc('record/stop','POST')
        p.wait_for_timeout(1200)
        assert not rec()['active']
        print('PASS recording grace period, comparison, cancel, individual and bulk removal, archive and active file protected')
        # A sparse file models an exhausted budget without recording for hours.
        phase('foot');p.wait_for_timeout(4400)
        large=folder/'flight-20200101T010101000Z-aaaaaaaa.ndjson'
        with large.open('xb') as data:data.truncate(256*1024*1024)
        phase('mine')
        ready(lambda:rec()['autoIssue']=='budget')
        assert not rec()['active'] and large.exists() and current.exists()
        print('PASS budget reached without deleting previous flights')
        assert not errors,errors
        p.close()

if __name__=='__main__':
    with extracted_build() as tmp,patch.dict(os.environ,TEMP=tmp,TMP=tmp,DOTNET_BUNDLE_EXTRACT_BASE_DIR=tmp+'/bundle'),sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=CHROME,headless=True)
        try:run(browser,tmp)
        finally:browser.close()
