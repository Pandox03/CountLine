"""Detection et comptage d'objets par methodes classiques.

Chaine : gris -> flou -> seuillage -> morphologie -> contours -> filtre d'aire -> comptage.
Aucune IA, aucun modele pre-entraine : chaque etape se voit et s'explique.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

import cv2
import numpy as np

MethodeSeuil = Literal["manuel", "otsu", "adaptatif"]
Polarite = Literal["auto", "objets_clairs", "objets_sombres"]


CanalGris = Literal["luminance", "max_canaux"]


@dataclass
class Params:
    flou: int = 5
    canal: CanalGris = "luminance"
    methode: MethodeSeuil = "otsu"
    seuil: int = 127
    bloc_adaptatif: int = 35
    c_adaptatif: int = 5
    polarite: Polarite = "auto"
    morphologie: bool = True
    noyau: int = 5
    ouvertures: int = 1
    fermetures: int = 2
    boucher_trous: bool = True
    aire_min: int = 250
    aire_max: int = 0  # 0 = pas de plafond
    watershed: bool = False


@dataclass
class Objet:
    id: int
    aire: float
    perimetre: float
    centroide: tuple[int, int]
    boite: tuple[int, int, int, int]  # x, y, w, h
    circularite: float


@dataclass
class Resultat:
    compte: int
    objets: list[Objet]
    seuil_utilise: float | None
    polarite_appliquee: str
    etapes: dict[str, np.ndarray] = field(default_factory=dict)


def _impair(n: int, mini: int = 1) -> int:
    n = max(mini, int(n))
    return n if n % 2 == 1 else n + 1


def _gris(image: np.ndarray, canal: CanalGris = "luminance") -> np.ndarray:
    if image.ndim == 2:
        return image
    if canal == "max_canaux":
        # Garde un objet bleu fonce, souvent trop sombre en luminance.
        return np.max(image, axis=2)
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def _assurer_bgr(image: np.ndarray) -> np.ndarray:
    if image.ndim == 2:
        return cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    return image.copy()


def seuiller(gris: np.ndarray, params: Params) -> tuple[np.ndarray, float | None]:
    """Binarise l'image. Le blanc represente encore le fond OU l'objet : la polarite vient apres."""
    if params.methode == "manuel":
        seuil = float(params.seuil)
        _, binaire = cv2.threshold(gris, seuil, 255, cv2.THRESH_BINARY)
        return binaire, seuil

    if params.methode == "adaptatif":
        bloc = _impair(params.bloc_adaptatif, 3)
        binaire = cv2.adaptiveThreshold(
            gris,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            bloc,
            params.c_adaptatif,
        )
        return binaire, None

    seuil, binaire = cv2.threshold(gris, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return binaire, float(seuil)


def appliquer_polarite(binaire: np.ndarray, polarite: Polarite) -> tuple[np.ndarray, str]:
    """findContours cherche des zones blanches. On force donc les objets en blanc."""
    if polarite == "objets_clairs":
        return binaire, "objets_clairs"
    if polarite == "objets_sombres":
        return cv2.bitwise_not(binaire), "objets_sombres"

    # Auto : le fond occupe en general plus de pixels que les objets.
    blanc = int(np.count_nonzero(binaire))
    if blanc > binaire.size / 2:
        return cv2.bitwise_not(binaire), "objets_sombres"
    return binaire, "objets_clairs"


def boucher_trous(masque: np.ndarray) -> np.ndarray:
    """Remplit les trous internes. Un bord noir est ajoute pour que le fond parte toujours du bord."""
    padded = cv2.copyMakeBorder(masque, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0)
    flood = padded.copy()
    ff_mask = np.zeros((padded.shape[0] + 2, padded.shape[1] + 2), np.uint8)
    cv2.floodFill(flood, ff_mask, (0, 0), 255)
    flood = flood[1:-1, 1:-1]
    trous = cv2.bitwise_not(flood)
    return cv2.bitwise_or(masque, trous)


def morphologie(masque: np.ndarray, params: Params) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    k = _impair(params.noyau, 1)
    noyau = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    ouvert = cv2.morphologyEx(masque, cv2.MORPH_OPEN, noyau, iterations=max(0, params.ouvertures))
    ferme = cv2.morphologyEx(ouvert, cv2.MORPH_CLOSE, noyau, iterations=max(0, params.fermetures))
    if params.boucher_trous:
        ferme = boucher_trous(ferme)
    return ouvert, ferme, noyau


def _circularite(aire: float, perimetre: float) -> float:
    if perimetre <= 1e-6:
        return 0.0
    return float(4.0 * np.pi * aire / (perimetre * perimetre))


def extraire_objets(masque: np.ndarray, params: Params) -> list[Objet]:
    contours, _ = cv2.findContours(masque, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    objets: list[Objet] = []
    for cnt in contours:
        aire = float(cv2.contourArea(cnt))
        if aire < params.aire_min:
            continue
        if params.aire_max and aire > params.aire_max:
            continue
        peri = float(cv2.arcLength(cnt, True))
        m = cv2.moments(cnt)
        if m["m00"] == 0:
            cx, cy = 0, 0
        else:
            cx = int(m["m10"] / m["m00"])
            cy = int(m["m01"] / m["m00"])
        x, y, w, h = cv2.boundingRect(cnt)
        objets.append(
            Objet(
                id=0,
                aire=aire,
                perimetre=peri,
                centroide=(cx, cy),
                boite=(x, y, w, h),
                circularite=_circularite(aire, peri),
            )
        )

    # Numerotation stable : de haut en bas, puis de gauche a droite.
    objets.sort(key=lambda o: (o.centroide[1], o.centroide[0]))
    rangees: list[list[Objet]] = []
    for obj in objets:
        if rangees and abs(obj.centroide[1] - rangees[-1][0].centroide[1]) < 55:
            rangees[-1].append(obj)
        else:
            rangees.append([obj])
    objets = [obj for rangee in rangees for obj in sorted(rangee, key=lambda o: o.centroide[0])]
    for i, obj in enumerate(objets, start=1):
        obj.id = i
    return objets


def separer_watershed(image_bgr: np.ndarray, masque: np.ndarray) -> np.ndarray:
    """Separe des objets qui se touchent. Utile seulement quand les contours se collent."""
    noyau = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    sur = cv2.erode(masque, noyau, iterations=2)
    dist = cv2.distanceTransform(masque, cv2.DIST_L2, 5)
    # Un seuil trop bas fusionne les pics de deux objets colles.
    seuil_pic = 0.56 * dist.max() if dist.max() > 0 else 0
    _, pics = cv2.threshold(dist, seuil_pic, 255, 0)
    pics = np.uint8(pics)
    inconnus = cv2.subtract(masque, pics)
    _, marqueurs = cv2.connectedComponents(pics)
    marqueurs = marqueurs + 1
    marqueurs[inconnus == 255] = 0
    marqueurs = cv2.watershed(image_bgr, marqueurs)
    separe = np.zeros_like(masque)
    separe[marqueurs > 1] = 255
    # Si watershed a tout detruit, on garde le masque d'origine.
    if np.count_nonzero(separe) < 0.3 * np.count_nonzero(masque):
        return masque
    return separe


def annoter(image: np.ndarray, objets: list[Objet], masque: np.ndarray) -> np.ndarray:
    vis = _assurer_bgr(image)
    contours, _ = cv2.findContours(masque, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    # On ne dessine que les contours retenus : on refiltre par aire via les boites.
    retenus = []
    boites = {o.boite for o in objets}
    for cnt in contours:
        if cv2.boundingRect(cnt) in boites:
            retenus.append(cnt)
    cv2.drawContours(vis, retenus, -1, (40, 180, 70), 2)

    for obj in objets:
        x, y, w, h = obj.boite
        cv2.rectangle(vis, (x, y), (x + w, y + h), (30, 90, 220), 2)
        cx, cy = obj.centroide
        cv2.circle(vis, (cx, cy), 4, (0, 0, 220), -1)
        label = str(obj.id)
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
        if y - th - 8 >= 0:
            haut, texte_y = y - th - 8, y - 4
        else:
            haut, texte_y = y, y + th + 4
        cv2.rectangle(vis, (x, haut), (x + tw + 8, haut + th + 8), (30, 90, 220), -1)
        cv2.putText(
            vis,
            label,
            (x + 4, texte_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )

    return vis


def traiter(image: np.ndarray, params: Params | None = None) -> Resultat:
    params = params or Params()
    bgr = _assurer_bgr(image)
    gris = _gris(bgr, params.canal)

    kflou = _impair(params.flou, 1)
    flou = cv2.GaussianBlur(gris, (kflou, kflou), 0) if kflou > 1 else gris.copy()

    brut, seuil = seuiller(flou, params)
    masque, polarite = appliquer_polarite(brut, params.polarite)

    if params.morphologie:
        ouvert, propre, _ = morphologie(masque, params)
    else:
        ouvert, propre = masque.copy(), masque.copy()

    if params.watershed:
        propre = separer_watershed(bgr, propre)

    objets = extraire_objets(propre, params)
    annote = annoter(bgr, objets, propre)

    etapes = {
        "originale": bgr,
        "gris": gris,
        "flou": flou,
        "seuil_brut": brut,
        "masque": masque,
        "ouverture": ouvert,
        "morphologie": propre,
        "annote": annote,
    }
    return Resultat(
        compte=len(objets),
        objets=objets,
        seuil_utilise=seuil,
        polarite_appliquee=polarite,
        etapes=etapes,
    )


def panneau_etapes(resultat: Resultat) -> np.ndarray:
    """Assemble les etapes en une seule image lisible pour le rapport et la soutenance."""
    titres = [
        ("originale", "1. Originale"),
        ("gris", "2. Niveaux de gris"),
        ("flou", "3. Flou gaussien"),
        ("masque", "4. Seuillage"),
        ("ouverture", "5. Ouverture"),
        ("morphologie", "6. Fermeture"),
        ("annote", "7. Contours + comptage"),
    ]
    tuiles = []
    cible_w = 320
    for cle, titre in titres:
        img = resultat.etapes[cle]
        if img.ndim == 2:
            img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
        h, w = img.shape[:2]
        nh = int(h * (cible_w / w))
        img = cv2.resize(img, (cible_w, nh), interpolation=cv2.INTER_AREA)
        bandeau = np.full((34, cible_w, 3), 245, np.uint8)
        cv2.putText(bandeau, titre, (8, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (30, 30, 30), 1, cv2.LINE_AA)
        tuiles.append(np.vstack([bandeau, img]))

    # 4 + 3
    h = max(t.shape[0] for t in tuiles)
    tuiles = [
        cv2.copyMakeBorder(t, 0, h - t.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))
        for t in tuiles
    ]
    ligne1 = np.hstack(tuiles[:4])
    ligne2_imgs = tuiles[4:]
    while len(ligne2_imgs) < 4:
        ligne2_imgs.append(np.full_like(tuiles[0], 255))
    ligne2 = np.hstack(ligne2_imgs)
    return np.vstack([ligne1, ligne2])
