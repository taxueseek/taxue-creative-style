#!/usr/bin/env python3
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from taxue_check import AXES, cli_continuity, score_continuity as score  # noqa: E402,F401
total = lambda s: sum(s.values())  # noqa: E731
if __name__ == "__main__": sys.exit(cli_continuity(sys.argv[1:]))
