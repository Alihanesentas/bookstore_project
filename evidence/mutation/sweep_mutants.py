"""Exploratory sweep: generate many single-change mutants automatically and run the extended suite.

This is a supplementary check, not part of the M1-M8 experiment. It looks for weaknesses of the
extended suite that the hand-made mutants might not show.

Usage (from the project root):  python evidence/mutation/sweep_mutants.py

For every code line of bookstore/orders.py and bookstore/pricing.py it applies, one at a time:
    relational  >= > <= < == != (each replaced by its neighbour / negation), in <-> not in
    Boolean     and <-> or
    arithmetic  + -> -, - -> +, * -> +, // -> /, -= <-> +=
    constant    each integer n -> n+1, n-1, 0
    return      return <value> -> return None
The code and tests of commit HEAD are exported into a temporary folder (`git archive`), so the
working tree is never changed. A mutant is killed when pytest exits with code 1.
"""

import io
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = ['bookstore/orders.py', 'bookstore/pricing.py']
SWAPS = [(' >= ', ' > '), (' > ', ' >= '), (' <= ', ' < '), (' < ', ' <= '),
         (' == ', ' != '), (' != ', ' == '), (' not in ', ' in '), (' in ', ' not in '),
         (' and ', ' or '), (' or ', ' and '),
         (' - ', ' + '), (' + ', ' - '), (' * ', ' + '), (' // ', ' / '),
         ('-=', '+='), ('+=', '-=')]


def variants(line):
    found = []
    for old, new in SWAPS:
        for match in re.finditer(re.escape(old), line):
            found.append(line[:match.start()] + new + line[match.end():])
    for match in re.finditer(r'\b\d+\b', line):
        value = int(match.group())
        for replacement in sorted({value + 1, value - 1, 0} - {value}):
            found.append(line[:match.start()] + str(replacement) + line[match.end():])
    if re.search(r'\breturn \S', line) and line.strip() != 'return None':
        found.append(re.sub(r'return .*', 'return None', line))
    return [v for v in dict.fromkeys(found) if v != line]


def main():
    archive = subprocess.run(['git', 'archive', '--format=tar', 'HEAD', 'bookstore', 'tests'],
                             cwd=ROOT, capture_output=True, check=True).stdout
    commit = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT,
                            capture_output=True, text=True, check=True).stdout.strip()
    killed, survived, other = 0, [], []
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(tmp, filter='data')
        for name in FILES:
            path = Path(tmp) / name
            original = path.read_text(encoding='utf-8')
            lines = original.splitlines(keepends=True)
            for index, line in enumerate(lines):
                if line.strip().startswith(('def ', 'class ', 'from ', 'import ', '#')):
                    continue
                for mutated in variants(line):
                    path.write_text(''.join(lines[:index] + [mutated] + lines[index + 1:]),
                                    encoding='utf-8')
                    try:
                        code = subprocess.run(
                            [sys.executable, '-B', '-m', 'pytest', '-q', '-x',
                             '-p', 'no:cacheprovider', 'tests'],
                            cwd=tmp, capture_output=True, timeout=60).returncode
                    except subprocess.TimeoutExpired:
                        code = 'timeout'
                    record = f'{name}:{index + 1} | {line.strip()}  ->  {mutated.strip()}'
                    if code == 1:
                        killed += 1
                    elif code == 0:
                        survived.append(record)
                    else:
                        other.append(f'{record} (exit {code})')
                    path.write_text(original, encoding='utf-8')
    total = killed + len(survived) + len(other)
    print(f'commit {commit}; generated mutants: {total}; killed: {killed}; '
          f'survived: {len(survived)}; invalid/timeout: {len(other)}')
    for record in survived:
        print(f'SURVIVED  {record}')
    for record in other:
        print(f'OTHER     {record}')


if __name__ == '__main__':
    main()
