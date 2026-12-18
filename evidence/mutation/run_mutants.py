"""Run mutants against the starter suite and the extended suite.

Usage (from the project root, with the project's Python 3.12):

    python evidence/mutation/run_mutants.py evidence/mutation/orders_mutants.json
    python evidence/mutation/run_mutants.py evidence/mutation/pricing_mutants.json \
        evidence/mutation/runs_pricing

The optional second argument is the folder for the pytest logs (default: runs/ next to the JSON
file). Pricing uses its own folder so its baseline logs do not overwrite those of the orders run.

For every mutant and every suite a fresh copy of the committed code and tests is exported from
Git (`git archive HEAD`) into a temporary folder, the single mutated line is written there and
pytest runs in that folder. The working tree is never changed, so no mutant can be committed by
accident. Before the mutants, both suites are run once on the unmutated copy (baseline).

Classification per run:
    killed    pytest exit code 1 (at least one test failed)
    survived  pytest exit code 0 (all tests passed)
    invalid   any other exit code (collection/usage error)
    timeout   pytest did not finish within TIMEOUT seconds

Outputs, next to the JSON file:
    runs/<ID>_<suite>.txt     full pytest output of every run (or in the given log folder)
    <name>_results.json       classification and failing tests per mutant and suite
"""

import io
import json
import subprocess
import sys
import tarfile
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TIMEOUT = 60
SUITES = {
    'starter': ['tests/test_starter.py'],
    'extended': ['tests'],
}


def export_head(target):
    """Write bookstore/ and tests/ of commit HEAD into `target`."""
    archive = subprocess.run(['git', 'archive', '--format=tar', 'HEAD', 'bookstore', 'tests'],
                             cwd=ROOT, capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(target, filter='data')


def apply_mutant(target, mutant):
    path = Path(target) / mutant['file']
    lines = path.read_text(encoding='utf-8').splitlines(keepends=True)
    index = mutant['line'] - 1
    if lines[index].rstrip('\r\n') != mutant['original']:
        raise SystemExit(f"{mutant['id']}: line {mutant['line']} does not match the baseline")
    lines[index] = mutant['mutated'] + '\n'
    path.write_text(''.join(lines), encoding='utf-8')


def run_suite(mutant, suite, log_dir):
    label = mutant['id'] if mutant else 'baseline'
    with tempfile.TemporaryDirectory() as tmp:
        export_head(tmp)
        if mutant:
            apply_mutant(tmp, mutant)
        junit = Path(tmp) / 'junit.xml'
        command = [sys.executable, '-B', '-m', 'pytest', '-q', '-rf', '-p', 'no:cacheprovider',
                   f'--junitxml={junit}', *SUITES[suite]]
        try:
            result = subprocess.run(command, cwd=tmp, capture_output=True, text=True,
                                    timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            outcome, output, failing, total = 'timeout', f'timeout after {TIMEOUT} s', [], None
        else:
            output = result.stdout + result.stderr
            outcome = {0: 'survived', 1: 'killed'}.get(result.returncode, 'invalid')
            failing, total = [], None
            if junit.exists():
                cases = ET.parse(junit).getroot().iter('testcase')
                cases = list(cases)
                total = len(cases)
                failing = [f"{case.get('classname').split('.')[-1]}::{case.get('name')}"
                           for case in cases
                           if case.find('failure') is not None or case.find('error') is not None]
    header = f'# {label} vs {suite} suite: {" ".join(command[3:-len(SUITES[suite])])} ' \
             f'{" ".join(SUITES[suite])}\n'
    if mutant:
        header += (f"# {mutant['file']}:{mutant['line']}\n"
                   f"# - {mutant['original'].strip()}\n# + {mutant['mutated'].strip()}\n")
    (log_dir / f'{label}_{suite}.txt').write_text(header + output.replace('\r\n', '\n'),
                                                  encoding='utf-8')
    return {'outcome': outcome, 'tests': total, 'failing': failing}


def main():
    mutants_file = Path(sys.argv[1]).resolve()
    mutants = json.loads(mutants_file.read_text(encoding='utf-8'))
    log_dir = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else mutants_file.parent / 'runs'
    log_dir.mkdir(exist_ok=True)
    commit = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT,
                            capture_output=True, text=True, check=True).stdout.strip()

    results = {'commit': commit, 'python': sys.version.split()[0], 'baseline': {},
               'mutants': []}
    for suite in SUITES:
        base = run_suite(None, suite, log_dir)
        results['baseline'][suite] = base
        print(f'baseline  {suite:8} {base["outcome"]:8} tests={base["tests"]}')
        if base['outcome'] != 'survived':
            raise SystemExit(f'baseline {suite} suite does not pass - stop')

    for mutant in mutants:
        entry = {key: mutant[key] for key in ('id', 'file', 'line', 'operator',
                                              'original', 'mutated')}
        for suite in SUITES:
            entry[suite] = run_suite(mutant, suite, log_dir)
            print(f"{mutant['id']:9} {suite:8} {entry[suite]['outcome']:8} "
                  f"failed={len(entry[suite]['failing'])}/{entry[suite]['tests']}")
        results['mutants'].append(entry)

    out = mutants_file.with_name(mutants_file.stem + '_results.json')
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'commit {commit}; results written to {out.relative_to(ROOT).as_posix()}')


if __name__ == '__main__':
    main()
