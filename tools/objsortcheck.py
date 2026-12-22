"""Exercise native GAMESORT.C and OBJECTS.C with AddressSanitizer.

The probe supplies a camera and objects and records drawing calls. Production
sorting and link lookup run unchanged. No game assets or rendering backend are needed.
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
    flags = portcheck.FLAGS + ['-I', 'src/3d', '-ffunction-sections', '-fdata-sections',
                               '-fsanitize=address', '-fno-common', '-g']
    flags += ['-Wl,-dead_strip'] if sys.platform == 'darwin' else ['-Wl,--gc-sections']
    if game == 'uw1':
        flags.append('-DUW1_TEST')
    with tempfile.TemporaryDirectory(prefix='objsort-') as directory:
        exe = str(Path(directory) / 'probe')
        subprocess.run([os.environ.get('CLANG', 'clang'), *flags,
                        str(ROOT / 'tests/objsort.c'), 'src/obj/OBJECTS.C', '-o', exe], check=True)
        subprocess.run([exe], check=True, timeout=30)
    print(game + ' object sorting checks passed', flush=True)


if __name__ == '__main__':
    if sys.argv[1:] in (['uw1'], ['uw2']):
        check(sys.argv[1])
    else:
        for game in ('uw1', 'uw2'):
            subprocess.run([sys.executable, __file__, game], check=True)
