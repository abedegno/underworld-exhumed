"""Check that find_good_x_and_y reads nothing outside its visited table at the edges of its box.

The search for room near a square (each game's event/WORLDEV.C) keeps a table of the squares
it has tried, one word a column of its 10 by 10 box. A square one step outside the box is
always refused, but the original looks it up in the table first: visited[-1] to the west,
visited[10] to the east, a shift by -1 to the south. The result is the same either way, so
this builds each game's WORLDEV.C with UBSan's array bounds and shift checks (the ports'
UBSan build has only the null check) and runs tests/searchbox.c's cases on made-up maps.
They step out of every side of the box, and compare each square tried with a second search.

    python3 tools/searchboxcheck.py [uw1|uw2]

Needs Clang ($CLANG, else clang) and the source tree: no game data, no DOS. Each game's
tools/searchcheck.py runs it for its own game in make test. Exit status 0 when every case passes.
"""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def check(game):
    os.chdir(ROOT / game)
    if game == 'uw1':
        sys.path.insert(0, str(ROOT / 'exhume/tools'))
        sys.argv[1:] = ['--config', 'exhume.toml']
    else:
        sys.path.insert(0, str(ROOT / 'uw2/tools'))
    import portcheck
    clang = os.environ.get('CLANG', 'clang')
    flags = portcheck.FLAGS + portcheck.layout_flags(clang) + [
        '-w', '-g', '-I', 'src/event', '-ffunction-sections', '-fdata-sections', '-fno-common',
        '-fsanitize=array-bounds,shift', '-fno-sanitize-recover=array-bounds,shift']
    flags += ['-Wl,-dead_strip'] if sys.platform == 'darwin' else ['-Wl,--gc-sections']
    bad = 0
    with tempfile.TemporaryDirectory(prefix='searchbox-') as directory:
        exe = str(Path(directory) / 'probe')
        subprocess.run([clang, *flags, str(ROOT / 'tests/searchbox.c'), '-o', exe], check=True)

        def run(case):
            return subprocess.run([exe, case], capture_output=True, text=True, timeout=30)

        for case, message in (('check-bounds', 'index -1 out of bounds'),
                              ('check-shift', 'shift exponent -1 is negative')):
            result = run(case)
            if not result.returncode or message not in result.stderr:
                raise SystemExit(f'{game}: this build does not report "{message}", so it can check nothing')
        cases = run('list').stdout.split()
        for case in cases:
            result = run(case)
            ok = result.returncode == 0 and 'runtime error' not in result.stderr
            bad += not ok
            said = result.stdout if ok else result.stderr
            line = (said.strip().splitlines() or [f'status {result.returncode}'])[0]
            print(f'{"ok   " if ok else "FAIL "} {game} {case:6s} {line}', flush=True)
    print(f'searchboxcheck: {game}: {len(cases) - bad} of {len(cases)} cases pass', flush=True)
    return 1 if bad or not cases else 0


if __name__ == '__main__':
    if sys.argv[1:] in (['uw1'], ['uw2']):
        sys.exit(check(sys.argv[1]))
    if sys.argv[1:]:
        sys.exit('usage: tools/searchboxcheck.py [uw1|uw2]')
    sys.exit(max(subprocess.run([sys.executable, __file__, game]).returncode for game in ('uw1', 'uw2')))
