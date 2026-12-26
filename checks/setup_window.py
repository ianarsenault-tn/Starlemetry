"""Inspect the real Windows setup and patch forms without touching shell integration."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os, subprocess, sys
from installation import digest
from portable import DEFAULT_ARCHIVE
from integration import PROOF, ROOT

def run(folder):
    PROOF.mkdir(parents=True,exist_ok=True)
    csc=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    with TemporaryDirectory(dir=ROOT/'.build') as tmp:
        probe=Path(tmp)/'InspectSetup.exe'
        def execute(command):
            result=subprocess.run(command,creationflags=subprocess.CREATE_NO_WINDOW,cwd=tmp,timeout=30,capture_output=True)
            print(result.stdout.decode('utf8',errors='replace').strip(),flush=True)
            if result.returncode:raise RuntimeError(result.stderr.decode('utf8',errors='replace'))
        execute([csc,'/nologo','/platform:x64','/out:'+str(probe),'/win32icon:'+str(ROOT/'brand/Starlemetry.ico'),
                 '/win32manifest:'+str(ROOT/'installer/app.manifest'),ROOT/'installer/InspectSetup.cs'])
        for kind in ('Setup','Patch'):
            exe,=folder.glob('Starlemetry-'+kind+'-*.exe')
            assert digest(exe)==Path(str(exe)+'.sha256').read_text().split()[0]
            for scale in ('1','1.5'):
                execute([probe,exe,kind.lower(),scale,PROOF/f'installer-{kind}-{scale}.png'])
        print('PASS packaged setup and standalone patch prompts, bounds, shortcut selection and cancellation')

if __name__=='__main__':
    run(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else DEFAULT_ARCHIVE.parent)
