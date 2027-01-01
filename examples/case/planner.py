"""Runner for the visit planner: prints the quarter's plan for the sites file, in whichever environment runs it.

It sits in case/ so a reader can see the program's entry point; the code is in lib/planner.py. The runner
imports lib first, which fixes threads and seeds before any library loads.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import lib  # noqa: E402  (first: fixes threads and seeds)
from lib import planner  # noqa: E402

if __name__ == "__main__":
    sys.exit(planner.main(sys.argv[1:]))
