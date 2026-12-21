"""Build the requirement -> test traceability table from the collected test suite.

Requirement IDs (R-P*, R-O*) and design-row IDs (BV-, EP-, DC/DR, SC/SR, ST-, rules DN/SN/TN)
are read from what the tests themselves declare: the pytest parameter id and the first line of
the test function's docstring. Nothing is typed in by hand except the two starter tests, which
we were not allowed to edit and which therefore carry no IDs (STARTER_MAP below).

Usage (from the project root, with the virtual environment active):

    python docs/traceability/build_traceability.py > docs/traceability/traceability.md

The script exits with status 1 if a test has no requirement or a requirement has no test.
"""

import contextlib
import re
import sys
from collections import defaultdict
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # same import path as `python -m pytest` from the root

REQUIREMENTS = {
    # docs/test_design/pricing_ep_bva.md §1
    'R-P1': 'A negative subtotal raises ValueError. Zero is a valid subtotal.',
    'R-P2': 'Premium: 15% discount when subtotal ≥ 10,000, otherwise 10%.',
    'R-P3': 'Non-premium: 5% with a coupon, otherwise 0%. Premium and coupon do not stack.',
    'R-P4': 'Shipping is free when subtotal ≥ 15,000.',
    'R-P5': 'Below 15,000: premium 500; non-premium express 1,500; other 1,000.',
    'R-P6': 'Total = subtotal − discount + shipping; discount rounded down to whole cents.',
    'R-P7': 'Shipping eligibility is based on the original subtotal.',
    # docs/test_design/orders_ep_bva.md §1
    'R-O1': 'A new order requires a unique order ID.',
    'R-O2': 'A new order requires an existing SKU.',
    'R-O3': 'A new order requires a positive quantity.',
    'R-O4': 'A new order requires a positive unit price.',
    'R-O5': 'A new order requires sufficient stock; exactly the available stock is permitted.',
    'R-O6': 'An invalid order raises ValueError and changes neither inventory nor orders.',
    'R-O7': 'A successful order decreases stock, stores its total and enters PLACED.',
    # docs/test_design/orders_state_transitions.md §1
    'R-O8': 'Only PLACED orders can be shipped or cancelled.',
    'R-O9': 'Shipping changes the status to SHIPPED without changing stock.',
    'R-O10': 'Cancellation changes the status to CANCELLED and restores stock exactly once.',
    'R-O11': 'SHIPPED and CANCELLED are terminal; invalid transitions raise ValueError, no change.',
    'R-O12': 'Shipping or cancelling an unknown order ID raises KeyError.',
}

# Starter tests may not be edited, so their mapping is assigned here (by reading the assertion).
STARTER_MAP = {
    'tests/test_starter.py::test_standard_shipping': (['R-P5'], 'starter'),
    'tests/test_starter.py::test_order_reduces_stock': (['R-O7'], 'starter'),
}

# Tests that reproduce a confirmed defect (docs/defects/*.md, "Reproducing test(s)").
DEFECTS = {
    'D-P1': ['test_discount_rate_boundaries[BV-D5_R-P2]',
             'test_discount_rate_boundaries[BV-D8_R-P3]',
             'test_order_total_boundaries[BV-T5_R-P2_R-P6]',
             'test_discount_decision_table[DC1/DR1_R-P2_R-P3]',
             'test_discount_decision_table[DC2/DR1_R-P2]'],
    'D-O1': ['test_place_valid_boundaries[BV-Q5_R-O5_R-O7]',
             'test_place_valid_boundaries[BV-K2_R-O5_R-O7]',
             'test_second_order_within_remaining_stock[BV-K5_R-O5_R-O7]'],
    'D-O2': ['test_shipped_is_terminal[ST-I5_R-O8_R-O11]'],
}

REQ_RE = re.compile(r'R-[PO]\d+')
DESIGN_RE = re.compile(r'\b(?:BV-[A-Z]+\d+|EP-[A-Z]*\d+[a-z]?|DC\d+/DR\d+|SC\d+/SR\d+|'
                       r'ST-[A-Z]+\d+|Rule [A-Z]{2}|rule [A-Z]{2})')


class Collector:
    def __init__(self):
        self.items = []

    def pytest_collection_modifyitems(self, items):
        self.items = list(items)


def describe(item):
    """Return (requirements, design rows) declared by one collected test."""
    nodeid = item.nodeid
    if nodeid in STARTER_MAP:
        return STARTER_MAP[nodeid]
    doc = (item.function.__doc__ or '').strip().splitlines()
    text = ' '.join(filter(None, [getattr(getattr(item, 'callspec', None), 'id', ''),
                                  doc[0] if doc else '']))
    reqs = sorted(set(REQ_RE.findall(text)), key=req_key)
    rows = []
    for row in DESIGN_RE.findall(text):
        row = row.replace('rule ', 'Rule ')
        if row not in rows:
            rows.append(row)
    return reqs, ', '.join(rows) or '–'


def req_key(req):
    return req[2], int(req[3:])


def main():
    collector = Collector()
    with contextlib.redirect_stdout(sys.stderr):  # keep pytest's own output out of the table
        code = pytest.main(['--collect-only', '-q', '-p', 'no:cacheprovider',
                            str(ROOT / 'tests')], plugins=[collector])
    if code != 0:
        sys.exit(f'collection failed with exit code {code}')

    by_req = defaultdict(list)
    rows = []
    unmapped = []
    for item in collector.items:
        reqs, design = describe(item)
        short = item.nodeid.split('::', 1)[1]
        file = item.nodeid.split('::', 1)[0].removeprefix('tests/')
        defects = [d for d, tests in DEFECTS.items() if short in tests]
        rows.append((file, short, design, reqs, defects))
        if not reqs:
            unmapped.append(item.nodeid)
        for req in reqs:
            if req not in REQUIREMENTS:
                sys.exit(f'{item.nodeid} names unknown requirement {req}')
            by_req[req].append((file, short))

    missing = [r for r in REQUIREMENTS if not by_req[r]]
    out = sys.stdout.write

    print(f'{len(rows)} tests, {len(REQUIREMENTS)} requirements, '
          f'{len(unmapped)} unmapped tests, {len(missing)} requirements without tests',
          file=sys.stderr)

    out('# Requirement → test traceability\n\n')
    out('Generated by `docs/traceability/build_traceability.py` from the collected test suite '
        '(`pytest --collect-only`). Do not edit by hand; rerun the script after changing tests.\n\n')
    out('Requirement IDs come from the pytest parameter id or the first docstring line of each '
        'test. The two starter tests carry no IDs (we were not allowed to change them); their '
        'mapping is assigned in the script and marked *starter*. Design-row IDs refer to '
        '`docs/test_design/` (BV/EP: EP and BVA, DC/DR and SC/SR: decision tables, '
        'ST: state-transition table). Defect IDs refer to `docs/defects/`.\n\n')
    out(f'**Totals:** {len(rows)} tests, {len(REQUIREMENTS)} requirements, '
        f'{len(unmapped)} tests without a requirement, '
        f'{len(missing)} requirements without a test.\n\n')

    out('## 1. Requirement → tests (summary)\n\n')
    out('| Requirement | Text (short) | Tests | pricing | orders | starter | Defect reproduced by these tests |\n')
    out('|---|---|---|---|---|---|---|\n')
    for req, text in REQUIREMENTS.items():
        tests = by_req[req]
        count = {f: sum(1 for file, _ in tests if file == f'test_{f}.py')
                 for f in ('pricing', 'orders', 'starter')}
        found = sorted({d for (_, short) in tests for d, ts in DEFECTS.items() if short in ts})
        out(f'| {req} | {text} | {len(tests)} | {count["pricing"]} | {count["orders"]} | '
            f'{count["starter"]} | {", ".join(found) or "–"} |\n')

    out('\nA test usually checks more than one requirement, so the column "Tests" adds up to '
        'more than the number of tests.\n\n')

    out('## 2. Test → requirements (full list)\n\n')
    for file in ('test_pricing.py', 'test_orders.py', 'test_starter.py'):
        out(f'### tests/{file}\n\n')
        out('| # | Test | Design row | Requirements | Reproduces defect |\n|---|---|---|---|---|\n')
        n = 0
        for f, short, design, reqs, defects in rows:
            if f != file:
                continue
            n += 1
            out(f'| {n} | `{short}` | {design} | {", ".join(reqs)} | '
                f'{", ".join(defects) or "–"} |\n')
        out('\n')

    if unmapped or missing:
        sys.exit(1)


if __name__ == '__main__':
    main()
