"""Check that the mutants in orders_mutants.json are valid and not equivalent.

For each mutant: the original line must match the current code, the mutated code must compile,
and the probe calls must behave differently from the unmutated code. Everything happens in
memory; no file in bookstore/ is changed and no test suite is run.

Run from the project root:  python evidence/mutation/check_orders_mutants.py
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))


def run_probe(source, probe):
    """Run the probe on a new store with 5 units of A and describe what happened."""
    namespace = {}
    exec(compile(source, 'orders.py', 'exec'), namespace)
    store = namespace['Bookstore']({'A': 5})
    outcome = 'no exception'
    for method, *args in probe:
        try:
            getattr(store, method)(*args)
        except Exception as error:
            outcome = type(error).__name__
    orders = {key: order['status'] for key, order in store.orders.items()}
    return f'{outcome}, stock {store.stock}, orders {orders}'


failures = 0
for mutant in json.loads((HERE / 'orders_mutants.json').read_text(encoding='utf-8')):
    lines = (ROOT / mutant['file']).read_text(encoding='utf-8').splitlines()
    index = mutant['line'] - 1
    assert lines[index] == mutant['original'], f"{mutant['id']}: code has changed"
    before = run_probe('\n'.join(lines), mutant['probe'])
    lines[index] = mutant['mutated']
    after = run_probe('\n'.join(lines), mutant['probe'])
    differs = before != after
    failures += not differs
    print(f"{mutant['id']}  {mutant['file']}:{mutant['line']}  ({mutant['operator']})")
    print(f"  - {mutant['original'].strip()}")
    print(f"  + {mutant['mutated'].strip()}")
    print(f"  probe:    {mutant['probe']}")
    print(f"  original: {before}")
    print(f"  mutant:   {after}")
    print(f"  {'valid, not equivalent' if differs else 'NO DIFFERENCE FOUND'}\n")
sys.exit(1 if failures else 0)
