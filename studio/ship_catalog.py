"""Build Starlemetry's offline identity and proportion index from public specification tables.
Run with --fetch to refresh the source caches, then review the coverage diff before shipping.
No meshes, artwork or gameplay files are downloaded by this script.
"""
from pathlib import Path
import json, sys, re, unicodedata
from urllib.request import urlopen

here=Path(__file__).resolve().parent
cache=here.parent/'.build'
cache.mkdir(exist_ok=True)
def source(name,url):
    p=cache/(name+'.json')
    if '--fetch' in sys.argv:
        with urlopen(url,timeout=50) as r: data=r.read()
        assert json.loads(data)['data']
        p.write_bytes(data)
    return json.loads(p.read_bytes())
matrix=source('rsi-ships','https://robertsspaceindustries.com/ship-matrix/index')['data']
def wiki(i):
    d=source(f'wiki-fleet{i}',f'https://api.star-citizen.wiki/api/v2/vehicles?limit=100&page={i}')
    assert d['meta']['current_page']==i
    return d
first=wiki(1)
vehicles=first['data'][:]
for page in range(2,first['meta']['last_page']+1):
    vehicles+=wiki(page)['data']
assert len(vehicles)==first['meta']['total']==len(set(x['class_name'] for x in vehicles))

def design(code):
    maker,key=code.lower().split('_',1)
    if key.startswith('aurora'):return 'aurora2' if 'mk2' in key else 'aurora'
    if key.startswith('hornet'):return 'hornet2' if 'mk2' in key else 'hornet'
    if key.startswith('constellation'):return 'centaurus' if 'mk5' in key else 'constellation'
    if key.startswith('sabre_') and any(p in key for p in ('raven','peregrine','firebird')):return 'raven'
    if key.startswith('scout'):return 'khartu'
    if key.startswith('hull_'):return 'hull'+key[5]
    if key.startswith('star_runner'):return 'mercury'
    if key.startswith('starfighter'):return 'ares'
    if key.startswith('starlifter'):return 'hercules'
    if key.startswith('c8'):return 'pisces'
    if maker=='krig':return key.split('_')[1].replace('alphawolf','wolf')
    if maker=='orig':
        if key[:3] in ('100','125','135'):return '100i'
        if key[:3] in ('300','315','325','350'):return '300i'
    return key.split('_')[0]

def norm(v):
    return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',v.lower()))
rows=[]
def add(code,name,size,mid=None,aliases=(),extra=False):
    name=' '.join(name.split())
    data={'id':code,'name':name,'hull':design(code),'size':size}
    if mid:data['matrix']=mid
    alts=[i.strip() for i in aliases if i and norm(i)!=norm(name)]
    if alts:data['aka']=sorted(set(alts))
    if extra:data['extra']=True
    assert min(size)>0 and not any(x['id']==code for x in rows)
    rows.append(data)
    return data

# Matrix entries for packs are handled as the parent ship, never an additional hull.
surface={x.get('id') for x in vehicles if not x['is_spaceship']}|{332}
ready={x['id']:x for x in matrix if x['production_status']=='flight-ready' and x['id'] not in surface}
for x in vehicles:
    if not x['is_spaceship']:continue
    code=x['class_name']
    mid=x.get('id')
    if code=='AEGS_Retaliator':mid=99
    m=ready.get(mid,{})
    dim=x['sizes']
    size=[dim[k] for k in ('length','beam','height')]
    if code.startswith('MISC_Reliant') or code.startswith('GAMA_Syulen'):size[:2]=size[1::-1]
    if code=='ARGO_MOTH':size=[45,25.75,15] # UEX, missing in both feeds
    if code=='AEGS_Javelin':size=[475,210,85]
    extras={a for a in [x['name'],m.get('name')] if a}
    if code=='ANVL_Hornet_F7CM_Mk2_Heartseeker':
        # The wiki links the Mk II to the Mk I listing.
        extras.discard(m.get('name'))
        extras.add('F7C-M Super Hornet Heartseeker Mk II')
        mid=None
    if code=='DRAK_Caterpillar_Pirate':extras.add('Caterpillar Pirate Edition')
    if code=='DRAK_Cutlass_Black_BIS2950':extras.add('Cutlass Black Best In Show Edition')
    if code=='AEGS_Reclaimer_Showdown':extras.add('Reclaimer Best In Show Edition')
    if code=='AEGS_Retaliator':extras.add('Retaliator Bomber')
    if '_GS' in code:extras.add(code.replace('_GS',''))
    if 'Mk IV' in x['game_name']:extras.add(x['game_name'].replace(' Mk IV',''))
    if code.startswith('RSI_Aurora_GS'):extras.add(x['game_name'].replace(' Mk I',''))
    # The last two are encounter ships, retained only for exact class matching.
    name=x['game_name']
    if '_BIS2950' in code:name+=' 2950 Best in Show'
    if code.endswith('_BALLISTIC'):name+=' Ballistic'
    if '_TEMP_' in code:name+=' '+code.split('_')[-1]
    if '_Exec_' in code:name+=' '+('Military' if code.endswith('Military') else 'Stealth')
    item=add(code,name,size,mid if m else None,extras,code in ('AEGS_Javelin','VNCL_Mauler') or code.endswith('_Display') or '_Boarded_' in code)
    if x.get('shield_face_type')=='Quadrant':item['quadrant']=True

def derived(base,code,name,mid=None):
    old=next(x for x in rows if x['id']==base)
    item=add(code,name,old['size'],mid)
    if old.get('quadrant'):item['quadrant']=True
    return item
derived('ANVL_Valkyrie','ANVL_Valkyrie_Liberator','Anvil Valkyrie Liberator Edition',171)
for number,paint in [(202,'Carbon'),(203,'Talus')]:
    derived('ARGO_MOLE','ARGO_MOLE_'+paint,'Argo MOLE '+paint+' Edition',number)
# Support older names, purchase editions and named loadouts omitted from the class feed.
for base,suffix,title in [
    ('DRAK_Caterpillar','Showdown','Drake Caterpillar Best in Show Edition'),
    ('AEGS_Hammerhead_GS','Showdown','Aegis Hammerhead Best in Show Edition'),
    ('RSI_Constellation_Phoenix_GS','Emerald','RSI Constellation Mk IV Phoenix Emerald')]:
    derived(base,base+'_'+suffix,title)

# Alpha 5.0.0 LIVE.13468618 additions, matched by class slug and label.
# https://everark-sc.com/en/news/game-data-5-0-0-live-13468618
if not any(x['hull']=='m60' for x in rows):
    m=next(x for x in matrix if x['name']=='M60')
    add('ORIG_M60','Origin M60',[m[k] for k in ('length','beam','height')],m['id'],['M60'])
for base,kind,title in [
    ('AEGS_Tiburon','Military','Aegis Tiburon Wikelo War Special'),
    ('DRAK_Ironclad_Assault','Military','Drake Ironclad Assault Wikelo War Special'),
    ('DRAK_Ironclad','Industrial','Drake Ironclad Wikelo Work Special'),
    ('DRAK_Pitbull','Stealth','Drake Pitbull Wikelo Sneak Special'),
    ('MISC_Starlite','Industrial','MISC Starlite Wikelo Work Special'),
    ('ORIG_m80','Stealth','Origin M80 Wikelo Sneak Special'),
    ('DRAK_Command_Module','Industrial','Drake Command Module Wikelo Work Special')]:
    code=base+'_Collector_'+kind
    if not any(x['id'].lower()==code.lower() for x in rows):derived(base,code,title)

packs={204:'ANVL_Carrack',205:'ANVL_Carrack_Expedition'}
for mid,base in packs.items():
    next(x for x in rows if x['id']==base).setdefault('aka',[]).append(ready[mid]['name'])
covered={x.get('matrix') for x in rows}|set(packs)
missing=[v['name'] for k,v in ready.items() if k not in covered]
assert not missing,missing
rows.sort(key=lambda x:(x.get('extra',False),x['name'].lower(),x['id']))
# Factual crosswalk for the offline coverage test, including all non-spacecraft exclusions.
audit={'base':first['data'][0]['version'],'release':'5.0.0-LIVE.13468618','entries':len(matrix),
       'flightReady':{k:v['name'].strip() for k,v in ready.items()},'packs':packs,
       'excluded':{x['id']:x['name'].strip() for x in matrix if x['id'] in surface and x['production_status']=='flight-ready'}}
(here/'ship-coverage.json').write_text(json.dumps(audit,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
(here/'ships.json').write_text('[\n'+',\n'.join(json.dumps(x,ensure_ascii=False,separators=(',',':')) for x in rows)+'\n]\n',encoding='utf8')
print(len(ready),'ready ship listings including',len(packs),'bundles /',len(rows),'keys /',len(set(x['hull'] for x in rows)),'hulls')
print(' '.join(sorted(set(x['hull'] for x in rows))))
