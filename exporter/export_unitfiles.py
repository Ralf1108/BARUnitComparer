"""export_unitfiles.py: where the definition (Lua file) of every unit is in the repository of the game, for the link of a unit picture to GitHub.

    python exporter/export_unitfiles.py [--out website/assets] [--cache cache/bar.git]

Writes <out>/unitfiles.json. The source is the clone of the game repository without file contents (git_history.py, cache/bar.git), at the commit of each game
version (the last part of its name: test-31891-0460365 -> 0460365): the paths with their upper and lower case as on GitHub (the packages of the installed game
hold them in lower case only, and the UnitDefs of the game know no file name). The page links to the file at the commit of the version a column shows.

- A unit is defined in <unit>.lua (nearly all); a file that defines several units (units/Legion/Legion EvoCom/legcombabyunits.lua) is found by `git grep`.
- A Scavenger copy (<unit>_scav) has no file: the game makes it from the unit; it is not listed (the page links the file of the unit).
- A unit made in a loop (comeffigylvl1..5 in comeffigy.lua, lootboxnano_t1_var1.. in lootboxnano.lua): the file whose name its name starts with.
- A unit made from another one in a file of several units (unitsTable.babyleggob = VFS.Include(".../leggob.lua").leggob) links that file.
- The file:
    {"repo": "https://github.com/beyond-all-reason/Beyond-All-Reason", "dirs": ["units/ArmBots", ...],
     "units": {"armpw": 3, "babyleggob": [12, "legcombabyunits.lua"], ...},          the newest place: the folder (index in dirs), the file if not <unit>.lua
     "moved": {"legmext15": [["test-29183-32bb796", 7], ["test-30971-cc1a982", 9]]}}   a unit whose place changed: from which version on which place
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'exporter'))
sys.path.insert(0, str(ROOT / 'shared'))
import git_history  # noqa: E402
from reduce_units import read_gz, find_base  # noqa: E402

REPO_URL = 'https://github.com/beyond-all-reason/Beyond-All-Reason'


def commit_of(version):
    """test-31891-0460365 -> 0460365"""
    return version.rsplit('-', 1)[1]


def units_per_version(out, versions):
    """{version: set of units} from the base and the diff files (a diff lists the changed and new units and the names of the gone ones)."""
    base = find_base(out)
    have = set(read_gz(next(base.glob('data/units-*.reduced.json.gz')))['units'])
    res = {}
    for v in versions:
        if not v.get('base'):
            d = read_gz(out / v['dir'] / 'data' / v['file'])
            have = (have | set(d.get('units', []))) - set(d.get('removed', []))
        res[v['version']] = set(have)
    return res


def places(repo, commit, wanted):
    """{unit: path} of the units in `wanted` at a commit. <unit>.lua first, then the files that define several units."""
    wanted = wanted | {u[:-5] for u in wanted if u.endswith('_scav')}   # a Scavenger copy links the file of its unit (also when only the copy is exported)
    by_name = {}
    for f in git_history.git(repo, 'ls-tree', '-r', '--name-only', commit, 'units').splitlines():
        if f.endswith('.lua'):
            by_name.setdefault(f.rsplit('/', 1)[-1][:-4].lower(), f)
    found = {u: by_name[u] for u in wanted if u in by_name}
    rest = sorted(u for u in wanted - set(found) if not u.endswith('_scav'))
    if rest:
        # the definition in a file of several units: "<tab>babyleggob = {" or "unitsTable.babyleggob = VFS.Include(...)" (POSIX classes: git grep -E knows no \s)
        pattern = r'^[[:space:]]*([A-Za-z_]+\.)?(' + '|'.join(re.escape(u) for u in rest) + r')[[:space:]]*='
        r = subprocess.run(['git', '-C', str(repo), 'grep', '-i', '-E', '-o', pattern, commit, '--', 'units'], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           text=True, errors='replace')
        for line in r.stdout.splitlines():   # <commit>:<path>:<match>
            _, path, match = line.split(':', 2)
            u = match.split('=')[0].strip().split('.')[-1].strip().lower()
            if u in rest and u not in found:
                found[u] = path
    # made in a loop ("comeffigylvl" .. lvl in comeffigy.lua, the variants in lootboxnano.lua): the file whose name the unit's name starts with, the longest one
    for u in wanted - set(found):
        if not u.endswith('_scav'):
            stems = [s for s in by_name if len(s) >= 5 and u.startswith(s)]
            if stems:
                found[u] = by_name[max(stems, key=len)]
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--out', default=str(ROOT / 'website' / 'assets'), help='the folder with versions.json (default website/assets/)')
    ap.add_argument('--cache', default=str(git_history.CLONE), help='the clone of the game repository (default cache/bar.git)')
    a = ap.parse_args()
    out = Path(a.out)
    versions = json.loads((out / 'versions.json').read_text(encoding='utf-8'))['versions']
    repo = git_history.ensure_clone(a.cache)
    have = units_per_version(out, versions)
    history = {}   # unit -> [(version, path)] in the order of the versions, only when the path changes
    for v in versions:
        name = v['version']
        for u, p in places(repo, commit_of(name), have[name]).items():
            h = history.setdefault(u, [])
            if not h or h[-1][1] != p:
                h.append((v['dir'], p))
    missing = sorted(u for u in set().union(*have.values()) if u not in history and not (u.endswith('_scav') and u[:-5] in history))
    dirs = sorted({p.rsplit('/', 1)[0] for h in history.values() for _, p in h})
    index = {d: i for i, d in enumerate(dirs)}

    def place(u, p):
        d, f = p.rsplit('/', 1)
        return index[d] if f.lower() == u + '.lua' else [index[d], f]

    data = {'repo': REPO_URL, 'dirs': dirs, 'units': {u: place(u, h[-1][1]) for u, h in sorted(history.items())},
            'moved': {u: [[v, place(u, p)] for v, p in h] for u, h in sorted(history.items()) if len(h) > 1}}
    (out / 'unitfiles.json').write_text(json.dumps(data, separators=(',', ':')) + '\n', encoding='utf-8')
    print(f'unitfiles.json: {len(data["units"])} units in {len(dirs)} folders, {len(data["moved"])} moved'
          + (f'; no file found for {len(missing)}: {", ".join(missing[:20])}' if missing else ''))


if __name__ == '__main__':
    main()
