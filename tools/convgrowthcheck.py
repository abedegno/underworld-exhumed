"""Check UW2 conversation buffer relocation against a DOS transcript.

The native probe includes BABL.C. For a standalone Turbo C executable, extract
its unchanged allocator, converter and variable lookup routines. The fixture
supplies synthetic strings and portable string helpers, not interpreter logic.
Use --dos to compare two fresh DOS executions as well. --record-dos records their
transcript only after it agrees with the native probe and the fixture assertions.
"""
from pathlib import Path
import argparse
import difflib
import os
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = ROOT / 'tests/convgrowth.txt'
FUNCTIONS = ('ovr095_0', 'tag_check', 'bab_malloc', 'bab_free', 'bab_realloc',
             'add_to', 'convert_string', 'AtIndex_ovr095_11C0', 'getmem',
             'conv_local_ovr095_2030')


def routines(source, names=FUNCTIONS):
    # Mask comments and literals while retaining offsets into the original text.
    masked = re.sub(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',
                    lambda match: ' ' * len(match[0]), source, flags=re.S)
    result = []
    for name in names:
        match = re.search(r'(?m)^[^\n;{}]*\b' + name + r'\([^;{]*\)\s*\{', masked)
        if not match:
            raise RuntimeError('Cannot find production routine ' + name)
        end = masked.index('{', match.start()) + 1
        depth = 1
        while depth:
            if masked[end] == '{':
                depth += 1
            elif masked[end] == '}':
                depth -= 1
            end += 1
        result.append(source[match.start():end])
    return '\n\n'.join(result)


def generate():
    source = (ROOT / 'uw2/src/conv/BABL.C').read_text()
    block = re.search(r'HOST_LAYOUT_BEGIN\s*struct BabBlock\s*\{.*?HOST_LAYOUT_END',
                      source, flags=re.S)
    if not block:
        raise RuntimeError('Cannot find production BabBlock layout')
    return '''#ifdef GROWTH_NATIVE
#include "BABL.C"
#else
#include <dos.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include "conv.h"
#include "sys.h"
#include "ui.h"
''' + block[0] + '''
static struct BabBlock far *free_list;
static int16 far *mem;
static int16 far *stack;
static int16 bp;
''' + routines(source) + '\n#endif\n' + (ROOT / 'tests/convgrowth.c').read_text()


def native(work, probe):
    os.chdir(ROOT / 'uw2')
    sys.path.insert(0, str(ROOT / 'uw2/tools'))
    import portcheck
    flags = portcheck.FLAGS + ['-DGROWTH_NATIVE', '-I', 'src/conv',
                               '-ffunction-sections', '-fdata-sections',
                               '-fsanitize=address', '-fno-common']
    flags += ['-Wl,-dead_strip'] if sys.platform == 'darwin' else ['-Wl,--gc-sections']
    exe = str(work / 'native')
    subprocess.run([os.environ.get('CLANG', 'clang'), *flags, str(probe), '-o', exe], check=True)
    return subprocess.run([exe], capture_output=True, text=True, check=True, timeout=30).stdout


def dos(work, probe):
    out = work / 'dos'
    args = ['node', 'tools/dosrun.mjs', str(out), '-f', str(probe) + '=GROW.C']
    for folder in (ROOT / 'uw2/src/include', ROOT / 'exhume/runtime/include'):
        for header in sorted(folder.glob('*.h')):
            args += ['-f', str(header) + '=' + header.name.upper()]
    args += ['-c', 'TCC -mm -1 -f- -w- -IC:\\ -LC:\\ GROW.C > BUILD.TXT',
             '-c', 'GROW > OUT1.TXT', '-c', 'GROW > OUT2.TXT',
             '-o', 'BUILD.TXT', '-o', 'OUT1.TXT', '-o', 'OUT2.TXT',
             '-t', '120', '--retries', '1']
    run = subprocess.run(args, cwd=ROOT / 'uw2', capture_output=True, text=True, timeout=180)
    if run.returncode:
        build = out / 'BUILD.TXT'
        raise RuntimeError(run.stdout + run.stderr + (build.read_text() if build.exists() else ''))
    first = (out / 'OUT1.TXT').read_text()
    second = (out / 'OUT2.TXT').read_text()
    if first != second:
        raise RuntimeError('The two DOS executions differ')
    return first


def compare(expected, actual):
    if expected != actual:
        print(''.join(difflib.unified_diff(expected.splitlines(True), actual.splitlines(True),
                                         'DOS reference', 'current')))
        raise SystemExit('Conversation growth output or heap layout differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dos', action='store_true')
    parser.add_argument('--record-dos', action='store_true')
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='convgrowth-') as directory:
        work = Path(directory)
        probe = work / 'GROW.C'
        probe.write_text(generate())
        actual = native(work, probe)
        if options.dos or options.record_dos:
            reference = dos(work, probe)
            compare(reference, actual)
            if options.record_dos:
                EXPECTED.write_text(reference)
                print('Recorded two identical DOS runs matching the native probe.')
        compare(EXPECTED.read_text(), actual)
    print('UW2 one-growth, two-growth and nested conversion cases match DOS.')


if __name__ == '__main__':
    main()
