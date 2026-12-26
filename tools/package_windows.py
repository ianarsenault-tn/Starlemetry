"""Build the launcher and ZIP without staging another copy of the model library."""
import hashlib, json, subprocess, sys, zipfile
from pathlib import Path
from xml.etree import ElementTree
import guide

ROOT=guide.ROOT
VERSION=ElementTree.parse(ROOT/'bridge/Starlemetry.csproj').findtext('PropertyGroup/Version')
OUT=ROOT/'dist'/VERSION
PUBLISH=ROOT/'.build/portable'
ARCHIVE=OUT/'Starlemetry-Windows-x64.zip'

def runtime_notices():
    assets=json.loads((ROOT/'bridge/obj/project.assets.json').read_text('utf8'))
    frameworks=assets['project']['frameworks']
    dependencies=next(iter(frameworks.values()))['downloadDependencies']
    for kind in ('Microsoft.NETCore.App','Microsoft.AspNetCore.App'):
        name=kind+'.Runtime.win-x64'
        version=next(x['version'] for x in dependencies if x['name']==name).strip('[]').split(',')[0]
        candidates=[Path(base)/name.lower()/version for base in assets['packageFolders']]
        folder=next(path for path in candidates if path.is_dir())
        for notice in ('LICENSE.txt','THIRD-PARTY-NOTICES.TXT'):
            yield folder/notice,'Notices/'+kind+'/'+notice

def sources():
    yield PUBLISH/'Starlemetry.exe','Starlemetry.exe'
    yield ROOT/'START HERE.html','START HERE.html'
    yield ROOT/'Starlemetry.html','Resources/Starlemetry.html'
    for name in ('LICENSE','NOTICE','TRADEMARKS.md','SDK_VERSION.md','sources.json'):
        yield ROOT/'sdk'/name,'Notices/Star-Citizen-SDK/'+name
    for name in ('protobuf.txt','grpc-dotnet.txt','qrcode-generator.txt'):
        yield ROOT/'bridge/notices'/name,'Notices/'+name
    yield ROOT/'studio/node_modules/three/LICENSE','Notices/three-js.txt'
    yield ROOT/'docs/NOTICE.md','Notices/Starlemetry.txt'
    yield from runtime_notices()
    # Include only the registered set of assets and reject unexpected changes.
    for row in (ROOT/'tools/assets.sha256').read_text('utf8').splitlines():
        sha,name=row.split('  ',1)
        file=ROOT/name
        if not (name.startswith('Models/') and name.endswith('.glb') and '..' not in file.parts
                and hashlib.sha256(file.read_bytes()).hexdigest()==sha):
            raise ValueError('Check model '+name)
        yield file,'Resources/'+name

def build():
    subprocess.run([sys.executable,'-B','studio/build_live.py'],cwd=ROOT,check=True)
    guide.build()
    subprocess.run(['dotnet','publish','bridge/Starlemetry.csproj','-c','Release','--no-restore',
        '--self-contained','true','-p:IncludeNativeLibrariesForSelfExtract=true',
        '-p:EnableCompressionInSingleFile=true','-o',str(PUBLISH)],cwd=ROOT,check=True)
    OUT.mkdir(parents=True,exist_ok=True)
    temp=ARCHIVE.with_suffix('.partial')
    with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as archive:
        for file,name in sources():
            archive.write(file,'Starlemetry/'+name)
    with temp.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    temp.replace(ARCHIVE)
    ARCHIVE.with_suffix('.zip.sha256').write_text(sha+'  '+ARCHIVE.name+'\n',encoding='ascii')
    print(ARCHIVE, ARCHIVE.stat().st_size,sha,flush=True)
    import build_setup
    build_setup.build(ARCHIVE,VERSION)

if __name__=='__main__':build()
