"""Read-only release check for the staged Pages tree or public Starlemetry site."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree
import hashlib, json, re, sys, time
from urllib.parse import unquote, urljoin, urlsplit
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

def fetch(url,*,release_asset=False):
    req=Request(url,headers={'User-Agent':'Starlemetry-site-check','Cache-Control':'no-cache'})
    with urlopen(req,timeout=15) as r:
        # Only request release files at a validated GitHub URL. GitHub redirects to signed storage.
        final=r.geturl()
        require(r.status==200 and (final==url or release_asset and
                final.startswith('https://release-assets.githubusercontent.com/')),'Unexpected URL or status for '+url)
        data=r.read(2_000_001)
        require(len(data)<=2_000_000,'Oversized response for '+url)
        return data.decode('utf-8-sig')

def check_digest(name,expected,source):
    fields=source.split()
    require(len(fields)==2 and fields[1]==name and re.fullmatch('[0-9a-f]{64}',fields[0]) and
            expected=='sha256:'+fields[0], 'Wrong digest or filename in '+name+'.sha256')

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
        if name in (ZIP,SETUP):
            check_digest(name,asset.get('digest'),fetch(asset['browser_download_url']+'.sha256',release_asset=True))
    return tag[1:],assets

def packages(folder):
    assets={}
    for name in [ZIP,SETUP]:
        path=folder/name
        checksum=folder/(name+'.sha256')
        with path.open('rb') as f:
            check_digest(name,'sha256:'+hashlib.file_digest(f,'sha256').hexdigest(),checksum.read_text())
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

def validate(get,version,assets,*,preview=False):
    require(re.fullmatch(VERSION,version),'Invalid version')
    tag='v'+version
    expected='Version '+version
    base=RELEASES+'download/'+tag+'/'
    if tuple(map(int,version.split('.'))) >= (0,15):
        require(SETUP in assets,'Windows setup is missing from this release')
    files=[ZIP,SETUP] if SETUP in assets else [ZIP]
    for name in files:
        require(assets.get(name) and assets.get(name+'.sha256'),'Missing download or checksum for '+name)
    errors=[]
    targets={}
    anchors=set()
    for route in ROUTES:
        src=get(route)
        page=Page(src)
        targets[route]=[node['id'] for node in page.where('id')]
        for node in page.where('href'):
            dest=urlsplit(urljoin(SITE+route,node['href']))
            if dest.netloc==urlsplit(SITE).netloc and dest.fragment and dest.path in ROUTES:
                anchors.add((route,dest.path,unquote(dest.fragment)))
        require(preview or 'data-release-preview' not in src,'Preview has no approved release date')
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
        if route!='/patch-notes/':
            cache_versions=re.findall(r'(?:/media/[^"?]*\?v=v|/guide/guide\.(?:js|css)\?v=|/Starlemetry/blob/v)('+VERSION+r')',src)
            check(all(number==version for number in cache_versions),'stale media, guide cache or source link')
        if route=='/guide/':
            check(not re.search(r'\b[0-9a-fA-F]{64}\b',src),'replace copied hashes with the matching download checksum link')
            check('.sha256' in src and '/download/' in links,'missing checksum instructions')
            check(f'class="guide-version">{version}<' in src,'guide version')
            if SETUP in assets:
                check(SETUP in src and 'Install &amp; restart' in src,'missing current setup and update instructions')
                check(all(s in src for s in ['workspaces.json','organize-control-pages','Flight display','Keep screen awake']),
                      'check MFD and Flight instructions')
            if tuple(map(int,version.split('.'))) >= (0,16):
                check('navigation.json' in src and 'save-places-and-plan-a-trip' in src and 'Add stop' in src and
                      'Your device waypoint belongs to this session' not in src,'check saved route instructions')
                check('id="find-mining-areas"' in src and 'Clear layer' in src and 'SCMINER' in src and
                      'Levski' in src and 'Interior' in src,'check mining and station directions')
            if tuple(map(int,version.split('.'))) >= (0,17):
                check(all(s in src for s in ['id="bookmark-and-review-a-flight"', 'Shift+B',
                      'id="choose-flight-warnings"', 'flight-moments.png']), 'check replay and warning instructions')
            if tuple(map(int,version.split('.'))) >= (0,18):
                check(all(s in src for s in ['id="set-up-your-first-flight"', 'id="back-up-and-restore-settings"',
                      'Review previous settings','Restore &amp; reload','settings-backup-narrow.png','setup-guide-narrow.png','setup-atlas.jpg']),
                      'check backup and first flight instructions')
            if tuple(map(int,version.split('.'))) >= (0,19):
                check('the display requests fresh readings' in src and 'link controls again' in src and
                      'id="navigate-on-a-phone-or-tablet"' in src,'check paired display recovery')
            if tuple(map(int,version.split('.'))) >= (1,0):
                check('windows-setup.png?v='+tag in src and 'Starlemetry-Setup-x64.exe' in src
                      and 'Open Starlemetry' in src,'missing Windows installation guidance')
        elif route=='/features/' and tuple(map(int,version.split('.'))) >= (0,16):
            check('/guide/#find-mining-areas' in src,'missing mining reference link')
            if tuple(map(int,version.split('.'))) >= (0,17):
                check('/guide/#choose-flight-warnings' in src and '/guide/#bookmark-and-review-a-flight' in src,
                      'missing replay and warning links')
            if tuple(map(int,version.split('.'))) >= (0,18):
                check('/guide/#set-up-your-first-flight' in src and '/guide/#back-up-and-restore-settings' in src,
                      'missing setup and backup links')
            if tuple(map(int,version.split('.'))) >= (0,19):
                check('/guide/#navigate-on-a-phone-or-tablet' in src,'missing paired recovery link')
        if route not in ('/patch-notes/','/guide/'):
            labels=re.findall(r'>Version ('+VERSION+r')<',src)
            check(labels and all(label==version for label in labels),'version labels')
        if route=='/patch-notes/':
            check(src.count('data-tag="'+tag+'"')==1,'expected a single latest release entry')
            news=re.search(r'<article\b[^>]*data-tag="([^"]+)"[^>]*>(.*?)</article>',src,re.S)
            check(news and news[1]==tag and f'id="patch-title">{expected}<' in news[2],'latest patch notes')
            if not preview:check(news and '<time datetime="' in news[2],'missing release date')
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
            if SETUP in files:
                check(any(a['href']==base+SETUP for a in page.where('data-setup')),'installer link missing')
                if route=='/download/':
                    check(f'data-zip-size>{int(assets[ZIP]/1048576+.5)} MiB<' in src,'incorrect ZIP size')
            if route=='/download/':
                for name in files:
                    check(base+name in links and base+name+'.sha256' in links,'download or checksum missing for '+name)
        if route in ('/','/screenshots/','/features/','/patch-notes/'):
            check(f'data-gallery-version>{expected}<' in src,'gallery release')
    # A valid download does not guarantee that its setup instructions still open.
    for origin,path,anchor in sorted(anchors):
        if targets[path].count(anchor)!=1:
            errors.append(f'{origin} missing or ambiguous section {path}#{anchor}')
    js=get('/site.js')
    if "const bundled='"+tag+"'" not in js:errors.append('/site.js stale offline download or gallery version')
    if SETUP in files and SETUP not in js:errors.append('/site.js update the dynamic download to support setup')
    require(not errors,'\n'.join(errors))
    print('PASS',tag,'all six pages, static downloads, checksums, guide, gallery, latest notes and cache versions,',
          len(anchors),'section links')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    where=parser.add_mutually_exclusive_group(required=True)
    where.add_argument('--site',type=Path,help='Staged gh-pages checkout, independent of the application repository')
    where.add_argument('--live',action='store_true',help='Compare public HTML with GitHub latest')
    parser.add_argument('--preview',action='store_true',help='Allow undated notes in a staged local preview only')
    parser.add_argument('--public-release',action='store_true',help='Check a local site against GitHub latest')
    parser.add_argument('--expected-tag',help='Fail if the stable release has not advanced to this tag')
    parser.add_argument('--wait',type=int,default=0,help='Retry for at most this many seconds during publication')
    parser.add_argument('--package-dir',type=Path,help='Local candidate directory with packages and checksums')
    args=parser.parse_args()
    if args.preview and (args.live or args.public_release):parser.error('Preview is for unpublished local packages only')
    app=ElementTree.parse(ROOT/'bridge/Starlemetry.csproj').findtext('PropertyGroup/Version')
    end=time.monotonic()+max(0,args.wait)
    while True:
        try:
            version,assets=public() if args.live or args.public_release else (app,packages(args.package_dir or ROOT/'dist'/app))
            require(not args.expected_tag or args.expected_tag=='v'+version,'Latest stable release is v'+version)
            def read(path):
                if args.live:return fetch(SITE+path)
                file=args.site/path.lstrip('/')
                if path.endswith('/'):file=file/'index.html'
                return file.read_text(encoding='utf-8-sig')
            if args.site:require(read('/CNAME').strip()=='starlemetry.com','Restore Pages custom domain')
            validate(read,version,assets,preview=args.preview)
            return 0
        except (ValueError,KeyError,OSError) as exc:
            print('Site verification failed:',exc,file=sys.stderr,flush=True)
            if time.monotonic()>=end:return 1
            time.sleep(min(30,max(0,end-time.monotonic())))

if __name__=='__main__':sys.exit(main())
