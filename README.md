# BARUnitComparer

[![Tests and publish](https://github.com/Ralf1108/BARUnitComparer/actions/workflows/pages.yml/badge.svg)](https://github.com/Ralf1108/BARUnitComparer/actions/workflows/pages.yml)

## 👉 [**Open the website: https://ralf1108.github.io/BARUnitComparer/**](https://ralf1108.github.io/BARUnitComparer/) 👈

Look up and compare the units of [Beyond All Reason](https://www.beyondallreason.info/) (BAR): every unit of Armada, Cortex, Legion, Scavengers and Raptors, with pictures and values, side by side and weapon by weapon, and what each patch of the game changed. It runs in the browser, also on a phone. An unofficial fan project.

## Three pages

### Catalog

Pick a faction (or **All factions**, the start), a tech level and a kind of unit, click the units you want, press **Compare**. The numbers on the buttons say how many units each faction and kind has. A gold circle on a unit (also on Changes) gives the number of its versions (the first one and one for every patch that changed it). The search finds units of all factions; **Changed** lists just the units that some patch changed, **Vanilla** only the units of the plain game (Armada, Cortex and Legion, no Epic units). **Game version** shows the units as an older patch left them; a unit clicked then goes into the comparison in that version.

[![The catalog: the bots of all factions](docs/catalog.png)](https://ralf1108.github.io/BARUnitComparer/)

<img src="docs/unitcard.png" width="230" align="right" alt="The unit card of Pawn: all values, the link to its Lua file, counterparts and counters">

**The unit card:** right-click a unit (on a phone: hold it), in the catalog, in the unit selection of the compare, on a unit of Changes or on the picture of a column (there a plain click is enough; the card is in the game version of the column). It shows all values of the unit, a link to its **Lua file** in the game's source on GitHub (also a click on its picture), a link to its **unit page** on beyondallreason.info, its **counterparts** in the other factions and the units that **counter** it; a click on one of them shows that unit. From here it goes into the comparison, too.

<br clear="right">

### Compare

Every unit is a column, every value a bar (or a row of the table). Add more units from **Select units** at the right (**Changed** lists just the units that some patch changed; **Hide** folds it away for more room; **Any weapon** lists every weapon of the game and shows only the units that have the one you choose). The buttons are explained [below](#the-buttons-of-the-compare).

[![The compare page: three units side by side, Pawn as the reference](docs/compare.png)](https://ralf1108.github.io/BARUnitComparer/#/compare)

### Changes

What a patch changed: every unit whose values differ between two game versions, old value → new value, for a unit with several weapons also per weapon. One column per faction, so a unit and its counterparts in the other factions stand side by side; **Compare** at the left of a row opens its units together in the compare. **◀ Older / Newer ▶** steps through the patches one by one, **▶| Latest** goes back to the newest one; the search, the kind of value and the same choice of faction, tech level and kind of unit as in the catalog narrow the list. A click on a unit opens it in the compare in exactly these two versions, the older one as the reference. **Save** keeps the range with its filters as a favorite, **Export** writes the list as CSV or Excel (before, after, difference), **Share** copies the link.

[![The page Changes: the units that changed between two game versions](docs/changes.png)](https://ralf1108.github.io/BARUnitComparer/#/changes)

## The buttons of the compare

| At the top, from the left | |
|---|---|
| **Graphic / Table** | bars with pictures, or a compact table |
| **Vanilla** (ice cream) | only the units of the plain game: Armada, Cortex and Legion as their commanders can build them, no Scavengers, Raptors or Epic units; also in the unit selection. The number on it: how many units it puts aside |
| **+ Scav** | the Scavenger copy next to every unit |
| **Undo / Redo / Clear** | take back or repeat a change (Ctrl+Z / Ctrl+Y); Clear starts again |
| **Save** | keep the selection as a favorite |
| **Export** | download the values as **CSV** or **Excel**: one row per value, one column per unit |
| **Share** (gold) | copy the link of the comparison to send it (on a phone: the share menu); it holds the exact game version of every unit |

| Above each unit | |
|---|---|
| **Ref** (balance, **±**, **%**) | this unit is the reference: the others show the difference to it, green if better, red if worse; **±** as it is (+86), **%** in percent (−20%) |
| **Versions** (clock) | all game versions of the unit side by side, sorted by date, the changes marked |
| **Weapon list** | all weapons together or one of them; the signs beside it say what it hits (ground, air) |
| **Counterparts** (arrows) | the same job in the other factions |
| **Counters** (swords) | the units that are good against it |

A click on the **picture** opens the unit card in the game version of the column, with its Lua file on GitHub. In the unit selection a click on the gold circle adds every version of the unit at once. A lit button pressed again takes back what it did. Drag a column by its grip to move it; click the name of a value to sort by it. Besides cost, hitpoints, speed, **turn rate**, **acceleration** and range there are **damage per shot**, **shots per second**, **seconds per shot**, **DPS**, **DPS vs air**, **area of effect** (its diameter, as in the patch notes), **edge effect** (edge effectiveness), **inaccuracy**, **moving aim error**, **projectile speed**, the damage of its **self-destruct** and its **death explosion** (for crawling bombs the self-destruct is the attack), **HP per metal** and **DPS per metal**. A unit shows the newest game version; its list above it (or **Versions**) shows an older patch.

**On a phone:** two units on the screen, swipe sideways for more (the arrow at the edge shows there are more); the menu (three dots) of a unit has all its tools; **+ Add units** opens the selection. On a phone the toolbar shows the icons with a short word below each, in the same order.

<a href="https://ralf1108.github.io/BARUnitComparer/"><img src="docs/phone.png" width="260" alt="The compare page on a phone: two units, Pawn as the reference"></a>

The page **Help** on the website explains every button and value.

---

## For developers

The page is plain HTML, CSS and JavaScript (`website/`, no build step); its data is in the repository (`website/assets/`). The game is only needed to **make new data**.

```
installed game ──► exporter ──► unit data (JSON) ──┐
  (BAR)            (Lua, headless)                  ├──► website/assets/ ──► the website (GitHub Pages)
               └─► renderer ──► unit pictures ──────┘
                   (3D models, Python + browser)
```

**Run it locally:** install [Python 3](https://www.python.org/downloads/), double click `website/serve.bat` (or `python website/serve.py`); the browser opens `http://localhost:8000/`.

**Make new data** (BAR installed and started once):

| File | What happens |
|---|---|
| `update game versions.bat` | finds the new game versions; each one that changed a unit value is downloaded, exported, rendered and compared with the version before. A daily check on GitHub opens an issue (an email) when there is a new one |
| `export and render all units.bat` | makes what is missing for the installed game version: unit data and pictures (a finished version: nothing) |

**Tests** (run by GitHub on every push that changes the site, the tools or the tests; the site is published only if they pass): `python -m unittest discover -s tests` and `node tests/website_smoke.mjs` (needs `npm install` in `render_unit/`).

| Folder | Content |
|---|---|
| `website/` | the page and its data in `assets/` |
| `exporter/` | gets the unit data out of the game |
| `render_unit/` | makes the pictures from the 3D models |
| `shared/`, `tests/` | shared code, automatic tests |
| `docs/` | technical documents: [index](docs/README.md), [the website](docs/website.md), [tools](TOOLS.md) |

## Licence

The code is under the [MIT licence](LICENSE). The game data, models and textures of Beyond All Reason have their own licences (mostly CC BY-NC-ND 4.0, see [docs/licence.md](docs/licence.md)). The unit data, pictures and icons in `website/assets/` are derived from them: this is an unofficial fan project, and they are taken down on request of the BAR developers.
