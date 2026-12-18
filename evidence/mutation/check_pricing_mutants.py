"""Check that the mutants in pricing_mutants.json are valid and not equivalent.

For each mutant: the original line must match the current code, the mutated code must compile,
and the probe call must behave differently from the unmutated code. Everything happens in
memory; no file in bookstore/ is changed and no test suite is run.

Run from the project root:  python evidence/mutation/check_pricing_mutants.py
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def run_probe(source, probe):
    """Call one pricing function on the given source and describe the result."""
    namespace = {}
    exec(compile(source, 'pricing.py', 'exec'), namespace)
    function, *args = probe
    try:
        return f'returns {namespace[function](*args)!r}'
    except Exception as error:
        return f'{type(error).__name__}: {error}'


failures = 0
for mutant in json.loads((HERE / 'pricing_mutants.json').read_text(encoding='utf-8')):
    lines = (ROOT / mutant['file']).read_text(encoding='utf-8').splitlines()
    index = mutant['line'] - 1
    assert lines[index] == mutant['original'], f"{mutant['id']}: code has changed"
    before = run_probe('\n'.join(lines), mutant['probe'])
    lines[index] = mutant['mutated']
    after = run_probe('\n'.join(lines), mutant['probe'])
    differs = before != after
    failures += not differs
    function, *args = mutant['probe']
    call = f"{function}({', '.join(map(repr, args))})"
    print(f"{mutant['id']}  {mutant['file']}:{mutant['line']}  ({mutant['operator']})")
    print(f"  - {mutant['original'].strip()}")
    print(f"  + {mutant['mutated'].strip()}")
    print(f"  probe:    {call}")
    print(f"  original: {before}")
    print(f"  mutant:   {after}")
    print(f"  {'valid, not equivalent' if differs else 'NO DIFFERENCE FOUND'}\n")
sys.exit(1 if failures else 0)
