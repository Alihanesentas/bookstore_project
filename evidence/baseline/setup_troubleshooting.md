# Setup troubleshooting: Python 3.12 environment

**Date:** 2026-12-10, **Machine:** macOS 26.2 (Apple Silicon), **Commit under test:** 208ca76 (unchanged starter code)

## Problem

The README and the project brief require Python 3.12. The system default `python3` is 3.15 and does not have pytest installed, so we created a Python 3.12 virtual environment. The Homebrew Python 3.12 interpreter could not create a working one.

## Reproduction (actual output)

```text
$ sw_vers
ProductName:		macOS
ProductVersion:		26.2
BuildVersion:		25C56

$ /opt/homebrew/bin/python3.12 --version
Python 3.12.16

$ /opt/homebrew/bin/python3.12 -c "import platform; print(repr(platform.mac_ver()))"
('', ('', '', ''), '')

$ python3.12 -m venv .venv
Error: Command '['.venv/bin/python3.12', '-m', 'ensurepip', '--upgrade', '--default-pip']' returned non-zero exit status 1.
exit=1

$ .venv/bin/python -m ensurepip --default-pip   (root cause, last lines)
  File "<tmp>/pip-26.2.2-py3-none-any.whl/pip/_vendor/truststore/_macos.py", line 22, in <module>
    _mac_version_info = tuple(map(int, _mac_version.split(".")))
                        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
ValueError: invalid literal for int() with base 10: ''

$ uv venv --python /opt/homebrew/bin/python3.12 .venv
error: Failed to inspect Python interpreter from provided path at `/opt/homebrew/bin/python3.12`
  Caused by: Can't use Python at `/opt/homebrew/bin/python3.12`
  Caused by: Broken Python installation, `platform.mac_ver()` returned an empty value, please reinstall Python
exit=2
```

## Root cause

On this machine the Homebrew build of Python 3.12.16 returns an empty value from `platform.mac_ver()`, although `sw_vers` reports 26.2. Two separate tools fail because of it:

- **pip (via `ensurepip`).** pip's bundled `truststore` package parses the macOS version with `int()`. The empty string raises `ValueError`, so `python3.12 -m venv` cannot install pip into the environment (exit 1). Using the outer Python 3.15 pip with `--python .venv/bin/python` fails the same way, because it inspects the 3.12 interpreter.
- **uv.** uv runs the same check, rejects the interpreter as a "broken Python installation" and exits with code 2.

The problem is in the interpreter build, not in the project code or its requirements. We did not modify the system installation.

## Resolution

We used a uv-managed CPython 3.12 build. It reports the macOS version correctly (`platform.mac_ver()[0] == '26.2'`).

```bash
uv venv --managed-python --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python -m pytest -v
.venv/bin/python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing
```

- **Result:** CPython 3.12.13, pytest 8.4.2, pytest-cov 7.1.0 (full list in `environment.txt`). Baseline: 2 passed, 54% combined coverage (`pytest_v.txt`, `coverage.txt`).
- **Difference from the README:** packages were installed with `uv pip install` instead of `python -m pip install`. The requirement specifiers are the same (`requirements.txt`).
- **Cross-check:** the CI workflow uses `actions/setup-python` 3.12 and plain pip on Ubuntu. It passed on the same commits (runs 47827569687 and 48544115189), so the local workaround does not change test outcomes.
