"""Compare combat, movement and inventory arithmetic with Turbo C transcripts.

Default checks need only Clang and the source tree. --dos compiles the same
production function bodies with the Borland toolchain and checks two executions
per game. Test adapters replace dice, damage delivery, graphics and sound.
"""
from pathlib import Path
import argparse
import difflib
import os
import subprocess
import sys
import tempfile
from convgrowthcheck import routines

ROOT = Path(__file__).resolve().parents[1]
SOURCES = (('combat/COMBAT.C', ('do_damage',)),
           ('motion/PHYSICS.C', ('newFPS',)),
           ('inv/INVDATA.C', ('ItemWeight', 'EncumCheck')))


def generate(game):
    parts = [routines((ROOT / game / 'src' / file).read_text(), names)
             for file, names in SOURCES]
    fixture = (ROOT / 'tests/intwidth.c').read_text()
    return fixture.replace('/* PRODUCTION_FUNCTIONS */', '\n\n'.join(parts))


def native(game, work, probe):
    # Portcheck modules have global configuration. Use a fresh child for each game.
    code = '''import sys,os,subprocess
from pathlib import Path
root,game,probe,exe=sys.argv[1:]
os.chdir(Path(root)/game)
if game=='uw1':
 sys.path.insert(0,str(Path(root)/'exhume/tools'))
 sys.argv[1:]=['--config','exhume.toml']
else:
 sys.path.insert(0,str(Path(root)/'uw2/tools'))
import portcheck
flags=portcheck.FLAGS+['-ffunction-sections','-fdata-sections','-fsanitize=address,shift','-fno-sanitize-recover=shift','-fno-common']
flags+=['-Wl,-dead_strip'] if sys.platform=='darwin' else ['-Wl,--gc-sections']
subprocess.run([os.environ.get('CLANG','clang'),*flags,probe,'-o',exe],check=True)
'''
    exe = str(work / 'native')
    subprocess.run([sys.executable, '-c', code, str(ROOT), game, str(probe), exe], check=True)
    run = subprocess.run([exe], capture_output=True, text=True, timeout=30)
    if run.returncode:
        raise RuntimeError(run.stdout + run.stderr)
    return run.stdout


def dos(game, work, probe):
    out = work / 'dos'
    args = ['node', 'tools/dosrun.mjs', str(out), '-f', str(probe) + '=WIDTH.C']
    for folder in (ROOT / game / 'src/include', ROOT / 'exhume/runtime/include'):
        for header in sorted(folder.glob('*.h')):
            args += ['-f', str(header) + '=' + header.name.upper()]
    args += ['-c', 'TCC -mm -1 -G -O -Y -d -f- -w- -IC:\\ -LC:\\ WIDTH.C > BUILD.TXT',
             '-c', 'WIDTH > OUT1.TXT', '-c', 'WIDTH > OUT2.TXT',
             '-o', 'BUILD.TXT', '-o', 'OUT1.TXT', '-o', 'OUT2.TXT',
             '-t', '120', '--retries', '1']
    run = subprocess.run(args, cwd=ROOT / 'uw2', capture_output=True, text=True, timeout=180)
    if run.returncode:
        build = out / 'BUILD.TXT'
        raise RuntimeError(run.stdout + run.stderr + (build.read_text() if build.exists() else ''))
    first = (out / 'OUT1.TXT').read_text()
    if first != (out / 'OUT2.TXT').read_text():
        raise RuntimeError(game + ' DOS runs differ')
    return first


def compare(game, expected, actual):
    if expected != actual:
        print(''.join(difflib.unified_diff(expected.splitlines(True), actual.splitlines(True),
                                         game + ' DOS', game + ' native')))
        raise SystemExit(game + ' arithmetic differs from the DOS reference')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dos', action='store_true')
    options = parser.parse_args()
    for game in ('uw1', 'uw2'):
        with tempfile.TemporaryDirectory(prefix='intwidth-') as directory:
            work = Path(directory)
            probe = work / 'WIDTH.C'
            probe.write_text(generate(game))
            expected = (ROOT / 'tests' / (game + '-intwidth.txt')).read_text()
            actual = native(game, work, probe)
            if options.dos:
                compare(game, expected, dos(game, work, probe))
            compare(game, expected, actual)
        print(game + ': 168 combat, 72 movement and 27 inventory cases match DOS.')


if __name__ == '__main__':
    main()
