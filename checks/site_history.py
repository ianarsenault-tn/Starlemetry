"""Test consecutive releases and rejection cases in a disposable copy of a Pages preview."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
from datetime import date
import json
import re
import sys

from release_site import ROOT, ROUTES, SETUP, ZIP, check_digest, validate
sys.path.insert(0,str(ROOT/'tools'))
from stage_site import compile_pages


def rejected(call,fragment):
    try:call()
    except ValueError as exc:
        assert fragment in str(exc),exc
    else:raise AssertionError('Expected failure for '+fragment)


def test(base,tmp):
    labels=[r.lstrip('/')+'index.html' for r in ROUTES]+['site.js']
    for f in labels:
        (tmp/f).parent.mkdir(parents=True,exist_ok=True)
        (tmp/f).write_bytes((base/f).read_bytes())
    (tmp/'media').mkdir()
    for img in (base/'media').iterdir():
        if img.is_file():(tmp/'media'/img.name).touch()
    history=tmp/'patch-notes/index.html'
    js=(tmp/'site.js').read_text('utf8')
    start=re.search(r"const bundled='v([^']+)'",js)[1]
    expected=int(start.split('.')[0])+1
    a,b,c=[str(expected)+'.'+suffix for suffix in ('2','2.1','10')]
    fixture=json.loads((ROOT/'docs/releases/0.15.json').read_text('utf8'))
    fixture['title']='Examples & <validation>'
    assets={SETUP:20*1048576,ZIP:17*1048576,ZIP+'.sha256':100,SETUP+'.sha256':100}
    def create(version,when=None):
        result=compile_pages(tmp,version,assets,fixture,when)
        for path,s in result.items():path.write_text(s,encoding='utf8')
        return result
    def read(route):return (tmp/route.lstrip('/')/'index.html' if route.endswith('/') else tmp/route.lstrip('/')).read_text('utf8')
    manual=tmp/'guide/index.html'
    outdated,n=re.subn(r'\d+ facilities across \d+ stations','900 facilities across 100 stations',manual.read_text('utf8'))
    assert n==1
    manual.write_text(outdated,encoding='utf8')
    create(a)
    assert '900 facilities across 100 stations' not in manual.read_text('utf8')
    assert 'class="example portrait"><a href="/media/mining-mobile.png' in manual.read_text('utf8')
    rejected(lambda:validate(read,a,assets),'no approved release date')
    first=create(b,date(2020,1,1))
    assert first==create(b,date(2020,1,1))
    archived=history.read_text('utf8')
    assert f'data-tag="v{a}"' not in archived
    assert 'Examples &amp; &lt;validation&gt;' in archived
    create(c,date(2020,1,2))
    notes=history.read_text('utf8')
    assert notes.count(f'data-tag="v{b}"')==1 and f'/download/v{b}/'+SETUP in notes
    assert notes.index(f'data-tag="v{c}"')<notes.index(f'data-tag="v{b}"')
    assert '2020-01-01' in notes and '2020-01-02' in notes
    assert not any(f'v{b}/' in read(route) for route in ROUTES if route!='/patch-notes/')
    rejected(lambda:create(b),'rollback')
    rejected(lambda:validate(lambda r:read(r)+(' '+64*'f' if r=='/guide/' else ''),c,assets),'copied hashes')
    rejected(lambda:validate(read,c,{**assets,ZIP:1024}),'incorrect ZIP size')
    rejected(lambda:validate(read,c,{k:v for k,v in assets.items() if k!=SETUP}),'Windows setup is missing')
    rejected(lambda:validate(lambda r:read(r).replace('guide.css?v='+c,'guide.css?v='+b),c,assets),'stale media')
    rejected(lambda:validate(lambda r:read(r).replace('Clear layer','outdated text'),c,assets),'check mining')
    rejected(lambda:validate(lambda r:read(r).replace('Shift+B','outdated text'),c,assets),'check replay')
    rejected(lambda:validate(lambda r:read(r).replace('Review previous settings','outdated text'),c,assets),'check backup')
    rejected(lambda:validate(lambda r:read(r).replace('the display requests fresh readings','outdated text'),c,assets),'check paired display recovery')
    rejected(lambda:validate(lambda r:read(r).replace('/guide/#navigate-on-a-phone-or-tablet','/guide/'),c,assets),'missing paired recovery link')
    rejected(lambda:validate(lambda r:read(r).replace('windows-setup.png','missing.png'),c,assets),'missing Windows installation guidance')
    # Simulate a renamed anchor even when the chapter, guide and version still exist.
    rejected(lambda:validate(lambda r:read(r).replace('id="organize-control-pages"','id="renamed"'),c,assets),
             'missing or ambiguous section /guide/#organize-control-pages')
    rejected(lambda:check_digest(ZIP,'sha256:'+'a'*64,'a'*64+'  '+SETUP),'filename')
    rejected(lambda:check_digest(ZIP,'sha256:'+'b'*64,'a'*64+'  '+ZIP),'digest')
    print('PASS replacement of unpublished preview, stable and patch archives, repeated builds, rollback, stale guide and checksum failures')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site',type=Path,required=True)
    args=parser.parse_args()
    with TemporaryDirectory(dir=ROOT/'.build') as folder:
        test(args.site,Path(folder))
