"""Routes du controle de kits, de l'historique et de l'evaluation."""
from __future__ import annotations

import base64
import io
import json
import time
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from flask import Blueprint, Response, abort, jsonify, render_template, request, send_file

import historique
from inspection import COULEUR_INCONNU, INCONNU, KITS, TYPES, Reglages, inspecter, verdict

RACINE = Path(__file__).resolve().parents[1]
DOSSIER = RACINE / "data" / "kits"
EVALUATION = RACINE / "data" / "resultats" / "kits" / "evaluation.json"
PHOTOS = json.loads((DOSSIER / "verite.json").read_text(encoding="utf-8"))["photos"]

bp = Blueprint("kits", __name__)


def _hex(bgr) -> str:
    b, g, r = bgr
    return f"#{r:02x}{g:02x}{b:02x}"


COULEURS = {**{t: _hex(i["couleur"]) for t, i in TYPES.items()}, INCONNU: _hex(COULEUR_INCONNU)}


def _jpeg(img: np.ndarray, q: int = 85) -> bytes:
    return cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, q])[1].tobytes()


def _entier(nom: str, defaut: int, mini: int, maxi: int) -> int:
    try:
        return max(mini, min(maxi, int(float(request.form.get(nom, defaut)))))
    except (ValueError, OverflowError):
        return defaut


def _actif(nom: str) -> bool:
    return request.form.get(nom, "true").lower() in {"1", "true", "on"}


def _analyser():
    """Lit la requete et lance le controle. Renvoie (donnees, None) ou (None, erreur)."""
    fichier = request.files.get("fichier")
    if fichier and fichier.filename:
        brut = np.frombuffer(fichier.read(), np.uint8)
        image = cv2.imdecode(brut, cv2.IMREAD_COLOR) if brut.size else None
        source = Path(fichier.filename).stem
    else:
        pid = request.form.get("photo", "")
        image = cv2.imread(str(DOSSIER / "photos" / f"{pid}.jpg")) if pid in PHOTOS else None
        source = PHOTOS.get(pid, {}).get("titre", "")
    if image is None:
        return None, (jsonify({"erreur": "Image illisible. Utilisez une photo JPG ou PNG."}), 400)

    kit = request.form.get("kit", "libre")
    if kit in KITS:
        nom_kit, attendu = KITS[kit]["nom"], KITS[kit]["contenu"]
    elif kit == "perso":
        nom_kit, attendu = "Kit personnalisé", {t: _entier(f"q_{t}", 0, 0, 99) for t in TYPES}
    else:
        nom_kit, attendu = "Inventaire libre", None

    reglages = Reglages(
        correction=_actif("correction"),
        morphologie=_actif("morphologie"),
        seuil=_entier("seuil", 0, 0, 120),
        aire_min=_entier("aire_min", 7, 1, 50) / 10000,
        longueur_longue=_entier("longueur", 130, 60, 400),
    )
    debut = time.perf_counter()
    res = inspecter(image, reglages)
    duree = round(1000 * (time.perf_counter() - debut))
    return {"res": res, "v": verdict(res.comptes, res.inconnus, attendu), "kit": nom_kit,
            "source": source, "duree": duree}, None


@bp.get("/")
def page_controle():
    return render_template("controle.html", page="controle")


@bp.get("/historique")
def page_historique():
    return render_template("historique.html", page="historique")


@bp.get("/performance")
def page_performance():
    bilan = json.loads(EVALUATION.read_text(encoding="utf-8")) if EVALUATION.exists() else None
    return render_template("performance.html", page="performance", b=bilan, types=TYPES, kits=KITS,
                           photos=PHOTOS, statuts=historique.STATUTS, couleurs=COULEURS)


@bp.get("/api/kits")
def api_kits():
    return jsonify({
        "kits": [{"id": k, **v} for k, v in KITS.items()],
        "types": [{"id": t, "nom": i["nom"], "couleur": COULEURS[t]} for t, i in TYPES.items()],
        "photos": [{"id": k, "titre": v["titre"], "kit": v["kit"], "kit_nom": KITS[v["kit"]]["nom"]} for k, v in PHOTOS.items()],
        "couleur_inconnu": COULEURS[INCONNU],
    })


@lru_cache(maxsize=32)
def _vignette(pid: str) -> bytes:
    img = cv2.imread(str(DOSSIER / "photos" / f"{pid}.jpg"))
    h, w = img.shape[:2]
    return _jpeg(cv2.resize(img, (160, round(160 * h / w)), interpolation=cv2.INTER_AREA))


@bp.get("/kits/vignette/<pid>")
def vignette(pid):
    if pid not in PHOTOS:
        abort(404)
    return send_file(io.BytesIO(_vignette(pid)), mimetype="image/jpeg", max_age=3600)


@bp.post("/api/controler")
def api_controler():
    a, err = _analyser()
    if err:
        return err
    res = a["res"]
    return jsonify({
        **a["v"], "kit": a["kit"], "source": a["source"], "duree": a["duree"],
        "total": len(res.pieces), "inconnus": res.inconnus, "seuil": round(res.seuil),
        "images": {k: "data:image/jpeg;base64," + base64.b64encode(_jpeg(v)).decode() for k, v in res.etapes.items()},
        "pieces": [{"id": p.id, "type": p.type, "nom": TYPES[p.type]["nom"] if p.type in TYPES else "Non reconnue",
                    "couleur": COULEURS[p.type], "longueur": round(p.longueur), "allongement": round(p.allongement, 2),
                    "circularite": round(p.circularite, 2), "solidite": round(p.solidite, 2)} for p in res.pieces],
    })


@bp.post("/api/historique")
def api_enregistrer():
    a, err = _analyser()
    if err:
        return err
    lot = (request.form.get("lot") or "").strip()[:60] or a["source"][:60]
    cid = historique.enregistrer(lot, a["kit"], a["v"], a["res"].inconnus, _jpeg(a["res"].etapes["annote"]))
    return jsonify({"id": cid}), 201


@bp.get("/api/historique")
def api_historique():
    return jsonify(historique.lister())


@bp.delete("/api/historique/<int:cid>")
def api_supprimer(cid):
    if not historique.supprimer(cid):
        abort(404)
    return jsonify({"ok": True})


def _controle(cid: int) -> dict:
    c = historique.lire(cid)
    if c is None:
        abort(404)
    return c


@bp.get("/historique/<int:cid>.jpg")
def image_controle(cid):
    return send_file(io.BytesIO(_controle(cid)["image"]), mimetype="image/jpeg")


@bp.get("/historique/<int:cid>.pdf")
def pdf_controle(cid):
    return send_file(io.BytesIO(historique.vers_pdf(_controle(cid))), mimetype="application/pdf",
                     as_attachment=True, download_name=f"controle_{cid}.pdf")


@bp.get("/historique.csv")
def csv_historique():
    return Response(historique.vers_csv(historique.lister()), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=historique_controles.csv"})
