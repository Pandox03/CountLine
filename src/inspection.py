"""Controle d'un kit de visserie sur une photo reelle.

Chaine : redimensionnement -> estimation du fond -> ecart au fond -> seuillage
-> morphologie -> contours -> mesures de forme -> type de piece -> verdict du kit.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

from pipeline import boucher_trous

TAILLE = 1000  # plus grand cote apres redimensionnement

TYPES = {
    "vis_courte": {"nom": "Vis courte", "un": "vis courte", "plusieurs": "vis courtes", "manque": "manquante", "couleur": (200, 110, 20)},
    "vis_longue": {"nom": "Vis longue", "un": "vis longue", "plusieurs": "vis longues", "manque": "manquante", "couleur": (170, 50, 140)},
    "rondelle": {"nom": "Rondelle", "un": "rondelle", "plusieurs": "rondelles", "manque": "manquante", "couleur": (60, 150, 20)},
}
INCONNU = "a_verifier"
COULEUR_INCONNU = (30, 30, 220)

KITS = {
    "montage": {"nom": "Kit de montage", "contenu": {"vis_courte": 6, "vis_longue": 0, "rondelle": 6}},
    "fixation": {"nom": "Kit de fixation", "contenu": {"vis_courte": 6, "vis_longue": 5, "rondelle": 6}},
    "charniere": {"nom": "Kit charnière", "contenu": {"vis_courte": 6, "vis_longue": 0, "rondelle": 4}},
    "structure": {"nom": "Kit structure", "contenu": {"vis_courte": 5, "vis_longue": 3, "rondelle": 6}},
}


@dataclass
class Reglages:
    correction: bool = True      # estime le fond localement
    seuil: int = 0               # 0 = automatique
    morphologie: bool = True
    aire_min: float = 0.0007     # fraction de la surface de l'image
    longueur_longue: int = 130   # px, sur une image ramenee a 1000 px


@dataclass
class Piece:
    id: int
    type: str
    aire: float
    longueur: float
    largeur: float
    allongement: float
    circularite: float
    solidite: float
    centre: tuple[int, int]
    boite: tuple[int, int, int, int]
    contour: np.ndarray = field(repr=False, default=None)


@dataclass
class Inspection:
    pieces: list[Piece]
    comptes: dict[str, int]
    inconnus: int
    seuil: float
    etapes: dict[str, np.ndarray]


def _noyau(n: int) -> np.ndarray:
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))


def redimensionner(image: np.ndarray) -> np.ndarray:
    if image.ndim == 2:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    h, w = image.shape[:2]
    s = TAILLE / max(h, w)
    mode = cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC
    return cv2.resize(image, (max(8, round(w * s)), max(8, round(h * s))), interpolation=mode)


def estimer_fond(image: np.ndarray, correction: bool = True) -> np.ndarray:
    """Fond sans les pieces. Un median large sur l'image reduite efface les pieces et garde l'eclairage."""
    if not correction:
        couleur = np.median(image.reshape(-1, 3), axis=0).astype(np.uint8)
        return np.full_like(image, couleur)
    h, w = image.shape[:2]
    petit = cv2.resize(image, (max(1, w // 8), max(1, h // 8)), interpolation=cv2.INTER_AREA)
    fond = cv2.medianBlur(petit, 31)
    fond = cv2.GaussianBlur(fond, (0, 0), 4)
    return cv2.resize(fond, (w, h), interpolation=cv2.INTER_CUBIC)


def ecart_au_fond(image: np.ndarray, fond: np.ndarray) -> np.ndarray:
    """Plus grand ecart parmi les trois canaux : une piece sombre ou brillante ressort."""
    return cv2.absdiff(image, fond).max(axis=2)


def seuil_auto(ecart: np.ndarray) -> float:
    """Moitie du seuil d'Otsu, pour garder les pieces peu contrastees. Plancher au-dessus du bruit du fond."""
    otsu, _ = cv2.threshold(ecart, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    plancher = max(12.0, 4.0 * float(np.median(ecart)))
    return float(min(max(0.5 * otsu, plancher), 60.0))


def nettoyer(masque: np.ndarray) -> np.ndarray:
    ouvert = cv2.morphologyEx(masque, cv2.MORPH_OPEN, _noyau(3))
    ferme = cv2.morphologyEx(ouvert, cv2.MORPH_CLOSE, _noyau(7))
    plein = boucher_trous(ferme)
    return cv2.morphologyEx(plein, cv2.MORPH_OPEN, _noyau(5))


def mesurer(contour: np.ndarray) -> dict:
    aire = float(cv2.contourArea(contour))
    (_, _), (w, h), _ = cv2.minAreaRect(contour)
    longueur, largeur = max(w, h), max(1.0, min(w, h))
    enveloppe = cv2.convexHull(contour)
    aire_env = max(1.0, float(cv2.contourArea(enveloppe)))
    peri_env = max(1.0, float(cv2.arcLength(enveloppe, True)))
    return {
        "aire": aire,
        "longueur": float(longueur),
        "largeur": float(largeur),
        "allongement": float(longueur / largeur),
        "circularite": float(min(1.0, 4 * np.pi * aire_env / peri_env**2)),
        "solidite": float(min(1.0, aire / aire_env)),
    }


def _est_ronde(m: dict) -> bool:
    return m["allongement"] < 1.3 and m["circularite"] > 0.88


def _suspect(m: dict, r: Reglages) -> bool:
    """Forme tres creusee ou trop grande pour une seule piece : souvent deux pieces collees."""
    if m["solidite"] < 0.75:
        return True
    return m["aire"] > 0.75 * r.longueur_longue**2 and not _est_ronde(m)


def classer(m: dict, r: Reglages) -> str:
    if _est_ronde(m):
        return "rondelle"
    if _suspect(m, r):
        return INCONNU
    if m["allongement"] < 1.25:
        return INCONNU
    return "vis_longue" if m["longueur"] >= r.longueur_longue else "vis_courte"


def _ordonner(pieces: list[Piece]) -> list[Piece]:
    pieces.sort(key=lambda p: (p.centre[1], p.centre[0]))
    rangees: list[list[Piece]] = []
    for p in pieces:
        if rangees and abs(p.centre[1] - rangees[-1][0].centre[1]) < 90:
            rangees[-1].append(p)
        else:
            rangees.append([p])
    ordre = [p for r in rangees for p in sorted(r, key=lambda p: p.centre[0])]
    for i, p in enumerate(ordre, 1):
        p.id = i
    return ordre


def annoter(image: np.ndarray, pieces: list[Piece]) -> np.ndarray:
    vis = image.copy()
    voile = image.copy()
    for p in pieces:
        cv2.drawContours(voile, [p.contour], -1, TYPES.get(p.type, {}).get("couleur", COULEUR_INCONNU), -1)
    vis = cv2.addWeighted(voile, 0.18, vis, 0.82, 0)
    H, W = vis.shape[:2]
    for p in pieces:
        couleur = TYPES.get(p.type, {}).get("couleur", COULEUR_INCONNU)
        cv2.drawContours(vis, [p.contour], -1, couleur, 3, cv2.LINE_AA)
        texte = str(p.id) if p.type != INCONNU else f"{p.id} ?"
        (tw, th), _ = cv2.getTextSize(texte, cv2.FONT_HERSHEY_SIMPLEX, 0.65, 2)
        _, y, _, _ = p.boite
        x = int(p.contour[p.contour[:, 0, 1].argmin(), 0, 0]) - tw // 2
        bx = min(max(0, x), W - tw - 12)
        by = y - th - 12 if y - th - 12 >= 0 else min(H - th - 10, y + 2)
        cv2.rectangle(vis, (bx, by), (bx + tw + 10, by + th + 10), couleur, -1)
        cv2.putText(vis, texte, (bx + 5, by + th + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2, cv2.LINE_AA)
    return vis


def inspecter(image: np.ndarray, r: Reglages | None = None) -> Inspection:
    r = r or Reglages()
    img = redimensionner(image)
    flou = cv2.GaussianBlur(img, (5, 5), 0)
    fond = estimer_fond(flou, r.correction)
    ecart = ecart_au_fond(flou, fond)
    seuil = float(r.seuil) if r.seuil else seuil_auto(ecart)
    _, brut = cv2.threshold(ecart, seuil, 255, cv2.THRESH_BINARY)
    masque = nettoyer(brut) if r.morphologie else brut

    aire_min = r.aire_min * masque.size
    contours, _ = cv2.findContours(masque, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    retenus = [c for c in contours if cv2.contourArea(c) >= aire_min]

    pieces = []
    for c in retenus:
        m = mesurer(c)
        x, y, w, h = cv2.boundingRect(c)
        mo = cv2.moments(c)
        centre = (int(mo["m10"] / mo["m00"]), int(mo["m01"] / mo["m00"])) if mo["m00"] else (x + w // 2, y + h // 2)
        pieces.append(Piece(0, classer(m, r), centre=centre, boite=(x, y, w, h), contour=c, **m))
    pieces = _ordonner(pieces)

    comptes = {t: sum(p.type == t for p in pieces) for t in TYPES}
    etapes = {
        "originale": img,
        "fond": fond,
        "ecart": cv2.normalize(ecart, None, 0, 255, cv2.NORM_MINMAX),
        "seuil": brut,
        "morphologie": masque,
        "annote": annoter(img, pieces),
    }
    return Inspection(pieces, comptes, sum(p.type == INCONNU for p in pieces), seuil, etapes)


def _quantite(n: int, t: str) -> str:
    return f"{n} {TYPES[t]['un'] if n == 1 else TYPES[t]['plusieurs']}"


def verdict(comptes: dict[str, int], inconnus: int, attendu: dict[str, int] | None) -> dict:
    """Compare le contenu trouve a la composition du kit."""
    lignes, ecarts = [], []
    for t, info in TYPES.items():
        trouve = comptes.get(t, 0)
        cible = None if attendu is None else int(attendu.get(t, 0))
        diff = None if cible is None else trouve - cible
        lignes.append({"type": t, "nom": info["nom"], "attendu": cible, "trouve": trouve, "ecart": diff})
        if diff and diff < 0:
            n = -diff
            ecarts.append(f"{_quantite(n, t)} {info['manque']}{'s' if n > 1 else ''}")
        elif diff and diff > 0:
            ecarts.append(f"{_quantite(diff, t)} en trop")

    total = sum(comptes.values()) + inconnus
    doute = f"{inconnus} forme{'s' if inconnus > 1 else ''} non reconnue{'s' if inconnus > 1 else ''}"
    if total == 0:
        statut, titre, detail = "vide", "Aucune pièce détectée", "Vérifiez le cadrage et le contraste avec le fond."
    elif attendu is None:
        statut, titre = "libre", "Inventaire libre"
        detail = ", ".join(_quantite(comptes[t], t) for t in TYPES if comptes.get(t))
        if inconnus:
            detail = f"{detail}, {doute}" if detail else doute
    elif inconnus:
        statut, titre = "verifier", "Contrôle à refaire"
        detail = f"{doute}. Séparez les pièces qui se touchent et reprenez la photo."
    elif ecarts:
        statut, titre, detail = "ko", "Kit non conforme", ", ".join(ecarts).capitalize() + "."
    else:
        statut, titre, detail = "ok", "Kit conforme", "Toutes les pièces sont présentes."
    return {"statut": statut, "titre": titre, "detail": detail, "lignes": lignes, "ecarts": ecarts}
