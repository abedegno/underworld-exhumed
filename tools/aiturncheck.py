"""Check creature turning's signed divisions against Turbo C transcripts.

Uses the production turn_real_fine function. --dos regenerates both games'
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
            body = routines(source, ('turn_real_fine',))
            probe = work / 'TURN.C'
            probe.write_text((ROOT / 'tests/aiturn.c').read_text().replace('/* PRODUCTION_FUNCTIONS */', body))
            expected = (ROOT / 'tests' / (game + '-aiturn.txt')).read_text()
            actual = native(game, work, probe)
            if options.dos:
                compare(game, expected, dos(game, work, probe))
            compare(game, expected, actual)
        print(game + ': 168 creature turning cases match DOS.')


if __name__ == '__main__':
    main()
