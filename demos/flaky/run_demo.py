"""Run the order-dependence demonstration and record every run.

Usage (from the project root):  python demos/flaky/run_demo.py

1. before the repair, file order,   10 runs
2. before the repair, random order, 20 runs (seeds 1-20)
3. after the repair,  random order, 20 runs (the same seeds, so the same orders)

Every run is a new pytest process. The seeds make the random orders reproducible.
Writes one log per series and summary.txt to evidence/flaky/.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOGS = ROOT / 'evidence' / 'flaky'
SERIES = [
    ('1_before_file_order', 'demo_before.py', [None] * 10),
    ('2_before_random_order', 'demo_before.py', range(1, 21)),
    ('3_after_random_order', 'demo_after.py', range(1, 21)),
]


def run(file_name, seed):
    env = {**os.environ, 'PYTHONPATH': str(ROOT / 'demos' / 'flaky')}
    env.pop('DEMO_SEED', None)
    if seed is not None:
        env['DEMO_SEED'] = str(seed)
    return subprocess.run(
        [sys.executable, '-B', '-m', 'pytest', '-v', '--tb=short', '-p', 'no:cacheprovider',
         '-p', 'shuffle_plugin', f'demos/flaky/{file_name}'],
        cwd=ROOT, env=env, capture_output=True, text=True)


def main():
    LOGS.mkdir(parents=True, exist_ok=True)
    summary = []
    for name, file_name, seeds in SERIES:
        log, passed = [], 0
        summary.append(f'== {name} ({file_name}) ==')
        for number, seed in enumerate(seeds, start=1):
            result = run(file_name, seed)
            if result.returncode not in (0, 1):
                raise SystemExit(result.stdout + result.stderr)
            order = re.findall(r'::test_(\w+) (PASSED|FAILED)', result.stdout)
            outcome = 'passed' if result.returncode == 0 else 'FAILED'
            passed += result.returncode == 0
            shown = ' > '.join(test + ('(F)' if state == 'FAILED' else '')
                               for test, state in order)
            label = 'file order' if seed is None else f'seed {seed:2}'
            summary.append(f'run {number:2}  {label}  {outcome}  {shown}')
            log.append(f'##### run {number}, {label}: {outcome}\n{result.stdout}')
        summary.append(f'{passed} of {len(seeds)} runs passed\n')
        (LOGS / f'{name}.txt').write_text('\n'.join(log), encoding='utf-8')
    text = '\n'.join(summary)
    (LOGS / 'summary.txt').write_text(text, encoding='utf-8')
    print(text)


if __name__ == '__main__':
    main()
