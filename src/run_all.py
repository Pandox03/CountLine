"""Genere les images, lance le pipeline, sauve les panneaux et le tableau de scores."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from generate_samples import generer  # noqa: E402
from pipeline import Params, panneau_etapes, traiter  # noqa: E402

RESULTATS = RACINE / "data" / "resultats"


def params_pour(nom: str) -> Params:
    p = Params()
    if nom == "02_pieces":
        p.aire_min = 400
        p.noyau = 5
    elif nom == "03_bruit_et_trous":
        p.aire_min = 400
        p.noyau = 7
        p.ouvertures = 2
        p.fermetures = 2
    elif nom == "05_objets_clairs":
        p.polarite = "objets_clairs"
        p.aire_min = 300
    elif nom == "06_objets_touches":
        p.aire_min = 400
        p.watershed = False
    elif nom == "07_eclairage_inegal":
        p.methode = "adaptatif"
        p.bloc_adaptatif = 51
        p.c_adaptatif = 8
        p.aire_min = 200
        p.noyau = 5
        p.polarite = "objets_sombres"
    elif nom == "04_objets_sombres":
        p.aire_min = 400
    return p


def comparer_seuils(image: np.ndarray, base: Params) -> np.ndarray:
    tuiles = []
    for methode, titre in [("manuel", "Seuil manuel 127"), ("otsu", "Otsu"), ("adaptatif", "Adaptatif")]:
        p = Params(**{**base.__dict__, "methode": methode})
        r = traiter(image, p)
        vis = r.etapes["morphologie"]
        vis = cv2.cvtColor(vis, cv2.COLOR_GRAY2BGR)
        vis = cv2.resize(vis, (360, 240))
        bande = np.full((36, 360, 3), 245, np.uint8)
        cv2.putText(bande, f"{titre}  |  n={r.compte}", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (20, 20, 20), 1, cv2.LINE_AA)
        tuiles.append(np.vstack([bande, vis]))
    return np.hstack(tuiles)


def comparer_morpho(image: np.ndarray, base: Params) -> np.ndarray:
    # Aire min basse : sans ouverture, le bruit devient des "objets".
    sans = traiter(image, Params(**{**base.__dict__, "morphologie": False, "aire_min": 8, "boucher_trous": False}))
    avec = traiter(image, Params(**{**base.__dict__, "aire_min": 8}))
    tuiles = []
    for r, titre in [
        (sans, f"Sans morphologie  n={sans.compte}"),
        (avec, f"Ouverture + fermeture  n={avec.compte}"),
    ]:
        masque = cv2.cvtColor(r.etapes["morphologie"], cv2.COLOR_GRAY2BGR)
        vis = cv2.resize(masque, (420, 280))
        bande = np.full((36, 420, 3), 245, np.uint8)
        cv2.putText(bande, titre, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (20, 20, 20), 1, cv2.LINE_AA)
        tuiles.append(np.vstack([bande, vis]))
    return np.hstack(tuiles)


def main() -> None:
    RESULTATS.mkdir(parents=True, exist_ok=True)
    verite = generer()
    scores = []

    for nom, info in verite.items():
        image = cv2.imread(str(RACINE / "data" / "images" / info["fichier"]))
        params = params_pour(nom)
        resultat = traiter(image, params)
        panneau = panneau_etapes(resultat)
        cv2.imwrite(str(RESULTATS / f"{nom}_panneau.jpg"), panneau)
        cv2.imwrite(str(RESULTATS / f"{nom}_annote.jpg"), resultat.etapes["annote"])
        cv2.imwrite(str(RESULTATS / f"{nom}_masque.jpg"), resultat.etapes["morphologie"])

        scores.append(
            {
                "scene": nom,
                "attendu": info["compte"],
                "trouve": resultat.compte,
                "ok": resultat.compte == info["compte"],
                "seuil": resultat.seuil_utilise,
                "polarite": resultat.polarite_appliquee,
                "methode": params.methode,
                "watershed": params.watershed,
            }
        )
        print(
            f"{nom:24} attendu={info['compte']:2d}  trouve={resultat.compte:2d}  "
            f"seuil={resultat.seuil_utilise}  polarite={resultat.polarite_appliquee}"
        )

    # Comparaisons pedagogiques
    bruit = cv2.imread(str(RACINE / "data" / "images" / "03_bruit_et_trous.png"))
    cv2.imwrite(str(RESULTATS / "cmp_morphologie.jpg"), comparer_morpho(bruit, params_pour("03_bruit_et_trous")))

    inegal = cv2.imread(str(RACINE / "data" / "images" / "07_eclairage_inegal.png"))
    cv2.imwrite(str(RESULTATS / "cmp_seuils.jpg"), comparer_seuils(inegal, params_pour("07_eclairage_inegal")))

    touches = cv2.imread(str(RACINE / "data" / "images" / "06_objets_touches.png"))
    p_touch = params_pour("06_objets_touches")
    sans_w = traiter(touches, p_touch)
    avec_w = traiter(touches, Params(**{**p_touch.__dict__, "watershed": True}))
    cv2.imwrite(str(RESULTATS / "06_touches_sans_watershed.jpg"), sans_w.etapes["annote"])
    cv2.imwrite(str(RESULTATS / "06_touches_avec_watershed.jpg"), avec_w.etapes["annote"])
    print(f"touches sans watershed : {sans_w.compte}   avec watershed : {avec_w.compte}   attendu=10")

    # Image du cours, formes simples
    formes_tp = RACINE / "data" / "images" / "formes.png"
    if formes_tp.exists():
        img = cv2.imread(str(formes_tp))
        r = traiter(img, Params(aire_min=200, methode="otsu", polarite="objets_clairs"))
        cv2.imwrite(str(RESULTATS / "08_formes_tp_annote.jpg"), r.etapes["annote"])
        cv2.imwrite(str(RESULTATS / "08_formes_tp_panneau.jpg"), panneau_etapes(r))
        r_max = traiter(
            img,
            Params(aire_min=200, methode="otsu", polarite="objets_clairs", canal="max_canaux"),
        )
        cv2.imwrite(str(RESULTATS / "08_formes_tp_max_canaux.jpg"), r_max.etapes["annote"])
        print(f"formes.png luminance trouve={r.compte}   max_canaux trouve={r_max.compte}")

    (RESULTATS / "scores.json").write_text(json.dumps(scores, indent=2), encoding="utf-8")
    ok = sum(1 for s in scores if s["ok"])
    print(f"\nScenes exactes : {ok}/{len(scores)}")


if __name__ == "__main__":
    main()
