# Detection et comptage d'objets — methodes classiques

Projet 17 — Vision Artificielle, EMSI Casablanca

**Equipe :** Imad Guidouh · Zakaria Bejgana · Zini Ayoub · Zakaria Fattah  
**Encadrant :** Pr. Ayoub ESSWIDI

Le programme detecte et compte des objets simples (formes, pieces, pastilles) sans reseau de neurones.  
La chaine est volontairement lisible :

1. passage en niveaux de gris
2. flou gaussien
3. seuillage (manuel, Otsu ou adaptatif)
4. morphologie (ouverture, fermeture, remplissage des trous)
5. extraction des contours
6. filtre sur l'aire, puis comptage

## Installation

```bash
git clone https://github.com/Pandox03/CountLine.git
cd CountLine
pip install -r requirements.txt
```

## Lancer

Regenerer les images d'exemple, les panneaux et le tableau de scores :

```bash
python src/run_all.py
```

Compter les objets d'une image :

```bash
python compter.py data/images/02_pieces.png
```

Ouvrir la demo :

```bash
python app.py
```

Puis aller sur http://127.0.0.1:5055

Notebook de presentation (seuillage, morphologie, contours) :

```bash
jupyter notebook notebook/Projet_Detection_Comptage.ipynb
```

## Resultats attendus

Sur les scenes ou les objets sont separes, le compte correspond a la verite terrain.  
Deux cas sont gardes expres comme limites :

- `06_objets_touches` : 10 objets reels, 7 blobs tant que watershed est coupe. Avec watershed, le compte revient a 10.
- `formes.png` du TP : en luminance le carre bleu passe sous le seuil d'Otsu, et la barre blanche colle le cercle au triangle. Le compte tombe a 1.

Les panneaux sont dans `data/resultats/`. Le detail chiffre est dans `data/resultats/scores.json`.

## Documents

- `docs/Rapport_Detection_Comptage.pdf` — rapport
- `docs/Soutenance_Detection_Comptage.pptx` — slides (`python docs/presentation/build_slides.py`)
- `GUIDE_EQUIPE.md` — repartition et déroulé oral
