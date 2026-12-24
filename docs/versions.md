# Several game versions: the base version and the changes, step by step

**In short:** the first version of the year (the *base*) is kept completely. Every later version keeps only the units whose **values** changed against the version before it. A version in which no value changed is not kept and not shown.

- [Where the versions come from](#where-the-versions-come-from)
- [New versions: what `update game versions.bat` does](#new-versions-what-update-game-versionsbat-does)
- [What is kept per version](#what-is-kept-per-version)
- [Only values count](#only-values-count)
- [When a picture is new](#when-a-picture-is-new)
- [Date of a version](#date-of-a-version)
- [Making versions again](#making-versions-again)
- [A change of the rules: `exporter/reexport.py`](#a-change-of-the-rules-exporterreexportpy)
- [The year run](#the-year-run-done-2026-11-13)
- [A failure stops the run](#a-failure-stops-the-run)

## Where the versions come from

- The package server of BAR (rapid, `https://repos-cdn.beyondallreason.dev/byar/versions.gz`) has a package for **every commit** of the Beyond All Reason repository: `byar:git:<full hash>` = "Beyond All Reason test-<number>-<short hash>". There are 12,593 of them, back to test-11420; 455 in 2026 up to November, 333 of them on the branch `stable` (see [plan-versions-2026.md](plan-versions-2026.md)).
- The packages and their files stay on the server, so any version can be downloaded again and gives the same export: what the players had.
- `pr-downloader` of the BAR installation (`<BAR>/bin/pr-downloader.exe`, with the settings of the launcher) downloads a version into the data folder (only the files that are missing). The export then runs with `-Game "Beyond All Reason <version>"`.
- A package just downloaded is not in the archive cache of the installation yet: the tools find it through the rapid lists of the data folder (`bar_common.rapid_package`, `Test-RapidPackage` in `shared/BarCommon.ps1`); the engine adds it when it starts.
- Tried with test-31450 (2026-09-29) to test-31836: each starts with the installed engine (recoil 2026.07.04).

The decisions for the whole year from 2026-01-01 (another base, the engine of each version, the prefilter, the status `checkedUpTo`) are in [plan-versions-2026.md](plan-versions-2026.md).

## New versions: what `update game versions.bat` does

`update game versions.bat` starts `exporter/update_versions.py`. Options: `--list` only shows the versions, `--max N` takes only the first N, `--data` is passed to every tool. `--reexport --out <new folder>`: the versions that `website/assets` shows exported again, the data only (no pictures), with the rules of now: after a change of `unit_rules.py` (the build time is stored raw since November 2026; before, it was divided by 100 and rounded to one place, which lost the last digit of 209 units). The result is compared with `website/assets` and its data files copied there; the pictures stay. For a change of the rules use `exporter/reexport.py` (section "A change of the rules"). A change that was smaller than the old rounding, in a version that is not shown, is counted for the next version that is shown.

**A message when a new version comes:** the workflow `.github/workflows/check-versions.yml` looks once a day (05:00 UTC, 6:00 in Germany in winter, or by hand: *Run workflow*) with `exporter/check_new_versions.py` whether the BAR server has a game version that changed unit files and is not on the website yet (the same plan as `--list`; no game needed, only the version list of the server and the clone of the game repository). Then it opens an issue with the label *new game version*, which GitHub sends to the owner by email; versions that come later are added as a comment (one more email), and once the data is pushed the next check closes the issue. GitHub switches a scheduled workflow off after 60 days without a commit in the repository (it says so by email; *Enable workflow* starts it again).

1. **The table of engines** is brought up to date (`make_engine_table.py`: a new standard engine of the launcher is picked up).
2. **The versions** are the ones of the server whose commit is on `stable` and dated 2026-01-01 or later (the clone `cache/bar.git`, `exporter/git_history.py`), and of these every one newer than `checkedUpTo` (`versions.json`), oldest first.
3. **Prefilter with Git:** a version for which Git shows no change of the files that reach the values (`git_history.py`: `VALUE_PATHS`; a change of the look alone is no change, see below) is not downloaded or started: `checkedUpTo` moves on. `--no-prefilter` exports every version.
4. **For every other version:**
   - the package (`pr-downloader`),
   - the engine of its date (`exporter/engines.json`, made by `make_engine_table.py` from the history of BYAR-Chobby; the engines lie in `cache/engines/`, not in the installation),
   - then `export_and_render_all_units.ps1 -Game <it> -Engine <engine> -Yes`: export, diff, the pictures that changed.
5. **A change of the engine:** if the engine differs from the one of the version before, that version is exported again with the new engine (`cache/control/`) and the diff is made against that export. Units that differ only because of the engine are named in `engineOnly` of the version.
6. **The full export** of every version (about 24 MB) is moved to `cache/reexport/<version>/data/` when it is done (out folder `website/assets`), so that `reexport.py reduce` has every version and a new value needs no game later; `cache/` is not in git, it stays on this computer. `--drop-exports` deletes it instead, `--keep-exports` leaves it in the out folder.
7. **At the end**, after exported versions, `counterparts.json` and `counters.json` are refreshed from beyondallreason.info (`export_counterparts.py`, `export_counters.py`; only for `website/assets`; `--no-lists` skips it, a failure is a warning). Then `unitfiles.json` (`export_unitfiles.py`: where the Lua file of every unit is) and `vanilla.json` (`export_vanilla.py`: the units of the plain game, from the build lists), both at the commit of every game version, from the clone `cache/bar.git` (brought up to date with `git fetch` first).

A run that stops can be started again. A folder with another base is refused (use a new `--out`). The first run takes hours (about 230 exports).

## What is kept per version

**The base version** (the first version of the year: test-29183, 2026-01-01; before the year run it was test-31820) keeps everything: the reduced file of all units and all pictures.

**Every later version keeps only what changed against the version before it** (`exporter/reduce_units.py`; the version before = the base with the changes of every version in between):

| File | Content |
|---|---|
| `data/units-<version>.diff.json.gz` | `before`: the version before; the units whose **values** (the reduced fields) changed and the units that are new, both with their whole reduced entry; the names of the units that are gone |
| `data/pictures.json` | the fingerprints of the changed pictures |
| `images/` | only the pictures (and icons) that changed |

**A version in which nothing changed gets no files** and is not shown; `versions.json` only moves `checkedUpTo` (the newest version looked at) and `checkedUpToDate` (its date, which the header of the page shows) on, so it is not compared again. Its full export stays local (`.gitignore`).

Measured:
- test-31836 against test-31820: nothing the page shows changed (unchanged).
- A test chain (in a scratch folder, `update_versions.py --max 2`) from test-31450 as base: test-31465 (downloaded, it was not installed) 10 units changed, diff file 0.8 KB; test-31479 24 units against test-31465, 1.4 KB; about 50 seconds per version (export 45 s, pictures a few seconds).

## Only values count

A unit whose model, textures, script or icon changed but **no value** is **not** a change: it gets no entry, no new picture and no new version.

- Why: an export showed that most of such "picture changes" render pixel-identically (the model file changes without changing the picture), and the few visible ones are not wanted.
- A version in which only the look changed is therefore not exported at all (the Git prefilter skips it).
- The picture and the icon of a unit are only renewed when one of its values changes in the same version.

## When a picture is new

In a version in which the values of a unit changed, its picture is new if its **fingerprint** differs from the one kept for the unit.

- **The fingerprint** is an md5 over the md5 of the model file, the three textures (the pool knows the md5 of every file, nothing has to be read but the model), the pieces the script hides when the unit is created, and the faction colour (`render_unit.picture_fingerprints`, the same inputs as the rendering).
- Of the script only the hidden pieces count: test-31836 changed the script of `legkark`, but not what it hides.
- The fingerprints are kept in `data/pictures.json` (of the base all, of a later version the changed ones), so a later version is compared without rendering anything. The fingerprint stays that of the picture that is shown: a look-only change does not move it, so a later value change brings the new picture along.
- Only the pictures that changed are rendered (`reduce_units.py --pictures <folder>` lists them for `export_and_render_all_units.ps1`).
- Without the game installed there are no fingerprints: then only the values are compared.
- **Chance in the game:** the Scavenger loot boxes (`lootbox*`) get one of two models by chance at every start of the game (`unitbasedefs/lootboxes/lootboxnano.lua`: `math.random(1, 2)`): two exports of the same version differ there. Their pictures are not compared (`RANDOM_MODEL` in `reduce_units.py`).

## Date of a version

The version name ends with the short hash of the commit of the Beyond All Reason repository it was built from (`test-31836-b250a16`). The date of that commit is the date in `versions.json`:

- read from the clone of the repository (`cache/bar.git`, `exporter/git_history.py`),
- without the clone from the GitHub API (`/repos/beyond-all-reason/Beyond-All-Reason/commits/<hash>`, which often answers with 503).

The dates that are in `versions.json` already are kept.

## Making versions again

- A renamed unit shows up as gone and new.
- A diff file depends on all files before it: if one in the middle is made again, the later ones have to be made again too.
- `reduce_units.py --redo <version folder>` makes only that version again (the export script does this for the version it has just exported, so a new export never rebuilds the chain); `--force` makes all of them again, from the full exports, so only in a folder that has them (`website/assets` has none: `reexport.py reduce`).
- A diff file made against another version than the one before it now is an error (`before` is checked).
- A version whose pictures were compared before and whose game is no longer installed is not made again without them (the fingerprints would be lost).
- If the base version is ever to be changed: make the new base's reduced file with everything (delete the old one, `--force`), then all diff files again (in a folder with the full exports). A version older than the base is left out.

## A change of the rules: `exporter/reexport.py`

For a new field, a correction of a value or any other change of `exporter/unit_rules.py` all data of the website is made again. `exporter/reexport.py` does it in
steps, each started on its own and each one can be started again; `website/assets` is changed only by `apply`. The folder is `cache/reexport`
(`--folder` for another one); the control exports of the engine changes are its own, in `cache/reexport-control` (never those of `cache/control`: an older
exporter made them, and in December 2026 they made about 560 units of three engine changes look changed). While a run makes the chain the data files are
written with gzip -9 (`BARUNIT_QUICK_GZIP`: Zopfli of the growing `history.json.gz` after every version took longer than the game, one to two minutes);
`export` and `reduce` compress every file once with Zopfli at the end.

| Step | What it does | Time |
|---|---|---|
| `python exporter/reexport.py export` | every game version of the year from the base, also those the website does not show yet (a new field may change in a version in which no value shown so far changed): `update_versions.py --reexport --all-versions --keep-exports`, data only (`-NoPictures`). The full export of every version is kept (about 24 MB each, 5.4 GB). Stopped or failed: the same command goes on where it stopped | about 1 minute per version with a change in the files (230 in 2026: about 4 hours); the game must be installed, about 10 GB of free memory |
| `python exporter/reexport.py reduce` | only the data again from the kept full exports, in order, in one pass (`make_chain`, about 2 seconds a version, with the control export of every engine change, made first if it is missing (the game, a minute each)): for a later change of the rules that needs no value the export does not have yet (the full export has every field of `UnitDefs` and `WeaponDefs`) | about 10 minutes; the game is not started, but BAR and the packages of the versions must be installed (icons, picture fingerprints) |
| `python exporter/reexport.py squeeze` | only the Zopfli compression of every data file (after a run that stopped before it) | 1 to 2 minutes |
| `python exporter/reexport.py pictures` | the pictures: `copy_pictures.py` copies each one needed from `website/assets` by its fingerprint (`pictures.json`; a loot box with a random model: from the same version); the ones not found are rendered (`export_and_render_all_units.ps1 -Out`, only the missing ones) | seconds; rendering 0.1 to 0.5 s a picture |
| `python exporter/reexport.py compare` | what differs from `website/assets`: versions now shown or no longer shown, the number of changed units per version, and every value that both have and that differs in the same version (only the new rule may explain them) | seconds |
| `python exporter/reexport.py apply` | the data files (base file, diff files, `pictures.json`, icons), the pictures, `versions.json` and `history.json.gz` into `website/assets`; a folder of a version no longer shown is only named, not removed; counterparts, counters, `unitfiles.json` and `vanilla.json` stay | seconds |

Then: the tests (`tests/test_data.py` knows the fields: `FIELDS`), the page (Compare, Changes, Help, `STATS` in `app.js`), `docs/website.md` (the fields table), the
screenshots, commit. A new field needs the page too: a key in `STATS` (and in `WEAPON_KEYS` and `withWeapon` if each weapon has it).

Done so far: **December 2026**: area of effect as the diameter (as the unit files and the patch notes; before the radius, rounded), speed with one place,
turn rate, acceleration, and of the main weapon and each weapon edge effectiveness, inaccuracy, aim error against moving targets and projectile speed
(checked against the patch notes of 7 December 2026, beyondallreason.info microblog 215). 230 game versions exported (about 2.5 hours with the fast
compression), 60 versions shown instead of 56: 4 changed only in the new values (projectile speed, air DPS), and a change now stands in the version in which
it happened (before: in the next version shown). 56 pictures rendered again (their fingerprint did not match one in `website/assets`).
**December 2026, second run** (into `cache/reexport2`, then renamed to `cache/reexport`, the old run deleted; the full exports now about 5.4 GB): the damage of the self-destruct and the death explosion of every unit (`selfDDamage`,
`deathDamage`); the game exporter writes both explosions with all their fields (`editor.selfDExplosion`, `editor.deathExplosion`), so that a later field of
them needs only `reduce`.
**December 2026, third run** (only `reduce`): the shots per second with six places (before two: 30 seconds between two shots became 33.3), an overflow of the
build time as unknown (armcomboss), names of Scavenger copies without a translation, the Hives of Legion as defenses.
**December 2026, fourth run** (only `reduce`): the values of a new engine are carried on in the chain, so that `armcomboss` is no longer listed as changed in
test-30642.

## The year run (done 2026-11-13)

[plan-versions-2026.md](plan-versions-2026.md) is the reasoning. From the base test-29183 (2026-01-01) to test-31943 (2026-11-12):

| | |
|---|---|
| Versions of `stable` | 339 |
| Skipped by Git (no change of the unit files; no download, no game start) | 112 |
| Broken game versions (skipped, named with the reason in `exporter/broken_versions.json`) | 3: test-29940 `raptor_unitdefs_post.lua`, test-30553 `modoptions.lua`, test-31732 `scavengers/weapondef_post.lua`; the engine then crashes |
| Engines used (`exporter/engines.json`; about 95 MB each in `cache/engines/`) | 2025.06.12, 2025.06.19, 2025.06.24, 2026.06.11, 2026.06.12, 2026.07.04 |
| Versions listed | 53 (the base and 52 with a diff file) |
| Changed units in total | 1146; 37 units gone |
| Engine-only difference | one: test-30637, the build time of `armcomboss` (an overflow that differs between engines), named in `engineOnly`; the versions after it go on with the value of the new engine; the page Changes lists it with the mark Engine |
| Time | about 2.5 hours (30 to 40 seconds per exported version, the pictures cost almost nothing) |
| Result | about 28 MB in about 2100 files, the history file 39 KB |

The first result had 64 versions and 1306 entries. The clean-up of the changes that were only a look removed 160 entries and the 11 versions that held nothing else.

## A failure stops the run

The game itself can be broken in a version (the definitions do not load; the log of the engine says `forced quit with exception`): `update_versions.py` prints that line and stops. If it is a mistake in the game, the version is named in `exporter/broken_versions.json` and the next run skips it (the next version is compared with the one before the broken one).

Reduced data that cannot be made is a failure too (`export_and_render_all_units.ps1` ends with an error). Pictures are rendered after the data, when `checkedUpTo` has
moved on already: if that step fails or is stopped, the next run of `update_versions.py` finds the pictures that are missing (`missing_pictures`: units of a listed
version that should have a picture of their own and have no file), and renders them before anything new is exported (from the full export in `cache/reexport`; if that is gone, the version is exported there again with its own engine); `--list` names them. The control export of an
engine change is made of the last version before that starts (`before_in_chain`: broken versions are passed over).
