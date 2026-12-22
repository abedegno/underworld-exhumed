"""Compare projectile motion and collisions with each game's Turbo C output."""
import argparse
from pathlib import Path
import tempfile

from convgrowthcheck import routines
from intwidthcheck import compare, dos, native

ROOT = Path(__file__).resolve().parents[1]


def generate(game):
    src = ROOT / game / 'src'
    parts = []
    for file, names in (
        ('COLLIDE', ('obj_coll_check', 'ObjectCheck', 'oCswap', 'process_objlist')),
        ('OBJPHYS', ('get_phys_data',)),
        ('MOTION', ('space_to_pos', 'set_targz', 'space_to_motion', 'rehead')),
    ):
        parts.append(routines((src / 'motion' / (file + '.C')).read_text(), names))
    return (ROOT / 'tests/projectile.c').read_text().replace('/* PRODUCTION */', '\n'.join(parts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dos', action='store_true')
    args = parser.parse_args()
    for game in ('uw1', 'uw2'):
        with tempfile.TemporaryDirectory(prefix='projectilecheck-') as folder:
            work = Path(folder)
            probe = work / 'SHOT.C'
            probe.write_text(generate(game))
            expected = (ROOT / 'tests' / (game + '-projectile.txt')).read_text()
            if args.dos:
                compare(game, expected, dos(game, work, probe))
            compare(game, expected, native(game, work, probe))
            print(game, 'projectiles and collisions match DOS')


if __name__ == '__main__':
    main()
