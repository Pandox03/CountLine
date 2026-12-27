"""Construit docs/Rapport_Detection_Comptage.pdf."""
from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).resolve().parent / "report" / "build_report.py"), run_name="__main__")
