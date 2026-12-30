#!/usr/bin/env python3
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from taxue_check import run_theme_router_tests  # noqa: E402
if __name__ == "__main__": sys.exit(0 if run_theme_router_tests() else 1)
