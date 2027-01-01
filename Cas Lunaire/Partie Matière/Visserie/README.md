# Visserie : où va chaque vis

Guide détaillé de la visserie de la tête rotative du **cas lunaire** (tête à chape), et quantités des deux cas.

> **Cas terrestre (tête à fourche, 28BYJ-48)** : tout est dans son [README](../../../Cas%20Terrestre%20%28d%C3%A9monstration%29/README.md), § 5, 6 bis et 8 : six **vues éclatées**
> ([un berceau](../../../Cas%20Terrestre%20%28d%C3%A9monstration%29/Partie%20Mati%C3%A8re/Images/fourche_berceau_eclate.png), [la base d'azimut](../../../Cas%20Terrestre%20%28d%C3%A9monstration%29/Partie%20Mati%C3%A8re/Images/fourche_base_eclatee.png),
> [la structure](../../../Cas%20Terrestre%20%28d%C3%A9monstration%29/Partie%20Mati%C3%A8re/Images/fourche_structure_eclatee.png), [l'axe d'élévation en coupe](../../../Cas%20Terrestre%20%28d%C3%A9monstration%29/Partie%20Mati%C3%A8re/Images/fourche_axe_coupe.png),
> [le serrage sur le trépied](../../../Cas%20Terrestre%20%28d%C3%A9monstration%29/Partie%20Mati%C3%A8re/Images/fourche_trepied_serrage.png), [la boîte de l'électronique](../../../Cas%20Terrestre%20%28d%C3%A9monstration%29/Partie%20Mati%C3%A8re/Images/fourche_boite_eclatee.png)),
> l'ordre de montage et les couples de serrage. **50 vis, de 7 sortes** : ce que porte chacune est calculé par `scripts/verification_visserie.py`. La feuille à cocher pour commander est
> [`Liste-visserie.pdf`](../../../Cas%20Terrestre%20%28d%C3%A9monstration%29/Partie%20Mati%C3%A8re/Liste-visserie.pdf).
>
> Les vues éclatées ci-dessous montrent la tête à chape du cas lunaire et du
> [modèle idéal personnel](../../../.modele_ideal_personnel/README.md). Le cas terrestre se monte autrement.

**Code couleur**, le même que dans les fichiers STEP et les rendus : les **vis sont en
orange**, les **rondelles et les écrous en vert clair**. Dans les vues éclatées, chaque vis est
sortie de son trou le long de son axe (trait gris) ; chaque rondelle et chaque écrou est
écarté de la pièce sur laquelle il s'appuie.

## Les modèles et leurs quantités

| Cas lunaire |
|---|
| ![Visserie du cas lunaire](nomenclature_cas_lunaire.png) |

| Modèle | Où | Cas lunaire | Cas terrestre |
|---|---|---|---|
| Vis CHC M2,5×6 | NEMA 11 d'azimut sur son support | 4 | 0 |
| Vis CHC M3×6 | Arrêt en rotation de la tête, à travers la colonne du trépied | 1 | 0 |
| Vis CHC M3×8 | NEMA 17 (4) et bague d'arrêt (2) | 6 | 0 |
| Vis CHC M3×10 | Capteur solaire (4) | 4 | 0 |
| Vis CHC M3×12 | Cas lunaire : paliers et supports sur la chape. Cas terrestre : moteurs (4), ferrures sur le cadre du panneau (4), couronne (3), fond sous le socle (3), capteur solaire (1), fin de course (1) | 8 | 17 |
| Vis CHC M3×14 | Rails sur le chapeau (4) ; cadre du panneau sur les rails (4) | 8 | 0 |
| Vis CHC M3×25 | Fond sous le socle, têtes dans la colonne | 3 | 0 |
| Vis fraisée M3×8 | Roue d'azimut sur le socle, têtes affleurantes | 3 | 0 |
| Vis sans tête M3×4 | Blocage de chaque vis sans fin sur son arbre | 2 | 0 |
| Vis à tête ronde M5×40, avec rondelle | Éclisse, pieds des bras et moyeu (4) ; mors qui serre le manchon du trépied (2) | 0 | 6 |
| Vis à tête ronde M5×25, avec rondelle | Berceaux (4) et paliers (4) sur les bras et la potence, consoles de la boîte (2), boîte sur ses consoles (2, avec une rondelle d'étanchéité) | 0 | 12 |
| Vis à tête ronde M5×12, avec rondelle | Rallonge de chaque barre du trépied (§ 8 du README terrestre) | 0 | 12 |
| Vis à tête hexagonale M8×80, avec 2 rondelles | Au centre de la tête : bague, moyeu et potence | 0 | 1 |
| Vis à tête hexagonale M8×40 et M8×30 | Axe d'élévation | 0 | 1 et 1 |
| Rondelle M3 (3,2 × 7 × 0,5) | Sous les 4 vis posées sur les lumières de la chaîne d'azimut | 4 | 0 |
| Rondelle moyenne M8 (18 mm) ; moyenne M5 (12 mm) | Sous les têtes, et sous l'écrou du boulon central, du mors et des barres du trépied | 0 | 2 ; 32 |
| Écrou M3 | Cas lunaire : rails (4) et capteur (2). Cas terrestre : socle (6), ferrures (5), moteurs (4), capteur (1), fin de course (1) | 6 | 17 |
| Écrou M5 ; écrou M8 (ordinaires, ceux des sachets de vis) | Un par vis | 0 | 30 ; 3 |

Les chiffres du cas terrestre sont comptés dans la CAO par `scripts/generate_liste_visserie.py`.

## Vue d'ensemble de la tête (cas lunaire, tête à chape)

![Tête en vue éclatée](tete_eclatee.png)

## Étapes 2 à 4 : roue d'azimut, moyeu, fond

| Dessous de la tête (cas lunaire) | Fond du modèle idéal personnel, en demi-coupe |
|---|---|
| ![Tête, vue de dessous](tete_dessous_eclatee.png) | ![Fond du modèle idéal personnel](demo_fond_eclate.png) |

* **Roue d'azimut** : 3 vis fraisées M3×8. Leurs têtes doivent affleurer, car la vis
  d'azimut passe juste au-dessus.
* **Rondelle d'arrêt du moyeu** : 2 × M3×8, par-dessous.
* **Fond** :
  * cas lunaire : 3 × M3×25 par-dessous, têtes dans la colonne, et une M3×6 à travers la
    colonne qui empêche la tête de tourner sur elle ;
  * modèle idéal personnel : poser l'écrou 1/4" dans son logement hexagonal, par le dessus, puis
    visser le fond sous le socle (3 × M3×10, têtes noyées). L'écrou est alors prisonnier ;
    la vis 1/4" du trépied vient s'y visser par-dessous.

## Étape 5 : chaîne d'élévation (tête à chape)

![Vis sans tête M3×4](vis_sans_fin_blocage.png)

* Le palier et le support du moteur se vissent **par-dessous** la chape (4 × M3×12).
* Le NEMA 17 se visse sur son support par 4 × M3×8.
* La **vis sans tête M3×4** se visse dans le trou taraudé d'un moyeu de la vis sans fin.
  Son bout plat serre l'arbre Ø5 : limer sur l'arbre un méplat de 0,5 mm à cet endroit,
  pour que la vis ne glisse pas.

## Étapes 7 et 8 : chape sur le moyeu, chaîne d'azimut (tête à chape)

![Chape, vue de dessus](chape_dessus_eclatee.png)

* Démonstration seulement : la chape se visse sur le moyeu imprimé par 3 × M3×12,
  par-dessus.
* Le palier et le support de la chaîne d'azimut se vissent **par-dessus** la chape
  (4 × M3×12), dans des lumières (fentes) qui servent à régler l'engrènement. Une
  **rondelle M3** va sous chaque tête : sans elle, la tête Ø5,5 ne porterait que sur 0,4 mm
  aux bouts de la lumière.
* Le NEMA 11 se visse sur son support par 4 × M2,5×6 ; la vis sans fin d'azimut est bloquée
  sur son arbre par la seconde vis sans tête M3×4.

## Étape 10 : rails et panneau (tête à chape)

| Rails sur le chapeau, cadre sur les rails (laminé masqué) | Un bout de rail |
|---|---|
| ![Panneau en vue éclatée](panneau_eclate.png) | ![Bout de rail](panneau_rail_eclate.png) |

* Chaque rail se visse **par-dessus** le chapeau (2 × M3×14 par rail). Les têtes se noient
  dans le rail, sous le panneau.
* À chaque bout de rail, une M3×14 passe **par-dessous** à travers le rail et l'aile arrière
  du cadre. Un écrou M3 posé sur l'aile, dans le cadre, la serre ; on l'atteint par le dos
  ouvert du panneau.

## Étape 11 : capteur solaire

![Capteur solaire](capteur_eclate.png)

* Le boîtier se visse sur son équerre par 2 × M3×10, par-dessous.
* L'équerre se visse contre le petit côté du cadre (côté du pivot libre) par 2 × M3×10, avec
  un écrou M3 à l'intérieur du cadre pour chacune.
* **Dans le cas terrestre**, l'équerre est différente : le boîtier y glisse dans deux rails, et une seule vis M3×12 la tient sur le **petit
  côté haut** du cadre (les grands côtés portent les ferrures).

## Régénérer ces images

```bash
xvfb-run -a python scripts/render_visserie.py
```

(`render_visserie.py` décrit la tête à chape ; les vues de la fourche viennent de `scripts/render_fourche.py montage`.)

Les quantités de la planche sont comptées dans la CAO elle-même, à chaque régénération.
