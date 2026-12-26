"""Content addresses pinned from the preceding public phone release."""
from pathlib import Path
import hashlib

# Update together after checking the last public app script and its two URLs.
VERSION = "0.13.1"
SCRIPT = "b67e03a7369c67a60d4659f764744b399047fdb51daa664bd192fb33afbaeb99"
MAP = "atlas-32002362251827a9a9c83e688da724d3986a0fbd4dfba424caa80b176c42d835.js"
THUMBS = "thumbs-4e94969d6e4060b04c9ed689a2be3068b2af3478ff20a1462f6d2d4ea43054d8.json"


def previous_assets(previous: Path | None, output: Path):
    folder = previous if previous is not None else output
    if previous is None and not (output / MAP).exists():
        print(f"Development build. Supply --previous-mobile with {VERSION} before deploying.")
        return {}
    if previous is not None:
        script = (folder / "app.js").read_bytes()
        if hashlib.sha256(script).hexdigest() != SCRIPT or MAP.encode() not in script:
            raise ValueError(f"Expected the verified {VERSION} phone app")
    assets = {}
    for name in (MAP, THUMBS):
        data = (folder / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != Path(name).stem.split("-")[-1]:
            raise ValueError(f"Unexpected content for {name}")
        assets[name] = data
    if THUMBS.encode() not in assets[MAP]:
        raise ValueError("Previous map does not reference the expected directory")
    return assets
