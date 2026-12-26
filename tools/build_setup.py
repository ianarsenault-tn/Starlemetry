"""Create the offline per-user installer and the model-reusing patch from the verified ZIP."""
import hashlib
import os
import re
import subprocess
import zipfile
from pathlib import Path
from package_windows import ROOT, VERSION, ARCHIVE

TOOLS=ROOT/'installer'
WORK=ROOT/'.build'/'setup'
CSC=Path(os.environ.get('WINDIR',r'C:\Windows'))/'Microsoft.NET'/'Framework64'/'v4.0.30319'/'csc.exe'

def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def compile_exe(target, sources, resources=()):
    command=[str(CSC),'/nologo','/target:winexe','/platform:x64','/optimize+','/codepage:65001',
             '/reference:System.IO.Compression.dll','/reference:System.IO.Compression.FileSystem.dll',
             '/win32icon:'+str(ROOT/'brand/Starlemetry.ico'),'/win32manifest:'+str(TOOLS/'app.manifest'),
             '/out:'+str(target)]
    command.extend('/resource:'+str(file)+','+name for file,name in resources)
    subprocess.run(command+[str(TOOLS/'Deployment.cs'),str(WORK/'Version.cs'),*map(str,sources)],check=True,cwd=WORK)

def build(archive=ARCHIVE,version=VERSION):
    if not CSC.is_file():raise RuntimeError('Build setup on 64-bit Windows with .NET Framework 4.8.')
    if digest(archive)!=archive.with_suffix('.zip.sha256').read_text().split()[0]:raise ValueError('ZIP checksum changed.')
    if not re.fullmatch(r'\d+\.\d+(\.\d+){0,2}',version):raise ValueError('Invalid release number')
    WORK.mkdir(parents=True,exist_ok=True)
    (WORK/'Version.cs').write_text('using System.Reflection;\n[assembly:AssemblyTitle("Starlemetry")]\n'
        '[assembly:AssemblyProduct("Starlemetry")]\n[assembly:AssemblyVersion("'+version+'")]\n',encoding='utf8')
    starter=WORK/'starter.exe'
    compile_exe(starter,[TOOLS/'Launcher.cs'])
    slim=WORK/'patch.zip'
    inventory=WORK/'package.sha256'
    hashes=[]
    with zipfile.ZipFile(archive) as full,zipfile.ZipFile(slim,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as patch:
        for entry in full.infolist():
            name=entry.filename.removeprefix('Starlemetry/')
            if name==entry.filename or '..' in Path(name).parts or name.startswith(('/','\\')):
                raise ValueError('Unexpected archive path')
            with full.open(entry) as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
            hashes.append(sha+'  '+name+'\n')
            if not name.startswith('Resources/Models/'):patch.writestr(entry,full.read(entry))
    inventory.write_bytes(''.join(hashes).encode('utf8'))
    for label,package in [('Patch',slim),('Setup',archive)]:
        cfg=WORK/'Build.cs'
        cfg.write_text('internal static class Build {public static readonly bool Patch='+str(label=='Patch').lower()+
                       ';public const string Release="'+version+'";public const string StarterDigest="'+digest(starter)+'";}',encoding='utf8')
        model_id=hashlib.sha256((ROOT/'tools/assets.sha256').read_text('utf8').encode('utf8')).hexdigest()
        suffix='-'+model_id if label=='Patch' else ''
        out=archive.parent/('Starlemetry-'+label+'-x64'+suffix+'.exe')
        compile_exe(out,[cfg,TOOLS/'Package.cs',TOOLS/'SetupTicket.cs',TOOLS/'Setup.cs'],
            [(starter,'starter.exe'),(package,'payload.zip'),(inventory,'package.sha256')])
        sha=digest(out)
        out.with_suffix('.exe.sha256').write_text(sha+'  '+out.name+'\n',encoding='ascii')
        print(out.name,out.stat().st_size,sha,flush=True)

if __name__=='__main__':build()
