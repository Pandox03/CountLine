"""Construit docs/Soutenance_Detection_Comptage.pptx dans le style EMSI."""
from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).resolve().parent / "presentation" / "build_slides.py"), run_name="__main__")
