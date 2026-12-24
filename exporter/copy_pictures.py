"""copy_pictures.py: the pictures of a data export without pictures (update_versions.py --reexport, export_and_render_all_units.ps1 -NoPictures) from a folder that
has them (docs/versions.md, "A change of the rules").

    python exporter/copy_pictures.py --to <new folder> [--from website/assets] [--list]

For every version of <new folder> the units whose picture belongs into its images/ folder (reduce_units.picture_units) are looked up by their fingerprint
(<version>/data/pictures.json) in --from: a picture of the same unit with the same fingerprint, in any version folder there, is copied (the format of the file,
.avif and the others, as it is); of a unit with a random model (loot boxes) the picture of the same version. What is not found is listed at the end: those pictures are rendered with export_and_render_all_units.ps1 -Out <new folder>
(only the missing ones). --list: only count, copy nothing. Nothing in --from is changed.
"""
import argparse, json, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'exporter'))
from reduce_units import RANDOM_MODEL, picture_units  # noqa: E402

FORMATS = ('.avif', '.webp', '.jpg', '.png', '.bmp')


def prints_of(folder):
    """{unit: fingerprint} of a version folder (empty without pictures.json)."""
    f = Path(folder) / 'data' / 'pictures.json'
    return json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}


def index(source):
    """{(unit, fingerprint): [picture files]} of every version folder of source that has the picture file."""
    out = {}
    for folder in sorted(p for p in Path(source).iterdir() if p.is_dir() and (p / 'data').is_dir()):
        for unit, fp in prints_of(folder).items():
            files = [folder / 'images' / f'{unit}{ext}' for ext in FORMATS if (folder / 'images' / f'{unit}{ext}').exists()]
            if files:
                out.setdefault((unit, fp), files)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--to', required=True, help='the new folder (the result of update_versions.py --reexport --out)')
    ap.add_argument('--from', dest='source', default=str(ROOT / 'website' / 'assets'), help='the folder with the pictures (default website/assets)')
    ap.add_argument('--list', action='store_true', help='only count, copy nothing')
    a = ap.parse_args()
    known, missing, copied = index(a.source), {}, 0
    for folder in sorted(p for p in Path(a.to).iterdir() if p.is_dir() and (p / 'data').is_dir()):
        prints = prints_of(folder)
        for unit in picture_units(folder):
            files = known.get((unit, prints.get(unit)))
            if not files and RANDOM_MODEL.match(unit):   # the game picks its model at random, so the fingerprint is another one every time: the picture of the same version
                files = [f for ext in FORMATS if (f := Path(a.source) / folder.name / 'images' / f'{unit}{ext}').exists()]
            if not files:
                missing.setdefault(folder.name, []).append(unit)
                continue
            for f in files:
                target = folder / 'images' / f.name
                if not target.exists():
                    if not a.list:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(f, target)
                    copied += 1
    print(f'{copied} pictures {"to copy" if a.list else "copied"}; {sum(map(len, missing.values()))} not found (to render):')
    for version, units in missing.items():
        print(f'  {version}: {len(units)}  {" ".join(units[:12])}{" ..." if len(units) > 12 else ""}')


if __name__ == '__main__':
    main()
