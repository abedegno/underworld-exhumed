"""Check conversation allocation and failed text conversion without game assets.

Run from the repository root. Each child imports that game's native compiler flags.
The C probe includes BABL.C so it can initialise its private heap. Unused functions
are discarded by the linker, leaving no dependency on the interpreter or runtime.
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
    flags = portcheck.FLAGS + ['-I', 'src/conv', '-ffunction-sections', '-fdata-sections']
    flags += ['-Wl,-dead_strip'] if sys.platform == 'darwin' else ['-Wl,--gc-sections']
    if game == 'uw1':
        flags.append('-DUW1_TEST')
    with tempfile.TemporaryDirectory(prefix='convheap-') as directory:
        exe = str(Path(directory) / 'probe')
        subprocess.run([os.environ.get('CLANG', 'clang'), *flags,
                        str(ROOT / 'tests/convheap.c'), '-o', exe], check=True)
        subprocess.run([exe], check=True)
        subprocess.run([os.environ.get('CLANG', 'clang'), *flags,
                        str(ROOT / 'tests/convstring-oom.c'), '-o', exe], check=True)
        outcome = subprocess.run([exe])
        if outcome.returncode != 4:
            raise SystemExit(f'{game} exhausted conversion exited {outcome.returncode}, expected error 4')
    print(game + ' conversation heap checks passed', flush=True)


if __name__ == '__main__':
    if sys.argv[1:] in (['uw1'], ['uw2']):
        check(sys.argv[1])
    else:
        for game in ('uw1', 'uw2'):
            subprocess.run([sys.executable, __file__, game], check=True)
