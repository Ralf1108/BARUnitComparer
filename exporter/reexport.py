"""reexport.py: the data of the website made again, for a change of the rules (exporter/unit_rules.py: a new field, a correction) (docs/versions.md, "A change
of the rules"). Six steps, each started on its own, each can be started again; website/assets is changed only by `apply`.

    python exporter/reexport.py export   [--folder cache/reexport]   every game version of the year again from the base, data only (the game: about 4 hours)
    python exporter/reexport.py reduce   [--folder cache/reexport]   the data again from the full exports kept by `export` (the game is not started, but it and the versions must be installed: about 10 minutes)
    python exporter/reexport.py squeeze  [--folder cache/reexport]   only the data files compressed again (after a stopped run)
    python exporter/reexport.py pictures [--folder cache/reexport]   the pictures from website/assets by their fingerprint; the missing ones rendered
    python exporter/reexport.py compare  [--folder cache/reexport]   what is different from website/assets: versions, changed units, values
    python exporter/reexport.py apply    [--folder cache/reexport]   the data and pictures into website/assets (after compare)

export: update_versions.py --reexport --all-versions --keep-exports --out FOLDER (every version with a change in the files, the full export of each one kept,
about 24 MB each, 5.4 GB); stopped or failed, the same command goes on where it stopped.
The data files are written with gzip -9 during the run and compressed with Zopfli once at the end (about 1 to 2 minutes for history.json.gz); `reexport.py
squeeze` does only that (after a stopped run).
reduce: after a change of unit_rules.py that needs no other value from the game: every version made again from its kept full export, in order (in one pass, with the control export of an engine change from <folder>-control; a missing one is made first, with the game); needs `export` done once.
The control exports of a re-export are its own (<folder>-control), never those of cache/control: an older exporter may have made them (in December 2026 that made
about 560 units of three engine changes look changed).
apply: copies the data files of every version (the base file, the diff files, pictures.json, icons), the pictures, versions.json and history.json.gz into
website/assets; a version folder of website/assets that the new data no longer has is only named (not removed). The lists (counterparts, counters, unitfiles,
vanilla) stay. Then: the tests, the screenshots, a look at Changes, commit.
"""
import argparse, gzip, json, os, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'shared'))
sys.path.insert(0, str(ROOT / 'exporter'))
import bar_common  # noqa: E402
from reduce_units import engine_values, natural, picture_units  # noqa: E402

ASSETS = ROOT / 'website' / 'assets'
PY = sys.executable


def versions(folder):
    """The version folders of a data folder, oldest first (only those with data/)."""
    return sorted((p for p in Path(folder).iterdir() if p.is_dir() and (p / 'data').is_dir()), key=lambda p: natural(p.name))


def listing(folder):
    f = Path(folder) / 'versions.json'
    return json.loads(f.read_text(encoding='utf-8')) if f.exists() else {'versions': []}


def read_gz(path):
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        return json.load(f)


def control_dir(folder):
    """The control exports of this re-export (an engine change: the version before, exported again with the new engine), beside the folder: never those of an
    earlier run (cache/control), which an older exporter may have made."""
    return Path(folder).with_name(Path(folder).name + '-control')


def engines(folder):
    """{version folder: (engine, the game version just before it in the chain of the year)} of every version of the folder (update_versions: the standard engine
    of the day of its commit)."""
    import git_history, make_engine_table, update_versions as uv
    repo = git_history.ensure_clone(ROOT / 'cache' / 'bar.git')
    dates = git_history.commit_dates(repo)
    chain = uv.year_versions(dates)
    table = json.loads((ROOT / 'exporter' / 'engines.json').read_text(encoding='utf-8'))
    broken = json.loads((ROOT / 'exporter' / 'broken_versions.json').read_text(encoding='utf-8'))
    names = [v for _, v, _ in chain]
    short = {bar_common.version_name(v): (v, c) for _, v, c in chain}
    out = {}
    for p in versions(folder):
        v, c = short[p.name]
        out[p.name] = (uv.engine_for(dates[c], table), uv.before_in_chain(names, v, broken))
    return out


def controls(folder):
    """The control export of every engine change of the folder that has none yet (the game: about a minute each)."""
    import update_versions as uv
    eng, todo = engines(folder), []
    names = list(eng)
    for i, n in enumerate(names[1:], 1):
        if eng[n][0] != eng[names[i - 1]][0]:
            todo.append(n)
    data = bar_common.find_data_dir('')
    prd = uv.pr_downloader(data, '')
    for n in todo:
        engine, prev = eng[n]
        short = bar_common.version_name(prev)
        control = control_dir(folder) / short / 'data' / f'units-{short}.json'
        if control.exists():
            print(f'{n}: control export of {prev} with {engine} there already')
            continue
        print(f'{n}: the engine changes to {engine}: {prev} is exported again with it', flush=True)
        uv.download(prd, data, 'Beyond All Reason ' + prev)
        e = uv.ensure_engine(prd, ROOT / 'cache', engine)
        if uv.run_script([ROOT / 'exporter' / 'export_units.ps1', '-Out', control_dir(folder), '-Game', 'Beyond All Reason ' + prev, '-Data', data, '-Engine', e]) != 0                 or not control.exists():
            sys.exit(f'ERROR: the control export of {prev} failed.')
    return 0


def export(folder, extra):
    """The export with gzip -9 for the data files (BARUNIT_QUICK_GZIP: Zopfli of the growing history.json.gz after every one of the 230 versions took longer than
    the game), then every data file once with Zopfli (squeeze)."""
    code = subprocess.run([PY, ROOT / 'exporter' / 'update_versions.py', '--reexport', '--all-versions', '--keep-exports', '--out', folder,
                           '--control-dir', control_dir(folder), *extra],
                          env={**os.environ, 'BARUNIT_QUICK_GZIP': '1'}).returncode
    return code or squeeze(folder)


def squeeze(folder):
    """Every .gz file of the folder compressed again at the maximum (reduce_units.compress, Zopfli): the same content, smaller."""
    from reduce_units import compress, write_whole
    os.environ.pop('BARUNIT_QUICK_GZIP', None)
    files = sorted(Path(folder).glob('*.gz')) + sorted(Path(folder).glob('*/data/*.gz'))
    for i, f in enumerate(files):
        with gzip.open(f, 'rb') as g:
            data = g.read()
        write_whole(f, compress(data))   # after the file is closed (Windows does not replace an open file)
        print(f'squeezed {i + 1}/{len(files)}: {f.relative_to(folder)}', flush=True)
    return 0


def reduce(folder):
    folders = versions(folder)
    missing = [p.name for p in folders if not list((p / 'data').glob('units-*.json'))]
    if not folders or missing:
        sys.exit(f'ERROR: {folder} has no full export of {", ".join(missing[:5]) or "any version"}: run `reexport.py export` first.')
    for f in [Path(folder) / 'versions.json', Path(folder) / 'history.json.gz']:
        f.unlink(missing_ok=True)
    for p in folders:   # the results of the last run (the full exports stay)
        for f in list((p / 'data').glob('*.gz')) + [p / 'data' / 'pictures.json']:
            f.unlink(missing_ok=True)
    controls(folder)   # the control exports of the engine changes (made by `export`; missing ones are made now, with the game)
    os.environ['BARUNIT_QUICK_GZIP'] = '1'   # squeeze takes it out again
    make_chain(folder, folders, engines(folder))
    return squeeze(folder)


def make_chain(folder, folders, eng):
    """Every version of `folders` (oldest first) from its full export in one pass, about 2 seconds each: the base, then each one against the one before it (the
    functions of reduce_units.py; one call of the script per version would read the whole chain again every time)."""
    import reduce_units as ru
    full = lambda p: next((p / 'data').glob('units-*.json'))
    print(f'[1/{len(folders)}] {folders[0].name}', flush=True)
    ru.write_base(full(folders[0]), folders[0], '', eng[folders[0].name][0])
    chain = ru.Chain(folders[0])
    for i, p in enumerate(folders[1:], 1):
        engine, prev = eng[p.name]
        control = None
        if engine != eng[folders[i - 1].name][0]:   # an engine change: compared against the version before exported with the new engine
            short = bar_common.version_name(prev)
            control = control_dir(folder) / short / 'data' / f'units-{short}.json'
        print(f'[{i + 1}/{len(folders)}] {p.name}', flush=True)
        diff = ru.write_diff(full(p), p, chain, '', engine, control)
        if diff:
            chain.apply(p, diff)
    ru.write_versions(Path(folder), folders[-1].name)


def pictures(folder):
    if subprocess.run([PY, ROOT / 'exporter' / 'copy_pictures.py', '--to', folder]).returncode != 0:
        return 1
    known = {(p.name, f.stem) for p in versions(folder) for f in (p / 'images').glob('*.*')}
    todo = [p for p in versions(folder) if any((p.name, u) not in known for u in picture_units(p))]
    for p in todo:   # only the missing ones are rendered (the full export and the data are there: steps 1 and 2 are skipped)
        version = p.name   # the folder name is the version name (bar_common.version_name)
        print(f'rendering the missing pictures of {version}', flush=True)
        code = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ROOT / 'export_and_render_all_units.ps1',
                               '-Game', f'Beyond All Reason {version}', '-Yes', '-Faction', 'all', '-Format', 'avif', '-Out', folder]).returncode
        if code != 0:
            sys.exit(f'ERROR: rendering the pictures of {version} failed.')
    return 0


def units_of(folder):
    """{version: {unit: values}} of a data folder: the base and every version after it with the changes up to it."""
    out, state = {}, {}
    for v in listing(folder)['versions']:
        d = read_gz(Path(folder) / v['dir'] / 'data' / v['file'])
        if v.get('base'):
            state = dict(d['units'])
        else:
            engine_values(state, d)
            for n in d.get('removed', []):
                state.pop(n, None)
            state.update(d['units'])
        out[v['dir']] = dict(state)
    return out


def compare(folder):
    old, new = listing(ASSETS), listing(folder)
    o, n = {v['dir']: v for v in old['versions']}, {v['dir']: v for v in new['versions']}
    print(f'versions shown: {len(o)} before, {len(n)} now; new: {len(set(n) - set(o))}, no longer shown: {len(set(o) - set(n))}')
    for d in sorted(set(n) - set(o), key=natural):
        print(f'  new: {d} ({n[d].get("changed", 0)} changed)')
    for d in sorted(set(o) - set(n), key=natural):
        print(f'  no longer shown: {d}')
    for d in sorted(set(o) & set(n), key=natural):
        if o[d].get('changed') != n[d].get('changed'):
            print(f'  {d}: {o[d].get("changed")} changed before, {n[d].get("changed")} now')
    a, b = units_of(ASSETS), units_of(folder)   # the values both have, in the versions both show: only a new rule may make them differ
    diffs = {}
    for d in sorted(set(a) & set(b), key=natural):
        for unit in set(a[d]) | set(b[d]):
            x, y = a[d].get(unit), b[d].get(unit)
            if x is None or y is None:
                diffs.setdefault('(unit there only on one side)', []).append(f'{d} {unit}')
                continue
            for k in set(x) & set(y):
                if k not in ('weaponList', 'ownPicture', 'ownIcon', 'pictureParts') and x[k] != y[k]:
                    diffs.setdefault(k, []).append(f'{d} {unit}: {x[k]} -> {y[k]}')
    print('values that differ (the same version, the same unit):' if diffs else 'no value that both have differs')
    for k, items in sorted(diffs.items(), key=lambda kv: -len(kv[1])):
        print(f'  {k}: {len(items)}, e.g. {items[0]}')
    return 0


def apply(folder):
    new = listing(folder)
    if not new['versions']:
        sys.exit(f'ERROR: {folder}/versions.json lists no version.')
    shown = {v['dir'] for v in new['versions']}
    for p in versions(folder):
        if p.name not in shown:
            continue
        target = ASSETS / p.name
        for f in list((p / 'data').glob('*.gz')) + [p / 'data' / 'pictures.json']:
            if f.exists():
                (target / 'data').mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, target / 'data' / f.name)
        for old in [*(target / 'data').glob('units-*.gz'), *(target / 'data').glob('pictures.json')]:   # a file the new data does not have any more: gone
            if not (p / 'data' / old.name).exists():
                old.unlink()
        for f in (p / 'images').rglob('*'):
            if f.is_file():
                (target / 'images' / f.relative_to(p / 'images')).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, target / 'images' / f.relative_to(p / 'images'))
    for name in ('versions.json', 'history.json.gz'):
        shutil.copy2(Path(folder) / name, ASSETS / name)
    gone = sorted({p.name for p in versions(ASSETS)} - shown, key=natural)
    print(f'{len(shown)} versions copied into {ASSETS}' + (f'; no longer in the data (folders left as they are): {", ".join(gone)}' if gone else ''))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('step', choices=('export', 'reduce', 'squeeze', 'pictures', 'compare', 'apply'))
    ap.add_argument('--folder', default=str(ROOT / 'cache' / 'reexport'), help='the new data (default cache/reexport)')
    a, extra = ap.parse_known_args()
    folder = Path(a.folder)
    if folder.resolve() == ASSETS.resolve():
        sys.exit('ERROR: the folder must not be website/assets.')
    sys.exit({'export': lambda: export(folder, extra), 'reduce': lambda: reduce(folder), 'pictures': lambda: pictures(folder),
              'compare': lambda: compare(folder), 'apply': lambda: apply(folder), 'squeeze': lambda: squeeze(folder)}[a.step]())


if __name__ == '__main__':
    main()
