"""Historique des controles (SQLite) et exports CSV / PDF."""
from __future__ import annotations

import csv
import io
import json
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from inspection import TYPES

BASE = Path(__file__).resolve().parents[1] / "data" / "historique.db"

STATUTS = {"ok": "Conforme", "ko": "Non conforme", "verifier": "À refaire", "libre": "Inventaire", "vide": "Vide"}


def _connexion() -> sqlite3.Connection:
    cx = sqlite3.connect(BASE)
    cx.row_factory = sqlite3.Row
    cx.execute("""CREATE TABLE IF NOT EXISTS controles (
        id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, lot TEXT, kit TEXT,
        statut TEXT, titre TEXT, detail TEXT, lignes TEXT, inconnus INTEGER, image BLOB)""")
    return cx


def _dict(row: sqlite3.Row) -> dict:
    d = dict(row)
    d["lignes"] = json.loads(d["lignes"])
    d["statut_nom"] = STATUTS.get(d["statut"], d["statut"])
    return d


def enregistrer(lot: str, kit: str, v: dict, inconnus: int, image: bytes) -> int:
    with closing(_connexion()) as cx, cx:
        cur = cx.execute(
            "INSERT INTO controles (date, lot, kit, statut, titre, detail, lignes, inconnus, image) VALUES (?,?,?,?,?,?,?,?,?)",
            (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), lot, kit, v["statut"], v["titre"], v["detail"],
             json.dumps(v["lignes"], ensure_ascii=False), inconnus, image),
        )
        return cur.lastrowid


def lister() -> list[dict]:
    with closing(_connexion()) as cx:
        rows = cx.execute("SELECT id, date, lot, kit, statut, titre, detail, lignes, inconnus FROM controles ORDER BY id DESC")
        return [_dict(r) for r in rows]


def lire(cid: int) -> dict | None:
    with closing(_connexion()) as cx:
        row = cx.execute("SELECT * FROM controles WHERE id = ?", (cid,)).fetchone()
        return _dict(row) if row else None


def supprimer(cid: int) -> bool:
    with closing(_connexion()) as cx, cx:
        return cx.execute("DELETE FROM controles WHERE id = ?", (cid,)).rowcount > 0


def _cellule(texte: str) -> str:
    # Evite qu'un tableur interprete un nom de lot comme une formule.
    return "'" + texte if texte[:1] in ("=", "+", "-", "@") else texte


def vers_csv(controles: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    entete = ["N°", "Date", "Lot", "Kit", "Statut", "Détail"]
    for info in TYPES.values():
        entete += [f"{info['nom']} (attendu)", f"{info['nom']} (trouvé)"]
    w.writerow(entete + ["Non reconnues"])
    for c in controles:
        ligne = [c["id"], c["date"], _cellule(c["lot"]), c["kit"], c["statut_nom"], c["detail"]]
        for l in c["lignes"]:
            ligne += ["" if l["attendu"] is None else l["attendu"], l["trouve"]]
        w.writerow(ligne + [c["inconnus"]])
    return "\ufeff" + buf.getvalue()


def vers_pdf(c: dict) -> bytes:
    from PIL import Image as PILImage
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    st = getSampleStyleSheet()
    teinte = {"ok": "#15803d", "ko": "#b91c1c", "verifier": "#b45309"}.get(c["statut"], "#0f172a")
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                            bottomMargin=1.8 * cm, title=f"Contrôle {c['id']}")
    w, h = PILImage.open(io.BytesIO(c["image"])).size
    s = min(17 * cm / w, 12 * cm / h)

    def val(x, signe=False):
        return "—" if x is None else (f"{x:+d}" if signe and x else str(x))

    tableau = Table([["Pièce", "Attendu", "Trouvé", "Écart"]] +
                    [[l["nom"], val(l["attendu"]), val(l["trouve"]), val(l["ecart"], True)] for l in c["lignes"]],
                    colWidths=[6.5 * cm, 3.5 * cm, 3.5 * cm, 3.5 * cm])
    style = [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
             ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("ALIGN", (1, 0), (-1, -1), "CENTER"),
             ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
             ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]
    for i, l in enumerate(c["lignes"], 1):
        if l["ecart"]:
            style.append(("TEXTCOLOR", (3, i), (3, i), colors.HexColor("#b91c1c")))
    tableau.setStyle(TableStyle(style))

    doc.build([
        Paragraph(f"Countline — Fiche de contrôle n° {c['id']}", st["Title"]),
        Paragraph(f"<b>Lot :</b> {escape(c['lot'])} &nbsp;&nbsp; <b>Kit :</b> {escape(c['kit'])} &nbsp;&nbsp; <b>Date :</b> {c['date']}", st["Normal"]),
        Spacer(1, 10),
        Paragraph(f'<font color="{teinte}">{escape(c["titre"])}</font>', st["Heading2"]),
        Paragraph(escape(c["detail"]), st["Normal"]),
        Spacer(1, 12), tableau, Spacer(1, 14),
        Image(io.BytesIO(c["image"]), w * s, h * s),
    ])
    return buf.getvalue()
