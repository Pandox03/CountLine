"""Construit docs/Rapport_Detection_Comptage.pdf dans la mise en page EMSI."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from report_lib import *  # noqa: F401,F403
from report_lib import COUNT, Doc, Mark, NextPageTemplate, PageBreak, Paragraph, Spacer

RACINE = Path(__file__).resolve().parents[2]
RES = RACINE / "data" / "resultats"
DEMO = RACINE / "docs" / "countline_demo.png"
OUT = RACINE / "docs" / "Rapport_Detection_Comptage.pdf"


def ch(title, label=None):
    items = chapter(title, label)
    reset_sections()
    return items


def build_story():
    COUNT.update(chap=0, fig=0, tab=0, sec=0, sub=0)
    scores = json.loads((RES / "scores.json").read_text(encoding="utf-8"))
    st = []

    st += [NextPageTemplate("std"), PageBreak()]
    st += [Spacer(1, 6.5 * 28.35), P(
        "<i>À nos familles, qui ont supporté les soirées passées devant des images à seuiller, "
        "et à tous ceux qui, un jour, ont dû compter des objets sans pouvoir les séparer d'un simple regard.</i>",
        "ital",
    )]

    st += unnumbered("Remerciements", "FrontH")
    st += [
        P("Au terme de ce projet, nous tenons d'abord à remercier <b>Pr. Ayoub ESSWIDI</b>, notre encadrant, "
          "pour le suivi du module <i>Vision Artificielle</i> et pour le cadre donné au projet 17. "
          "Les travaux pratiques sur le seuillage, la morphologie et les contours ont fixé la direction de ce travail : "
          "expliquer une chaîne classique, la faire tourner, et montrer où elle s'arrête."),
        P("Nous remercions l'École Marocaine des Sciences de l'Ingénieur et l'équipe pédagogique du module."),
        P("Nous remercions aussi la communauté OpenCV. La documentation de <font face='Mono'>threshold</font>, "
          "<font face='Mono'>morphologyEx</font> et <font face='Mono'>findContours</font> a servi de référence pour "
          "chaque étape que nous décrivons ici."),
        P("Enfin, merci à nos proches pour leur patience pendant la préparation de la démonstration et du rapport."),
        Spacer(1, 10),
        P("<i>Imad GUIDOUH · Zakaria BEJGANA · Ayoub ZINI · Zakaria FATTAH</i>", "center"),
    ]

    st += unnumbered("Résumé", "FrontH")
    st += [
        P("Ce rapport présente <b>Countline</b>, un programme de détection et de comptage d'objets simples. "
          "Le sujet demande d'expliquer le seuillage, la morphologie et les contours, sans réseau de neurones "
          "et sans modèle pré-entraîné. Une image entre dans une seule chaîne : niveaux de gris, flou gaussien, "
          "seuillage, correction de polarité, morphologie, puis extraction des contours externes."),
        P("Sept scènes ont un nombre d'objets connu. Six donnent le compte exact avec la chaîne de base. "
          "La septième contient des objets qui se touchent : 10 objets deviennent 7 blobs. "
          "Sur un éclairage inégal, le seuil manuel trouve 10 objets et Otsu en trouve 8, alors que le seuil "
          "adaptatif retrouve les 13 pastilles. Sans morphologie, une scène bruitée produit 21 contours ; "
          "après nettoyage, il en reste 6."),
        P("Nous gardons deux limites visibles. Des objets collés ne peuvent pas être séparés par les contours seuls. "
          "Sur l'image <font face='Mono'>formes.png</font> du cours, le carré bleu disparaît en luminance et une barre "
          "relie le cercle au triangle. La console Countline montre ces cas en direct."),
        P("<b>Mots-clés :</b> vision artificielle ; seuillage ; Otsu ; morphologie ; contours ; comptage ; OpenCV."),
    ]

    st += unnumbered("Abstract", "FrontH")
    st += [
        P("This report presents <b>Countline</b>, a program that detects and counts simple objects. "
          "The assignment asks us to explain thresholding, morphology and contours, without a neural network "
          "and without a pre-trained model. Each image goes through one pipeline: grayscale conversion, Gaussian blur, "
          "thresholding, polarity correction, morphology, then external contour extraction."),
        P("Seven scenes have a known object count. Six match that count with the base pipeline. "
          "The seventh contains touching objects: 10 objects become 7 blobs. On uneven lighting, a manual threshold "
          "finds 10 objects and Otsu finds 8, while adaptive thresholding recovers all 13 discs. "
          "Without morphology, a noisy scene produces 21 contours; after cleaning, 6 remain."),
        P("Two limits are kept visible. Touching objects cannot be separated by contours alone. "
          "On the course image <font face='Mono'>formes.png</font>, the blue square disappears in luminance and a bar "
          "joins the circle to the triangle. The Countline console shows these cases live."),
        P("<b>Keywords:</b> computer vision; thresholding; Otsu; morphology; contours; counting; OpenCV."),
    ]

    st += unnumbered("Table des matières", "FrontH")
    st += [make_toc()]

    st += unnumbered("Liste des abréviations", "FrontH")
    st += table(
        [
            ["Sigle", "Signification"],
            ["OpenCV", "Bibliothèque de traitement d'images utilisée pour toute la chaîne"],
            ["Otsu", "Méthode qui choisit un seuil global à partir de l'histogramme"],
            ["BGR", "Ordre des canaux couleur utilisé par OpenCV : bleu, vert, rouge"],
        ],
        [1.4, 5.2],
        None,
    )

    st += [PageBreak(), Mark("main")]
    st += [Paragraph("Introduction générale", S["Unnum"])]
    st += [
        P("Compter des objets sur une image paraît simple tant que chaque objet est isolé, contrasté et posé sur un fond uni. "
          "Dès que le fond change, que du bruit apparaît ou que deux objets se touchent, un comptage naïf se trompe. "
          "Le problème n'est pas de dessiner un rectangle autour d'une forme. Il est d'obtenir un masque dans lequel "
          "chaque objet devient une région blanche séparée."),
        P("C'est le cadre du projet 17 du module <i>Vision Artificielle</i> : détecter et compter des objets simples "
          "avec des méthodes classiques, et expliquer le seuillage, la morphologie et les contours. "
          "Nous n'utilisons ni réseau de neurones ni détecteur pré-entraîné. Chaque décision de la chaîne peut être montrée."),
        P("<b>Problématique.</b> Comment transformer une image d'objets simples en un compte fiable, "
          "en ne s'appuyant que sur le seuillage, la morphologie et les contours, et en sachant dire quand ce compte cesse d'être juste ?"),
        P("<b>Démarche.</b> Nous avons d'abord fixé l'architecture du programme, puis décrit la chaîne de traitement. "
          "Les chapitres suivants détaillent le seuillage, la morphologie et le comptage par contours. "
          "Les résultats sont comparés à une vérité terrain. Le dernier chapitre garde les limites, "
          "y compris celles où le compte est faux."),
        P("Le lecteur peut suivre le même ordre pendant la soutenance. On montre d'abord une scène simple, "
          "puis on change un seul réglage : la méthode de seuil, la morphologie, ou la séparation des objets collés. "
          "Le compte affiché doit alors changer pour une raison que l'on peut nommer."),
    ]

    st += ch("Contexte et architecture")
    st += [numbered_h2("Le sujet")]
    st += [P(
        "Le sujet, <i>Object Detection and Counting with Classical Methods</i>, demande d'expliquer le seuillage, "
        "la morphologie et les contours à partir d'objets simples. Le livrable attendu n'est pas un modèle appris. "
        "C'est une chaîne lisible, un compte, et une explication de chaque étape."
    )]
    st += [numbered_h2("Organisation du code")]
    st += [P(
        "Le traitement est isolé dans <font face='Mono'>src/pipeline.py</font>. La fonction "
        "<font face='Mono'>traiter</font> reçoit une image et des paramètres, et renvoie le compte, "
        "la liste des objets et les images intermédiaires. Les autres fichiers appellent ce module. "
        "Ils ne refont ni le seuillage ni les contours."
    )]
    st += table(
        [
            ["Bloc", "Rôle"],
            ["src/pipeline.py", "Seule chaîne de détection et de comptage"],
            ["compter.py", "Comptage d'une image en ligne de commande"],
            ["src/run_all.py", "Évaluation des scènes et écriture des résultats"],
            ["src/generate_samples.py", "Production des scènes et de la vérité terrain"],
            ["web/", "Console Countline : mêmes paramètres, mêmes étapes"],
            ["data/", "Images d'exemple, vérité terrain et panneaux"],
        ],
        [2.3, 4.3],
        "Organisation du programme",
    )
    st += [numbered_h2("Données d'exemple")]
    st += [P(
        "Les scènes sont générées, puis enregistrées dans <font face='Mono'>data/images</font>. "
        "Chaque scène a un nombre d'objets connu, écrit dans <font face='Mono'>data/verite.json</font>. "
        "Cette vérité terrain sert uniquement à évaluer le compte. Le programme ne la lit pas pour détecter les objets."
    )]
    st += table(
        [
            ["Scène", "Objets", "Difficulté visée"],
            ["Formes séparées", "9", "Formes simples, fond clair"],
            ["Pièces", "14", "Objets ronds séparés"],
            ["Bruit et trous", "6", "Petites taches et trous internes"],
            ["Objets sombres", "10", "Objets plus sombres que le fond"],
            ["Objets clairs", "8", "Objets plus clairs que le fond"],
            ["Objets collés", "10", "Trois paires qui se touchent"],
            ["Lumière inégale", "13", "Fond qui s'éclaircit de gauche à droite"],
        ],
        [2.2, 1.1, 3.3],
        "Scènes de référence et nombre d'objets attendu",
        align_center_cols=(1,),
    )

    st += ch("Chaîne de traitement")
    st += [numbered_h2("Les étapes")]
    st += [P(
        "L'image couleur est convertie en niveaux de gris. Un flou gaussien 5×5 réduit le bruit fin. "
        "Le seuillage produit une image binaire. La polarité est corrigée pour que les objets soient blancs. "
        "L'ouverture supprime les petites taches, la fermeture rebouche les coupures, et les trous internes sont remplis. "
        "Enfin <font face='Mono'>findContours</font> extrait les frontières externes. "
        "Un contour dont l'aire dépasse un minimum compte pour un objet."
    )]
    st += [fig(
        RES / "01_formes_separees_panneau.jpg",
        "Les sept étapes sur neuf formes séparées. Le compte final est 9.",
        width=1.0,
        maxh=8.6 * cm,
    )]
    st += [numbered_h2("Paramètres")]
    st += [P(
        "La même fonction accepte trois méthodes de seuil, une polarité automatique ou forcée, "
        "un noyau de morphologie, une aire minimale et, en option, une séparation des objets collés. "
        "La console Countline expose ces paramètres. La ligne de commande les expose aussi."
    )]
    st += callout(
        "Règle de lecture",
        "Après le seuillage, l'objet doit être blanc et le fond noir. "
        "Si cette polarité est inversée, les contours décrivent le fond et le compte n'a plus de sens.",
    )

    st += ch("Seuillage")
    st += [numbered_h2("Seuil manuel et méthode d'Otsu")]
    st += [P(
        "Un seuil manuel fixe une valeur, ici 127. C'est simple, mais la valeur dépend de l'image. "
        "Otsu choisit le seuil qui sépare le mieux les deux modes de l'histogramme. "
        "Sur les formes séparées, Otsu trouve un seuil de 163 et isole correctement les neuf objets."
    )]
    st += [numbered_h2("Seuil adaptatif")]
    st += [P(
        "Le seuillage adaptatif calcule un seuil local. Il devient utile quand l'éclairage n'est pas uniforme. "
        "Sur la scène de lumière inégale, le fond s'éclaircit de gauche à droite. "
        "Un seuil global classe une partie du fond comme objet. Le seuil adaptatif retrouve les 13 pastilles."
    )]
    st += [fig(
        RES / "cmp_seuils.jpg",
        "Sur un éclairage inégal, le seuil manuel trouve 10 objets et Otsu en trouve 8. L'adaptatif retrouve les 13.",
        width=1.0,
    )]
    st += [numbered_h2("Polarité")]
    st += [P(
        "La polarité compte autant que le seuil. Si les objets sont plus sombres que le fond, le masque brut a un fond blanc. "
        "On l'inverse, sinon les contours décrivent le fond. Le mode automatique inverse le masque quand le blanc dépasse la moitié de l'image. "
        "Sur les objets clairs, la polarité est forcée, parce que le fond sombre occupe la plus grande partie de l'image."
    )]

    st += ch("Morphologie")
    st += [numbered_h2("Ouverture et fermeture")]
    st += [P(
        "L'érosion retire des pixels sur le bord d'une région blanche. La dilatation en ajoute. "
        "L'ouverture, érosion puis dilatation, fait disparaître les grains plus petits que le noyau. "
        "La fermeture, dilatation puis érosion, rebouche les petites coupures."
    )]
    st += [numbered_h2("Bruit et trous")]
    st += [P(
        "La scène de bruit contient six disques, des trous et du bruit. Sans morphologie, avec une aire minimale très basse, "
        "le bruit produit 21 contours. Après ouverture, fermeture et remplissage, il reste exactement 6 objets. "
        "Le remplissage part d'un bord noir ajouté autour du masque, afin qu'un coin blanc ne puisse pas inverser toute l'image."
    )]
    st += [fig(
        RES / "cmp_morphologie.jpg",
        "Sans morphologie le bruit est compté. Après ouverture et fermeture, il reste 6 disques.",
        width=1.0,
    )]
    st += [fig(
        RES / "03_bruit_et_trous_annote.jpg",
        "Comptage final sur la scène bruitée : 6 objets.",
        width=0.64,
    )]

    st += ch("Contours et comptage")
    st += [numbered_h2("Contours externes")]
    st += [P(
        "Un contour est la suite des points qui bordent une région. "
        "<font face='Mono'>RETR_EXTERNAL</font> ne garde que le contour extérieur : un objet avec un trou compte pour un. "
        "Chaque contour reçoit une aire, un périmètre, un centroïde et une boîte englobante. "
        "Les contours sous l'aire minimale sont ignorés. Le compte est le nombre de contours restants. "
        "Les objets sont numérotés de haut en bas, puis de gauche à droite."
    )]
    st += [fig(
        RES / "02_pieces_annote.jpg",
        "Quatorze pièces détectées et numérotées.",
        width=0.78,
    )]
    st += [numbered_h2("Circularité")]
    st += [P(
        "La circularité, 4π × aire / périmètre², vaut 1 pour un disque parfait. "
        "Elle n'entre pas dans le compte. Elle permet seulement de vérifier qu'une pièce retenue est bien ronde, "
        "et qu'un contour allongé n'est pas une pièce."
    )]
    st += [numbered_h2("Filtre d'aire")]
    st += [P(
        "L'aire minimale évite de compter une tache restante. Trop haute, elle fait disparaître un petit objet. "
        "Trop basse, elle laisse passer le bruit. Sur les pièces, elle est fixée à 400 pixels. "
        "Sur la scène bruitée, la comparaison de morphologie utilise une aire de 8, afin que le bruit reste visible quand le nettoyage est coupé."
    )]

    st += ch("Résultats")
    st += [numbered_h2("Protocole")]
    st += [P(
        "Chaque scène est traitée avec la chaîne de base, sans séparation des objets collés. "
        "Le tableau compare le nombre attendu au compte trouvé. Un résultat est exact seulement si les deux nombres sont égaux."
    )]
    noms = {
        "01_formes_separees": "Formes séparées",
        "02_pieces": "Pièces",
        "03_bruit_et_trous": "Bruit et trous",
        "04_objets_sombres": "Objets sombres",
        "05_objets_clairs": "Objets clairs",
        "06_objets_touches": "Objets collés",
        "07_eclairage_inegal": "Lumière inégale",
    }
    rows = [["Scène", "Méthode", "Attendu", "Trouvé", "Lecture"]]
    lectures = {
        "01_formes_separees": "Compte exact",
        "02_pieces": "Compte exact",
        "03_bruit_et_trous": "Bruit ignoré",
        "04_objets_sombres": "Polarité correcte",
        "05_objets_clairs": "Polarité inverse",
        "06_objets_touches": "3 paires collées",
        "07_eclairage_inegal": "Compte exact",
    }
    for s in scores:
        rows.append([
            noms[s["scene"]],
            s["methode"],
            str(s["attendu"]),
            str(s["trouve"]),
            lectures[s["scene"]],
        ])
    st += table(rows, [2.1, 1.3, 1.1, 1.1, 1.8], "Compte obtenu sur les sept scènes", align_center_cols=(2, 3))
    st += [P(
        "Six scènes sur sept donnent le compte exact. La scène des objets collés est volontairement un échec de la chaîne de base : "
        "trois paires se touchent, donc 10 objets deviennent 7 blobs."
    )]
    st += callout(
        "Ce que le tableau ne dit pas",
        "Un compte exact sur une scène générée ne prouve pas que la même chaîne marchera sur une photo quelconque. "
        "Il montre seulement que, lorsque les hypothèses tiennent, le compte suit la vérité terrain.",
    )
    st += [P(
        "Les seuils retenus restent dans le même ordre de grandeur : 163 pour les formes, 147 pour les pièces, "
        "139 pour le bruit, 100 pour les objets sombres et 125 pour les objets clairs. "
        "La scène de lumière inégale n'a pas de seuil global, parce que le mode adaptatif calcule un seuil local."
    )]

    st += ch("Limites")
    st += [numbered_h2("Objets qui se touchent")]
    st += [P(
        "Deux disques collés forment une seule composante blanche. Les contours externes ne peuvent pas les séparer. "
        "Watershed, activé en option, retrouve les 10 objets. Ce n'est plus le comptage par contours seuls. "
        "Cela montre où la méthode demandée par le sujet s'arrête."
    )]
    st += [fig(
        RES / "06_touches_sans_watershed.jpg",
        "Sans séparation, les paires comptent pour un seul objet : 7 au lieu de 10.",
        width=0.78,
    )]
    st += [fig(
        RES / "06_touches_avec_watershed.jpg",
        "Avec watershed, les paires sont coupées et le compte revient à 10.",
        width=0.78,
    )]
    st += [numbered_h2("Passage en luminance")]
    st += [P(
        "L'image <font face='Mono'>formes.png</font> des travaux pratiques pose deux problèmes. "
        "En luminance, le carré bleu a une intensité d'environ 94, sous le seuil d'Otsu (114), donc il disparaît. "
        "La barre blanche touche le cercle jaune et le triangle vert : ces formes forment un seul contour. Le compte tombe à 1. "
        "En prenant le maximum des canaux, le carré réapparaît, mais la barre continue de coller les deux autres formes. "
        "Le compte passe de 1 à 2, pas à 4."
    )]
    st += [fig(
        RES / "08_formes_tp_annote.jpg",
        "En luminance, un seul contour est retenu. Le carré bleu est sous le seuil, et la barre relie le cercle au triangle.",
        width=0.72,
    )]
    st += [fig(
        RES / "08_formes_tp_max_canaux.jpg",
        "Le maximum des canaux récupère le carré. La barre empêche encore de séparer le cercle et le triangle.",
        width=0.72,
    )]

    st += ch("Démonstration")
    st += [numbered_h2("Console Countline")]
    st += [P(
        "La console sert à montrer la chaîne en direct. Elle affiche le compte, l'image annotée et les étapes "
        "gris, seuillage, morphologie et contours. On peut changer la méthode de seuil, couper le nettoyage du masque, "
        "et activer la séparation des objets collés. Le lancement se fait avec <font face='Mono'>python app.py</font>. "
        "La page s'ouvre sur http://127.0.0.1:5055. Les images restent sur la machine."
    )]
    st += [fig(
        DEMO,
        "Console Countline sur le lot de pièces : 14 objets, compte conforme à la référence.",
        width=1.0,
        maxh=10.2 * cm,
    )]
    st += [numbered_h2("Déroulé")]
    st += [P(
        "La démonstration suit quatre cas. Le lot de pièces donne 14. Sur le lot bruité, couper la morphologie fait monter le compte. "
        "Sur la lumière inégale, le seuil adaptatif retrouve 13 objets. Sur les objets collés, le compte passe de 7 à 10 "
        "quand la séparation est activée."
    )]

    st += [PageBreak(), Paragraph("Conclusion générale", S["Unnum"])]
    st += [
        P("Le seuillage sépare l'objet du fond. La morphologie rend le masque comptable. "
          "Les contours externes transforment chaque région en un objet numéroté. "
          "Sur des objets simples, séparés et contrastés, cette chaîne compte juste."),
        P("Elle demande un fond assez stable, et elle sous-compte dès que deux objets se touchent. "
          "Ces limites ne sont pas des accidents de réglage. Elles viennent de la méthode elle-même : "
          "un contour externe ne peut pas compter deux objets s'ils ne forment qu'une seule région blanche."),
        P("Le programme reste volontairement petit. Un seul module traite l'image, et la console ne fait que l'appeler. "
          "C'est ce qui permet d'expliquer chaque étape pendant la soutenance."),
        P("Trois idées suffisent à retenir le projet. Le seuillage décide quels pixels appartiennent à l'objet. "
          "La morphologie décide si le masque est assez propre pour être compté. "
          "Les contours transforment chaque région restante en un objet. "
          "Si le compte est faux, on cherche d'abord laquelle de ces trois étapes a échoué."),
    ]

    st += [PageBreak(), Paragraph("Répartition du travail", S["Unnum"])]
    st += table(
        [
            ["Membre", "Partie"],
            ["Imad GUIDOUH", "Intégration de la chaîne et démonstration"],
            ["Zakaria BEJGANA", "Comparaison des seuillages"],
            ["Ayoub ZINI", "Morphologie et nettoyage du masque"],
            ["Zakaria FATTAH", "Contours, comptage et analyse des limites"],
        ],
        [2.2, 4.4],
        None,
    )
    st += [P(
        "Chaque membre doit pouvoir expliquer les trois briques, pas seulement la sienne. "
        "La démonstration montre la chaîne complète, puis les cas où le compte change quand un réglage change."
    )]

    st += [PageBreak(), Paragraph("Bibliographie", S["Unnum"])]
    st += [
        P("[1] N. Otsu, « A Threshold Selection Method from Gray-Level Histograms », <i>IEEE Transactions on Systems, Man, and Cybernetics</i>, vol. 9, n° 1, 1979.", "biblio"),
        P("[2] OpenCV, documentation de <font face='Mono'>threshold</font>, <font face='Mono'>adaptiveThreshold</font>, <font face='Mono'>morphologyEx</font> et <font face='Mono'>findContours</font>. https://docs.opencv.org/", "biblio"),
        P("[3] G. Bradski, « The OpenCV Library », <i>Dr. Dobb's Journal of Software Tools</i>, 2000.", "biblio"),
    ]
    return st


def main():
    build_story()
    doc = Doc(str(OUT))
    story = build_story()
    doc.multiBuild(story)
    print("OK ->", OUT)


if __name__ == "__main__":
    main()
