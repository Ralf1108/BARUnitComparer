"""export_vanilla.py: the units of the plain game (Vanilla), for the button Vanilla of the compare.

    python exporter/export_vanilla.py [--out website/assets] [--cache cache/bar.git]

Writes <out>/vanilla.json. Vanilla: what a player of Armada, Cortex or Legion can build in a game without extra options: the commanders (armcom, corcom,
legcom) and every unit that is reached from them through the build lists (the commander builds a factory, the factory a constructor, ...). Not: Scavengers, Raptors, the Epic
and other experimental units that a mod option adds to the build lists (gamedata/alldefs_post.lua), units that nothing builds (test and helper units).

The source is the clone of the game repository (git_history.py, cache/bar.git) at the commit of each game version: the `buildoptions` of the unit files
(units/**/*.lua), as they are written, without the changes of the mod options. Checked against a full export of the game (the `builds` of every unit): the same
units (test-30229).

The file: {"roots": ["armcom", "corcom", "legcom"], "versions": [["<first version>", {"add": [all units]}], ["<a later version>", {"add": [...], "remove": [...]}], ...]}
(a later version only when the list changed; only units that the website has).
"""
import argparse, collections, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'exporter'))
sys.path.insert(0, str(ROOT / 'shared'))
import git_history  # noqa: E402
from export_unitfiles import commit_of, units_per_version  # noqa: E402

ROOTS = ['armcom', 'corcom', 'legcom']
UNIT = re.compile(r'^\t([A-Za-z0-9_]+)\s*=\s*\{', re.M)   # a unit at the first level of the table a unit file returns


def unit_files(repo, commit):
    """{path: text} of the Lua files below units/ at a commit (one `git cat-file --batch` for all)."""
    entries = []
    for line in git_history.git(repo, 'ls-tree', '-r', commit, 'units').splitlines():
        meta, path = line.split('\t', 1)
        if meta.split()[1] == 'blob' and path.endswith('.lua'):
            entries.append((meta.split()[2], path))
    out = subprocess.run(['git', '-C', str(repo), 'cat-file', '--batch'], input=('\n'.join(h for h, _ in entries) + '\n').encode(), stdout=subprocess.PIPE,
                         check=True).stdout
    files, at = {}, 0
    for _, path in entries:
        end = out.index(b'\n', at)
        size = int(out[at:end].split()[2])
        files[path] = out[end + 1:end + 1 + size].decode('utf-8', 'replace')
        at = end + 1 + size + 1
    return files


def build_lists(text):
    """{unit: [the units it builds]} of one unit file: the block `buildoptions = { ... }` of each unit in it."""
    res, starts = {}, list(UNIT.finditer(text))
    for i, m in enumerate(starts):
        body = text[m.end():starts[i + 1].start() if i + 1 < len(starts) else len(text)]
        b = re.search(r'buildoptions\s*=\s*\{(.*?)\n\t\t\}', body, re.S)
        res[m.group(1).lower()] = [n.lower() for n in re.findall(r'"([A-Za-z0-9_]+)"', b.group(1))] if b else []
    return res


def vanilla(repo, commit):
    """The units reached from the commanders through the build lists."""
    builds = {}
    for text in unit_files(repo, commit).values():
        builds.update(build_lists(text))
    seen, todo = set(), collections.deque(ROOTS)
    while todo:
        u = todo.popleft()
        if u not in seen:
            seen.add(u)
            todo.extend(builds.get(u, []))
    return seen


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--out', default=str(ROOT / 'website' / 'assets'), help='the folder with versions.json (default website/assets/)')
    ap.add_argument('--cache', default=str(git_history.CLONE), help='the clone of the game repository (default cache/bar.git)')
    a = ap.parse_args()
    out = Path(a.out)
    versions = json.loads((out / 'versions.json').read_text(encoding='utf-8'))['versions']
    repo = git_history.ensure_clone(a.cache)
    have = units_per_version(out, versions)
    steps, before = [], set()
    for v in versions:
        now = vanilla(repo, commit_of(v['version'])) & have[v['version']]
        if not steps:
            steps.append([v['dir'], {'add': sorted(now)}])
        elif now != before:
            steps.append([v['dir'], {k: sorted(s) for k, s in (('add', now - before), ('remove', before - now)) if s}])
        before = now
    (out / 'vanilla.json').write_text(json.dumps({'roots': ROOTS, 'versions': steps}, separators=(',', ':')) + '\n', encoding='utf-8')
    print(f'vanilla.json: {len(before)} units in the newest version, {len(steps) - 1} later change(s)')


if __name__ == '__main__':
    main()
