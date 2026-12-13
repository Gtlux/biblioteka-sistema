"""Paleidžia visus kokybės analizės įrankius ir išsaugo rezultatus aplanke rezultatai/.

Naudojimas (iš projekto šakninio aplanko, su aktyvuota virtualia aplinka):
    python tools/run_analysis.py
"""

import os
import subprocess
import sys

PY = sys.executable
COMMANDS = [
    ("radon_cc.txt", [PY, "-m", "radon", "cc", "biblioteka", "main.py", "-s", "-a"]),
    ("radon_mi.txt", [PY, "-m", "radon", "mi", "biblioteka", "main.py", "-s"]),
    ("radon_raw.txt", [PY, "-m", "radon", "raw", "biblioteka", "main.py", "-s"]),
    ("complexipy.txt", ["complexipy", "biblioteka", "--plain"]),
    ("pylint.txt", [PY, "-m", "pylint", "biblioteka", "main.py"]),
    ("ruff.txt", [PY, "-m", "ruff", "check", "--output-format", "concise"]),
    ("ruff_stats.txt", [PY, "-m", "ruff", "check", "--statistics"]),
    ("bandit.txt", [PY, "-m", "bandit", "-r", "biblioteka"]),
    ("oo_metrics.txt", [PY, os.path.join("tools", "oo_metrics.py"), "biblioteka"]),
    ("pytest.txt", [PY, "-m", "pytest", "-q"]),
]


def main():
    os.makedirs("rezultatai", exist_ok=True)
    for filename, cmd in COMMANDS:
        print(">>", " ".join(os.path.basename(c) if c == PY else c for c in cmd))
        result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=False)
        path = os.path.join("rezultatai", filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write(result.stdout + result.stderr)
        print(f"   išsaugota {path} (išėjimo kodas {result.returncode})")


if __name__ == "__main__":
    main()
