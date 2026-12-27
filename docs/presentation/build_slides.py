"""Soutenance Countline : 12 diapositives 16:9, style EMSI, animations sobres.

    python docs/presentation/build_slides.py
"""
from __future__ import annotations

from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).resolve().parent
RACINE = HERE.parents[1]
ASSETS = HERE / "assets"
RES = RACINE / "data" / "resultats"
DEMO = RACINE / "docs" / "countline_demo.png"
OUT = RACINE / "docs" / "Soutenance_Detection_Comptage.pptx"

W, H = 13.333, 7.5
TOTAL = 12

GREEN = RGBColor(0x00, 0x96, 0x5E)
NAVY = RGBColor(0x1B, 0x36, 0x5D)
INK = RGBColor(0x1C, 0x24, 0x30)
MUTED = RGBColor(0x5E, 0x6A, 0x78)
LINE = RGBColor(0xE3, 0xE7, 0xEB)
PAPER = RGBColor(0xFF, 0xFF, 0xFF)
WASH = RGBColor(0xF4, 0xF7, 0xF6)
SOFT = RGBColor(0xE7, 0xF4, 0xEE)
AMBER = RGBColor(0xC4, 0x84, 0x1D)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT = "Calibri"
FONT_LIGHT = "Calibri Light"

P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"


def emu(inches: float) -> int:
    return int(Inches(inches))


def set_run(run, text, size, color, bold=False, font=FONT, italic=False):
    run.text = text
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.italic = italic
    run.font.name = font
    rpr = run._r.get_or_add_rPr()
    for tag in ("a:latin", "a:ea", "a:cs"):
        node = rpr.find(qn(tag))
        if node is None:
            node = etree.SubElement(rpr, qn(tag))
        node.set("typeface", font)


def add_text(slide, text, x, y, w, h, size=16, color=INK, bold=False, font=FONT,
             align="left", anchor="top", italic=False):
    box = slide.shapes.add_textbox(emu(x), emu(y), emu(w), emu(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    tf.margin_left = tf.margin_right = Emu(0)
    tf.margin_top = tf.margin_bottom = Emu(0)
    tf.vertical_anchor = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE, "bottom": MSO_ANCHOR.BOTTOM}[anchor]
    lines = text.split("\n") if isinstance(text, str) else text
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}[align]
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        run = p.add_run()
        set_run(run, line, size, color, bold, font, italic)
    return box


def add_runs(slide, paragraphs, x, y, w, h, anchor="top"):
    box = slide.shapes.add_textbox(emu(x), emu(y), emu(w), emu(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Emu(0)
    tf.margin_top = tf.margin_bottom = Emu(0)
    tf.vertical_anchor = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE}[anchor]
    for i, runs in enumerate(paragraphs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.space_before = Pt(0)
        p.space_after = Pt(6)
        for text, size, color, bold, font in runs:
            run = p.add_run()
            set_run(run, text, size, color, bold, font)
    return box


def rect(slide, x, y, w, h, fill, line=None, radius=None):
    shape = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    sp = slide.shapes.add_shape(shape, emu(x), emu(y), emu(w), emu(h))
    sp.fill.solid()
    sp.fill.fore_color.rgb = fill
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line
        sp.line.width = Pt(1)
    if radius:
        sp.adjustments[0] = radius
    sp.shadow.inherit = False
    return sp


def fit_picture(slide, path, x, y, max_w, max_h):
    from PIL import Image

    path = Path(path)
    im = Image.open(path)
    ratio = im.width / im.height
    w, h = max_w, max_w / ratio
    if h > max_h:
        h = max_h
        w = h * ratio
    left = x + (max_w - w) / 2
    top = y + (max_h - h) / 2
    return slide.shapes.add_picture(str(path), emu(left), emu(top), emu(w), emu(h))


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def footer(slide, n):
    rect(slide, 0, 7.28, W, 0.015, LINE)
    add_text(slide, "Countline  ·  Vision Artificielle", 0.55, 7.18, 8, 0.28, 11, MUTED, anchor="middle")
    add_text(slide, f"{n:02d}  /  {TOTAL:02d}", 10.4, 7.18, 2.4, 0.28, 11, MUTED, align="right", anchor="middle")


def kicker(slide, label):
    add_text(slide, label.upper(), 0.55, 0.28, 12, 0.28, 12, GREEN, bold=True)
    rect(slide, 0.55, 0.60, 0.42, 0.045, GREEN)


def title(slide, text, y=0.72, size=28):
    return add_text(slide, text, 0.55, y, 12.2, 0.62, size, NAVY, bold=True, font=FONT_LIGHT)


def blank(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = PAPER
    return slide


def _timing_xml(shape_ids):
    nid = 2

    def nxt():
        nonlocal nid
        nid += 1
        return nid

    effects = []
    for spid in shape_ids:
        ctn, vis, eff = nxt(), nxt(), nxt()
        effects.append(f"""
                            <p:par>
                              <p:cTn id="{ctn}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" nodeType="withEffect">
                                <p:stCondLst><p:cond delay="0"/></p:stCondLst>
                                <p:childTnLst>
                                  <p:set>
                                    <p:cBhvr>
                                      <p:cTn id="{vis}" dur="1" fill="hold">
                                        <p:stCondLst><p:cond delay="0"/></p:stCondLst>
                                      </p:cTn>
                                      <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
                                      <p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>
                                    </p:cBhvr>
                                    <p:to><p:strVal val="visible"/></p:to>
                                  </p:set>
                                  <p:animEffect transition="in" filter="fade">
                                    <p:cBhvr>
                                      <p:cTn id="{eff}" dur="400"/>
                                      <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
                                    </p:cBhvr>
                                  </p:animEffect>
                                </p:childTnLst>
                              </p:cTn>
                            </p:par>""")

    return f"""
<p:timing xmlns:p="{P_NS}" xmlns:a="{A_NS}">
  <p:tnLst>
    <p:par>
      <p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">
        <p:childTnLst>
          <p:seq concurrent="1" nextAc="seek">
            <p:cTn id="2" dur="indefinite" nodeType="mainSeq">
              <p:childTnLst>
                <p:par>
                  <p:cTn id="{nxt()}" fill="hold">
                    <p:stCondLst><p:cond delay="0"/></p:stCondLst>
                    <p:childTnLst>
                      <p:par>
                        <p:cTn id="{nxt()}" fill="hold">
                          <p:stCondLst><p:cond delay="0"/></p:stCondLst>
                          <p:childTnLst>{''.join(effects)}
                          </p:childTnLst>
                        </p:cTn>
                      </p:par>
                    </p:childTnLst>
                  </p:cTn>
                </p:par>
              </p:childTnLst>
            </p:cTn>
            <p:prevCondLst>
              <p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>
            </p:prevCondLst>
            <p:nextCondLst>
              <p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>
            </p:nextCondLst>
          </p:seq>
        </p:childTnLst>
      </p:cTn>
    </p:par>
  </p:tnLst>
</p:timing>"""


def animate(slide):
    """Le fondu d'entrée est ajouté ensuite par apply_animations.ps1, via PowerPoint."""
    transition = etree.SubElement(slide._element, qn("p:transition"))
    transition.set("spd", "med")
    etree.SubElement(transition, qn("p:fade"))


def slide_title(prs):
    s = blank(prs)
    rect(s, 0, 0, 0.18, H, GREEN)
    logo = fit_picture(s, ASSETS / "emsi_logo.png", 0.55, 0.38, 3.6, 0.72)
    school = add_text(s, "Vision Artificielle  ·  EMSI Casablanca", 4.3, 0.48, 8.4, 0.28, 13, MUTED, align="right")
    year = add_text(s, "Année universitaire 2026 – 2027", 4.3, 0.74, 8.4, 0.26, 13, MUTED, align="right")

    k = add_text(s, "PROJET 17  ·  VISION ARTIFICIELLE", 0.55, 2.15, 10, 0.3, 13, GREEN, bold=True)
    name = add_text(s, "Countline", 0.52, 2.48, 12, 0.95, 60, NAVY, font=FONT_LIGHT)
    sub = add_text(
        s,
        "Détection et comptage d'objets simples\npar seuillage, morphologie et contours",
        0.55, 3.55, 11.2, 0.85, 20, INK, font=FONT_LIGHT,
    )
    rect(s, 0.55, 4.58, 1.4, 0.045, GREEN)

    meta = add_runs(s, [
        [("Réalisé par   ", 14, MUTED, False, FONT),
         ("Imad Guidouh   ·   Zakaria Bejgana   ·   Ayoub Zini   ·   Zakaria Fattah", 14, INK, True, FONT)],
        [("Encadrant   ", 14, MUTED, False, FONT), ("Pr. Ayoub ESSWIDI", 14, INK, True, FONT)],
        [("Module   ", 14, MUTED, False, FONT), ("Vision Artificielle  ·  méthodes classiques, sans réseau de neurones", 14, INK, False, FONT)],
    ], 0.55, 4.85, 12.2, 1.3)

    facts = [("7", "scènes à vérité connue"), ("6 / 7", "comptes exacts"), ("3", "méthodes de seuil"), ("0", "modèle appris")]
    for i, (num, lab) in enumerate(facts):
        x = 0.55 + i * 3.15
        rect(s, x, 6.35, 2.95, 0.72, WASH, radius=0.1)
        add_text(s, num, x + 0.16, 6.4, 2.65, 0.34, 16, NAVY, bold=True)
        add_text(s, lab, x + 0.16, 6.72, 2.65, 0.26, 12, MUTED)
    foot = add_text(s, "Soutenance  ·  démonstration en direct", 8.3, 0.98, 4.4, 0.26, 12, MUTED, align="right")
    animate(s)
    notes(s,
          "Bonjour. Nous présentons Countline, un comptage d'objets simples. "
          "Le sujet demande d'expliquer le seuillage, la morphologie et les contours. "
          "Nous n'utilisons ni réseau de neurones ni modèle pré-entraîné. "
          "La démonstration viendra après les résultats et les limites.")
    return s


def slide_problem(prs):
    s = blank(prs)
    kicker(s, "01   ·   Problématique")
    h = title(s, "Le compte est faux dès que le masque ment")
    lead = add_text(
        s,
        "Compter paraît simple tant que chaque objet est isolé. Le bruit, la lumière\n"
        "et les objets collés changent le masque, donc le nombre de contours.",
        0.55, 1.42, 12.2, 0.62, 15, MUTED,
    )
    chart = fit_picture(s, RES / "06_objets_touches_annote.jpg", 0.35, 2.12, 7.65, 4.85)
    cards = []
    items = [
        ("21", "contours sur la scène bruitée si le masque n'est pas nettoyé"),
        ("7", "blobs pour 10 objets, dès que trois paires se touchent"),
        ("13", "pastilles à retrouver quand la lumière change dans l'image"),
    ]
    for i, (num, label) in enumerate(items):
        y = 2.28 + i * 1.48
        card = rect(s, 8.15, y, 4.6, 1.32, WASH, radius=0.08)
        n = add_text(s, num, 8.38, y + 0.14, 4.2, 0.48, 28, GREEN, bold=True, font=FONT_LIGHT)
        t = add_text(s, label, 8.38, y + 0.68, 4.15, 0.5, 13, INK)
        cards += [card, n, t]
    footer(s, 2)
    animate(s)
    notes(s,
          "Sur la scène des objets collés, trois paires se touchent. Les contours externes voient 7 régions au lieu de 10 objets. "
          "Le problème n'est pas de dessiner un rectangle. Il est d'obtenir un masque où chaque objet reste une tache séparée.")
    return s


def slide_answer(prs):
    s = blank(prs)
    kicker(s, "02   ·   La réponse")
    h = title(s, "Six étapes, une seule chaîne")
    items = [
        ("01", "Gris", "Le seuil travaille sur une intensité. La couleur est d'abord réduite."),
        ("02", "Seuiller", "Manuel, Otsu ou adaptatif : chaque pixel devient fond ou objet."),
        ("03", "Orienter", "Si les objets sont plus sombres que le fond, le masque est inversé."),
        ("04", "Nettoyer", "Ouverture contre le bruit, fermeture et remplissage contre les trous."),
        ("05", "Contourner", "findContours ne garde que le contour externe de chaque région."),
        ("06", "Compter", "Un contour dont l'aire dépasse le minimum compte pour un objet."),
    ]
    for i, (num, name, text) in enumerate(items):
        col, row = i % 3, i // 3
        x = 0.55 + col * 4.2
        y = 1.72 + row * 2.5
        rect(s, x, y, 3.95, 2.28, WASH, radius=0.06)
        rect(s, x + 0.16, y + 0.28, 0.07, 1.72, GREEN)
        add_text(s, num, x + 0.4, y + 0.28, 3.3, 0.28, 13, GREEN, bold=True)
        add_text(s, name, x + 0.4, y + 0.6, 3.3, 0.42, 22, NAVY, font=FONT_LIGHT)
        add_text(s, text, x + 0.4, y + 1.18, 3.3, 0.85, 14, INK)
    footer(s, 3)
    animate(s)
    notes(s,
          "Toute la détection est dans src/pipeline.py. La ligne de commande et la console Countline appellent la même fonction. "
          "Changer un réglage dans l'interface change donc le même compte que le programme.")
    return s


def slide_chain(prs):
    s = blank(prs)
    kicker(s, "03   ·   La chaîne")
    h = title(s, "Neuf formes séparées, neuf contours")
    lead = add_text(
        s,
        "Chaque étape est visible. Le compte final est 9, égal à la vérité terrain.",
        0.55, 1.42, 12.2, 0.36, 15, MUTED,
    )
    chart = fit_picture(s, RES / "01_formes_separees_panneau.jpg", 0.45, 1.9, 12.4, 4.95)
    footer(s, 4)
    animate(s)
    notes(s,
          "On part de l'image couleur, puis gris, flou, seuil d'Otsu à 163, ouverture, fermeture, puis contours numérotés. "
          "Les neuf formes sont séparées et contrastées : la chaîne de base suffit.")
    return s


def slide_threshold(prs):
    s = blank(prs)
    kicker(s, "04   ·   Seuillage")
    h = title(s, "Un seul seuil global ne suit pas la lumière")
    items = [
        ("Manuel", "On fixe 127. Simple, mais la valeur dépend de la photo."),
        ("Otsu", "Le seuil vient de l'histogramme. Sur les formes, Otsu trouve 163."),
        ("Adaptatif", "Chaque voisinage a son seuil. Utile si la lumière change."),
    ]
    for i, (name, text) in enumerate(items):
        x = 0.55 + i * 4.2
        rect(s, x, 1.55, 4.0, 1.18, WASH, radius=0.08)
        add_text(s, name, x + 0.18, 1.64, 3.64, 0.3, 15, NAVY, bold=True)
        add_text(s, text, x + 0.18, 1.98, 3.64, 0.62, 12, INK)
    chart = fit_picture(s, RES / "cmp_seuils.jpg", 0.45, 2.9, 12.4, 2.55)
    cap = add_text(s, "Lumière inégale : manuel 10, Otsu 8, adaptatif 13.", 0.55, 5.5, 12.2, 0.32, 14, NAVY, bold=True, align="center")
    note = rect(s, 0.55, 5.95, 12.25, 0.95, SOFT, radius=0.08)
    nt = add_text(
        s,
        "Après le seuil, les objets doivent être blancs. Si le fond devient majoritairement blanc, le masque est inversé.\n"
        "Sinon les contours décrivent le fond, et le compte n'a plus de sens.",
        0.78, 6.08, 11.85, 0.7, 14, NAVY,
    )
    footer(s, 5)
    animate(s)
    notes(s,
          "Sur la lumière inégale, le fond s'éclaircit de gauche à droite. Le seuil manuel trouve 10 pastilles, Otsu en trouve 8, "
          "l'adaptatif retrouve les 13. La polarité compte autant que le choix du seuil.")
    return s


def slide_morph(prs):
    s = blank(prs)
    kicker(s, "05   ·   Morphologie")
    h = title(s, "Sans nettoyage, le bruit devient des objets")
    chart = fit_picture(s, RES / "cmp_morphologie.jpg", 0.35, 1.7, 8.15, 3.4)
    cards = [
        ("Ouverture", "Érosion puis dilatation. Les grains plus petits que le noyau disparaissent."),
        ("Fermeture", "Dilatation puis érosion. Les petites coupures se rebouchent."),
        ("Trous", "Un objet troué reste un seul contour externe après remplissage."),
    ]
    for i, (name, text) in enumerate(cards):
        y = 1.7 + i * 1.22
        rect(s, 8.6, y, 4.2, 1.1, WASH, radius=0.08)
        add_text(s, name, 8.8, y + 0.1, 3.85, 0.28, 15, NAVY, bold=True)
        add_text(s, text, 8.8, y + 0.44, 3.85, 0.56, 12, INK)
    band = rect(s, 0.55, 5.4, 12.25, 1.4, SOFT, radius=0.08)
    add_text(s, "21  →  6", 0.8, 5.55, 3.2, 0.55, 28, GREEN, bold=True, font=FONT_LIGHT)
    add_text(
        s,
        "Sur la scène bruitée, avec une aire minimale de 8, le masque brut produit 21 contours.\n"
        "Après ouverture, fermeture et remplissage, il reste exactement les 6 disques.",
        4.1, 5.62, 8.4, 1.0, 15, NAVY,
    )
    footer(s, 6)
    animate(s)
    notes(s,
          "L'ouverture enlève le bruit blanc. La fermeture et le remplissage rebouchent les trous noirs dans les disques. "
          "Le noyau fixe la taille des détails que l'on accepte de perdre. Trop grand, un petit objet disparaît.")
    return s


def slide_contours(prs):
    s = blank(prs)
    kicker(s, "06   ·   Contours")
    h = title(s, "Un contour externe assez grand vaut un objet")
    chart = fit_picture(s, RES / "02_pieces_annote.jpg", 0.35, 1.55, 7.3, 5.3)
    items = [
        ("RETR_EXTERNAL", "Les trous intérieurs ne créent pas un second objet."),
        ("Aire minimale", "400 pixels sur les pièces. En dessous, le contour est ignoré."),
        ("Mesures", "Aire, centroïde, boîte englobante, puis un numéro."),
        ("Ordre", "De haut en bas, puis de gauche à droite."),
        ("Compte", "14 pièces attendues, 14 contours retenus."),
    ]
    for i, (name, text) in enumerate(items):
        y = 1.62 + i * 0.98
        rect(s, 7.85, y, 4.95, 0.88, WASH, radius=0.08)
        add_text(s, name, 8.05, y + 0.08, 4.55, 0.28, 14, GREEN, bold=True)
        add_text(s, text, 8.05, y + 0.4, 4.55, 0.38, 13, INK)
    footer(s, 7)
    animate(s)
    notes(s,
          "findContours suit la frontière des régions blanches. RETR_EXTERNAL ignore les contours intérieurs. "
          "Le filtre d'aire évite de compter une tache restante. Ici les 14 pièces sont retrouvées.")
    return s


def slide_results(prs):
    s = blank(prs)
    kicker(s, "07   ·   Résultats")
    h = title(s, "Six scènes sur sept donnent le compte exact")
    headers = ["Scène", "Méthode", "Attendu", "Trouvé", "Lecture"]
    rows = [
        ("Formes séparées", "Otsu", "9", "9", "Compte exact"),
        ("Pièces", "Otsu", "14", "14", "Compte exact"),
        ("Bruit et trous", "Otsu", "6", "6", "Bruit ignoré"),
        ("Objets sombres", "Otsu", "10", "10", "Polarité correcte"),
        ("Objets clairs", "Otsu", "8", "8", "Polarité inverse"),
        ("Lumière inégale", "Adaptatif", "13", "13", "Compte exact"),
        ("Objets collés", "Otsu", "10", "7", "3 paires collées"),
    ]
    xs = [0.7, 4.15, 6.55, 8.35, 10.05]
    ws = [3.3, 2.2, 1.6, 1.5, 2.5]
    rect(s, 0.55, 1.62, 12.25, 0.46, GREEN, radius=0.04)
    for x, w, label in zip(xs, ws, headers):
        add_text(s, label, x, 1.62, w, 0.46, 13, WHITE, bold=True, anchor="middle")
    for i, row in enumerate(rows):
        y = 2.16 + i * 0.64
        rect(s, 0.55, y, 12.25, 0.58, WASH if i % 2 == 0 else PAPER)
        bad = row[2] != row[3]
        for x, w, val in zip(xs, ws, row):
            add_text(s, val, x, y, w, 0.58, 14, AMBER if bad else INK, bold=bad and val in row[2:4], anchor="middle")
    footer(s, 8)
    animate(s)
    notes(s,
          "La chaîne de base, sans séparation des objets collés, retrouve le compte sur six scènes. "
          "La septième est un échec voulu : 10 objets deviennent 7 blobs. "
          "Un compte exact sur une scène générée ne prouve pas le même résultat sur une photo quelconque.")
    return s


def slide_touch(prs):
    s = blank(prs)
    kicker(s, "08   ·   Limite")
    h = title(s, "Deux objets collés ne forment qu'un contour")
    left = fit_picture(s, RES / "06_touches_sans_watershed.jpg", 0.4, 1.58, 6.15, 3.85)
    right = fit_picture(s, RES / "06_touches_avec_watershed.jpg", 6.8, 1.58, 6.15, 3.85)
    add_text(s, "Contours seuls  ·  7", 0.45, 5.5, 6.05, 0.34, 16, AMBER, bold=True, align="center")
    add_text(s, "Séparation activée  ·  10", 6.85, 5.5, 6.05, 0.34, 16, GREEN, bold=True, align="center")
    band = rect(s, 0.55, 6.0, 12.25, 0.95, SOFT, radius=0.08)
    add_text(
        s,
        "Le sujet s'arrête aux contours. La séparation par watershed est une extension,\n"
        "montrée seulement pour expliquer pourquoi le compte de base tombe à 7.",
        0.78, 6.12, 11.85, 0.72, 14, NAVY,
    )
    footer(s, 9)
    animate(s)
    notes(s,
          "Une paire collée est une seule région blanche, donc un seul contour externe. "
          "Watershed retrouve les 10 objets. Ce n'est plus le comptage demandé par le sujet, "
          "mais cela montre où la méthode s'arrête.")
    return s


def slide_luma(prs):
    s = blank(prs)
    kicker(s, "09   ·   Limite")
    h = title(s, "En luminance, le carré bleu disparaît")
    left = fit_picture(s, RES / "08_formes_tp_annote.jpg", 0.55, 1.55, 5.7, 4.15)
    right = fit_picture(s, RES / "08_formes_tp_max_canaux.jpg", 7.05, 1.55, 5.7, 4.15)
    add_text(s, "Luminance  ·  1 objet", 0.55, 5.75, 5.7, 0.32, 16, AMBER, bold=True, align="center")
    add_text(s, "Maximum des canaux  ·  2 objets", 7.05, 5.75, 5.7, 0.32, 16, GREEN, bold=True, align="center")
    add_text(
        s,
        "Le carré bleu passe sous le seuil d'Otsu. La barre blanche colle ensuite le cercle au triangle.",
        0.55, 6.2, 12.2, 0.4, 14, INK, align="center",
    )
    footer(s, 10)
    animate(s)
    notes(s,
          "C'est l'image formes.png des travaux pratiques. En luminance, le carré bleu a une intensité d'environ 94, "
          "sous le seuil d'Otsu de 114. Le maximum des canaux récupère le carré, mais la barre continue de relier "
          "le cercle et le triangle. Le compte passe de 1 à 2, pas à 4.")
    return s


def slide_demo(prs):
    s = blank(prs)
    kicker(s, "10   ·   Démonstration")
    h = title(s, "La console montre le même compte que la chaîne")
    chart = fit_picture(s, DEMO, 0.35, 1.55, 7.7, 5.35)
    steps = [
        ("01", "Pièces", "Otsu, compte 14, conforme à la référence."),
        ("02", "Bruit", "Couper le nettoyage : le compte monte. Le rallumer : 6."),
        ("03", "Lumière", "Passer d'Otsu à l'adaptatif : 13 pastilles."),
        ("04", "Limite", "Objets collés, puis formes.png du TP."),
    ]
    for i, (num, name, text) in enumerate(steps):
        y = 1.62 + i * 1.28
        rect(s, 8.2, y, 4.6, 1.16, WASH, radius=0.08)
        add_text(s, num, 8.38, y + 0.14, 0.7, 0.3, 13, GREEN, bold=True)
        add_text(s, name, 9.1, y + 0.12, 3.45, 0.3, 15, NAVY, bold=True)
        add_text(s, text, 8.38, y + 0.52, 4.2, 0.5, 12, INK)
    footer(s, 11)
    animate(s)
    notes(s,
          "Lancer python app.py, puis ouvrir http://127.0.0.1:5055. "
          "Ordre de la démo : pièces 14, bruit avec et sans morphologie, lumière inégale en adaptatif, "
          "puis les deux limites. La console n'a pas sa propre méthode de comptage.")
    return s


def slide_close(prs):
    s = blank(prs)
    rect(s, 0, 0, 0.18, H, GREEN)
    add_text(s, "MERCI", 0.7, 1.35, 8, 0.32, 14, GREEN, bold=True)
    add_text(s, "Questions", 0.65, 1.72, 10, 0.8, 54, NAVY, font=FONT_LIGHT)
    add_text(s, "La démonstration suit : pièces, bruit, lumière inégale, puis les limites.", 0.7, 2.62, 11.5, 0.36, 16, INK)

    roles = [
        ("Imad Guidouh", "Chaîne et démonstration"),
        ("Zakaria Bejgana", "Seuillage"),
        ("Ayoub Zini", "Morphologie"),
        ("Zakaria Fattah", "Contours et comptage"),
    ]
    for i, (name, role) in enumerate(roles):
        x = 0.7 + i * 3.1
        rect(s, x, 3.4, 2.95, 1.35, WASH, radius=0.08)
        add_text(s, name, x + 0.16, 3.55, 2.65, 0.4, 14, NAVY, bold=True)
        add_text(s, role, x + 0.16, 4.05, 2.65, 0.45, 13, MUTED)
    add_text(s, "Pr. Ayoub ESSWIDI     ·     EMSI Casablanca     ·     2026–2027", 0.7, 6.55, 11.5, 0.3, 13, MUTED)
    animate(s)
    notes(s,
          "Chacun répond d'abord sur sa partie, et chacun doit pouvoir expliquer les trois briques. "
          "Si le compte est faux, on cherche d'abord le seuillage, puis la morphologie, puis les contours.")
    return s


def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    prs.core_properties.title = "Countline — Soutenance"
    prs.core_properties.author = "Imad Guidouh, Zakaria Bejgana, Ayoub Zini, Zakaria Fattah"
    prs.core_properties.subject = "Vision Artificielle — EMSI 2026-2027"

    for fn in (
        slide_title, slide_problem, slide_answer, slide_chain, slide_threshold, slide_morph,
        slide_contours, slide_results, slide_touch, slide_luma, slide_demo, slide_close,
    ):
        fn(prs)

    prs.save(OUT)
    print(f"OK -> {OUT}")


if __name__ == "__main__":
    build()
