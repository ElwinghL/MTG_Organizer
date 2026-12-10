#!/usr/bin/env python3
"""Ancien nom : redirige vers manabase.py (nouveau script, mêmes arguments de base)."""
import runpy
import sys
from pathlib import Path

if __name__ == "__main__":
    print("(analyse_manabase.py est remplacé par manabase.py : redirection)\n", flush=True)
    sys.argv[0] = str(Path(__file__).resolve().with_name("manabase.py"))
    runpy.run_path(sys.argv[0], run_name="__main__")
