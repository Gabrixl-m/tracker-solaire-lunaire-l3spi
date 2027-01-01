# 🔧 Partie Matière : la mécanique du tracker lunaire

[⬅ README du cas lunaire](../README.md) · [Partie Information](../Partie%20Information/README.md) · [Partie Energie](../Partie%20Energie/README.md) · [Fichiers 3D](../Fichiers%203D%20%28CAO%29)

La tête rotative à vis sans fin en aluminium, bronze et inox, le trépied déployable, la visserie et le choix des matériaux pour le vide.

| Vue d'ensemble | La tête à vis sans fin |
|---|---|
| ![Vue d'ensemble](Images/apercu_latitudemoyenne_iso.png) | ![Tête à vis sans fin](Images/apercu_latitudemoyenne_detail_tete.png) |

## Ce qu'il y a dans ce dossier

| Élément | Contenu |
|---|---|
| **[`Visserie/`](Visserie/README.md)** | Guide de la visserie : où va chaque vis, les quantités, les vues éclatées |
| [`Images/`](Images) | Rendus du tracker (latitude moyenne et pôle Sud), de la tête seule et coupes |
| [`Calculs/`](Calculs) | [Optimisation de l'angle des jambes](Calculs/optimisation_angle_jambes.md) et [bilan de masse](Calculs/bilan_masse.csv), pièce par pièce |
| [`../Fichiers 3D (CAO)/`](../Fichiers%203D%20%28CAO%29) | Les assemblages et les pièces seules (STEP) |

## L'essentiel

| Point | Valeur (calculée, maquette de conception) |
|---|---|
| Masse du tracker | 7,4 kg, dont 4,3 kg de trépied (poids sur la Lune : environ 12 N) |
| Trépied | Jambes à 33,0° de la colonne, axe d'élévation à 700 mm du sol |
| Transmission | Vis sans fin en inox sur roue en bronze : 60:1 en azimut, 50:1 en élévation |
| Marge des moteurs sur la Lune | ×21 en élévation, ×61 en azimut |
| Marge des moteurs sur Terre, vent de 10 m/s | ×2,7 et ×2,3 : c'est ce cas qui dimensionne |
| Lubrification | Sèche (MoS₂) : une graisse s'évaporerait dans le vide |

| Coupe par l'axe d'élévation | Coupe des roulements |
|---|---|
| ![Coupe élévation](Images/tete_vis_sans_fin_coupe_elevation.png) | ![Coupe des roulements](Images/tete_vis_sans_fin_coupe_roulements.png) |

## Où lire le détail (README du cas lunaire)

| Sujet | Paragraphe |
|---|---|
| La tête, ses roulements, ses couples | [§ 1](../README.md#1-la-tête-en-version-lunaire) |
| Ce que la Lune impose | [§ 3](../README.md#3-conditions-lunaires-et-réponses-de-conception) |
| Trépied | [§ 5](../README.md#5-trépied) |
| Matériaux | [§ 6](../README.md#6-matériaux) |
| Caractéristiques, vérifications, limites | [§ 7](../README.md#7-caractéristiques-principales), [§ 8](../README.md#8-vérifications-effectuées-par-les-scripts), [§ 9](../README.md#9-limites) |

## Scripts de cette partie (à lancer depuis la racine du dépôt)

`generate_tracker.py` et `generate_tete_vis_sans_fin.py` (CAO et contrôles), `optimisation_angle.py` (jambes), `render_apercu.py`, `render_tete_vis_sans_fin.py` et `render_visserie.py` (images).
