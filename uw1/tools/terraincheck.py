"""Checks that a creature whose stored terrain code is 5, 6 or 7 gets the code DOS gives it
(docs/FINDINGS.md, "A creature's terrain code can be one the game has no use for").
OBJPHYS.C's get_phys_data makes the terrain byte as 1 << code, and set_phys_data looks it up in
MOTION.C's res_to_terr, which has 18 entries: 20h, 40h and 80h are past its end, where DOS reads
its own data and the port read whatever the host's compiler put there.

The setup session tests/replay/setup/trader (port-made, with a test's cheats) writes the saved
game the session overpay starts from. This gives those codes to nine of its level 2 creatures,
as the shipped LEV.ARK gives 7 to creature 218, and replays overpay from it in the port. Four of
them look a code up past the end. The edited saved game is made here because it holds game data.
DOS's replay of the same edited game (2026-12-29, DOSBox-X) is what is expected: the port's was
identical to it at all 43 checkpoints. Without the port's longer table creature 252 differs from
checkpoint 13 on, unless the byte the host has there happens to end in the same three bits.

    python3 tools/terraincheck.py [--config PATH] [--debug]

--debug replays in the UBSan build. Exit status 0 when every check passes."""
import os, sys, struct, shutil, tempfile
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
from exhume import EXHUME
sys.path.insert(0, os.path.join(EXHUME, 'tools'))
if '--config' not in sys.argv: sys.argv[1:1] = ['--config', os.path.join(os.path.dirname(here), 'exhume.toml')]
import replay as R

SETUP = os.path.join(R.RC.sessions, 'setup', 'trader', 'session.rec')
OVERPAY = os.path.join(R.RC.sessions, 'overpay.rec')
MOBILES, MOBILE_SIZE = 0x4000, 27       # level.h: the mobile objects after the 64 x 64 tiles
CODES = {218: 7, 219: 6, 220: 6, 221: 5, 232: 7, 233: 7, 239: 5, 248: 6, 252: 7}
# the codes at the end of DOS's replay; 252's 1 is what it reads at 80h (trans_grid's 9, & 7)
DOS = {218: 7, 219: 0, 220: 0, 221: 0, 232: 0, 233: 7, 239: 0, 248: 0, 252: 1}


def codes(level, which):
    return {i: level[MOBILES + i * MOBILE_SIZE + 10] >> 4 & 7 for i in which}


def main():
    extra = ['--debug'] if '--debug' in sys.argv else []
    bad = []
    def check(what, ok, detail=''):
        print(('ok    ' if ok else 'FAIL  ') + what + ('' if ok or not detail else f'\n      {detail}'))
        if not ok: bad.append(what)
    work = tempfile.mkdtemp(prefix='terraincheck-')
    try:
        setup = os.path.join(work, 'setup')
        rc = R.run_port(SETUP, setup, extra, quiet=True)
        save = os.path.join(setup, 'SAVE1')
        check('setup/trader replayed, writing its saved game (slot I)', rc == 0 and os.path.isdir(save), f'status {rc}')
        if bad: return 1
        stage = os.path.join(work, 'stage')
        shutil.copytree(save, os.path.join(stage, 'SAVE1'))
        lev = os.path.join(stage, 'SAVE1', 'LEV.ARK')
        d = bytearray(open(lev, 'rb').read())
        level2 = struct.unpack_from('<I', d, 2 + 4)[0]
        for i, code in CODES.items():
            at = level2 + MOBILES + i * MOBILE_SIZE + 10
            d[at] = d[at] & 0x8F | code << 4
        open(lev, 'wb').write(d)
        out = os.path.join(work, 'overpay')
        rc = R.run_port(OVERPAY, out, extra, stage=stage, quiet=True)
        check('overpay replayed from it to its end (status 0)', rc == 0, f'status {rc}')
        state = os.path.join(out, 'STATE.OUT')
        dump = R.read_dump(state) if os.path.exists(state) else []
        levels = [ck['secs']['LEVL'] for ck in dump if len(ck['secs'].get('LEVL', b'')) > MOBILES + 256 * MOBILE_SIZE]
        end = codes(levels[-1], DOS) if levels else {}
        check('the nine creatures end with the terrain codes DOS gives them', end == DOS,
              f'{end}, DOS {DOS}')
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f'terraincheck: {3 - len(bad)} of 3 checks pass')
    return 1 if bad else 0


if __name__ == '__main__': sys.exit(main())
