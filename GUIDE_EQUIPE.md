# Guide equipe — soutenance

Projet 17. Duree conseillee : 10 a 12 minutes, plus la demo.

## Repartition

| Membre | Partie | Ce qu'il montre |
|---|---|---|
| Imad Guidouh | Vue d'ensemble et demo | Chaine complete, interface, lecture du compte |
| Zakaria Bejgana | Seuillage | Manuel, Otsu, adaptatif, polarite clair/sombre |
| Zini Ayoub | Morphologie | Bruit, ouverture, trous, fermeture |
| Zakaria Fattah | Contours et comptage | `findContours`, aire minimale, limites |

Chaque membre doit pouvoir expliquer les trois briques, pas seulement la sienne. Le jury pose souvent la question a quelqu'un d'autre.

## Deroule

1. **Probleme.** On veut compter des objets separes sur une image, sans apprendre un modele.
2. **Pourquoi le gris.** Un seuil travaille sur une intensite. La couleur seule ne donne pas un masque unique.
3. **Seuillage.** Sous le seuil : fond ou objet, selon la polarite. Otsu choisit le seuil a partir de l'histogramme. L'adaptatif sert quand la lumiere n'est pas uniforme.
4. **Morphologie.** L'ouverture enleve les petites taches. La fermeture et le remplissage rebouchent les trous.
5. **Contours.** Chaque contour externe assez grand devient un objet. Le compte est le nombre de contours retenus.
6. **Demo.** Dans l'interface : Pièces (14), puis Bruit et décocher "Nettoyer le masque" (le compte monte), puis Lumière inégale (13 en adaptatif).
7. **Limites.** Objets collés (7 puis 10 avec la case de séparation), formes colorées.

## Phrases utiles

- Seuillage : "On force chaque pixel a 0 ou 255. Apres ca, l'objet est une tache blanche, le fond est noir."
- Ouverture : "Une erosion puis une dilatation. Les grains plus petits que le noyau disparaissent."
- Fermeture : "Une dilatation puis une erosion. Les petits trous dans l'objet se rebouchent."
- Contour : "La frontiere de la tache blanche. `RETR_EXTERNAL` ignore les trous a l'interieur, donc un objet troue compte pour un."
- Comptage : "On jette les contours trop petits. Le nombre restant est le compte."

## Questions probables

**Pourquoi pas Canny directement ?**  
Canny donne des bords, pas des regions fermees stables. Pour compter des objets pleins, un masque binaire puis des contours externes est plus direct.

**Pourquoi Otsu et pas toujours 127 ?**  
127 est arbitraire. Otsu cherche le seuil qui separe le mieux deux groupes dans l'histogramme. Sur l'eclairage inegal, meme Otsu echoue : un seul seuil global ne peut pas suivre le degrade.

**Que fait le filtre d'aire ?**  
Il evite de compter le bruit restant comme des objets. Trop haut, on perd un petit objet. Trop bas, on compte une tache.

**Pourquoi watershed n'est pas dans la chaine de base ?**  
Le sujet demande seuillage, morphologie et contours. Watershed est une extension, utile seulement quand les objets se touchent.

## Avant de passer

```bash
python src/run_all.py
python app.py
```

La demo s'ouvre sur http://127.0.0.1:5055.

Verifier que `02_pieces` affiche 14 et que `07_eclairage_inegal` affiche 13 en mode adaptatif.
