"""Mise en page 'rapport EMSI' (ReportLab) : couverture verte, front matter en romain, sommaire, legendes numerotees."""
from __future__ import annotations

from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether, NextPageTemplate, PageBreak, PageTemplate,
                                Paragraph, Preformatted, Spacer, Table, TableStyle)
from reportlab.platypus.flowables import Flowable
from reportlab.platypus.tableofcontents import TableOfContents

HERE = Path(__file__).parent
FIGS = HERE / "figs"
W, H = A4

GREEN = colors.Color(0 / 255, 150 / 255, 94 / 255)
NAVY = colors.HexColor("#1B365D")
INK = colors.HexColor("#2C2C2C")
MUTED = colors.HexColor("#5C6370")
RULE = colors.HexColor("#C9C3B8")
ROWALT = colors.HexColor("#F3F0EA")
SOFT = colors.HexColor("#EAF6F0")

for name, f in (("TNR", "times.ttf"), ("TNR-B", "timesbd.ttf"), ("TNR-I", "timesi.ttf"), ("TNR-BI", "timesbi.ttf"), ("Mono", "consola.ttf")):
    pdfmetrics.registerFont(TTFont(name, rf"C:\Windows\Fonts\{f}"))
pdfmetrics.registerFontFamily("TNR", normal="TNR", bold="TNR-B", italic="TNR-I", boldItalic="TNR-BI")

S = {}
S["body"] = ParagraphStyle("body", fontName="TNR", fontSize=11, leading=15, alignment=TA_JUSTIFY, textColor=INK, spaceAfter=6.5)
S["bullet"] = ParagraphStyle("bullet", parent=S["body"], leftIndent=16, bulletIndent=4, spaceAfter=2.5)
S["Chap"] = ParagraphStyle("Chap", fontName="TNR-B", fontSize=21, leading=26, textColor=NAVY, spaceBefore=0, spaceAfter=10)
S["ChapNum"] = ParagraphStyle("ChapNum", fontName="TNR-B", fontSize=10, leading=12, textColor=GREEN, spaceAfter=2)
S["Unnum"] = ParagraphStyle("Unnum", parent=S["Chap"])
S["FrontH"] = ParagraphStyle("FrontH", parent=S["Chap"], fontSize=20, spaceAfter=14)
S["H2"] = ParagraphStyle("H2", fontName="TNR-B", fontSize=13.5, leading=17, textColor=NAVY, spaceBefore=11, spaceAfter=5, keepWithNext=1)
S["H3"] = ParagraphStyle("H3", fontName="TNR-B", fontSize=11.5, leading=14.5, textColor=INK, spaceBefore=7, spaceAfter=3, keepWithNext=1)
S["caption"] = ParagraphStyle("caption", fontName="TNR-I", fontSize=9.5, leading=12, alignment=TA_CENTER, textColor=MUTED, spaceBefore=3, spaceAfter=10)
S["tcaption"] = ParagraphStyle("tcaption", parent=S["caption"], spaceBefore=6, spaceAfter=4)
S["cell"] = ParagraphStyle("cell", fontName="TNR", fontSize=9.3, leading=11.6, textColor=INK, alignment=TA_LEFT)
S["cellh"] = ParagraphStyle("cellh", parent=S["cell"], fontName="TNR-B", textColor=colors.white)
S["cellc"] = ParagraphStyle("cellc", parent=S["cell"], alignment=TA_CENTER)
S["code"] = ParagraphStyle("code", fontName="Mono", fontSize=7.8, leading=9.6, textColor=INK)
S["callout"] = ParagraphStyle("callout", parent=S["body"], fontSize=10.3, leading=13.6, spaceAfter=0, alignment=TA_LEFT)
S["center"] = ParagraphStyle("center", parent=S["body"], alignment=TA_CENTER)
S["ital"] = ParagraphStyle("ital", parent=S["body"], fontName="TNR-I", alignment=TA_CENTER, fontSize=12, leading=18)
S["biblio"] = ParagraphStyle("biblio", parent=S["body"], leftIndent=18, firstLineIndent=-18, spaceAfter=4.5, fontSize=10.3, leading=13.4, alignment=TA_LEFT)
S["toc0"] = ParagraphStyle("toc0", fontName="TNR-B", fontSize=10.8, leading=15.5, leftIndent=0, spaceBefore=3.5, textColor=INK)
S["toc1"] = ParagraphStyle("toc1", fontName="TNR", fontSize=10, leading=12.8, leftIndent=18, textColor=INK)

STATE = {"mode": "front", "offset": 0}
LABELS: dict[str, str] = {}
COUNT = {"chap": 0, "fig": 0, "tab": 0}


def roman(n: int) -> str:
    vals = [(10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
    out = ""
    for v, s in vals:
        while n >= v:
            out += s
            n -= v
    return out


def disp(page: int) -> int:
    """Numero affiche : negatif = pagination romaine (front matter), positif = arabe."""
    if STATE["mode"] == "front":
        return -max(page - 1, 1)
    return page - STATE["offset"]


def fmt_page(p: int) -> str:
    return roman(-p) if p < 0 else str(p)


class Mark(Flowable):
    """Marque le debut de la pagination arabe (introduction)."""

    def __init__(self, mode):
        super().__init__()
        self.mode = mode

    def wrap(self, aw, ah):
        return (0, 0)

    def draw(self):
        pass


class Doc(BaseDocTemplate):
    def __init__(self, filename, **kw):
        super().__init__(filename, pagesize=A4, leftMargin=2.6 * cm, rightMargin=2.4 * cm, topMargin=2.7 * cm, bottomMargin=2.5 * cm,
                         title="Countline - Rapport de projet", author="Imad Guidouh, Zakaria Bejgana, Ayoub Zini, Zakaria Fattah",
                         subject="Detection et comptage d'objets par methodes classiques", **kw)
        fw, fh = W - self.leftMargin - self.rightMargin, H - self.topMargin - self.bottomMargin
        frame = Frame(self.leftMargin, self.bottomMargin, fw, fh, id="f", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([
            PageTemplate(id="cover", frames=[frame], onPage=draw_cover),
            PageTemplate(id="std", frames=[frame], onPageEnd=draw_std),
        ])
        self.usable = fw

    def handle_documentBegin(self):
        STATE.update(mode="front", offset=0)
        super().handle_documentBegin()

    def afterFlowable(self, fl):
        if isinstance(fl, Mark):
            STATE["mode"] = fl.mode
            STATE["offset"] = self.page - 1
            return
        if isinstance(fl, Paragraph):
            n = fl.style.name
            if n in ("Chap", "FrontH", "Unnum"):
                lvl = 0
            elif n == "H2":
                lvl = 1
            else:
                return
            self.notify("TOCEntry", (lvl, fl.getPlainText(), disp(self.page)))


def draw_cover(c, doc):
    c.saveState()
    c.setFillColor(GREEN)
    p = c.beginPath(); p.moveTo(0, H); p.lineTo(W * 0.34, H); p.lineTo(0, H - H * 0.245); p.close(); c.drawPath(p, fill=1, stroke=0)
    p = c.beginPath(); p.moveTo(W, 0); p.lineTo(W - W * 0.34, 0); p.lineTo(W, H * 0.245); p.close(); c.drawPath(p, fill=1, stroke=0)
    im = PILImage.open(FIGS / "emsi_logo.png"); iw, ih = im.size
    lw = 7.2 * cm
    c.drawImage(str(FIGS / "emsi_logo.png"), (W - lw) / 2, H - 5.6 * cm, lw, lw * ih / iw, mask="auto")
    c.setFillColor(NAVY)
    c.setFont("TNR-B", 17); c.drawCentredString(W / 2, H - 9.6 * cm, "RAPPORT DE PROJET")
    c.setFont("TNR-I", 11); c.setFillColor(MUTED)
    c.drawCentredString(W / 2, H - 10.35 * cm, "Module Vision Artificielle")
    c.drawCentredString(W / 2, H - 10.95 * cm, "EMSI Casablanca  ·  Projet 17")
    c.setFillColor(NAVY); c.setFont("TNR-B", 40); c.drawCentredString(W / 2, H - 13.6 * cm, "Countline")
    c.setStrokeColor(GREEN); c.setLineWidth(1.4); c.line(W / 2 - 2.6 * cm, H - 14.3 * cm, W / 2 + 2.6 * cm, H - 14.3 * cm)
    c.setFillColor(INK); c.setFont("TNR", 13)
    for i, t in enumerate(["Détection et comptage d'objets", "par seuillage, morphologie et contours", "sur des objets simples"]):
        c.drawCentredString(W / 2, H - (15.3 + i * 0.68) * cm, t)
    x = 2.6 * cm
    c.setFont("TNR-B", 10.5); c.setFillColor(INK); c.drawString(x, 7.85 * cm, "Réalisé par :")
    c.setFont("TNR-I", 10.5)
    for i, t in enumerate(["Imad GUIDOUH", "Zakaria BEJGANA", "Ayoub ZINI", "Zakaria FATTAH"]):
        c.drawString(x, (7.3 - i * 0.48) * cm, t)
    c.setFont("TNR-B", 10.5); c.drawString(x, 4.85 * cm, "Encadrant pédagogique :")
    c.setFont("TNR-I", 10.5); c.drawString(x, 4.3 * cm, "Pr. Ayoub ESSWIDI")
    c.setFont("TNR", 10.5); c.setFillColor(INK); c.drawCentredString(W / 2, 1.3 * cm, "Année universitaire : 2026/2027")
    c.restoreState()


def draw_std(c, doc):
    c.saveState()
    c.setFont("TNR-I", 9); c.setFillColor(MUTED)
    c.drawString(doc.leftMargin, H - 1.7 * cm, "Projet Vision Artificielle — Countline")
    c.drawRightString(W - doc.rightMargin, H - 1.7 * cm, "2026–2027")
    c.setStrokeColor(RULE); c.setLineWidth(0.5)
    c.line(doc.leftMargin, H - 1.9 * cm, W - doc.rightMargin, H - 1.9 * cm)
    c.line(doc.leftMargin, 1.75 * cm, W - doc.rightMargin, 1.75 * cm)
    c.setFont("TNR", 10); c.setFillColor(INK)
    c.drawCentredString(W / 2, 1.2 * cm, fmt_page(disp(doc.page)))
    c.restoreState()


# ------------------------------------------------------------------ helpers de contenu
def esc(t: str) -> str:
    return t


def P(t, style="body"):
    return Paragraph(t, S[style])


def B(items):
    return [Paragraph(i, S["bullet"], bulletText="•") for i in items]


def chapter(title, label=None):
    COUNT["chap"] += 1
    COUNT["fig"] = COUNT["tab"] = 0
    n = COUNT["chap"]
    if label:
        LABELS[label] = str(n)
    return [PageBreak(), Paragraph(f"CHAPITRE {n}", S["ChapNum"]), Paragraph(f"{n}  {title}", S["Chap"])]


def unnumbered(title, style="Unnum", pb=True):
    return ([PageBreak()] if pb else []) + [Paragraph(title, S[style])]


def h2(title, sub=None):
    n = COUNT.setdefault("h2", 0) + 1
    COUNT["h2"] = n if sub is None else n
    return Paragraph(title, S["H2"])


def numbered_h2(title):
    COUNT["sec"] = COUNT.get("sec", 0) + 1
    COUNT["sub"] = 0
    return Paragraph(f"{COUNT['chap']}.{COUNT['sec']}  {title}", S["H2"])


def numbered_h3(title):
    COUNT["sub"] = COUNT.get("sub", 0) + 1
    return Paragraph(f"{COUNT['chap']}.{COUNT['sec']}.{COUNT['sub']}  {title}", S["H3"])


def reset_sections():
    COUNT["sec"] = 0
    COUNT["sub"] = 0


def ref(label):
    return LABELS.get(label, "?")


def fig(path, caption, width=0.92, label=None, maxh=None):
    COUNT["fig"] += 1
    num = f"{COUNT['chap']}.{COUNT['fig']}"
    if label:
        LABELS[label] = num
    path = Path(path)
    im = PILImage.open(path)
    iw, ih = im.size
    usable = W - 2.6 * cm - 2.4 * cm
    w = usable * width
    h = w * ih / iw
    if maxh and h > maxh:
        w, h = w * maxh / h, maxh
    img = Image(str(path), width=w, height=h)
    img.hAlign = "CENTER"
    return KeepTogether([img, Paragraph(f"Figure {num} – {caption}", S["caption"])])


def table(rows, widths, caption=None, label=None, header=True, align_center_cols=(), fs=None, zebra=True):
    if caption:
        COUNT["tab"] += 1
        num = f"{COUNT['chap']}.{COUNT['tab']}"
        if label:
            LABELS[label] = num
    usable = W - 2.6 * cm - 2.4 * cm
    tot = sum(widths)
    cw = [usable * w / tot for w in widths]
    data = []
    for i, r in enumerate(rows):
        line = []
        for j, cell in enumerate(r):
            if isinstance(cell, str):
                st = S["cellh"] if (header and i == 0) else (S["cellc"] if j in align_center_cols else S["cell"])
                line.append(Paragraph(cell, st))
            else:
                line.append(cell)
        data.append(line)
    t = Table(data, colWidths=cw, repeatRows=1 if header else 0)
    ts = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2),
          ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
          ("LINEBELOW", (0, -1), (-1, -1), 0.8, GREEN)]
    if header:
        ts.append(("BACKGROUND", (0, 0), (-1, 0), GREEN))
    if zebra:
        for i in range(1 if header else 0, len(rows)):
            if (i % 2 == 0):
                ts.append(("BACKGROUND", (0, i), (-1, i), ROWALT))
    t.setStyle(TableStyle(ts))
    out = []
    if caption:
        out.append(CondPageBreak(4.2 * cm))
        out.append(Paragraph(f"Tableau {num} – {caption}", S["tcaption"]))
    out.append(t)
    out.append(Spacer(1, 9))
    return out


def callout(title, text):
    inner = [Paragraph(f"<b>{title}</b>", S["callout"]), Spacer(1, 2), Paragraph(text, S["callout"])]
    usable = W - 2.6 * cm - 2.4 * cm
    t = Table([[inner]], colWidths=[usable])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), SOFT), ("LINEBEFORE", (0, 0), (0, -1), 3, GREEN),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                           ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    return [t, Spacer(1, 9)]


def code(text):
    usable = W - 2.6 * cm - 2.4 * cm
    t = Table([[Preformatted(text, S["code"])]], colWidths=[usable])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F6F6F4")), ("BOX", (0, 0), (-1, -1), 0.5, RULE),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return [t, Spacer(1, 9)]


def make_toc():
    toc = TableOfContents()
    toc.levelStyles = [S["toc0"], S["toc1"]]
    toc.dotsMinLevel = 0
    toc.formatter = fmt_page
    return toc
