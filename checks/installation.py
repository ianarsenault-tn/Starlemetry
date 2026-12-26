"""Exercise the shipping setup, patch and rollback code under a unique TEMP.
No registry, real-profile, Start menu, or game changes.
"""
import hashlib, os, subprocess, zipfile
from pathlib import Path
from unittest.mock import patch
from portable import DEFAULT_ARCHIVE, extracted_build
from integration import ROOT

def digest(file):
    with file.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def run(before=None, after=None, rollback=True, managed=None):
    dist=DEFAULT_ARCHIVE.parent
    setup=dist/'Starlemetry-Setup-x64.exe'
    fingerprint=hashlib.sha256((ROOT/'tools/assets.sha256').read_text('utf8').encode()).hexdigest()
    update=dist/f'Starlemetry-Patch-x64-{fingerprint}.exe'
    assert update.stat().st_size<setup.stat().st_size
    for file in (setup,update,DEFAULT_ARCHIVE):
        assert digest(file)==Path(str(file)+'.sha256').read_text().split()[0]
    with extracted_build() as tmp, patch.dict(os.environ,TEMP=tmp,TMP=tmp,DOTNET_BUNDLE_EXTRACT_BASE_DIR=tmp+'/bundle'):
        work=Path(tmp)
        root=work/'Starlemetry-install-check'
        pointer=root/'current.txt'
        profile=work/'Starlemetry-simulator'
        profile.mkdir()
        (profile/'keep.txt').write_bytes(os.urandom(128))
        def snapshot():
            return {str(f.relative_to(profile)):digest(f) for f in profile.rglob('*') if f.is_file()}
        def invoke(exe,*args,failed=False,mode='--verify-only'):
            prev=snapshot()
            result=subprocess.run([str(exe),mode,*map(str,args)],cwd=tmp,capture_output=True,
                                  creationflags=subprocess.CREATE_NO_WINDOW,timeout=160)
            assert result.returncode==int(failed),(result.returncode,result.stderr[:300])
            assert prev==snapshot(),'setup modified profile'
            return pointer.read_text().splitlines() if pointer.exists() else []
        original_build=before(work) if before else None
        assert not invoke(update,work/'missing',failed=True)
        if managed:
            old_setup,verify=managed
            old,=invoke(old_setup)
            assert digest(root/old/'Starlemetry.exe')==digest(original_build/'Starlemetry.exe')
            new,prior=invoke(update,root/old)
            assert prior==old and old!=new
            assert digest(root/new/'Starlemetry.exe')!=digest(root/old/'Starlemetry.exe')
            verify(root/new/'Starlemetry.exe',False)
            assert invoke(setup,mode='--verify-rollback')==[old,new]
            verify(root/old/'Starlemetry.exe',True)
            assert invoke(setup,mode='--verify-rollback')==[new,old]
            verify(root/new/'Starlemetry.exe',False)
            first,previous=invoke(setup)
            assert previous==new
        else:
            first,=invoke(setup)
        assert (root/'Start Starlemetry.exe').is_file()
        csc=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
        probe=work/'CheckLinks.exe'
        for command in ([csc,'/nologo','/platform:x64','/out:'+str(probe),ROOT/'installer/Deployment.cs',
                         ROOT/'installer/CheckLinks.cs'],[probe]):
            subprocess.run(command,cwd=work,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30,check=True)
        print('PASS temporary Windows shortcuts, rollback arguments, unrelated targets and removal')
        if original_build:
            upgrade,previous=invoke(update,original_build)
            assert previous==first
            first=upgrade
            print('PASS applying patch using a prior ZIP as its model source')
        print('PASS missing base rejected, full setup activated under isolated TEMP')
        source=root/first
        extra=source/'keep-me.txt'
        extra.write_text('not in the package')
        model=source/'Resources/Models/Aberdeen.glb'
        original=model.read_bytes()
        model.write_bytes(b'damaged')
        assert invoke(update,source,failed=True)[0]==first
        assert {d.name for d in root.glob('app-*')}==set(pointer.read_text().splitlines())
        model.write_bytes(original)
        new,old=invoke(update,source)
        assert old==first and old!=new
        assert extra.is_file()
        with zipfile.ZipFile(DEFAULT_ARCHIVE) as z:
            for item in z.namelist():
                rel=item.removeprefix('Starlemetry/')
                with z.open(item) as stream:expected=hashlib.file_digest(stream,'sha256').hexdigest()
                assert digest(root/new/rel)==expected and digest(root/old/rel)==expected,rel
            print('PASS corrupt model rejection and byte parity of',len(z.namelist()),'files in setup, patch and ZIP')
        if rollback:
            assert invoke(setup,mode='--verify-rollback')==[old,new]
            assert invoke(setup,mode='--verify-rollback')==[new,old]
            latest,previous=invoke(update,root/new)
            assert previous==new and list(source.iterdir())==[extra]
            new=latest
            print('PASS rollback, return and managed cleanup preserved untracked files')
        if after:after(work,root/new/'Starlemetry.exe')

if __name__=='__main__':run()
