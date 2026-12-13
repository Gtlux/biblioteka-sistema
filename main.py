"""Bibliotekos valdymo sistemos paleidimo taškas.

Paleidimas:  python main.py [duomenu_failas.json]
"""

import os
import sys

from biblioteka.cli import run

if __name__ == "__main__":
    data_file = sys.argv[1] if len(sys.argv) > 1 else os.path.join("data", "library.json")
    os.makedirs(os.path.dirname(data_file) or ".", exist_ok=True)
    run(data_file)
