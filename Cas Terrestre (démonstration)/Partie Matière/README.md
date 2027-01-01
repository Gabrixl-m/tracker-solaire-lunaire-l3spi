# 🔧 Partie Matière : la mécanique du tracker

[⬅ README du cas terrestre](../README.md) · [Partie Information](../Partie%20Information/README.md) · [Partie Energie](../Partie%20Energie/README.md) · [Fichiers 3D](../Fichiers%203D%20%28CAO%29)

Tout ce qui se fabrique, se visse et se calcule : la tête à fourche imprimée en PETG, le trépied élargi, la visserie, les plans et la note de calcul.

| La tête sur son trépied | La structure, éclatée |
|---|---|
| ![Tête sur le trépied](Images/trepied_fourche_iso.png) | ![Structure éclatée](Images/fourche_structure_eclatee.png) |

## Ce qu'il y a dans ce dossier

| Élément | Contenu |
|---|---|
| **[`Dossier L3/`](Dossier%20L3/README.md)** | Les livrables : dossier de conception, note de calcul, justification DFAM, 34 feuilles de plans, fiches d'interface (communes aux trois parties), contrôle et essais |
| **[`Liste-visserie.pdf`](Liste-visserie.pdf)** | Roulements, tiges, vis, écrous et rondelles : une page à cocher pour acheter |
| [`Images/`](Images) | Rendus, vues éclatées, coupes, plan de perçage de la boîte |
| [`Calculs/`](Calculs) | Graphiques et tableaux : effort des moteurs, casse, rigidité, visserie, stabilité, trépied |
| [`../Fichiers 3D (CAO)/`](../Fichiers%203D%20%28CAO%29) | Les pièces à imprimer (STL, STEP) et les assemblages. Ils restent à part, car les trois parties s'en servent |

## L'essentiel

| Point | Valeur (calculée, pas encore mesurée) |
|---|---|
| Encombrement de la tête | 348 × 202 × 349 mm, pour 350 permis ; aucune pièce imprimée de plus de 200 mm |
| Impression | 28 pièces en PETG, 102 h, 1430 g |
| Transmission | Vis sans fin imprimée (tige en métal de 4 mm au cœur) sur roue de 132 dents hélicoïdales, sur chaque axe |
| Marge des moteurs à 5 m/s | ×6,4 en élévation, ×3,3 en azimut (cas courant) |
| Visserie | 50 vis, toutes dans des écrous ordinaires, aucun insert |
| Stabilité, pieds à 50 cm | Au moins 4,5 fois le vent de 5 m/s ; renversé entre 38 et 42 km/h |

![Effort demandé aux moteurs](Calculs/effort.png)

## Où lire le détail (README du cas terrestre)

| Sujet | Paragraphe |
|---|---|
| Pourquoi une fourche | [§ 1](../README.md#1-pourquoi-une-fourche-et-ce-qui-change) |
| Pièces à imprimer et réglages | [§ 2](../README.md#2-pièces-à-imprimer-a_imprimer-déjà-orientées-sur-le-plateau) |
| Achats, jeux d'ajustement, éprouvette | [§ 3](../README.md#3-pièces-à-acheter), [§ 4](../README.md#4-jeux-dajustement-éprouvette-écrous-et-parois) |
| **Banc d'essai, à faire avant d'imprimer le reste** | [§ 4 bis](../README.md#4-bis-le-banc-dessai-avant-dimprimer-le-reste) |
| Montage pas à pas et serrages | [§ 5](../README.md#5-ordre-de-montage) |
| Trépied élargi, vent | [§ 8](../README.md#8-sur-un-trépied) |
| Couples, marges, tenue, essais | [§ 9](../README.md#9-couples-marges-et-tenue-de-la-version-petg) |
| Contrôle général et chances de réussite | [§ 9 bis](../README.md#9-bis-contrôle-général-avant-dacheter-et-dimprimer) |

## Scripts de cette partie (à lancer depuis la racine du dépôt)

`generate_fourche.py` (CAO et contrôles), `generate_liste_visserie.py`, `render_fourche.py` (images), `verification_*.py` et `simulation_moteurs.py` (calculs), `dossier_l3/` (plans et documents).
