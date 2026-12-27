"""Construit et peut executer le notebook du projet."""
from __future__ import annotations

from pathlib import Path

import nbformat as nbf

OUT = Path(__file__).resolve().parent / "Projet_Detection_Comptage.ipynb"


def md(text: str):
    return nbf.v4.new_markdown_cell(text)


def code(text: str):
    return nbf.v4.new_code_cell(text)


def build() -> None:
    nb = nbf.v4.new_notebook()
    nb.cells = [
        md(
            "# Detection et comptage d'objets avec des methodes classiques\n\n"
            "**Vision Artificielle — EMSI Casablanca**  \n"
            "Equipe : Imad Guidouh, Zakaria Bejgana, Zini Ayoub, Zakaria Fattah\n\n"
            "Objectif : expliquer le seuillage, la morphologie et les contours en comptant des objets simples."
        ),
        md(
            "## 1. Idee\n\n"
            "On ne cherche pas a reconnaitre la classe de l'objet. On veut seulement savoir **combien** il y en a.\n\n"
            "Pour ca, chaque objet doit devenir une tache blanche separee sur fond noir. "
            "Ensuite un contour externe = un objet."
        ),
        code(
            "from pathlib import Path\n"
            "import sys\n"
            "import cv2\n"
            "import matplotlib.pyplot as plt\n"
            "\n"
            "RACINE = Path('..').resolve()\n"
            "sys.path.insert(0, str(RACINE / 'src'))\n"
            "from pipeline import Params, traiter\n"
            "\n"
            "def montrer(images, titres, cmap=None):\n"
            "    n = len(images)\n"
            "    plt.figure(figsize=(4 * n, 4))\n"
            "    for i, (img, titre) in enumerate(zip(images, titres), start=1):\n"
            "        plt.subplot(1, n, i)\n"
            "        if img.ndim == 2:\n"
            "            plt.imshow(img, cmap='gray')\n"
            "        else:\n"
            "            plt.imshow(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))\n"
            "        plt.title(titre)\n"
            "        plt.axis('off')\n"
            "    plt.tight_layout()\n"
            "    plt.show()\n"
            "\n"
            "image = cv2.imread(str(RACINE / 'data' / 'images' / '01_formes_separees.png'))\n"
            "montrer([image], ['Image de depart'])"
        ),
        md(
            "## 2. Seuillage\n\n"
            "Le seuillage transforme une image en noir et blanc.\n\n"
            "- seuil manuel : on fixe une valeur, par exemple 127\n"
            "- Otsu : le seuil est calcule a partir de l'histogramme\n"
            "- adaptatif : chaque zone a son propre seuil, utile si la lumiere change\n\n"
            "`findContours` cherche des regions **blanches**. Si les objets sont plus sombres que le fond, on inverse le masque."
        ),
        code(
            "gris = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)\n"
            "flou = cv2.GaussianBlur(gris, (5, 5), 0)\n"
            "_, manuel = cv2.threshold(flou, 127, 255, cv2.THRESH_BINARY)\n"
            "seuil_otsu, otsu = cv2.threshold(flou, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)\n"
            "adapt = cv2.adaptiveThreshold(flou, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 35, 5)\n"
            "print('seuil Otsu =', seuil_otsu)\n"
            "montrer([gris, manuel, otsu, adapt], ['Gris', 'Manuel 127', 'Otsu', 'Adaptatif'])"
        ),
        md(
            "Sur cette scene le fond est clair et les objets plus sombres. "
            "Le masque brut a donc un fond blanc. On l'inverse pour que les objets deviennent blancs."
        ),
        code(
            "r = traiter(image, Params(methode='otsu'))\n"
            "montrer([r.etapes['seuil_brut'], r.etapes['masque']], ['Otsu brut', 'Apres inversion (objets blancs)'])\n"
            "print('polarite retenue :', r.polarite_appliquee)"
        ),
        md(
            "## 3. Morphologie\n\n"
            "Le masque contient souvent du bruit et des trous.\n\n"
            "- **erosion** : retire des pixels sur le bord\n"
            "- **dilatation** : ajoute des pixels sur le bord\n"
            "- **ouverture** = erosion puis dilatation : enleve les petites taches\n"
            "- **fermeture** = dilatation puis erosion : rebouche les petites coupures\n\n"
            "Le noyau est la petite fenetre qui decide de la taille des details a supprimer."
        ),
        code(
            "bruit = cv2.imread(str(RACINE / 'data' / 'images' / '03_bruit_et_trous.png'))\n"
            "sans = traiter(bruit, Params(morphologie=False, aire_min=8, boucher_trous=False))\n"
            "avec = traiter(bruit, Params(morphologie=True, noyau=7, ouvertures=2, aire_min=8))\n"
            "montrer(\n"
            "    [sans.etapes['masque'], avec.etapes['ouverture'], avec.etapes['morphologie']],\n"
            "    [f'Sans morphologie, n={sans.compte}', 'Apres ouverture', f'Apres fermeture, n={avec.compte}'],\n"
            ")\n"
            "print('sans morphologie :', sans.compte, 'objets')\n"
            "print('avec morphologie :', avec.compte, 'objets')"
        ),
        md(
            "Sans ouverture, chaque grain de bruit devient un contour. "
            "L'ouverture les supprime. La fermeture et le remplissage rendent l'objet plein, "
            "mais `RETR_EXTERNAL` compterait deja un objet troue comme un seul contour externe."
        ),
        md(
            "## 4. Contours et comptage\n\n"
            "Un contour est la frontiere d'une tache blanche.\n\n"
            "- `cv2.findContours(..., RETR_EXTERNAL)` : seulement les contours exterieurs\n"
            "- `cv2.contourArea` : on ignore les contours trop petits\n"
            "- le compte est le nombre de contours retenus\n\n"
            "On dessine ensuite le contour, la boite et un numero."
        ),
        code(
            "pieces = cv2.imread(str(RACINE / 'data' / 'images' / '02_pieces.png'))\n"
            "rp = traiter(pieces, Params(aire_min=400))\n"
            "montrer([pieces, rp.etapes['morphologie'], rp.etapes['annote']], ['Pieces', 'Masque propre', f'Compte = {rp.compte}'])\n"
            "for obj in rp.objets:\n"
            "    print(f'objet {obj.id:2d}  aire={obj.aire:7.1f}  circularite={obj.circularite:.2f}')"
        ),
        md(
            "## 5. Quand un seul seuil global ne suffit pas\n\n"
            "Si la lumiere baisse d'un cote de l'image, le fond sombre peut passer sous le seuil. "
            "Otsu et le seuil manuel se trompent. Le seuillage adaptatif regarde le voisinage de chaque pixel."
        ),
        code(
            "inegal = cv2.imread(str(RACINE / 'data' / 'images' / '07_eclairage_inegal.png'))\n"
            "for methode in ['manuel', 'otsu', 'adaptatif']:\n"
            "    ri = traiter(inegal, Params(methode=methode, polarite='objets_sombres', bloc_adaptatif=51, c_adaptatif=8, aire_min=200))\n"
            "    print(f'{methode:10s} -> {ri.compte} objets')\n"
            "ri = traiter(inegal, Params(methode='adaptatif', polarite='objets_sombres', bloc_adaptatif=51, c_adaptatif=8, aire_min=200))\n"
            "montrer([inegal, ri.etapes['annote']], ['Eclairage inegal', f'Adaptatif, compte = {ri.compte}'])"
        ),
        md(
            "## 6. Limites\n\n"
            "Deux objets qui se touchent forment une seule tache blanche, donc un seul contour. "
            "La chaine de base sous-compte. Watershed peut les separer, mais ce n'est plus le comptage par contours seuls.\n\n"
            "Autre limite : le passage en luminance. Un objet bleu peut devenir plus sombre que le seuil d'Otsu et disparaitre."
        ),
        code(
            "touches = cv2.imread(str(RACINE / 'data' / 'images' / '06_objets_touches.png'))\n"
            "a = traiter(touches, Params(aire_min=400, watershed=False))\n"
            "b = traiter(touches, Params(aire_min=400, watershed=True))\n"
            "montrer([a.etapes['annote'], b.etapes['annote']], [f'Sans watershed : {a.compte}', f'Avec watershed : {b.compte}'])\n"
            "\n"
            "formes = cv2.imread(str(RACINE / 'data' / 'images' / 'formes.png'))\n"
            "f1 = traiter(formes, Params(aire_min=200, polarite='objets_clairs', canal='luminance'))\n"
            "f2 = traiter(formes, Params(aire_min=200, polarite='objets_clairs', canal='max_canaux'))\n"
            "montrer([f1.etapes['annote'], f2.etapes['annote']], [f'Luminance : {f1.compte}', f'Max des canaux : {f2.compte}'])"
        ),
        md(
            "## 7. A retenir\n\n"
            "1. Le seuillage separe l'objet du fond.\n"
            "2. La morphologie nettoie le masque avant de compter.\n"
            "3. Le nombre de contours externes assez grands donne le compte.\n"
            "4. La methode marche quand les objets sont separes et contrastes. Elle echoue s'ils se touchent ou si le contraste disparait."
        ),
    ]
    nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    OUT.write_text(nbf.writes(nb), encoding="utf-8")
    print("ecrit", OUT)


if __name__ == "__main__":
    build()
