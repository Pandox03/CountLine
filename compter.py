"""Compte les objets d'une image et enregistre le resultat annote.

    python compter.py data/images/02_pieces.png
    python compter.py photo.jpg --methode adaptatif --watershed
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2

RACINE = Path(__file__).resolve().parent
sys.path.insert(0, str(RACINE / "src"))

from pipeline import Params, traiter  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Detection et comptage d'objets (methodes classiques)")
    parser.add_argument("image", type=Path)
    parser.add_argument("--methode", choices=["otsu", "manuel", "adaptatif"], default="otsu")
    parser.add_argument("--seuil", type=int, default=127)
    parser.add_argument("--polarite", choices=["auto", "objets_sombres", "objets_clairs"], default="auto")
    parser.add_argument("--canal", choices=["luminance", "max_canaux"], default="luminance")
    parser.add_argument("--aire-min", type=int, default=250)
    parser.add_argument("--sans-morpho", action="store_true")
    parser.add_argument("--watershed", action="store_true")
    parser.add_argument("--sortie", type=Path, default=None)
    args = parser.parse_args()

    image = cv2.imread(str(args.image))
    if image is None:
        raise SystemExit(f"Impossible de lire {args.image}")

    params = Params(
        methode=args.methode,
        seuil=args.seuil,
        polarite=args.polarite,
        canal=args.canal,
        aire_min=args.aire_min,
        morphologie=not args.sans_morpho,
        watershed=args.watershed,
    )
    resultat = traiter(image, params)
    sortie = args.sortie or args.image.with_name(args.image.stem + "_compte.jpg")
    cv2.imwrite(str(sortie), resultat.etapes["annote"])
    print(f"{resultat.compte} objet(s)")
    print(f"seuil={resultat.seuil_utilise}  polarite={resultat.polarite_appliquee}")
    print(f"resultat -> {sortie}")


if __name__ == "__main__":
    main()
