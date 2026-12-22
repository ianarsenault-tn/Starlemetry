"""Build the supplemental surface index offline from Star Citizen Wiki snapshots.

Save /api/locations/positions?filter[system]=<system> to .build/poi-<system>.json
and /api/locations?page[size]=100&page[number]=N to .build/map-locations-N.json.
See SOURCES.md for attribution, frames and the reviewed parent corrections.
"""
import json
import math
from collections import defaultdict
from pathlib import Path

root = Path(__file__).resolve().parents[1]
cache, studio = root / '.build', root / 'studio'

def read(path):
    return json.loads(path.read_text('utf-8-sig'))

def generate():
    surface = read(studio / 'surface-sites.json')
    anchors = read(studio / 'map-coordinates.json')['bodies']
    pages = read(cache / 'map-locations-1.json')['meta']['last_page']
    info = {row['uuid']: row for i in range(1, pages+1)
            for row in read(cache / f'map-locations-{i}.json')['data']}
    rows = [row for system in ('stanton','pyro','nyx')
            for row in read(cache / f'poi-{system}.json')['data']]
    by_id = {row['uuid']: row for row in rows}
    bodies = {row['name']: row for row in rows if row['type'] in ('Planet','Moon')}
    output = {}
    for name, data in surface['bodies'].items():
        body = bodies[name]
        record = info[body['uuid']]
        assert record['version'] == surface['version']
        radius = record['size']
        matches = defaultdict(list)
        for row in rows:
            site = row['name']
            if site not in data['sites'] or row['system'] != body['system'] or site.endswith(' OLP'):
                continue
            parent = by_id.get(row['parent_uuid'])
            if not parent:
                continue
            if parent != body:
                # Accept only reviewed sublocations and the twelve positions that
                # actually lie on microTech, despite their Calliope parent IDs.
                city = parent['type'] == 'LandingZone' and parent['parent_uuid'] == body['uuid']
                corrected = name == 'microTech' and parent['name'] == 'Calliope' and site.startswith('MT SecurityCenter ')
                if not (city or corrected):
                    continue
            x,y,z = (row[k] - body[k] for k in 'xyz')
            r = math.hypot(x,y,z)
            if not .985*radius <= r <= 1.025*radius:
                continue
            if name == 'microTech':
                x,y = -x,-y
            ll = [round(math.degrees(math.asin(z/r)),2), round(math.degrees(math.atan2(y,x)),2)]
            matches[site].append((ll,row['hidden']))
        extra, hidden, checked = {}, [], 0
        for site, options in sorted(matches.items()):
            if len(options) != 1:
                continue
            (lat,lon), concealed = options[0]
            if concealed:
                hidden.append(site)
            ref = anchors.get(name,{}).get(site)
            if ref:
                # Angular separation, including points near the poles/date line.
                a,b = map(math.radians, (lat,ref[0]))
                dot = math.sin(a)*math.sin(b)+math.cos(a)*math.cos(b)*math.cos(math.radians(lon-ref[1]))
                assert dot > math.cos(math.radians(.6)), (name,site,ref,lat,lon)
                checked += 1
            else:
                extra[site] = [lat,lon]
        if name == 'microTech':
            assert checked >= 20 and sum(s.startswith('MT SecurityCenter ') for s in extra) == 12
        output[name] = dict(radiusKm=round(radius/1000,4), positions=extra, hidden=hidden)
    return dict(source='Star Citizen Wiki · https://api.star-citizen.wiki/api/locations/positions',
                attribution='Community API · https://docs.star-citizen.wiki/ · coordinates converted to body-local degrees by Starlemetry',
                version=surface['version'], bodies=output)

if __name__ == '__main__':
    data = generate()
    print(sum(len(b['positions']) for b in data['bodies'].values()), 'additional positions')
    (studio / 'wiki-positions.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',
                                                encoding='utf-8', newline='\n')
