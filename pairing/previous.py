"""Content addresses pinned from the preceding public phone release."""
from pathlib import Path
import hashlib

# Update together after checking the last public app script and its two URLs.
VERSION = "1.0"
SCRIPT = "aef53dedb9bc97a918ad049f83edf8611a46551dfc5362c6476e5dc4331fd13d"
MAP = "atlas-a049c62367164f30896c8d9077d3391a3fc45510b28dbeec9716858fcefd44e0.js"
# Some 0.13.1 tabs still request the earlier atlas on their first map visit.
LEGACY_MAP = "atlas-32002362251827a9a9c83e688da724d3986a0fbd4dfba424caa80b176c42d835.js"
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
    for name in (MAP, THUMBS, LEGACY_MAP):
        if name == LEGACY_MAP and previous is None and not (folder / name).exists():
            continue
        data = (folder / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != Path(name).stem.split("-")[-1]:
            raise ValueError(f"Unexpected content for {name}")
        assets[name] = data
    if THUMBS.encode() not in assets[MAP]:
        raise ValueError("Previous map does not reference the expected directory")
    return assets
