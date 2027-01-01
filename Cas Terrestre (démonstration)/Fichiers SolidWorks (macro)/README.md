# 🧩 Les pièces et l'assemblage SolidWorks

[⬅ README principal](../../README.md) · [Cas terrestre](../README.md) · [Fichiers 3D (CAO)](../Fichiers%203D%20%28CAO%29)

**Les fichiers SolidWorks sont dans [`Pieces SolidWorks/`](Pieces%20SolidWorks)** :

* **[`Tracker_Complet.SLDASM`](Pieces%20SolidWorks/Tracker_Complet.SLDASM), le fichier à ouvrir** : le tracker complet, qui tourne sur ses deux axes ([plus bas](#lassemblage-complet-avec-ses-deux-rotations)) ;
* **les 25 pièces imprimées** : les 23 fichiers de [`a_imprimer/`](../Fichiers%203D%20%28CAO%29/a_imprimer), l'éprouvette et le support du banc d'essai. Ce sont de **vraies pièces paramétrées** : arbre de création,
  esquisses cotées, variables globales ;
* les 33 pièces achetées (vis, roulements, moteurs, panneau, boîte électronique) et le trépied.

> **Pour les ouvrir, il faut le dossier entier** : un assemblage ne contient pas ses pièces, il les cherche à côté de lui. Sur la page d'accueil du dépôt, bouton vert **Code** › **Download ZIP**, tout extraire, puis
> ouvrir `Tracker_Complet.SLDASM` avec SolidWorks 2026 ou plus récent. Une version plus ancienne refuse ces fichiers : y lancer plutôt les deux macros, qui refont tout (essayées seulement avec la version 2026).

**Rien n'a été redessiné à la main** : deux macros SolidWorks ont construit ces fichiers, avec les mêmes cotes que les pièces à imprimer. Il n'y a besoin de les relancer que si la CAO change.

| Macro | Ce qu'elle fait | Dans un vrai SolidWorks 2026 |
|---|---|---|
| **[`Construire_pieces.swb`](Construire_pieces.swb)** | Dessine les 25 pièces imprimées | ✅ **25 sur 25 identiques à l'original**, en 7,6 minutes ([rapport](Rapport_SolidWorks_2026.txt)). 259 esquisses totalement contraintes, 1 189 cotes, 314 équations |
| **[`Construire_assemblage.swb`](Construire_assemblage.swb)** | Dessine les pièces achetées, importe le trépied, et monte le tracker avec ses deux rotations | ✅ **154 composants sur 154 à leur place** ([rapport](Rapport_Assemblage_SolidWorks_2026.txt)) |
| **[`Etude_Moyeu.swb`](Etude_Moyeu.swb)** | Fait l'étude de résistance du moyeu dans SolidWorks Simulation ([plus bas](#létude-du-moyeu)) | Pas encore essayée |

## Lancer la macro

Pour refaire les pièces. Ce n'est pas nécessaire pour ouvrir les fichiers ci-dessus.

1. Télécharger `Construire_pieces.swb` : ouvrir le fichier sur GitHub, puis cliquer sur la flèche de téléchargement (*Download raw file*). Le mettre dans un dossier ordinaire du PC, par
   exemple `Documents\Tracker`, pas dans un ZIP. Si une ancienne version y est déjà, effacer aussi le fichier `Construire_pieces.swp` que SolidWorks a créé à côté.
2. Ouvrir SolidWorks (2015 ou plus récent) et fermer les autres pièces.
3. **Outils › Macro › Exécuter**, puis choisir `Construire_pieces.swb`. S'il n'apparaît pas, changer le type de fichier en bas de la fenêtre pour `*.swb`.
4. La macro demande quelle pièce construire : **`1`** pour la plus simple (une dizaine de secondes), **`TOUT`** pour les 25, ou par exemple `3-7` pour plusieurs pièces.
5. Ne toucher à rien pendant que SolidWorks travaille. Les pièces à dents (9, 15 et 24) sont les plus longues. Le temps total est écrit à la fin du rapport.

**Si SolidWorks refuse d'ouvrir le fichier `.swb`** : Outils › Macro › Nouvelle, donner un nom, tout effacer dans la fenêtre qui s'ouvre, y coller tout le contenu de `Construire_pieces.swb`
(ouvert avec le Bloc-notes), puis appuyer sur F5. Si une liste s'affiche, choisir `main`.

## Ce qu'on obtient

```
Pieces SolidWorks/
  Bague_Moyeu.SLDPRT…      un fichier par pièce, en millimètres
  STEP/                    les mêmes pièces en STEP, pour les comparer ailleurs
  Anciennes versions/      si on relance la macro : les fichiers d'avant, avec un numéro ; rien n'est écrasé
  Rapport.txt              une ligne par pièce : OK ou ECART, volume, surface, nombre de cotes
```

* **Les fonctions et les cotes ont de vrais noms** (« Percages M5 », « Epaisseur »), sans accents ni apostrophes : SolidWorks les supporte mal dans une macro et dans ses équations. Les esquisses sont
  totalement contraintes.
* **Pour changer une cote** : double-clic dessus. Les cotes qui reviennent souvent sont des variables : Outils › Équations (liste plus bas).
* **Chaque pièce est à sa place dans la tête**, et non couchée comme pour l'impression : la forme est la même, seule l'orientation change. Dans un assemblage, les pièces de la tête qui n'existent qu'en un
  exemplaire tombent en place si on fait coïncider leurs origines. Font exception celles de la base (`Socle`, `Fond_Socle`, `Mors_Trepied`), à tourner autour de l'axe vertical, et celles qui ont
  leur propre repère : les pièces en double, les ferrures, le capteur et le support de la plaque.
* **Pour imprimer, garder les STL de `a_imprimer/`** : ils sont déjà orientés sur le plateau.

## Identiques à 100 % ?

**Oui, et c'est vérifié trois fois** : sans SolidWorks, dans SolidWorks 2026, puis sur les fichiers que SolidWorks a écrits.

* **Avant**, sans SolidWorks : chaque pièce a été reconstruite avec les mêmes fonctions et les mêmes cotes que dans la macro, puis comparée au fichier STEP qu'on imprime. Plus grand écart, sur toutes les
  pièces : 0,00002 mm.
* **Pendant**, dans SolidWorks : après chaque fonction, la macro compare le volume et le centre de gravité à ceux de l'original. À la fin, elle compare aussi la surface totale, et un point sur chaque face (sur les
  dents, qui se répètent, une centaine de points). Elle n'écrit **OK** que si tout correspond. Un trou décalé de 0,05 mm, ou trop grand de 0,1 mm, est repéré : essayé.
* **Après**, sur les fichiers de SolidWorks : les 25 STEP qu'il a écrits ont été comparés aux pièces que les scripts Python dessinent, avec 34 306 points pris sur toutes les faces, dans les deux sens
  ([`comparer.py`](../../scripts/solidworks/comparer.py)). Ce contrôle ne se sert pas des mesures de la macro.
* **L'assemblage et les pièces achetées aussi** ont été relus dans les fichiers de SolidWorks ([`relire.py`](../../scripts/solidworks/relire.py)) : les 154 composants sont à la place que donne le modèle Python (écart
  0,000000 mm), et chaque coin et chaque cercle des 33 pièces achetées s'y trouve. Une seule différence : la boîte électronique du commerce a des parois penchées de 1,3°, et ses trous sont percés bien à l'horizontale
  dans SolidWorks, perpendiculaires à la paroi en Python. Sur l'épaisseur de la paroi, cela fait 0,06 mm.

**Ce que SolidWorks 2026 a donné** (plus grand écart avec l'original) :

| Pièces | Mesuré dans SolidWorks, 1 622 points | Mesuré sur ses fichiers, contre les pièces Python |
|---|---|---|
| Les 20 pièces sans filet ni dents | **0,00000 mm** | **0,0000 mm** (0,0004 mm au pire endroit du `Berceau`), **et 0,00000 mm³** de matière en trop ou en moins |
| Les 5 pièces à filet ou à dents (`Couronne_Azimut`, `Vis_Sans_Fin`, `Molette_Vis`, `Ferrure_Secteur`, `Eprouvette_Ajustements`) | **moins de 0,0005 mm** | **moins de 0,0006 mm** (0,002 mm au pire endroit de la vis sans fin) |

Chaque logiciel calcule les surfaces en hélice à sa façon : d'où ces petits écarts, bien plus petits que ce que l'imprimante sait faire. Au-delà de 0,01 mm, la macro le signale.

**Les deux bouts des dents de `Ferrure_Secteur` ne se ressemblent pas, et c'est voulu.** D'un côté, les dents s'arrêtent avant une zone lisse : c'est la piste qui appuie sur le fin de course. De l'autre, le bord
du secteur coupe la dernière dent en biais. La pièce Python est exactement pareille.

## L'assemblage complet, avec ses deux rotations

> **✅ Essayé dans un vrai SolidWorks 2026 (version 3) : tout est bon** ([rapport](Rapport_Assemblage_SolidWorks_2026.txt)). Les 154 composants sont à leur place exacte (écart 0,00000 mm), les deux axes
> tournent, le panneau s'arrête à ses butées, et chaque vis sans fin suit son axe : 66° de vis pour 0,5° de tête ou de panneau.

![Le tracker complet dans SolidWorks 2026, dans les trois positions que la macro essaie : azimut 0° et élévation 40°, 60° et 20°, −120° et 80°](Tracker_Complet_SolidWorks_2026.jpg)

1. Télécharger `Construire_assemblage.swb` et [`Trepied.step`](Trepied.step). Les mettre **dans le même dossier que `Construire_pieces.swb`**, à côté du dossier `Pieces SolidWorks`, où les 25 pièces
   doivent déjà être.
2. Dans SolidWorks, tout fermer : **Fenêtre › Fermer tout**.
3. **Outils › Macro › Exécuter**, puis choisir `Construire_assemblage.swb`. Elle ne pose aucune question. Ne toucher à rien jusqu'au message final : 5 à 6
   minutes la première fois, puis à peu près 1 minute, car les pièces achetées sont gardées.

La macro dessine les 33 pièces achetées (vis, écrous, roulements, moteurs, panneau, boîte électronique), importe le trépied, puis pose chaque pièce à sa place exacte dans cinq sous-ensembles :

| Fichier, dans `Pieces SolidWorks` | Ce qu'il contient | Ce qu'il fait |
|---|---|---|
| **`Tracker_Complet.SLDASM`** | Les cinq sous-ensembles, et leurs contraintes | **Le fichier à ouvrir** |
| `Sous_ensemble_Base` | Trépied, fond, mors, socle, roulements d'azimut, couronne | Ne bouge pas |
| `Sous_ensemble_Tete` | Moyeu, bras, potence, paliers, berceaux, moteurs, boîte électronique | **Tourne en azimut** |
| `Sous_ensemble_Panneau` | Panneau, ses deux ferrures, capteur solaire | **S'incline en élévation** |
| `Sous_ensemble_Vis_Azimut`, `Sous_ensemble_Vis_Elevation` | Vis sans fin, sa tige, sa molette, l'arbre de son moteur | Tournent sur elles-mêmes |

**Pour le faire bouger**, attraper le panneau avec la souris : il s'incline. Attraper un bras : la tête tourne. Si le mouvement est saccadé, supprimer les deux contraintes « Engrenage » (clic droit ›
Supprimer la contrainte, sans l'effacer) : les deux axes tournent quand même.

Dans l'arbre, le dossier *Contraintes* se lit comme le schéma cinématique :

* **quatre pivots** (azimut, élévation, et un par vis sans fin) : deux axes confondus et deux plans confondus, il ne reste qu'une rotation ;
* **deux engrenages** : 132 tours de vis pour un tour de la tête ou du panneau ;
* **les butées d'élévation**, à −4,4° et 94,4°. L'azimut, lui, tourne librement : sa vraie butée est à ±170,6°, et une contrainte d'angle de SolidWorks se retourne au-delà de 180°.

À la fin, la macro fait tourner les deux axes jusqu'à trois positions, vérifie que tout arrive à la bonne place, et enregistre une image de chacune. Tout est écrit dans `Rapport_Assemblage.txt`.

## L'étude du moyeu

Le cahier des charges demande une étude statique dans SolidWorks, avec le poids et le vent, sur au moins une pièce. Cette macro la fait sur le moyeu, la pièce la plus chargée, avec les réglages de la
[note de calcul](../Partie%20Mati%C3%A8re/Dossier%20L3/Note_de_calcul.pdf), § 6.2. Il faut le module **Simulation** de SolidWorks.

> **Pas encore essayée dans un vrai SolidWorks.** Elle l'a été face à un faux module Simulation, qui calcule vraiment avec CalculiX : douze essais réussis, pannes comprises.

1. Dans SolidWorks : **Outils › Compléments**, cocher *SOLIDWORKS Simulation* (case de gauche), puis OK.
2. Mettre [`Etude_Moyeu.swb`](Etude_Moyeu.swb) à côté du dossier `Pieces SolidWorks`, puis tout fermer : **Fenêtre › Fermer tout**.
3. **Outils › Macro › Exécuter**, choisir `Etude_Moyeu.swb`, et ne toucher à rien jusqu'au message final.

**Simulation n'est pas dans la liste des compléments ?** Il n'est pas installé, et toutes les licences ne le comprennent pas :

| Licence étudiante 2026 | Simulation |
|---|---|
| *Design Standard for Students*, gratuite | [Non comprise](https://files.solidworks.com/education/SW_Student_Std_Installation_Guide_ENG%20v3.pdf) : la macro ne peut pas marcher. Il faut un autre PC, par exemple celui de l'école, avec SolidWorks 2026 ou plus récent |
| *Design Premium for Students*, payante ou donnée par l'école | [Comprise](https://files.solidworks.com/education/SOLIDWORKS_Student_Premium_Instructions_2026_v2.pdf), avec le même numéro de série |

Pour savoir laquelle on a, et pour ajouter le module ([guide officiel](https://files.solidworks.com/Supportfiles/SW_Installation_Guide/2026/French/install_guide.pdf)) :

1. Fermer SolidWorks. Dans Windows : **Paramètres › Applications › Applications installées**, choisir SOLIDWORKS, puis **Modifier**.
2. Cliquer sur **Modifier votre installation**. À l'écran **Numéro de série**, garder seulement la ligne *SOLIDWORKS Design*, déjà remplie. Ne pas y cocher *SOLIDWORKS Simulation* : l'installateur demanderait un autre numéro.
3. L'écran **Sélection des produits** donne le nom de la licence, au-dessus de la liste. Avec la *Design Standard*, Simulation n'y est pas : annuler. Avec la *Design Premium*, cocher *SOLIDWORKS Simulation*, qui ne s'ajoute pas tout seul.
4. Lancer la modification, puis rouvrir SolidWorks.

La macro travaille sur une copie, dans un nouveau dossier `Etude du moyeu` : la pièce avec ses deux études, le rapport, et une image de chaque résultat. La pièce d'origine ne change pas. Dans l'étude, on retrouve :

* **les appuis** : le tube tenu sur deux bandes de 7 mm, là où portent les roulements 6806 (lignes de séparation) ;
* **le poids** : 52,8 N, décalé de 52 mm par la boîte électronique ; **le vent** : 1,8 N à 5 m/s, et 29 N à 20 m/s, au centre du panneau. Ce sont deux charges distantes, posées sur le dessus de la bride ;
* **la matière** : PETG imprimé, module 1900 MPa ; un maillage de 3 mm.

La macro vérifie que les appuis reprennent bien la charge posée, puis compare le résultat à celui de CalculiX :

| À retrouver dans SolidWorks | Vent de 5 m/s | Vent de 20 m/s |
|---|---|---|
| Contrainte de von Mises, hors appuis | 2,1 MPa | 6,0 MPa |
| Traction en travers des couches, hors appuis | 1,8 MPa | 6,1 MPa |
| Déplacement maximal | 0,08 mm | 0,23 mm |
| Coefficients de sécurité, dans les couches et en travers (demandé : 2) | 22 et 8,7 | 7,5 et 2,6 |

Ces chiffres dépassent un peu ceux de la note de calcul (2,1 MPa au lieu de 1,9) : ici, les deux bandes d'appui ont des bords nets, comme dans SolidWorks.

## Si une ligne du rapport n'est pas parfaite

| Dans `Rapport.txt` | Ce que ça veut dire | Quoi faire |
|---|---|---|
| `OK`, mais des cotes ou des relations « non posees » | La forme est exacte ; il manque des cotes, citées juste en dessous | Utilisable. Les ajouter à la main si besoin |
| « deuxieme essai, sans cotes ni equations », puis `OK` | La forme est exacte, mais les esquisses ne sont pas cotées | À corriger dans la macro |
| `ECART` | La pièce n'est **pas** identique, ou SolidWorks a refusé une fonction (son nom est écrit) | **Ne pas l'utiliser** : il faut corriger la macro, avec ce rapport |
| « fichier non enregistre » | Le plus souvent, la pièce est déjà ouverte | La fermer, puis relancer |
| « fonction a revoir », sur une ligne `OK` | Un petit écart de volume en cours de route. C'est le cas de la vis sans fin, à cause de son filet : la pièce finie, elle, est bonne | Rien |
| « equation refusee » | La forme et les cotes sont exactes ; il manque une variable ou un lien entre deux cotes | Utilisable |
| « points non mesures » | SolidWorks n'a pas voulu mesurer les points de contrôle. Le volume, la surface et le centre de gravité, eux, sont bons | À corriger dans la macro |
| Lignes « examen », « reglages », « erreur » | Des détails pour corriger la macro à distance | Rien |
| « inclinaison du panneau : oui, facon… » | La façon de bouger le panneau qui a marché pendant les essais | Rien |
| Assemblage : « repris un par un » | SolidWorks n'a pas pris toutes les places d'un coup ; la macro les a corrigées | Rien |
| Assemblage : « Engrenage… non pose », ou « butees… non posees » | Les deux axes tournent, mais la vis ne suit pas, ou le panneau n'a pas de limite | Utilisable. À corriger dans la macro |
| Assemblage : « absents », « Pivot… essais » ou « non atteint » | Il manque une pièce, ou un axe ne tourne pas comme il faut | À corriger dans la macro, avec `Rapport_Assemblage.txt` |

Si SolidWorks demande un modèle de pièce ou des unités, prendre les **millimètres**. S'il propose un diagnostic d'importation pour le trépied, répondre **Non**.

## Les 25 pièces

Le numéro est celui que la macro demande.

<!-- pieces -->
| N° | Pièce | À imprimer | Fonctions | Cotes | Variables globales (mm) |
|---|---|---|---|---|---|
| 1 | **`Bague_Moyeu`**<br>Bague d'arrêt du moyeu | 1 | 2 | 2 | `D_exterieur` 33 · `Ep_bague` 4,5 · `D_percage_M8` 8,4 |
| 2 | **`Bague_Axe`**<br>Bague de l'axe d'élévation | 2 | 3 | 3 | `D_fut` 12 · `Longueur_du_fut` 4,6 · `D_collerette` 23 · `D_percage_M8` 8,3 |
| 3 | **`Moyeu`**<br>Moyeu d'azimut | 1 | 9 | 51 | `D_tube` 29,95 · `D_bride` 95 · `Ep_bride` 11 · `D_percage_M8` 8,4 · `D_percage_M5` 5,6 · `Ecrou_M5_sur_plats` 8,25 |
| 4 | **`Eclisse`**<br>Éclisse : relie les deux pieds des bras | 1 | 6 | 53 | `Ep_eclisse` 9 · `D_percage_M5` 5,6 · `D_lamage_M5` 15,6 |
| 5 | **`Potence`**<br>Coeur et potence d'azimut | 1 | 8 | 51 | `Largeur_du_tenon` 40 · `Hauteur_du_tenon` 20 · `D_percage_M8` 8,4 · `D_percage_M5` 5,6 · `Ecrou_M5_sur_plats` 8,25 |
| 6 | **`Fond_Socle`**<br>Fond du socle, serré sur le manchon du trépied | 1 | 8 | 36 | `D_exterieur` 62 · `D_percage_M5` 5,6 · `D_percage_M3` 3,5 |
| 7 | **`Mors_Trepied`**<br>Mors : serre le manchon du trépied contre le fond | 1 | 6 | 33 | `D_percage_M5` 5,6 |
| 8 | **`Socle`**<br>Socle, roulements d'azimut écartés | 1 | 22 | 55 | `D_exterieur` 62 · `D_interieur` 56 · `D_logement_6806` 42,15 · `D_appui_bague` 40 · `D_percage_M3` 3,5 · `Ecrou_M3_largeur` 5,7 |
| 9 | **`Couronne_Azimut`**<br>Couronne d'azimut, 132 dents | 1 | 12 | 21 | `D_tete_des_dents` 127,551 · `D_percage_M3` 3,5 |
| 10 | **`Berceau`**<br>Berceau : bloc d'entraînement (le même pour les deux axes) | 2 | 13 | 45 | `Largeur_du_tenon` 40,3 · `D_logement_6800` 19,15 · `D_levre` 16 · `D_percage_M3` 3,5 · `Ecrou_M3_largeur` 5,8 · `D_percage_M5` 5,6 |
| 11 | **`Vis_Sans_Fin`**<br>Vis sans fin imprimée, un filet au pas de 3 (la même pour les deux axes) | 2 | 14 | 58 | `D_fond_de_filet` 6,5 · `D_douille` 5,4 · `D_trou_de_la_tige` 4,2 |
| 12 | **`Molette_Vis`**<br>Molette du bout de la vis sans fin | 2 | 8 | 32 | aucune |
| 13 | **`Palier_Axe`**<br>Palier de l'axe d'élévation (le même des deux côtés) | 2 | 15 | 61 | `D_logement_608` 22,15 · `D_levre` 13,2 · `D_percage_M5` 5,6 · `D_percage_M3` 3,5 |
| 14 | **`Ferrure_Gauche`**<br>Ferrure gauche | 1 | 7 | 23 | `D_percage_M8` 8,3 · `Tete_M8_sur_plats` 13,3 · `D_percage_M3` 3,5 |
| 15 | **`Ferrure_Secteur`**<br>Ferrure droite et secteur d'élévation | 1 | 17 | 80 | `Ep_secteur` 10 · `D_percage_M8` 8,3 · `Tete_M8_sur_plats` 13,3 · `D_percage_M3` 3,5 |
| 16 | **`Bras_Droit`**<br>Bras droit, caisson en L | 1 | 10 | 88 | `Largeur_du_bras` 40 · `D_percage_M5` 5,6 · `Ecrou_M5_sur_plats` 8,25 |
| 17 | **`Bras_Gauche`**<br>Bras gauche, caisson en L | 1 | 7 | 66 | `Largeur_du_bras` 40 · `D_percage_M5` 5,6 · `Ecrou_M5_sur_plats` 8,25 |
| 18 | **`Console_Boite_Droite`**<br>Console droite de la boîte électronique | 1 | 7 | 96 | `D_percage_M5` 5,6 · `Ecrou_M5_sur_plats` 8,25 |
| 19 | **`Console_Boite_Gauche`**<br>Console gauche de la boîte électronique | 1 | 7 | 96 | `D_percage_M5` 5,6 · `Ecrou_M5_sur_plats` 8,25 |
| 20 | **`Support_Fin_Course`**<br>Support du fin de course d'élévation | 1 | 5 | 29 | `Ep_du_bras` 10 · `D_percage_M3` 3,5 · `D_pions` 2,2 |
| 21 | **`Capteur_Solaire_Boitier`**<br>Capteur solaire : boîtier noir, croix d'ombre | 1 | 5 | 43 | `Cote_du_boitier` 32 · `Epaisseur_des_murs` 5 |
| 22 | **`Capteur_Solaire_Support`**<br>Équerre du capteur solaire, vissée sur le petit côté du cadre | 1 | 4 | 30 | `D_percage_M3` 3,5 |
| 23 | **`Support_Plaque`**<br>Support imprimé de la plaque électronique | 1 | 4 | 35 | `Largeur_des_traverses` 14 |
| 24 | **`Eprouvette_Ajustements`**<br>Éprouvette d'ajustements, à imprimer en premier | 1 | 28 | 51 | `D_percage_M5` 5,6 · `Ecrou_M5_sur_plats` 8,25 |
| 25 | **`Support_Essai`**<br>Support du banc d'essai | 1 | 6 | 51 | `Largeur_du_montant` 40 · `D_percage_M5` 5,6 · `Ecrou_M5_sur_plats` 8,25 |
<!-- fin -->

## Rendre les fichiers SolidWorks

Le cahier des charges demande les pièces paramétrées **et** l'assemblage complet avec ses mobilités : **les deux sont faits**, et vérifiés dans SolidWorks 2026.

* **À rendre : le dossier `Pieces SolidWorks` entier**, en ZIP (clic droit › *Compresser dans un fichier ZIP*). Il contient `Tracker_Complet.SLDASM`, ses cinq sous-ensembles, les 25 pièces imprimées, les 33
  pièces achetées et le trépied. Ne pas séparer les fichiers. Seul `Anciennes versions`, qui apparaît quand on relance une macro, peut être effacé.
* **Il reste une étude à faire dans SolidWorks** : celle du moyeu, sous le poids et le vent. Une [macro](#létude-du-moyeu) la fait ; à la main, ouvrir [`Moyeu.SLDPRT`](Pieces%20SolidWorks/Moyeu.SLDPRT) et suivre la
  [note de calcul](../Partie%20Mati%C3%A8re/Dossier%20L3/Note_de_calcul.pdf), § 6.2.

Avec un autre logiciel, ouvrir [`Tete_Rotative_Fourche.step`](../Fichiers%203D%20%28CAO%29/Tete_Rotative_Fourche.step) : la tête complète, mais sans cotes ni mouvement.

À dire simplement à l'enseignant : la tête est dessinée en Python (CadQuery), et ces fichiers SolidWorks sont construits par des macros, à partir des mêmes cotes.

## Modifier les macros

Elles sont écrites par les scripts de [`scripts/solidworks/`](../../scripts/solidworks). Seuls les réglages du début se changent à la main : avec ou sans cotes, équations, fichiers STEP.

| Fichier | Rôle |
|---|---|
| `recettes.py` | Les 25 pièces, décrites fonction par fonction comme on les dessinerait dans SolidWorks. Les cotes viennent de `scripts/generate_fourche.py` |
| `esquisses.py` | Les contours, et le calcul automatique des relations et des cotes de chaque esquisse |
| `verifier.py` | **Compare chaque pièce au fichier STEP imprimé**, et note dans `references.json` ce que la macro doit trouver après chaque fonction |
| `comparer.py` | **Compare les fichiers sortis du vrai SolidWorks aux pièces que les scripts Python dessinent** |
| `relire.py` | **Relit l'assemblage et les pièces achetées dans les fichiers SolidWorks** : places, contraintes, formes |
| `moteur.vba`, `macro.py` | La partie fixe de la macro, et le script qui écrit `Construire_pieces.swb` et le tableau ci-dessus |
| `essai_macro.py`, `faux_solidworks.py`, `pont_uno.py`, `api_solidworks.json` | **L'essai sans SolidWorks** : LibreOffice exécute le vrai code de la macro, face à un SolidWorks simulé, réglé sur la documentation officielle, qui contrôle chaque commande et construit vraiment les pièces. Réussi pour les 25 pièces, deux fois : avec les conventions de la documentation, puis avec les conventions contraires |
| `achats.py`, `references_achats.json` | Les 33 pièces achetées, décrites de la même façon et comparées au modèle Python |
| `assemblage.py`, `places.json` | Calcule la place exacte de chaque composant, vérifie que les sous-ensembles ne se déforment pas quand la tête tourne, et écrit `Construire_assemblage.swb` |
| `moteur_assemblage.vba` | La partie fixe de la macro d'assemblage : composants, contraintes, essais de mouvement |
| `essai_assemblage.py`, `faux_assemblage.py` | L'essai de l'assemblage sans SolidWorks, avec un vrai calcul des contraintes |
| `etude_moyeu.py`, `reference_moyeu.json`, `moteur_etude.vba` | Calcule l'étude du moyeu avec CalculiX, et écrit `Etude_Moyeu.swb` |
| `essai_etude.py`, `faux_simulation.py` | L'essai de l'étude sans SolidWorks : un faux module Simulation, mais un vrai calcul |

Si la CAO change, depuis la racine du dépôt :

```
python scripts/solidworks/verifier.py                     # compare les 25 pièces aux fichiers STEP (une minute)
python scripts/solidworks/macro.py                        # réécrit la macro et le tableau
python scripts/solidworks/essai_macro.py documentee TOUT  # l'essaie (quelques minutes ; LibreOffice et python3-uno)
python scripts/solidworks/comparer.py                     # après SolidWorks : compare ses STEP aux pièces Python (deux minutes)
python scripts/solidworks/relire.py                       # après SolidWorks : relit l'assemblage et les pièces achetées (une minute)
python scripts/solidworks/achats.py                       # compare les pièces achetées
python scripts/solidworks/assemblage.py --trepied         # réécrit la macro d'assemblage et le trépied (une minute)
python scripts/solidworks/essai_assemblage.py documentee  # l'essaie
python scripts/solidworks/etude_moyeu.py                  # calcule l'étude du moyeu et réécrit sa macro (deux à trois minutes ; gmsh et CalculiX)
python scripts/solidworks/essai_etude.py documentee       # l'essaie
```
