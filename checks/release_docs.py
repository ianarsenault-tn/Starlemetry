"""Check the release's README, packaged guide, wiki and Pages links without network access."""
import argparse
from functools import cache
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

from release_site import ROOT, REPO, VERSION, ZIP, SETUP, Page, check_digest, require


@cache
def anchors(path):
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix == ".html":
        return {item["id"] for item in Page(text).where("id")}
    return {re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-")
            for heading in re.findall(r"^#{1,6} (.+)$", text, re.M)}


def resolve(source, link, wiki, site, tag, assets):
    url = urlsplit(link)
    path = unquote(url.path)
    if url.hostname == "starlemetry.com":
        target = site / path.lstrip("/")
        if target.is_dir():
            target /= "index.html"
    elif url.hostname == "raw.githubusercontent.com" and path.startswith(f"/{REPO}/"):
        prefix = f"/{REPO}/{tag}/"
        require(path.startswith(prefix), "Stale image or source tag")
        target = ROOT / path.removeprefix(prefix)
    elif url.hostname == "github.com" and path.startswith(f"/{REPO}/"):
        path = path.removeprefix(f"/{REPO}/")
        if path.startswith("wiki"):
            target = wiki / ((path[5:] or "Home").replace(" ", "-") + ".md")
        elif path.startswith("blob/"):
            require(path.startswith(f"blob/{tag}/"), "Stale repository tag")
            target = ROOT / path.removeprefix(f"blob/{tag}/")
        elif path.startswith("releases/"):
            require(path in {"releases/latest", f"releases/tag/{tag}"} or
                    path in {f"releases/download/{tag}/{name}" for name in assets},
                    "Unknown release or download")
            return True
        else:
            return False
    elif url.scheme or url.netloc:
        return False
    else:
        target = source.parent / path if path else source
    target = target.resolve()
    require(any(target.is_relative_to(folder) for folder in (ROOT, wiki, site)), "Outside release trees")
    require(target.is_file(), "Missing file")
    if url.fragment:
        require(unquote(url.fragment) in anchors(target), "Missing section")
    return True


def verify(wiki, site, version, data, assets):
    tag = "v" + version
    files = [ROOT / "README.md", *(ROOT / "docs").glob("*.md"), *wiki.glob("*.md")]
    counter, errors = 0, []
    for capture in (ROOT / "docs/screenshots").iterdir():
        if capture.suffix.lower() not in {".jpg", ".png"}:
            continue
        name = "layout.jpg" if capture.name == "ship-layout.jpg" else capture.name
        hosted = site / "media" / name
        require(hosted.is_file(), f"Missing Pages screenshot {name}")
        require(capture.read_bytes() == hosted.read_bytes(), f"Screenshot differs from Pages {name}")
    for source in files:
        text = source.read_text(encoding="utf-8-sig")
        if source == wiki / "Release-notes.md":
            text = text.split("\n## ", 1)[0]
            require(data["title"] in text and data["upgrade"] in text, "Stale wiki notes")
            for heading, item in data["changes"]:
                require(heading in text and item in text, "Wiki is missing " + heading)
        if source in (ROOT / "README.md", wiki / "Home.md"):
            require(f"/releases/download/{tag}/{SETUP}" in text, f"Refresh setup in {source.name}")
        links = re.findall(r'\]\(([^)\s]+)\)|src="([^"]+)"', text)
        targets = [a or b for a, b in links]
        if source.parent == wiki:
            targets.extend(title.split("|")[-1].replace(" ", "-") + ".md"
                           for title in re.findall(r"\[\[([^\]]+)\]\]", text))
        for link in targets:
            try:
                counter += resolve(source, link, wiki, site, tag, assets)
            except ValueError as error:
                errors.append(f"{source.name} · {error} · {link}")
    require(not errors, "\n".join(errors))
    print(f"PASS {counter} local and release links in {len(files)} documents for {tag}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wiki", type=Path, required=True)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--notes", type=Path, help="Write a draft GitHub release body with verified checksums")
    parser.add_argument('--package-dir',type=Path,help='Local candidate directory with packages and checksums')
    args = parser.parse_args()
    version = ElementTree.parse(ROOT / "bridge/Starlemetry.csproj").findtext(".//Version")
    require(re.fullmatch(VERSION, version), "Invalid release version")
    folder = args.package_dir or ROOT / "dist" / version
    data = json.loads((ROOT / f"docs/releases/{version}.json").read_text(encoding="utf-8"))
    patches = list(folder.glob("Starlemetry-Patch-x64-*.exe"))
    require(len(patches) == 1 and re.fullmatch(r"Starlemetry-Patch-x64-[a-f0-9]{64}\.exe", patches[0].name),
            "Expected a single patch for the current model set")
    assets = [SETUP, ZIP, patches[0].name]
    wiki, site = args.wiki.resolve(), args.site.resolve()
    require((wiki / "Release-notes.md").is_file() and (wiki / "Home.md").is_file(), "Missing wiki")
    require((site / "guide/index.html").is_file(), "Missing Pages guide")
    verify(wiki, site, version, data, assets + [name + ".sha256" for name in assets])
    if args.notes:
        sums = []
        for name in assets:
            with (folder / name).open("rb") as handle:
                digest = hashlib.file_digest(handle, "sha256").hexdigest()
            check_digest(name, "sha256:" + digest, (folder / (name + ".sha256")).read_text())
            sums.append(f"{digest}  {name}")
        base = f"https://github.com/{REPO}/releases/download/v{version}/"
        paragraphs = [
            "## " + data["title"],
            f"**[Download Windows setup]({base}{SETUP})** · [Portable ZIP]({base}{ZIP}) · "
            "[Illustrated guide](https://starlemetry.com/guide/)",
            "Windows x64. Setup installs for your Windows account. These builds are unsigned, so Windows "
            "may show an unknown publisher warning. Check the download against its SHA-256 below before running it. "
            "Leave the smaller patch to the built-in updater.",
            "### Upgrading", data["upgrade"], "### What changed",
            *(f"**{title}.** {item}" for title, item in data["changes"]),
            "### SHA-256", chr(96) * 3 + "\n" + "\n".join(sums) + "\n" + chr(96) * 3,
        ]
        args.notes.write_text("\n\n".join(paragraphs) + "\n", encoding="utf-8")
        print(f"PASS three verified SHA-256 values in {args.notes}")


if __name__ == "__main__":
    main()
