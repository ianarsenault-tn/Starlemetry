# Star map expansion for 0.16

## Local verification

The 0.16 preview includes 60 station facilities across 41 stations. Levski now has 11 interior destinations with floor and service notes, including the refinery and supply shop. Its ten new entries have no invented coordinates. All 981 original destination IDs remain selectable. The surface directory is unchanged at 531 entries and 489 approximate positions.

The optional **Mining** layer has a hand-reviewed selection of 189 equipment, area and material associations. It covers 22 materials, 25 worlds and five belts across Stanton, Pyro and Nyx. Every association was checked against the [SCMINER patch 5.0 directory](https://scminer.rocks/data/ore-by-location). Nyx coverage is limited to two belts. The directory marks Nyx I as tentative, so its entries were excluded. **Worlds** and **Belts** are the only environment filters supported by this evidence. There are no cave-specific deposits, yield estimates or rankings. Green **REF** labels and arrows yield to player, waypoint and jump indicators. Choosing a belt opens a system overview.

The layer builds its index on first use, runs offline on both displays and leaves planning to the player. It uses the existing catalog and creates no additional waypoint IDs. Selected filters last until the display reloads or the user clears them. Source notes appear in [SOURCES](../SOURCES.md).

Run **node checks/mining.cjs**, **python -B checks/map_inventory.py** and the packaged browser suite. Recheck the survey when the game changes. Later work can add records for specific caves, player observations and shortcuts from the mining instruments when evidence and interface space permit.

## Original design goals

Keep the standard map uncluttered. A **Mining** layer opens a compact sheet with a searchable material selector, a **Hand / Vehicle / Ship** filter, environment filters and a list of matching areas. Use the same index on the PC and paired screens. Keep that entire flow usable offline, except for opening an optional source link.

For example, choose **Hadanite → Hand**. Highlight matching worlds and caves in the selected system. Tap an area to read the evidence, inspect known nearby facilities, save it or add it to an advisory route. If the source only identifies a moon, highlight the moon. Never scatter invented deposits on its surface. A personal observation saved by the player is separate from reference data.

## Inventory before expansion

Run `python -B checks/map_inventory.py` to reproduce the counts using the assembled directory and the existing parent and duplicate rules. Add `--json` to inspect individual notes. Only 20 of 531 surface entries match explicit notes by name. The rest rely on categories, generic descriptions and automatically calculated landmarks where available.

| System | Surface sites | Approximate positions | Area only | Station facilities |
| --- | ---: | ---: | ---: | ---: |
| Stanton | 464 | 434 | 30 | 32 |
| Pyro | 67 | 55 | 12 | 13 |
| Nyx | 0 | 0 | 0 | 5 |
| Total | 531 | 489 | 42 | 50 |

1. Start with Levski. Only Mercy Hospital is currently listed beneath it. Review the Grand Barter Bazaar, ship shop, refinery and supply shop against current game evidence. Keep the indoor locations under Levski. The [Galactapedia entry for Delamar](https://robertsspaceindustries.com/galactapedia/article/0GxoZnAGrg-delamar) gives background on the asteroid. The [community Levski directory](https://starcitizen.tools/Levski) gives floor and service references that need patch review.
2. Review Pyro names and parent bodies before adding pins. Replace internal labels only when a match is established. Keep aliases searchable and preserve the original location identity. Add Stanton caves, outposts, refineries and other facilities as evidence permits.
3. Replace generic name-based descriptions with reviewed cards. Start with the purpose, access notes and most useful service. Expand for known hazards, travel landmarks, map marker status, nearby facilities, source, game build and last review. Omit fields with no evidence. Treat a service inside a station, an area of a moon and a specific surface coordinate differently.

## Example selection

| Selection | Collapsed card | Expanded details |
| --- | --- | --- |
| Levski / Grand Barter Bazaar | Marketplace · Inside Levski | Floor, confirmed shops, route from the central lift, link to a reviewed source. Never assign a surface coordinate to an interior. |
| Hadanite / Hand | Aberdeen · Area report | The [community mineral directory](https://scminer.rocks/data/ore-by-location) lists the material under hand mining on Aberdeen. Use that relationship to test filtering. Require a current build check before bundling. No exact cave or live deposit is implied. |
| Wiley Flats / Wala | Outpost · Wala | Keep the existing position. Show known neighboring sites and access details. Omit a resource claim until there is site-specific evidence. |

## Data and accuracy

- Assign stable IDs scoped by system and parent, with distinct identifiers for sites, facilities, asteroid belts and mining regions. Prefer stable upstream IDs when available. Keep references and aliases through renames. Geographic positions must be body-relative, range checked, sourced and independently matched to that body. Preserve the existing render asset numbers.
- Store a separate resource record for each material, equipment class, environment, area and game build. Use provenance labels such as **Reference** and **Personal report**. Keep the source URL, build, review date and geographic precision. A published composition percentage is not a player's chance of finding a deposit. Suppress frequency rankings until there is comparable survey coverage with a denominator and known patch.
- The [official SDK](https://github.com/cig-oss/starcitizen-sdk/releases) exposes the [named location hierarchy](https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/api/sc-game-telemetry-v1/messages/actorlocation/) and [operator mode](https://developers.robertsspaceindustries.com/sc/sdk/5.0.0/api/sc-game-telemetry-v1/enums/actoroperatormode/). The 5.0.4 schema has no nearby deposit list, mineral scan feed or live yield field. Offer a shortcut to relevant filters while mining. Keep equipment selection manual and never infer a deposit or direct the game.
- Candidate references include the [RSI Galactapedia](https://robertsspaceindustries.com/galactapedia), the [Star Citizen Wiki](https://starcitizen.tools/Levski) and community surveys such as [SCMINER](https://scminer.rocks/data/ore-by-location). Verify rights to reuse data, patch and coverage before importing. The Galactapedia is a lore source. A mining-themed name alone provides no evidence of nearby ore.
- Package approved data with the release. Build the index outside the telemetry loop. Use one versioned file for the whole resource layer, loaded only on demand. Keep filter choices, locations and notes off third-party services. Never fetch a specific player's material queries from a public endpoint.

## Acceptance checks

Test conflicting names across systems, retired sites, incomplete surveys, unsupported equipment combinations, no results, outdated reports, and navigation from a parent-only match. Area-only records must never create a surface pin or imply live presence. Check desktop and paired portrait and landscape layouts, default layer off, saved route behavior, bounded memory use and telemetry cadence with the layer both on and off. Verify no automatic game commands or remote queries.
