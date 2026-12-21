"""Re-render original and current ship illustrations locally. No remote imagery is embedded."""
from branding import branded
from pathlib import Path
from playwright.sync_api import sync_playwright
from catalog import ROOT,HERE
import json,os,sys,hashlib

def render(original):
    fleet={r['id']:r for r in json.loads((HERE/'ships.json').read_bytes())}
    refs=json.loads((HERE/'ship-references.json').read_bytes())
    records={}
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ.get('CHROME',r'C:\Program Files\Google\Chrome\Application\chrome.exe'),headless=True,
                args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        pg=b.new_page(viewport={'width':1100,'height':700})
        errors=[]
        pg.on('pageerror',lambda m:errors.append(str(m)))
        pg.on('console',lambda m:errors.append(m.text[:350]) if m.type=='error' else None)
        if original:
            pg.set_content('<canvas id="sheet"></canvas>')
            pg.add_script_tag(path=str(ROOT/'.build/pre-ship-review/shipyard.js'))
        else:
            pg.goto((ROOT/'Starlemetry.html').as_uri())
            pg.evaluate('pause(true)')
        pg.evaluate("""()=>{
          const scan=window.createHangar(),stage=document.createElement('canvas');
          const target=document.createElement('canvas');
          const copy=(n)=>{
            target.width=n;target.height=n;
            const ctx=target.getContext('2d');
            ctx.imageSmoothingQuality='high';
            ctx.drawImage(stage,0,0,n,n);
            return target.toDataURL('image/webp',n>120?.89:.85);
          };
          document.body.append(stage);stage.style.cssText='width:350px;height:350px;position:fixed;inset:0';
          window.captureHull=async({row,original})=>{
            const payload=original?row:await getScan(row);
            scan.render(payload,stage,0,Math.PI/2,1,true);
            const out={top:copy(360)};
            if(!original)out.thumb=copy(112);
            scan.render(payload,stage,...(row.angle||[2.42,.61]),1,false);
            out.iso=copy(360);
            return out;
          }
        }""")
        for code,m in refs['models'].items():
            row=dict(fleet[m['primary']],scan=code)
            if 'angle' in m:row['angle']=m['angle']
            value=pg.evaluate('a=>captureHull(a)',dict(row=row,original=original))
            assert all(v.startswith('data:image/webp') and len(v)>540 for v in value.values())
            if not original:
                value['sha']=hashlib.sha256((ROOT/'Models/Fleet'/f'{code}.glb').read_bytes()).hexdigest()
            records[code]=value
            if len(records)%40==0:print(len(records),flush=True)
        b.close()
        assert not errors,errors[:3]
    if not original:
        previews={key:v.pop('thumb') for key,v in records.items()}
        (HERE/'ship-previews.json').write_text(json.dumps(previews,indent=2)+'\n',encoding='ascii')
    dest=HERE/'ship-originals.json' if original else ROOT/'.build/ship-after.json'
    dest.write_text(json.dumps(records,indent=1)+'\n',encoding='ascii')
    print('Saved',len(records),'comparison views in',dest.name,flush=True)
def build():
    def read(name):return json.loads((HERE/name).read_bytes())
    fleet=read('ships.json')
    refs=read('ship-references.json')
    notes=read('ship-notes.json')
    before=read('ship-originals.json')
    after=read('../.build/ship-after.json')
    assert before.keys()==after.keys()==refs['models'].keys()
    views=[]
    for code,m in refs['models'].items():
        rows=[x for x in fleet if refs['classes'][x['id']]==code]
        primary=next(x for x in rows if x['id']==m['primary'])
        name=primary['name']
        note=notes.get(code,notes[m['hull']])
        links=[]
        if 'profile' in m:
            label={'Space':'In-space top','Plan':'Top reference','Family':'Related top','Exterior':'Other angle'}[m['evidence']]
            links.append((label,m['profile']))
        links.append(('Exterior',m['pictures'][primary['id']]))
        for key,label in [('store','RSI'),('spec','Ship record'),('lore','Galactapedia')]:
            if key in m:links.append((label,m[key]))
        assert all(url.startswith('https://') for _,url in links)
        assert before[code]['top']!=after[code]['top']
        assert after[code]['sha']==hashlib.sha256((ROOT/'Models/Fleet'/f'{code}.glb').read_bytes()).hexdigest()
        views.append(dict(name=name,key=code,id=primary['id'],encounter=bool(primary.get('extra')),
                          evidence=m['evidence'],note=note,links=links,before=before[code],after=after[code],
                          names=sorted(set(x['name'] for x in rows)),
                          terms=[s for x in rows for s in [x['id'],*x.get('aka',[])]]))
    data=json.dumps(views,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    template=branded((HERE/'ship-review.html').read_text('utf8'))
    css=(HERE/'comparison.html').read_text('utf8').split('<style>')[1].split('</style>')[0]
    html=template.replace('/*SHARED*/',css).replace('/*SHIPS*/',data)
    (ROOT/'Ship-review.html').write_text(html,encoding='utf8')
    print('Ship review ready,',len(views),'configurations')

if __name__=='__main__':
    if '--before' in sys.argv:render(True)
    if '--after' in sys.argv:render(False)
    if '--build' in sys.argv:build()
