#!/usr/bin/env python3
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from taxue_check import cli_readback, readback  # noqa: E402,F401
if __name__ == "__main__": sys.exit(cli_readback(sys.argv[1:]))
