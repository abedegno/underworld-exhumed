"""Check creature turning's signed divisions against Turbo C transcripts.

Exercises turning, path direction, vertical aim and UW2 dart steering. --dos regenerates both games'
reference output with Turbo C and checks two executions agree. The native probe
also runs AddressSanitizer and the shift sanitizer.
"""
from pathlib import Path
import argparse
import tempfile
from convgrowthcheck import routines
from intwidthcheck import native, dos, compare

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dos', action='store_true')
    options = parser.parse_args()
    for game in ('uw1', 'uw2'):
        with tempfile.TemporaryDirectory(prefix='aiturn-') as directory:
            work = Path(directory)
            source = (ROOT / game / 'src/critter/AI.C').read_text()
            body = routines(source, ('turn_real_fine', 'compute_trz_or_try_rather'))
            path = (ROOT / game / 'src/critter/PATHFIND.C').read_text()
            body += '\n' + routines(path, ('deltatotheta',))
            result_type = 'char' if game == 'uw1' else 'unsigned char'
            body += f'\n{result_type} far set_up_target(void) {{ return 1; }}'
            if game == 'uw2':
                body += '\n' + (ROOT / 'tests/homing.c').read_text()
                body += '\n' + routines(path, ('store_targ', 'merge_angles', 'check_homing'))
            probe = work / 'TURN.C'
            probe.write_text((ROOT / 'tests/aiturn.c').read_text().replace('/* PRODUCTION_FUNCTIONS */', body))
            expected = (ROOT / 'tests' / (game + '-aiturn.txt')).read_text()
            actual = native(game, work, probe)
            if options.dos:
                compare(game, expected, dos(game, work, probe))
            compare(game, expected, actual)
        darts = ', 45 homing dart' if game == 'uw2' else ''
        print(f'{game}: 168 turning, 21 direction, 63 vertical aim{darts} cases match DOS.')


if __name__ == '__main__':
    main()
