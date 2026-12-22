"""Compare traversal, detours and visibility with each game's Turbo C output."""
import argparse
from pathlib import Path
import re
import tempfile

from convgrowthcheck import routines
from intwidthcheck import compare, dos, native

ROOT = Path(__file__).resolve().parents[1]


def generate(game):
    src = ROOT / game / 'src'
    path = (src / 'critter/PATHFIND.C').read_text()
    trigger = (src / 'event/TRIGGER.C').read_text()
    tables = [re.search(r'unsigned char tile_walls\[16\] = .*?;', trigger).group()]
    for name in ('pathsq', 'PathOffset', 'PathPt', 'flood_list0', 'PathingOffset', 'path_turns', 'slope_for_dir'):
        pattern = r'^(?:static )?(?:struct |unsigned char )[^;\n]*?\b' + name + r'\b[^;]*;'
        if name in ('PathPt', 'PathOffset'):
            pattern = r'^struct ' + name + r' \{.*?\};'
        tables.append(re.search(pattern, path, re.M).group())
    body = routines(path, ('hyp_move', 'hyp_see', 'make_path_from_flood_data',
                           'flood_path', 'add_to_beeline_path', 'beeline', 'line_of_sight'))
    return (ROOT / 'tests/path.c').read_text().replace('/* PRODUCTION */', '\n'.join(tables + [body]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dos', action='store_true')
    args = parser.parse_args()
    for game in ('uw1', 'uw2'):
        with tempfile.TemporaryDirectory(prefix='pathcheck-') as folder:
            work = Path(folder)
            probe = work / 'PATH.C'
            probe.write_text(generate(game))
            expected = (ROOT / 'tests' / (game + '-path.txt')).read_text()
            if args.dos:
                compare(game, expected, dos(game, work, probe))
            compare(game, expected, native(game, work, probe))
            print(game, 'routes and visibility match DOS')


if __name__ == '__main__':
    main()
