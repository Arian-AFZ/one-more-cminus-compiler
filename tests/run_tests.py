#!/usr/bin/env python3
"""Run every test group (T: code generation, S: semantic errors, R: recursion).

Usage (from anywhere):
    python3 tests/run_tests.py [--quiet]
"""

import subprocess
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent


def main():
	extra = sys.argv[1:]
	failed = False
	for mode in ("mandatory", "semantic", "recursive"):
		completed = subprocess.run(
			[sys.executable, str(TESTS_DIR / "judge.py"), str(REPO_ROOT / "compiler.py"),
			 "--mode", mode, "--tests", str(TESTS_DIR / "testcases")] + extra
		)
		failed = failed or completed.returncode != 0
		print()
	return 1 if failed else 0


if __name__ == "__main__":
	sys.exit(main())
