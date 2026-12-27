"""Images de demonstration avec un nombre d'objets connu a l'avance."""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np

RACINE = Path(__file__).resolve().parents[1]
DOSSIER = RACINE / "data" / "images"


def _fond(h: int, w: int, couleur: tuple[int, int, int]) -> np.ndarray:
    return np.full((h, w, 3), couleur, np.uint8)


def formes_separees() -> tuple[np.ndarray, int]:
    img = _fond(480, 720, (236, 236, 232))
    objets = [
        ("rect", (36, 58, 140, 130), (40, 70, 190)),
        ("circle", (250, 128, 52), (30, 150, 60)),
        ("rect", (330, 62, 68, 52), (90, 90, 20)),
        ("circle", (470, 122, 46), (20, 90, 200)),
        ("rect", (560, 54, 120, 92), (180, 60, 40)),
        ("tri", np.array([[70, 420], [165, 250], [250, 420]], np.int32), (50, 50, 50)),
        ("circle", (360, 340, 58), (160, 40, 140)),
        ("rect", (470, 280, 130, 100), (40, 140, 180)),
        ("circle", (650, 390, 38), (70, 40, 160)),
    ]
    for kind, geom, color in objets:
        if kind == "rect":
            x, y, w, h = geom
            cv2.rectangle(img, (x, y), (x + w, y + h), color, -1)
        elif kind == "circle":
            cx, cy, r = geom
            cv2.circle(img, (cx, cy), r, color, -1)
        else:
            cv2.fillPoly(img, [geom], color)
    return img, len(objets)


def pieces() -> tuple[np.ndarray, int]:
    rng = np.random.default_rng(17)
    img = _fond(520, 720, (214, 206, 188))
    centres = [
        (90, 90),
        (220, 80),
        (360, 100),
        (510, 85),
        (640, 110),
        (130, 250),
        (280, 240),
        (430, 260),
        (580, 250),
        (100, 410),
        (250, 400),
        (400, 420),
        (550, 405),
        (670, 390),
    ]
    for i, (cx, cy) in enumerate(centres):
        r = int(rng.integers(28, 40))
        teinte = int(rng.integers(40, 90))
        couleur = (teinte, teinte + 20, teinte + 55)
        cv2.circle(img, (cx, cy), r, couleur, -1)
        cv2.circle(img, (cx, cy), r, (teinte - 10, teinte + 5, teinte + 30), 2)
        # reflet leger, sans casser le seuillage
        cv2.circle(img, (cx - r // 3, cy - r // 3), max(4, r // 6), (min(255, couleur[0] + 50), min(255, couleur[1] + 50), min(255, couleur[2] + 40)), -1)
    return img, len(centres)


def bruit_et_trous() -> tuple[np.ndarray, int]:
    img = _fond(480, 720, (242, 242, 242))
    centres = [(120, 140, 58), (300, 130, 70), (500, 150, 52), (180, 340, 64), (400, 330, 74), (600, 340, 50)]
    for cx, cy, r in centres:
        cv2.circle(img, (cx, cy), r, (35, 35, 40), -1)
        # trou interieur : la fermeture doit le reboucher, sinon on compte trop de contours internes
        # avec RETR_EXTERNAL le trou ne cree pas un 2e objet, mais il casse parfois le contour.
        cv2.circle(img, (cx, cy), max(8, r // 5), (242, 242, 242), -1)

    rng = np.random.default_rng(4)
    n = 900
    ys = rng.integers(0, img.shape[0], n)
    xs = rng.integers(0, img.shape[1], n)
    img[ys, xs] = (20, 20, 20)
    # petites taches
    for _ in range(40):
        x = int(rng.integers(0, img.shape[1] - 6))
        y = int(rng.integers(0, img.shape[0] - 6))
        cv2.circle(img, (x, y), int(rng.integers(1, 4)), (15, 15, 15), -1)
    return img, len(centres)


def objets_sombres() -> tuple[np.ndarray, int]:
    img = _fond(460, 700, (228, 224, 214))
    pieces_sombres = [
        ((80, 80), (70, 110)),
        ((220, 70), (90, 80)),
        ((400, 90), (110, 70)),
        ((560, 60), (80, 120)),
        ((70, 260), (120, 90)),
        ((250, 250), (100, 100)),
        ((430, 270), (80, 80)),
        ((560, 260), (90, 110)),
        ((160, 390), (140, 40)),
        ((400, 400), (180, 35)),
    ]
    for (x, y), (w, h) in pieces_sombres:
        cv2.rectangle(img, (x, y), (x + w, y + h), (28, 32, 36), -1)
    return img, len(pieces_sombres)


def objets_clairs() -> tuple[np.ndarray, int]:
    img = _fond(460, 700, (36, 40, 46))
    formes = [
        ("c", (110, 120, 50)),
        ("c", (280, 100, 42)),
        ("c", (450, 130, 55)),
        ("c", (600, 110, 38)),
        ("r", (70, 260, 90, 80)),
        ("c", (250, 320, 48)),
        ("r", (360, 270, 100, 90)),
        ("c", (560, 320, 52)),
    ]
    for kind, g in formes:
        if kind == "c":
            cv2.circle(img, (g[0], g[1]), g[2], (230, 230, 220), -1)
        else:
            x, y, w, h = g
            cv2.rectangle(img, (x, y), (x + w, y + h), (220, 210, 80), -1)
    return img, len(formes)


def objets_touches() -> tuple[np.ndarray, int]:
    img = _fond(420, 700, (230, 228, 220))
    # 4 objets isoles + 3 paires collees = 10 objets reels, 7 blobs si on ne separe pas
    isolés = [(80, 90, 40), (80, 300, 42), (600, 100, 38), (610, 310, 44)]
    paires = [((230, 120), (300, 120), 38), ((250, 300), (322, 300), 40), ((450, 210), (522, 210), 36)]
    for cx, cy, r in isolés:
        cv2.circle(img, (cx, cy), r, (50, 70, 140), -1)
    for (c1, c2, r) in paires:
        cv2.circle(img, c1, r, (50, 70, 140), -1)
        cv2.circle(img, c2, r, (50, 70, 140), -1)
    return img, 10


def eclairage_inegal() -> tuple[np.ndarray, int]:
    """Petits objets sombres sur un fond dont la luminosite change de gauche a droite."""
    h, w = 480, 720
    img = _fond(h, w, (210, 210, 205))
    centres = [
        (80, 90),
        (200, 80),
        (330, 100),
        (470, 85),
        (610, 95),
        (110, 240),
        (250, 250),
        (400, 235),
        (540, 255),
        (670, 240),
        (150, 390),
        (320, 400),
        (500, 385),
    ]
    for cx, cy in centres:
        cv2.circle(img, (cx, cy), 28, (40, 45, 55), -1)

    yy, xx = np.mgrid[0:h, 0:w]
    gradient = (0.42 + 0.70 * (xx / w)).astype(np.float32)
    img = np.clip(img.astype(np.float32) * gradient[..., None], 0, 255).astype(np.uint8)
    return img, len(centres)


SCENES = {
    "01_formes_separees": formes_separees,
    "02_pieces": pieces,
    "03_bruit_et_trous": bruit_et_trous,
    "04_objets_sombres": objets_sombres,
    "05_objets_clairs": objets_clairs,
    "06_objets_touches": objets_touches,
    "07_eclairage_inegal": eclairage_inegal,
}


def generer() -> dict:
    DOSSIER.mkdir(parents=True, exist_ok=True)
    verite = {}
    for nom, fabrique in SCENES.items():
        image, compte = fabrique()
        chemin = DOSSIER / f"{nom}.png"
        cv2.imwrite(str(chemin), image)
        verite[nom] = {"fichier": chemin.name, "compte": compte}
    (RACINE / "data" / "verite.json").write_text(json.dumps(verite, indent=2), encoding="utf-8")
    return verite


if __name__ == "__main__":
    v = generer()
    for nom, info in v.items():
        print(f"{nom}: {info['compte']} objets -> {info['fichier']}")
