# Keep Starlemetry.com current

Apply this procedure to **every stable release**, including small patches. Stage the site and app together. Keep the live site on the latest published stable version during development. A prerelease belongs on its own clearly labeled release page.

## Before publication

1. Start with a clean, separate checkout of the current **gh-pages** branch. Confirm the remote head. Keep **CNAME** set to **starlemetry.com**. Preserve the star field, page transitions, reduced motion behavior and icon assets.
2. Build the final Windows packages. Use the version in **bridge/Starlemetry.csproj**. Check the packaged guide and review the change list against the app. Update the README, wiki and hosted guide in the same release.
3. Update the home page, features, gallery, download page, guide and patch notes. Check the page metadata, static version labels, shared script's bundled tag, cache versions and all download sizes. Point **Download** to the full Windows installer, provide the portable ZIP and both SHA-256 links on the download page. The smaller patch is for the updater. Keep static links working if JavaScript or GitHub is unavailable.
4. Keep historical notes and their original links. Put the new version, changes and upgrade instructions first. Refresh the illustrated guide and gallery with current-build screenshots of changed screens. Check desktop and phone layouts. Remove private pairing codes, identities and telemetry. Review factual accuracy by hand. The automated check cannot tell if an illustration still matches the UI.
5. Run the staging check below from the matching app checkout. It compares **dist** files, checksums and the staged HTML, including the version of the shared script. Review any failures before publication.

```powershell
python -B checks/release_site.py --site PATH_TO_GH_PAGES
```

## At publication

After release approval, publish the verified packages with their checksums, the corresponding mobile client and guides, and the reviewed website. Confirm the tag is the latest stable GitHub release and the Pages deployment serves the intended revision. Run the live check with the exact published tag, replacing the example.

```powershell
python -B checks/release_site.py --live --expected-tag v0.13.1 --wait 900
```

The read-only **Check Starlemetry.com against the published release** workflow runs on stable release publication once present on GitHub. It allows up to 15 minutes for Pages propagation. It can also be run manually against the current stable release. Use the manual command if there is no workflow run. Check the public downloads against the release checksums separately, including a clean installation and upgrade. Confirm navigation, on-site guide search, screenshots, notes, pairing and download links on phone and desktop. Record the app and Pages commits in the release log.

If the check fails, investigate the published tag, uploaded assets, version text, cache keys and Pages deployment. Correct the source and rerun the check. A new download URL by itself does not update player instructions.
