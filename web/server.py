"""Interface de demonstration pour le projet de comptage d'objets.

    python web/server.py
"""
from __future__ import annotations

import base64
import sys
from pathlib import Path

import cv2
import numpy as np
from flask import Flask, jsonify, render_template, request, send_file

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from pipeline import Params, traiter  # noqa: E402

try:
    from web.kits import bp as kits_bp
except ImportError:  # lancement direct : python web/server.py
    from kits import bp as kits_bp

IMAGES = RACINE / "data" / "images"
TP_FORMES = IMAGES / "formes.png"

SCENES = [
    {
        "id": "01_formes_separees",
        "titre": "Formes",
        "sous": "lot de formes",
        "attendu": 9,
        "preset": {"methode": "otsu", "morphologie": True, "aire_min": 250, "polarite": "auto"},
    },
    {
        "id": "02_pieces",
        "titre": "Pièces",
        "sous": "plateau de pièces",
        "attendu": 14,
        "preset": {"methode": "otsu", "morphologie": True, "aire_min": 400, "polarite": "auto"},
    },
    {
        "id": "03_bruit_et_trous",
        "titre": "Bruit",
        "sous": "fond texturé",
        "attendu": 6,
        "preset": {"methode": "otsu", "morphologie": True, "aire_min": 20, "noyau": 7, "polarite": "auto"},
    },
    {
        "id": "04_objets_sombres",
        "titre": "Objets sombres",
        "sous": "fond clair",
        "attendu": 10,
        "preset": {"methode": "otsu", "morphologie": True, "aire_min": 400, "polarite": "auto"},
    },
    {
        "id": "05_objets_clairs",
        "titre": "Objets clairs",
        "sous": "fond sombre",
        "attendu": 8,
        "preset": {"methode": "otsu", "morphologie": True, "aire_min": 300, "polarite": "objets_clairs"},
    },
    {
        "id": "07_eclairage_inegal",
        "titre": "Lumière inégale",
        "sous": "éclairage variable",
        "attendu": 13,
        "preset": {
            "methode": "adaptatif",
            "morphologie": True,
            "aire_min": 200,
            "polarite": "objets_sombres",
            "bloc_adaptatif": 51,
            "c_adaptatif": 8,
        },
    },
    {
        "id": "06_objets_touches",
        "titre": "Objets collés",
        "sous": "pièces en contact",
        "attendu": 10,
        "preset": {"methode": "otsu", "morphologie": True, "aire_min": 400, "polarite": "auto"},
    },
    {
        "id": "formes_tp",
        "titre": "Formes colorées",
        "sous": "contraste faible",
        "attendu": None,
        "preset": {"methode": "otsu", "morphologie": True, "aire_min": 200, "polarite": "objets_clairs"},
    },
]

app = Flask(
    __name__,
    template_folder=str(Path(__file__).parent / "templates"),
    static_folder=str(Path(__file__).parent / "static"),
)
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024
app.register_blueprint(kits_bp)


@app.errorhandler(413)
def trop_lourd(_):
    return jsonify({"erreur": "Image trop lourde (25 Mo maximum)."}), 413


def _chemin_scene(scene_id: str) -> Path | None:
    if scene_id == "formes_tp":
        return TP_FORMES if TP_FORMES.exists() else None
    chemin = IMAGES / f"{scene_id}.png"
    return chemin if chemin.exists() else None


def _encode(image: np.ndarray) -> str:
    if image.ndim == 2:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    ok, buf = cv2.imencode(".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
    if not ok:
        raise RuntimeError("encodage image impossible")
    return "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("ascii")


def _params_depuis(data: dict) -> Params:
    return Params(
        methode=data.get("methode", "otsu"),
        seuil=int(data.get("seuil", 127)),
        polarite=data.get("polarite", "auto"),
        canal=data.get("canal", "luminance"),
        morphologie=bool(data.get("morphologie", True)),
        noyau=int(data.get("noyau", 5)),
        aire_min=int(data.get("aire_min", 250)),
        watershed=bool(data.get("watershed", False)),
        bloc_adaptatif=int(data.get("bloc_adaptatif", 35)),
        c_adaptatif=int(data.get("c_adaptatif", 5)),
    )


@app.get("/laboratoire")
def index():
    return render_template("index.html")


@app.get("/api/scenes")
def api_scenes():
    scenes = []
    for scene in SCENES:
        if _chemin_scene(scene["id"]) is None:
            continue
        scenes.append({k: scene[k] for k in ("id", "titre", "sous", "attendu", "preset")})
    return jsonify(scenes)


@app.get("/vignette/<scene_id>")
def vignette(scene_id: str):
    chemin = _chemin_scene(scene_id)
    if chemin is None:
        return ("introuvable", 404)
    return send_file(chemin)


@app.post("/api/analyser")
def api_analyser():
    scene_id = request.form.get("scene_id", "")
    image = None
    if "fichier" in request.files and request.files["fichier"].filename:
        brut = np.frombuffer(request.files["fichier"].read(), np.uint8)
        image = cv2.imdecode(brut, cv2.IMREAD_COLOR)
    else:
        chemin = _chemin_scene(scene_id)
        if chemin is not None:
            image = cv2.imread(str(chemin))

    if image is None:
        return jsonify({"erreur": "Image illisible."}), 400

    data = {k: request.form.get(k) for k in request.form}
    for cle in ("morphologie", "watershed"):
        data[cle] = str(data.get(cle, "false")).lower() in {"1", "true", "on", "oui"}
    resultat = traiter(image, _params_depuis(data))

    return jsonify(
        {
            "compte": resultat.compte,
            "seuil": resultat.seuil_utilise,
            "polarite": resultat.polarite_appliquee,
            "images": {
                "originale": _encode(resultat.etapes["originale"]),
                "gris": _encode(resultat.etapes["gris"]),
                "seuil": _encode(resultat.etapes["masque"]),
                "morphologie": _encode(resultat.etapes["morphologie"]),
                "resultat": _encode(resultat.etapes["annote"]),
            },
            "objets": [
                {
                    "id": o.id,
                    "aire": round(o.aire),
                    "circularite": round(o.circularite, 2),
                }
                for o in resultat.objets
            ],
        }
    )


if __name__ == "__main__":
    print("Demo : http://127.0.0.1:5055")
    app.run(host="127.0.0.1", port=5055, debug=False)
