# Keep Starlemetry.com current

Apply this procedure to **every stable release**, including small patches. Stage the site and app together. Keep the live site on the latest published stable version during development. A prerelease belongs on its own clearly labeled release page.

## Keeping the guide in sync

The staging tool runs the app's map resolver with Node. It refreshes the number of sites, pins, facilities and stations in the hosted guide. It checks the mining counts against the packaged guide and updates coverage on Features. If a new resource survey changes the counts, update the scope and game version in the packaged guide first. Review the links and illustrations as well. Old patch notes keep the counts from the day they shipped.

The hosted guide also pulls the paired display, warning and replay instructions from the packaged user guide. When the controls or shortcuts change, refresh the matching Features links, the keyboard reference and the replay image in the gallery and guide. Run the browser check against both phone and desktop sizes. Use simulator data in public screenshots.

The setup checklist and restore steps in the hosted guide are also generated from the packaged guide. Capture the PC flow at a narrow width for the guide and at full desktop size for the gallery. Use a fresh simulator profile for the atlas screenshot, then compare two synthetic profiles for the restore illustration. Keep the guide, screenshots and current release notes together when checking the preview. Run the setup window check against the final installer. Compare its standard and scaled images for legibility and copy the standard image to both **docs/screenshots/windows-setup.png** and **media/windows-setup.png** in the Pages checkout. Use the same screenshot wherever a filename is shared.

## Before publication

1. Start with a clean, separate checkout of the current **gh-pages** branch. Confirm the remote head. Keep **CNAME** set to **starlemetry.com**. Preserve the star field, page transitions, reduced motion behavior and icon assets.
2. Build the final Windows packages. Use the version in **bridge/Starlemetry.csproj**. Check the packaged guide and review the change list against the app. Update the README, wiki and hosted guide in the same release.
3. Update the home page, features, gallery, download page, guide and patch notes. Check the page metadata, static version labels, shared script's bundled tag, cache versions and all download sizes. Point **Download** to the full Windows installer, provide the portable ZIP and both SHA-256 links on the download page. The smaller patch is for the updater. Keep static links working if JavaScript or GitHub is unavailable.
4. Keep historical notes and their original links. Put the new version, changes and upgrade instructions first. Refresh the illustrated guide and gallery with current-build screenshots of changed screens. Check desktop and phone layouts. Remove private pairing codes, identities and telemetry. Review factual accuracy by hand. The automated check cannot tell if an illustration still matches the UI.
5. Write **docs/releases/VERSION.json** using the newest reviewed file as a starting point. Select a reviewed gallery image, link existing guide topics and write upgrade instructions. Include changes since the most recent public release if development previews were skipped.
6. Run the staging tool in a dedicated local Pages branch. The installer template is in the separate Pages repository at **d925c69**. The version with synced routes and the planning chapter is **1e9b477**. Later releases start from the public Pages tree with the same template. Review any new upstream edits before updating the template. The tool checks local packages before changing the six HTML files and the shared script. It uses the current offline manual for software updates, control pages, import and export, adaptive Flight and planning. Other sections, screenshots and feature descriptions still require editorial review.
7. Check the full diff, especially release notes and links to previous versions. A rerun replaces a preview of the same version. Advancing past an unpublished preview replaces its notes instead of listing it as a previous release. Run the following in the app repository using Python 3.11 or newer. The browser test also uses Playwright Chromium.

```powershell
python -B tools/stage_site.py --site PATH_TO_GH_PAGES_PREVIEW
python -B checks/release_site.py --site PATH_TO_GH_PAGES_PREVIEW --preview
python -B checks/site_history.py --site PATH_TO_GH_PAGES_PREVIEW
python -B checks/site_preview.py --site PATH_TO_GH_PAGES_PREVIEW --proof .build/verified
python -B checks/release_docs.py --site PATH_TO_GH_PAGES_PREVIEW --wiki PATH_TO_WIKI_PREVIEW --notes .build/verified/RELEASE.md
```

Review the resulting GitHub release draft alongside the matching wiki release notes. The documentation check uses the current release JSON, the three final packages and checksums, GitHub links to the prospective tag, local section links and the separate wiki and site trees. It skips historical notes and external URLs. Keep the draft outside the public asset folder. Recreate it after rebuilding. Review the signing notice if the Windows signing process changes.

An undated preview fails the publication check. After approval, set the actual publication date in ISO format, repeat the checks and verify the deployment branch and package checksums. These commands do not publish.

```powershell
python -B tools/stage_site.py --site PATH_TO_GH_PAGES_PREVIEW --date YYYY-MM-DD
python -B checks/release_site.py --site PATH_TO_GH_PAGES_PREVIEW
```

## At publication

After release approval, publish the verified packages with their checksums, the corresponding mobile client and guides, and the reviewed website. Confirm the tag is the latest stable GitHub release and the Pages deployment serves the intended revision. Run the live check with the exact published tag, replacing the example.

```powershell
python -B checks/release_site.py --live --expected-tag v1.0 --wait 900
```

The read-only **Check Starlemetry.com against the published release** workflow runs on stable release publication once present on GitHub. It allows up to 15 minutes for Pages propagation. A weekly check also catches drift between releases. Run it manually against the current stable release when needed. The check compares the published checksum files with GitHub’s asset digests. Keep release hashes out of the guide and link to the matching checksums instead. The check also follows section references across the six pages so a guide heading change cannot silently break an old link. Check the public downloads against the release checksums separately, including a clean installation and upgrade. Confirm navigation, on-site guide search, screenshots, notes, pairing and download links on phone and desktop. Record the app and Pages commits in the release log.

If the check fails, investigate the published tag, uploaded assets, version text, cache keys and Pages deployment. Correct the source and rerun the check. A new download URL by itself does not update player instructions.
