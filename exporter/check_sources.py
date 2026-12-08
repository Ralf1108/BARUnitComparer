"""check_sources.py: compares the unit files of the game (the Lua sources at the commit of each version) with the values the engine gives
(the full exports `units-<version>.json` that `exporter/reexport.py` keeps), for every exported version. No game is started.

    python exporter/check_sources.py [--folder cache/reexport] [--out cache/check_sources.json]

Why: it shows which values exist only in the running game (docs/exporter.md, "Reading the unit files without the game"). Compared are the numbers
of a unit file whose name the engine knows too (case ignored; workertime = buildSpeed) and of its weapons (`<unit>_<weapon>`), with the engine's
units where they are plain: areaofeffect = 2 x the radius, weaponvelocity = projectilespeed x 30, reloadtime = reload, burst = salvoSize,
burstrate = salvoDelay, damage.<armour> = damages.<armour>. Other fields in other units (accuracy in radians, times in frames, ...) are listed
as differences too; their ratio is the same for every unit, which the summary shows.

The output: a summary per field (units that differ, comparisons, the most common ratios engine / file) and the JSON file with every difference
as runs of versions: {"diff": {field: {unit or unit:weapon: [[first version, last version, file, engine], ...]}}, "checked": {...},
"fails": {blob: reason}, "nofile": {unit: versions}}. The unit files are read from the clone cache/bar.git (git_history.py).
"""
import argparse, collections, glob, json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'exporter'))
import lua_tables  # noqa: E402

GIT = ['git', '-C', str(ROOT / 'cache' / 'bar.git')]
UNIT_ALIAS = {'workertime': 'buildspeed', 'maxvelocity': 'speed'}
WEAPON = {'areaofeffect': ('damageareaofeffect', 2), 'reloadtime': ('reload', 1), 'weaponvelocity': ('projectilespeed', 30),
          'burst': ('salvosize', 1), 'burstrate': ('salvodelay', 1)}   # file key -> (engine key, factor: engine x factor = file)


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def same(a, b):
    return abs(a - b) <= 1e-3 * max(1, abs(a), abs(b))


def version_of(folder):
    return Path(folder).name


def unit_files(commit):
    out = subprocess.run(GIT + ['ls-tree', '-r', commit, 'units'], capture_output=True, text=True, encoding='utf-8', check=True).stdout
    return [(line.split()[2], line.split('\t', 1)[1]) for line in out.splitlines() if line.endswith('.lua')]


def read_all(oids):
    """{blob: table or None}, {blob: reason}: every unit file read once (git cat-file --batch)."""
    p = subprocess.Popen(GIT + ['cat-file', '--batch'], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    parsed, fails = {}, {}
    for o in oids:
        p.stdin.write((o + '\n').encode()); p.stdin.flush()
        head = p.stdout.readline().split()
        if len(head) < 3:
            parsed[o], fails[o] = None, 'missing in the clone'; continue
        data = p.stdout.read(int(head[2])); p.stdout.read(1)
        try:
            t = lua_tables.parse(data.decode('utf-8', 'replace'))
            parsed[o] = t if isinstance(t, dict) else None
        except Exception as e:
            parsed[o], fails[o] = None, str(e)[:80]
    p.stdin.close(); p.wait()
    return parsed, fails


def compare(folder):
    dirs = sorted(glob.glob(os.path.join(folder, 'test-*')), key=lambda d: int(re.search(r'test-(\d+)', d).group(1)))
    files = {d: unit_files(d.rsplit('-', 1)[1]) for d in dirs}
    parsed, fails = read_all(sorted({o for v in files.values() for o, _ in v}))
    res = collections.defaultdict(lambda: collections.defaultdict(list))
    checked, nofile = collections.Counter(), collections.Counter()

    def note(key, who, d, a, b):
        checked[key] += 1
        if not same(a, b):
            res[key][who].append((version_of(d), a, b))

    for d in dirs:
        full = [f for f in glob.glob(os.path.join(d, 'data', 'units-*.json')) if not f.endswith('.reduced.json.gz')]
        if not full:
            print(f'{version_of(d)}: no full export, left out', file=sys.stderr); continue
        engine = json.load(open(full[0], encoding='utf-8'))['units']
        src = {}
        for o, _ in files[d]:
            for name, u in (parsed.get(o) or {}).items():
                if isinstance(name, str) and isinstance(u, dict):
                    src[name.lower()] = u
        for name, e in engine.items():
            u = src.get(name)
            if u is None:
                nofile[name] += 1; continue
            g = {k.lower(): v for k, v in e['game'].items()}
            for k, v in u.items():
                if isinstance(k, str) and num(v):
                    ek = UNIT_ALIAS.get(k.lower(), k.lower())
                    if num(g.get(ek)):
                        note('unit.' + k.lower(), name, d, v, g[ek])
            ew = {w['name'].lower(): w for w in e['editor'].get('weapons', [])}
            for wn, w in (u.get('weapondefs') or {}).items():
                eng = ew.get(f'{name}_{str(wn).lower()}')
                if not isinstance(w, dict) or not eng:
                    continue
                g = {k.lower(): v for k, v in eng.items()}
                dm = {str(a).lower(): b for a, b in (eng.get('damages') or {}).items()}
                for k, v in w.items():
                    k = str(k).lower()
                    if k == 'damage' and isinstance(v, dict):
                        for a, b in v.items():
                            if num(b) and str(a).lower() in dm:
                                note('weapon.damage.' + str(a).lower(), f'{name}:{wn}', d, b, dm[str(a).lower()])
                    elif num(v):
                        ek, f = WEAPON.get(k, (k, 1))
                        if num(g.get(ek)):
                            note('weapon.' + k, f'{name}:{wn}', d, v, g[ek] * f)
        print(version_of(d), file=sys.stderr)

    def runs(lst):
        out = []
        for v, a, b in lst:
            if out and out[-1][2] == a and out[-1][3] == b:
                out[-1][1] = v
            else:
                out.append([v, v, a, b])
        return out
    return {'versions': len(dirs), 'checked': checked, 'fails': fails, 'nofile': dict(nofile),
            'diff': {k: {who: runs(lst) for who, lst in v.items()} for k, v in res.items()}}


def summary(r):
    print(f"{r['versions']} versions; {len(r['fails'])} file versions not readable (more Lua than tables); "
          f"{len(r['nofile'])} units of the engine without a file ({sum(1 for u in r['nofile'] if u.endswith('_scav'))} Scavenger copies)")
    for k in sorted(r['checked'], key=lambda k: (-len(r['diff'].get(k, {})), k)):
        d = r['diff'].get(k, {})
        raptors = sum(1 for u in d if u.startswith('raptor'))
        ratios = collections.Counter(round(b / a, 4) if a else None for x in d.values() for _, _, a, b in x).most_common(2)
        print(f"{k:34} {len(d):4} differ ({raptors} raptors) of {r['checked'][k]:7} compared" + (f"  ratio {ratios}" if d else ''))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--folder', default=str(ROOT / 'cache' / 'reexport'), help='the full exports (exporter/reexport.py)')
    ap.add_argument('--out', default=str(ROOT / 'cache' / 'check_sources.json'))
    a = ap.parse_args()
    result = compare(a.folder)
    json.dump(result, open(a.out, 'w', encoding='utf-8'), indent=0)
    summary(result)
    print(f'written: {a.out}')
