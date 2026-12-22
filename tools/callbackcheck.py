"""Compare the native game C callback casts with the reviewed inventory.

Run from the repository root with Python 3.12 and Clang 18 or newer.
Each game imports its own portcheck module in a separate process.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / 'tools' / 'callback-casts.tsv'
WARNING = '-Wcast-function-type-strict'


def scan(game):
    os.chdir(ROOT / game)
    if game == 'uw1':
        sys.path.insert(0, str(ROOT / 'exhume/tools'))
        sys.argv[1:] = ['--config', 'exhume.toml']
        import portcheck
        files = portcheck.portcfg.game_sources(portcheck.CFG)
    else:
        sys.path.insert(0, str(ROOT / 'uw2/tools'))
        import portcheck
        import sources
        files = [p for p in sources.all_sources()
                 if p.upper().endswith('.C') and not portcheck.dos_only(p)]
        files += sources.replay_sources()

    flags = portcheck.FLAGS + ['-fsyntax-only', '-Werror=unknown-warning-option',
                               '-Werror=incompatible-function-pointer-types', WARNING]

    def check(path):
        run = subprocess.run([os.environ.get('CLANG', 'clang'), *flags, path],
                             capture_output=True, text=True)
        if run.returncode:
            sys.exit(run.stderr)
        result = []
        for line in run.stderr.splitlines():
            if WARNING not in line:
                continue
            # Ignore line numbers and expanded typedefs, which vary across platforms.
            line = re.sub(r" \(aka '[^']+'\)", '', line)
            match = re.fullmatch(r"(.+?):\d+:\d+: warning: cast from '(.+)' to '(.+)' converts .*", line)
            if not match:
                sys.exit('Unrecognised Clang diagnostic: ' + line)
            source, before, after = match.groups()
            name = Path(source).resolve().relative_to(ROOT).as_posix()
            result.append((name, before, after))
        return result

    if not files:
        sys.exit('No game sources found for ' + game)
    with ThreadPoolExecutor(max_workers=6) as pool:
        counts = Counter(key for group in pool.map(check, files) for key in group)
    for key, count in sorted(counts.items()):
        print(*key, count, sep='\t')


def main():
    rows = []
    for game in ('uw1', 'uw2'):
        run = subprocess.run([sys.executable, __file__, game], stdout=subprocess.PIPE, text=True)
        if run.returncode:
            return run.returncode
        rows.extend(run.stdout.splitlines())
    if sys.argv[1:] == ['--list']:
        print(*rows, sep='\n')
        return 0
    expected = BASELINE.read_text().splitlines()
    if rows != expected:
        import difflib
        print(*difflib.unified_diff(expected, rows, 'reviewed', 'current', lineterm=''), sep='\n')
        print('Review each changed callback signature. Remove resolved entries from the inventory.')
        return 1
    print('Both games match the reviewed callback cast inventory.')
    return 0


if __name__ == '__main__':
    if sys.argv[1:] in (['uw1'], ['uw2']):
        scan(sys.argv[1])
    else:
        sys.exit(main())
