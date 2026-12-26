"""Read-only release check for the staged Pages tree or public Starlemetry site."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree
import hashlib, json, re, sys, time
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parents[1]
SITE='https://starlemetry.com'
REPO='ianarsenault-tn/Starlemetry'
RELEASES=f'https://github.com/{REPO}/releases/'
ZIP='Starlemetry-Windows-x64.zip'
SETUP='Starlemetry-Setup-x64.exe'
ROUTES=('/', '/download/', '/features/', '/screenshots/', '/guide/', '/patch-notes/')
VERSION=r'(?:0|[1-9]\d*)(?:\.(?:0|[1-9]\d*)){1,3}'

def require(ok,message):
    if not ok:raise ValueError(message)

def fetch(url):
    req=Request(url,headers={'User-Agent':'Starlemetry-site-check','Cache-Control':'no-cache'})
    with urlopen(req,timeout=15) as r:
        require(r.status==200 and r.geturl()==url,'Unexpected URL or status for '+url)
        data=r.read(2_000_001)
        require(len(data)<=2_000_000,'Oversized response for '+url)
        return data.decode('utf-8-sig')

def public():
    release=json.loads(fetch('https://api.github.com/repos/'+REPO+'/releases/latest'))
    tag=release['tag_name']
    require(not release['draft'] and not release['prerelease'] and release['published_at'] and
            re.fullmatch('v'+VERSION,tag),'Expected a published stable release')
    assets={}
    for asset in release['assets']:
        name=asset['name']
        if name not in (ZIP,SETUP,ZIP+'.sha256',SETUP+'.sha256'):continue
        require(asset['state']=='uploaded' and asset['size']>0 and
                asset['browser_download_url']==RELEASES+'download/'+tag+'/'+name,'Check release asset '+name)
        assets[name]=asset['size']
    return tag[1:],assets

def packages(folder):
    assets={}
    for name in [ZIP,SETUP]:
        path=folder/name
        checksum=folder/(name+'.sha256')
        with path.open('rb') as f:
            require(hashlib.file_digest(f,'sha256').hexdigest()==checksum.read_text().split()[0],
                    'Checksum mismatch for '+name)
        for file in (path,checksum):assets[file.name]=file.stat().st_size
    return assets

class Page(HTMLParser):
    def __init__(self,source):
        super().__init__()
        self.nodes=[]
        self.feed(source)
        self.close()
    def handle_starttag(self,tag,attrs):
        self.nodes.append((tag,dict(attrs)))
    def where(self,key):
        return [attrs for _,attrs in self.nodes if key in attrs]

def validate(get,version,assets):
    require(re.fullmatch(VERSION,version),'Invalid version')
    tag='v'+version
    expected='Version '+version
    base=RELEASES+'download/'+tag+'/'
    files=[ZIP,SETUP] if SETUP in assets else [ZIP]
    for name in files:
        require(assets.get(name) and assets.get(name+'.sha256'),'Missing download or checksum for '+name)
    errors=[]
    for route in ROUTES:
        src=get(route)
        page=Page(src)
        def check(condition,message):
            if not condition:errors.append(route+' '+message)
        check(not any(s in src for s in ('â€','Â·','\ufffd','Ã¢')), 'possible text encoding error')
        check(any(node['href']==SITE+route and node.get('rel')=='canonical' for node in page.where('href')),
              'canonical URL')
        check(any(node['src'].startswith('/site.js?v='+version+'-') for node in page.where('src')),
              'stale site script')
        check(any(node['href'].startswith('/style.css?v='+version+'-') for node in page.where('href')),
              'stale stylesheet')
        links={a['href'] for a in page.where('href')}
        for ref in ['/download/','/guide/','/patch-notes/']:
            if route!=ref:check(ref in links,'missing navigation to '+ref)
        if route=='/guide/':
            check(f'class="guide-version">{version}<' in src,'guide version')
            if SETUP in assets:
                check(SETUP in src and 'Install &amp; restart' in src,'missing current setup and update instructions')
        elif route!='/patch-notes/':
            labels=re.findall(r'>Version ('+VERSION+r')<',src)
            check(labels and all(label==version for label in labels),'version labels')
        if route=='/patch-notes/':
            news=re.search(r'<article\b[^>]*data-tag="([^"]+)"[^>]*>(.*?)</article>',src,re.S)
            check(news and news[1]==tag and f'id="patch-title">{expected}<' in news[2],'latest patch notes')
            check(news and base+files[-1] in news[2] and 'class="upgrade"' in news[2],'upgrade instructions and download')
        else:
            for href in links:
                if href.startswith(RELEASES+'download/'):check(href.startswith(base),'old asset '+href)
        if route in ('/','/download/'):
            check(f'data-version>{expected}<' in src,'static version')
            check(base+files[-1] in links,'missing current primary download')
            check(any(node['href']=='/patch-notes/' for node in page.where('data-release')),'missing local notes')
            size=int(assets[files[-1]]/1048576+.5)
            check(f'data-size>{size} MiB<' in src,'incorrect primary download size')
            if route=='/download/':
                for name in files:
                    check(base+name in links and base+name+'.sha256' in links,'download or checksum missing for '+name)
        if route in ('/','/screenshots/','/features/','/patch-notes/'):
            check(f'data-gallery-version>{expected}<' in src,'gallery release')
    js=get('/site.js')
    if "const bundled='"+tag+"'" not in js:errors.append('/site.js stale offline download or gallery version')
    if SETUP in files and SETUP not in js:errors.append('/site.js update the dynamic download to support setup')
    require(not errors,'\n'.join(errors))
    print('PASS',tag,'all six pages, static downloads, checksums, guide, gallery, latest notes and cache versions')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    where=parser.add_mutually_exclusive_group(required=True)
    where.add_argument('--site',type=Path,help='Staged gh-pages checkout, independent of the application repository')
    where.add_argument('--live',action='store_true',help='Compare public HTML with GitHub latest')
    parser.add_argument('--public-release',action='store_true',help='Check a local site against GitHub latest')
    parser.add_argument('--expected-tag',help='Fail if the stable release has not advanced to this tag')
    parser.add_argument('--wait',type=int,default=0,help='Retry for at most this many seconds during publication')
    args=parser.parse_args()
    app=ElementTree.parse(ROOT/'bridge/Starlemetry.csproj').findtext('PropertyGroup/Version')
    end=time.monotonic()+max(0,args.wait)
    while True:
        try:
            version,assets=public() if args.live or args.public_release else (app,packages(ROOT/'dist'/app))
            require(not args.expected_tag or args.expected_tag=='v'+version,'Latest stable release is v'+version)
            def read(path):
                if args.live:return fetch(SITE+path)
                file=args.site/path.lstrip('/')
                if path.endswith('/'):file=file/'index.html'
                return file.read_text(encoding='utf-8-sig')
            if args.site:require(read('/CNAME').strip()=='starlemetry.com','Restore Pages custom domain')
            validate(read,version,assets)
            return 0
        except (ValueError,KeyError,OSError) as exc:
            print('Site verification failed:',exc,file=sys.stderr,flush=True)
            if time.monotonic()>=end:return 1
            time.sleep(min(30,max(0,end-time.monotonic())))

if __name__=='__main__':sys.exit(main())
