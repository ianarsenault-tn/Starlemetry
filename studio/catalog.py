"""Location index. See SOURCES.md for the scope of each collection."""
from pathlib import Path
import re
import json
from atmospheres import PROFILE, has_clouds

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
systems={'ST':'Stanton','PY':'Pyro','NX':'Nyx'}
entries=[]

def world(name,system,kind,code,tint,alias='',status='',parent='',desc=''):
    entries.append(dict(name=name,system=system,kind=kind,code=code,color=tint,alias=alias.split('|') if alias else [],
                        file='Models/'+name.replace(' ','-')+'.glb',group='Moons' if parent else 'Worlds',
                        status=status,parent=parent,desc=desc,atmosphere=PROFILE.get(name,'airless'),cloudLayer=has_clouds(name)))
world('Hurston','Stanton','Super-Earth','I','ff9750','Lorville|Teasa Spaceport|Teasa')
world('Crusader','Stanton','Gas giant','II','ffa5b7','Orison|August Dunlow Spaceport|August Dunlow')
world('ArcCorp','Stanton','Urban world','III','76abff','Area18|Riker Memorial Spaceport|Riker Memorial')
world('microTech','Stanton','Frozen world','IV','459bff','New Babbage|New Babbage Interstellar Spaceport|NBIS')
world('Pyro I','Pyro','Scorched world','I','ff7841',desc='Heat and stellar activity dominate the innermost orbit of the Pyro system.')
world('Monox','Pyro','Rocky world','II','ff7044',desc='Red plains and exposed ridgelines break through the dusty atmosphere of Pyro II.')
world('Bloom','Pyro','Terrestrial world','III','77dce6',desc='Oceans and green coastlines distinguish Bloom from its parched inner neighbours.')
world('Pyro IV','Pyro','Captured moon','IV','94c6e3',parent='',desc='Once an independent planet, this frozen world now orbits the gas giant Pyro V.')
world('Pyro V','Pyro','Gas giant','V','b5ce74',desc='Cloud bands swirl above the vast gravity well that captured Pyro IV.')
world('Terminus','Pyro','Cold world','VI','909ad2',desc='Ruin Station orbits this distant world on the outskirts of the Pyro system.')
world('Nyx I','Nyx','Terrestrial world','I','6fcab4',desc='Forested terrain and weather systems shape the innermost world of Nyx.')
world('Nyx II','Nyx','Smog world','II','e8c355',status='Preview',desc='A thick, corrosive atmosphere conceals the landscape of Nyx II.')
world('Nyx III','Nyx','Ice giant','III','529fea',status='Preview',desc='A cold giant in the outer reaches of Nyx.')
for parent,names in [('Hurston','Arial Aberdeen Magda Ita'),('Crusader','Cellin Daymar Yela'),
                     ('ArcCorp','Lyria Wala'),('microTech','Calliope Clio Euterpe'),('Pyro V','Ignis Vatra Adir Fairo Fuego Vuur')]:
    for i,name in enumerate(names.split()):
        cold=name in 'Yela Lyria Wala Calliope Clio Euterpe'.split()
        world(name,'Pyro' if parent=='Pyro V' else 'Stanton','Moon',parent,'416886' if cold else '8f6743',
              'Pyro 5'+chr(97+i) if parent=='Pyro V' else '',parent=parent,
              desc='Impacts have left deep craters across Adir. Fine dust hangs above its rocky terrain.' if name=='Adir' else '')
world('Delamar','Nyx','Asteroid','Nyx','544d49',parent='Nyx',desc='Levski occupies an old mining complex carved into the rock of this airless asteroid.')
# Surface sites use the art of their parent body while keeping their own names.
surface=json.loads((HERE/'surface-sites.json').read_text('utf8'))['bodies']
assert surface.keys() <= {body['name'] for body in entries}
for body in entries:
    if body['name'] in surface:body['surface']=surface[body['name']]
for i,e in enumerate(entries[:13]):
    e['alias'] += [e['system']+' '+e['code'],e['system']+' '+str((i if i<4 else i-4 if i<10 else i-10)+1)]
    e['moons']=[m['name'] for m in entries if m['parent']==e['name']]
def station(sys,name,style,kind='Station',alias=(),status='',source='',extra=False):
    system=systems[sys]
    slug=re.sub('[^a-zA-Z0-9]+','-',name).strip('-')
    entries.append(dict(name=name,system=system,kind=kind,code=system,alias=list(alias),style=style,
                        file=f'Models/{system}/{slug}.glb',group='Sites' if extra else 'Stations',
                        status=status,source=source))
orbitals={'Port Tressler':'microTech','Baijini Point':'ArcCorp','Everus Harbor':'Hurston','Seraphim Station':'Crusader'}
pyr={'Checkmate Station':'2 L4','Patch City':'3 L3','Gaslight':'5 L2',"Rat's Nest":'5 L5','Endgame':'6 L3',
     'Megumi Refueling':'6 L5','Starlight Service Station':'3 L1',"Rod's Fuel 'N Supplies":'5 L4','Dudley & Daughters':'6 L4'}
for line in (HERE/'stations.txt').read_text(encoding='utf8').splitlines():
    if not line or line.startswith('#'):continue
    no,name,short,sys=line.split('|')
    al=[short] if short!=name and short!='PO' else []
    style,kind,status='hub','Station',''
    if ' Gateway (' in name:
        al.append(name)
        name=name.split(' (')[0]
        style,kind='gate','Gateway station'
    elif '-L' in name:
        al.extend([name[7:],name[7:-8],short+' Station','R&R '+short])
        style,kind='rest','Lagrange station'
    elif 'Wikelo' in name:
        who=name.split()[2]
        al.extend([who+' Station','Wikelo '+who,'Wikelo '+who+' Station',who])
        style,kind='collector','Emporium'
    elif name in orbitals:
        kind='Orbital port'
        if name=='Everus Harbor':al.append('Everus Harbour')
    elif name=='Green Imperial Housing Exchange':
        al+=[name,'Grim Hex Station','GrimHEX (Green Imperial Housing Exchange)']
        name,style,kind='Grim HEX','rock','Asteroid port'
    elif name=='Port Olisar':status='Retired'
    elif name=='INS Jericho':style,kind='defense','Military station'
    elif sys=='NX':style,kind='service','Service station'
    elif sys=='PY':
        style,kind='rust','Frontier station'
        if name=='Orbituary':style='yard'
        if name=='Ruin Station':style='ruin'
        if name.startswith('PYAM-'):style,kind='derelict','Industrial site'
        if name in pyr:al.extend(['PYR'+pyr[name],'PYR'+pyr[name]+' '+name])
        if name=='Megumi Refueling':al.append('Megumi Refuelling')
    station(sys,name,style,kind,al,status,'UEX '+no)
    entries[-1]['parent']=orbitals.get(name,{'Orbituary':'Bloom','Ruin Station':'Terminus','Grim HEX':'Yela'}.get(name,''))
station('ST','Security Post Kareah','defense','Security post',['Kareah','SPK'])
station('ST','Covalex Shipping Hub Gundo','derelict','Freight hub',['Covalex Hub Gundo','Gundo','Covalex Shipping Hub'])
for name in 'Ruptura Vivere Attritus Lamina'.split():
    station('ST',name+' OLP','laser','Orbital platform',[name,'OLP '+name,'Hathor '+name+' OLP',name+' Orbital Laser Platform'])
for name in ['PYAM-FARSTAT-2-0','PYAM-EXHANG-0-1']:
    station('PY',name,'derelict','Industrial site')
station('NX','Levski','rock','Asteroid port',['Levski Landing Zone'])
entries[-1]['parent']='Delamar'
for suffix in ['Alpha','Bravo','Charlie']:
    station('NX','Transit Point Glaciem '+suffix,'gate','Transit point',['Glaciem '+suffix,'Glaciem Transit Point '+suffix])
for name in ['Logistics','Extraction','Breaker']:
    station('NX','QV '+name+' Station','quarry','Industrial station',status='Shared name')
for num in '127 184 204 235 267 284 304 320 425 437 521 542 546 563 608 711 782 879 970 985'.split():
    station('NX','QV Breaker Station BRK-'+num,'quarry','Breaker station',['BRK-'+num,'QV BRK-'+num,'Breaker Station BRK-'+num])
# Additional named orbital infrastructure and asteroid bases.
for code in 'ST1-02 ST1-13 ST1-48 ST1-61 ST1-92 ST2-28 ST2-47 ST2-55 ST2-76 ST3-18 ST3-35 ST3-90 ST4-22 ST4-31 ST4-59 ST4-64'.split():
    station('ST','Comm Array '+code,'relay','Comm array',[code,'CommArray '+code],extra=True)
for code in 'RAB-ALPHA RAB-BRAVO RAB-CHARLIE RAB-COOK RAB-DELTA RAB-ECHO RAB-FOXTROT RAB-GULF RAB-HELIO RAB-IGNITION RAB-ION RAB-JAK RAB-KILO RAB-LAMDA RAB-LYNX RAB-MAT RAB-NOVEMBER RAB-OVER RAB-POINT RAB-QUAGMIRE RAB-ROTH RAB-SIERRA RAB-TUNG RAB-ULTRA RAB-VICTORY RAB-WHISKEY RAB-XENO RAB-YORK RAB-ZETA'.split():
    station('PY',code,'outpost','Asteroid base',extra=True)
for code in '01K-I43 0YX-O7Z 0Z9-SVV 1XA-3GI 365-YNZ 4PI-3YY 4R0-NVX 51F-OGH 5U5-TLC 6IN-P02 6RU-55R 734-A26 74H-2DO 7IQ-29Q 7LI-0OA 7YH-JX7 851-81H 8CG-OSA 8PV-WNE 90O-0HA A73-HTJ AL5-XPD BBR-4JQ BRE-582 BSK-IJ5 C6P-3KJ CVF-T6H CZW-RRY DU4-XBU E38-S5G GO4-CH0 IGB-FXW IO3-H1F JUG-0KZ LBP-UN5 N6J-XKH ODD-E9B OYV-JKE PHB-DYC Q4U-I20 Q9Q-090 QXS-NBS R08-Y3K R75-5PZ R7J-WJ7 RCD-OB3 RSV-8HL SAG-2UN TP1-N76 U5X-NGQ UDK-IJX URB-H3V UU6-1EI W79-2H7 WUO-ZRU X92-IVA XJZ-JR2 YTO-GLQ Z48-013 ZHY-77G'.split():
    station('ST','Mining Base #'+code,'outpost','Mining base',[code],extra=True)
for sys in systems:
    station(sys,'Asteroid Mining Base','outpost','Mining base',status='Shared name',extra=True)
station('NX','Moraine Base','outpost','Asteroid base',extra=True,status='Shared name')
station('NX','Asteroid Base','outpost','Asteroid base',extra=True,status='Shared name')
assert len({e['file'].lower() for e in entries})==len(entries)
review=json.loads((HERE/'station-references.json').read_text('utf8'))
assert set(review)=={e['file'] for e in entries if e['group']=='Stations' and e['name']!='Port Tressler'}
for site in entries:
    spec=review.get(site['file'])
    if not spec:continue
    site.update(view=spec['view'],color=spec['color'])
    if 'parent' in spec:site['parent']=spec['parent']
    if spec['layout']=='marker':
        site['desc']='A navigation point in the Glaciem ring. Starlemetry uses a locator symbol here because no station exterior has been confirmed.'
    elif spec['layout']=='levski':
        site['desc']='Levski occupies a former mining site on Delamar. The dark central shaft cuts through the port and its surrounding rock.'
    elif spec['layout']=='breaker':
        site['desc']='Red beams connect the reflectors around the work rock. This shared QV design shows the mining operation in progress.'
    elif spec['layout']=='people':
        site['desc']='A former QV facility operated by the People’s Alliance. The shared design follows a curved concourse built into the asteroid.'
    elif spec['layout']=='farstat':
        site['desc']='An abandoned Pyrotechnic Amalgamated installation. The exposed trusses and curved apron are based on archival footage of FARSTAT-1-3.'
    elif spec['layout'] in ('supervisor_a','supervisor_b','executive'):
        site['desc']='A small industrial complex built into an asteroid. The long projecting beam marks the entrance among the rocks.'
    elif spec['layout']=='jericho':
        site['desc']='Long parallel docking arms extend from the command deck of this naval station.'
    elif spec['layout']=='gundo':
        site['desc']='Sections of the damaged freight hub drift around its broken ring and solar arrays.'
    elif spec['layout']=='baijini':
        site['desc']='The open center of the pale ring frames ArcCorp. A single long antenna truss extends from the rim.'
    elif spec['layout']=='everus':
        site['desc']='A curved deck surrounds a pair of tall fins above Hurston. Parallel radiator banks extend beyond the open side.'
    elif spec['layout']=='seraphim':
        site['desc']='Three main hoops line the long docking spine of Crusader’s orbital port. A smaller collar sits near the end.'
    elif site['style']=='rest':
        site['desc']='A Rest & Relax station at the '+site['name'].split()[0]+' Lagrange point. Rotate the model to inspect the service decks and docking arms.'
    elif site['style']=='gate':
        site['desc']='A transfer point in '+site['system']+' near the jump to '+site['name'].split()[0]+'. The station and jump point are separate.'
    elif site['style']=='ruin':
        site['desc']='Ruin Station orbits Terminus. It began as MacEwan Station, a processing hub for Pyro’s exports.'
    elif site['style'] in ('yard','rust'):
        site['desc']='A weathered Pyro station with exposed service trusses, orange deck lighting and irregular dock extensions.'
# The map augments existing entities. Unpositioned POIs stay in the directory.
facilities=json.loads((HERE/'station-sites.json').read_text('utf8'))
coordinates=json.loads((HERE/'map-coordinates.json').read_text('utf8'))['bodies']
supplement=json.loads((HERE/'wiki-positions.json').read_text('utf8'))['bodies']
for entry in entries:
    sites=facilities.pop(entry['system']+'/'+entry['name'],None)
    if sites:
        assert entry.get('style')
        entry['facilities']=sites
    if entry['name'] in supplement:
        world_data=supplement.pop(entry['name'])
        points=coordinates.pop(entry['name'],{})
        assert not points.keys() & world_data['positions'].keys()
        points.update(world_data['positions'])
        assert points.keys() <= set(entry['surface']['sites'])
        assert set(world_data['hidden']) <= points.keys()
        assert all(-90 <= lat <= 90 and -180 <= lon <= 180 for lat,lon in points.values())
        entry['coordinates']=points
        entry['radiusKm']=world_data['radiusKm']
        entry['unmarked']=world_data['hidden']
assert not facilities and not coordinates and not supplement

if __name__=='__main__':
    from collections import Counter
    print(Counter(e['group'] for e in entries),Counter(e['system'] for e in entries))
    print([e['name'] for e in entries if 'Lagrange' in e['kind']][:1],entries[32])
