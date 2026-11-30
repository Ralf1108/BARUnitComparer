"""check_new_versions.py: is there a new game version that changed unit values and is not on the website yet? For the daily check of GitHub Actions
(.github/workflows/check-versions.yml), which tells the owner of the repository with an issue (GitHub sends it by email).

    python exporter/check_new_versions.py [--github]

The same plan as `update_versions.py --list`: the versions of the BAR server since the start of the chain, after `checkedUpTo` of website/assets/versions.json,
with the Git prefilter (only a version whose unit files changed counts). Needs no game: the version list of the server and the clone of the game repository
without file contents (cache/bar.git, about 35 MB).

--github (in the workflow, with the GitHub CLI `gh` and GH_TOKEN): new versions: an issue with the label "new game version" is opened, or the open one gets a
comment with the versions that are new since; nothing new any more (the data was brought up to date): the open issue is closed.
Without --github: only the list.
"""
import argparse, json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'exporter'))
import git_history, update_versions  # noqa: E402

LABEL = 'new game version'
VERSION = re.compile(r'test-\d+-[0-9a-f]+')


def new_versions(out):
    """[(version, date)] of the versions to export (oldest first), and the version the website is checked up to."""
    repo = git_history.ensure_clone(git_history.CLONE)
    dates = git_history.commit_dates(repo)
    chain = update_versions.year_versions(dates)
    done = update_versions.newest_done(out)
    steps = update_versions.plan(chain, done, repo, True)
    return [(v, dates[c]) for _, v, c, kind in steps if kind != 'none'], f'test-{done}' if done else 'nothing'


def gh(*args):
    r = subprocess.run(['gh', *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        sys.exit(f'ERROR: gh {" ".join(args[:2])} failed: {r.stderr.strip()}')
    return r.stdout


def body(found, checked):
    owner = os.environ.get('GITHUB_REPOSITORY_OWNER', '')
    lines = '\n'.join(f'- `{v}` ({d})' for v, d in found)
    return (f'{"@" + owner + " " if owner else ""}The BAR server has game versions that changed unit files and are not on the website yet '
            f'(the website is checked up to `{checked}`):\n\n{lines}\n\n'
            'To bring the website up to date: run `update game versions.bat` (BAR installed), then commit and push `website/assets`. '
            'This issue is closed by the next daily check after that.\n\n'
            '_Opened by the workflow "Check for new game versions" (exporter/check_new_versions.py)._')


def report(found, checked):
    """The issue: opened, updated with a comment, or closed."""
    open_ = json.loads(gh('issue', 'list', '--label', LABEL, '--state', 'open', '--json', 'number,body', '--limit', '1'))
    if not found:
        if open_:
            gh('issue', 'close', str(open_[0]['number']), '--comment', f'All game versions are on the website now (checked up to `{checked}`).')
            print(f'closed issue #{open_[0]["number"]}')
        return
    if not open_:
        gh('label', 'create', LABEL, '--color', 'f0b95a', '--description', 'A new game version changed unit values', '--force')
        title = f'New game version{"s" if len(found) > 1 else ""}: {", ".join(v for v, _ in found[-3:])}{" ..." if len(found) > 3 else ""}'
        print(gh('issue', 'create', '--title', title, '--label', LABEL, '--body', body(found, checked)).strip())
        return
    number, known = open_[0]['number'], set(VERSION.findall(open_[0]['body'] or ''))
    fresh = [(v, d) for v, d in found if v not in known]
    if fresh:   # a comment, so that GitHub sends an email again; the text of the issue lists all of them
        gh('issue', 'edit', str(number), '--body', body(found, checked))
        gh('issue', 'comment', str(number), '--body', 'More new game versions:\n\n' + '\n'.join(f'- `{v}` ({d})' for v, d in fresh))
        print(f'issue #{number}: {len(fresh)} more')
    else:
        print(f'issue #{number}: nothing new since')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--github', action='store_true', help='open, update or close the issue (GitHub CLI)')
    ap.add_argument('--out', default=str(ROOT / 'website' / 'assets'), help='the folder with versions.json (default website/assets/)')
    a = ap.parse_args()
    found, checked = new_versions(Path(a.out))
    print(f'checked up to {checked}; new versions with changed unit files: {len(found)}')
    for v, d in found:
        print(f'  {v}  {d}')
    if a.github:
        report(found, checked)


if __name__ == '__main__':
    main()
