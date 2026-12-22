"""Compare creature decisions with each game's Turbo C output."""
import argparse
from pathlib import Path
import tempfile

from convgrowthcheck import routines
from intwidthcheck import compare, dos, native

ROOT = Path(__file__).resolve().parents[1]


def generate(game):
    src = ROOT / game / 'src'
    names = ('set_up_target', 'target_found', 'crit_avoid_player', 'critter_set_goal',
             'critter_discard_goal', 'crit_offense', 'crit_defense', 'check_out_player',
             'should_i_flee', 'acceptable_danger', 'constrain_movement')
    if game == 'uw2':
        names += ('set_htx', 'change_or_inc_seq')
    parts = [routines((src / 'critter/PATHFIND.C').read_text(), ('deltatotheta',)),
             routines((src / 'critter/AI.C').read_text(), names)]
    fixture = (ROOT / 'tests/decisions.c').read_text()
    return fixture.replace('/* PRODUCTION */', '\n'.join(parts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dos', action='store_true')
    args = parser.parse_args()
    for game in ('uw1', 'uw2'):
        with tempfile.TemporaryDirectory(prefix='decisioncheck-') as folder:
            work = Path(folder)
            probe = work / 'DECIDE.C'
            probe.write_text(generate(game))
            expected = (ROOT / 'tests' / (game + '-decisions.txt')).read_text()
            if args.dos:
                compare(game, expected, dos(game, work, probe))
            compare(game, expected, native(game, work, probe))
            print(game, 'creature decisions match DOS')


if __name__ == '__main__':
    main()
