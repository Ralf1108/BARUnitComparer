# Working on this repository

BARUnitComparer: a website (plain HTML, CSS and JavaScript in `website/`, published with GitHub Pages) that shows and compares the units of Beyond All Reason, and the
Python, PowerShell and Lua tools that make its data and pictures from the installed game.

**The specification is in `docs/`** (start with [docs/README.md](docs/README.md); the website: [docs/website.md](docs/website.md); game versions:
[docs/versions.md](docs/versions.md)). Every change of behaviour is written there in the same change; the READMEs are for users and stay short. Read the part of
the documents you work on before changing code.

## How we work

- Answers to the owner in German; code, comments, documents and commit messages in English.
- **Commit and push only when asked** ("commit", "push", "commit und push"); "push" alone also means commit what is done. When asked for several commits, one per topic.
- **GitHub (Actions runs, Pages, issues) is not queried on our own**, also not after a push: only when the owner asks. The live site can be looked at without the API.
- Never delete the owner's results (`out/` folders, `website/assets/`); try things in a folder of their own (`cache/`, a scratch folder).
- A layout change is checked at phone widths (360, 390, 412 px), tablet widths and a desktop width before it is called done, with screenshots looked at.
- After a change of the layout or look that is seen on the README pictures: `node docs/screenshots.mjs` (the server must run). Not for a game version update (date, new values).
- Before every commit: the tests below pass.

## Commands

```
python website/serve.py --no-browser          the page at http://localhost:8000/
python -m unittest discover -s tests          data, rules, chain, tools
node tests/website_smoke.mjs                  the page in a headless Edge, Chrome or Chromium (own port; shared/browser.mjs)
python tests/make_chain_site.py <new folder>  a copy with a made-up chain of versions; then BARUNIT_ASSETS=<folder>/assets for the data tests and
                                              BARUNIT_SITE=<folder> for the smoke test (as the workflow does)
node docs/screenshots.mjs                     the README pictures
python exporter/update_versions.py --list     new game versions (no game needed); without --list: export them (the game must be installed)
python exporter/check_new_versions.py         the same check as the daily workflow
python exporter/reexport.py <step>            all data again after a change of exporter/unit_rules.py: export (the game, ~4 h), reduce (no game start,
                                              but BAR installed),
                                              pictures, compare, apply (docs/versions.md, "A change of the rules")
python exporter/check_sources.py           the unit files (Lua) against the values of the engine, every exported version (docs/exporter.md)
```

## Notes for the tools of a session (Windows)

- The Bash tool is Git Bash: a page address with `#/...` as an argument needs `MSYS_NO_PATHCONV=1`, else it becomes a Windows path.
- Larger edits of `app.js` with JavaScript template strings: a small Python script that replaces exact strings (and asserts that each is found once) is safer than
  a shell heredoc.
- Long runs (export of game versions, about a minute per version) go to the background; the game needs enough free memory.
