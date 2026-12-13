"""Paleidžia visus kokybės analizės įrankius ir išsaugo rezultatus aplanke rezultatai/.

Naudojimas (iš projekto šakninio aplanko, su aktyvuota virtualia aplinka):
    python tools/run_analysis.py                    # -> rezultatai/
    python tools/run_analysis.py rezultatai/pries   # -> nurodytas aplankas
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
    ("coverage_run.txt", [PY, "-m", "coverage", "run", "--branch", "-m", "pytest", "-q"]),
    ("coverage.txt", [PY, "-m", "coverage", "report", "-m"]),
]


def main(out_dir="rezultatai"):
    os.makedirs(out_dir, exist_ok=True)
    for filename, cmd in COMMANDS:
        print(">>", " ".join(os.path.basename(c) if c == PY else c for c in cmd))
        result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=False)
        path = os.path.join(out_dir, filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write(result.stdout + result.stderr)
        print(f"   išsaugota {path} (išėjimo kodas {result.returncode})")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "rezultatai")
