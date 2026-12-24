# Exporter

Writes the data of all units of the installed Beyond All Reason as JSON. The data is taken from the **running game** (after it has processed its unit files and game options), so it is exactly what the game uses. The format of the files is described in [docs/exporter.md](../docs/exporter.md).

## How it works

`export_units.ps1` starts the game once with a small widget (`unit-export.lua`) in a sandbox folder. The widget writes the files a moment after the game has started and ends the game. The installed game is only read; the sandbox is deleted after a successful run (after an error it stays, with the game's log).

```
export_units.bat                      (double click, default values; parameters can be added)
powershell -File export_units.ps1 [-Out <folder>] [-Data <folder>] [-Work <folder>] [-WaitSec 300] [-Map "<name>"] [-Game "<name and version>"] [-Engine "<folder>"] [-Control <file>] [-Headless]
```

## Parameters

| Parameter | Default | Meaning |
|---|---|---|
| `-Out` | `website/assets` | Folder for the results, see below. A `counterparts.json` that is already there is given to the game first: its ids stay, only new units are added |
| `-Data` | `BAR_DATA`, else the usual places | The data folder of the BAR installation (the one with `packages`, `pool`, `engine`, `cache`). A given folder that is none is an error |
| `-Work` | `%TEMP%\unit_export` | Sandbox: the game's own write folder with widget, config and log |
| `-WaitSec` | 300 | How long to wait for the export before the game is ended (the first start of a version can take a while) |
| `-Map` | `Hooked 1.1.1`, else the first installed map | Map to load. Any map will do, only the units are read; a small one loads fast |
| `-Game` | the installed one | Game as the engine names it, e.g. `Beyond All Reason test-31820-45ea098` (to export an older installed version) |
| `-Engine` | the newest | The engine to start: the name of its folder in `<Data>\engine`, or a full path (the engine cache of the tools: `cache\engines\engine\windows64\<version>`); the name is written to the diff file. Every game version is meant for the engine of its time (`engines.json`) |
| `-Control` | none | A second export of the version before, made with this engine (`update_versions.py` at a change of the engine): the diff is made against it, differences only of the engine go to `engineOnly` |
| `-Headless` | off | Start `spring-headless.exe`: no window and no dialog box, a bit faster, the same data |
| `-PrintGame` | off | Only prints the game that would be exported and ends |

Game and map are checked in the engine's archive cache before the start (otherwise the engine would wait at a message box). Exit code 1 and `ERROR: ...` on stderr if the export failed; nothing is copied then.

## Output

| File | Content |
|---|---|
| `<version>/data/units-<version>.json` (a finished version: moved to `cache/reexport/<version>/data/`) | One line per unit: `game` (all fields of the unit definition) and `editor` (faction, group, tech level, names, model, weapons with all fields and damage per armor class, what it builds, main shot figures) |
| `counterparts.json` | Unit name -> counterpart id. Units with the same id belong together. One file for all game versions; meant to be corrected by hand |
| `<version>/data/units-<version>.diff.json.gz` | A later game version: only the units that changed against the version before it (values; the picture and icon of a unit only come with a changed value), the new ones and the names of the gone ones; nothing changed: no file ([docs/versions.md](../docs/versions.md)) |
| `<version>/data/units-<version>.reduced.json.gz` | Only the values the website shows, plus the new property `category`; also `<version>/images/icons/` (the role icons of the game) and `versions.json`. Made by `reduce_units.py`, which also runs alone and makes only what is missing: `python exporter/reduce_units.py [--units FILE] [--out DIR] [--data DIR] [--redo VERSION] [--force]`. Needs Python, for the smallest file with `zopfli` (`pip install zopfli`); if it fails the export has still worked and the script warns |

The export does not depend on a list of fields: everything the engine knows about a unit and a weapon is written, so new fields of a newer version appear by themselves.

## What the script sets

- Game option `forceallunits=1`: without it there are no Scavenger and Raptor units (656 instead of 1663 units). `experimentallegionfaction=1` turns the Legion on.
- Engine setting `UserWidgetMemoryLimits = 0` for this one game instance: BAR would stop the widget otherwise (the export builds about 24 MB of text).
- The three Lua files from `lua/` and the widget are copied into the sandbox, not into the installation. The sandbox also gets `LuaUI/Config/BYAR.lua` (the widget list), because the widget handler of older game versions does not start a new user widget by itself.

## Files

| File | |
|---|---|
| `export_units.ps1`, `export_units.bat` | start script and double-click starter |
| `reduce_units.py`, `unit_rules.py` | the reduced data for the website (`unit_rules.py`: the rules that make the values of a unit, `reduce_units.py`: the files, the chain of versions, `versions.json`) |
| `update_versions.py` (`update game versions.bat` in the main folder) | every game version of the year from the BAR package server (prefilter with Git, engine per version, control export at a change of the engine): downloads each one with pr-downloader, then `export_and_render_all_units.ps1 -Game` (export, diff against the version before, the changed pictures; the full export is kept in `cache/reexport` for `reexport.py reduce`). `python exporter/update_versions.py [--list] [--max N] [--out DIR] [--data DIR] [--format avif] [--no-prefilter] [--keep-exports] [--drop-exports] [--no-lists] [--prd FILE] [--cache DIR]`; for `reexport.py`: `--reexport`, `--all-versions`, `--control-dir` |
| `git_history.py`, `make_engine_table.py`, `engines.json`, `broken_versions.json` | the clone of the game repository (versions, dates, the prefilter), the table of the standard engine per day (the clones and the engines are in `cache/`, not in Git), and the game versions that do not start (skipped, with the reason) |
| `export_counterparts.py`, `export_counterparts.bat` | separate from the game export: updates `website/assets/counterparts.json` (`python exporter/export_counterparts.py [--out FILE] [--threads N] [--no-web]`). Starts from the file that is there (corrected by hand), gives new units the id from their name (armllt, corllt, legllt -> llt) and then reads the unit pages of beyondallreason.info (about 640 pages, a minute): the units that a page names as `counterpart` are put in one group, which gets one id. Scavenger copies get the id of their unit. Groups with two units of one faction are listed as a note |
| `export_unitfiles.py` | separate from the game export: writes `website/assets/unitfiles.json`, where the Lua file of every unit is in the repository of the game (`python exporter/export_unitfiles.py`). From the clone `cache/bar.git` (`git_history.py`) at the commit of each game version: the paths with upper and lower case as on GitHub (the packages of the game have them in lower case only, the UnitDefs no file name); a file of several units is found with `git grep`. The unit card of the website links the file at the commit of its game version. Run by `update_versions.py` after new versions |
| `check_sources.py`, `lua_tables.py` | the unit files (Lua, from the clone `cache/bar.git`) of every version in `cache/reexport` against the values of the engine; shows which values exist only in the running game (docs/exporter.md) |
| `check_new_versions.py` | the daily check of GitHub Actions (`.github/workflows/check-versions.yml`): the plan of `update_versions.py --list` (no game needed); `--github` opens an issue *new game version* (GitHub emails it), adds later versions as a comment and closes it when the website has them all |
| `export_vanilla.py` | separate from the game export: writes `website/assets/vanilla.json`, the units of the plain game for the button **Vanilla** (`python exporter/export_vanilla.py`): the commanders `armcom`, `corcom`, `legcom` and every unit reached from them through the `buildoptions` of the unit files, from the clone `cache/bar.git` at the commit of each game version (mod options are left out: no Epic units). Run by `update_versions.py` after new versions |
| `export_counters.py`, `export_counters.bat` | separate from the game export: fetches the counter charts of Armada and Cortex from beyondallreason.info and writes `website/assets/counters.json` (`python exporter/export_counters.py [--out FILE]`). The file maps a unit codename to the codenames of the units that counter it: `{"counters": {"corak": ["armwar", "armllt", "armbeamer"], ...}}`. The website's **Counters** button uses it. Codenames that the newest unit data does not know are reported |
| `unit-export.lua` | the widget that runs in the game |
| `lua/led_export.lua` | the export code (JSON writing, field walk, counterparts) |
| `lua/unit_catalog.lua`, `lua/bar_rules.lua` | the unit catalog (faction, type, tech level) and the rules behind it; from the BARLevelEditor project (`unit_catalog.lua` is the part of its `editor_common.lua` the export needs) |
