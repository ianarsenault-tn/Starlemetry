"""Exercise setup, update, rollback and removal using a disposable Windows shell."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
import sys

from installation import digest
from portable import DEFAULT_ARCHIVE
from integration import ROOT


def run(folder):
    csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    packages = []
    for kind in ("Setup", "Patch"):
        package, = folder.glob(f"Starlemetry-{kind}-*.exe")
        if digest(package) != Path(str(package) + ".sha256").read_text().split()[0]:
            raise ValueError("Checksum mismatch for " + package.name)
        packages.append(package)
    with TemporaryDirectory(prefix="starlemetry-setup-", dir=os.environ.get("STARLEMETRY_TEST_TEMP") or ROOT / ".build") as tmp:
        # Bind the platform boundaries in the test assembly only. Neither setup
        # nor its payload is started. All real .lnk files stay under tmp.
        sandbox = Path(tmp)
        probe = sandbox / "Lifecycle.exe"
        sources = []
        aliases = ["Environment", "Process", "Registry", "MessageBox", "Assembly", "Build"]
        header = "".join(f"using {key} = Rehearsal.{key};\n" for key in aliases)
        for name in ("Deployment.cs", "Package.cs", "SetupTicket.cs", "Setup.cs", "Launcher.cs"):
            code = (ROOT / "installer" / name).read_text(encoding="utf-8-sig")
            source = sandbox / name
            source.write_text(header + code, encoding="utf-8")
            sources.append(source)
        env = dict(os.environ, TEMP=tmp, TMP=tmp)
        options = dict(creationflags=subprocess.CREATE_NO_WINDOW, cwd=tmp, env=env, check=True, timeout=120)
        subprocess.run([csc, "/nologo", "/platform:x64", "/codepage:65001", "/out:" + str(probe),
                        "/main:Rehearsal.Lifecycle", "/reference:System.IO.Compression.dll",
                        "/reference:System.IO.Compression.FileSystem.dll",
                        "/win32icon:" + str(ROOT / "brand/Starlemetry.ico"),
                        *sources, ROOT / "installer/SetupLifecycle.cs"], **options)
        try:
            result = subprocess.run([probe, *packages], capture_output=True, **options)
        except subprocess.CalledProcessError as error:
            raise RuntimeError(error.stderr.decode("utf-8", errors="replace")) from error
        print(result.stdout.decode("utf-8", errors="replace").strip())
        if result.stdout.count(b"PASS ") != 4:
            raise RuntimeError("Incomplete installation rehearsal")


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_ARCHIVE.parent)
