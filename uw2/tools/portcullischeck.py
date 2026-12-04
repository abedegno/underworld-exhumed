"""Replay the Prison Tower portcullis crossing and check hack trap 43's effect on the goblin."""
from pathlib import Path
import shutil
import sys
import tempfile

import replay

SESSIONS = Path(__file__).resolve().parents[1] / 'tests' / 'replay'
SETUP = SESSIONS / 'setup' / 'bishop-gate' / 'session.rec'
CROSSING = SESSIONS / 'portcullis' / 'session.rec'


def crossing_states(dump):
    """Player tile, the goblin's goal and goal target at each checkpoint on Prison Tower floor 7."""
    states = []
    for ck in replay.read_dump(str(dump)):
        sections = ck['secs']
        level = sections.get('LEVL')
        if level is None or int.from_bytes(sections['PLYR'][0x5C:0x5E], 'little') != 15:
            continue
        # The mobile array follows the 64 x 64 four-byte tiles. Object 1 is the Avatar.
        mobiles = memoryview(level)[0x4000:]
        player_home = int.from_bytes(mobiles[27 + 0x16:27 + 0x18], 'little')
        goblin = mobiles[251 * 27:252 * 27]
        if goblin[0x1A] != 19 or int.from_bytes(goblin[:2], 'little') & 0x1FF != 0x4A:
            raise ValueError('Expected the goblin (whoami 19) in mobile slot 251')
        goal = int.from_bytes(goblin[0x0B:0x0D], 'little')
        state = (player_home >> 10, (player_home >> 4) & 63, goal & 15, (goal >> 4) & 255)
        if not states or state != states[-1]:
            states.append(state)
    return states


def main():
    with tempfile.TemporaryDirectory(prefix='uw2-portcullis-') as tmp:
        work = Path(tmp)
        setup, stage, crossing = work / 'setup', work / 'stage', work / 'crossing'
        if replay.run_port(str(SETUP), str(setup)) or not (setup / 'SAVE1' / 'PLAYER.DAT').is_file():
            sys.exit('Portcullis setup failed to create slot 1')
        shutil.copytree(setup / 'SAVE1', stage / 'SAVE1')
        if replay.run_port(str(CROSSING), str(crossing), stage=str(stage)):
            sys.exit('Portcullis crossing failed:\n' + (crossing / 'port.log').read_text(errors='replace')[-2000:])
        states = crossing_states(crossing / 'STATE.OUT')
        # The retail DOS game changes the goblin from milling to talking to the Avatar (target 1).
        if not states or states[0] != (28, 31, 8, 1) or states[-1] != (31, 31, 10, 1):
            sys.exit(f'Unexpected portcullis crossing (player x, y, goal, target): {states}')
    print('Portcullis crossed. The goblin changed from milling to talking to the Avatar.')


if __name__ == '__main__':
    main()
