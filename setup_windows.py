"""Installation Windows du projet INF352, sans conda ni installateur système.

Usage : py setup_windows.py --notebook
Graphviz est facultatif pour les tests de calcul et requis pour les dessins.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


def main():
    """Crée .venv, installe le projet puis lance les tests ; arrêt sur erreur."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--notebook", action="store_true", help="Installer aussi JupyterLab")
    args = parser.parse_args()
    if os.name != "nt":
        raise SystemExit("Ce script est destiné à Windows. Voir le README pour macOS/Linux.")
    if sys.version_info < (3, 10):
        raise SystemExit("Python 3.10 minimum est requis.")
    root = Path(__file__).resolve().parent
    environment = root / ".venv"
    subprocess.run([sys.executable, "-m", "venv", str(environment)], check=True)
    python = environment / "Scripts" / "python.exe"
    extras = "dev,notebook" if args.notebook else "dev"
    subprocess.run(
        [str(python), "-m", "pip", "install", "-e", f".[{extras}]"], cwd=root, check=True
    )
    subprocess.run([str(python), "-m", "pytest", "-v"], cwd=root, check=True)
    if shutil.which("dot") is None:
        print("Pour dessiner : installer Graphviz, ajouter bin au PATH et rouvrir le terminal.")
        print("Site officiel : https://graphviz.org/download/")
    print("Installation terminée. Python du projet :", python)
    if args.notebook:
        print("Ouvrir Jupyter :", python, "-m jupyterlab examples/")


if __name__ == "__main__":
    main()
