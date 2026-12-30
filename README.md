# Countline — Contrôle de kits de visserie par vision classique

Projet 17 — Vision Artificielle, EMSI Casablanca

**Équipe :** Imad Guidouh · Zakaria Bejgana · Ayoub Zini · Zakaria Fattah  
**Encadrant :** Pr. Ayoub ESSWIDI

Countline vérifie qu'un kit de visserie est complet à partir d'une photo. Il détecte les pièces, reconnaît leur type (vis courte, vis longue, rondelle) et indique ce qui manque ou ce qui est en trop. Toute la méthode repose sur le traitement d'image classique, sans réseau de neurones.

![Étapes du traitement](data/resultats/kits/panneau.jpg)

## Fonctionnement

1. Redimensionnement de la photo à 1000 px.
2. Estimation de l'éclairage du fond par un filtre médian large.
3. Calcul de l'écart au fond sur les trois canaux couleur.
4. Seuillage automatique dérivé de la méthode d'Otsu.
5. Morphologie : ouverture, fermeture, remplissage des trous.
6. Extraction des contours et mesures de forme (longueur, allongement, circularité, solidité).
7. Verdict : kit conforme, non conforme, ou contrôle à refaire si une forme est douteuse.

## Installation

```bash
git clone https://github.com/Pandox03/CountLine.git
cd CountLine
pip install -r requirements.txt
```

## Application web

```bash
python app.py
```

Ouvrir http://127.0.0.1:5055.

- **Contrôle** : choisir un lot ou importer une photo, voir le verdict et chaque étape, ajuster les réglages.
- **Historique** : contrôles enregistrés dans SQLite, export CSV et fiche PDF.
- **Performance** : résultats mesurés sur les photos annotées.
- **Laboratoire** : scènes synthétiques pour explorer le seuillage, la morphologie et les contours.

## Ligne de commande

```bash
python controler.py data/kits/photos/kit_07.jpg --kit structure
python controler.py photo.jpg --attendu 6 0 4   # vis courtes, vis longues, rondelles
```

Kits disponibles : `montage`, `fixation`, `charniere`, `structure`. Sans kit, la commande fait un inventaire libre. L'option `--longueur` règle la longueur minimale d'une vis longue (130 px par défaut).

## Résultats

Évaluation sur 10 photos réelles et 135 pièces, reproductible avec `python src/evaluer_kits.py`.

| Indicateur | Valeur |
|---|---|
| Pièces correctement reconnues | 128 / 135 (94,8 %) |
| Erreur moyenne de comptage | 0,4 pièce par photo |
| Verdicts justes | 8 / 10 (2 contrôles à refaire) |
| Kits incomplets validés | 0 |
| Erreur moyenne de la chaîne de base (gris + Otsu) | 10,4 pièces par photo |

Les réglages ont été choisis sur ces mêmes photos. Pour de bons résultats, photographier du dessus des pièces séparées sur un fond uni.

## Scènes synthétiques

```bash
python src/run_all.py
python compter.py data/images/02_pieces.png
jupyter notebook notebook/Projet_Detection_Comptage.ipynb
```

## Organisation

| Chemin | Rôle |
|---|---|
| `src/inspection.py` | Segmentation, reconnaissance et verdict |
| `src/historique.py` | Historique et exports |
| `src/evaluer_kits.py` | Évaluation sur photos réelles |
| `src/pipeline.py` | Chaîne de base du laboratoire |
| `web/` | Serveur Flask et interface |
| `data/kits/` | Photos, masques et vérité terrain |

## Données

Les photos et leurs masques proviennent du sujet CMP3108M, publiés dans le dépôt [astellj/industrial-object-detection](https://github.com/astellj/industrial-object-detection). Les compositions de kits ont été définies pour ce projet.
