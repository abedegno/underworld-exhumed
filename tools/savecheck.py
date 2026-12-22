"""Exchange saves between DOS and the native port twice, using fresh game processes."""
import argparse
import importlib
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def files(folder):
    return {p.name.upper(): p.read_bytes() for p in folder.iterdir() if p.is_file()}


def check(game, work, backend):
    os.chdir(ROOT / game)
    if game == 'uw1':
        sys.path.insert(0, str(ROOT / 'exhume/tools'))
        sys.argv[1:] = ['--config', 'exhume.toml']
    else:
        sys.path.insert(0, str(ROOT / 'uw2/tools'))
        sys.argv[1:] = []
    replay = importlib.import_module('replay')
    # UW1 already filters save slots. Keep existing UW2 saves out of both
    # runners when the local game data includes a player's own slots.
    if game == 'uw2':
        data = Path(replay.DATA).resolve()
        slots = {p.name for p in data.iterdir() if p.name.upper() in
                 ('SAVE1', 'SAVE2', 'SAVE3', 'SAVE4')}
        if slots:
            clean = work / 'data'
            shutil.copytree(data, clean, ignore=lambda folder, names:
                            slots if Path(folder) == data else set())
            os.environ['UW2_DIR'] = replay.DATA = str(clean)
    exe = replay.build()
    sessions = Path('tests/replay')
    required = {'DESC', 'PLAYER.DAT', 'LEV.ARK', 'BGLOBALS.DAT'}
    if game == 'uw2':
        required.add('SCD.ARK')

    poses = {}
    previous = {}
    expected = {}
    for name in ('items', 'resave', 'reload'):
        rec = sessions / ('items.rec' if name == 'items' else 'integration/save/' + name + '.rec')
        runs = {side: work / name / side for side in ('dos', 'port')}
        for side, out in runs.items():
            stage = None
            if previous:
                other = previous['port' if side == 'dos' else 'dos']
                stage = work / name / ('stage-' + side)
                for slot in expected:
                    shutil.copytree(other / slot, stage / slot)
                stage = str(stage)
            if side == 'dos':
                status = replay.run_dos(str(out), str(rec), stage=stage, exe=exe,
                                        backend=backend)
            else:
                status = replay.run_port(str(rec), str(out), stage=stage)
            if status:
                raise RuntimeError(f'{game} {name} {side} failed ({status})')
            dump = replay.read_dump(str(out / 'STATE.OUT'))
            if not dump or dump[-1]['kind'] != 4:
                raise RuntimeError(f'{game} {name} {side} replay incomplete')
            # Both player.h layouts store saved_x through saved_level at 0x54.
            # SAVE0 is cleared at shutdown, so inspect the live player record.
            positions = [struct.unpack_from('<5h', ck['secs']['PLYR'], 0x54)
                         for ck in dump if 'PLYR' in ck['secs']]
            if not positions or positions[-1][-1] != 1:
                raise ValueError(f'{game} {name} {side} missing level one player')
            if name == 'resave' and (poses[side] not in positions or
                                     positions[-1][:2] == poses[side][:2]):
                raise ValueError(f'{game} {side} expected slot one followed by movement')
            if name == 'reload' and positions[-1] != poses[side]:
                raise ValueError(f'{game} {side} restored the wrong position')
            poses[side] = positions[-1]
            for slot, original in expected.items():
                if files(out / slot) != original:
                    raise ValueError(f'{game} {name} {side} changed {slot}')

        dos, port = runs['dos'], runs['port']
        if replay.compare(str(dos / 'STATE.OUT'), str(port / 'STATE.OUT'), quiet=True):
            raise ValueError(f'{game} {name} checkpoint mismatch')
        if replay.saves(str(dos), str(port)):
            raise ValueError(f'{game} {name} save mismatch')
        if name != 'reload':
            slot, desc = ('SAVE1', b'first') if name == 'items' else ('SAVE2', b'second')
            saved = files(port / slot)
            if set(saved) != required or not all(saved.values()) or saved['DESC'] != desc:
                raise ValueError(f'{game} {name} incomplete {slot}: {sorted(saved)}')
            if name == 'resave' and saved['PLAYER.DAT'] == expected['SAVE1']['PLAYER.DAT']:
                raise ValueError(f'{game} second slot has unchanged player data')
            expected[slot] = saved
        previous = runs
        print(f'{game} {name}: {len(dump)} checkpoints and saves match', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game', choices=('uw1', 'uw2'), required=True)
    parser.add_argument('--backend', choices=('dosbox-x', 'jsdos'), default='dosbox-x')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='savecheck-') as directory:
        check(args.game, Path(directory), args.backend)
