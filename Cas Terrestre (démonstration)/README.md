# 🌍 Cas terrestre (démonstration en PETG, tête à fourche, moteurs 28BYJ-48)

[⬅ Retour au README principal](../README.md) · [Cas lunaire ➜](../Fichiers%203D%20%28CAO%29/Cas%20Lunaire/README.md)

Une tête à **fourche** entièrement imprimée en PETG, avec le panneau, le capteur solaire et, juste derrière lui, la boîte de l'électronique. Elle est serrée sur le trépied du groupe (§ 8) :

| Vue d'ensemble, panneau à 40° | Côté moteurs |
|---|---|
| ![Sur un trépied](Partie%20Mati%C3%A8re/Images/trepied_fourche_iso.png) | ![Côté moteurs](Partie%20Mati%C3%A8re/Images/trepied_fourche_arriere.png) |
| ![De profil](Partie%20Mati%C3%A8re/Images/trepied_fourche_profil.png) | ![La tête serrée sur le trépied](Partie%20Mati%C3%A8re/Images/trepied_fourche_detail.png) |

C'est **le modèle qu'on construit** : ce document donne tout ce qu'il faut pour le fabriquer, de l'impression à la boîte de
l'électronique. Le panneau, le capteur solaire et le principe de la commande, communs aux deux cas, sont décrits dans le
[README principal](../README.md).

> **Ce dossier est rangé par partie :**
>
> | Dossier | Contenu |
> |---|---|
> | 🔧 **[Partie Matière](Partie%20Mati%C3%A8re/README.md)** | Dossier L3 (plans, note de calcul…), visserie, images, calculs |
> | 💻 **[Partie Information](Partie%20Information/README.md)** | Programmes, implantation des cartes, brochage |
> | 🔋 **[Partie Energie](Partie%20Energie/README.md)** | Schéma électrique, section des fils, bilan sur un an |
> | 📦 **[Fichiers 3D (CAO)](Fichiers%203D%20%28CAO%29)** | Pièces à imprimer et assemblages |
> | 🛒 **[Liste-composants.md](Liste-composants.md)** | Tout ce qu'il faut acheter, pour les trois parties |
>
> Ce README reste le document complet ; celui de chaque partie en est l'entrée courte.

> **Cahier des charges L3 : la tête tient dans 350 × 350 × 350 mm** (le panneau, lui, peut déborder). La CAO mesure
> **348 × 202 × 349 mm** hors panneau, boîte de l'électronique comprise, et aucune pièce imprimée ne dépasse 200 mm. Le trépied n'y est pas compté : avec lui, on
> monte à 889 mm. C'est l'un des 16 écarts à faire valider (§ 9).
>
> **Le dossier du projet est prêt** : plans, analyse fonctionnelle, note de calcul, justification DFAM, fiches d'interface, contrôle et essais, dans
> **[`Dossier L3/`](Partie%20Mati%C3%A8re/Dossier%20L3/README.md)**. Il reste à y mettre les noms, les signatures, les mesures et les essais.
>
> **Moteurs imposés : deux 28BYJ-48** de 12 V, un pour l'azimut et un pour l'élévation. Ils sont 15 à 20 fois moins forts que les
> NEMA du cas lunaire : toute la tête est dessinée pour qu'ils forcent le moins possible (§ 1 et § 9).
>
> **L'électronique est sur la tête, derrière le panneau** (§ 6 bis) : une seule boîte étanche, à l'ombre, et **aucun câble ne descend au trépied**. En
> contrepartie, il porte 5,9 kg : **ses pieds sont écartés à 50 cm de l'axe**, en rallongeant ses trois barres. Il tient alors sans aucun lest (§ 8).
>
> **Nouvelle tête (décembre 2026).** Elle remplace la première tête à fourche, dont la base était en aluminium et le panneau décentré : à l'élévation,
> le moteur force **deux fois moins**, poussée de côté, la structure plie **cinq fois moins**, et un moteur bloqué ne
> casse rien (§ 9). La première tête est archivée, avec ses fichiers, dans [`.modele_terrestre_v1/`](../.modele_terrestre_v1/README.md).
> Les modèles plus anciens sont dans le [modèle idéal personnel](../.modele_ideal_personnel/README.md) (NEMA) et la
> [variante à contrepoids](../.variante_28BYJ-48/README.md).
>
> **Dernière version : tout s'imprime, même les vis sans fin, et il ne reste que 50 vis** (95 avant), aussi solides et aussi rigides (§ 5 et § 9). Elle demande
> 102 heures d'impression : un petit **banc d'essai** (16 h) montre d'abord, avec un vrai moteur et une bouteille d'eau, que la transmission marche (§ 4 bis).
>
> **Tout est calculé et contrôlé sur la CAO ; rien n'est encore mesuré sur une vraie maquette.** Le § 9 dit ce qui vient de fiches
> techniques, ce qui est une hypothèse, et les essais à faire avant de laisser la tête seule dehors. **Contrôle général avant d'acheter et d'imprimer, avec les chances de réussite : § 9 bis.**

**Sommaire**

1. [Pourquoi une fourche, et ce qui change](#1-pourquoi-une-fourche-et-ce-qui-change)
2. [Pièces à imprimer (`a_imprimer/`, déjà orientées sur le plateau)](#2-pièces-à-imprimer-a_imprimer-déjà-orientées-sur-le-plateau)
3. [Pièces à acheter](#3-pièces-à-acheter)
4. [Jeux d'ajustement, éprouvette, écrous et parois](#4-jeux-dajustement-éprouvette-écrous-et-parois)
   * [4 bis. Le banc d'essai, avant d'imprimer le reste](#4-bis-le-banc-dessai-avant-dimprimer-le-reste)
5. [Ordre de montage](#5-ordre-de-montage)
6. [Commande : Heltec WiFi LoRa 32 V4 et 28BYJ-48](#6-commande--heltec-wifi-lora-32-v4-et-28byj-48)
   * [6 bis. La boîte de l'électronique derrière le panneau](#6-bis-la-boîte-de-lélectronique-derrière-le-panneau)
7. [Capteur solaire de la démonstration](#7-capteur-solaire-de-la-démonstration)
8. [Sur un trépied](#8-sur-un-trépied)
9. [Couples, marges et tenue de la version PETG](#9-couples-marges-et-tenue-de-la-version-petg)
   * [9 bis. Contrôle général avant d'acheter et d'imprimer](#9-bis-contrôle-général-avant-dacheter-et-dimprimer)
10. [Fichiers de ce dossier et de l'électronique](#10-fichiers-de-ce-dossier-et-de-lélectronique)
11. [Questions pièges et leurs réponses](#11-questions-pièges-et-leurs-réponses)
12. [Amélioration prévue pour la V2 : viser aussi le sud](#12-amélioration-prévue-pour-la-v2--viser-aussi-le-sud)

## 1. Pourquoi une fourche, et ce qui change

### Le problème du 28BYJ-48

Le 28BYJ-48 (12 V, réducteur intégré 63,68:1) donne au moins **34,3 mN·m** à son arbre : dix fois moins qu'un NEMA 17. Il ne peut pas
porter un panneau dont le poids est loin de l'axe. Il faut donc **équilibrer** le panneau, **démultiplier** beaucoup, et **perdre peu**
en frottement. La tête fait les trois :

![Tête à fourche, panneau à 40°](Partie%20Mati%C3%A8re/Images/fourche_iso.png)

### Les six idées de cette tête

1. **Le panneau est équilibré.** Il pivote entre les deux bras d'une fourche, sur deux vis M8 et deux roulements 608, et l'axe passe
   par le **centre de gravité** de tout ce qui bascule (panneau, ferrures, secteur, capteur) : à 0,2 mm près sur la CAO. Le moteur ne
   porte donc presque pas de poids.
2. **La vis sans fin s'imprime, et une tige en métal de 4 mm glisse en son cœur.** Un rond lisse de préférence, ou une tige filetée ordinaire. Il en faut deux bouts : un pour l'azimut, un pour l'élévation. La molette, vissée au bout comme un bouchon, l'enferme. Ni
   bague d'arrêt, ni cale, ni accouplement : l'arbre du moteur entre directement dans l'autre bout. **La tige est indispensable** : seule, la vis plierait de 1,3 mm et casserait si le moteur le plus fort se bloquait ; avec la tige, elle plie de 0,5 mm au plus.
   Le plastique frotte un peu plus que l'acier (rendement de 0,31, contre 0,37 avec une tige du commerce), mais elle ne coûte que quelques centimes.
3. **Une grande roue de 132 dents hélicoïdales sur chaque axe.** Les dents sont inclinées de 6,4°, comme le filet de la vis, et ouvertes
   aux deux bouts : au moins trois portent ensemble, et la roue peut être **décalée de 2 mm** par rapport à la vis sans rien changer. En
   élévation, la roue n'est qu'un secteur, qui fait corps avec la ferrure vissée au cadre : le couple va des dents au panneau **par la
   matière**, sans aucune vis de pression.
4. **Le moteur, la vis et ses deux roulements sont alignés dans une seule pièce**, le **berceau**, la même pour les deux axes. On y pose la vis avec ses
   roulements, et la roue, en face, l'empêche d'en sortir. Il coulisse sur le bras (ou sur la potence) pour régler le jeu de la denture.
5. **Au centre, une seule poutre.** Une éclisse, les deux bras, la potence et le moyeu sont serrés par quatre boulons M5 et un M8. Des **crêtes en V** entrent dans des
   rainures : rien ne peut glisser, même si le plastique se tasse. Les vis ne font que serrer, c'est la forme des pièces qui tient. Plus de plateau d'aluminium :
   **toute la structure est imprimée**.
6. **L'électronique tourne avec la tête.** La boîte étanche est derrière le panneau, sur deux consoles accrochées aux bras (§ 6 bis) :
   aucun câble ne traverse l'axe d'azimut, rien ne se tord, et la batterie reste à l'ombre.

| Azimut : la couronne, sa vis sans fin, son moteur | Élévation : le secteur, sa vis sans fin, son moteur |
|---|---|
| ![Couronne à dents hélicoïdales](Partie%20Mati%C3%A8re/Images/fourche_roue_azimut.png) | ![Secteur à dents hélicoïdales](Partie%20Mati%C3%A8re/Images/fourche_roue_elevation.png) |

| Axe | Roue | Rapport | Couple disponible à la roue | 90° en | Résolution |
|---|---|---|---|---|---|
| Élévation | Secteur de 132 dents au tour, Ø126 mm | 132 : 1 | 0,95 N·m | 13 min | 0,0007° par demi-pas |
| Azimut | Couronne de 132 dents, Ø126 mm | 132 : 1 | 0,95 N·m | 13 min | 0,0007° par demi-pas |

(Couple : cas courant, moteur dans la moyenne et denture graissée ; le § 9 donne aussi le cas le plus défavorable.) C'est lent pour une
mise en position (0,11°/s), sans importance pour le suivi, qui ne fait que des corrections de 0,5° (§ 7).

### Ce qui change par rapport à la première tête

| | Première tête | **Cette tête** |
|---|---|---|
| Effort demandé au moteur d'élévation, sans vent / à 5 m/s / à 10 m/s | 21 % / 34 % / 72 % de son couple | **9 % / 17 % / 38 %** |
| Effort demandé au moteur d'azimut | 13 % / 25 % / 60 % | **17 % / 27 % / 57 %**, avec la boîte de l'électronique en plus (2,8 kg) |
| Marge à 5 m/s de l'axe le plus faible : cas courant (1 cas sur 100) | ×2,4 (×1,1) | **×3,3 (×1,4)** |
| Centre de gravité de ce qui bascule | à 9,3 mm de l'axe | **à 0,2 mm** |
| Vis sans fin | imprimée, seule, dents de 2,5 mm | **imprimée, dents de 3 mm, raidie par une tige en métal de 4 mm** |
| Couple transmis au panneau par | une vis de pression sur un méplat limé | **la matière : secteur et ferrure en une pièce** |
| Haut d'un bras poussé de côté avec 5 kg | plie de 35 mm (23 MPa) | **7 mm (14 MPa)** |
| Butées mécaniques | aucune | **sur les deux axes** |
| Course d'azimut | ±180° | ±168° (butées à ±170,6°) |
| Électronique | boîtier au pied du trépied, câbles qui se tordent | **derrière le panneau, aucun câble ne traverse l'axe** |
| Pièces hors imprimante | plateau d'aluminium découpé, 4 tiges à limer | **rien à fabriquer : une boîte et un cadre à percer** |
| Inserts à chaud | 32 | **aucun** : que des écrous ordinaires |
| Impression | 18 pièces, 41 h, 560 g | 28 pièces, 102 h, 1430 g |

En contrepartie, elle est plus longue à imprimer, plus lourde (3,1 kg contre 2,5 avec le panneau, et 5,9 kg avec la boîte de
l'électronique).

### Tenir dans 350 × 350 × 350 mm

L'axe d'élévation est parallèle au petit côté du panneau (253 mm) : les bras n'encadrent que ce côté-là.

| Dimension de la structure (hors panneau) | Valeur mesurée sur la CAO | Limite |
|---|---|---|
| Largeur (axe d'élévation) | **348 mm** | 350 |
| Profondeur, boîte de l'électronique comprise | **202 mm** | 350 |
| Hauteur | **349 mm** | 350 |

Le panneau, long de 356 mm, pend de 178 mm sous l'axe quand il est vertical : l'axe est donc à 306 mm au-dessus de la collerette du trépied. Il reste
**au moins 3 mm** entre le panneau et la structure sur toute la course. Une cale ou un câble mal placé peut suffire à les faire toucher :
**faire parcourir toute la course à la main avant de brancher les moteurs** (§ 5).

### Ce qui change, pièce par pièce, par rapport au cas lunaire

| Élément | Cas lunaire | Démonstration sur Terre (ce document) |
|---|---|---|
| Support du panneau | Chape et chapeau en U, panneau sur deux rails, Al 6061-T6 | **Fourche** : deux bras-caissons, une potence, une éclisse et un moyeu en **PETG imprimé**, serrés par quatre boulons M5 et un M8 |
| Pivots d'élévation | Inox 17-4PH Ø8 (dont un en D), sur 608 | **Deux vis M8**, sur un 608 de chaque côté |
| Vis sans fin | Inox 17-4PH, Ø12 et Ø16 | **PETG imprimé**, Ø10,4, un filet au pas de 3 mm, une tige en métal de 4 mm au cœur |
| Roues | Bronze CuSn12, 60 et 50 dents | **PETG imprimé, 132 dents hélicoïdales** au pas de 3 mm : une couronne et un secteur |
| Moteurs | NEMA 17 et NEMA 11 (version vide) | **2 × 28BYJ-48 12 V** |
| Accouplements | Al 7075-T73, Ø19 × 25 | **Aucun** : l'arbre du moteur entre dans le bout de la vis |
| Drivers | TMC2209 | **ULN2003A + ESP32-C3** (§ 6) |
| Panneau | Velleman SOL10P | Velleman SOL10P : **cadre percé de 5 trous** (ferrures) dans les grands côtés, et d'un sixième pour le capteur |
| Capteur solaire | Boîtier à croix et équerre, Al, photodiodes qualifiées | Boîtier et équerre **imprimés** (PETG noir), photodiodes BPW34 ; sur le **petit côté haut** du cadre |
| Roulements | 6806, 608, 685 **ZZ** en acier 440C | 6806, 608, **6800 ZZ** en acier standard |
| Lubrification | MoS₂ sec | **Graisse PTFE**, obligatoire |

Le cas lunaire, lui, **n'est pas modifié**.

### Ce qui a été vérifié sur la CAO

`scripts/generate_fourche.py` assemble la tête complète (152 pièces, toute la visserie et la boîte de l'électronique comprises) et contrôle :
* **aucune interférence**, dans dix positions qui vont d'une butée à l'autre sur les deux axes ; ni avec le trépied, sur lequel la base se pose sans rien toucher ;
* **garde du panneau** : 3,0 mm au moins, de −4° à 94° ;
* **garde de ce qui tourne** : 1,2 mm au moins au-dessus de la couronne, qui est fixe (hors roulements et dents) ;
* **engrènement** : la vis et les dents ne se chevauchent jamais, **contrôlé jusqu'aux deux butées** (−4,4° et 94,4°) ; le plus petit écart est de 0,14 mm ;
* **butées** : le panneau s'arrête à −4,5° et 94,5°, l'azimut à ±170,6° ;
* **montage** : chaque ensemble peut vraiment être amené à sa place, dans l'ordre du § 5, sans rien toucher ;
* **encombrement** : 348 × 202 × 349 mm ;
* **boîte de l'électronique** : tout tient dedans, et elle s'enlève d'un bloc sans rien toucher (§ 6 bis) ;
* partie qui bascule : **1,35 kg, centre de gravité à moins de 0,2 mm de l'axe** ; partie qui tourne : 6,0 kg au plus, boîte comprise,
  portée par les roulements.

## 2. Pièces à imprimer (`a_imprimer/`, déjà orientées sur le plateau)

**28 pièces, en 23 fichiers** : ceux qui finissent par `_x2` s'impriment deux fois. Tous sont déjà orientés et posés sur le
plateau (z = 0). **Aucun support n'est nécessaire** : il n'y a que de petits ponts. Le trancheur les signale sur les ferrures, les paliers et la potence : c'est normal, il y a de la place dessous.

![Pièces à imprimer](Partie%20Mati%C3%A8re/Images/fourche_pieces_a_imprimer.png)

| Pièce | Qté | Temps, matière | Remarque |
|---|---|---|---|
| `Bras_Droit` | 1 | 16 h 35, 209 g | Caisson en L, 200 mm de haut, 40 mm d'épaisseur. Couché. Porte le palier droit et le berceau d'élévation ; 4 écrous M5 noyés côté panneau ; dans le pied, les crêtes en V et l'encoche de la console |
| `Bras_Gauche` | 1 | 15 h 10, 192 g | Le même, sans les trous du berceau |
| `Potence` | 1 | 5 h 30, 103 g | **100 %** : le boulon central s'appuie dessus. Au centre, entre les deux bras ; son bout porte le berceau d'azimut ; rainure du capteur Hall dessous. Sur le côté |
| `Eclisse` | 1 | 2 h 15, 39 g | **100 %, avec une bordure (brim) de 4 mm.** Plaque de 9 mm qui relie les bras et la potence par-dessus ; rainures dessous |
| `Moyeu` | 1 | 7 h 10, 133 g | **100 %** : toute la tête passe par lui. Tube Ø30 dans les 6806 et bride Ø95. Tube vers le haut ; 4 écrous M5 noyés ; ergot de butée d'azimut |
| `Bague_Moyeu` | 1 | 15 min, 5 g | **100 %.** Sous le 6806 bas, serrée par le boulon central |
| `Console_Boite_Droite`, `Console_Boite_Gauche` | 1 + 1 | 2 × 5 h 05, 2 × 66 g | En miroir. Portent la boîte de l'électronique, derrière le panneau (§ 6 bis) : un crochet entre dans le pied du bras. Couchées sur leur joue ; 1 écrou M5 noyé |
| `Socle` | 1 | 5 h 50, 74 g | Ø62, debout, ouverture en bas ; cône à 45° sous le logement du 6806 bas ; sortie des câbles ouverte par-dessous |
| `Fond_Socle` | 1 | 2 h 30, 36 g | **100 %.** Se pose sur la collerette du trépied (§ 8). À l'envers : son toit est sur le plateau |
| `Mors_Trepied` | 1 | 55 min, 14 g | **100 %.** Serre le manchon du trépied contre le fond. **Mesurer le manchon avant d'imprimer ces deux pièces** (§ 8) |
| `Couronne_Azimut` | 1 | 7 h 15, 121 g | **100 %.** 132 dents hélicoïdales, Ø128 ; trou de l'aimant et ergot de butée dessus |
| `Ferrure_Secteur` | 1 | 4 h 50, 81 g | **100 %.** Ferrure droite du panneau et secteur denté, d'une seule pièce ; ergots de butée d'élévation ; un petit trou au bout, pour la ficelle du banc d'essai |
| `Ferrure_Gauche` | 1 | 1 h 15, 21 g | **100 %.** Ferrure gauche du panneau |
| `Vis_Sans_Fin_x2` | 2 | 2 × 1 h 10, 2 × 6 g | **100 %, couches de 0,12 mm, sans support.** Debout, côté moteur en bas, avec une bordure (brim) de 5 mm. **En imprimer trois à la fois**, à 3 cm l'une de l'autre (3 h 30) : seule, chaque couche ne dure que 7 secondes et le plastique n'a pas le temps de refroidir. La troisième est de rechange |
| `Molette_Vis_x2` | 2 | 2 × 20 min, 2 × 4 g | **100 %, sans support**, la face au trou à méplats sur le plateau. Se visse au bout de la vis sans fin : tient le roulement, enferme la tige, et sert à tourner la vis à la main |
| `Berceau_x2` | 2 | 2 × 3 h 50, 2 × 47 g | Porte le moteur, la vis sans fin et ses deux 6800. Le même pour l'azimut et l'élévation. Ses deux creux vers le haut |
| `Palier_Axe_x2` | 2 | 2 × 3 h 20, 2 × 52 g | **100 %.** Coiffe le haut d'un bras : logement du 608, doigt de butée. Le même des deux côtés |
| `Bague_Axe_x2` | 2 | 2 × 10 min, 2 × 2 g | **100 %.** Entre le 608 et l'écrou M8, de chaque côté |
| `Support_Fin_Course` | 1 | 50 min, 10 g | Porte le micro-rupteur, enfilé sur deux pions, contre le palier droit |
| `Support_Plaque` | 1 | 1 h 30, 21 g | Dans la boîte : la plaque de l'électronique y glisse, devant le régulateur |
| `Capteur_Solaire_Boitier` | 1 | 1 h 20, 18 g | **PETG noir, 100 %** : il doit être opaque (§ 7). Croix en haut |
| `Capteur_Solaire_Support` | 1 | 1 h 00, 12 g | Équerre du capteur, sur le petit côté haut du cadre ; le boîtier y glisse dans deux rails |

**102 heures et 1430 g au total** (PrusaSlicer, avec les réglages ci-dessous, sur une imprimante courante ; une machine rapide
divise ce temps par deux ou trois). Prendre **deux bobines de 1 kg** : une pièce ratée arrive. La plus grande pièce fait 200 mm : elle tient sur un plateau de 210 × 210 mm, mais sans bordure à ses deux bouts.

À part, hors de `Fichiers 3D (CAO)/a_imprimer/` : l'éprouvette (§ 4), et `Support_Essai`, pour le banc d'essai (§ 4 bis). Pour ce support, 3 périmètres et 15 % suffisent : 2 h 55, 41 g.

**Réglages** :
* PETG, buse de 0,4 mm, couches de 0,2 mm (**0,12 mm pour les vis sans fin**), **4 périmètres**, 5 couches pleines dessus et 4 dessous ;
* **100 % de remplissage pour les pièces qui portent l'effort des moteurs ou toute la tête** : vis sans fin, molettes, couronne, ferrures, paliers, bagues, éclisse, potence, moyeu, fond et
  mors ; et pour le boîtier du capteur solaire, qui doit être opaque. **40 %**, en gyroïde, pour toutes les autres ;
* compensation de la patte d'éléphant (≈ 0,2 mm) ; bordure (brim) sous les bras, qui sont longs, et sous les vis sans fin, qui sont hautes et fines ;
* teinte **claire** : un PETG noir en plein soleil d'été peut approcher sa température de ramollissement (≈ 80 °C). Seul le boîtier du
  capteur solaire est noir, et il ne porte rien.

**Pourquoi ces orientations.** Une pièce imprimée résiste trois fois moins quand on écarte ses couches que quand on tire dedans
(16 MPa contre 45). Les bras, les consoles, les paliers et les ferrures sont donc couchés : les efforts du vent, du poids et des moteurs restent
**dans le plan des couches**. Le tube du moyeu et les vis sans fin, eux, sont debout, mais du métal les renforce : le boulon central
M8 × 80 garde comprimées les couches du moyeu, et une tige de 4 mm plie à la place des couches de chaque vis sans fin. Les dents sont dans le plan des couches, dans la couronne comme dans le secteur. Les flancs du filet sont inclinés de
25° : imprimés debout, ils ne laissent aucun cordon dans le vide.

**Par quoi commencer** : l'éprouvette, les vis sans fin et une molette (§ 4, 6 h), puis les autres pièces du **banc d'essai** (§ 4 bis). Le fond et le mors (3 h 25) s'essaient aussi tout seuls, sur
le trépied (§ 8). Ensuite, le socle, la couronne et le moyeu ; puis **l'éclisse et la potence, à emboîter à la main dans le moyeu avant de lancer les deux bras** (32 h).

## 3. Pièces à acheter

La liste complète, avec les noms à chercher, les quantités, les prix indicatifs et l'électronique, est dans
**[`Liste-composants.md`](Liste-composants.md)**, et la feuille à cocher pour commander dans
[`Liste-visserie.pdf`](Partie%20Mati%C3%A8re/Liste-visserie.pdf). En résumé, pour la mécanique :

| Article | Qté |
|---|---|
| Roulement **6800ZZ**, 10 × 19 × 5 mm (vis sans fin) | 4 |
| Roulement **6806ZZ**, 30 × 42 × 7 mm (azimut) | 2 |
| Roulement **608ZZ**, 8 × 22 × 7 mm (élévation) | 2 |
| **Tige en métal de 4 mm** : rond lisse de préférence (acier, inox, aluminium ou laiton), ou tige filetée M4 ordinaire, 1 m à scier en 2 × 62 mm (cœur des deux vis sans fin, azimut et élévation) | 1 |
| **Moteur 28BYJ-48, 12 V** : en prendre trois, monter les deux plus forts (§ 9) | 3 |
| Vis M8 à tête hexagonale : × 80, × 40 et × 30 (les deux dernières sciées dans des × 80) ; 3 écrous ; 2 rondelles moyennes de 18 mm | 3 |
| Vis M5 à tête ronde : 6 × M5×40, 12 × M5×25, 12 × M5×12 ; 30 écrous ; 32 rondelles moyennes de 12 mm | 30 |
| Vis M3 × 12 à tête ronde (ou CHC) ; 17 écrous | 17 |
| **Plat en aluminium 15 × 2 mm**, 1 m (les trois rallonges du trépied, § 8) | 1 |
| **Boîte de dérivation étanche** IP55, 220 × 170 × 90 mm, à percer (§ 6 bis) | 1 |
| **Graisse PTFE** : obligatoire (§ 9) | 1 |
| **Silicone** (joint de salle de bains, neutre de préférence) : bloque les vis (§ 5) | 1 |
| **Papier de verre fin** (grain 120) : une bande dans le serrage du trépied (§ 8) ; **cordelette**, 3 m : relie les trois pieds (§ 8) | 1 + 1 |

**50 vis, de 7 sortes, et 134 petites pièces en tout** (écrous et rondelles compris) ; la version précédente en demandait 95 et 248. **Des sachets de vis de magasin suffisent** : les écrous et les rondelles
sont dedans. Pas de frein-filet : ce produit peut fendre le PETG. Une goutte de silicone le remplace (§ 5).

**Le cadre du panneau est à percer** (Velleman SOL10P, cadre en aluminium) :
* **5 trous Ø3,4 dans les deux grands côtés** (356 mm), pour les ferrures : 2 de chaque côté, à 15 mm de part et d'autre du milieu, 2 mm plus près du dos que le milieu
  de l'épaisseur ; et, **du côté du secteur denté**, un troisième au milieu, à 6 mm du dos. Le gabarit est la ferrure elle-même ;
* **1 trou Ø3,4 au milieu de l'un des petits côtés** (253 mm), pour l'équerre du capteur solaire, qui sert aussi de gabarit.

Les parois du cadre ne font que 1,5 mm : les écrous M3 sont posés **dans** le cadre, et on les atteint par le dos ouvert du panneau.

### Roulements

| Réf. | Dimensions | Qté | Emplacement |
|---|---|---|---|
| **6800ZZ** | 10 × 19 × 5 mm | 4 | Deux par vis sans fin, un de chaque côté du filet, dans les creux du berceau |
| **6806ZZ** | 30 × 42 × 7 mm | 2 | Azimut : en haut et en bas du socle, écartés de 32 mm |
| **608ZZ** | 8 × 22 × 7 mm | 2 | Élévation : un dans chaque palier, en haut des bras |

* Prendre des **ZZ** : graissés à vie, à ne pas ouvrir. Les joints en caoutchouc des 2RS frottent, et avec de si petits moteurs c'est du
  couple perdu.
* **Montage** : pousser sur la bague qu'on emmanche. Dans un logement, c'est la bague extérieure : utiliser une douille de son diamètre,
  jamais un outil posé sur la flasque.

### Moteurs

Le **28BYJ-48 12 V** est livré avec sa carte **ULN2003** dans les kits courants (la carte accepte 5 à 12 V). La fiche technique du moteur reçu est celle du 12 V ; les cotes ci-dessous en viennent.

| Caractéristique | Valeur |
|---|---|
| Alimentation | **12 V**, unipolaire, 5 fils (rouge = commun) |
| Résistance d'une bobine | **200 Ω ±7 %**, soit **60 mA** par bobine allumée (≈ 1,4 W avec deux bobines) |
| Réduction intégrée | 64:1 nominal, **63,68:1** mesuré ; environ 4076 demi-pas par tour de l'arbre de sortie |
| Couple de sortie | **> 34,3 mN·m** à 120 Hz ; couple d'auto-maintien ≥ 450 gf·cm, frottement 800 à 1800 gf·cm ; fréquence de fonctionnement indiquée : 100 pas/s |
| Arbre de sortie | Ø5 à deux méplats (3 mm entre méplats, longueur 6 mm depuis le bout), **10 mm au-dessus de la face du corps** (bossage de 1,5 mm compris), **décentré de 8 mm** par rapport au corps ; méplats perpendiculaires à la ligne des oreilles |
| Fixation | corps Ø28 mm, deux oreilles à 35 mm d'entraxe, bossage Ø9 × 1,5 mm |
| Masse | environ 30 g |

> **Moteurs en 12 V (confirmé).** La fiche technique est celle du 28BYJ-48 **12 V**. Il est alimenté en **12 V**, par le 12 V du tracker (après le wattmètre A5), directement sur la carte ULN2003 (elle accepte 5 à 12 V). **Un 12 V alimenté en 5 V ne donnerait qu'environ 2,4 fois moins de couple (5/12) : ne jamais le brancher sur le 5 V de U1.** À réception, vérifier l'étiquette « 12V » et les 200 Ω entre le fil rouge et chaque autre fil. Le couple annoncé (34,3 mN·m) est mesuré à 120 demi-pas par seconde. Le programme va à 167, avec deux bobines à la fois : en simulation, il tient mieux la charge que le réglage de la fiche, et ralentir n'aide presque pas (§ 6 et § 9).

Sources : [fiche technique 28BYJ-48](https://cdn.shopify.com/s/files/1/0015/7571/4865/files/datasheet_28BYJ-48.pdf),
[fiche 52Pi](https://wiki.52pi.com/images/3/3a/Stepper-Motor-28BJY-48-Datasheet.pdf). Ces cotes
viennent de fiches techniques courantes : **à vérifier au pied à coulisse sur les moteurs
reçus** (§ 9).

## 4. Jeux d'ajustement, éprouvette, écrous et parois

| Ajustement | Cote imprimée | Pourquoi |
|---|---|---|
| Logements des roulements (608, 6800, 6806) | **+0,15 mm** sur le diamètre | Les trous imprimés sortent plus petits ; on obtient un serrage léger |
| Moyeu dans les 6806 ; vis sans fin dans les 6800 | **Ø29,95** ; **Ø9,95** | Serrage léger de la bague intérieure |
| Denture | 0,15 mm de matière en moins sur chaque flanc, et 0,1 mm de plus à l'entraxe | Il reste 0,30 mm de jeu : les défauts d'impression ne font pas coincer |
| **Arbre du moteur dans le bout de la vis** | **+0,4 mm** | Large exprès : un moteur fixé un peu de travers ne force pas. Dans la face extérieure de la molette, qui sert à l'essayer seul : +0,2 |
| Vis sans fin dans le berceau, en long | **0,4 mm** en tout | Le plastique rétrécit de 0,2 à 0,4 % en refroidissant : sans ce jeu, les deux roulements seraient pincés |
| Tige de 4 mm au cœur de la vis sans fin | **Ø4,2** | Elle glisse à la main ; rien à coller, la molette l'enferme |
| Molette sur le filet du bout de la vis sans fin | **0,4 mm** sur le diamètre | Pas de 2 mm, flancs à 45° : elle se visse à la main, comme un bouchon de bouteille |
| Glissières des berceaux et des paliers sur les bras | **+0,15 mm** de chaque côté | Ils coulissent à la main, puis les boulons M5 les serrent |
| **Crêtes en V** (bras, potence) dans leurs rainures (moyeu, éclisse) | **aucun jeu** sur les flancs, 0,3 mm au sommet | En serrant, elles se placent toutes seules, et rien ne glisse ensuite |
| Logements des écrous M5 | 8,25 mm sur plats | L'écrou entre à la main et ne tourne pas |
| Trous de passage | M5 : 5,6 ; M3 : 3,5 ; M8 : 8,3 (axe) et 8,4 (centre) | |
| Fond et mors sur le manchon du trépied | **+0,3 mm** sur le diamètre (Ø21,3 en bas, Ø20,95 en haut) | Le manchon est un peu conique et relevé sur photos : à mesurer. Le serrage rattrape 1 mm |
| Fentes des écrous M3, sur le côté du socle | 5,7 mm de large, 2,6 de haut | L'écrou (5,5 × 2,4) y glisse à la main et ne peut pas tourner |
| Grands trous couchés à l'impression (écrou M8 de la potence, boulons des consoles) | **en goutte** | Le haut d'un trou horizontal s'affaisse : la goutte ajoute deux pans à 45° |

**Imprimer d'abord l'éprouvette** `Eprouvette_Ajustements.stl` (2 h 10, 26 g), **les vis sans fin** (trois à la fois, 3 h 30) **et une molette** (20 min), avec les réglages du § 2. L'éprouvette contient :
* **un morceau de couronne de 15 dents** : poser la vis sans fin dessus et la faire rouler. Elle doit s'engager à fond, sans forcer,
  avec un tout petit jeu. **Si elle coince, ne pas imprimer la couronne** : baisser le débit de 2 à 3 % ou régler la compensation
  horizontale (XY), et recommencer ;
* **un bout de vis sans fin**, debout : un 6800 doit s'y enfiler en forçant légèrement, et l'arbre du moteur y entrer librement ;
* trois logements de **6800** (−0,1 mm, la cote prévue, +0,1 mm), un logement de **608** et un logement d'écrou M5 ;
* un logement de **6806** et, posé à part au milieu, **un bout du tube du moyeu** : le même 6806 doit entrer dans l'un et s'enfiler sur l'autre, en forçant légèrement. Ce sont les ajustements du socle et du
  moyeu (13 h d'impression à eux deux).

**La vis sans fin**, d'abord : la faire rouler sur une table bien plate. Elle doit rouler sans battre : si on voit plus de 0,2 mm de jour qui apparaît et disparaît, elle est tordue, prendre une autre des trois.

**La molette**, elle, s'essaie sur la vis sans fin : elle doit se visser à la main **jusqu'au bout**, et la tige de 4 mm glisser dedans. Un peu dure au début ?
La visser et la dévisser quelques fois : le filet se rode. Toujours trop dure : augmenter `jeu` de 0,1 mm dans `BOUT` (`scripts/generate_fourche.py`).

Les roulements doivent entrer **en forçant légèrement**, et ne pas ressortir tout seuls. Si une autre cote convient mieux :
1. changer la valeur `roulement` (ou `moyeu`) dans `AJUSTEMENTS["petg"]` (`scripts/generate_tracker.py`), et `D608`, `D6800`, `D_PORTEE` ou `JEU_ARBRE` dans
   `scripts/generate_fourche.py` ;
2. relancer `python scripts/generate_fourche.py pieces`.

### Écrous du socle et épaisseurs de paroi

**Aucun insert à chaud** : toutes les vis se serrent dans des écrous ordinaires. Les six vis M3 du **socle** (3 dessous pour le fond, 3 dessus pour la couronne) ont chacune une **fente sur le côté** : on y glisse un écrou M3, qui ne peut plus
tourner. C'est plus solide qu'un insert (il faudrait 970 N pour qu'il traverse le plastique, contre 790 pour arracher un insert), les écrous sont déjà dans le sachet de vis M3, et il n'y a rien à poser au fer à souder.

**Épaisseurs de paroi** : `scripts/verifier_parois.py` a mesuré les pièces sans denture (`FOURCHE=1 python scripts/verifier_parois.py 0.3 1.6 Berceau Potence`,
par exemple) : les parois font **1,6 mm au moins**, soit 4 périmètres, sauf à deux endroits qui ne portent aucun effort : le boîtier du capteur solaire (1,0 mm au
plancher, 1,2 mm entre les photodiodes) et le toit du fond, au-dessus du manchon (1,2 mm). La couronne, le secteur et la vis sans fin ne sont pas contrôlés ainsi : le sommet des dents
fait 0,8 mm, celui du filet 0,6 mm, et il reste 1,1 mm de plastique entre le fond du filet et la tige. Leur tenue est calculée au § 9. **On les garde telles quelles** : le trancheur les
remplit, avec deux cordons côte à côte au sommet des dents, et 5 couches pleines ou plus ailleurs (détail dans la [justification DFAM](Partie%20Mati%C3%A8re/Dossier%20L3/Justification_DFAM.pdf), § 4).

## 4 bis. Le banc d'essai, avant d'imprimer le reste

**La plus grande peur, c'est de tout imprimer, de tout monter, et que le moteur ne tourne pas.** Ce banc répond à cette question en premier : **16 heures d'impression au lieu de 102**, un seul moteur, et une
bouteille d'eau.

![Le banc d'essai : le moteur lève une bouteille d'eau](Partie%20Mati%C3%A8re/Images/fourche_banc_essai.png)

Ce sont les **vraies pièces** de l'axe d'élévation : elles se remontent ensuite sur la tête. Une seule pièce est en plus, le support.

| À imprimer | À avoir sous la main |
|---|---|
| `Berceau_x2`, `Vis_Sans_Fin_x2`, `Molette_Vis_x2`, `Palier_Axe_x2`, `Bague_Axe_x2` : **un seul** de chaque | Un moteur 28BYJ-48 de 12 V et sa petite carte ULN2003, un ESP32-C3, un bloc 12 V (1 A suffit) |
| `Ferrure_Secteur` | 2 roulements 6800ZZ, 1 roulement 608ZZ, graisse PTFE |
| `Support_Essai` (3 périmètres, 15 %) | 1 bout de tige en métal de 4 mm (62 mm), 1 vis M8 × 40 et son écrou, 4 vis M5 × 25 avec écrous et rondelles, 2 vis M3 × 12 et écrous |
| | Un serre-joint, de la ficelle, une bouteille d'eau de 1 litre, un feutre |

0. **Mesurer le moteur avant de le brancher** : au multimètre, entre le fil rouge et chacun des quatre autres. **130 à 260 Ω** : bon (200 d'après la fiche). 60 à 130 Ω : il chauffera trop, en
   demander un autre. **Moins de 60 Ω : c'est un moteur de 5 V, il grillerait sous 12 V.** Certains vendeurs les mélangent.
1. Assembler la vis sans fin et la poser dans le berceau (§ 5, étapes 1 à 3). Ne pas oublier la tige : sans elle, la vis pourrait casser si le moteur se bloque. Presser le 608 dans le palier.
2. Mettre 4 écrous M5 dans le support et enfiler le berceau par le haut, sans serrer.
3. Mettre la vis M8 dans la ferrure du secteur, coiffer le support avec le palier, enfiler la bague d'axe et serrer l'écrou M8 (§ 5, étapes 16 à 18). Le secteur doit tourner librement.
4. Régler le jeu des dents avec deux feuilles de papier, graisser et faire le test à la ficelle (§ 5, « Réglage du jeu »). Monter le moteur en dernier.
5. Serrer le support **au bord d'une table**, le secteur au-dessus du vide. Pendre la bouteille pleine au petit trou du secteur, **2 cm plus bas que l'axe**.
6. Faire un trait de feutre sur la molette, et un autre en face sur le berceau.
7. Envoyer le programme [`Partie Information/Programmes/essai_moteur/essai_moteur.ino`](Partie%20Information/Programmes/essai_moteur/essai_moteur.ino) à l'ESP32-C3 (le câblage est écrit en haut du fichier), et appuyer sur son bouton BOOT. **La bouteille
   doit monter** ; si elle descend, appuyer pour arrêter, puis encore une fois : le moteur repart dans l'autre sens. Il fait dix tours dans un sens, en 4 minutes, revient, et recommence.
8. Le laisser faire **quatre allers-retours**, une bonne demi-heure. À chaque retour, **les deux traits doivent se retrouver face à face** : sinon, le moteur a perdu des pas.

| Ce que le moteur lève | Ce que cela veut dire |
|---|---|
| **1 litre** (0,55 N·m sur la roue) | **Imprimer le reste.** Même si le frottement et la force du moteur étaient très mal connus, plus de 99,9 % des têtes montées avec ce moteur tournent par 18 km/h de vent |
| 0,75 litre, pas 1 | Le moteur est dans les faibles : 99,7 %. Le garder en secours et essayer les autres |
| Moins | Regraisser, vérifier le jeu des dents et les 12 V pendant qu'il tourne, puis changer de moteur |

**Ce que ce banc n'essaie pas** : la couronne d'azimut. Son berceau, sa vis et son moteur sont les mêmes ; pour elle, c'est le test à la ficelle qui répond (§ 5), avant de monter le moteur.

Essayer ainsi les trois moteurs et **monter les deux plus forts, le meilleur en azimut**. D'après le calcul, un moteur sur deux à neuf sur dix y arrivent, selon ce qu'on suppose de leur force : c'est justement ce que le banc mesure. **Ces
pourcentages sont calculés** (§ 9) ; la bouteille, elle, est une vraie mesure.

## 5. Ordre de montage

Quatre sous-ensembles se préparent sur l'établi : les **deux berceaux** avec leur vis sans fin, la **base d'azimut**, la **structure**, le **panneau** avec ses
ferrures. On les réunit ensuite, on règle le jeu des dents, on monte **les moteurs en dernier**, puis la boîte de l'électronique. Compter une demi-journée de travail, répartie sur deux ou trois jours : il faut laisser le plastique
se tasser une nuit avant de resserrer.

**0. Avant de commencer**
* Glisser 6 écrous M3 dans les fentes du socle, par le côté : 3 en bas, 3 en haut. Une pointe de colle les retient.
* Presser un 608 dans chaque palier, du côté du panneau, jusqu'à la lèvre : il dépasse de 1 mm, c'est voulu.
* **Mettre les écrous dans leurs logements**, avec une pointe de colle pour qu'ils ne tombent pas : 4 M5 sous la bride du moyeu, 2 sous la potence, 4 en haut du bras droit, 2 en haut du bras gauche, 1 dans chaque
  console, et **1 écrou M3 dans le flanc d'un palier**, côté bras : ce palier ira à droite.
* Ébavurer les crêtes en V et leurs rainures : elles doivent s'emboîter à fond, à la main.

### Les deux berceaux (identiques)

![Un berceau, éclaté](Partie%20Mati%C3%A8re/Images/fourche_berceau_eclate.png)

1. Enfiler un **6800 à chaque bout de la vis sans fin**, jusqu'à l'épaulement, en poussant sur la bague intérieure. D'un côté, il passe par-dessus le filet du bout. Ce sont ces deux roulements qui retiennent toute la poussée du panneau.
2. Scier la **tige en métal de 4 mm** à **62 mm** environ (de 55 à 64, ça va), arrondir ses bouts à la lime, et la glisser dans la vis sans fin, jusqu'au fond. Elle entre à la main, sans forcer ; sinon, repasser le trou avec
   un foret de 4 à 4,2 mm, tourné entre les doigts, ou poncer la tige. **Ne pas agrandir le trou davantage** : plus la tige a de jeu, moins elle aide la vis. Puis visser la **molette** au bout, **à la main, sans pince**, jusqu'à ce qu'elle bloque le roulement : elle enferme la tige.
3. Graisser le filet et **poser la vis dans les deux creux du berceau**, le trou du moteur du côté des deux petits trous d'oreilles. Elle doit **tourner d'une pichenette**. Elle garde 0,4 mm de jeu en
   long : c'est voulu, on doit le sentir en la poussant. Sinon, gratter un peu les lèvres du berceau. La roue, une fois en face, l'empêchera d'en sortir.

![La vis sans fin, d'un seul morceau, dessinée ouverte pour montrer sa tige et sa molette](Partie%20Mati%C3%A8re/Images/fourche_vis_coupe.png)

*La vis sans fin est **d'un seul morceau** : elle n'est dessinée ouverte que pour montrer l'intérieur. La tige : un rond lisse de 4 mm, de préférence, ou une tige filetée M4 ordinaire, vendus en 1 m dans les magasins de bricolage (1 à 6 €). **La mesurer : de 3,8 à 4,1 mm.** Un fer laminé à chaud et verni convient, mais il est moins précis : trop gros, on le ponce. À défaut, un clou de 4 × 90 mm, tête et pointe coupées ;
pas un clou de 100 mm, qui fait souvent 4,2 mm : il n'entrerait pas. Elle n'est ni collée, ni vissée.*

Le moteur se monte plus tard, une fois le jeu des dents réglé.

### La base d'azimut

![La base d'azimut, éclatée](Partie%20Mati%C3%A8re/Images/fourche_base_eclatee.png)

4. Presser le **6806 bas** par-dessous, jusqu'à l'épaulement, puis le **6806 haut** par-dessus : il dépasse du socle de 1 mm, c'est voulu.
   Pousser sur la bague extérieure.
5. Poser la **couronne** sur le socle : elle se centre sur le 6806 qui dépasse. Vue de dessus, son trou d'aimant est à 120° de l'encoche du socle, dans le sens des aiguilles d'une montre. La visser avec 3 vis M3 × 12, têtes
   noyées, 0,3 N·m. **Les resserrer le lendemain et y mettre une goutte de silicone avant l'étape 7** : ensuite, le moyeu les cache. Coller l'**aimant** 5 × 2 mm dans son trou, sur le dessus (colle époxy), à fleur ou un
   peu en dessous.
6. **Capteur Hall** : le coller à plat dans la rainure sous la potence, face marquée vers le bas, juste au-dessus de l'aimant une fois la potence posée. Coller aussi ses fils contre la potence et les sortir sur le
   côté : rien ne doit pendre, l'ergot de butée passe à 4 mm dessous. Vérifier au multimètre que sa sortie bascule quand l'aimant passe ; sinon, retourner l'aimant.
7. **Enfiler le moyeu** par le haut, à travers la couronne et les deux 6806.
8. Par-dessous, mettre une rondelle et la **bague du moyeu** sur le **boulon central M8 × 80**, et le pousser à travers le tube. Par-dessus, enfiler la **potence** (ses crêtes n'entrent dans les
   rainures que dans un sens), l'autre rondelle et l'écrou. Serrer à **4 N·m** (douille de 13), en tenant la tête par-dessous.
   Le moyeu doit tourner librement. S'il se soulève de 2 à 4 dixièmes quand on tire dessus, c'est normal : le poids de la tête le garde en bas. **Laisser reposer une nuit, resserrer, puis mettre une goutte de silicone sur l'écrou** : ensuite, l'éclisse le cache.

### La structure

![La structure, éclatée](Partie%20Mati%C3%A8re/Images/fourche_structure_eclatee.png)

9. Poser un **bras** de chaque côté de la potence, crêtes dans les rainures du moyeu, puis l'**éclisse** par-dessus. Mettre les 4 vis **M5 × 40** et leurs rondelles : elles traversent tout, jusqu'aux écrous
   du moyeu. Serrer en croix, à **0,7 N·m**, en deux fois. Les crêtes doivent disparaître : s'il reste un espace entre les pièces, ébavurer, ne pas forcer avec les vis.
10. **Le serrage du trépied** : coller une bande de **papier de verre fin** (grain 120, grains vers l'intérieur) dans l'arrondi du **fond** et dans celui du **mors** : il double au moins l'adhérence (§ 8). Glisser 2 rondelles et 2 écrous
    M5 dans le mors, par-dessous, poser le mors dans le fond, et engager les 2 autres vis M5 × 40 (rondelle sous la tête) de quelques tours. Le mors doit rester libre. Visser le fond sous le socle avec 3 vis M3 × 12.
11. **Console droite de la boîte** : glisser un écrou M5 par-dessous dans le pied de chaque bras, **accrocher la console par le dessus**, son crochet dans l'encoche du bras, et mettre sa vis M5 × 25 par l'arrière, avec une
    rondelle (0,7 N·m). Le crochet porte le poids ; la vis l'empêche seulement de se décrocher. **La console gauche attend le moteur d'azimut** : elle cacherait une de ses vis au tournevis.
12. **Berceau d'azimut** : le glisser par le bout de la potence jusqu'à ce que la vis touche la couronne. Mettre ses 2 vis M5 × 25 et leurs
    rondelles, sans serrer.

### Le panneau

![Coupe par l'axe d'élévation](Partie%20Mati%C3%A8re/Images/fourche_axe_coupe.png)

13. Mettre la **vis M8 × 40 dans la ferrure du secteur** et la **M8 × 30 dans l'autre**, têtes noyées côté cadre. **Un seul sachet de M8 × 80 suffit** (filetées jusqu'à
    la tête) : en scier une à 40 mm et une à 30, à 2 mm près. Visser un écrou dessus avant de scier : en le dévissant, il répare le filet. Limer le bout en biseau. **Vérifier avant d'acheter que ces vis sont bien filetées jusqu'à la tête**
    (sinon, prendre une M8 × 40 et une M8 × 30). Regarder aussi la gorge de chaque ferrure, autour du trou : elle doit faire 1 mm de creux au moins, sinon la gratter. Visser chaque ferrure sur un grand
    côté du cadre (3 × M3 × 12 du côté du secteur, 2 de l'autre, 0,3 N·m, écrous dans le cadre) : la tête de la vis M8 est alors prisonnière.
14. Glisser le **berceau d'élévation** par le haut du bras droit et le laisser descendre jusqu'au renfort du bras.
15. À deux : descendre le panneau entre les bras, le secteur à droite.
16. Pousser les deux **paliers** par les côtés : le 608 vient sur la vis M8, le palier coiffe le bras. Celui **qui a l'écrou M3 dans le flanc** va à droite.
17. Mettre leurs vis (2 × M5 × 25 et rondelles chacun) et serrer à 0,7 N·m.
18. De chaque côté, enfiler la **bague d'axe** au travers de la lèvre du palier, jusqu'au 608, et serrer l'**écrou M8** (1 N·m, pas plus) : seule la bague intérieure du 608 est serrée,
    **le panneau tourne librement**.
19. **Équilibrage** : lâcher doucement le panneau dans plusieurs positions. Il doit rester où on le laisse, ou bouger très lentement. S'il
    retombe toujours du même côté, coller une petite masse (un écrou, une rondelle) du côté léger du cadre : moins de 40 g à 100 mm de
    l'axe doivent suffire. Refaire l'essai avec les câbles, en **boucle souple** : un câble raide pèse plus qu'un mauvais équilibre.
20. Remonter le **berceau d'élévation** jusqu'à ce que sa vis engrène avec le secteur, et mettre ses 2 vis M5 × 25 et rondelles, sans
    serrer.

### Réglage du jeu des deux dentures

**Il faut garder un petit jeu, jamais zéro, et partout.** Une roue imprimée n'est pas ronde au dixième près, et le plastique gonfle au soleil : c'est **l'endroit le plus serré de la course** qui décide.
Des dents sans jeu sont la première cause de blocage (§ 9). Pour chaque axe, **avant de monter le moteur**, et d'abord **à sec** (la graisse fait déchirer le papier) :
1. glisser entre la vis et les dents **deux bandes de papier ordinaire l'une sur l'autre** (80 g, 0,1 mm chacune), pousser le berceau contre la roue, serrer ses 2 vis à 0,7 N·m ;
2. tourner la **molette** pour faire sortir le papier. Il reste environ 0,4 mm de jeu entre les dents, et la vis bouge de 0,4 mm en long : **au bord du panneau, on doit sentir 2 à 3 mm de battement** ;
3. **refaire passer les deux bandes à cinq autres endroits**, d'un bout à l'autre de la course (120 tours de molette en azimut, 35 en élévation). Là où elles forcent ou se déchirent, c'est plus serré :
   **desserrer, reculer le berceau et refaire le réglage à cet endroit-là** ;
4. graisser la vis et les dents (graisse PTFE), puis faire parcourir **toute la course** à la molette, à la main : ni point dur, ni endroit où rien ne bouge plus. Sinon, reculer le berceau de 0,1 mm ;
5. **faire le test à la ficelle** : enrouler quatre tours de fil à coudre dans la gorge de la molette et y pendre **125 g, un pot de
   yaourt plein**. La vis doit tourner **toute seule** et dérouler le fil, dans les deux sens, à cinq ou six endroits de la course.

   | Ce qui fait tourner la vis | Ce que cela veut dire |
   |---|---|
   | **40 g** à l'élévation, **70 g** à l'azimut | Tête saine : monter le moteur |
   | Jusqu'à 125 g | Le moteur y arrivera, mais **quelque chose frotte : chercher quoi** avant de continuer |
   | Plus de 125 g | **Ne pas monter le moteur.** Reculer le berceau de 0,1 mm, regraisser, vérifier que les deux 6800 sont au fond de leurs creux et que la vis tourne d'une pichenette hors de la roue |

**Dans le doute, laisser plus de jeu** : jusqu'à 3 mm de battement au bord du panneau, tout marche encore (1° de flottement, pour 5° permis). Trop peu, et tout se bloque. **Après la première heure au
soleil, vérifier qu'il reste au moins 1,5 mm de battement.**

**C'est le test le plus important du montage.** Le moteur lève deux fois ce poids (§ 9, essai 1). En simulation, aucune tête qui le réussit n'est restée bloquée (§ 9).

| Le moteur seul : il doit **lever 250 g** | La tête sans moteur : **125 g** doivent la faire tourner |
|---|---|
| ![Moteur au bord d'une table, plaquette de beurre pendue à la molette](Partie%20Mati%C3%A8re/Images/fourche_ficelle_moteur.png) | ![Bloc d'azimut sans moteur, pot de yaourt pendu à la molette](Partie%20Mati%C3%A8re/Images/fourche_ficelle_tete.png) |

La roue n'a pas besoin d'être exactement en face de la vis : jusqu'à 2 mm de décalage dans la largeur des dents, rien ne change.

**Régler l'azimut avant de poser la boîte** : elle cache les vis de son berceau. **Une fois la boîte posée, glisser une carte de 0,5 mm** (deux cartes de visite) entre la potence et la couronne, tout autour : elle doit passer.
Il y a 1,2 mm ; si elle coince, la tête penche trop, et la potence finirait par frotter. Pour y revenir plus tard, la boîte s'enlève d'un bloc (§ 6 bis).

### Monter les moteurs

**Pas d'accouplement : l'arbre du moteur entre directement dans le bout de la vis sans fin.** Les deux diamètres que l'on voit sur le moteur (fiche technique du 28BYJ-48, cotes reprises dans la CAO) :

| Partie | Cotes | Rôle |
|---|---|---|
| **Bossage** (la « collerette » qui sort de la face) | **Ø9** (Ø7,8 sur certaines fiches), 1,5 mm de haut | Se loge dans l'ouverture Ø16 du berceau. **Il ne touche rien** |
| **Arbre de sortie** | **Ø5 (−0,1)**, **10 mm depuis la face** du corps, soit **8,5 mm** qui dépassent du bossage : 2,5 mm ronds, puis **6 mm à deux méplats** distants de **3 mm** | Entre de 8 mm dans la vis. Les méplats l'entraînent |

1. Tourner la molette pour présenter le trou à deux méplats comme l'arbre, et pousser le moteur contre le berceau. **L'arbre entre sans forcer** : s'il résiste, bouger un peu la molette.
   **Le moteur doit se plaquer contre le berceau à la main, avant toute vis**, et la vis sans fin garder son petit jeu en long. Sinon, l'arbre bute au fond du trou et il pousserait dessus sans arrêt :
   agrandir le trou en profondeur, ou limer 0,5 mm au bout de l'arbre.
2. Mettre les deux vis M3 × 12 dans ses oreilles, les écrous glissés dans leurs fentes, l'un par le dessus, l'autre par le dessous. **Ne pas serrer.**
3. **Faire faire un ou deux tours au moteur** (programme du banc d'essai, ou commande `M` du Heltec, § 6) : l'arbre se centre tout seul dans la vis. Serrer alors les deux vis (0,3 N·m, du bout des doigts).
4. À partir de là, **ne plus jamais forcer sur la molette** : elle ferait tourner le réducteur du moteur à l'envers, et ses petites dents en plastique peuvent casser. Pour bouger la tête à la main,
   enlever d'abord le moteur (deux vis).
5. Une fois le moteur d'azimut vissé, **accrocher la console gauche** de la boîte, comme la droite (étape 11). Avant de poser la boîte, resserrer et bloquer les deux vis du berceau d'azimut : elle les cache.

Dans la CAO, l'arbre du moteur et la vis ont exactement le même axe, parce qu'ils sont portés par la même pièce, le berceau. En vrai, un moteur décentré de 0,2 mm ne force toujours pas : c'est à cela que sert le jeu de
0,4 mm.

### Fin de course, capteur solaire, câbles

21. **Fin de course** : enfiler le micro-rupteur sur les deux pions de son support et écraser leur bout au fer à souder. Tenir le support contre le flanc du palier droit avec 1 vis M3 × 12 (l'écrou y est déjà), et le régler
    dans sa lumière (± 1,5 mm) pour qu'il **bascule vers −2°** : le secteur passe sous le levier, il ne peut pas écraser le corps. Mesurer l'angle exact au niveau à bulle numérique (un téléphone) et l'écrire dans
    `reglages.h` (`EL_ORIGINE`).
22. **Capteur solaire** (§ 7) : coller les 4 BPW34 dans le boîtier et les câbler, glisser le boîtier dans les rails de son équerre jusqu'à la butée, puis visser l'équerre
    contre le **petit côté haut** du cadre (1 × M3 × 12, écrou dans le cadre) : son rebord sous le cadre l'empêche de tourner. Une goutte de silicone empêche le boîtier de ressortir de ses rails.
23. **La boîte et les câbles** (§ 6 bis) : poser la boîte sur ses consoles, la visser par l'intérieur (2 × M5 × 25), puis y faire entrer les six câbles, **avec 25 cm de mou chacun** : c'est ce qui permettra de poser la boîte à côté de la tête sans rien débrancher. Ceux des moteurs, du fin de course et du capteur
    Hall suivent les bras, attachés par des colliers, et entrent **par-dessous**. Ceux du panneau et du capteur solaire entrent **en haut à gauche**, après une **boucle
    souple de 15 à 20 cm près de l'axe d'élévation** : le panneau bascule de plus de 90°. Les tenir loin de la denture, qui est à droite. Rien ne passe par le moyeu ni par le
    socle : la tête tourne sans tordre aucun fil.
24. **Élargir le trépied, poser la tête dessus et serrer les deux vis M5** (§ 8), l'**aimant vers le sud** (à La Réunion) : au milieu de sa course, le panneau regarde alors le
    nord. Les 24° que l'azimut ne peut pas atteindre tombent au sud, où le Soleil ne passe qu'à midi, l'été, presque au zénith (§ 8 bis). Dans l'hémisphère nord, c'est
    l'inverse.

### Visserie en bref

* Dans les fichiers 3D et les images, les **vis sont en orange**, les **rondelles et les écrous en vert clair**.
* **50 vis, et chacune fait un travail utile.** La dernière colonne dit combien de fois le groupe tient l'effort le plus dur qu'il puisse recevoir (moteur le plus fort bloqué, 5 kg poussés sur un bras, 10 kg posés sur la
  boîte, tracker soulevé par son panneau…), en ne comptant que la moitié du serrage : le PETG se tasse.

| Vis | Qté | Où | Écrou | Serrage | Tient |
|---|---|---|---|---|---|
| **M8 × 80** hexagonale, 2 rondelles | 1 | Au centre : bague, moyeu, potence | Écrou dans la potence | **4 N·m** | ×3,6 |
| **M5 × 40**, rondelle | 4 | Éclisse, pieds des bras, moyeu | Écrou sous le moyeu | **0,7 N·m** | ×3,2 |
| **M5 × 40**, rondelle des deux côtés | 2 | Mors, sur le manchon du trépied, avec sa bande de papier de verre | Écrou dans le mors | **0,5 N·m**, pas plus | ×2,3 au vent de 5 m/s (§ 8) |
| **M5 × 25**, rondelle | 12 | Berceaux (2 + 2), paliers (2 + 2), consoles (1 + 1), fond de la boîte (2, avec un cordon de silicone) | Écrou noyé dans la pièce d'en face | **0,7 N·m** ; boîte : doucement | ×3,3 au moins |
| **M5 × 12** | 12 | Rallonges des barres du trépied, **deux par bout** (§ 8) | Écrou et rondelle, dans le creux du U | 0,7 N·m | ×6,9 ; ×3,4 si une des deux lâche |
| **M8 × 40, M8 × 30** hexagonales | 1 + 1 | Axe d'élévation | Écrou M8 | 1 N·m, pas plus | plus de ×100 |
| **M3 × 12** | 17 | Moteurs (4), ferrures (3 du côté du secteur, 2 de l'autre), couronne (3), fond du socle (3), capteur solaire (1), fin de course (1) | 17 écrous | **0,3 N·m** | ×2,8 au moins |

**Tout vient de sachets de magasin** : vis en acier zingué à tête ronde cruciforme, avec leurs écrous ordinaires et leurs rondelles moyennes (12 mm pour M5, 18 mm pour M8). Ce qu'il faut prendre est dans
[`Liste-visserie.pdf`](Partie%20Mati%C3%A8re/Liste-visserie.pdf). L'acier zingué suffit largement, mais dehors il rouille plus vite que l'inox.

**Serrer sans clé dynamométrique** : visser jusqu'à ce que la rondelle ne bouge plus, puis encore **un huitième de tour** pour une M5 (un douzième pour les deux du trépied) et **un huitième** pour la M8 du centre. C'est ce que donne
le calcul de l'écrasement des pièces. **Les M3 se serrent du bout des doigts**, sans prendre le manche à pleine main : plus fort, la tête s'enfonce dans le plastique. **Les molettes se vissent à la main**, sans outil.

**Bloquer les vis.** Un écrou ordinaire peut se desserrer quand le PETG se tasse. Dans l'ordre :

1. serrer comme dans le tableau ;
2. **resserrer le lendemain** : le plastique s'est tassé ;
3. mettre **une goutte de silicone** (un joint de salle de bains convient) contre chaque tête de vis, et sur les écrous qui ne sont pas pris dans un logement : les trois M8,
   les douze des barres du trépied et les six M3 du cadre du panneau. Pour les autres, si la tête ne tourne pas, rien ne se desserre ;
4. tracer un trait de feutre à cheval sur la tête et la pièce : s'il se décale, la vis a tourné.

**Trois endroits à bloquer avant qu'ils soient cachés** : les trois vis de la couronne, avant de poser le moyeu ; l'écrou du boulon central, avant de poser l'éclisse ; les deux vis du berceau d'azimut, avant de poser la boîte (il ne reste que 5 mm devant leur tête). Les deux vis du
trépied se desserrent à chaque démontage : pas de silicone, les vérifier à chaque fois. Ni frein-filet ni vernis à ongles : ils peuvent attaquer le PETG. Des écrous frein (DIN 985) vont aussi, dans les mêmes logements ;
ajouter alors 0,3 N·m en M5 et 1 N·m en M8.

**Longueurs** : jamais plus longues que prévu pour les M8 × 80, M5 × 40, M5 × 25 et M3 × 12, leur bout toucherait une autre pièce. Les M5 × 12 peuvent aller jusqu'à 20 mm. Avec une M8 de 40 mm à gauche, la tête ferait 351 mm de
large, pour 350 permis. Les têtes rondes sont un peu plus hautes que les bombées de la CAO : décaler la batterie de 1 mm dans sa mousse, et garder des têtes M5 de 3,6 mm de haut au plus, pour les mêmes 350 mm.

![De 248 petites pièces à 134](Partie%20Mati%C3%A8re/Calculs/visserie.png)

**Pourquoi moins de vis, sans rien perdre ?** Avant, les boulons empêchaient les pièces de glisser en les pinçant. Maintenant, c'est leur forme qui les bloque (crêtes en V, crochets, rails, tenons), et chaque vis ne fait plus que les garder
emboîtées. Le détail de chaque groupe est dans `scripts/verification_visserie.py`, et la comparaison de rigidité avec l'ancienne version au § 9.

**Et s'il manquait une vis ?** Chaque groupe a été recalculé avec une vis en moins. Les seules qu'on ne peut pas perdre sont celles qui sont seules à leur poste : le boulon central, les deux M8 de l'axe, les deux M5 du trépied
et les vis uniques du capteur et du fin de course. Pour toutes les autres, la tête tient encore ; il faut seulement remettre la vis. **Il n'en manque pas** : les deux endroits un peu justes, la ferrure du secteur et les
barres du trépied, ont reçu une vis de plus par joint (§ 9 bis).

**Outils** : tournevis cruciformes PH2 (M5) et PH1 (M3), clé plate de 13 mm, douilles de 8 et de 13 mm, et 5,5 mm pour les écrous M3. Pour préparer les pièces : perceuse, forets de 3,4 et 5,5 mm, foret étagé ou scie-cloche
pour les trous de 12,5 mm de la boîte, scie à métaux, lime, fer à souder, multimètre, pied à coulisse, un serre-joint. Un tournevis droit atteint chaque vis si l'on suit l'ordre du montage : c'est contrôlé dans la
CAO. Avec des vis bombées ou CHC : clés Allen de 3 et de 2,5 mm.

## 6. Commande : Heltec WiFi LoRa 32 V4 et 28BYJ-48

La carte de commande est un **Heltec WiFi LoRa 32 V4** : un ESP32-S3 avec une radio LoRa
SX1262 (863–870 MHz), un écran OLED et un port USB-C. Il pilote les deux moteurs, lit le
capteur solaire et les origines, mesure l'énergie produite par le panneau et consommée par le
tracker, et envoie toutes ces données en LoRa.

Le **schéma électrique complet** est un projet QElectroTech :
[`Partie Energie/Schema_Electrique.qet`](Partie%20Energie/Schema_Electrique.qet), avec son export
[`Partie Energie/Schema_Electrique.pdf`](Partie%20Energie/Schema_Electrique.pdf) (3 folios, à
imprimer en A3). Il est généré par `scripts/generate_schema_electrique.py`. Chaque fil y porte
sa section (AWG), et l'épaisseur du trait suit cette section.

| Folio 1 : schéma complet | Folio 2 : brochage et liaisons | Folio 3 : section des fils |
|---|---|---|
| ![Schéma électrique](Partie%20Energie/Images/schema_electrique.png) | ![Brochage du Heltec V4](Partie%20Information/Images/brochage_heltec.png) | ![Section des fils](Partie%20Energie/Images/cablage_sections.png) |

> **Schéma et implantation à jour pour les 28BYJ-48 de 12 V.** `Electronique/` contient le schéma (QElectroTech) et l'implantation (Fritzing) de ce modèle : un ESP32-C3 et deux ULN2003 à la place des TMC2209, moteurs alimentés en 12 V, mini abaisseur U1 réservé au Heltec, à l'ESP32-C3 et au capteur Hall. Ceux de l'ancien modèle à NEMA et TMC2209 sont dans `.modele_ideal_personnel/Electronique/`. Les images et le PDF sont exportés par `scripts/exporter_schema.py` (le schéma est redessiné à partir du fichier .qet, sans QElectroTech) : l'export de QElectroTech lui-même est un peu différent (polices), mais le contenu est le même.

**Brochage.** Le Heltec V4 garde pour lui la plupart de ses GPIO : radio et son ampli (2, 5,
7, 8 à 14, 46), écran (17, 18, 21), USB (19, 20), mémoire (26), GNSS (34, 38 à 42), LED,
mesure de la batterie, bouton PRG. Il ne reste que **9 broches libres** sur ses connecteurs.
Un 28BYJ-48 sur ULN2003 demande **4 broches par moteur, soit 8**, plus les 4 du reste du
tracker (I²C, fin de course, Hall) : il en manque 3.

**Solution : un ESP32-C3 qui pilote les moteurs.** Une petite carte **ESP32-C3** (type « SuperMini », 22,5 × 18 mm,
USB-C) reçoit les ordres du Heltec par une **liaison série** et écrit elle-même les 8 phases des deux moteurs :
* **liaison UART à 3,3 V des deux côtés, sans adaptation** : GPIO 47 du Heltec (TX) vers GPIO 20 du C3 (RX), et
  GPIO 21 du C3 (TX) vers GPIO 48 du Heltec (RX), plus un 0 V commun. Le Heltec dit « élévation, +747 demi-pas » ;
  le C3 fait tourner le moteur, à 167 demi-pas par seconde, puis répond « terminé ». Le Heltec n'a plus à cadencer les
  phases, mais il doit rester éveillé pendant un mouvement et demander « ? » toutes les secondes : c'est la sécurité ci-dessous ;
* **ses 8 sorties** pilotent IN1 à IN4 des deux ULN2003A : **GPIO 0, 1, 3, 4 pour l'élévation et GPIO 5, 6, 7, 10 pour
  l'azimut**. Ces GPIO évitent les broches de démarrage (2, 8, 9) et l'USB (18, 19). Les GPIO 20 et 21 sont l'UART ;
* **alimenté en 5 V**, pris sur la sortie de U1 avant D1 (comme le capteur Hall), environ 24 mA (0,12 W) avec le WiFi
  coupé ; programmé par son USB-C, avant d'être monté dans la boîte ;
* **un réseau de 8 résistances de 10 kΩ (RN1, boîtier SIP-9, borne commune à la masse)** sur les sorties : au démarrage,
  les broches du C3 sont en l'air, et sans tirage une bobine pourrait s'allumer (8 résistances séparées conviennent) ;
* **sécurité** : si le Heltec ne dit plus rien pendant 2 secondes en plein mouvement, le C3 coupe ses sorties
  (et son watchdog le relance s'il se bloque). Une bobine alimentée en continu chaufferait le support en PETG ;
* **autre carte ESP32-C3** : la liste des GPIO ci-dessus est valable pour toutes, mais le brochage physique change
  (certaines cartes, comme la XIAO ESP32-C3, n'ont pas les GPIO 0 et 1). Choisir alors 8 autres GPIO libres hors 2, 8, 9,
  18 et 19, et le noter dans le programme. Le dessin de l'implantation est celui de la SuperMini.

Le programme du C3 est dans [`Partie Information/Programmes/moteurs_esp32c3/moteurs_esp32c3.ino`](Partie%20Information/Programmes/moteurs_esp32c3/moteurs_esp32c3.ino).
Il a été **compilé pour la vraie carte et simulé sur PC** (`scripts/essai_programme_moteurs.py` : fausse carte et deux rotors simulés, une
journée de suivi, ordres faux, coupures), **pas encore essayé en vrai**. Ces essais ont montré des défauts des premières versions, corrigés :
* **chaque moteur a maintenant son propre numéro de phase.** Avant, les deux moteurs partageaient le même : à chaque passage
  de l'élévation à l'azimut, le rotor pouvait sauter jusqu'à 4 demi-pas sans que le programme le sache. En
  simulation, l'azimut dérivait de 770 demi-pas (0,57°) en une journée ; il en perd maintenant 0 ;
* la dernière phase est tenue 30 ms avant de couper les bobines, pour que le rotor finisse son pas ;
* **les courses sont écrites dedans** : un ordre qui sortirait de la course est refusé (voir « Origines, courses et surveillance ») ;
* **les bobines ne sont plus commandées en demi-pas régulier.** Le programme en alimente deux à la fois pendant 10,5 ms, puis une seule pendant 1,5 ms, et
  ainsi de suite. Deux bobines tirent environ 30 % plus fort qu'une seule (mesures publiées) ; la courte étape à une bobine coupe l'élan du rotor, qui
  sinon rebondit à chaque pas et peut en sauter huit d'un coup. En simulation (§ 9), **trois fois moins de têtes perdent des pas à 29 km/h** qu'avec le demi-pas
  régulier des fiches. Le moteur consomme 1,35 W au lieu de 1,1 pendant les mouvements, mais ils durent moins longtemps.

| GPIO | Connecteur | Signal | Vers |
|---|---|---|---|
| 3 | J3-14 | SDA | bus I²C : ADS1115 (capteur solaire), INA219B et SEN0291 (wattmètres) |
| 4 | J3-15 | SCL | bus I²C |
| 44 | J2-5 | FDC_EL | fin de course d'élévation (contact NC) ; tirage R6 |
| 6 | J3-17 | HALL_AZ | capteur à effet Hall d'azimut ; tirage R7 |
| 47 | J2-13 | C3_TX | liaison série : TX du Heltec vers RX (GPIO 20) de l'ESP32-C3 |
| 48 | J2-14 | C3_RX | liaison série : RX du Heltec depuis TX (GPIO 21) de l'ESP32-C3 |
| 43, 45, 33 | J2-6, J3-6, J2-12 | libres | ex-DIR et EN des TMC2209 : **plus utilisées** |

Deux autres choix découlent de ce brochage, comme avant :
* **les 4 photodiodes sont lues par un ADS1115** (convertisseur 16 bits, 4 entrées, sur
  l'I²C) au lieu des entrées analogiques de l'ESP32. Il est plus précis, et son gain réglable
  évite de changer les résistances entre le soleil et une lampe (§ 7) ;
* **les deux wattmètres sont aussi sur l'I²C** : trois modules (ADS1115 et les deux wattmètres) sur les
  deux mêmes broches, chacun à son adresse.

```cpp
// Heltec WiFi LoRa 32 V4 : broches du tracker
#define PIN_SDA       3   // I2C : ADS1115 0x48, INA219B 0x40, SEN0291 0x45 ; Wire.begin(PIN_SDA, PIN_SCL)
#define PIN_SCL       4
#define PIN_FDC_EL   44   // U0RXD ; 1 = butée basse atteinte, ou fil coupé
#define PIN_HALL_AZ   6   // 0 = aimant devant le capteur
#define PIN_C3_TX    47   // TX du Heltec -> RX (GPIO 20) de l'ESP32-C3
#define PIN_C3_RX    48   // RX du Heltec <- TX (GPIO 21) de l'ESP32-C3
// moteurs : plus de STEP/DIR/EN ; le Heltec envoie des ordres au C3 : Serial1.begin(115200, SERIAL_8N1, PIN_C3_RX, PIN_C3_TX);
//   Serial1.println("E+747");  -> « élévation +747 demi-pas » (0,5°) ; réponse "OK" puis "DONE E 747"
//   pendant un mouvement, envoyer "?" (ou "H") toutes les secondes : sans rien entendre, le C3 s'arrête au bout de 2 s
```

GPIO 44 est l'UART0 de l'ESP32-S3. Le moniteur série passe par l'USB : dans l'IDE
Arduino, garder **« USB CDC On Boot : Enabled »**, et ne jamais appeler `Serial0.begin()`.
Prendre le **V4 « standard »** (ESP32-S3R2), pas la variante **V4-R8**, dont le brochage est
différent.

**Alimentation.**
* Le 12 V vient de la **sortie LOAD du régulateur solaire** A6 (Velleman SOL10UC3). Celui-ci
  charge une **batterie au plomb étanche de 12 V et 5 Ah** avec le panneau. Le courant passe ensuite par
  un **fusible de 3 A** et un **interrupteur** (F1, S1), puis par le wattmètre A5, qui mesure
  la consommation du tracker, avant d'arriver sur la plaque (X1). Sur l'établi, couvercle
  enlevé, un bloc secteur 12 V 3 A peut remplacer le régulateur et la batterie, sur F1.
* **F1 et F2 sont des porte-fusibles en ligne**, sertis sur les fils, **dans la boîte** :
  * **F1 à la sortie LOAD** du régulateur : il protège les fils qui vont à la plaque ;
  * **F2 sur le fil entre la batterie et le régulateur, à moins de 10 cm du + de la
    batterie**. Le fil qui le précède n'est protégé par rien, et une batterie au plomb en
    court-circuit débite des centaines d'ampères : il doit rester le plus court possible.

  Un fusible ne protège que ce qui vient après lui : chacun est donc au plus près de sa
  source.
* Le 12 V va au **mini abaisseur 5 V** (U1, environ 18 × 13 mm), qui alimente le Heltec et le capteur
  Hall, et **directement aux cartes ULN2003** (moteurs de 12 V). **U1 doit fournir au moins 0,7 A**
  (Heltec avec WiFi, ESP32-C3 et capteur Hall) : vérifier la référence du module. Un condensateur de
  **100 µF 25 V (C1)** sur le 12 V, près des deux ULN2003 (les moteurs ne tournent jamais ensemble).
* U1 a une **sortie fixe de 5,0 V** : **la mesurer au multimètre (4,9 à 5,2 V) avant de
  brancher le Heltec**. Le 5 V passe ensuite par une diode Schottky 1N5819 (D1) : le Heltec
  reçoit environ 4,7 V, assez pour son régulateur 3,3 V, et le 5 V de l'USB-C ne remonte pas
  dans l'abaisseur quand la carte est branchée à l'ordinateur.
* Le **capteur Hall B1 et l'ESP32-C3 sont alimentés avant D1**, directement par U1 : l'A3144 demande 4,5 V au
  moins. Les **cartes ULN2003 ne sont pas sur le 5 V** : leur + est au 12 V de la plaque.
* Le 3,3 V du Heltec alimente l'ADS1115, les deux wattmètres, les
  photodiodes et les résistances de tirage. Tous les 0 V sont reliés, sauf le − du panneau
  (voir plus bas, « Mesure de l'énergie »).

**Moteurs : 2 × 28BYJ-48 sur ULN2003.** Les cartes ULN2003 sont livrées avec les moteurs dans les
kits courants (sur la plaque, on les remplace par la puce ULN2003A, § plus bas) ; elles pilotent chaque bobine par un transistor Darlington. Les entrées IN1 à IN4
sont reliées aux sorties de l'ESP32-C3 (3,3 V suffisent), et le + de la carte au **12 V**.
* **Un seul moteur alimenté à la fois** : le suivi corrige l'élévation, puis l'azimut. Jamais les deux
  ensemble (le courant de 12 V ne double pas, et le fusible et le wattmètre A5 n'ont à tenir qu'un moteur).
* **À l'arrêt, les 8 sorties à 0** : une bobine alimentée en continu dissipe environ 1,4 W (deux bobines : 12 V, 200 Ω) et
  chaufferait le berceau en PETG. Les vis sans fin tiennent le panneau moteurs coupés. Les
  sorties sont mises à 0 entre deux corrections.
* **Séquence des bobines**, 8 phases (IN1 à IN4 sur les bits 0 à 3 du quartet de chaque moteur) :

```cpp
// 8 phases pour un 28BYJ-48 sur ULN2003 : IN1 = bit 0 ... IN4 = bit 3
const uint8_t PHASES[8] = {0b0001, 0b0011, 0b0010, 0b0110, 0b0100, 0b1100, 0b1000, 0b1001};
// une phase = un digitalWrite() sur 4 sorties de l'ESP32-C3 (GPIO 0, 1, 3, 4 ou 5, 6, 7, 10)
// pour tourner à l'envers : parcourir le tableau dans l'autre sens
// durée de chaque phase : 10,5 ms si deux bobines sont alimentées, 1,5 ms si une seule l'est,
// soit 167 phases par seconde en moyenne (environ 2,5 tr/min de l'arbre de sortie)
```

* **Ordre des fils** : bleu, rose, jaune, orange pour IN1 à IN4 sur les cartes courantes, rouge au
  **+ 12 V**. **Vérifier le sens et l'ordre sur le moteur reçu** : une inversion fait vibrer l'arbre
  sans le faire tourner. Au multimètre, environ 200 Ω entre le rouge et chaque autre fil, environ
  400 Ω entre deux fils de bobines différentes d'une même paire.
* Si un moteur tourne à l'envers, inverser son sens dans le programme.
* **Rallonge** : le câble d'origine du moteur est court (environ 25 cm), et ses fils sont nus : un presse-étoupe ne peut
  pas les serrer. Le prolonger avec un câble rond, souple, à 5 conducteurs (§ plus bas), vers un bornier de la plaque.

**Origines, courses et surveillance.** Les moteurs n'ont pas de codeur : la position est comptée en demi-pas depuis une origine sur chaque axe.
**1494,45 demi-pas font 1°**, sur les deux axes.

| Axe | Origine | Course permise par le C3 | Butées mécaniques |
|---|---|---|---|
| Élévation | **Fin de course S2** (micro-rupteur SPS75GCC), à **−2°** | de −3° à 92° | −4,5° et 94,5° |
| Azimut | **Capteur à effet Hall B1** (A3144) au-dessus de l'**aimant** de la couronne : milieu de la course | ±168° de l'aimant | ±170,6° |

* **S2** : son commun va au 0 V, son contact **NC** au GPIO 44, avec une résistance de tirage de 10 kΩ. Si un fil se coupe, l'ESP32 lit
  « butée atteinte » et arrête le moteur.
* **B1** est alimenté en 5 V, et sa sortie (collecteur ouvert) est tirée au 3,3 V par 10 kΩ. Prendre un **A3144 nu** : le module KY-003 tire sa
  sortie au 5 V, trop pour l'ESP32.
* Il n'y a pas de détection de blocage par le courant : un 28BYJ-48 bloqué consomme autant qu'en marche. Ce sont les origines, les butées et
  les photodiodes qui disent si tout va bien.

**Ordres du Heltec à l'ESP32-C3** (texte, un par ligne) :

| Ordre | Effet | Réponse |
|---|---|---|
| `E+747`, `A-747` | Élévation de +747 demi-pas (0,5°), azimut de −747 | `OK`, puis `DONE E 747` ; `BUSY` si un moteur tourne déjà ; **`LIMIT` si l'ordre sort de la course : rien ne bouge** |
| `H` | « Je suis là ». N'importe quel ordre fait l'affaire ; le programme du Heltec envoie plutôt `?` toutes les secondes | — (sans rien entendre, arrêt au bout de 2 s) |
| `S` | Arrêt immédiat, bobines coupées | `DONE …` ou `OK` |
| `ZE`, `ZA` | « L'élévation (l'azimut) est sur son origine » : le compteur repart de 0 | `OK` |
| `P` | Où en sont les axes ? | `POS E <demi-pas> <origine connue> A <demi-pas> <origine connue>` |
| `?` | Occupé ? | `IDLE` ou `BUSY E <reste>` |

**À la mise sous tension**, la position n'est pas connue. Le programme du Heltec la retrouve ainsi :
1. **azimut d'abord** (le panneau reste à plat s'il l'était) : aller vers l'aimant, le dépasser, repasser devant dans le sens du retour du soir, et
   déclarer l'origine (`ZA`) **au milieu** de la zone où le capteur Hall le voit. La dernière position est notée en mémoire après chaque
   mouvement : même après une coupure, il y va tout droit. Si elle est inconnue, il cherche par allers-retours de plus en plus larges
   (±20°, ±40°, ±80°, puis toute la course) ;
2. **élévation** : descendre jusqu'à ce que S2 bascule, puis `ZE`. Si S2 est déjà basculé au départ, remonter d'abord jusqu'à ce qu'il se libère ;
3. tant qu'une origine n'est pas connue, le C3 n'accepte qu'**une course complète au total** sur cet axe. Si la tête arrive quand même sur une
   butée, le moteur cale contre elle, sans rien casser (§ 9).

Cela prend **une demi-heure** au plus. La toute première fois, sans rien en mémoire, jusqu'à 2 h 30 si la tête est loin de
l'aimant : la monter à peu près au milieu de sa course.

### Le programme du Heltec

Il est dans [`Partie Information/Programmes/tracker_heltec/`](Partie%20Information/Programmes/tracker_heltec/tracker_heltec.ino) : un fichier par sujet, tous commentés.

| Fichier | Ce qu'il fait |
|---|---|
| [`reglages.h`](Partie%20Information/Programmes/tracker_heltec/reglages.h) | **Le seul à modifier** : le lieu, les seuils, le WiFi, les broches |
| [`tracker_heltec.ino`](Partie%20Information/Programmes/tracker_heltec/tracker_heltec.ino) | Démarrage, états, commandes, bouton, sommeil |
| [`soleil.h`](Partie%20Information/Programmes/tracker_heltec/soleil.h) | Où est le Soleil. Comparé à l'algorithme de référence du NREL, de 2026 à 2050 : 0,02° d'écart au pire |
| [`suivi.h`](Partie%20Information/Programmes/tracker_heltec/suivi.h) | Le suivi : calcul et photodiodes ensemble (§ 7), et la soirée |
| [`origines.h`](Partie%20Information/Programmes/tracker_heltec/origines.h) | Trouver le fin de course et l'aimant, et les revérifier chaque soir |
| [`moteurs.h`](Partie%20Information/Programmes/tracker_heltec/moteurs.h) | Les ordres à l'ESP32-C3, et la surveillance du courant |
| [`capteurs.h`](Partie%20Information/Programmes/tracker_heltec/capteurs.h) | Photodiodes, wattmètres, S2 et capteur Hall |
| [`horloge.h`](Partie%20Information/Programmes/tracker_heltec/horloge.h) | L'heure (GNSS, WiFi ou à la main) et les mises à jour par le WiFi |
| [`radio_lora.h`](Partie%20Information/Programmes/tracker_heltec/radio_lora.h), [`ecran.h`](Partie%20Information/Programmes/tracker_heltec/ecran.h), [`etats.h`](Partie%20Information/Programmes/tracker_heltec/etats.h) | La trame LoRa ; le petit écran ; les états et les alarmes |

**L'installer.**
1. Dans l'Arduino IDE, installer le cœur **« esp32 » d'Espressif** (3.3.13 ou 4.0) et deux bibliothèques : **RadioLib** (7.8 ou 8) et **U8g2**. Rien d'autre :
   les capteurs sont lus directement par leurs registres, et les deux programmes tiennent dans la mémoire (85 % pour le Heltec, 24 % pour le C3).
2. Carte **« Heltec WiFi LoRa 32(V4) »** pour le Heltec, « ESP32C3 Dev Module » pour le C3, et pour les deux **« USB CDC On Boot : Enabled »**.
3. Ouvrir `tracker_heltec.ino` (les autres fichiers suivent en onglets), relire `reglages.h`, **visser l'antenne**, envoyer.
4. Pour le WiFi (facultatif), créer dans le même dossier un fichier `wifi_prive.h` ; `reglages.h` dit quoi y mettre. Git l'ignore : **ce dépôt est
   public, aucun mot de passe ne doit y entrer**.

**Première mise en route.** La carte ne bouge pas toute seule la première fois : elle attend deux commandes, tapées dans le moniteur série
(115200 bauds, « Nouvelle ligne ») :
1. **`M`** fait tourner chaque axe de 3° et le ramène. Le panneau doit d'abord **se relever**, puis la tête tourner **vers la droite, vue de dessus**. Si un
   axe part à l'envers, inverser l'ordre de ses 4 broches dans le programme du C3. Le programme mesure aussi le courant de chaque moteur : il
   s'en servira pour reconnaître un fil coupé.
2. **`O`** cherche les origines, puis suit le Soleil. **Rester à côté pendant toute cette première recherche**, la main près de l'interrupteur S1 : elle peut durer plus d'une heure, et si la tête se coinçait en azimut, le
   programme ne s'en rendrait compte qu'au bout de 2 h 40. Ensuite, il fait tout seul, à chaque mise sous tension : **couper S1 avant de mettre les mains dans la tête**, elle peut repartir sans prévenir. La radio n'émet qu'à partir de là : l'antenne
   doit être vissée.
3. Au premier soleil : **`C`** avec un papier calque sur le capteur (étalonnage des photodiodes), puis **`M`** face au Soleil : il dit si le capteur est dans le bon
   sens. Enfin **`R`** pour reprendre.

**Ce qu'il fait d'une journée.**
* **Un quart d'heure avant le lever**, il redresse le panneau, déjà tourné du bon côté.
* **Toutes les 10 secondes**, il calcule où est le Soleil, lit les photodiodes, et corrige si besoin (§ 7). Entre-temps il **dort** : 80 % de la journée, plus
  encore la nuit. C'est le mode 3 du bilan d'énergie (§ 8 bis).
* **Il apprend comment la base est posée.** Personne ne pose un trépied exactement de niveau et face au nord. Dès qu'il voit le Soleil, il compare la vue
  des photodiodes au calcul, et en déduit de combien la base est tournée et penchée. Quand un nuage passe, le calcul reste juste.
* **Vers midi, de fin novembre à mi-janvier**, le Soleil passe au sud, derrière les butées : la tête change de côté par le nord (§ 8 bis).
* **Le soir**, il descend sur S2, met le panneau à plat, repasse devant l'aimant et se tourne vers le lever du lendemain. Les deux origines sont donc
  **revérifiées chaque soir**, sans trajet en plus.
* **Une trame LoRa par minute**, jour et nuit, même pendant un mouvement.

![Deux journées simulées](Partie%20Information/Images/journees_simulees.png)

**Les commandes** (USB, une lettre puis Entrée) :

| Commande | Effet |
|---|---|
| `?` | Tout l'état : Soleil, tête, capteur, énergies, courant des moteurs, alarme |
| `M`, `O` | Essai des moteurs et du capteur ; recherche des origines |
| `G` | **Garer à plat** (vent, transport). Il y reste, même après une coupure de courant |
| `R` | Reprendre le suivi, après `G`, `E`, `A`, `S` ou une panne |
| `E 45`, `A -30`, `S` | Viser à 45° de hauteur ; à l'azimut −30° (0 = nord, + vers l'est) ; s'arrêter là |
| `L`, `V` | **Suivre une lampe** avec les photodiodes seules, pour une démonstration en intérieur ; petits pas de 0,1°, pour une vidéo (§ 7) |
| `T 2026-12-22 14:05` | Régler l'heure à la main (heure locale) |
| `C`, `D`, `W` | Étalonner les photodiodes ; oublier comment la base est posée ; WiFi pendant 10 minutes |

Le **bouton PRG** du Heltec (couvercle enlevé) allume l'écran et change de page ; appuyé 2 secondes, il gare le panneau, ou le remet en route. Quand la carte dort, l'ordinateur
ne la voit pas : appuyer sur PRG avant de brancher l'USB.

**Pour une démonstration en intérieur**, l'allumer une heure avant (il cherche d'abord ses origines), puis taper `L`. Il suit la lampe lentement : 4 minutes pour
20°. C'est la vitesse des moteurs.

**L'heure.** La carte n'a pas de pile : après une coupure, elle ne sait plus l'heure. Trois façons de la retrouver, toutes seules sauf la dernière :
* le **module GNSS L76K**, sur le connecteur du Heltec. Il donne aussi la position. **À prendre si le tracker reste seul dehors** ;
* le **WiFi**, si un réseau est réglé (celui d'un téléphone convient) ;
* la commande **`T`**. Réglée ainsi, l'horloge peut dériver de quelques minutes par jour : la remettre à l'heure de temps en temps.

**Sans l'heure, il marche quand même** : il suit la lumière avec ses photodiodes seules, se gare quand il fait nuit, et attend le matin tourné vers l'est.

**Quand quelque chose ne va pas.** Chaque alarme est écrite sur l'écran, sur l'USB, dans la trame LoRa (bit 7), et envoyée en clair par LoRa.

| Ce qui arrive | Comment il le voit | Ce qu'il fait |
|---|---|---|
| Moteur débranché, plus de 12 V, court-circuit | Courant mesuré par A5 pendant le mouvement (110 mA attendus) : moins de 15, ou plus de 250 | S'arrête en 2 ou 3 secondes |
| Un fil de moteur coupé | Le courant tombe à 75 % de celui mesuré par `M` | Prévient. Si le moteur n'avance plus, s'arrête (ligne suivante) |
| Panneau bloqué, moteur qui n'entraîne plus sa vis | Trois corrections de suite que les photodiodes ne voient pas, puis un essai de 2° pour être sûr | S'arrête en 4 minutes environ |
| Des pas perdus | Écart de plus de 0,5° à l'origine, le soir | Prévient et repart de la bonne origine. **Deux soirs de suite : il s'arrête** |
| Fil de S2 coupé | S2 basculé alors que le panneau est haut | Prévient ; suit jusqu'au soir, puis s'arrête |
| S2 ou l'aimant introuvables | Toute la course parcourue sans rien voir | S'arrête |
| Capteur solaire monté à l'envers, base très mal tournée | Le capteur et le calcul ne s'accordent pas | S'arrête |
| L'ESP32-C3 ne répond plus, ou redémarre | Pas de réponse à « ? » ; position repartie de zéro | Attend qu'il revienne ; refait les origines |
| Le Heltec plante | Son chien de garde le redémarre en 5 secondes ; le C3 a coupé le moteur au bout de 2 | Reprend où il en était : le C3 a gardé les positions |
| Capteur solaire absent | L'ADS1115 ne répond pas | Prévient et suit au calcul seul |
| Batterie faible | Moins de 11,8 V | Prévient |

« S'arrête » veut dire : moteurs coupés, et panneau mis **à plat** si l'élévation marche encore. Il **réessaie une fois, le lendemain matin**. Deux jours de suite en
panne : il attend qu'on vienne, et `R` le remet en route. On ne relance jamais un moteur en boucle contre un obstacle.

**Ce qui est vérifié, et ce qui ne l'est pas.**
* Les deux programmes sont **compilés pour les vraies cartes**, avec les vrais outils d'Espressif (cœurs 3.3.13 et 4.0.0).
* `scripts/essai_programme_heltec.py` les fait tourner **ensemble sur un PC**, tels quels, dans un monde simulé : Soleil de La Réunion, nuages, jeu des dents, butées,
  base mal posée, parasites sur les fils. Plus de 70 essais, tous réussis : des journées de chaque mois, dix jours de suite sans personne, des mises sous
  tension n'importe où, 20 pannes et coupures, une trentaine d'incidents tirés au hasard. Il capte 99,7 à 100 % de l'énergie d'un pointage parfait.
* **Rien n'est encore essayé sur la vraie carte** : ni la radio, ni l'écran, ni le GNSS, ni le sommeil, ni le vrai signal des photodiodes. Le faire sur l'établi avant
  de monter la tête (§ 9, « À valider »).

**Mesure de l'énergie : deux wattmètres INA219.** Les deux modules mesurent chacun une
tension et un courant. L'ESP32 en tire la puissance, et l'énergie en wattheures. Ils
partagent le bus I²C de l'ADS1115 : aucune broche en plus.

| Repère | Module | Branché sur | Shunt, calibre | Adresse I²C |
|---|---|---|---|---|
| A4 | **INA219B d'Adafruit** (904) | le + du panneau, entre le panneau et le régulateur de charge : **ce que produit le panneau** | 0,1 Ω, ±3,2 A | 0x40 (A0 et A1 ouverts, réglage d'origine) |
| A5 | **SEN0291 de DFRobot** (INA219) | le + de la batterie, après F1 et S1 : **ce que consomme tout le tracker** (moteurs, Heltec, capteurs) | 0,01 Ω, ±8 A | 0x45 : mettre ses deux micro-interrupteurs A0 et A1 sur 1 |

* **Pourquoi cette répartition.** Le panneau débite 0,6 A au plus. Le shunt de 0,1 Ω de
  l'INA219B mesure ce courant dix fois plus finement que celui de 0,01 Ω (0,1 mA au lieu de
  1 mA). Le 12 V du tracker monte à 1,5 A, et le fusible F1 est de 3 A : le SEN0291, prévu
  pour 8 A, garde de la marge.
* **Câblage** (bande « Mesure de l'énergie » du folio 1 du schéma) :
  * **A5** : le fil qui vient de S1 arrive sur IN+. Un fil AWG 18 relie IN− à X1+, l'entrée
    12 V de la plaque. GND va au 0 V.
  * **A4** : le + du panneau arrive directement sur le bornier VIN+ de A4, et VIN− va au PV+
    du régulateur. **Le − du panneau va directement au PV− du régulateur**, jamais au 0 V du
    tracker. Certains régulateurs coupent le −, d'autres le + : ainsi, le montage convient
    aux deux. A4 lit la tension du panneau avec un
    régulateur à « masse négative commune », celle de la batterie avec les autres.
  * Les deux modules sont alimentés en **3,3 V** par le Heltec, par la barrette J1 (3V3, GND,
    SDA, SCL) : un câble STEMMA QT pour A4, le câble Gravity pour A5. Leurs résistances de
    tirage I²C tirent alors au 3,3 V. L'ESP32 ne supporte pas 5 V sur ses broches.
* **Tension du panneau.** L'INA219 supporte 26 V au plus. Le panneau SOL10P fait 21,8 V à
  vide : c'est bon. Un panneau « 24 V » (Voc ≈ 43 V) détruirait A4.
* **Pour que le panneau débite, il lui faut une charge.** En extérieur, c'est le
  **régulateur de charge PWM Velleman SOL10UC3** (A6, Gotronic réf. 27118). Il recharge la
  batterie, et le tracker se branche sur sa sortie LOAD : le tracker devient autonome.
  * **Il ne charge que les batteries au plomb, gel ou EFB, pas les LiFePO4.** La batterie
    fournie, au plomb étanche de 12 V et 5 Ah (88 × 70 × 100 mm), convient. Le panneau la
    charge à 0,6 A au plus, soit un huitième de sa capacité : bien en dessous du quart que
    supporte une batterie au plomb.
  * Sa sortie LOAD est **coupée quand la batterie est trop basse** : le régulateur protège
    ainsi la batterie au plomb, qu'une décharge profonde abîme. Les vis sans fin tiennent le
    panneau en place, moteurs coupés. Quand la batterie remonte, le Heltec redémarre : les
    énergies cumulées et le numéro de message repartent de 0.
  * **Le 0 V du tracker vient de LOAD− seulement.** Le − du panneau va au PV− du régulateur,
    celui de la batterie à BAT−, sans toucher le 0 V du tracker. Certains régulateurs
    coupent le −, d'autres le + : ainsi, le montage convient aux deux, et la coupure de
    LOAD reste active.
  * **Ordre de branchement : la batterie d'abord** (le régulateur reconnaît alors 12 V et
    non 24 V), puis le panneau, puis la sortie LOAD. Débrancher dans l'ordre inverse.
  * Le régulateur a son propre fusible, **F2, à moins de 10 cm de la batterie**. Son port
    USB (5 V, 1,2 A) n'est pas utilisé.
  * Sur l'établi, avec un bloc secteur à la place du régulateur et de la batterie, A4 lit
    0 A. **Ne jamais brancher un régulateur de charge sur un bloc secteur.** En intérieur,
    la batterie chargée tient 1 à 2 jours.
* **Ce que lit A4.**
  * Un régulateur PWM relie le panneau à la batterie. Le panneau travaille alors à la
    tension de la batterie, environ 13 V, au lieu de ses 17,6 V : il donne ses 0,6 A, soit
    environ **8 W au lieu de 10 W** en plein soleil.
  * Quand la batterie est pleine, le régulateur hache puis coupe le courant du panneau. A4
    lit alors moins, voire 0 A, même en plein soleil : le panneau ne donne que ce que la
    batterie accepte. La moyenne de l'INA219 (68 ms) et le cumul toutes les 0,2 s lissent
    ce hachage.
* **Ordre de grandeur du bilan** (à confirmer avec A4 et A5) :
  * le panneau produit environ 30 Wh par jour avec 4 heures de plein soleil (8 W) ; **à La Réunion, 43 à 70 Wh par
    jour** selon la saison (§ 8 bis) ;
  * le tracker consomme surtout par le Heltec, en continu : quelques dixièmes de watt,
    soit 5 à 20 Wh par jour. Les moteurs ne tournent que 8 % du temps, retour du soir compris (2,6 Wh par jour, § 8 bis) ;
  * la batterie de 12 V et 5 Ah stocke 60 Wh. On n'en utilise que la moitié pour ne pas
    l'abîmer, soit 30 Wh : le tracker tient **1 à 2 jours sans aucun soleil** selon le mode du
    Heltec (32 Wh par jour au pire, 13 au mieux, ESP32-C3, moteurs et capteurs compris : § 8 bis). Une journée de beau temps (≈ 30 Wh) remplit cette
    moitié. Pour tenir plus longtemps, il faut réduire la consommation du Heltec : WiFi coupé
    hors des mises à jour, écran éteint, sommeil léger entre deux corrections.
* **Étalonnage.** DFRobot demande d'étalonner le courant du SEN0291 :
  1. mettre un multimètre en série (calibre 10 A) pendant un mouvement des moteurs ;
  2. diviser le courant du multimètre par celui que lit A5 ;
  3. mettre ce rapport dans `reglages.h` (`K_TRACKER`).

  Faire de même pour A4 au soleil (`K_PANNEAU`).

Le programme lit les deux modules directement par leurs registres, sans bibliothèque (`capteurs.h`) : réglage `0x3FFF` (32 V, ±320 mV sur le shunt,
moyenne de 128 mesures, soit 68 ms, qui lisse les à-coups des moteurs), puis **courant = tension du shunt / résistance du shunt**, et l'énergie cumulée toutes les
0,2 s, ou à chaque réveil quand la carte dort. Le même calcul sert pour les deux : seule la valeur du shunt change.

**LoRa.**
* L'**antenne 868 MHz** fournie se visse sur le connecteur IPEX. **Ne jamais émettre sans
  elle** : l'étage de sortie peut griller.
* Les données partent dans une **trame de 38 octets**, octets de poids faible en premier
  (l'ordre de l'ESP32). Elle est aussi au folio 2 du schéma.

  | Octets | Champ | Type | Unité |
  |---|---|---|---|
  | 0 | version de la trame (= 1) | uint8 | |
  | 1–2 | numéro du message | uint16 | de 0 à 65 535, puis repart à 0 |
  | 3–6 | azimut : consigne, position | 2 × int16 | 0,01° ; de −180° à 180°, 0 = nord, + vers l'est |
  | 7–10 | élévation : consigne, position | 2 × int16 | 0,01° |
  | 11–12 | erreur de pointage | uint16 | 0,001° |
  | 13–20 | photodiodes HG, HD, BG, BD | 4 × int16 | valeur brute de l'ADS1115 |
  | 21 | état | uint8 | bits : 0 butée basse, 1 aimant Hall, 2 moteurs alimentés, 3 GNSS valide, 4 calibre intérieur de l'ADS1115, 5 A4 absent, 6 A5 absent, 7 alarme en cours |
  | 22–23 | panneau : tension (A4) | uint16 | mV |
  | 24–25 | panneau : courant (A4) | int16 | 0,1 mA |
  | 26–27 | 12 V du tracker : tension (A5) | uint16 | mV |
  | 28–29 | 12 V du tracker : courant (A5) | int16 | mA |
  | 30–33 | énergie produite par le panneau | uint32 | mWh, cumulée depuis la mise sous tension |
  | 34–37 | énergie consommée par le tracker | uint32 | mWh, cumulée depuis la mise sous tension |

  Le récepteur obtient la puissance (tension × courant), et l'énergie d'une journée par
  différence entre deux messages. La comparaison des deux énergies montre si le panneau
  couvre la consommation du tracker.
* Dans la bande 868 MHz, chaque émetteur ne doit occuper le canal que 1 % du temps en
  général. 38 octets durent environ 0,3 s en SF9 : un message par minute. En SF12 (2 s), un
  message toutes les 5 minutes.
* **Réglages** : 868,1 MHz, SF9, 125 kHz, codage 4/5, mot de synchronisation 0x12, 25 mW à l'antenne. Le programme tient compte de l'ampli du V4 et
  reconnaît seul la version de la carte (V4.2 ou V4.3).
* **Les alarmes partent en plus en clair**, trois fois : un message dont le premier octet n'est pas 1 est un texte (« moteur d'azimut : 0 mA, il est débranché… »).
* La réception se fait sur un second module LoRa réglé pareil. C'est du LoRa simple, d'une carte à l'autre : pour passer par une passerelle
  LoRaWAN (The Things Network), il faudrait changer la partie radio du programme.

**GNSS (facultatif, conseillé dehors).** Le module L76K de Heltec se branche sur le connecteur GNSS de la carte. Il donne l'heure et la position pour le
calcul du Soleil (§ 7). Le programme l'allume au démarrage puis une fois par nuit, et l'éteint dès qu'il a répondu : il consomme autant que la carte.

**Mettre à jour le programme sans ouvrir la boîte.** Si le WiFi est réglé, il reste allumé **10 minutes après chaque mise sous tension** : couper puis remettre
l'interrupteur S1, et envoyer le programme par le port réseau « tracker » de l'Arduino IDE. L'IDE demande le mot de passe `OTA_CLE`.

**Câbles : section de chaque fil** (détail au folio 3 du schéma). La section dépend du
courant et de la longueur. Elle est écrite sur chaque fil du schéma, et dans ses propriétés
QElectroTech (« Section du conducteur »).

| Liaison | Courant | Longueur | Section | Fil |
|---|---|---|---|---|
| Sortie LOAD du régulateur (ou bloc 12 V) → F1 → S1 → A5 → X1, et 0 V | 1,5 A | < 30 cm | **AWG 18** (0,82 mm²) | souple, rouge et noir, dans la boîte |
| 12 V et 0 V sur la plaque (entrée de U1 et cartes ULN2003, un seul moteur à la fois) | 0,4 A | < 15 cm | **AWG 22** (0,33 mm²) | rouge et noir |
| 5 V : U1 → D1 → Heltec, U1 → capteur Hall (X5), et leur 0 V | 0,5 A | < 10 cm | **AWG 22** (0,33 mm²) | orange et noir |
| Moteurs M1 et M2 (cartes ULN2003 → X2, X3 → moteur) | 0,06 A par bobine, sous 12 V | 0,5 m | **AWG 24** (0,20 mm²) | câble souple 5 conducteurs par moteur : 4 bobines et le commun (rouge) |
| Entrées IN1 à IN8 des cartes, 3,3 V, I²C, filtres du capteur | < 20 mA | < 10 cm | **AWG 24** (0,20 mm²) | monobrin |
| Fin de course S2 (X4) et capteur Hall B1 (X5) | 10 mA | 0,5 m | **AWG 26** (0,13 mm²) | câble souple 2 et 3 conducteurs |
| Capteur solaire (X6) | 8 mA | 0,8 m | **AWG 26** (0,13 mm²) | câble souple **blindé** 6 conducteurs |
| Pattes des photodiodes, dans le boîtier du capteur | 2 mA | 5 cm | **AWG 28** (0,08 mm²) | fil fin isolé (fil à wrapper) |
| Panneau → A4 (le +) et régulateur (le −) | 0,6 A | 0,8 m | **AWG 20** (0,52 mm²) | câble souple 2 conducteurs, par la boucle de câble |
| A4 (VIN−) → régulateur de charge (PV+) | 0,6 A | < 20 cm | **AWG 20** (0,52 mm²) | rouge, dans la boîte |
| Régulateur → F2 → batterie | 0,6 A | < 20 cm | **AWG 18** (0,82 mm²) | souple, rouge et noir, dans la boîte ; F2 à moins de 10 cm de la batterie |
| I²C des wattmètres (J1 → A4, A5) | < 2 mA | < 20 cm | **AWG 26** (0,13 mm²) | câble STEMMA QT (A4) et câble Gravity (A5) |
| Antenne LoRa | radio | 10 cm | coaxial 50 Ω | IPEX vers SMA (1,13 mm ou RG178) |

* En AWG 18, la chute de tension sur l'aller-retour du 12 V (2 × 0,3 m, 1,5 A) n'est que de
  0,02 V. Un moteur 28BYJ-48 12 V a des bobines de 200 Ω : la résistance du câble de 0,5 m en AWG 24
  (moins de 0,1 Ω par fil) ne change rien.
* **Tout ce qui sort de la boîte est en multibrin souple** (câble du panneau compris), jamais
  en monobrin, qui casse à force de plier dans la boucle de câble.
* Torsader les 5 fils de chaque moteur ensemble : ils rayonnent moins de parasites vers les capteurs.
* Le câble du capteur solaire passe à l'écart des câbles moteurs. Son blindage est relié au
  0 V **côté boîte seulement**.
* Dans les borniers à vis, sertir un **embout de câblage** : 0,75 mm² pour l'AWG 18,
  0,5 mm² pour l'AWG 20 et 22, 0,25 mm² pour l'AWG 24 et 26.

**Installation.** Toute l'électronique est dans **une seule boîte étanche (IP55), derrière le panneau** (§ 6 bis) : plaque,
wattmètres, régulateur, batterie et fusibles. Seuls restent dehors les moteurs, le fin de course, le capteur Hall, le capteur solaire
et le panneau. La boîte tourne avec eux : leurs câbles sont courts, entrent par des presse-étoupes, et **aucun ne traverse l'axe
d'azimut** (folio 2 du schéma : nombre de conducteurs par câble).

### Implantation de la boîte de l'électronique

L'électronique tient sur une **plaque à pastilles de 7 × 10 cm** (24 × 34 trous utilisés : une
plaque d'essais ECS1/2 en époxy, coupée à 28 × 38 trous, voir la liste des composants), tassée au
plus près. La même boîte reçoit aussi les deux wattmètres, la batterie, les fusibles et le régulateur de charge. L'implantation est
dessinée à l'échelle dans Fritzing :
[`Partie Information/Implantation_Boitier.fzz`](Partie%20Information/Implantation_Boitier.fzz), à ouvrir dans
Fritzing (gratuit), vue « Platine d'essai ». Le fichier est généré par
`scripts/generate_implantation_fritzing.py`.

![Implantation de la boîte de l'électronique](Partie%20Information/Images/implantation_boitier.png)

| La plaque à pastilles, de plus près |
|---|
| ![Plaque à pastilles 7 × 10 cm](Partie%20Information/Images/plaque_pastilles.png) |

* **Organisation de la plaque** : chaque pièce est à côté de ce qu'elle dessert, ce qui
  raccourcit les fils.
  * **En haut**, les borniers des câbles de la tête : ceux des moteurs (X2, X3, 5 pôles au pas de
    2,54 mm) au-dessus de leurs ULN2003A, ceux des capteurs (X4 à X6) au-dessus de l'ADS1115. Les 4 photodiodes
    de X6 tombent droit sur les entrées A0 à A3.
  * **Au milieu à gauche**, les deux **puces ULN2003A** (DIP-16, debout), puis l'**ESP32-C3** sur barrettes à leur
    droite, le **100 µF C1** juste à côté, et le réseau de tirages RN1 dessous. Les **cartes ULN2003 du kit**
    (31 × 35 mm) ne tiennent pas sur la plaque de 7 × 10 cm : on met à leur place la **puce ULN2003A**
    (mêmes entrées et sorties : broches 1 à 4 = IN1 à IN4, 16 à 13 = sorties 1 à 4, 9 = COM et fil rouge
    au +12 V, 8 = 0 V, entrées 5 à 7 au 0 V). Les cartes du kit restent en secours.
    À droite, l'**ADS1115** avec ses filtres juste dessous (R1 à R4, C3 à C6).
  * **En bas**, le Heltec, USB-C au bord gauche. D1 et les résistances de tirage R6 et R7 sont le
    long du bas, près des broches qu'elles desservent.
  * **Au bord droit**, vers l'énergie : J1 (bus I²C des wattmètres), le mini abaisseur U1 et X1
    (12 V, fils entrant par la droite).
  * Aucune pièce n'est cachée sous un module : tout reste visible, mesurable et réparable.
* **Dans la boîte, la plaque est tournée d'un quart de tour** : les borniers de la tête (X2 à X6) regardent le couloir de câblage, à droite ;
  le 12 V (X1) regarde vers le bas ; la prise USB-C du Heltec regarde vers le haut.
* **Modules sur barrettes femelles**, pour pouvoir les retirer : Heltec V4 (2 × 18 broches),
  ADS1115 (1 × 10) et ESP32-C3 (2 × 8) ; ULN2003A sur des supports DIP. Les résistances, les condensateurs et la diode
  sont soudés. U1 est posé à plat, tenu par 4 pattes (des chutes de pattes de résistance)
  soudées dans ses pastilles et dans la plaque.
* **Batterie G1 debout, à gauche** : 88 mm de large, 100 mm de haut, **70 mm dans la profondeur** de la boîte, bornes en haut.
  Calée par de la mousse, et par une plaque de mousse de 10 mm sous le couvercle : 1,9 kg ne doivent pas se promener dans la boîte.
  * Elle doit être **étanche (AGM, « VRLA », sans entretien)**, comme les batteries au plomb 12 V 5 Ah de ce format : la tête
    tourne et se transporte avec elle. Pas de batterie à bouchons (plomb ouvert, électrolyte liquide).
* **Régulateur A6 contre le fond, à droite, et la plaque devant lui**, dans son support imprimé (`Support_Plaque`) : à deux, ils prennent 60 mm de profondeur sur 85. Ses six bornes
  regardent aussi le couloir de câblage, et la plaque, moins large, laisse leurs vis accessibles.
  * **Fixation** : le régulateur est collé au fond, et le support sur le régulateur (adhésif double face d'extérieur, type VHB). La plaque **glisse dans ses deux rainures**, par le haut, jusqu'à la butée :
    elle s'enlève sans aucun outil. Ni vis, ni entretoise, ni trou de plus dans la boîte.
  * **Brancher ses six fils avant de poser la plaque.** Ses voyants sont cachés : les mesures de A4 et A5 arrivent de toute façon par LoRa.
  * **F1** est sur le fil, contre la borne LOAD : un fusible protège le fil qui le suit.
* **Wattmètres A4 et A5 au-dessus de la batterie**, collés sur **deux épaisseurs** du même adhésif : leurs soudures ne touchent pas le fond. Leur bus I²C arrive par la **barrette mâle J1** (2 × 4 broches : 3V3, GND, SDA, SCL
  pour chacun). Le fusible en ligne **F2**, entre le + de la batterie et le régulateur, est au même endroit :
  moins de 10 cm de fil depuis le +.
* **Couloir de câblage** de 2 cm, le long de la paroi droite. Sous le régulateur, 3 cm restent libres pour plier les câbles qui entrent par-dessous.
* **USB-C du Heltec au bord de la plaque, sans découpe** (elle casserait l'étanchéité). Il reste
  environ 14 mm jusqu'à la paroi du dessus : on reprogramme couvercle enlevé, avec un câble USB-C coudé,
  ou sans rien ouvrir par le WiFi (mise à jour OTA).
* **Borniers à vis** au bord de la plaque : au pas de 5,08 mm (KF301) pour le 12 V, au pas
  de 2,54 mm (DG308, fils AWG 26 à 18), deux fois moins larges, pour les moteurs et les capteurs.

  | Bornier | Pôles | Pas | Câble |
  |---|---|---|---|
  | X1 | 2 | 5,08 mm | 12 V (depuis A5 IN−) et 0 V (depuis LOAD− du régulateur) |
  | X2 | 5 | 2,54 mm | moteur M1 (élévation) : 4 bobines et le commun 12 V |
  | X3 | 5 | 2,54 mm | moteur M2 (azimut) : 4 bobines et le commun 12 V |
  | X4 | 2 | 2,54 mm | fin de course S2 |
  | X5 | 3 | 2,54 mm | capteur à effet Hall B1 (+5 V pris avant D1) |
  | X6 | 5 | 2,54 mm | capteur solaire |

  Le panneau n'a pas de bornier sur la plaque : il se branche directement sur A4 et sur le
  régulateur.
* **Hauteur au-dessus de la plaque** : ≈ 14 mm pour le Heltec, l'ADS1115 et l'ESP32-C3, ≈ 12 mm pour le 100 µF, ≈ 10 mm pour les
  borniers, ≈ 5 mm pour U1.
* **Traversées de la boîte**, toutes étanches, aux places du plan de perçage (§ 6 bis) :
  * **6 presse-étoupes PG7** : quatre par-dessous (moteurs M1 et M2, fin de course, capteur Hall), deux en haut à gauche (panneau, capteur solaire). Faire faire à
    chaque câble une **boucle d'égouttement** (un U plus bas que le presse-étoupe) : l'eau qui coule le long du câble tombe avant d'arriver à la boîte ;
  * l'**interrupteur S1, étanche** (petit, à levier, avec capuchon en silicone), en haut à droite ;
  * l'antenne LoRa à l'extérieur, à droite, par un câble IPEX vers une **traversée SMA étanche** (avec
    joint) : une antenne enfermée dans la boîte porte moins loin. Une antenne articulée, **rabattue vers le bas** ;
  * un **aérateur à membrane** (M12, IP67), à gauche, et **un second en face, à droite** : il laisse passer l'air mais pas l'eau. La boîte
    chauffe le jour et refroidit la nuit : sans lui, elle aspire de l'air humide par les joints,
    et l'eau se condense dedans. Il laisse aussi sortir l'hydrogène qu'une batterie au plomb peut dégager en fin de charge : c'est pour lui qu'il en faut deux. Ajouter un sachet de gel de silice, et
    **couvrir les deux bornes de la batterie** (capuchons ou ruban isolant) : une clé qui tombe entre elles ferait un court-circuit.
* **Chaleur** : la boîte est claire et reste à l'ombre du panneau. En plein soleil, une
  boîte fermée dépasse vite 50 °C : la batterie s'use bien plus vite au chaud, et le
  régulateur est prévu pour 55 °C au plus.
* **Une autre boîte ?** Étanche (IP55 au moins), opaque et claire, au moins 200 × 150 × 85 mm à l'intérieur. Changer ses cotes dans `scripts/generate_boite.py`, l'écart des
  consoles dans `scripts/generate_fourche.py` (`X_CONSOLE`), et relancer ce dernier : il refait les pièces et les contrôles.

## 6 bis. La boîte de l'électronique derrière le panneau

| Ce qui la tient | Couvercle enlevé, vue de derrière |
|---|---|
| ![La boîte et ses consoles, vue éclatée](Partie%20Mati%C3%A8re/Images/fourche_boite_eclatee.png) | ![La boîte ouverte et son contenu](Partie%20Mati%C3%A8re/Images/fourche_boite_ouverte.png) |

C'est une boîte de dérivation étanche du commerce : **IP55, 220 × 170 × 90 mm**. Elle est **debout juste derrière le panneau, couvercle vers
l'arrière**, sur deux **consoles** imprimées, accrochées aux pieds des bras. Elle tourne avec la tête :

* **aucun câble ne descend au trépied** : rien ne passe par le moyeu, rien ne se tord quand la tête tourne ;
* elle reste **à l'ombre** : le panneau suit le Soleil, il est toujours devant elle ;
* **tout est dans une seule boîte : 2,8 kg**, dont 1,9 pour la batterie. L'implantation est à la fin du § 6.

**Le poids passe par des crochets, pas par des vis** : chaque console pose son crochet dans une encoche du bras, et porte la boîte sur sa semelle. Quatre vis M5 × 25 suffisent alors, deux pour les consoles, deux pour la
boîte. Les consoles sont dans la liste des pièces à imprimer (§ 2), les vis dans celle des achats (§ 3). Il faut en plus une bande de mousse de 1 mm sur chaque console, une plaque de
mousse de 10 mm et de l'adhésif double face d'extérieur (type VHB).

### Perçage de la boîte

![Plan de perçage de la boîte](Partie%20Mati%C3%A8re/Images/boite_percage.png)

* **Les câbles de la tête entrent par le dessous, à droite**, à l'abri de la pluie. À gauche, le berceau d'azimut est à 9 mm sous la boîte : un presse-étoupe n'y tient pas.
* **Ceux du panneau et du capteur solaire entrent en haut à gauche**, du côté où il n'y a pas d'engrenage. Leur faire faire une boucle plus basse que le trou, pour que l'eau goutte.
* Percer de préférence dans la **bande lisse, près du couvercle** (62 mm du fond) : un presse-étoupe s'appuie mal sur les ronds en relief. **Aucun trou sur le dessus, ni plus haut que sur le
  plan** : panneau à plat, son cadre passe tout près.
* **L'antenne** est à droite, **rabattue vers le bas** : le panneau ne peut pas la toucher.
* **L'intérieur de la boîte n'a pas été mesuré** (parois comptées à 2,5 mm, coins supposés pris par les vis du couvercle). Avant de percer, poser dedans la batterie, le régulateur et la plaque, et présenter
  chaque presse-étoupe avec son écrou.

### Montage

1. **Consoles** accrochées aux pieds des bras (§ 5) : la droite avant de poser le panneau, la gauche après le moteur d'azimut. **Mettre d'abord l'écrou M5 dans son logement**, côté panneau, avec une goutte de colle.
2. Poser la boîte **vide** sur les consoles, au milieu, et **marquer les deux trous rouges à travers les consoles**, depuis le côté du panneau : c'est plus juste que de les tracer. Percer à 5,5 mm (avant-trou
   de 3), puis les trous des côtés.
3. Coller la mousse de 1 mm, puis visser la boîte **par l'intérieur** : vis M5 × 25, rondelle, cordon de silicone, fond de la boîte. **Le faire avant de poser la batterie**, qui cache la vis de gauche.
   Serrer jusqu'à ce que le silicone déborde un peu, pas plus : c'est du plastique.
4. **Mesurer d'abord le régulateur**, avant d'imprimer `Support_Plaque` : la CAO prend 110 × 80 × 25 mm (cotes du revendeur), son fabricant annonce 120,3 × 67 × 21,8. Les deux tiennent dans la boîte, le second 3 mm plus bas.
   Le coller au fond, coller dessus le **support de la plaque**, brancher les six fils du régulateur, puis glisser la plaque dans le support, par le haut.
5. Poser la batterie, bornes en haut, la caler avec de la mousse **et la retenir par une sangle ou un ruban adhésif large** : elle fait 1,9 kg, et la boîte tourne et se transporte. **Brancher la batterie en premier**, puis le panneau, puis la sortie LOAD.

**Pour enlever la boîte sans l'ouvrir** (réglage du jeu d'azimut, transport) : couper S1, mettre le panneau entre 20 et 60°, retirer les deux vis M5 × 25 des consoles, par l'arrière, sous la boîte, **soulever de 1 à 2 cm** pour
décrocher les consoles, puis tirer vers l'arrière. Elle part avec elles, et se pose à côté : les 25 cm de mou des câbles suffisent, rien n'est à débrancher.

### Ce que cela coûte

La batterie est en hauteur : le trépied porte **5,9 kg au lieu de 3,1**, et le vent le renverse plus tôt : 10 % plus tôt panneau vertical, un quart plus tôt panneau à plat (même calcul des deux côtés, pieds à 50 cm, sans
lest, dans la pire des 11 591 positions). Il faut maintenant **38 à 42 km/h**, panneau vertical, et **48 à 60 km/h**, panneau à plat (§ 8).

L'azimut doit aussi remonter la boîte quand le trépied n'est pas de niveau : c'est l'axe qui a le moins de marge (×3,3 à 5 m/s, § 9). L'élévation ne change pas : la boîte n'est pas sur ce qui bascule.

La stabilité et les consignes de vent sont au § 8, les moteurs au § 9.

**Si le trépied ne tient pas 6 kg** (essai du § 8) : laisser la batterie en bas, dans une deuxième boîte étanche. Le trépied ne porte plus que 4 kg, mais deux fils doivent alors monter **par l'extérieur**, avec une
boucle souple autour du socle : le boulon central prend maintenant la place du passage dans le moyeu. La tête ne fait jamais un tour complet, une boucle de 60 cm suffit.

### Ce qui a été vérifié

* **Aucune collision sur toute la course** : panneau contrôlé tous les degrés (3 mm au moins avec la tête, 12 avec les presse-étoupes, l'antenne et l'interrupteur), pièces mobiles
  dans 39 positions. Le montage et la sortie de la boîte passent.
* **À l'intérieur** : tout tient, chaque écrou de presse-étoupe et ses fils ont leur place, et les vis de droite restent accessibles sans rien démonter.
* **Solidité** : consoles à 1,4 MPa sous le poids, 8,9 avec 10 kg posés sur la boîte (limite 45), et le haut de la boîte bouge alors de 2 mm. La structure reste à 11,2 MPa, et à 7,3 entre les couches (limite 16).
* **Le poids de la boîte fait pencher la tête** d'environ 0,5° vers l'arrière, en permanence (0,35° dans le serrage, le reste dans la structure) : régler l'origine d'élévation avec la
  boîte en place. Le programme apprend le reste (§ 7).
* **Cotes de la boîte** : l'étiquette pour l'extérieur, des photos au réglet pour le corps et les entrées, à 2 mm près.

## 7. Capteur solaire de la démonstration

Le capteur est celui du [README principal](../README.md) (§ 4) : même boîtier, même croix,
mêmes photodiodes BPW34. Pour la
démonstration, le boîtier et son équerre sont imprimés. **Il est fixé sur le petit côté haut
du cadre** (le côté de 253 mm qui monte quand le panneau s'incline) : les grands côtés portent les ferrures.

| Pièce | Impression |
|---|---|
| `Capteur_Solaire_Boitier` | **PETG noir**, croix en haut, **100 %** de remplissage (18 g). Un PETG clair laisse passer la lumière à travers les murs et fausse la mesure. À défaut, le peindre en noir mat, intérieur des logements compris. Il chauffe au soleil comme tout objet noir, mais ne porte aucune charge |
| `Capteur_Solaire_Support` | N'importe quelle couleur, plaque sur le plateau (8 g). Les trous de l'âme sont en goutte |

1. Repérer la cathode de chaque BPW34 au multimètre, en position diode. Quand l'appareil
   affiche environ 0,5 V, la pointe rouge est sur l'anode et la noire sur la cathode.
2. Glisser chaque BPW34 dans son logement **par en dessous**, face transparente vers le
   haut, jusqu'au plancher. La pousser contre le coin du logement **du côté de la croix**, de
   la même façon pour les quatre, puis la bloquer par un point de colle chaude par-dessous.
3. Relier les 4 cathodes au fil du 3,3 V, et souder un fil sur chaque anode. Isoler les
   soudures (gaine thermorétractable ou colle chaude).
4. Faire passer le câble (5 fils : 3,3 V et les 4 signaux) par le passage carré de
   l'équerre, puis derrière le panneau, le long du cadre, jusqu'à l'axe d'élévation, à gauche. Laisser une boucle souple
   (le panneau bascule de plus de 90°) avant d'entrer dans la boîte de l'électronique.

**Branchement**, identique pour chacune des 4 photodiodes (folio 1 du schéma électrique,
§ 6). Les résistances, les condensateurs et l'ADS1115 sont dans la boîte de l'électronique,
pas dans le capteur :

```
3,3 V ──────── cathode   BPW34   anode ──┬───────┬──────► ADS1115 : A0 (HG), A1 (HD),
                                         │       │                  A2 (BG), A3 (BD)
                                       1 kΩ    100 nF
                                         │       │
GND ─────────────────────────────────────┴───────┘
```

**La résistance : 1 kΩ, à couche métallique, ±1 %, 1/4 W.**
* En plein soleil (≈ 1000 W/m²), la fenêtre de 2,2 × 2,2 mm reçoit environ 4,8 mW. La BPW34
  en tire environ 0,3 A/W sur le spectre solaire, soit **≈ 1,5 mA**, entre 1,2 et 2 mA selon
  le ciel et l'exemplaire.
* Avec 1 kΩ, cela fait **≈ 1,5 V** sur l'entrée, entre 1,2 et 2 V. L'ADS1115, réglé sur son
  calibre ±4,096 V, le lit à environ 12 000 points, et une erreur de 0,1° change le signal
  d'environ 190 points. Sur la Lune, le Soleil plus fort (1361 W/m²) donnerait environ 2 V :
  encore dans le calibre.
* La photodiode garde au moins 1,3 V de polarisation inverse (3,3 V − 2 V) : sa réponse reste
  linéaire. La résistance ne dissipe que ≈ 2 mW.
* ±1 % et couche métallique : les 4 résistances restent égales et varient peu avec la
  température, ce qui compte puisque le programme compare les 4 signaux. L'étalonnage au
  papier calque (README principal, § 4) corrige ce qui reste.
* **En intérieur, sous une lampe**, la lumière est 10 à 50 fois plus faible : 30 à 150 mV.
  On garde les mêmes 1 kΩ. Le programme passe l'ADS1115 sur un calibre plus petit
  (±0,256 V, 7,8 µV par point), ce qui donne encore 4 000 à 19 000 points. Règle simple :
  si le signal le plus fort dépasse 90 % du calibre, prendre le calibre au-dessus ; s'il
  tombe sous 20 %, celui en dessous.
* Le **condensateur de 100 nF** (céramique, 50 V) en parallèle sur chaque résistance filtre le
  bruit : avec 1 kΩ, il lisse au-delà d'environ 1,6 kHz, bien plus vite que le Soleil ne bouge.
* Lecture : 128 mesures par seconde (réglage par défaut), les 4 entrées l'une après l'autre,
  moyenne de 8 à 16 tours.

### Stratégie de suivi sur Terre : le calcul et les photodiodes ensemble

1. **Le calcul fait le gros du pointage.** Avec l'heure et la position données par le GPS du
   Heltec V4 (ou réglées à la main), l'ESP32 calcule l'azimut et la hauteur du Soleil. Le
   calcul marche le matin, sous les nuages, et permet de revenir vers l'est la nuit. Mais il
   ne connaît pas l'orientation de la tête : où est le nord, et si le trépied est de niveau.
2. **Les photodiodes corrigent l'erreur restante** dès que le Soleil est assez fort (0,35 V sur la plus éclairée ;
   1,5 V en plein soleil). L'ESP32 en déduit **comment la base est posée** : de combien elle est tournée et penchée, et si le zéro
   d'élévation et le capteur sont un peu à côté. Quand un nuage passe, le calcul seul reste
   juste : à 3° près au pire dès le premier jour, soit 0,1 % d'énergie perdue.

L'erreur vue par le capteur est toujours répartie entre ces causes, selon leur vraisemblance : une base tournée de 10° est banale, une base
penchée de 10° ne l'est pas. Un exemple : à La Réunion, **l'aiguille d'une boussole montre 19° à l'ouest du vrai nord**. Si on l'oublie en posant le trépied, le
programme s'en aperçoit au premier rayon de soleil et corrige tout seul (essai « boussole », base tournée de 25°).

### Cadence du suivi : une petite correction toutes les 2 minutes

Le panneau ne suit pas le Soleil en continu. Il le rattrape **par petites corrections**,
avec les moteurs coupés entre deux corrections :

1. **Toutes les 10 secondes**, l'ESP32 lit les 4 photodiodes et recalcule la position du
   Soleil.
2. **Tant que l'écart reste sous 0,25°**, il ne bouge pas.
3. **Dès qu'il atteint 0,25°**, il tourne l'axe concerné de **0,5°**. Le panneau se place
   ainsi 0,25° en avance : le Soleil le rattrape, le dépasse, et l'écart revient à 0,25°
   environ **2 minutes plus tard** (le Soleil avance de 15° par heure, soit 0,25° par minute).
4. Chaque axe se corrige seul, et **jamais les deux moteurs ensemble** (§ 6). La cadence varie dans la
   journée : l'élévation s'arrête presque vers midi, alors que l'azimut accélère vers midi en été. En azimut, les 0,25° se comptent
   **sur le ciel** : quand le Soleil est haut, il faut tourner beaucoup plus pour les faire (cinq fois plus à 78° de hauteur).
5. Si le ciel est couvert (signal trop faible), le panneau suit la position calculée, avec
   la même règle.
6. Le soir, il se gare à plat, puis revient vers l'est pour le lever du lendemain, **en un seul mouvement lent** : à
   167 demi-pas par seconde, la tête tourne à 0,11°/s, soit **environ 27 minutes pour
   un demi-tour** (180°). C'est long, mais la nuit n'a aucune importance.

**Une correction n'est pas un à-coup.**
* 0,5°, c'est le diamètre apparent du Soleil. Cela représente **747 demi-pas** de moteur, sur les deux axes
  (4076 demi-pas par tour de l'arbre, roues de 132 dents), de 0,0007° chacun.
* La correction dure **4,5 secondes** et glisse sans saut. Il n'y a pas de rampe : à cette
  vitesse, le moteur démarre sans décrocher (§ 9, essayé en simulation : une rampe n'apporte rien).
* Les sorties de l'ESP32-C3 sont à 0 hors mouvement : **aucun courant dans les bobines**. Comme la vis
  bloque le moteur quand il est coupé, il repart exactement de là où il s'était arrêté.

**Pourquoi pas un suivi continu.** Il faudrait garder les moteurs alimentés en permanence :
environ 1,4 W par moteur (deux bobines à 12 V, 60 mA chacune, à 200 Ω), de quoi chauffer et ramollir
leur support en PETG, et un gaspillage pour un panneau qui produit 8 W en plein soleil. Avec la
cadence ci-dessus, les moteurs sont alimentés environ 4 % du temps pour le suivi (6 à 11 % avec le retour de la nuit, § 8 bis), et l'écart de pointage ne
dépasse jamais 0,25°, soit 0,001 % de puissance perdue.

**Pour une vidéo en accéléré** (time-lapse), on peut descendre le seuil à 0,05° et la
correction à 0,1° : le panneau se recale alors toutes les 25 secondes environ, et le
mouvement paraît continu à l'écran. La consommation reste de quelques dizaines de mW.

## 8. Sur un trépied

| Ce qui se serre | En coupe, par l'axe des vis |
|---|---|
| ![La tête descend sur le manchon du trépied](Partie%20Mati%C3%A8re/Images/fourche_trepied_serrage.png) | ![La base serrée, en coupe](Partie%20Mati%C3%A8re/Images/fourche_trepied_coupe.png) |

La base est dessinée pour le **trépied du groupe**, sans sa rotule, et **élargi** : ses pieds sont à 50 cm de l'axe. En haut de sa colonne, il a un **manchon** lisse (Ø21, 16 mm de haut) posé sur une
**collerette** (Ø39). La tête s'y tient ainsi :

* le **fond** est posé sur la collerette : c'est elle qui porte le poids ;
* le **mors** serre le manchon contre le fond, sur toute sa hauteur, tiré par **deux vis M5 × 40**. Le tournevis arrive de face, par une encoche ouverte ;
* une **bande de papier de verre fin** (grain 120, 16 mm de haut) est collée dans l'arrondi du fond et dans celui du mors, grains vers le manchon. Sans elle, une fois le plastique tassé, la base tiendrait deux fois moins ;
* rien n'est percé, collé ni vissé dans le haut du trépied : on enlève la tête en desserrant deux vis ;
* l'encoche sous le socle laissait passer les câbles. Depuis que l'électronique est sur la tête, **rien n'y passe plus**.

Le cas lunaire garde sa colonne Ø50.

### Élargir le trépied : les pieds à 50 cm de l'axe

| Une barre rallongée, vue éclatée | Le trépied élargi |
|---|---|
| ![Une barre du trépied et sa rallonge](Partie%20Mati%C3%A8re/Images/fourche_trepied_rallonge.png) | ![Le trépied élargi, avec ses cotes](Partie%20Mati%C3%A8re/Images/fourche_trepied_elargi.png) |

Tel qu'il est vendu, le trépied a les pieds à 23 cm de l'axe : avec la tête dessus, il bascule sur une pente de 6°, ou dans un vent de 23 km/h. On l'élargit **sans rien
démonter ni ajouter autour** :

* chacune des trois **barres** qui relient les jambes au moyeu est une tôle pliée en **U à l'envers**. On la **scie en deux au milieu** ; ses deux rivets d'origine restent en place ;
* on écarte les deux moitiés et on **cale dedans, par-dessous, un plat en aluminium**. **Deux vis M5** le tiennent dans chaque moitié : si l'une lâche, l'autre suffit encore ;
* pour garder la même hauteur, on **sort de 15 cm le dernier tube** de chaque jambe. Tube rentré, le pied ne serait qu'à 40 cm.

| | D'origine | **Élargi** |
|---|---|---|
| Par terre, de l'axe au bout d'un pied ; d'un pied à l'autre | 23 cm ; 40 cm | **50 cm ; 87 cm** |
| Une barre, de rivet à rivet | 153 mm | **283 mm** |
| Une jambe, par rapport à la verticale | 22° | **44°** |
| Hauteur de la collerette, de l'axe d'élévation | 540 mm ; 846 mm | inchangées |

**Il faut** : 1 m de plat en aluminium de 15 × 2 mm (trois morceaux de 255 mm ; un 12 × 3 va aussi), 12 vis M5 × 12 avec leurs rondelles et leurs écrous, 3 m de cordelette, une scie à métaux, une lime, un foret de
5,5 mm (le même que pour la boîte), un embout cruciforme PH2 et une douille de 8 mm. **Mesurer d'abord l'intérieur du U** au pied à coulisse : 14 mm d'après les photos. Le plat doit y entrer juste :
s'il est trop large, limer ses deux bords sur les 62 mm qui entrent dans chaque barre. Toutes les cotes sont sur la feuille **TS-09** des [plans](Partie%20Mati%C3%A8re/Dossier%20L3/Plans_et_nomenclature.pdf).

1. **Desserrer la bague orange** du moyeu : il doit coulisser le long de la colonne. Sortir de 15 cm le dernier tube de chaque jambe et refermer les verrous.
2. **Scier une seule barre**, au milieu. Coucher le trépied et ouvrir cette jambe à la main, jusqu'à ce que son pied soit à 50 cm de l'axe de la colonne. **L'articulation du haut doit s'ouvrir deux fois plus
   qu'aujourd'hui, et cela n'a pas pu être vérifié sur les photos.** Si elle bute avant, ne pas forcer et ne pas scier les autres barres : à 45 cm, c'est encore bon. En dessous, refermer la barre
   avec un plat plus court et lester le trépied : 8 kg de sable sous la colonne tiennent le même vent.
3. Scier les deux autres barres, limer les bavures, couper les trois plats et casser leurs angles. Glisser chaque plat dans ses deux moitiés de barre, plaqué sous le dessus du U.
4. Poser le trépied sur un sol plat. Écarter les jambes jusqu'à **87 cm entre les pieds, les trois fois**. Monter le moyeu jusqu'à ce que les barres soient **à plat** (environ 9 cm plus haut
   qu'avant), et serrer la bague orange. Barres à plat, les jambes ne peuvent plus s'ouvrir.
5. Pointer, puis **percer** à 5,5 mm à travers la barre et le plat, à **43 et 63 mm de chaque rivet** (une cale de bois dessous). Percer le premier trou, le visser, puis percer le second. Près de la jambe, il n'y a que 45 mm
   au-dessus de la barre : ces trous-là se percent par-dessous, trépied couché. Visser : tête dessus, rondelle et écrou dans le creux du U, à 0,7 N·m, **en tournant l'écrou** (douille de 8) ; retenir la tête avec un embout cruciforme tenu à la main. Le plat, calé dans le U, ne
   peut pas pivoter autour de sa vis.
6. Mesurer encore les trois écarts de 87 cm, regarder la bulle, et vérifier que c'est bien le caoutchouc des pieds qui touche le sol.
7. **Relier les trois pieds par une cordelette**, tendue près du sol. Si une barre lâchait, les jambes ne pourraient pas s'ouvrir et la tête ne tomberait pas.
8. **L'essai avant de poser la tête : 12 kg sur la colonne pendant une nuit** (douze bouteilles d'eau d'un litre), tubes sortis. C'est deux fois le poids réel. Tracer un trait de crayon sur chaque tube, au ras de son verrou :
   au matin, il ne doit pas avoir bougé, et rien ne doit avoir plié.

Le trépied **se replie toujours**, presque à fond : desserrer la bague orange, monter le moyeu et refermer les jambes, jusqu'à ce que les vis touchent la colonne.

**Est-ce assez solide ?** `scripts/verification_trepied.py` calcule les barres, les jambes et les verrous :

| Ce que le trépied porte | Une barre tire | Un verrou retient | Le tube le plus chargé | Coefficient |
|---|---|---|---|---|
| Le tracker, sans vent | 40 N (4,1 kg) | 34 N | 17 MPa | **×6,6** |
| Avec un vent de 5 m/s | 44 N | 39 N | 19 MPa | ×5,8 |
| Avec un vent de 40 km/h | 56 N | 53 N | 24 MPa | ×4,5 |
| 10 kg de plus, posés sur la tête | 101 N | 85 N | 43 MPa | ×2,6 |
| Quelqu'un qui s'appuie dessus (20 kg) | 163 N | 137 N | 69 MPa | ×1,6 |

* Sous le poids du tracker, la tête descend de 0,8 mm et penche de 0,03° : on ne le voit pas.
* **Deux vis par joint** : dans le pire de ces cas, la barre en aluminium tient 6,9 fois l'effort au bord des trous, et encore 3,4 fois si une des deux vis lâche.
* Limite prise : 110 MPa, de l'aluminium ordinaire, avec des tubes de 1 mm d'épaisseur (estimée). **Les articulations et les verrous sont en plastique et ne se calculent pas** : c'est
  l'essai d'une nuit avec 12 kg qui le dira.

### Avant d'imprimer le fond et le mors : quatre vérifications

Le trépied est modélisé d'après **sept photos prises avec un réglet** : le manchon est connu à 0,3 mm près. Le serrage rattrape environ 1 mm, mais **une mesure au pied à coulisse
vaut mieux** :

| À vérifier | Valeur du modèle | Si c'est différent |
|---|---|---|
| **Charge que le trépied supporte** | Inconnue ; il portera **5,9 kg** | La lire sur l'étiquette ou la notice, et **faire l'essai de 12 kg** une fois le trépied élargi (ci-dessus). S'il échoue, laisser la batterie en bas (§ 6 bis) |
| Diamètre du manchon, en haut et en bas | 20,65 et 20,97 mm | Changer `MANCHON` dans `scripts/generate_trepied.py`, puis relancer `python scripts/generate_fourche.py pieces` |
| Hauteur de la collerette au-dessus du sol, jambes ouvertes, colonne descendue | 540 mm (estimée) | Changer `H_COLLERETTE` : la stabilité est recalculée |
| Distance de l'axe au bout d'un pied, et masse du trépied | 500 mm une fois élargi ; 1,0 kg (estimée) | Plus large ou plus lourd, il tient mieux |

Imprimer ensuite `Fond_Socle` et `Mors_Trepied` en premier (3 h 25, 50 g) et les essayer sur le manchon, avant le reste de la base.

### Poser et serrer la tête

1. Ouvrir les jambes jusqu'à **87 cm entre les pieds**, barres à plat, et serrer la bague orange. **Descendre la colonne** et la bloquer. Tourner le trépied : **une jambe vers le sud**, et la
   jambe qui est entre la manivelle et la molette orange à droite quand on regarde le nord. Le mettre **de niveau** avec sa bulle, à 3° près : la boîte est décalée de l'axe, le moteur d'azimut
   doit la remonter si le trépied penche.
2. Vérifier que les deux bandes de papier de verre sont en place, desserrer les deux vis M5 (le mors recule de 0,5 mm) et poser la tête sur le manchon, jusqu'à la collerette : l'**aimant de la couronne vers le sud** (à La Réunion).
   Les têtes des deux vis sont alors du côté libre, sans molette ni manivelle. Au milieu de sa course, le panneau regarde le nord (§ 5, étape 24). Avec une
   boussole, le vrai sud est à **199°** : à La Réunion, l'aiguille montre 19° à l'ouest du vrai nord (celle d'un téléphone peut faire la correction). À 20° près, cela suffit : le programme
   apprend le reste (§ 7).
3. Serrer les deux vis **en alternance, à 0,5 N·m** : c'est peu, au tournevis, du bout des doigts. Plus fort, on risque de fendre le manchon.
4. **Essayer** : la tête ne doit pas tourner quand on la pousse à la main. Si le manchon tourne avec elle, c'est la colonne du trépied qu'il faut mieux bloquer. Resserrer les
   deux vis après une journée, puis chaque semaine : la boîte tire toujours dessus, et le PETG se tasse un peu.

### Est-ce que ça tient ?

`scripts/verification_base.py` calcule la base serrée sur le manchon. **Le plastique se tasse** : on ne compte que la moitié du serrage, 250 N par vis au lieu de 500. L'aide de la collerette n'est pas comptée non plus.

| | Ce que la base reçoit | Ce qu'elle tient, serrage tassé de moitié, avec le papier de verre | Marge | Sans papier de verre |
|---|---|---|---|---|
| Le poids de la boîte, en permanence | 2,8 N·m | 9,0 N·m avant de se décoller | **×3,2** | ×1,8 |
| Ce poids et un vent de 5 m/s, dans la pire position | 3,9 N·m | 9,0 N·m | **×2,3** | ×1,3 |
| Ce poids et un vent de 8 m/s, dans la pire position | 5,6 N·m | 9,0 N·m | **×1,6** | ×0,9 |
| Moteur d'azimut courant, bloqué contre sa butée | 2,4 N·m | 4,2 N·m avant de tourner | **×1,8** | ×0,9 |

* **Le papier de verre n'est donc pas une option** : sans lui, au bout de quelques jours, la base se décollerait à 8 m/s et tournerait dès qu'un moteur se bloque. Avec lui, il faut 43 km/h de vent sévère pour la décoller, et le
  trépied bascule avant (38 km/h).
* **Rien ne casse** : le fond et le mors restent au moins 1,4 fois sous leur limite, même dans une rafale de 49 km/h.
* Avec le moteur le plus fort imaginable (5,7 N·m), la base **glisserait** avant de casser : il faudrait seulement refaire l'orientation.
* Frottement supposé : 0,4 avec le papier de verre, 0,2 plastique contre plastique. Le plastique du manchon n'est pas connu : c'est l'essai du § 9 qui le dira.

### Le trépied modélisé : dimensions et stabilité

Les images de la tête montée sur ce trépied sont en haut de ce document.

L'assemblage complet est dans **`Fichiers 3D (CAO)/Demo_Trepied.step`** : tête
PETG, panneau, capteur solaire et trépied élargi, posé sur le sol en y = 0. Le trépied est
généré par `scripts/generate_trepied.py`, la tête par `scripts/generate_fourche.py`, qui
assemble le tout et fait les contrôles.

* **Relevé sur les photos au réglet** : le manchon, la collerette, le corps, le niveau à bulle, la molette orange, la manivelle et les brides bleues des jambes, à 2 mm près au plus. Le modèle,
  replacé sur les photos, tombe sur leurs contours.
* **Relevé sur les photos du trépied ouvert** : les tubes, les verrous, les barres et le moyeu, à 5 mm près.
* **Mesuré au mètre, avant de l'élargir** : les pointes des pieds à 230 mm de l'axe, et 600 mm du sol au plateau de l'ancienne rotule, d'où la hauteur de la collerette (540 mm environ).

**Ce que ça donne :**
* l'axe d'élévation est à **846 mm** du sol, 55 mm plus bas qu'avec la rotule. Panneau vertical, son
  bord haut est à environ 1,02 m et son point le plus bas à environ 0,67 m ;
* **aucune interférence**. Ce qui tourne passe à **66 mm** du trépied, et à 5 mm de son manchon à l'intérieur de la base, où le toit les sépare ;
* tête, panneau et boîte de l'électronique font **5,9 kg** (pièces imprimées comptées à leur vraie masse). Leur centre de gravité est à 48 mm de l'axe, du côté de la boîte, soit 2,8 N·m : la tête
  tire toujours un peu en arrière ;
* le tout fait 6,9 kg, trépied compris (1,0 kg, estimé), et son centre de gravité reste à **41 mm de l'axe au plus**. Les bords du triangle d'appui sont à 250 mm : il est loin de basculer.

**Stabilité.** `scripts/verification_positions.py` fait le calcul dans **toutes les positions que permettent les butées** : 11 591, de −170,6° à 170,6° en azimut et de −4,5° à 94,5° en élévation,
avec un vent venant de 72 directions, **sans aucun lest**. Il prend deux vents :
* **courant** : une plaque plane en plein air, d'après des mesures publiées (coefficient de 1,2 de face, jusqu'à 1,7 de biais, où le vent pousse plus près du bord d'attaque) ;
* **sévère** : 1,8, avec la force décalée d'un quart du panneau, en largeur, en hauteur ou dans un coin (la norme européenne du vent pour les panneaux de signalisation, NF EN 1991-1-4, § 7.4.3), un vent incliné de 10°, et
  30 % de traînée en plus sur la tête et les jambes.

Le tableau donne chaque fois **la pire de toutes les positions** :

| Pieds à | Sans vent : bascule à | À 5 m/s, coefficient (courant / sévère) | Le même, sol penché de 3° | Vent qui renverse (courant / sévère) | Le même, panneau à plat |
|---|---|---|---|---|---|
| 23 cm (d'origine) | 6,3° de pente | ×2,0 / ×1,6 | ×1,0 / **×0,8** | 25 / 23 km/h | 36 / 30 km/h |
| **50 cm (élargi)** | **17,3°** | **×5,5 / ×4,5** | **×4,6 / ×3,7** | **42 / 38 km/h** | **60 / 48 km/h** |

![Stabilité dans toutes les positions](Partie%20Mati%C3%A8re/Calculs/stabilite_positions.png)

* **Aucune position n'est instable** par le vent de démonstration du cahier des charges, 5 m/s (18 km/h) : ce qui retient vaut au moins 4,5 fois ce qui renverse. À 8 m/s (29 km/h), il reste
  ×1,7. **Ce n'est donc pas juste suffisant** : à 18 km/h, il y a plus de quatre fois la marge.
* **Même si toutes les estimations étaient fausses dans le mauvais sens** (trépied de 0,6 kg, 6 cm plus haut, pieds à 47 cm) sur un sol penché de 3°, il resterait ×2,9 à 5 m/s. Avec les pieds à
  45 cm seulement, ×3,2.
* **Un second calcul, écrit à part sans regarder le premier**, trouve la même chose à 15 % près : ×5,5 et ×3,9 à 5 m/s, bascule à 42 et 36 km/h.
* **Pour encore plus de marge** (conseillé dehors, et cela répond à « embase lestée » dans le cahier des charges) : poser ou attacher **2 kg sur chaque pied**, une grande bouteille d'eau par exemple. Tout au bout des jambes, le poids compte
  double : ×8 au moins à 5 m/s, et il faut 51 km/h pour le renverser.
* Le pire est le panneau vertical, avec un vent qui pousse vers le creux entre deux pieds. Tourner le trépied n'y change rien : le panneau tourne toute la journée.
* **Sur un sol lisse, il peut glisser au lieu de basculer** : vers 38 km/h dans le calcul sévère, avec un frottement de 0,3. Poser les pieds sur un tapis antidérapant.
* **Ne pas s'y appuyer** : pousser le haut du panneau avec 1,4 kg le renverse (0,5 kg avec les pieds d'origine). Et les pieds dépassent : prévoir un mètre libre autour.
* **Aucune collision, sur toute la course** : contrôle du panneau tous les degrés (il garde au moins 3 mm), et de toutes les pièces mobiles dans 39 positions. Le panneau ne descend jamais
  à moins de 123 mm au-dessus de la collerette, et la partie fixe de la tête s'arrête à 88 ; la fourche passe 8 cm au-dessus du trépied, quel que soit l'azimut.
* **Le trépied reste le point faible, avant les moteurs** : au-delà de 8 m/s, c'est pour lui qu'on met le panneau à plat.

### Consignes de vent

Rafales annoncées par Météo-France ; le suivi s'arrête à 8 m/s (§ 9) :

| Rafales | Quoi faire |
|---|---|
| Jusqu'à 29 km/h (8 m/s) | Fonctionnement normal, une fois l'essai du § 9 réussi avec 300 g. À 29 km/h, le moteur d'azimut peut perdre des pas dans 3 ou 4 cas sur 100 (moins de 1 si l'on a gardé les deux plus forts de trois moteurs) : rien ne casse, le programme le voit |
| 29 à **40 km/h** | Panneau à plat, moteurs coupés (coefficient de 1,5 au moins à 40 km/h) |
| Plus de 40 km/h, ou toute vigilance | Rentrer le tracker |

* **Sur un toit** : placer l'ensemble à 2 m au moins du bord (le vent y accélère) et
  l'attacher par une longe à un point fixe, pour que rien ne puisse tomber du bâtiment.
* **Mettre le panneau à plat** dès qu'on laisse le tracker sans surveillance, la nuit et par
  ciel couvert : il ne produit rien, et il tient alors un quart de vent en plus.
* **Colonne** : la garder descendue et bloquée par la molette. Chaque centimètre de hauteur en plus rend l'ensemble plus facile à renverser, et la colonne sortie
  bouge davantage.
* **Avant chaque sortie** : barres à plat, cordelette tendue, bague orange et verrous serrés, 87 cm entre les pieds.
* **La tête balance un peu dans les rafales** : le tout oscille 4 à 7 fois par seconde et penche de 0,3° à 18 km/h dans le calcul sévère. C'est normal, et sans effet sur le suivi.

## 8 bis. Bilan d'énergie sur un an : toit de l'Université de La Réunion

Ce paragraphe compare, **mois par mois**, ce que le panneau produit et ce que l'électronique consomme, pour
le tracker posé sur le toit d'un bâtiment du **campus du Moufia de l'Université de La Réunion** (Saint-Denis,
20,9° S, 55,48° E). Le calcul est dans `scripts/bilan_energie_reunion.py`, qui écrit les graphiques et
`Partie Energie/Bilan sur un an/bilan_mensuel.csv`.

> **Ce sont des estimations, pas des mesures.** Le rayonnement vient des moyennes mensuelles pour
> Saint-Denis publiées par [Weather Spark](https://fr.weatherspark.com/y/105452/Météo-moyenne-à-Saint-Denis-La-Réunion-tout-au-long-de-l'année)
> (réanalyse de modèle météo, pas une mesure sur le toit) : **PVGIS n'était pas joignable depuis l'environnement de calcul, à recouper avec lui**.
> La consommation du Heltec dépend du programme : elle est donnée dans trois modes. Les deux wattmètres A4 et A5
> (§ 6) donneront les vraies valeurs. Si le bâtiment est sur le campus de Saint-Pierre (21,3° S, côte sous le vent,
> plus ensoleillée), les résultats changent peu en forme mais un peu en niveau.

### Hypothèses

| Élément | Valeur retenue |
|---|---|
| Rayonnement horizontal (kWh/m²/jour) | janv. 6,9 · févr. 6,4 · mars 6,0 · avr. 5,2 · mai 4,5 · juin 4,0 · juil. 4,1 · août 4,9 · sept. 6,0 · oct. 6,9 · nov. 7,5 · déc. 7,2 (moyenne 5,8, soit environ 2100 kWh/m² par an) |
| Panneau Velleman SOL10P | 0,61 A sous 1000 W/m², courant proportionnel au rayonnement, tension imposée par la batterie (13 V, régulateur PWM) : **7,9 W** en plein soleil, 7,5 W après les pertes du régulateur et des câbles (95 %) |
| Suivi deux axes | Panneau toujours face au Soleil, avec la **vitesse réelle des moteurs** (0,112 °/s), le seuil de correction de 0,25°, la **course d'azimut de ±168° centrée sur le nord**, et le retour vers l'est la nuit. Comparé à un panneau **fixe incliné de 20°, plein nord** |
| Chaleur du toit | Courant du panneau quasi inchangé avec la température ; à 60 °C la tension du panneau (≈ 15 V) reste au-dessus des 13 V de la batterie : pas de perte notable |
| Consommation | Heltec en trois modes, plus les postes fixes et les moteurs (détail ci-dessous) |

### 1. Ce que consomme le tracker

![Consommation par poste](Partie%20Energie/Bilan%20sur%20un%20an/1_consommation_par_poste.png)

| Poste | Puissance moyenne | Énergie par jour |
|---|---|---|
| **Heltec V4**, éveillé en continu, WiFi et écran allumés (mode 1) | 0,80 W + pertes de l'abaisseur (88 %) | ≈ 22 Wh |
| **Heltec V4**, éveillé, WiFi coupé, écran éteint (mode 2) | 0,30 W | ≈ 8 Wh |
| **Heltec V4**, sommeil léger entre les corrections (mode 3) | 0,12 W | ≈ 3 Wh |
| **ESP32-C3** (pilote des moteurs), éveillé en continu, WiFi coupé (≈ 24 mA sous 5 V) | 0,12 W + pertes de l'abaisseur | ≈ 3,3 Wh |
| Abaisseur U1 (courant propre), régulateur A6 (< 6 mA), capteur Hall (4,5 mA), wattmètres, ADS1115 | 0,17 W | ≈ 4 Wh |
| **Moteurs** (2 × 28BYJ-48 de 12 V, un seul à la fois) : suivi du Soleil, panneau garé à plat, retour vers l'est | 1,35 W pendant 1 h 30 à 2 h 35 par jour | ≈ 2,6 Wh (5500 à 9300 s de marche par jour) |
| **Total** | | **≈ 13 Wh** (mode 3) · **≈ 18 Wh** (mode 2) · **≈ 32 Wh** (mode 1) |

Le Heltec est de loin le plus gros consommateur, devant l'ESP32-C3 : **ce sont leur mode de fonctionnement et leur
programme qui décident du bilan, pas les moteurs**. Le programme écrit pour lui est en **mode 3** : WiFi et écran éteints, sommeil léger entre deux corrections
(il dort 80 % de la journée en simulation, § 6). Le C3 pourrait dormir entre deux mouvements (sommeil léger,
réveil par la liaison série) : 1 Wh par jour de moins environ, à étudier une fois le programme au point. Les moteurs tournent **4 % du temps pour suivre le Soleil**
(1 h par jour en moyenne), et 8 % en comptant le panneau garé à plat le soir et le retour vers l'est. Cela ne fait que 2,6 Wh par jour.

### 2. Ce que produit le panneau, sur l'année

![Production et consommation](Partie%20Energie/Bilan%20sur%20un%20an/2_production_et_consommation.png)

* **Meilleure production : novembre (≈ 70 Wh/jour)**, puis décembre (65), octobre (64), janvier (61).
* **Plus faible : juin et juillet (≈ 43 Wh/jour)**, l'hiver austral (soleil plus bas, jours de 11 heures,
  plus de nuages sur la côte nord).
* **Sur l'année : ≈ 20 kWh** pour le suiveur, contre ≈ 16 kWh pour un panneau fixe : le suivi apporte
  **+24 % en moyenne**, de +19 % (avril) à **+35 % (novembre)**.
* C'est plus que les « 30 Wh par jour de beau temps » avancés au § 6 : ce chiffre supposait 4 heures de
  plein soleil, alors que La Réunion donne l'équivalent de **5,5 à 9 heures** par jour sur le plan suiveur.

![Journées types](Partie%20Energie/Bilan%20sur%20un%20an/4_journees_types.png)

### 3. Rapport production / consommation

![Rapport production / consommation](Partie%20Energie/Bilan%20sur%20un%20an/3_rapport_production_consommation.png)

| | Mode 1 (Heltec toujours éveillé) | Mode 2 (WiFi coupé, écran éteint) | Mode 3 (sommeil léger) |
|---|---|---|---|
| Consommation par an | 11,6 kWh | 6,6 kWh | 4,8 kWh |
| **Meilleur mois : novembre** | ×2,2 | ×3,8 | ×5,2 |
| **Pire mois : juillet** | ×1,4 | ×2,4 | ×3,4 |
| Rapport sur l'année | ×1,7 | ×3,0 | ×4,2 |

* **Le système produit plus qu'il ne consomme tous les mois**, même avec le Heltec éveillé en continu
  (×1,4 au pire). Le meilleur rapport est en **novembre**, le moins bon en **juillet**.
* Le surplus n'est pas perdu physiquement : quand la batterie est pleine, le régulateur coupe simplement le
  panneau. Il ne sert à rien de produire plus que ce que la batterie accepte.

### 4. Et par mauvais temps ?

![Autonomie](Partie%20Energie/Bilan%20sur%20un%20an/5_autonomie.png)

* **Sans aucun soleil**, les 30 Wh utiles de la batterie (la moitié de 60 Wh, pour ne pas l'abîmer) tiennent
  **0,9 jour** (mode 1), **1,7 jour** (mode 2) ou **2,3 jours** (mode 3).
* **Avec un panneau réduit à 15 % de sa moyenne** (ciel très couvert), la durée tenable dépend du mode :
  de 1,2 à 1,4 jour en mode 1, de 2,7 à 3,8 jours en mode 2 et de **4,8 à 10 jours** en mode 3 (le plus long en novembre, le plus court en juillet).
* C'est **la saison des pluies et des cyclones (janvier à mars)** qui compte : beaucoup de rayonnement en
  moyenne, mais des séries de jours couverts. **Le vrai danger n'est pas l'énergie, c'est le vent** : en cas
  d'alerte cyclonique, il faut rentrer le tracker : le trépied bascule entre 38 et 42 km/h (§ 8), bien en dessous des rafales d'un cyclone.

### 5. Le suivi deux axes vaut-il le coup ici ?

![Gain du suivi et écart de pointage](Partie%20Energie/Bilan%20sur%20un%20an/6_gain_du_suivi_et_ecart.png)

* Le suivi rapporte **≈ 4 kWh par an** de plus qu'un panneau fixe. Ce qui est propre au suivi consomme
  **≈ 2,4 kWh par an** : 1,2 pour l'ESP32-C3, 0,93 pour les moteurs, 0,26 pour le capteur Hall. Le **gain net est d'environ
  1,5 kWh par an** (+10 %), à condition que le Heltec soit nécessaire de toute façon (c'est lui qui envoie la
  télémétrie et qui consomme le plus). Faire dormir le C3 entre deux corrections gagnerait encore presque 1 kWh.
* **Le Soleil passe presque au zénith** : sa déclinaison atteint −23,4° au solstice de décembre alors que la
  latitude est de −20,9°. Il passe à **2,5° du zénith** le 21 décembre, et **tout près (0,2°) le 26 novembre et
  le 16 janvier**. Du 26 novembre au 16 janvier, il passe à midi **au sud**, du côté que l'azimut n'atteint pas
  (24° autour du sud, à cause des butées) : le panneau change alors de côté **par le nord**, en 40 minutes.
  L'écart de pointage monte à 11° et dépasse 0,5° pendant 42 minutes : **0,1 % de la production de ces journées**, et 0,01 % sur
  l'année. Tourner la zone interdite vers l'est ou vers l'ouest coûterait cent fois plus : d'où la consigne « aimant au sud » (§ 5).
  **On garde ce comportement pour la V1** ; la V2 devra viser aussi le sud (§ 12).

### 6. Ce qu'il faut retenir pour la soutenance
1. **Meilleure production : octobre à janvier, pic en novembre (≈ 70 Wh/jour).** Plus faible : juin et juillet (≈ 43).
2. **Meilleur rapport production / consommation : novembre** (×2,2 à ×5,2 selon le programme du Heltec) ; le moins bon :
   juillet (×1,4 à ×3,4). Il reste supérieur à 1 toute l'année.
3. **La consommation est dominée par le Heltec et l'ESP32-C3**, pas par les moteurs : c'est la première chose à optimiser
   (WiFi coupé, écran éteint, sommeil léger).
4. **Les chiffres sont à confirmer** avec PVGIS pour le rayonnement et avec A4 et A5 pour la consommation réelle.

## 9. Couples, marges et tenue de la version PETG

**En bref.**
* **Les deux moteurs ont ce qu'il faut** : à 5 m/s, le vent du cahier des charges, l'élévation n'utilise qu'un sixième de son couple et l'azimut, qui fait tourner la boîte
  de l'électronique, un gros quart. À l'azimut, le plus juste des deux, il en reste **3,3 fois** en cas courant, et **1,4 fois** dans le cas le plus défavorable sur 100. (La vis sans fin imprimée frotte un
  peu plus qu'une vis en acier : elle coûte 15 % de marge.)
* **Simulés en mouvement, ils font bien tourner la tête** : 10 000 têtes toutes différentes par axe, 18 km/h de vent toujours contre, **aucune n'est restée bloquée**.
  Le vrai danger est un montage trop serré. Un **test à la ficelle** l'attrape avant même de monter le moteur (§ 5).
* **Un moteur bloqué, qui force à fond, ne casse aucune pièce imprimée** : la plus chargée, une dent, travaille au tiers de ce que tient le PETG.
* **Moitié moins de vis, et la tête n'est ni moins solide ni moins rigide** : comparaison plus bas.
* **Un moteur mort ne fait rien tomber** : le panneau reste où il est.
* Quatre conditions : **graisser** les vis sans fin, poser le trépied **de niveau** (3° au plus), **essayer chaque moteur au banc** (§ 4 bis), et **garder un petit jeu** dans les
  dentures.
* **Tout cela est calculé.** Aucun chiffre ci-dessous n'a été mesuré sur une vraie tête.

### Ce qui est réel, et ce qui est supposé

| Donnée | D'où elle vient | Fiabilité |
|---|---|---|
| Couple garanti du moteur (34,3 mN·m à 12 V et 120 Hz), 200 Ω par bobine, réducteur 63,68 : 1, auto-maintien | Fiche technique du 28BYJ-48 de 12 V | **Réel**, mais les exemplaires varient : à tester (essai 1) |
| Masse et cotes du panneau (1,16 kg, 356 × 253 × 30 mm) | Panneau pesé, fiche du Velleman SOL10P | **Réel** |
| Cotes des roulements et des vis | Normes et catalogues | **Réel** |
| Haut du trépied : manchon, collerette, corps, molette, manivelle (§ 8) | Sept photos prises avec un réglet | **Réel**, à 0,3 mm près pour le manchon, 2 mm pour le reste : à confirmer au pied à coulisse |
| Masses, centre de gravité, encombrement, interférences | Volumes de la CAO | **Exact pour la CAO** ; une pièce imprimée s'en écarte de 0,1 à 0,2 mm |
| Temps d'impression, matière | Trancheur PrusaSlicer | **Réel** pour une imprimante courante |
| Résistance du PETG (45 MPa en traction, 16 entre couches) | Fiches de fabricants, éprouvettes imprimées | **Réel**, mais dépend du filament et de l'imprimante |
| Frottement du PETG sur le PETG, graissé (0,12 à 0,40 ; le plus probable 0,22) | Essais publiés sur des matières proches : [1](https://link.springer.com/article/10.1007/s11665-026-15290-z), [2](https://www.researchgate.net/publication/383193010), [3](https://doi.org/10.3390/polym15214275) | **Supposé**, avec une large fourchette : c'est ce que mesure le banc d'essai |
| Usure de la vis sans fin imprimée | [Essais publiés sur du PETG imprimé](https://researcher.manipal.edu/en/publications/investigation-of-tribological-behavior-of-fused-deposition-modell/), à sec et mouillé | **Supposé** : ce n'est pas cette vis, ni cette graisse |
| Couple du vent (0,38 et 0,65 N·m à 10 m/s, boîte comprise) | Calcul, pas de soufflerie | **Supposé** |
| Boîte de l'électronique : dehors, 220 × 170 × 90 mm ; corps et entrées ; dedans | Étiquette ; photos au réglet, à 2 mm près ; **pas vu** | **Réel** dehors, **supposé** dedans |
| Masse de la boîte garnie (2,8 kg) | Batterie : sa fiche (1,9 kg) ; le reste, estimé | **Supposé** : à peser |
| Bas du trépied : tubes, verrous, barres, moyeu | Photos du trépied ouvert, à 5 mm près | **Réel**, sauf l'épaisseur des tubes (1 mm) et l'intérieur du U, estimés : à mesurer |
| Ouverture des articulations du haut jusqu'à 44° | Pas visible sur les photos | **Supposé** : à essayer sur une seule barre (§ 8) |
| Hauteur et masse du trépied, frottement de la base sur le manchon (0,2 ; 0,4 avec du papier de verre) | Estimation | **Supposé** : à mesurer, et essai 8 |
| Moteur en mouvement : courants, rebonds du rotor, jeu du réducteur | Réglé sur la fiche et sur deux essais publiés (« La simulation », plus bas) | **Supposé** : ce ne sont pas nos moteurs |
| Couple d'un moteur bloqué (59 mN·m, 95 au pire) | Une mesure publiée, puis une majoration ; la simulation donne 54, et 81 dans 1 cas sur 100. Le même essai donne 80 avec deux bobines alimentées, comme dans notre programme | **Supposé**, pris fort exprès |
| Défauts d'impression des dents (±0,05 mm), raideur du remplissage | Valeurs courantes | **Supposé** |

Le calcul tire au hasard 200 000 combinaisons de toutes ces incertitudes à la fois : batterie de 11,5 à 13,8 V, moteur de 25 à 45 mN·m, bobine
chaude, graisse bonne ou médiocre, câbles raides, centre de gravité décalé de quelques millimètres, trépied penché jusqu'à 3°, vent plus ou
moins fort que prévu. « Cas courant » est le milieu du lot, « 1 sur 100 » le cas le plus défavorable sur cent.

### L'effort demandé aux moteurs

![Effort demandé au moteur, première et nouvelle tête](Partie%20Mati%C3%A8re/Calculs/effort.png)

| Part du couple garanti par la fiche : cas courant (1 sur 100) | Sans vent | **5 m/s** | 8 m/s | 10 m/s |
|---|---|---|---|---|
| Élévation, première tête | 21 % (37 %) | 34 % (55 %) | 54 % (86 %) | 72 % (116 %) |
| **Élévation, cette tête** | **9 % (16 %)** | **17 % (26 %)** | **28 % (43 %)** | **38 % (60 %)** |
| Azimut, première tête | 13 % (24 %) | 25 % (42 %) | 43 % (73 %) | 60 % (103 %) |
| **Azimut, cette tête et sa boîte** | **17 % (30 %)** | **27 % (44 %)** | **43 % (69 %)** | **57 % (93 %)** |

(Même frottement supposé pour les deux têtes, qui ont toutes deux des vis imprimées.)

**À l'élévation, le moteur force deux fois moins ; à l'azimut, autant qu'avant, mais il porte maintenant la boîte de l'électronique** : ses 2,8 kg sont à 9 cm derrière
l'axe, il doit les remonter dès que le trépied penche. Moins un moteur force, moins son réducteur en plastique s'use, et moins il risque de perdre des pas.

### Les marges

| Vent au niveau du panneau, rafales comprises | Élévation : cas courant | 1 sur 100 | décroche | Azimut : cas courant | 1 sur 100 | décroche |
|---|---|---|---|---|---|---|
| **Aucun** | **×18** | ×6,2 | 0 % | **×6,0** | ×2,3 | 0 % |
| **5 m/s** (cahier des charges) | **×6,4** | ×2,7 | 0 % | **×3,3** | ×1,4 | 0,1 % |
| 8 m/s | ×3,2 | ×1,4 | 0,1 % | ×1,9 | ×0,8 | 3 % |
| 10 m/s | ×2,2 | ×1,0 | 1,3 % | ×1,4 | ×0,6 | **17 %** |
| *Sans graisse, 5 m/s* | ×2,5 | ×1,1 | 0,5 % | ×1,3 | ×0,6 | **24 %** |
| *Sans graisse, 8 m/s* | ×1,2 | ×0,6 | **25 %** | ×0,8 | ×0,3 | **81 %** |

(×6,4 : le moteur peut donner 6,4 fois le couple nécessaire. Sous ×1, il décroche. Détail : `Partie Matière/Calculs/marges.csv`.)

![Couple nécessaire et disponible selon le vent](Partie%20Mati%C3%A8re/Calculs/vent.png)

* **Suivi jusqu'à 8 m/s (29 km/h).** Au-delà, garer le panneau à plat : ce n'est plus le moteur qui limite, c'est le trépied (§ 8).
* **Équilibré** : le centre de gravité de ce qui bascule est sur l'axe. Même décalé de 3 mm par l'impression, il ne demanderait que 0,04 N·m, pour
  0,95 disponibles.
* **Fluide** : au moins trois dents portent ensemble, et le jeu est le même partout (0,30 mm, soit 0,27° au panneau ; 0,65° avec le jeu en long de la vis). Il reste du jeu même si
  toutes les erreurs s'ajoutent : entraxe 0,1 mm trop court, dents 0,1 mm trop épaisses, roue décalée de 1,5 mm, vis de travers de 0,5°.
* **Démarrage** : l'inertie du panneau, vue à travers la vis sans fin et le réducteur, est négligeable. Le moteur démarre directement à sa vitesse, sans rampe.

### La simulation : le moteur fait-il vraiment tourner la tête ?

Les marges ci-dessus comparent des couples. Reste la vraie crainte : **le moteur force, il bourdonne, et rien ne bouge.** Sans moteurs pour essayer, la tête a été
simulée **en mouvement** (`scripts/simulation_moteurs.py`), point par point, toutes les 50 µs : le vrai programme de l'ESP32-C3, le courant dans les bobines, le rotor qui
rebondit à chaque pas, le jeu du réducteur, les dents qui frottent (plus fort au départ qu'en route), l'inertie de la tête, les rafales. Chaque tête simulée est
différente : moteur plus ou moins fort, batterie plus ou moins chargée, graisse plus ou moins bonne, trépied plus ou moins penché. Le vent, le dévers et les câbles
poussent **toujours contre** le moteur.

**Résultat : oui, les deux moteurs font tourner la tête.**

| Une correction de 0,5° ; 10 000 têtes par case | Sans vent | **18 km/h** (5 m/s, cahier des charges) | 29 km/h (8 m/s) | 36 km/h (10 m/s) |
|---|---|---|---|---|
| **Azimut : ne bougent pas** | 0 | **0** | 3 | 60 |
| Azimut : perdent des pas | 0 | 8 | 348 | 1746 |
| **Élévation : ne bougent pas** | 0 | **0** | 0 | 0 |
| Élévation : perdent des pas | 0 | 0 | 23 | 284 |

Perdre des pas, ce n'est pas bloquer : la tête tourne un peu moins que demandé (0,3° au pire à 18 km/h, 0,4° à 29), et le programme retrouve ses origines le soir. Sur
80 journées entières, 27 640 mouvements avec 18 km/h de vent toujours contre : **une seule tête a perdu des pas**, 24 demi-pas, soit 0,02°.

![Marge de chaque tête simulée, et effet du jeu des dents](Partie%20Mati%C3%A8re/Calculs/simulation.png)

La simulation retrouve, par un autre chemin, les marges du calcul : ×3,5 en azimut (au lieu de ×3,3) et ×7,0 en élévation (au lieu de ×6,4), à 18 km/h.

**Ce qui peut vraiment bloquer la tête** (azimut, 18 km/h, une seule chose change à la fois) :

| Ce qui ne va pas | Ne bougent pas | Perdent des pas |
|---|---|---|
| **Dents montées trop près** : 0,06 mm de trop · 0,1 mm de trop | **37 %** · **75 %** | 12 % · 8 % |
| **Vis sans fin pincée dans ses roulements** : 15 mN·m rien que pour la tourner · 30 mN·m | 5 % · **48 %** | 9 % · 23 % |
| Câble qui tire, branche : 0,4 N·m de plus à la roue · 0,8 N·m | 0,5 % · **14 %** | 4 % · 21 % |
| Moteurs à 60 % de leur force | **8 %** | 32 % |
| Aucune graisse | 1 % | 13 % |
| Batterie à 11 V · à 10 V | 0,2 % · 0,3 % | 1 % · 5 % |
| Trépied penché jusqu'à 10° | 0 | 1 % |

**Ce n'est donc pas la force du moteur qu'il faut craindre, c'est un montage trop serré.** Le test à la ficelle (§ 5) l'attrape, sans moteur : sur 10 000 têtes montées
n'importe comment, 3757 le réussissent, et **aucune de celles-là n'est restée bloquée**. Parmi les autres, 42 % l'étaient.

**Il faut aussi régler le jeu des dents au bon endroit.** Le test à la ficelle se fait à l'ombre, à quelques endroits de la course. Or une roue imprimée n'est jamais parfaitement ronde, et au soleil elle gonfle de 0,1 mm
de plus que son support. Réglées à un seul endroit, 4 têtes sur 100 finiraient par se bloquer, avec des défauts d'impression pris grands exprès. Réglées **au plus serré de six endroits, avec deux feuilles de papier** (§ 5) :
aucune (`scripts/verification_jeu.py`).

![Jeu des dents qui reste au soleil, selon le réglage](Partie%20Mati%C3%A8re/Calculs/jeu.png)

**La simulation a aussi corrigé le programme.** Avec le demi-pas régulier de la fiche, trois fois plus de têtes perdent des pas à 29 km/h, et 5 sur 2000 restent bloquées. D'où
la nouvelle commande des bobines (§ 6). Et si l'on achète **trois moteurs pour monter les deux plus forts**, 6 têtes sur 1000 perdent des pas en azimut à 29 km/h, au lieu de 35.

**Le moteur simulé ressemble-t-il aux vrais ?** Il est réglé sur des essais publiés :

| Essai | Vrai moteur | Moteur simulé |
|---|---|---|
| 5 V, demi-pas, 100 par seconde : poids levé au bout d'un bras de 1 cm | 300 g ([essai publié](http://www.jangeox.be/2013/10/stepper-motor-28byj-48_25.html)) | 301 g |
| 5 V, pas entiers, 333 par seconde : le même | 380 g (même essai) | 342 g |
| 5 V, pas entiers, 500 par seconde | décroche (même essai) | décroche |
| 5 V, à vide : vitesse maximale au démarrage | 800 demi-pas par seconde (même essai) | 800 |
| 12 V, 120 demi-pas par seconde : couple | 350 gf·cm au moins ([fiche technique](https://www.aksotronik.com.pl/media/products_files/009433.pdf)) | 323 |
| Moteur coupé : couple pour tourner l'arbre | 630 à 650 gf·cm ([forum Arduino](https://forum.arduino.cc/t/28byj-48-5v-stepper-100-rpm/575338)) | 494 |

Quand il s'en écarte, c'est en tirant **moins fort** que les vrais : la simulation est prudente.

**Ce qu'elle ne remplace pas.** Rien n'est mesuré sur cette tête. Le frottement du PETG graissé, la raideur des dents et les défauts d'impression sont supposés, avec de larges
fourchettes. En doublant celles du moteur, 5 têtes sur 1000 perdent des pas à 18 km/h, et aucune ne bloque.

**D'où le banc d'essai (§ 4 bis).** Voici, par le calcul, la part des têtes dont l'azimut tourne à 18 km/h de vent, selon ce que le moteur a levé au banc :

| | Sans essai | Il a levé 0,75 kg | **Il a levé 1 kg** |
|---|---|---|---|
| Avec les fourchettes de ce paragraphe | 99,8 % | 99,95 % | **plus de 99,99 %** |
| En supposant qu'on ne connaît presque rien du moteur ni du frottement | 90 % | 99,7 % | **99,99 %** |

Une demi-heure de banc d'essai vaut donc mieux que tous ces calculs : elle remplace deux suppositions par une mesure.

### Et si un moteur force, ou lâche ?

**Aucune panne de moteur ne peut casser la tête ni faire tomber le panneau.** Voici pourquoi, cas par cas :

| Ce qui arrive | Ce qui se passe | Ce qui protège |
|---|---|---|
| Une branche, une main, un câble bloque le panneau | Le moteur **cale** : il bourdonne et perd des pas. Il ne chauffe pas plus et ne consomme pas plus (60 mA par bobine, tourné ou bloqué : c'est la résistance de 200 Ω qui fixe le courant) | Les pièces tiennent tout ce qu'un moteur bloqué peut donner (tableau suivant) |
| Un moteur tourne longtemps (27 minutes pour le retour du soir) | Il chauffe : au bobinage, 45 °C environ de plus que l'air (estimation d'après les fiches), moins sur le boîtier | Le retour se fait le soir, à la fraîche. Le jour, les moteurs sont coupés plus de 90 % du temps. Au premier retour, le toucher : on doit pouvoir y laisser le doigt |
| Le programme se trompe et demande d'aller trop loin | L'ordre est **refusé** (« LIMIT »), rien ne bouge | La course de chaque axe est écrite dans l'ESP32-C3 (§ 6) |
| La position est fausse après une coupure | Le panneau arrive sur une **butée** et le moteur cale contre elle | Butées dans les pièces imprimées, calculées pour |
| Le Heltec plante en plein mouvement | Tout s'arrête en 2 secondes, bobines coupées | Sécurité « silence » du C3, et son chien de garde |
| Un moteur est mort, un fil est coupé, il n'y a plus de courant | Le panneau **reste où il est** | Le filet est peu incliné (6,4°) : la roue ne peut pas faire tourner la vis dès que le frottement dépasse 0,10. En plus, le moteur coupé retient l'arbre |
| Le vent pousse très fort (20 m/s), moteurs coupés | Rien ne bouge | La roue d'élévation pousse 1,6 N·m, celle d'azimut 2,8 (la boîte prend aussi le vent). Même sans aucun frottement, les moteurs n'en recevraient que 12 et 21 mN·m, et ils en retiennent au moins 34 |
| Quelqu'un appuie sur le bord du panneau | Les dents encaissent jusqu'à environ 3 kg au bord | Ne pas le faire : on tourne le panneau par le moteur, ou par la molette une fois le moteur enlevé |
| Un moteur reste bloqué **des heures** | Un blocage de quelques minutes ne lui fait rien. Au-delà d'une heure, ses petites dents (dans son réducteur) peuvent s'user ou casser : aucune fiche ne le garantit | Pendant le suivi, le programme s'arrête en 4 minutes. Seule la première recherche des origines peut forcer longtemps : **rester à côté** (§ 6) |
| Le réducteur d'un moteur s'use ou casse | Le moteur tourne sans rien entraîner, le panneau reste bloqué | Moteur à 3 €, tenu par 2 vis : **en garder un de rechange** |

**Moteur bloqué : ce que chaque pièce encaisse.** Calcul par éléments finis (`scripts/verification_casse.py`), pour un moteur courant, puis pour le
plus fort qu'on puisse imaginer (45 mN·m au lieu de 34, batterie à 14,4 V, les deux bobines alimentées, graisse parfaite) :

![Contrainte dans chaque pièce, moteur bloqué](Partie%20Mati%C3%A8re/Calculs/casse.png)

| Moteur bloqué | Couple à la roue | Dent la plus chargée | Vis sans fin, avec sa tige | Autre pièce la plus chargée |
|---|---|---|---|---|
| Courant | 2,4 N·m | 15 MPa (**×3**) | 10 MPa (**×1,7**) | 6 MPa, palier (×7) |
| Le plus fort | 5,7 N·m | 26 MPa (**×1,7**) | 11 MPa (**×1,5**) | 14 MPa, palier (×3) |

Limites du PETG imprimé : 45 MPa dans les couches, et 16 entre elles ; c'est celle-là qui compte pour la vis sans fin, imprimée debout. Avec ses deux bobines alimentées, un moteur courant peut aller jusqu'à 3,3 N·m : c'est entre les deux lignes.

* En travers des couches, le point faible du PETG imprimé, le maximum est de 11 MPa, dans la vis sans fin, pour 16 admis ; partout ailleurs, de 7.
* **La vis sans fin imprimée** travaille à 10 MPa, et à 11 dans le cas extrême, pour 16 admis en travers des couches ; elle plie de 0,5 mm, pour des dents en prise sur 1,6. Calculé prudemment : ses deux bouts pivotent librement dans leurs
  roulements, et la tige, une tige filetée M4 (la plus fine et la moins raide), ne la soutient qu'une fois son jeu rattrapé. Avec un rond lisse de 4 mm, c'est encore mieux : 9 MPa et 0,36 mm en acier, 10 MPa et 0,47 mm en aluminium. Une barre de 3,8 mm seulement passe encore (12 MPa), une de 3,7 est à la limite. **Sans la tige, elle monterait à 29 MPa et casserait.** Un premier calcul, trop optimiste, disait le contraire : il
  empêchait un des bouts de pivoter.
* **Le filet de la molette** tient même serré par une main très forte (1 N·m) : 13 MPa entre les couches, pour 16. Serré normalement, il travaille à 5 MPa, et il faut encore six fois l'effort de l'essai à la ficelle pour le dévisser.
* **Le berceau, rempli à 40 %, suffit** : 5 MPa, et 11 dans le cas extrême. Les pièces remplies à 40 % sont calculées comme elles sont imprimées : une paroi pleine de 1,8 mm et un cœur cinq fois plus souple.
* **Même le pire cas tient** : le moteur le plus fort, contre des dents si mal imprimées qu'une seule porte presque tout l'effort, une combinaison sur cent, donne 37 MPa.
* **Le poids et le vent du cahier des charges** (5 m/s) : la pièce la plus chargée, le moyeu, travaille 10 fois en dessous de sa limite, et l'axe bouge de 0,8 mm (`scripts/dossier_l3/poids_et_vent.py`).
* **La boîte de l'électronique** : sous son poids, les consoles travaillent à 1,4 MPa. Avec 10 kg posés dessus, à 8,9 (limite 45), et le moyeu à 7,3 en travers des couches (limite 16).
* **Le vent** : à 20 m/s (72 km/h), panneau vertical, l'axe bouge de 4 mm et rien ne dépasse 10 MPa, dents comprises. Le trépied, lui, aurait basculé bien avant (§ 8).
* **Un choc** : 5 kg poussés sur le haut d'un bras le font plier de 7 mm, à 14 MPa (limite 45). La première tête pliait de 35 mm.

### Moins de vis : aussi solide, aussi rigide ?

**Oui, par le calcul.** La version précédente de cette tête avait 95 vis et des vis sans fin en acier. Même modèle, mêmes efforts, pour les deux :

| | 95 vis | **50 vis** |
|---|---|---|
| 5 kg poussés sur le haut d'un bras : il plie de | 7,0 mm | **7,1 mm** |
| Le centre de la tête seul, en laissant les pièces glisser et s'écarter, serrage à moitié perdu | 5,3 mm | **3,9 mm** |
| Vent de 72 km/h : l'axe bouge de | 4,0 mm | **3,5 mm** |
| 10 kg posés sur la boîte : le haut de la boîte bouge de | 8,7 mm | **2,1 mm** |
| La pièce la plus chargée entre ses couches (limite 16 MPa) | 11,7 MPa | **7,3 MPa** |
| Moteur courant bloqué, la dent la plus chargée (limite 45 MPa) | 19 MPa | **15 MPa** |

* **Ce n'est pas le nombre de vis qui fait la rigidité, c'est ce qu'elles serrent.** Une première version allégée pliait presque deux fois plus : elle a été rejetée. Celle-ci a une éclisse plus épaisse, un moyeu plein, et des
  **crêtes en V** qui empêchent les pièces de glisser même si le plastique se tasse.
* **Chaque groupe de vis de la tête** tient au moins 2,8 fois l'effort le plus dur qu'il puisse recevoir (§ 5, « Visserie en bref ») ; le serrage sur le trépied, 2,3 fois le vent du cahier des charges.
* Scripts : `verification_casse.py` (pièces collées), `verification_joint.py` (pièces qui glissent) et `verification_visserie.py` (vis par vis).

### À valider avant de laisser la tête seule dehors

1. **Chaque moteur, avant tout montage.** Le tenir au bord d'une table, arbre horizontal, la **molette** (gorge Ø20) enfilée sur l'arbre par sa face extérieure, où est le trou à deux méplats. Enrouler une ficelle dans la gorge et
   y pendre **250 g, une plaquette de beurre** : sous 12 V, la commande `M`, ou le programme du banc d'essai, doit la monter sans à-coup ; 350 g pour un bon exemplaire.
   Mesurer **130 à 260 Ω** entre le fil rouge et chaque autre fil (§ 4 bis), et compter les demi-pas d'un tour : **environ 4076**. Un moteur qui n'y arrive pas : le changer.
2. **La vis sans fin sur l'éprouvette** (§ 4), avant d'imprimer la couronne et le secteur. Puis **le banc d'essai** (§ 4 bis) : le moteur, la vis et le secteur lèvent une bouteille d'eau, avant d'imprimer le reste.
   **En essayer trois, et monter les deux plus forts, le meilleur en azimut.**
3. **L'électronique sur l'établi**, sans la tête : les deux cartes programmées, les deux moteurs posés sur la table, S2 et le capteur Hall à la main. Commande `M` (sens et
   courant des moteurs), puis `O` : basculer S2 et passer l'aimant à la main. Vérifier l'écran, une trame LoRa reçue, et `L` devant une lampe (§ 6).
4. **Les deux tests à la ficelle**, sans moteur (§ 5) : l'azimut, puis l'élévation. Ensuite toute la course au moteur, la main sur l'interrupteur, sans point dur.
5. **La tête montée, sur la batterie** : panneau à plat (90°), une masse accrochée au cadre à **100 mm de l'axe, du côté du capteur** ; le moteur
   ramène le panneau de 90° à 75°, donc il la soulève. Un trait de crayon sur la roue montre s'il a perdu des pas.

   | Masse à 100 mm | 50 g | **150 g** | **300 g** | 440 g |
   |---|---|---|---|---|
   | Même effort que | sans vent | **5 m/s (18 km/h)** | **8 m/s (29 km/h)** | 10 m/s |

6. **Moteurs coupés**, 500 g accrochés au même endroit : le panneau ne doit pas bouger en 10 minutes.
7. **Le blocage** : retenir le panneau avec un peson pendant que le moteur pousse. Il doit caler sans rien abîmer. C'est l'essai qui confirme, en
   vrai, qu'un moteur qui force ne casse rien. Le faire une fois, sur chaque axe.
8. **Le trépied élargi**, tubes sortis : 12 kg posés sur sa colonne pendant une nuit, rien ne doit glisser ni plier (§ 8). Puis **la base**, avec le fond, le mors et leur papier de verre : serrés à 0,5 N·m, **puis laissés deux jours**, ils ne doivent
   pas tourner quand on tire **1,7 kg à 200 mm de l'axe** (3,3 N·m, autant qu'un moteur bloqué). Le manchon non plus ne doit pas tourner dans le trépied. Ni fissure, ni marque. Enfin, tête montée : tirer 1 kg à l'horizontale,
   à hauteur de l'axe d'élévation, vers la boîte. Rien ne doit se décoller.
9. **L'azimut** : de −168° à +168° au moteur, **boîte de l'électronique en place** et tous câbles branchés, sans point
   dur ni pas perdu.
10. **Une journée complète** surveillée, puis resserrer les M5 et les bloquer au silicone (§ 5). Le soir, le programme écrit de combien les origines ont bougé : presque rien (§ 6).

### Ce que change le PETG dans la durée

* **Graisse** : sans elle, les marges tombent de plus de moitié (tableau ci-dessus). En remettre dès que la vis paraît sèche ; dehors, la poussière la
  charge : essuyer et regraisser tous les mois.
* **Usure des vis sans fin** : du plastique frotte sur du plastique. Graissées, elles perdraient environ **0,01 mm par an**, et 0,06 mm à sec, en suivant le Soleil tous les jours avec du vent : c'est peu, pour 0,3 mm de jeu. C'est une
  estimation, d'après des essais publiés sur d'autres pièces. Regarder le filet tous les mois ; une vis usée se réimprime en une heure.
* **Fluage** : sous une charge permanente, le PETG se déforme lentement. Le panneau est équilibré, donc les dents ne portent presque rien au repos. Le serrage des boulons baisse aussi : les calculs n'en comptent que la moitié, et les
  crêtes en V empêchent alors les pièces de glisser.
* **Soleil** : les UV et la chaleur vieillissent le PETG. C'est un démonstrateur, pas une installation permanente.
* **Pluie** : les deux moteurs et les capteurs ne sont **pas étanches**. Rentrer la tête s'il pleut, ou couvrir les moteurs. Près de la mer, le sel rouille l'acier zingué et les roulements : la rentrer aussi le soir, ou prendre des vis inox.

### Conformité au cahier des charges L3 (partie Matière)

| Exigence | État de cette tête |
|---|---|
| Structure ≤ 350 × 350 × 350 mm (panneau hors enveloppe) | ⚠️ La tête : **348 × 202 × 349 mm** mesuré sur la CAO, boîte de l'électronique comprise. Avec le trépied : 889 mm de haut |
| Erreur de pointage ≤ 5° | ⚠️ 0,3° le plus souvent ; jusqu'à 11° autour de midi (29 minutes au plus), du 26 novembre au 16 janvier (§ 8 bis). Accepté pour la V1, à résoudre dans la V2 (§ 12) |
| Chaîne embase → azimut → fourche → élévation → cadre ; axe d'élévation au plus près du centre de gravité | ✅ Centre de gravité à 0,2 mm de l'axe |
| Réduction pour le 28BYJ-48, maintien moteur coupé | ✅ 132 : 1 ; marge ×6,4 en élévation et ×3,3 en azimut à 5 m/s ; le panneau tient moteurs coupés. ⚠️ En azimut, 8 têtes sur 100 auraient moins que le ×2 demandé : le banc d'essai à 1 litre (§ 4 bis) prouve ×2 |
| Élévation 15° à 90°, azimut ≥ 180° | ✅ Élévation de −3° à 92°, azimut ±168° ; **butées mécaniques** dans les pièces et fin de course modélisés |
| Vent de démonstration 5 m/s | ✅ Moteurs : ×1,4 dans le cas le plus faible sur 100. Pièces : coefficient de 10. Trépied élargi, sans lest : coefficient de 4,5 au moins dans toutes les positions ; la base, serrée dessus, tient 2,3 fois ce vent et le poids de la boîte |
| Montage symétrique en élévation | ✅ Le même palier et un 608 de chaque côté |
| Matériau PETG ou ASA ; pas de PLA | ✅ PETG, **y compris toute la structure et les vis sans fin** |
| Pièces FDM ≤ 200 × 200 × 200 mm, parois ≥ 1,6 mm | ✅ La plus grande fait 200 mm. ⚠️ Deux zones plus minces, qui ne portent rien ; le sommet des dents (0,8 mm) et du filet (0,6 mm), eux, portent : calculés au § 9 |
| Démontable : vis, inserts, pas de collage irréversible | ⚠️ Collés : l'aimant (à l'époxy), le capteur Hall, les photodiodes (à la colle chaude, ils se décollent) et, dans la boîte, le régulateur, le support de la plaque et les wattmètres (adhésif double face). Le micro-rupteur tient sur deux pions écrasés au fer : son support se réimprime en une heure |
| Butées et fins de course | ⚠️ Butées des deux côtés sur les deux axes ; **un seul capteur d'origine par axe, et il suffit** : avec une position fausse de 8 à 10°, la tête s'arrête sur la butée sans rien casser (simulé avec le vrai programme) |
| Roulement d'azimut 6202 recommandé | ⚠️ Deux 6806 (30 × 42 × 7), écartés de 32 mm : à justifier (un seul 6202 tiendrait mal le poids de la boîte, décalé de l'axe) |
| Composants du commerce pris dans le kit du FabLab | ⚠️ Les roulements 6800 n'en font peut-être pas partie : à vérifier. La visserie vient de sachets de magasin, et il faut 1 m de tige de 4 mm |
| Embase lestée | ❌ Sans lest : c'est l'écartement des pieds qui stabilise (§ 8). **2 kg posés sur chaque pied y répondraient**, sans rien changer d'autre |
| Étanche à la pluie, régulateur accessible | ⚠️ La boîte est étanche, mais **les deux moteurs sont nus** : rentrer la tête s'il pleut. Le régulateur est derrière la plaque, qui glisse sans outil |
| Panneau non percé, moteurs en 5 V | ⚠️ Six petits trous dans le cadre (pas dans le panneau) ; moteurs en 12 V |
| Interfaces : aimants AS5600, 4 LDR, batterie dans l'embase | ❌ Non faites : micro-rupteur et capteur Hall, photodiodes BPW34, batterie dans une boîte étanche sur la tête, derrière le panneau |
| Livrables : dossier de conception, note de calcul, DFAM, plans ISO 128 / 1101, fiches d'interface, contrôle | ✅ Écrits, dans [`Dossier L3/`](Partie%20Mati%C3%A8re/Dossier%20L3/README.md). Restent les noms, les signatures, les mesures et les essais |
| Livrables : fichiers et simulation SolidWorks, maquette testée | ❌ À faire. L'étude SolidWorks est préparée : données et résultats attendus dans la [note de calcul](Partie%20Mati%C3%A8re/Dossier%20L3/Note_de_calcul.pdf), § 6.2 |

**Les 16 écarts, avec leur raison et ce qu'il faudrait changer en cas de refus**, sont dans le [dossier de conception](Partie%20Mati%C3%A8re/Dossier%20L3/Dossier_de_conception.pdf), § 6 : à montrer à
l'enseignant **avant de commander, d'imprimer et de scier le trépied**, et à faire signer.

## 9 bis. Contrôle général avant d'acheter et d'imprimer

En décembre 2026, avant de rien acheter, **toute la tête a été recontrôlée depuis le début**. Six contrôles séparés (choix du système, vis, frottements, moteurs, stabilité, montage et impression) ont refait leurs propres calculs, sans partir
de ceux de ce document. **Ils ont trouvé un défaut qui aurait vraiment bloqué la tête, et une douzaine de points faibles : tout est corrigé** dans les fichiers 3D, le programme et les consignes.

### Le résultat

| Question | Réponse |
|---|---|
| **Le système rotatif est-il le bon ?** | **Oui, avec ces moteurs-là.** La vis sans fin démultiplie 132 fois, tient le panneau sans courant, n'a qu'un seul engrènement à régler, et c'est le même bloc sur les deux axes. Elle n'est pas parfaite : comparaison plus bas |
| **La tête est-elle solide et rigide ?** | **Oui.** Les vis ne comptent que pour la moitié de leur serrage, et, avec un moteur courant bloqué, aucune pièce ne dépasse 60 % de ce que tient le plastique (§ 9). Même à 20 % du serrage, ce sont les crêtes en V qui tiennent |
| **Chaque vis est-elle utile ? En manque-t-il ?** | **50 vis, toutes utiles.** Il en manquait à deux endroits : une à la ferrure du secteur, une à chaque bout des barres du trépied. Elles sont ajoutées, et elles sont déjà dans les sachets |
| **La tête tournera-t-elle en vrai ?** | **Oui, si les essais sont faits dans l'ordre** : les chances sont plus bas |
| **Tient-elle debout, pieds à 50 cm ?** | **Oui, avec de la marge** : 4,5 fois le vent du cahier des charges dans la pire position. Il faut 38 km/h pour la renverser, et 48 panneau à plat. Mais **1,4 kg poussés en haut du panneau suffisent** : ne pas s'y appuyer |
| **Un blocage peut-il casser un moteur ?** | **Pas un blocage de quelques minutes** : bloqué, il ne consomme pas plus et ne chauffe pas plus. Des heures de blocage, si : d'où la surveillance du programme, et la consigne de rester là la première fois (§ 6) |

### Les chances de réussite

Rien n'est encore imprimé : **ces pourcentages sont calculés ou estimés, pas mesurés.** « Réussir », c'est : les deux axes tournent, boîte en place, avec 18 km/h de vent.

| | Réussite | Échec |
|---|---|---|
| **La force des moteurs seule**, sur une tête bien montée | **99,9 %** avec les fourchettes du § 9 ; 92 % si l'on suppose qu'on ne sait presque rien du moteur ni du frottement | 0,1 à 8 % |
| Tout imprimer, tout monter, allumer, **sans aucun essai** | environ **1 chance sur 2** | 1 sur 2 |
| Faire les essais dans l'ordre : **réussir du premier coup** | environ **87 %** | 13 % : un essai montre ce qui ne va pas |
| Faire les essais, **et corriger une fois** ce qu'ils montrent | environ **95 %** | 5 % |
| **Une tête qui a réussi le banc (1 litre) et la ficelle (125 g)** | **plus de 99 %** (99,3 à 99,7) | moins de 1 % |

**À retenir : ce n'est pas le calcul qui donne les 99 %, ce sont les essais.** Aujourd'hui, personne ne peut les promettre. Ils sont atteints, axe par axe, le jour où le moteur a levé son litre d'eau et où un pot de yaourt fait tourner
la vis. Et si un essai échoue, on l'apprend avec quelques heures d'impression perdues, pas cent.

Les causes d'échec les plus probables, dans l'ordre : dents trop serrées à un endroit de la course ; moteur posé de travers ou en butée au fond de son trou ; vis sans fin tordue ou roulement mal assis ; moteur trop faible, ou graisse oubliée.

### Ce qui a été trouvé, et corrigé

| Ce qui n'allait pas | Ce qui serait arrivé | Correction |
|---|---|---|
| **Secteur d'élévation : une dent pas taillée à chaque bout** | La vis se coinçait vers −2° et 92°, avant les butées : **le moteur calait à chaque recherche d'origine** | Dents taillées jusqu'au bout. L'engrènement est maintenant contrôlé jusqu'aux deux butées |
| Jeu des dents réglé à un seul endroit | Jusqu'à 1 tête sur 10 bloquée un jour de grand soleil | Deux feuilles de papier, à six endroits (§ 5) |
| Vis sans fin : 0,2 mm de jeu en long | Mangé par le retrait du plastique : roulements pincés | 0,4 mm |
| Moyeu : 0,1 mm pour protéger les 6806 | Perdu au tranchage : le boulon central serrait les roulements | 0,4 mm |
| Arbre du moteur : 0,3 mm de marge dans son trou | En butée, il pousse sur la vis sans arrêt | 1 mm, et un contrôle à la main (§ 5) |
| Gorge de 0,6 mm devant chaque 608 | Affaissée à l'impression, elle freinait l'axe d'élévation | 1,4 mm |
| Crochet des consoles, qui porte la boîte | S'imprimait dans le vide | Descend jusqu'au plateau |
| Vis M3 à 0,5 N·m, M5 à 1 N·m | Têtes enfoncées, plastique écrasé sous les écrous | 0,3 et 0,7 N·m |
| Deux vis à la ferrure du secteur, une par bout de barre | Une seule vis perdue, et le panneau ne tient plus que par frottement, ou une jambe s'ouvre | Une vis de plus par joint ; une cordelette entre les pieds |
| Serrage sur le trépied, calculé neuf | Plastique tassé : la base tournait sous un moteur bloqué | Papier de verre et rondelles (§ 8) |
| Programme : fausse alarme « moteur débranché » quand le WiFi s'éteint | Tracker arrêté jusqu'au lendemain | Seuil baissé de 40 à 15 mA, réessayé |
| Boîte : un seul aérateur, batterie calée par de la mousse | Gaz de la batterie enfermés ; 1,9 kg qui bouge | Second aérateur en face, bornes couvertes, sangle (§ 6 bis) |

### Pourquoi une vis sans fin, et pas autre chose ?

| À 18 km/h de vent | Couple à la roue | Marge en azimut | Sans courant, qui tient le panneau ? | Le point faible |
|---|---|---|---|---|
| **Vis sans fin 132 : 1** (cette tête) | 0,95 N·m | **×3,3** | **La vis, et le moteur** | Perd 70 % de sa force en frottement ; se bloque si les dents sont trop serrées |
| Engrenages droits, deux étages, 52 : 1 | 1,24 N·m | ×4,3 | Le moteur seul | Deux jeux à régler, deux fois plus de pièces |
| Courroie, un étage, 12,5 : 1 | 0,32 N·m | ×1,1 | Le moteur seul | Pas assez de force |
| Moteur directement sur l'axe | 0,03 N·m | ×0,1 | Rien | Impossible |

(Les trois dernières lignes sont des estimations.) Des engrenages à deux étages seraient plus forts et 2,5 fois plus rapides, mais seul le petit réducteur du moteur retiendrait le panneau. **C'est le plan B, si le banc d'essai échouait.**

### Dans quel ordre essayer

Du moins cher au plus cher. **Ne pas passer à la ligne suivante tant qu'un essai n'est pas réussi.**

| | Quoi | Ce qu'on risque de perdre |
|---|---|---|
| 1 | **Faire signer les 16 écarts** au cahier des charges (§ 9) | Rien |
| 2 | Mesurer le manchon du trépied, l'intérieur du U, le régulateur. Scier **une seule** barre et ouvrir sa jambe à 44° (§ 8) | Une barre |
| 3 | Mesurer les bobines des trois moteurs : 130 à 260 Ω (§ 4 bis) | Un moteur |
| 4 | Imprimer l'éprouvette, trois vis sans fin et une molette (§ 4) | 6 h |
| 5 | **Le banc d'essai : lever 1 litre** (§ 4 bis) | 16 h |
| 6 | Trépied : 12 kg pendant une nuit. Puis le fond et le mors, serrés dessus pendant deux jours (§ 8 et § 9) | 3 h 30 |
| 7 | Éclisse, potence et moyeu, à emboîter à la main **avant** d'imprimer les deux bras | 15 h |
| 8 | **La ficelle, sur chaque axe**, sans moteur (§ 5) | Rien : on règle |
| 9 | Toute la course au moteur, boîte en place, puis une journée surveillée (§ 9) | Rien |

### Ce qu'il ne faut pas oublier non plus

* **Le calendrier.** 102 heures d'impression, c'est deux à trois semaines de nuits. Les moteurs et les roulements commandés en ligne peuvent mettre plusieurs semaines à arriver : les commander en premier.
* **Le vent le jour de la démonstration.** Il n'y a pas d'anémomètre, et garer le panneau prend 13 minutes. Choisir un lieu abrité, et prévoir une démonstration en salle avec une lampe (commande `L`, § 6).
* **La pluie et le sel** : les moteurs sont nus, les vis en acier zingué. Rentrer la tête le soir.
* **Les pièces de rechange** : un second ESP32-C3 et un second capteur Hall, quelques euros. La troisième vis sans fin et le troisième moteur sont déjà prévus.
* **Les doigts** : la tête repart toute seule quand on remet le courant. Couper S1 avant d'y toucher.

### Ce qui reste supposé

Le frottement du PETG graissé sur lui-même (aucun essai publié trouvé pour ce couple-là), le tassement du plastique, l'ouverture des articulations du trépied à 44°, l'intérieur de la boîte, et ce que tiennent vraiment les petites dents
d'un moteur bloqué longtemps. Chacun de ces points a son essai dans le tableau ci-dessus, sauf le dernier.

## 10. Fichiers de ce dossier et de l'électronique

| Fichier | Contenu |
|---|---|
| `Fichiers 3D (CAO)/a_imprimer/*.stl` (et `.step`) | Les 23 fichiers des 28 pièces à imprimer, déjà orientées ; `_x2` : à imprimer deux fois |
| `Fichiers 3D (CAO)/Eprouvette_Ajustements.stl` | L'éprouvette à imprimer en premier, avec une vis sans fin et une molette (§ 4) |
| `Fichiers 3D (CAO)/Support_Essai.stl` | Le support du **banc d'essai** (§ 4 bis) |
| `Fichiers 3D (CAO)/Tete_Rotative_Fourche.step` | L'assemblage de la tête, avec les roulements, les moteurs, la boîte de l'électronique et toute la visserie |
| `Fichiers 3D (CAO)/Demo_Trepied.step` | La tête sur le trépied du groupe élargi, avec le panneau et le capteur solaire (§ 8) |
| `scripts/generate_fourche.py` | **Génère tout ce qui précède** et fait les contrôles : interférences, garde, engrènement, butées, montage, masses, stabilité |
| `scripts/generate_boite.py` | La boîte de l'électronique : cotes, contenu, perçages. Contrôle que tout tient dedans, et dessine le plan de perçage (§ 6 bis) |
| `scripts/generate_trepied.py` | Le trépied du groupe, relevé sur photos, et ses barres rallongées ; ses cotes à mesurer sont en haut du fichier (§ 8) |
| `scripts/verification_moteurs.py` | **Les moteurs portent-ils la tête, et avec quel effort ?** Marges, comparaison avec la première tête, jeu des dentures (§ 9) |
| `scripts/simulation_moteurs.py` et `scripts/simulation_moteurs/` | **Les moteurs font-ils vraiment tourner la tête ?** Le vrai programme de l'ESP32-C3, le moteur, la vis sans fin et la tête simulés en mouvement ; des milliers de têtes toutes différentes ; ce qui peut bloquer (§ 9) |
| `scripts/verification_casse.py` | **Qu'est-ce qui casse si un moteur force ?** Éléments finis sur les dents, les pièces, la structure, la boîte et ses consoles (§ 9) |
| `scripts/verification_joint.py` | **Avec deux fois moins de vis, est-ce aussi rigide ?** Éléments finis sur le centre de la tête, où les pièces peuvent glisser et s'écarter (§ 9) |
| `scripts/verification_visserie.py` | **Chaque vis fait-elle un travail utile, et suffit-elle ?** Vis par vis : l'effort le plus dur, et ce qui céderait en premier (§ 5) |
| `scripts/verification_jeu.py` | **Combien de jeu laisser entre les dents ?** Trois réglages comparés, pièces imprimées avec leurs défauts, au soleil (§ 9) |
| `scripts/verification_base.py` | **La base serrée sur le trépied** : contraintes, glissement, basculement de la tête (§ 8) |
| `scripts/verification_positions.py` | **Le tracker tient-il debout dans toutes les positions ?** 11 591 positions, vent de tous les côtés, sol en pente, collisions sur toute la course (§ 8) |
| `scripts/verification_trepied.py` | **Le trépied élargi est-il assez solide ?** Effort dans les barres, les jambes et les verrous (§ 8) |
| `scripts/dossier_l3/poids_et_vent.py` | L'étude statique du cahier des charges : poids et vent sur la structure, puis sur le moyeu seul |
| `Partie Matière/Calculs/` | Les graphiques et les tableaux de ces calculs |
| **[`Dossier L3/`](Partie%20Mati%C3%A8re/Dossier%20L3/README.md)** et `scripts/dossier_l3/` | **Les documents du projet** : 34 feuilles de plans avec la nomenclature, dossier de conception, note de calcul, justification DFAM, fiches d'interface, contrôle et essais |
| [`Partie Information/Programmes/moteurs_esp32c3/`](Partie%20Information/Programmes/moteurs_esp32c3/moteurs_esp32c3.ino) et `scripts/essai_programme_moteurs.py` | Le programme de l'ESP32-C3 et son essai sur PC, sans carte (§ 6) |
| **[`Partie Information/Programmes/essai_moteur/`](Partie%20Information/Programmes/essai_moteur/essai_moteur.ino)** | **Le programme du banc d'essai** : un ESP32-C3 seul, un moteur, un bouton (§ 4 bis) |
| **[`Partie Information/Programmes/tracker_heltec/`](Partie%20Information/Programmes/tracker_heltec/tracker_heltec.ino)** | **Le programme du Heltec** : origines, suivi du Soleil, pannes, énergie, LoRa, écran (§ 6) |
| `scripts/essai_programme_heltec.py`, `scripts/essai_heltec/` | Les deux programmes ensemble, dans un monde simulé : journées entières, pannes, coupures |
| `scripts/render_fourche.py` | Les images de ce document : `Partie Matière/Images/fourche_*.png`, `trepied_fourche_*.png` |
| **[`Partie Energie/Schema_Electrique.qet`](Partie%20Energie/Schema_Electrique.qet)** et [`.pdf`](Partie%20Energie/Schema_Electrique.pdf) | Schéma électrique (QElectroTech), et le même en PDF à imprimer en A3 |
| **[`Partie Information/Implantation_Boitier.fzz`](Partie%20Information/Implantation_Boitier.fzz)** | Implantation de la boîte de l'électronique dans Fritzing (§ 6) |
| **[`Liste-composants.md`](Liste-composants.md)**, [`Liste-visserie.pdf`](Partie%20Mati%C3%A8re/Liste-visserie.pdf) | Ce qu'il faut acheter ; la seconde est une feuille à cocher, vérifiée sur la CAO par `scripts/generate_liste_visserie.py` |
| [`.modele_terrestre_v1/`](../.modele_terrestre_v1/README.md) | La première tête à fourche, archivée : fichiers, listes, scripts |

Dans SolidWorks, `Tete_Rotative_Fourche.step` s'ouvre en sous-ensembles : `SA_Tete_Fixe` (socle et couronne), `SA_Tete_Orientable` (tout ce qui tourne),
`SA_Bloc_Azimut` et `SA_Bloc_Elevation` (les deux berceaux garnis), `SA_Boite` (la boîte de l'électronique et ses consoles) et `SA_Panneau` (ce qui bascule autour de l'axe
d'élévation).

Régénération, depuis la racine du dépôt :

```
python scripts/generate_fourche.py                 # pièces, assemblages, contrôles, trépied (un quart d'heure)
python scripts/generate_fourche.py pieces          # seulement les STL et STEP à imprimer (2 minutes)
python scripts/generate_boite.py plan              # la boîte de l'électronique : contrôle, plan de perçage
python scripts/verification_moteurs.py             # effort et marges des moteurs (2 minutes)
python scripts/simulation_moteurs.py               # les moteurs et la tête en mouvement (g++ ; 2 minutes, 12 avec --long)
python scripts/verification_casse.py               # moteur bloqué : contrainte dans chaque pièce (7 minutes ; gmsh et CalculiX)
python scripts/verification_joint.py               # rigidité du centre de la tête, pièces qui glissent (8 minutes ; gmsh et CalculiX)
python scripts/verification_visserie.py            # ce que porte chaque vis (quelques secondes)
python scripts/verification_jeu.py                 # le jeu des dents qui reste au soleil, selon le réglage (quelques secondes)
python scripts/verification_base.py                # la base serrée sur le trépied (une minute ; gmsh et CalculiX)
python scripts/verification_positions.py           # stabilité dans toutes les positions (2 minutes) ; « gardes » : collisions sur toute la course
python scripts/verification_trepied.py             # solidité du trépied élargi (quelques secondes)
python scripts/dossier_l3/poids_et_vent.py         # poids et vent de 5 m/s (3 minutes ; gmsh et CalculiX)
python scripts/dossier_l3/plans.py                 # les 34 feuilles de plans (1 à 3 minutes), puis documents.py pour le reste du dossier L3
python scripts/essai_programme_moteurs.py          # programme de l'ESP32-C3, simulé sur PC
python scripts/essai_programme_heltec.py           # les deux programmes ensemble : journées, pannes, coupures (une minute)
python scripts/generate_liste_visserie.py          # Liste-visserie.pdf, comparée à la CAO
xvfb-run -a python scripts/render_fourche.py       # images
```

## 11. Questions pièges et leurs réponses

Les questions qu'on peut nous poser pour nous faire dire une erreur sur le cas terrestre, avec
la réponse courte et l'endroit où elle est détaillée.

### Moteurs et structure

| Question piège | Réponse |
|---|---|
| « Pourquoi des 28BYJ-48, si faibles ? » | **Ils sont imposés.** Ils donnent 34 mN·m contre 340 pour un NEMA 17. On a donc dessiné la tête pour qu'ils suffisent : panneau équilibré, rapport de 132, peu de frottement (§ 1). |
| « Les 28BYJ-48 suffisent-ils vraiment ? » | **Oui.** À 5 m/s, ils n'utilisent qu'un gros quart de leur couple au plus ; il en reste ×3,3 en cas courant, ×1,4 dans le cas le plus faible sur 100. À 8 m/s, ×1,9 en cas courant. Conditions : graisser, poser le trépied de niveau, et essayer chaque moteur au banc, ils sont très dispersés (§ 4 bis et § 9). |
| « Et si le moteur force sans que rien ne bouge ? » | **C'est presque toujours que la tête est montée trop serrée.** Dans la simulation, 20 000 têtes toutes différentes tournent avec 18 km/h de vent ; avec des dents montées 0,1 mm trop près, trois sur quatre restent bloquées. D'où le test à la ficelle, avant de monter le moteur (§ 5), et le **banc d'essai**, avant même d'imprimer la tête (§ 4 bis). |
| « Êtes-vous sûrs que ça va tourner ? » | **Oui, une fois les essais réussis ; pas avant.** Si le moteur lève 1 litre au banc et que 125 g font tourner chaque vis, la tête tourne dans plus de 99 cas sur 100, par 18 km/h de vent, d'après le calcul. Tout monter sans rien essayer, ce serait une chance sur deux : c'est pour cela qu'on essaie dans l'ordre (§ 9 bis). |
| « Une batterie de 2 kg sur la tête : le moteur ne la porte pas ? » | **Non, ce sont les roulements.** La boîte n'est pas sur la partie qui bascule : le moteur d'élévation ne la sent pas. Celui d'azimut la fait tourner, et ne doit la soulever que si le trépied penche : d'où la limite de 3° (§ 9). |
| « Pourquoi mettre l'électronique en hauteur ? » | **Pour qu'aucun câble ne traverse l'axe qui tourne**, et pour garder la batterie à l'ombre du panneau. Le prix : un trépied élargi, qui porte 5,9 kg, et un tracker à rentrer dès 40 km/h de vent (§ 6 bis et § 8). |
| « 1,4 kg de panneau pour un moteur de 30 g ? » | **Le moteur ne porte pas 1,4 kg.** L'axe passe par le centre de gravité : le poids ne fait presque aucun couple. En azimut, ce sont les roulements qui portent (§ 9). |
| « Et si un moteur force contre quelque chose ? » | **Il cale, et rien ne casse.** Bloqué, il ne consomme pas plus, et la dent la plus chargée travaille à 15 MPa pour 45 admis (26 avec le moteur le plus fort imaginable). Il perd des pas : on refait les origines (§ 9). |
| « Et si un moteur meurt en plein vent ? » | **Le panneau reste où il est.** La vis sans fin ne laisse pas la roue tourner. À 20 m/s, même sans aucun frottement, un moteur coupé ne recevrait pas la moitié de ce qu'il retient (§ 9). |
| « Et si le programme se trompe ? » | **Trois barrières** : l'ESP32-C3 refuse un ordre hors course, il s'arrête si le Heltec se tait, et des butées dans les pièces arrêtent la tête (§ 6). |
| « Et si un moteur tombe en panne quand personne ne regarde ? » | **Le programme le voit et s'arrête** : il mesure le courant pendant chaque mouvement, et vérifie avec les photodiodes que le panneau a vraiment tourné. Il prévient par LoRa et ne réessaie qu'une fois, le lendemain (§ 6). |
| « Pourquoi une fourche et pas un contrepoids ? » | **Un contrepoids ajoute 0,9 kg** pour équilibrer un panneau décentré. La fourche fait passer l'axe par le centre de gravité : rien à ajouter (§ 1). |
| « Une vis sans fin en plastique, ça tient ? » | **Oui, avec une tige en métal en son cœur** : moteur le plus fort bloqué, elle plie de 0,5 mm au lieu de 1,3, et le plastique travaille à 11 MPa, pour 16 admis entre les couches. Une vis tout en acier frotterait un peu moins (rendement de 0,37 au lieu de 0,31), mais elle coûte bien plus cher que ces 15 % de marge (§ 1 et § 9). |
| « Et si vous ne trouvez pas la bonne tige ? » | **N'importe quelle tige de 4 mm convient** : un rond lisse, le mieux, ou une tige filetée ordinaire, de 55 à 64 mm. Elle n'est ni collée ni vissée, la molette l'enferme. Mais il en faut une : sans elle, la vis pourrait casser si le moteur se bloque (§ 9). |
| « Plastique contre plastique : ça va s'user ! » | **Oui, mais lentement si c'est graissé** : environ 0,01 mm par an, pour 0,3 mm de jeu, d'après des essais publiés sur d'autres pièces. On regarde le filet tous les mois, et une vis usée se réimprime en une heure (§ 9). |
| « Une vis et une roue imprimées, elles engrènent vraiment ? » | **Oui, sur la CAO** : la forme des dents est calculée pour ce filet-là, et elles sont inclinées comme lui. Écart mini 0,14 mm, au moins trois dents en prise. L'éprouvette le vérifie en vrai, avant d'imprimer la couronne (§ 4 et § 9). |
| « Vos dents sont droites ou hélicoïdales ? » | **Hélicoïdales** : inclinées de 6,4° à droite, comme le filet de la vis. Des dents droites marcheraient avec un peu plus de jeu, mais la vis les toucherait deux fois moins. Des dents creusées, qui entourent la vis, toucheraient plus, mais il faudrait que la roue soit en face de la vis à 0,2 mm près : trop demander à des pièces imprimées (§ 1). |
| « Pourquoi des vis en M5 et pas en M3 ? » | **Elles traversent et serrent le plastique** entre une tête et un écrou, au lieu de tirer sur un insert. Les M3 ne tiennent que de petites pièces (§ 5). |
| « Vous avez enlevé la moitié des vis : c'est moins solide ? » | **Non, par le calcul.** Ce sont maintenant des crêtes en V, des crochets et des rails qui bloquent les pièces ; les vis les gardent serrées. Poussé de 5 kg, un bras plie de 7 mm, comme avant, et le centre de la tête bouge un tiers de moins. Chaque groupe de vis de la tête tient au moins 2,8 fois l'effort le plus dur qu'il puisse recevoir (§ 5 et § 9). |
| « Pourquoi ne pas piloter les moteurs directement par le Heltec ? » | **Il n'a que 9 broches libres** et il en faut 8 pour les moteurs en plus du reste. Un ESP32-C3, relié par deux fils (liaison série), pilote les moteurs à leur place (§ 6). |
| « Tout cela est-il vérifié ? » | **En CAO et par le calcul, oui** (interférences, montage, marges, éléments finis, les deux programmes compilés pour les vraies cartes et simulés sur PC) ; **rien n'est mesuré sur une pièce réelle**. Le § 9 dit ce qui est réel, ce qui est supposé, et les essais à faire. |

### Matériaux et impression 3D

| Question piège | Réponse |
|---|---|
| « Pourquoi du PETG et pas du PLA, plus facile à imprimer ? » | **Le PLA se ramollit vers 60 °C** : au soleil de La Réunion, une pièce sombre dépasse cette température. Le PETG tient jusqu'à environ 80 °C, il casse moins net et il supporte mieux l'humidité (§ 2). |
| « Donc le PETG tient au soleil sans limite ? » | **Non.** Il faut une teinte claire : un PETG noir en plein soleil d'été approche sa température de ramollissement. Seul le boîtier du capteur solaire est noir, et il ne porte aucune charge. Les UV font aussi vieillir le PETG : c'est une démonstration, pas une installation permanente (§ 2 et § 7). |
| « Des dents en plastique, c'est solide ? » | **Oui : elles sont larges, et au moins trois portent ensemble.** Moteur bloqué, la plus chargée travaille à 15 MPa pour 45 admis (§ 9). |
| « Une pièce imprimée sort aux cotes du dessin ? » | **Non.** Les trous sortent trop petits et le haut d'un trou horizontal s'affaisse. D'où les jeux d'ajustement (+0,15 mm sur les logements de roulements, 0,3 mm dans les dentures), les trous en goutte, et l'éprouvette à imprimer en premier (§ 4). |
| « Peu importe le sens d'impression d'un bras ? » | **Non.** Une pièce résiste trois fois moins quand on écarte ses couches. Les bras, les paliers et les ferrures s'impriment couchés : les efforts restent dans le plan des couches (§ 2). |
| « Vous imprimez tout à 100 % de remplissage pour que ce soit solide ? » | **Seulement les pièces qui portent l'effort des moteurs ou toute la tête** : vis sans fin, roues, ferrures, paliers, éclisse, potence, moyeu, fond et mors. Pour les bras, les berceaux et le reste, 4 périmètres et 40 % suffisent : la résistance vient surtout des parois. Le berceau, le plus chargé de ceux-là, travaille à 11 MPa dans le pire cas, pour 45 admis (§ 2 et § 9). |
| « Des écrous ordinaires, ça ne se desserre pas ? » | **On les bloque.** Dans les pièces imprimées, ils sont pris dans leur logement : il suffit que la vis ne tourne pas. On resserre le lendemain, puis une goutte de silicone tient chaque tête, et un trait de feutre montre si elle a bougé (§ 5). |
| « Vous vissez directement dans le plastique ? » | **Aucune vis.** Les gros efforts passent par des boulons qui traversent, et les petites vis M3 se vissent dans des écrous ordinaires, glissés par le côté (§ 4). Seule la molette se visse sur un filet imprimé, gros et à la main, et elle ne porte presque rien. On démonte autant qu'on veut. |
| « Le plastique garde sa forme sous charge ? » | **Non, il flue** : sous une charge permanente, il se déforme lentement. Le panneau est équilibré, donc les dents ne portent presque rien au repos ; on resserre les boulons après une journée, et les calculs ne comptent que la moitié du serrage (§ 5 et § 9). |

### Lubrification

| Question piège | Réponse |
|---|---|
| « Vous lubrifiez au MoS₂, comme sur la Lune ? » | **Non : sur Terre, une graisse suffit.** On prend une graisse PTFE, prévue pour les plastiques (§ 1). |
| « Graisser les vis sans fin, c'est facultatif ? » | **Non, c'est obligatoire.** À sec, le rendement tombe de 0,31 à 0,11 : à 8 m/s de vent, le moteur d'azimut décroche huit fois sur dix (§ 9). |
| « Si vous graissez, le frottement baisse : la vis n'est plus irréversible ? » | **Bonne question : c'est juste.** La pente du filet est de 6,4° : la vis bloque la roue dès que le frottement dépasse 0,10, et la graisse donne 0,12 à 0,40, sans beaucoup de marge. Mais **le moteur coupé retient l'arbre** : à 20 m/s et sans aucun frottement, il ne recevrait que 12 mN·m en élévation et 21 en azimut, et il en retient 34 (§ 9). |
| « Il faut aussi graisser les roulements ? » | **Non.** Les roulements ZZ sont graissés à vie : on ne les ouvre pas (§ 3). |
| « ZZ ou 2RS, c'est pareil ? » | **Mêmes cotes, mais les joints des 2RS frottent** : avec des moteurs si faibles, c'est du couple perdu pour rien. On prend des ZZ (§ 3). |

### Mécanique, vent et stabilité

| Question piège | Réponse |
|---|---|
| « La vis sans fin bloque le panneau : il ne risque donc rien dans le vent ? » | **Le panneau ne tourne pas, mais l'ensemble peut se renverser.** Même élargi, le trépied bascule entre 38 et 42 km/h, panneau vertical : au-dessus de 29 km/h, on met le panneau à plat (§ 8). |
| « La tête est juste posée sur le trépied ? » | **Non, elle est serrée dessus** : deux vis M5 pincent le manchon du trépied sur toute sa hauteur, à travers du papier de verre. Même une fois le plastique tassé, il faut 4,2 N·m pour la faire tourner, contre 2,4 à 3,3 pour un moteur bloqué, et le trépied bascule avant que la base ne bouge (§ 8). |
| « Le trépied tient sans lest ? » | **Oui, parce qu'on l'a élargi.** Avec les pieds d'origine, à 23 cm de l'axe, il basculait dès 23 km/h et il fallait 8 kg de sable. À 50 cm, il tient plus de vent sans rien ajouter, et il garde un coefficient de 4,5 au moins avec celui du cahier des charges. Avec 2 kg sur chaque pied, ce serait 8 (§ 8). |
| « Vous avez coupé le trépied ? » | **Seulement ses trois barres**, au milieu, pour y glisser une rallonge, tenue par deux vis à chaque bout. Les rivets et les articulations sont d'origine, et il se replie toujours. Une barre ne tire que 4,1 kg, six fois moins que la limite (§ 8). |
| « Un moteur pas à pas tient sa position : pourquoi le couper ? » | **Le maintenir alimenté coûterait environ 1,4 W par moteur** et chaufferait leur support en PETG. Les vis sans fin tiennent le panneau gratuitement (§ 6 et § 7). |
| « En coupant les moteurs, vous perdez la position ? » | **Non.** La vis sans fin ne bouge pas : le moteur repart d'où il s'est arrêté, à un demi-pas près (moins de 0,001° au panneau). Après une coupure de courant, on refait les origines (§ 6). |
| « Sans codeur, comment savez-vous où est le panneau ? » | Par le **comptage des demi-pas** depuis deux origines : un micro-rupteur en élévation, un capteur Hall en azimut. Les marges de couple évitent les pas perdus, et les photodiodes corrigent sur la vraie cible, le Soleil (§ 6 et § 7). |
| « On peut bouger le panneau à la main pour le régler ? » | **Jamais.** On forcerait sur les dents. On alimente le moteur, ou on l'enlève (deux vis) et on tourne la molette de la vis sans fin. Pas avec le moteur en place : son petit réducteur en plastique pourrait casser (§ 5). |
| « Votre tête est imprimée, donc elle tiendrait aussi sur la Lune ? » | **Non.** La démonstration valide la cinématique, la commande et le suivi, pas les matériaux (voir le README du cas lunaire, § 11). |

### Énergie et électronique

| Question piège | Réponse |
|---|---|
| « Votre panneau de 10 W produit 10 W ? » | **Non.** 10 W est une puissance de crête, à 25 °C sous 1000 W/m². Avec le régulateur PWM, le panneau travaille à la tension de la batterie (environ 13 V) : il donne environ 8 W en plein soleil, et environ 30 Wh par jour avec 4 heures de plein soleil (§ 6) ; à La Réunion, 43 à 70 Wh par jour selon la saison (§ 8 bis). |
| « Le suivi deux axes rapporte donc plus d'énergie qu'il n'en coûte ? » | **Oui, mais de peu.** Il rapporte environ 4 kWh par an de plus qu'un panneau fixe, et ce qui lui est propre (moteurs, ESP32-C3, capteurs) en consomme environ 2,4. Si on lui compte aussi la carte Heltec, qui envoie les mesures et consomme 3 à 22 Wh par jour, le gain peut disparaître. C'est un démonstrateur : le principe devient vraiment rentable sur de grands panneaux (§ 8 bis, à confirmer avec les deux wattmètres). |
| « Une erreur de pointage de 5° fait perdre 5 % ? » | **Non : 0,4 %.** La perte suit le cosinus de l'erreur. À 1°, elle n'est que de 0,015 %. Le suivi à 0,25° près sert à éviter que le panneau oscille, pas à gagner de la puissance (README principal, § 4). |
| « Pourquoi un régulateur PWM et pas un MPPT ? » | Un MPPT tirerait environ 10 W au lieu de 8. Le PWM est plus simple et moins cher ; on accepte de perdre 20 % (§ 6). |
| « Une batterie au lithium serait mieux ? » | **Pas avec ce régulateur** : le SOL10UC3 ne charge que le plomb, le gel et l'EFB (§ 6). |
| « Le fusible protège la batterie ? » | **Il protège le fil qui le suit.** Il est donc au plus près de la source : à moins de 10 cm du + de la batterie (§ 6). |
| « Tous les moins sont reliés ensemble ? » | **Pas celui du panneau.** Il va seulement au régulateur, qui peut couper le −. Le 0 V du tracker vient de la sortie LOAD (§ 6). |
| « L'ESP32 supporte le 5 V du capteur Hall ? » | **Non, ses broches s'arrêtent à 3,3 V.** Le capteur est alimenté en 5 V, mais sa sortie à collecteur ouvert est tirée au 3,3 V. D'où un A3144 nu, et pas un module qui tire sa sortie au 5 V (§ 6). |
| « Votre programme, vous l'avez testé comment ? » | **En le faisant tourner sur PC, tel quel, dans un monde simulé** : le Soleil, les nuages, les moteurs, le jeu des dents, les butées. Plus de 70 essais, dont 20 pannes et dix jours d'affilée. Reste l'essai sur la vraie carte (§ 6). |
| « Il faut poser le trépied parfaitement de niveau et plein nord ? » | **Non, à peu près suffit.** Avec ses photodiodes, le programme mesure de combien la base est tournée et penchée, et corrige le calcul. Même 25° d'erreur de boussole sont rattrapés (§ 7). |
| « Et s'il n'a ni GPS ni internet ? » | **Il suit quand même**, avec ses photodiodes seules. L'heure ne sert qu'au calcul, pour les nuages, le matin et le soir (§ 6). |
| « Vous pouvez émettre en LoRa en continu ? » | **Non.** Dans la bande 868 MHz, on n'occupe le canal que 1 % du temps : un message de 38 octets par minute en SF9 (§ 6). |
| « Quel est le meilleur mois de l'année pour votre tracker à La Réunion ? » | **Novembre** : ≈ 70 Wh/jour produits (suiveur), et le meilleur rapport production / consommation (×2,2 à ×5,2 selon le programme du Heltec). Le moins bon est **juillet** (≈ 43 Wh/jour, ×1,4 à ×3,4). Estimations à confirmer avec PVGIS et les wattmètres (§ 8 bis). |
| « Le tracker consomme-t-il plus qu'il ne produit ? » | **Non** : même avec le Heltec éveillé en continu (32 Wh/jour tout compris), la production moyenne reste 1,4 à 2,2 fois plus grande. Avec WiFi coupé et sommeil léger, ×2,4 à ×5 (§ 8 bis). |
| « Qu'est-ce qui consomme le plus ? » | **Le Heltec**, pas les moteurs : 3 à 22 Wh/jour selon son mode, puis l'ESP32-C3 (3 Wh/jour), et 3 Wh/jour pour les moteurs (§ 8 bis). |
| « Le Soleil passe au zénith à La Réunion : le tracker suit-il ? » | **Oui, sauf 40 minutes autour de midi, de fin novembre à mi-janvier.** Le Soleil passe alors au sud, du côté que l'azimut n'atteint pas : le panneau change de côté par le nord, avec un écart qui monte à 11°. C'est 0,1 % de la production de ces journées (§ 8 bis). On l'accepte pour la V1 ; la V2 suivra le Soleil par le sud (§ 12). |
| « Le capteur solaire marche par temps couvert ? » | **Non.** Quand le signal est trop faible, le tracker suit la position calculée du Soleil (§ 7). |
| « Pourquoi l'azimut ne fait-il pas un tour complet ? » | **Les butées l'interdisent** : ±168°. Elles protégeaient les câbles, qui ne traversent plus l'axe depuis que l'électronique est sur la tête : la V2 pourra les enlever. Les 24° qui manquent sont tournés vers le sud, où le Soleil ne passe qu'à midi, l'été, presque au zénith : 0,01 % de perte par an (§ 8 bis et § 12). |
| « Qu'amélioreriez-vous dans une V2 ? » | **Les 24° autour du sud que l'azimut n'atteint pas.** Avec une course de 385° au lieu de 336° et un départ un peu avant midi, l'écart ne dépasserait plus 2°, toute l'année (§ 12). |
| « À La Réunion, le Soleil est au sud à midi ? » | **Non, au nord presque toute l'année** (21° de latitude sud). En été austral, il passe presque au zénith : l'azimut doit alors tourner vite, mais un retard coûte très peu (bibliographie du README principal). |
| « IP55, donc la boîte peut aller sous l'eau ? » | **Non.** IP55 veut dire protégée contre la poussière et les jets d'eau, pas contre l'immersion. Les câbles entrent par le bas ou font une boucle, et l'aérateur à membrane évite la condensation (§ 6). |

## 12. Amélioration prévue pour la V2 : viser aussi le sud

**Dans la V1, le modèle décrit ici, l'azimut ne peut pas viser 24° autour du sud** : à cause des butées, il s'arrête à ±168° du nord. De fin
novembre à mi-janvier, le Soleil de midi passe justement là. La tête doit alors faire le tour par le nord, en 40 minutes, et l'écart monte à 11° (§ 8 bis).

**On l'accepte pour la V1.** Cela coûte 0,01 % de la production de l'année, et la soutenance de mai n'est pas concernée. Mais ces jours-là, la limite de 5° du cahier
des charges est dépassée : c'est l'un des 16 écarts à faire valider.

**Pour la V2, deux changements à faire ensemble :**

1. **Laisser l'azimut dépasser le tour : 385° au lieu de 336°.** La tête suit alors le Soleil par le sud, sans jamais faire le tour. **C'est devenu simple** : l'électronique est sur la tête,
   plus aucun câble ne traverse l'axe, et les butées n'ont plus rien à protéger. Il suffit d'enlever l'ergot de la couronne et de changer les limites dans le programme.
2. **Partir un peu avant midi**, de 20 minutes au plus : quand le Soleil frôle le zénith, il change de côté plus vite que la tête ne tourne.

| Sur un an, en simulation (`scripts/dossier_l3/midi.py`) | Pire écart | Jours à plus de 5° |
|---|---|---|
| V1 | 10,7° | 51 |
| Course de 385° seule | 4,4° | 0 |
| Départ avant midi seul, sans toucher à la mécanique | 3,4° | 0 |
| **Les deux ensemble (V2)** | **1,3°** | **0** |

Si l'enseignant tient aux butées, une butée flottante (une petite pièce entre les deux ergots, qui recule d'un cran avant de bloquer) donne le même résultat.
