# Everything in one go: `export and render all units.bat`

In the root of the repository (starts `export_and_render_all_units.ps1`). It asks for the factions (`all`, or `arm`, `cor`, `leg`, `scv`, `rap`) and the picture format (`avif` = default, `webp`, `jpeg`, `png`, `bmp`, several separated by commas, or `all`), finds the game version without starting the game, shows what is to do and asks for confirmation. Then, **every step only if its result is missing**:

1. **Export:** `website/assets/<version>/data/units-<version>.json`; if it is missing the exporter runs and shows only its four steps.
2. **Reduced data of the website:** `website/assets/<version>/data/units-<version>.reduced.json.gz` of the base version, `units-<version>.diff.json.gz` of every later one, against the version before (`exporter/reduce_units.py`; [versions.md](versions.md), [website.md](website.md), section "Data"). The pictures of step 3 are then only the ones that changed; if nothing changed, the script ends after step 2.
3. **Pictures:** `website/assets/<version>/images/<unit>.<format>`, only for the units whose files are missing (`render_unit.py --units <that file> --game <that version>`, default quality and size), 80 units per call. One line shows the progress, rewritten every 20 pictures and never longer than the window: `done / total`, percentage, the size of the finished pictures, elapsed time, the ETA with the seconds per picture it is calculated from, the last unit.

So a run can be stopped at any time and started again: it goes on where it stopped. Files are written complete or not at all (`<file>.part`, then renamed). A new game version gets its own folder.

Summary at the end: pictures done, made now, there already and failed (failed ones in `website/assets/<version>/images/render_errors.txt`), total size, size per picture, times; then it waits for a key. PowerShell parameters (the `.bat` passes them on): `-Faction <list>` and `-Format <list>` instead of the questions, `-Game "Beyond All Reason <version>"` (another installed version), `-Force` (all three steps again), `-Out <folder>` (instead of `website/assets/`, for tests), `-Data <folder>` (the data folder of the installation, passed on to every tool), `-Limit <n>` (first n units, for tests), `-Yes` (no questions). Rendering all 1663 units takes about 2.5 minutes on an RTX 3070, the export 30 seconds.

## Many versions: `update game versions.bat`

`exporter/update_versions.py` calls this pipeline (`export_and_render_all_units.ps1 -Game <version> -Engine <engine> [-Control <file>]`) for every game version of the year that changed a unit file: the Git prefilter, the package download, the engine of the day, the diff against the version before, the pictures that changed, then `counterparts.json`, `counters.json`, `unitfiles.json` and `vanilla.json`. See [versions.md](versions.md).
