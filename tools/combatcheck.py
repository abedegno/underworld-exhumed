"""Exercise low-word combat scaling through full DOS/native game replays.

Requires the normal port dependencies, game data, Borland toolchain and a previous
byte-exact build (make check). Copies sources and LINK snapshots to a disposable
workspace. Only that copy forces the rolled damage to 160 and power to 255 on
player-to-creature hits. This is a controlled integration test, not a recording
of a naturally occurring overflow. No game assets or saved games are committed.
"""
from pathlib import Path
import argparse
import contextlib
import importlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(args, cwd, log):
    with log.open('w') as output:
        result = subprocess.run([str(a) for a in args], cwd=cwd, stdout=output,
                                stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f'{args[0]} failed, see {log}')


def instrument(source):
    marker = '    /* DOS keeps the low word of IMUL before the signed shift. */'
    delivery = '    result = damage_item(def, Obj_IntTMem(fromwho), targx, targy, ddone, type);'
    assert source.count(marker) == source.count(delivery) == 1
    source = '#include <stdio.h>\n' + source
    source = source.replace(marker, '''    /* Test fixture, never included in a shipped build. */
    if (fromwho == 1 && OBJ_MAJOR(def) == MAJOR_CREATURE) {
        damage = 160;
        power = 255;
    }
''' + marker)
    before = '''    if (fromwho == 1 && OBJ_MAJOR(def) == MAJOR_CREATURE) {
        FILE *probe = fopen("COMBAT.TXT", "ab");
        if (probe) {
            fprintf(probe, "hit target=%d roll=%d power=%u damage=%d hp=%u level=%d\\n",
                    hitobj, damage, power, ddone, def->hp, level);
            fclose(probe);
        }
    }
'''
    after = '''
    if (fromwho == 1 && OBJ_MAJOR(def) == MAJOR_CREATURE) {
        FILE *probe = fopen("COMBAT.TXT", "ab");
        if (probe) {
            fprintf(probe, "after hp=%u result=%d\\n", def->hp, result);
            fclose(probe);
        }
    }'''
    return source.replace(delivery, before + delivery + after)


def prepare(work, game):
    tree = work / 'tree'
    tree.mkdir()
    files = subprocess.check_output(['git', 'ls-files', '--cached', '--others',
                                     '--exclude-standard', '-z'], cwd=ROOT).split(b'\0')
    for raw in files:
        if not raw:
            continue
        relative = os.fsdecode(raw)
        original = ROOT / relative
        if original.is_file():
            target = tree / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(original, target)
    (tree / 'exhume').symlink_to(ROOT / 'exhume', target_is_directory=True)
    # Tool and library caches are reusable; the sources and LINK tree are private.
    for relative in ('uw2/TC', 'uw2/TASM', 'uw2/.venv', 'uw2/node_modules',
                     'uw2/tools/emu2', 'uw2/tools/libs', 'uw2/tools/nuked-opl3',
                     'uw1/tools/libs', 'uw1/tools/nuked-opl3'):
        original = ROOT / relative
        target = tree / relative
        if original.exists() and not target.exists():
            target.symlink_to(original, target_is_directory=True)
    link = ROOT / game / 'build/LINK'
    if not link.is_dir():
        raise RuntimeError(f'Run make -C {game} check first (missing {link}).')
    shutil.copytree(link, tree / game / 'build/LINK')
    combat = tree / game / 'src/combat/COMBAT.C'
    combat.write_text(instrument(combat.read_text()))
    if game == 'uw2':
        runner = tree / 'uw2/tools/replaydos.mjs'
        source = runner.read_text()
        assert source.count('const OUTFILES = [') == 1
        runner.write_text(source.replace('const OUTFILES = [', 'const OUTFILES = ["COMBAT.TXT", '))
    return tree


def trace(path, fixed=True):
    lines = path.read_text().splitlines()
    assert lines and len(lines) % 2 == 0, f'No complete hits in {path}'
    changed = False
    for before, after in zip(lines[::2], lines[1::2]):
        hit = re.fullmatch(r'hit target=(\d+) roll=160 power=255 damage=(-?\d+) hp=(\d+) level=(\d+)', before)
        end = re.fullmatch(r'after hp=(\d+) result=(\d+)', after)
        assert hit and end, f'Unexpected trace in {path}: {before} / {after}'
        damage, hp, level = map(int, hit.groups()[1:])
        remaining, result = map(int, end.groups())
        if fixed:
            assert damage == level == result == 0 and hp > 0 and remaining == hp, (before, after)
        changed |= remaining < hp
    if not fixed:
        assert changed, f'Old multiplication did not reduce target health in {path}'
    return lines


def child(tree, work, game, backend, negative):
    os.chdir(tree / game)
    if game == 'uw1':
        sys.path.insert(0, str(tree / 'exhume/tools'))
        sys.argv[1:] = ['--config', 'exhume.toml']
    else:
        os.environ['UW2DECOMP'] = str(tree / 'uw2')
        sys.path.insert(0, str(tree / 'uw2/tools'))
        sys.argv[1:] = []
    R = importlib.import_module('replay')
    if game == 'uw1':
        R.RC.out_files.append('COMBAT.TXT')
    build = ['make', '-C', str(tree / game), 'port']
    run(build, tree, work / 'build-native.log')
    config = ['--config', str(tree / 'uw1/exhume.toml')] if game == 'uw1' else []
    replay = tree / ('exhume/tools/replay.py' if game == 'uw1' else 'uw2/tools/replay.py')
    run([sys.executable, replay, *config, 'build'], tree / game, work / 'build-dos.log')
    case = tree / game / 'tests/replay/integration/combat'
    setup = (tree / 'uw1/tests/replay/setup/headless' if game == 'uw1' else case / 'setup')
    assert R.run_port(str(setup / 'session.rec'), str(work / 'setup')) == 0
    stage = work / 'stage'
    shutil.copytree(work / 'setup/SAVE1', stage / 'SAVE1')
    recording = str(case / 'session.rec')
    assert R.run_port(recording, str(work / 'native'), stage=str(stage)) == 0
    dos = work / 'dos'
    assert R.run_dos(str(dos), recording, stage=str(stage),
                     exe=str(tree / game / 'build/replay' / ('UW.EXE' if game == 'uw1' else 'UW2.EXE')),
                     timeout=180, backend=backend) == 0
    assert R.compare(str(dos / 'STATE.OUT'), str(work / 'native/STATE.OUT'), quiet=True) == 0
    native_trace = trace(work / 'native/home/COMBAT.TXT')
    assert native_trace == trace(dos / 'COMBAT.TXT'), 'DOS/native hit traces differ'
    print(f'{game}: {len(native_trace) // 2} controlled hits; DOS/native checkpoints and health agree.')
    if negative:
        combat = tree / game / 'src/combat/COMBAT.C'
        source = combat.read_text()
        assert source.count('(int16)(damage * power) >> 7') == 1
        combat.write_text(source.replace('(int16)(damage * power) >> 7', '(damage * power) >> 7'))
        run(build, tree, work / 'build-old.log')
        assert R.run_port(recording, str(work / 'old'), stage=str(stage)) == 0
        trace(work / 'old/home/COMBAT.TXT', fixed=False)
        with (work / 'old-compare.log').open('w') as log, contextlib.redirect_stdout(log):
            differs = R.compare(str(dos / 'STATE.OUT'), str(work / 'old/STATE.OUT'), quiet=True)
        assert differs, 'The old multiplication unexpectedly matched DOS'
        print(f'{game}: reverting the multiplication changes target health and fails the replay comparison.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game', choices=('uw1', 'uw2'), required=True)
    parser.add_argument('--work', type=Path, help='New output directory; retains local game-derived evidence.')
    parser.add_argument('--backend', choices=('dosbox-x', 'jsdos'), default='dosbox-x')
    parser.add_argument('--negative', action='store_true', help='Also prove the old multiplication fails.')
    parser.add_argument('--child', type=Path, help=argparse.SUPPRESS)
    options = parser.parse_args()
    if options.child:
        child(options.child, options.work, options.game, options.backend, options.negative)
        return
    work = options.work or Path(tempfile.mkdtemp(prefix='combatcheck-'))
    if options.work:
        work.mkdir(parents=True, exist_ok=False)
    work = work.resolve()
    # Use real toolchain paths: the DOS staging tool must copy their contents.
    os.environ.setdefault('EXHUME_TC', os.environ.get('UW2DECOMP_TC', str(ROOT / 'uw2/TC')))
    os.environ.setdefault('EXHUME_TASM', os.environ.get('UW2DECOMP_TASM', str(ROOT / 'uw2/TASM')))
    os.environ.setdefault('UW2DECOMP_TC', os.environ['EXHUME_TC'])
    os.environ.setdefault('UW2DECOMP_TASM', os.environ['EXHUME_TASM'])
    os.environ.setdefault('UW2_DOS', 'emu2')
    for key in ('EXHUME_PORT', 'EXHUME_CHEAT_PORT'):
        os.environ.pop(key, None)
    tree = prepare(work, options.game)
    args = [sys.executable, __file__, '--child', str(tree), '--work', str(work),
            '--game', options.game, '--backend', options.backend]
    if options.negative:
        args.append('--negative')
    result = subprocess.run(args)
    if result.returncode or options.work:
        print(f'Local evidence retained in {work}')
    else:
        shutil.rmtree(work)
    raise SystemExit(result.returncode)


if __name__ == '__main__':
    main()
