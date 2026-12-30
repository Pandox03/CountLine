"""Evalue le controle de kits sur les photos reelles annotees.

    python src/evaluer_kits.py
"""
from __future__ import annotations

import json
import sys
import time
from dataclasses import replace
from pathlib import Path

import cv2
import numpy as np

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from inspection import INCONNU, KITS, TYPES, Reglages, inspecter, verdict  # noqa: E402
from pipeline import Params, traiter  # noqa: E402

DOSSIER = RACINE / "data" / "kits"
SORTIE = RACINE / "data" / "resultats" / "kits"
MANQUEE = "manquee"


def charger() -> dict:
    return json.loads((DOSSIER / "verite.json").read_text(encoding="utf-8"))


def apparier(pieces, masque_gt: np.ndarray, classes: dict) -> list[tuple[str, str]]:
    """Associe chaque piece annotee a la detection qui la recouvre le plus (une seule fois chacune)."""
    etiq = np.zeros(masque_gt.shape, np.int32)
    for k, p in enumerate(pieces, 1):
        cv2.drawContours(etiq, [p.contour], -1, k, -1)
    verites, paires = [], []
    for valeur, nom in classes.items():
        n, comp = cv2.connectedComponents((masque_gt == int(valeur)).astype(np.uint8))
        for j in range(1, n):
            idx = len(verites)
            verites.append(nom)
            zone = comp == j
            recouvre = np.bincount(etiq[zone], minlength=len(pieces) + 1)
            for k in np.nonzero(recouvre[1:])[0] + 1:
                if recouvre[k] > 0.3 * zone.sum():
                    paires.append((int(recouvre[k]), idx, int(k)))
    pris_v, pris_d = {}, set()
    for _, idx, k in sorted(paires, reverse=True):
        if idx not in pris_v and k not in pris_d:
            pris_v[idx] = pieces[k - 1].type
            pris_d.add(k)
    return [(v, pris_v.get(i, MANQUEE)) for i, v in enumerate(verites)]


def evaluer(donnees: dict, reglages: Reglages, sauver: bool = False) -> dict:
    colonnes = [*TYPES, INCONNU, MANQUEE]
    confusion = {t: {c: 0 for c in colonnes} for t in TYPES}
    lignes, durees = [], []
    for nom, info in donnees["photos"].items():
        image = cv2.imread(str(DOSSIER / "photos" / f"{nom}.jpg"))
        debut = time.perf_counter()
        res = inspecter(image, reglages)
        durees.append(time.perf_counter() - debut)

        h, w = res.etapes["morphologie"].shape
        gt = cv2.imread(str(DOSSIER / "masques" / f"{nom}.png"), cv2.IMREAD_GRAYSCALE)
        gt = cv2.resize(gt, (w, h), interpolation=cv2.INTER_NEAREST)
        paires = apparier(res.pieces, gt, donnees["classes_masque"])
        for t in TYPES:
            # Deux pieces du meme type qui se touchent forment une seule zone dans le masque annote.
            manque = info["contenu"][t] - sum(v == t for v, _ in paires)
            paires += [(t, MANQUEE)] * max(0, manque)
        for v, d in paires:
            confusion[v][d] += 1

        cible = KITS[info["kit"]]["contenu"]
        attendu = verdict(info["contenu"], 0, cible)["statut"]
        obtenu = verdict(res.comptes, res.inconnus, cible)
        reel, trouve = sum(info["contenu"].values()), len(res.pieces)
        lignes.append({
            "photo": nom, "kit": info["kit"], "reel": reel, "trouve": trouve,
            "contenu_reel": info["contenu"], "contenu_trouve": res.comptes, "inconnus": res.inconnus,
            "exact": res.comptes == info["contenu"] and res.inconnus == 0,
            "verdict_attendu": attendu, "verdict": obtenu["statut"], "detail": obtenu["detail"],
            "seuil": res.seuil,
        })
        if sauver:
            cv2.imwrite(str(SORTIE / f"{nom}.jpg"), res.etapes["annote"], [cv2.IMWRITE_JPEG_QUALITY, 88])

    total = sum(sum(c.values()) for c in confusion.values())
    justes = sum(confusion[t][t] for t in TYPES)
    par_type = {}
    for t in TYPES:
        n = sum(confusion[t].values())
        predits = sum(l["contenu_trouve"][t] for l in lignes)
        par_type[t] = {"reel": n, "justes": confusion[t][t], "predits": predits,
                       "rappel": round(confusion[t][t] / n, 3) if n else 0,
                       "precision": round(confusion[t][t] / predits, 3) if predits else 0}
    return {
        "photos": len(lignes), "pieces": total, "justes": justes, "taux": round(justes / total, 3),
        "erreur_moyenne": round(float(np.mean([abs(l["trouve"] - l["reel"]) for l in lignes])), 2),
        "lots_exacts": sum(l["exact"] for l in lignes),
        "verdicts_justes": sum(l["verdict"] == l["verdict_attendu"] for l in lignes),
        "a_refaire": sum(l["verdict"] == "verifier" for l in lignes),
        "faux_conformes": sum(l["verdict"] == "ok" and l["verdict_attendu"] != "ok" for l in lignes),
        "temps_ms": round(1000 * float(np.mean(durees))),
        "par_type": par_type, "confusion": confusion, "lignes": lignes,
    }


def reference_simple(donnees: dict) -> dict:
    """Chaine d'origine (gris + Otsu) appliquee telle quelle aux memes photos."""
    erreurs = []
    for nom, info in donnees["photos"].items():
        image = cv2.imread(str(DOSSIER / "photos" / f"{nom}.jpg"))
        h, w = image.shape[:2]
        s = 1000 / max(h, w)
        image = cv2.resize(image, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA)
        r = traiter(image, Params(aire_min=round(0.0007 * image.shape[0] * image.shape[1])))
        erreurs.append(abs(r.compte - sum(info["contenu"].values())))
        if nom == "kit_07":
            cv2.imwrite(str(SORTIE / "base_kit_07.jpg"), r.etapes["morphologie"])
    return {"erreur_moyenne": round(float(np.mean(erreurs)), 2), "comptes_exacts": sum(e == 0 for e in erreurs)}


def panneau(nom: str) -> None:
    res = inspecter(cv2.imread(str(DOSSIER / "photos" / f"{nom}.jpg")))
    titres = [("originale", "1. Photo"), ("fond", "2. Fond estime"), ("ecart", "3. Ecart au fond"),
              ("seuil", "4. Seuillage"), ("morphologie", "5. Morphologie"), ("annote", "6. Contours et types")]
    tuiles = []
    for cle, titre in titres:
        img = res.etapes[cle]
        if img.ndim == 2:
            img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
        cv2.imwrite(str(SORTIE / f"{nom}_{cle}.jpg"), img)
        img = cv2.resize(img, (480, round(480 * img.shape[0] / img.shape[1])), interpolation=cv2.INTER_AREA)
        bande = np.full((40, 480, 3), 255, np.uint8)
        cv2.putText(bande, titre, (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (40, 30, 20), 2, cv2.LINE_AA)
        tuiles.append(cv2.copyMakeBorder(np.vstack([bande, img]), 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=(255, 255, 255)))
    cv2.imwrite(str(SORTIE / "panneau.jpg"), np.vstack([np.hstack(tuiles[:3]), np.hstack(tuiles[3:])]))


def main() -> None:
    SORTIE.mkdir(parents=True, exist_ok=True)
    donnees = charger()
    base = Reglages()
    bilan = evaluer(donnees, base, sauver=True)
    cles = ("taux", "erreur_moyenne", "lots_exacts", "verdicts_justes")
    variantes = {
        "complete": bilan,
        "sans_correction": evaluer(donnees, replace(base, correction=False)),
        "sans_morphologie": evaluer(donnees, replace(base, morphologie=False)),
    }
    bilan["variantes"] = {k: {c: v[c] for c in cles} for k, v in variantes.items()}
    bilan["chaine_simple"] = reference_simple(donnees)
    sans = inspecter(cv2.imread(str(DOSSIER / "photos" / "kit_07.jpg")), replace(base, correction=False))
    cv2.imwrite(str(SORTIE / "kit_07_sans_correction.jpg"), sans.etapes["morphologie"])
    panneau("kit_07")
    (SORTIE / "evaluation.json").write_text(json.dumps(bilan, indent=2, ensure_ascii=False), encoding="utf-8")

    for l in bilan["lignes"]:
        print(f"{l['photo']}  reel={l['reel']:2d} trouve={l['trouve']:2d}  {l['verdict_attendu']:>2} -> {l['verdict']:8} {l['detail']}")
    print(f"\nPieces bien reconnues : {bilan['justes']}/{bilan['pieces']} ({bilan['taux']:.1%})")
    print(f"Erreur moyenne : {bilan['erreur_moyenne']} piece/photo | lots exacts : {bilan['lots_exacts']}/{bilan['photos']}")
    print(f"Verdicts justes : {bilan['verdicts_justes']} | a refaire : {bilan['a_refaire']} | faux conformes : {bilan['faux_conformes']}")
    print(f"Temps moyen : {bilan['temps_ms']} ms")
    for t, v in bilan["par_type"].items():
        print(f"  {t:11} {v}")
    for k, v in bilan["variantes"].items():
        print(f"  {k:17} {v}")
    print(f"  chaine simple     {bilan['chaine_simple']}")


if __name__ == "__main__":
    main()
