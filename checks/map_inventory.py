"""Audit existing POIs using the production resolver. Offline, no game or web calls."""
import json
import subprocess
import sys
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'studio'))
from catalog import entries

# Use the exact same filtering of aliases, named stations and parent bodies as
# the two displays. Counts of name matches are descriptive, not service proof.
def inventory():
    source="""
    const entries=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
    const pois=mapDirectory(entries,directory(entries)).all.filter(n=>['site','facility'].includes(n.type));
    const rows=pois.map(n=>({
      system:n.system,parent:n.parent.name,name:n.name,type:n.type,
      placed:!!n.coords,notes:Object.hasOwn(poiNotes,n.name)?'named':
        poiTypes.some(([pattern])=>pattern.test(n.name))?'pattern':'generic',
      description:poiInfo(n)
    }));
    process.stdout.write(JSON.stringify(rows));
    """
    script="""const fs=require('node:fs');
    const src=['flight','navigation'].map(n=>fs.readFileSync('studio/'+n+'.js','utf8'));
    eval(src.concat(process.argv[1]).join(String.fromCharCode(10)));
    """
    result=subprocess.run(['node','-e',script,source],input=json.dumps(entries).encode(),
                          stdout=subprocess.PIPE,cwd=ROOT,check=True)
    rows=json.loads(result.stdout)
    for row in rows:
        assert row['parent'] and row['name'] and row['description']
        if row['type']=='facility':assert not row['placed']
    return rows

if __name__=='__main__':
    data=inventory()
    if '--json' in sys.argv:
        print(json.dumps(data,indent=2))
    else:
        print('System | Surface sites | Placed | Area only | Station facilities | Named surface notes')
        for system in sorted({r['system'] for r in data})+['All']:
            local=[r for r in data if system=='All' or r['system']==system]
            sites=[r for r in local if r['type']=='site']
            mapped=sum(r['placed'] for r in sites)
            print(system,len(sites),mapped,len(sites)-mapped,len(local)-len(sites),
                  Counter(r['notes'] for r in sites)['named'],sep=' | ')
