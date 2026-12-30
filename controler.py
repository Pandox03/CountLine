"""Controle un kit de visserie depuis le terminal.

    python controler.py data/kits/photos/kit_07.jpg --kit structure
    python controler.py photo.jpg --attendu 6 0 4
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

RACINE = Path(__file__).resolve().parent
sys.path.insert(0, str(RACINE / "src"))

from inspection import KITS, TYPES, Reglages, inspecter, verdict  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Controle d'un kit de visserie")
    parser.add_argument("image", type=Path)
    groupe = parser.add_mutually_exclusive_group()
    groupe.add_argument("--kit", choices=list(KITS), help="kit predefini ; sans kit, inventaire libre")
    groupe.add_argument("--attendu", type=int, nargs=3, metavar=("COURTES", "LONGUES", "RONDELLES"))
    parser.add_argument("--longueur", type=int, default=130, help="longueur minimale d'une vis longue (px sur 1000)")
    parser.add_argument("--sortie", type=Path, default=None)
    args = parser.parse_args()

    if not args.image.is_file():
        raise SystemExit(f"Fichier introuvable : {args.image}")
    image = cv2.imdecode(np.fromfile(args.image, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise SystemExit(f"Impossible de lire {args.image}")

    attendu = KITS[args.kit]["contenu"] if args.kit else dict(zip(TYPES, args.attendu)) if args.attendu else None
    res = inspecter(image, Reglages(longueur_longue=args.longueur))
    v = verdict(res.comptes, res.inconnus, attendu)

    sortie = args.sortie or args.image.with_name(args.image.stem + "_controle.jpg")
    cv2.imencode(".jpg", res.etapes["annote"])[1].tofile(sortie)
    sys.stdout.reconfigure(errors="replace")
    print(f"{v['titre']} : {v['detail']}")
    for l in v["lignes"]:
        cible = "" if l["attendu"] is None else f" / {l['attendu']}"
        print(f"  {l['nom']:12} {l['trouve']}{cible}")
    print(f"resultat -> {sortie}")


if __name__ == "__main__":
    main()
