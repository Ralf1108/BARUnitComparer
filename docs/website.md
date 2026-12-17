# Unit comparison website

The website of the project: a unit catalog, a comparison of any number of units and the changes between game versions. Plain HTML, CSS and JavaScript, no build step. Look and layout follow beyondallreason.info (black background, Poppins, faction colours), a little smaller so that more units fit; phones get their own layout (section 4c). The data comes from `exporter/reduce_units.py` (the rules: `exporter/unit_rules.py`).

| Part | What it is |
|---|---|
| `website/index.html`, `style.css`, `app.js` | the page |
| `website/fonts/`, `favicon.svg`, `preview.png` | the font Poppins (self-hosted, SIL OFL 1.1: the page loads nothing from other servers), the tab icon, the picture for link previews |
| `website/serve.py`, `serve.bat` | the local web server (a page opened from a file cannot load its data) |

**Pages** (the address uses `#`, so the site works in a sub folder): `#/catalog/<faction>/<category>` (section 3), `#/compare/...` (4), `#/changes/...` (4b), `#/help` (its parts in the order of the pages: the three pages, choosing units, the catalog, the compare, the changes, then on a phone, the values, game versions, search; a row of buttons below the first lines jumps to each part: the page is long on a phone). The header has Catalog, Compare, Changes (with more than one version) and Help, each with an icon (`NAV_ICONS`), the star **Favorites**, the game version (catalog and compare only) and GitHub.

## 1. Data

Everything is in `website/assets/` (base version and differences: [versions.md](versions.md)):

```
website/assets/
  versions.json                          the game versions shown, oldest first (the first is the base): date, engine, number of changed units,
                                         `engineOnly`; `history` (the name of the next file); `checkedUpTo` (the newest version looked at)
  history.json.gz                        the diff files of all versions after the base in one file (one request)
  counterparts.json                      unit -> counterpart group (exporter/export_counterparts.py)
  unitpages.json                         the units with a page on beyondallreason.info (export_counterparts.py, from the sitemap)
  counters.json                          unit -> the units that counter it, from the counter charts of beyondallreason.info (exporter/export_counters.py)
  vanilla.json                           the units of the plain game, per game version (exporter/export_vanilla.py)
  unitfiles.json                         unit -> its Lua file in the game's repository, with upper and lower case as on GitHub (exporter/export_unitfiles.py)
  <base version>/                        everything of the base version (test-29183)
    data/units-<version>.reduced.json.gz what the page shows
    data/pictures.json                   the fingerprint of every picture (model, textures, hidden pieces, faction)
    images/<unit>.avif, images/icons/    the pictures, the role icons
    data/units-<version>.json            all data of the exporter: local only (.gitignore), not published
  <later version>/                       only what changed against the version before (nothing changed: no folder, not shown)
    data/units-<version>.diff.json.gz    changed and new units, the names of the gone ones
    data/pictures.json, images/          only the pictures and icons that changed
```

- **Loading:** the page has no unit data of its own. It reads `versions.json`, the reduced file of the base and `history.json.gz` (without `history`: one diff file per version). The units of a version are the base's with the changes of every version up to it. A picture and an icon come from the folder of the version in which they last changed (`ownPicture`, `ownIcon`). A missing AVIF picture: the page tries WebP, PNG and JPEG, and all of them once more a moment later.
- **The reduced file:** JSON, one unit per line, gzip written with Zopfli (55 KB instead of 15.7 MB; `pip install zopfli`, else `gzip -9`). Not Brotli or zstd, though smaller: a browser unpacks them only with a `Content-Encoding` header, which GitHub Pages cannot set; the page unpacks gzip itself (`DecompressionStream`).
- `exporter/export_units.ps1` runs `reduce_units.py` after every export; alone: `python exporter/reduce_units.py` (`--force`: again). Without the game everything but the icons is made.

### Fields of a unit

| Field | Shown as | From `units-<version>.json` |
|---|---|---|
| `name`, `description` | name, description | `editor.humanName`, `editor.description` (no translation in the game: the name, else the code name) |
| `faction` | faction | `editor.faction`: `arm`, `cor`, `leg`, `scv`, `rap` |
| `category` | kind of unit | see below |
| `tech` | T1, T2, T3 | `editor.tech` |
| `icon` | role icon | `game.iconType` -> `bitmap` in `gamedata/icontypes.lua` |
| `metal`, `energy` | Metal, Energy | `game.metalCost`, `game.energyCost` |
| `buildTime` | Build time, the raw value (Pawn: 1650; a builder with a build power of 100 needs value / 100 seconds) | `game.buildTime`, as it is |
| `buildPower` | Build power | `game.buildSpeed` |
| `energyMake` | Energy income | `energyMake - energyUpkeep` if above 0, plus wind and tidal |
| `hitpoints` | Hitpoints | `game.health` (at most two places: 331.25 of a Scavenger copy stays) |
| `radar` | Radar range | `game.radarDistance` |
| `speed` | Speed (one place after the point, as the game has it: 94.5) | `game.speed`, one place |
| `turnRate` | Turn rate | `game.turnRate` (0 for a unit that does not move) |
| `acceleration` | Acceleration | `game.maxAcc`, four places (0 for a unit that does not move) |
| `weapons` | Weapons | the different `type` values of the weapons, without `bogus` ones |
| `shotDamage` | Damage per shot | sum over the counted weapons of one shot: `max(damages.default, damages.vtol) * projectiles * salvoSize` (counted, `firing` / `counted` in `unit_rules.py`: all but bogus weapons, shields, interceptors, paralyzers, stockpile and manual-fire weapons, and of a cannon that switches between a high and a low trajectory only the low one, `high_modes`) |
| `shotsPerSecond` | Shots per second | `dps / shotDamage`: with one weapon 1 / `reload`; with several of different reload the rate that gives their DPS together |
| `dps` | DPS | sum over the counted weapons of one shot / `reload` (= damage per shot × shots per second) |
| `airDps` | DPS vs air | like `dps`, with `damages.vtol`, only the counted weapons that can hit aircraft (`hits_air`: the targets of the weapon's mount, `onlyTargets`, share a category with every aircraft: `all`, `mobile`, `notsub`, `nothover`, `notship`, `vtol`, `t4air`, `lightairscout`; none named: all; never `AircraftBomb` or `TorpedoLauncher`)  Its bar is periwinkle (`fill-air`), between the red of damage and the light blue of the sky |
| `range` | Weapon range | `game.maxWeaponRange` |
| `aoe` | Area of effect | the largest diameter of the counted weapons: 2 × `damageAreaOfEffect` (the engine has the radius; the unit files and the patch notes the diameter, `areaofeffect`; since December 2026, before the radius rounded) |
| `edge`, `inaccuracy`, `moveError`, `velocity` | Edge effect, Inaccuracy, Moving aim error, Projectile speed (short names, so that they fit beside the bars; the tooltip names the game's term) | of the main weapon (`main_weapon`: the counted weapon with the most DPS; none: 0), `aim` in `unit_rules.py`: `edgeEffectiveness`; (`accuracy` + `sprayAngle`) in degrees (the engine has radians); `targetMoveError`; `projectilespeed` × 30 (elmos per frame to per second). The list of weapons has them per weapon. On the page (`STATS`): turn rate and acceleration after speed, these four after area of effect; inaccuracy and aim error: lower is better; a row only if a unit has the value (most weapons have neither: 0) |
| `selfDDamage`, `deathDamage` | Self-destruct, Death explosion | the damage against the default armour (`damages.default`) of the unit's own explosions: `editor.selfDExplosion` (when it blows itself up; `selfdestructas` in the unit file) and `editor.deathExplosion` (when it is destroyed; `explodeas`), weapon definitions of their own that the unit does not carry (`blast` in `unit_rules.py`; exported since December 2026, `explosionEntry` in `led_export.lua`). The same whatever weapon is chosen (not in `WEAPON_KEYS`). For crawling bombs (Tumbleweed, Bedbug, Skuttle, Snapper) the self-destruct is the attack: their only weapon is a bogus one that sets it off, so their DPS is 0 |
| `weaponList` | the list of weapons of a column; Changes | every real weapon (`weapon_list`: no bogus weapons, no shields, none without damage; the same weapon mounted twice is one entry with `n`, its values count all mounts): `id` (the weapon's name without the unit's name in front, the same in the Scavenger copy and in every version), `name` (`description`), `type`, `shotDamage`, `shotsPerSecond`, `dps`, `airDps`, `range`, `aoe` (diameter), `edge`, `inaccuracy`, `moveError`, `velocity`, `targets` (`air`: its targets are only aircraft categories, `vtol`, `t4air`, `lightairscout`; `both`: it hits aircraft and other units; `ground`: no aircraft; two icons right of the list of a column, `targetIcons`, show it for the weapon shown: round signs without a frame (not buttons): a tank for ground and water (green), a plane for aircraft (blue), dim when not hit (both dim for a unit without weapons: the signs are always there), with a tooltip; All weapons: what the weapons of the totals reach together; the same signs stand at the start of the row Weapons, before the kinds of weapons, in the graphic and the table view), `kind` for what the totals leave out (`dgun`, `nuke`, `antinuke`, `emp`, `high`: the high trajectory of a cannon that switches between a high and a low one, `high_modes`: a weapon named like another one with `_high` at the end, the same description; only the low one is counted, as only one fires) |
| (worked out) | Seconds per shot, HP per metal, DPS per metal | `derive` in `app.js` (`derived` in `STATS`; seconds per shot: 1 / `shotsPerSecond`, lower is better, also for a chosen weapon); not listed on Changes (it lists what changed in the data) |

Checked against beyondallreason.info: `armwar` (Centurion) 270 metal, 3100 energy, build time 4200 (00:42 at a build power of 100), 1590 hitpoints, speed 45, BeamLaser, DPS 183, range 325.

### Category

| Category | The first rule that fits |
|---|---|
| `factories` | `game.isFactory` |
| `defense` | `editor.group` = `turrets`, or `editor.filler` (walls) |
| `bots`, `vehicles`, `air`, `sea`, `hover` | `editor.group` = `bot`, `vehicle`, `air`, `ships`, `hover` |
| `buildings` | all other units |

**A new description is no change.** The page loads every listed version, but a unit of a diff file counts as changed only when a value, the name, the picture or the icon differs from the version before (`realChange`; a new spelling such as "Anti-air" -> "Anti-Air" alone is not): the versions of a unit (`unitVersions`, the gold circle, the button Versions), the number "(N changed)" of the lists (counted again by the page, the one of `versions.json` also counts descriptions), and the fields of Changes (the description is not one). A version in which only descriptions changed (test-29251, test-30777, test-31221) is not offered in the lists (`state.shown`; Older/Newer skip it; a link to it shows the next version offered); its texts count from then on.

## 2. Faction colours

As on the pictures: Armada blue (90, 140, 235), Cortex red (235, 85, 75), Legion green (130, 218, 105), Scavengers purple (175, 105, 225), Raptors black, shown with grey text and a grey outline (black cannot be read on the black page; grey, not white, so it does not stand out). **All factions** (catalog and Changes, `.f-none`) has a colour of its own, the gold of the hints (`--gold`, as in New here?) with dark text, which no faction has. An active button in the colour of a faction has dark text (`--on-accent`): white on blue, red or purple is under the contrast of 4.5:1.

## 3. Catalog

- **The choice of units** (`filterHtml`, `.filt`; the same on all three pages): one line with the factions and the tech levels T1 / T2 / T3 (several can be pressed; none: all), below it the kinds of units with icons (Bots, Vehicles, Aircraft, Ships, Hovercraft, Factories, Defenses, Buildings; a kind the faction has no unit of is left out, `hasUnits`). In the catalog the factions and kinds are links; the unit selection of the compare shows it smaller (`.filt.small`); Changes adds **All factions**, **All kinds** and the number of units behind each name.
- **List** or **Grid** (the grid always with the names), **Changed** (section 4), **Vanilla** (`vanillaFilterButton`: the same switch `state.vanilla` as in the toolbar of the compare, section 4; only Armada, Cortex and Legion and their units of the plain game; on with another faction shown: Armada; the button Compare of the bar takes it along in its link), the search.
- Units by tech level, then metal cost; units without a name (test and helper units) last, as "Internal unit"; two units with the same name also show their code names. A card: tech level, role icon (`iconTag`, top right; its tooltip says what it is: the symbol the game draws for the unit when zoomed out and on the minimap; also on the units of the unit selection), below it the number of versions of a unit with several (`versionsTag`: a gold circle, always, its tooltip names the versions; also in the unit selection; not on Changes), picture, name, description. (Until December 2026 a tag "changed" marked a unit changed in the version shown; the number of versions replaced it.)
- **All factions** (left of Armada, `#/catalog/all/<kind>`, as on Changes; chosen when the catalog is opened without a faction): the units of every faction in one list, faction by faction (Armada first), each card in the colour of its faction; with Vanilla only Armada, Cortex and Legion.
- **Numbers behind the factions and the kinds of units** (`catalogCount`, as on Changes): how many units the button would show, with the other filters as they are (the kind or the faction, tech levels, Changed, Vanilla; not the search); a faction or kind with 0 is pale.
- **A click** marks a unit for the comparison (the card gets an outline in the faction colour and a darker background, no tick: the top right corner holds the icon and the circle of versions); a bar at the bottom (`#tray`) shows the marked units and leads to the compare.
- **Unit card** (`detailHtml`, `state.detail`): a right-click or a long press (550 ms) on a unit (catalog, unit selection, the picture of a column of the compare, also a plain click there, a unit of Changes, the menu of a column) shows every value, two links (its Lua file on GitHub, the game version shown; a column of the compare: its game version, a unit of Changes: the version To, a unit that is gone: From (`detailDirOf`); `unitPageLink`: its page on beyondallreason.info if `unitpages.json` lists it, a Scavenger copy the page of its unit), the counterparts and the counters (a click on one shows that unit) and a button that adds or removes the unit. Android sends `contextmenu` for a long press, iOS does not: a timer on `touchstart` does the same, and the click after it is swallowed (`quietUntil`). Closed with ×, **Close**, a click beside it or Escape.
- **For the first visit:** at the very top, above the heading, a line says what to do and links to Changes and Help (gold links); its cross hides it for good (`intro` in the browser's storage).

## 4. Compare

**The link** `#/compare/<unit>,<unit>@<version>,<unit>~<weapon>,...?view=table&scav=1&ref=<unit>&diff=pct&versions=1` holds the units in their order, the view, **+ Scav**, the Ref (`diff=pct`: its differences in percent) and the filter; not the game version at the top (a page loaded starts with the newest; an old link's `v=` is ignored); `<unit>@<version folder>` is a column with a game version of its own, `~<weapon id>` a column that shows one weapon (`tokenOf`, `columnFromToken`). It is kept up to date without new history entries.

**Layout:** the toolbar (`toolbarHtml`), the columns, at the right the unit selection (it can be folded away; remembered). Columns and selection fill the window: the pictures shrink (60 to 300 px) so that the page needs no scrollbar. Without units the page says what to do and offers examples (`emptyCompareHtml`).

**The toolbar,** groups of buttons with icons (`ICONS`), a lit button is on, from the left: **Graphic / Table** · **Vanilla** / **+ Scav** · **Undo** / **Redo** / **Clear** (a gold badge with the number of steps; no step: no badge; **Clear** asks first, `askHtml`, then removes all units and the Undo and Redo steps) · **Save** (star, filled for a favorite) / **Export** / **Share** (at the right end, its word and icon gold, not filled like a button that is on: the main thing, the link to send; grey while there are no units). A button that cannot be used now is grey. On a phone the icons in one line with a small word below each (section 4c; from 400 px down a little narrower, so that it fits a 360 px screen); in a window up to 1000 px Undo and Redo, up to 800 px also Vanilla, + Scav, Save, Share and Export only as icons, so that the toolbar stays in one line.

**Graphic view:** a column is a unit: faction, the list of its versions, its tools, picture, name, description, tech level, counterparts, then the values as bars, scaled to the largest value of the row; a row is shown only if a unit has the value. The row Weapons keeps the height of every row: several kinds in one line, cut off with "…", all of them in the tooltip (on a phone the line breaks). Two units look like more: no mirrored pair. Each label has a tooltip (`tip` in `STATS`). Columns are 360 px wide at least, a little narrower (down to 280 px) when that saves a few pixels of scrolling (`fitColumns`); arrows at the edges show hidden columns and scroll to the next one.

**Table view:** one row per value, one column per unit, the largest value bold, the row names stay at the left. On a phone (`isPhone()`) two lines per value instead (`table.two-line`): its name in a line of its own over the whole width (`tr.t-lab`, a click sorts), the values in the line below (`tr.t-vals`). There is no column of names (`.t-corner` and `.t-nil` have no width), so the units get the room. The name stays at the left edge while the columns are scrolled (sticky; `--lab`, set in `updateMore`: right of the strip of a Ref and of the arrow at the left). The view is remembered in the browser.

**The versions of a column:** below the faction the list of the versions of its unit (`versionSelect`: the first version and each one in which its values changed, by date, "29 May 2026 · test-30236"; white if there are several, grey with one), right of it **Versions** (a clock with the number of versions; it adds the others as columns, see below). A column with a game version of its own in which the unit did not change (opened from Changes, a link of Share) shows that version by its date, the version of the last change in brackets: "3 Dec 2026 · test-32159 (as 1 Jan 2026)"; on a phone its date. The columns of the unit next to the pressed one and the added ones form one block in the order of the game versions, the oldest left, where the first of them was (`addOtherVersions`; from Changes the version before and after get the versions between and around them sorted in); the Ref stays as it was (Versions does not set or move it).

**The weapons of a column** (`weaponSelect`, always shown below the version): one weapon: its name, grey; no weapon: "No weapons", grey; more than one in `weaponList`: a white list, **All weapons** (the totals, the default) or one weapon by its name (`weaponLabel`: the type in brackets if the name is one word, "2×" if mounted twice, "· D-gun" / nuke / anti-nuke / EMP for what the totals leave out). A chosen weapon (gold) puts its values in place of the totals: damage per shot, shots per second, seconds per shot, DPS, DPS vs air, range, area of effect, DPS per metal (`withWeapon` in `unitOf`). It is part of the link, of Undo / Redo and of a favorite; the Scavenger copy and the columns added by Versions take the same weapon; a version of the unit without that weapon shows the totals.

**The tools of a column** (`toolButton`): at the left the grip (drag to move; arrow keys), at the right **Counters** (swords), **Counterparts** (arrows), **Ref** (one block, `refButton`: the balance, **±**, **%**), × (remove). Versions, Counters and Counterparts are lit while what they added is shown; pressed again they take it out and bring back what they put aside (`toggleTool`; only the newest one, older ones with Undo). These tools never set or move the Ref: it stays as it was, it goes only with its column when that is taken out.

- **Ref:** one unit at a time. Every other column is coloured against it (green better, red worse; less is better for costs, build time, seconds per shot, inaccuracy and moving aim error: `lower` in `STATS`; equal values grey) and shows the difference instead of the value (`valueText`: **+** more, **−** less, ±0; the colour says better or worse, so 86 metal more is **+86** in red), the value itself small beside it (`absText`), both in the tooltip and as a note on a click. The Ref column itself is yellow. It stays at its place; scrolled to the left edge it sticks there and shrinks to a strip with its values (see below).
- **± and %:** the left half of the Ref block (**±**) shows the difference as it is, the right half (**%**) in percent of the value of the Ref (`state.refPct`, `setRef`; from 10 % on whole numbers, below with one place after the point: 43 metal against 54 is **−20%**; the link: `diff=pct`). The other half switches the mode, the lit one pressed again switches the reference off. The balance takes the mode chosen last (`barunit.refMode` in `localStorage`, at first ±), or switches the reference off. While on, the block has a gold frame and the half chosen is gold. In the strip of a scrolled Ref only the balance and the half chosen are shown (in the table only the half).
- **Versions:** adds every other version of the unit as columns, the columns of the unit in the order of the game versions (see "The versions of a column" above); the Ref stays as it is. A column shows the newest version of its unit that is not newer than its game version (`stateVersion`). Values that differ between versions of a unit are marked gold (`anchorOf`, `cellChanged`).
- **Counters:** replaces the other columns with the units that counter this unit (`counters.json`; grey if none is known).
- **The picture** of a column (graphic and table view) is a button (`.pic-btn`, `col-detail`): a click opens the unit card of the column, with the values and the Lua file of the game version of the column (`state.detailDir`; the card says "Game version ...", `.d-ver`). The Lua file is on GitHub at the commit of that version (`sourceLink`: the last part of the version name, `test-31891-0460365` -> `0460365`; the path from `unitfiles.json`, for a unit whose file moved the path of that version); a Scavenger copy links the file of its unit. In the card the link is on its picture (`.d-piclink`) and a line below the values (`.d-src`).
- **Counterparts:** adds the units of the other factions with the same group in `counterparts.json`; also one button per counterpart under the description.

**The other buttons**

- **+ Scav:** the Scavenger copy of every unit right of it (about 10 % more cost, 25 % more hitpoints).
- **Vanilla** (an ice cream cone, `state.vanilla`, in the link `vanilla=1`, kept in a favorite; not an Undo step): only the units of the plain game. `vanilla.json` (`exporter/export_vanilla.py`): the commanders `armcom`, `corcom` and `legcom` and every unit reached from them through the `buildoptions` of the unit files in the game's repository, at the commit of each game version (the list of the first version, then what a later one added or took away; checked against the `builds` of a full export: the same units). Not in it: Scavengers, Raptors, the Epic and experimental units that a mod option adds, test and helper units. A unit of Armada, Cortex or Legion that is not in the list of its version gets a grey tag **Option** (`optionTag`, tooltip: only with a game option such as Tech Split or Experimental Extras), so that a change of it is not taken for a change of the plain game: on the cards and rows of the catalog (next to the tier), the rows of the changes (a removed unit: the list of the version From, else To), the head of a column and of the table, and the unit card. On: the columns of other units are put aside (`displayColumns`, `vanillaOk`; not removed: off brings them back), the badge on the button says how many; + Scav is grey; the unit selection lists only these units and only Armada, Cortex and Legion; Counterparts and Counters only these units. All columns put aside: the page says so.
- **Changed:** the catalog and the unit selection list only units with at least 2 versions (`versions=1`); each unit says how many (`versionsTag`, the gold circle with the number below the role icon, after the name in the list; on the picture of a unit of Changes too (`.chg-pic`, with the role icon above it: which units are changed often); in the unit selection of the compare the circle is a button, `pick-versions`: the unit in every version at once, as the button Versions of its column, one step of Undo, the button of the column lit to take them out again; shown also without the filter).
- **Undo / Redo** (Ctrl+Z / Ctrl+Y, also in the catalog): every change of the columns, their order and the game versions, up to 100 steps. Ref, + Scav and the view are not steps.
- **Save:** a favorite holds the units, + Scav and the Ref with its kind, ± or % (`localStorage`, `barunit.favorites`); **Favorites** in the header lists them, also those of Changes (section 4b) (load, delete); each entry is a link (`favLink`): the middle mouse button or Ctrl+click opens it in a new tab.
- **Share:** copies the link and says so; on a touch device it opens the share menu (`navigator.share`). The link of Share always holds the exact game versions (`compareLink(true)`): a column that shows the version of the page gets it as `<unit>@<version>` (the Ref too), so a link opened after a newer game version came out still shows the same values; the address bar and a favorite leave it out (they follow the newest version).
- **Export:** a dialog (`state.ask = 'export'`, `exportHtml`) with **CSV** and **Excel**; the file is made in the browser and downloaded (`download`), named `bar-compare-<units>.csv|xlsx`. `exportRows` lays it out as the table: the columns shown (`shown`, in their order, with + Scav), the first rows Unit, Name, Faction, Tier, Description, Game version, Weapon (and Reference), then one row per value of the page (`STATS`, only those a unit has); numbers as numbers, rounded to two places, the build time raw, as on the page. With a Ref a block below holds the differences to it, as they are or in percent (`state.refPct`). CSV (`csvOf`): in the language of the browser (`navigator.language`): a language with a decimal comma (German) gets 16,5 and semicolons, else 16.5 and commas; no thousands separators, UTF-8 with a BOM. Excel: a small .xlsx written without a library (`xlsxOf`, `zipOf`: a zip without compression, CRC-32): one sheet, the names bold, the first column and the head rows frozen.
- **Sorting:** a click on the name of a value orders the columns by it, the best first, again: the other way round (`state.sort`, an Undo step).

**The weapon filter** (`weaponFilterHtml`, right of Changed): every weapon of the units of the version shown, by name (`weaponKey`), alphabetical, with the number of units that have it (`allWeapons`; Scavenger copies not counted); a weapon chosen lists only the units that have it, alone or among their weapons, of all factions and kinds (like the search; tech levels and search still apply; a faction or kind pressed ends it).

**The unit selection:** the heading **Select units** (gold, bold like the faction names of the columns) with **Hide ▶** at the right: it folds the selection away to a narrow strip at the right edge (the word Select units written upwards; a click brings it back; remembered in the browser), the search, **Changed** (only with more than one game version), the choice of units (section 3, with tech levels), the units as pictures; a click adds a column, units already shown are dimmed.

**Search** (everywhere): a text finds the start of a word in the name or description (`pawn`: Pawn, Pawn Launcher); `<armpw` finds a part of the code name (the field turns green).

**Game versions:** the list at the top (date first, grouped by month, the newest at the top: `versionOptions`, also From and To of Changes, so that the version chosen is seen as soon as the list opens, also on a phone) shows the units as they were. It always starts at the newest version (not kept in the link or the browser); an older one chosen is gold (`select.old`), so that it is seen that older values are shown. The catalog marks the units changed in the version shown. Only values count as a change, never a new picture alone.

**Keyboard:** everything can be reached with Tab (gold frame); Enter or Space marks a unit in the catalog; arrow keys move a column by its grip; Escape closes a menu, the unit card and the favorites.

**The reference strip** (all widths): the class `scrolled` on `.cmp-scroll` is set in `updateMore` (24 px after the column sticks, off below 4 px; `refStuckAt`).

- Graphic view: the column gets narrower with every pixel scrolled (`--refw`, down to 88 px, 76 px on a phone), so the next column stays beside it.
- Table view: the column next to the row names (`.ref-col`, 64 / 56 px; `--lw`; 0 on a phone, where the names stand in lines of their own). An empty cell behind the last column (`.t-pad`, sized in `updateMore`) takes the width the strip gives up, so the scrolled area keeps its width (a width that changed while the bar was dragged made the columns jump to and fro), and on a narrow window gives the room to bring the last column beside the strip.
- On a touch device (class `touch` on the page: coarse pointer or first touch) a swipe ends with a column beside the strip (`scroll-snap`, `snapTable`); not with the mouse, where it pulled the columns back while the bar was dragged.

**The names stay in view** (`updatePin`): scrolled down so far that the names are gone, a line at the top shows a small picture and the name above each column.

## 4b. Changes

`#/changes/<to version>?from=<version>&faction=<id>&kind=<category>&tiers=1,2&value=<key>&q=<search>&scav=1&vanilla=1`: what changed in the game between two versions. The link (`changesLink`) holds the range and the filters (a filter that is off is left out; a link without them: all off); a change of a filter writes the address anew (`refreshChanges`, `keepAddress`, no new history step), so a shared link and a favorite show the same list. **Changes** in the header links the page with its range and filters as they were left.

- **◀ Older / Newer ▶** move From and To by one version together (`chg-step`), to click through the patches; **▶| Latest** (`chg-latest`, right of them, `ICONS.latest`) goes back to the newest change, the newest version against the one before, the filters stay (grey while that is shown); **From / To** choose any range (default: the newest version against the one before; the boxes are wide enough for the whole name with "(9 changed)"). The address holds the range.
- **The list:** every changed unit with its changed values as `old → new` (green: better for the unit, red: worse), a changed picture, new and gone units. One column per faction (`.chg-grid`, Armada at the left): a unit and its counterparts in one row (`changeGroup`), the rows by name, first the ones with an Armada unit. One faction only, or up to 900 px: a plain list.
- **Filters:** the choice of units (section 3; all five factions always offered, one without an entry pale), and after To in this order: the search, **Value** (only units in which it changed), then two buttons with icons like the toolbar of the compare (on a phone: Value and the two buttons behind one button **Filter**, which says how many are on; the search below Filter, and below the filters when they are open): **Vanilla** (the same switch `state.vanilla` as in the compare and the catalog: only units of the plain game, a removed unit in the list of the version From, the others in To; only Armada, Cortex and Legion offered; + Scav grey) and **+ Scav** (named and placed as in the compare; off: a Scavenger copy that changes with its unit is left out and counted; the count below the filters, "58 Scavenger copies not listed: show them", is a gold link that switches + Scav on). The address holds them (see above).
- **The text at the top:** a yellow box like **New here?** of the catalog (`.intro.chg-intro`); its **✕** hides it for good (`chgIntro` in the browser).
- **A long name** breaks into a second line (not cut off); the tags Option and removed go behind it.
- **Weapons:** a unit with more than one weapon also lists the changes of each weapon (`weaponFields`: "J7Laser (BeamLaser): DPS", a dashed frame) and the weapons it got or lost; **Value** finds them by the value (DPS finds the DPS of a weapon too).
- **Engine only:** values that differ only because the engine changed (`engineOnly`) are named in a note, not listed.
- **A click on a unit** opens the compare with the unit in exactly the versions From and To (`<unit>@<from>,<unit>@<to>`; each column shows that version by its date, section 4), side by side; for a changed unit the version before is the Ref with the differences as they are (`ref=<unit>@<from>`, not in percent), so the column of the new version shows what changed (a cost from 1850 to 1800: the Ref shows 1850, the new version −50).
- **Save, Export, Share** (`changesToolsHtml`, `#chg-tools`): right of Vanilla and + Scav, the same three buttons as in the compare (on a phone at the top of the controls, above Older / Newer, not folded away; on a phone both groups each in a line of their own, in the middle). **Save** keeps a favorite `{ page: 'changes', link }` (lit while the versions and filters are a favorite; pressed again: removed); the list of favorites names it "Changes 3 Dec 2026 → 7 Dec 2026" with its filters (`changesFavLabel`), loading it opens the link. **Export** (`changesExportRows`): the units listed with the filters of the page, by faction and name, one row per value that changed: Unit, Name, Faction, Tier, Change, Value, Before, After, Difference (numbers as numbers; a new or a removed unit one row, a changed picture a row "Picture"), as CSV or Excel (sheet "Changes"), `bar-changes-<from>-to-<to>.csv|xlsx`. **Share:** copies the full link with both versions and the filters (`changesLink()`, also when the page was opened as `#/changes`; on a touch device the share menu).
- Code: `rangeChanges`, `changeRow`, `changeGroup`, `changesFiltered`, `changesListHtml`, `renderChanges`.

## 4c. Phones and narrow windows

`isNarrow()`: up to 900 px, `isPhone()`: up to 600 px; the rules at the end of `style.css`. The page is never wider than the screen.

- **Up to 900 px:** the unit selection comes up from the bottom edge with **+ Add units** (**Done** closes it); a column is moved with two arrow buttons instead of the grip; the pictures are 200 px and the page scrolls.
- **Up to 600 px:** two columns on the screen; the header without the word Favorites; the name of a value above its bar; the toolbar as icons in one line, a small word below each (shorter words where the long one does not fit: Bars, Scav, Saved; `PHONE_LABELS`; not in a window up to 500 px high); the head of a column in one line: faction, the **Ref** block and a menu (three dots, 36 px; the menu has ± and % as two entries); pictures 104 px (72 px in a window up to 500 px high); the table with the name of a value in a line above its values.
- **The menu of a column** (`menuHtml`): a sheet from the bottom with one entry per tool, each with a line that says what it does: reference, all values, versions, counterparts, counters, move, the game version, remove.
- **Two columns and a strip:** a column is half the screen less 25 px (`--colmin`), so that a strip of the next column shows under the narrow arrow at the right edge: the arrow does not cover the values of the second column.
- **Snapping** (with a finger, `.touch`): the columns snap to their start after a swipe; the start of the page is a snap point as well (the head of the Ref column), else a Ref at the left made the columns jump sideways on load.
- **Catalog:** three units per row, the categories in one row to swipe; **Changes:** one column, the selects as wide as the screen.
- **Header:** two lines up to 900 px (brand, game version, GitHub, Help; then the pages), from 360 px on; above it one line (the label "Game version" up to 1400 px and the words GitHub and Help up to 1180 px left out). The brand is never broken into two lines.
- **Up to 900 px (a tablet):** the names of the values in a column of 116 px, so that "Seconds per shot" is not cut off.
- **Used with a finger** (`pointer: coarse`, also a tablet wider than 600 px): the buttons of a column 38 px (Ref, ±, %, move, versions, remove), the counterparts and the selects of a column higher; in the header the pages, Favorites, Help and GitHub at least 36 to 40 px high.
- **Back** (`syncLayer`): what is open over the page (the values of a unit, the menu of a column, the unit selection from the bottom, Favorites, a question) adds a step to the history of the browser: the Back button of a phone closes it and stays on the page. Closed with a button, the step is taken back (no steps pile up); a change made while it was open (a column moved, a unit added) stays.
- **iPhone and iPad:** `maximum-scale=1` is added to the viewport there, so that Safari does not zoom in when a search field or a list gets the focus (Safari still zooms with two fingers); not in other browsers, where it would stop that zoom.
- **Heights:** the values of a unit and the unit selection from the bottom use `dvh` (the height without the address bar of the phone).

## 5. Running it

```
"export and render all units.bat"    makes what is missing: data and pictures
website\serve.bat                    or: python website/serve.py [--port 8000] [--no-browser]
```

**Screenshots** (the pictures of the READMEs and the link preview: `docs/compare.png`, `catalog.png`, `changes.png`, `phone.png`, `unitcard.png`, `website/preview.png`): with the server running, `node docs/screenshots.mjs`. Each line it prints should say `[ true, true ]` (the font loaded, the page not wider than the window). Taken again after every change that is seen on them.

**Checking a layout** before it is done: the widths 360, 390 and 412 px (phones), 610 to 900 px (tablets), 1000 to 1400 px; nothing wider than the window, the toolbar in one line, nothing covered (the smoke test checks the widths of the compare).

The server listens on `127.0.0.1` only. It keeps its connections open (HTTP/1.1: one connection per picture used up the buffers of Windows, `ERR_NO_BUFFER_SPACE`) and sends `Cache-Control: no-cache` for everything but pictures and fonts, so that the browser does not show an old style or script after a change.

## 6. Publishing with GitHub Pages

`.github/workflows/pages.yml` publishes `website/` at `https://ralf1108.github.io/BARUnitComparer/` on every push to `main` that changes it (or by hand: "Run workflow"). One time: **Settings > Pages > Source: GitHub Actions**. Three jobs: **test**, **build** (uploads the artifact `github-pages`) and **deploy** (publishes it), as in GitHub's own Pages workflow: with upload and publish in one job `deploy-pages` often did not find the artifact just uploaded ("No artifacts named github-pages were found", since November 2026). If **deploy** fails, it waits a minute and tries once more; after that **Re-run failed jobs** runs only the deploy again, with the same artifact.

- **Tests first** (`tests.yml`, also for pull requests and other branches); the site is published only if they pass:
  - `tests/test_data.py`: the rules and the data files (versions, reduced file, chain of diffs, history, pictures with lower case names, counterparts, counters).
  - `tests/test_chain.py`, `tests/test_year.py`: the chain of `reduce_units.py` on made-up exports; the versions of the year (Git, engines, the plan of `update_versions.py`).
  - `tests/test_tools.py`: helpers.
  - `tests/website_smoke.mjs`: the page in a headless Edge or Chrome: catalog, the choice of units, the unit card, compare (all buttons, Ref, the strip, sorting, Share, Export, steady scrolling), the link, favorites, game versions, Changes (range, Older / Newer, columns, filters, the link with the filters, Save / Export / Share, a click on a unit), Help, a phone (390 px), and no script error and no missing file.
  - `python tests/make_chain_site.py <folder>` makes a copy of the site with a made-up chain of versions (a gone unit, an engine change); the tests run on it with `BARUNIT_ASSETS=<folder>/assets`, `BARUNIT_SITE=<folder>`.
  - Locally: `python -m unittest discover -s tests` and `node tests/website_smoke.mjs` (after `npm install` in `render_unit/`; own port).
- The workflow leaves out what the page does not read (the full `units-<version>.json`, `serve.py`, `serve.bat`): about 28 MB, 2100 files. All file names are lower case (Pages is case sensitive).
- **A new game version:** the daily check (`check-versions.yml`) opens an issue; then `update game versions.bat` (exports the new versions, refreshes counterparts, counters, `unitfiles.json`, `vanilla.json`), check in `website/assets/`, push. Checked up to: `checkedUpTo` in `versions.json`.
- The page ends with a notice: unofficial fan project, content removed on request, the licences ([licence.md](licence.md)).
- **Visits** are counted with [GoatCounter](https://www.goatcounter.com/) (dashboard: `https://ralf1108.goatcounter.com/`; no cookies, no IP addresses kept; the notice says so). The script in `index.html` counts nothing by itself (`no_onload`): `countVisit` in `app.js` counts the page opened and each change to another page (`#/catalog`, `#/compare`, `#/changes`, `#/help`), not each unit added. GoatCounter counts nothing on localhost.

## 7. Open

- The BAR developers still have to be asked whether the published pictures are in order ([licence.md](licence.md)).
- `counters.json` has only 25 units (Armada and Cortex), as many as the counter charts name.
- `counterparts.json`: some groups have several units of one faction (the exporter lists them).
- A 3D view of the model is not built ([game-files.md](game-files.md)).
