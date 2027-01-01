# 📁 Dossier du projet L3, cas terrestre

[⬅ README principal](../../../README.md) · [Cas terrestre](../../README.md)

Les documents demandés par le cahier des charges de la coloration Matière. Chacun existe en **PDF** (à lire, à imprimer) et en **Word** (à compléter), sauf
les plans.

> **Tout est dessiné et calculé, rien n'est encore mesuré.** Les noms, les signatures, les mesures et les résultats d'essais sont laissés vides : c'est au groupe de les
> remplir.

| Document | Livrable du cahier des charges | Ce qu'il reste à faire |
|---|---|---|
| [`Dossier_de_conception.pdf`](Dossier_de_conception.pdf) · [Word](Dossier_de_conception.docx) | Analyse fonctionnelle (bête à cornes, pieuvre, FAST), architecture, choix justifiés, amélioration prévue pour la V2 | **Faire valider les 16 écarts du § 6 par l'enseignant** |
| [`Note_de_calcul.pdf`](Note_de_calcul.pdf) · [Word](Note_de_calcul.docx) | Vent, balourd, couple par axe, réduction, marge, résistance, tenue sur le trépied, consoles de la boîte, rigidité avec moitié moins de vis, basculement, pointage | La reprendre avec les moteurs mesurés (essai 1). Faire accepter l'étude du moyeu (§ 6.2), faite avec CalculiX et pas avec SolidWorks |
| [`Justification_DFAM.pdf`](Justification_DFAM.pdf) · [Word](Justification_DFAM.docx) | Matériau, orientation, remplissage, parois, jeux | Imprimer l'éprouvette, une vis sans fin et une molette, remplir la fiche des coupons (§ 6) |
| [`Plans_et_nomenclature.pdf`](Plans_et_nomenclature.pdf) | 34 feuilles A3 : ensembles, base serrée sur le trépied, barre du trépied rallongée, boîte de l'électronique et son perçage, chaque pièce imprimée, support du banc d'essai, nomenclature (ISO 128, ISO 1101) | Noms et visas dans les cartouches |
| [`Fiches_interface.pdf`](Fiches_interface.pdf) · [Word](Fiches_interface.docx) | 11 fiches M / E / I : croquis coté, encombrement, fixation | Mesurer les articles reçus, trancher, **signer à trois équipes** |
| [`Controle_et_essais.pdf`](Controle_et_essais.pdf) · [Word](Controle_et_essais.docx) | Rapport de contrôle dimensionnel, fiches d'essais | Mesurer 142 cotes, faire 12 essais |
| [`Controle_dimensionnel.csv`](Controle_dimensionnel.csv) | Le tableau du contrôle, pour un tableur | — |

**Les fichiers SolidWorks sont à côté**, dans [`Pieces SolidWorks/`](../../Fichiers%20SolidWorks%20%28macro%29/Pieces%20SolidWorks) : les 25 pièces imprimées, paramétrées et identiques aux fichiers à imprimer, et l'assemblage complet
avec ses deux mobilités, `Tracker_Complet.SLDASM` ([mode d'emploi](../../Fichiers%20SolidWorks%20%28macro%29/README.md)). L'étude de résistance, elle, est faite avec CalculiX (note de calcul, § 6.2).

**Par où commencer** : montrer les 16 écarts à l'enseignant, avant de commander et d'imprimer. Le premier (un trépied à la place de l'embase lestée) peut changer la tête, et la place de la batterie.

## Refaire ces documents

Ils viennent de [`scripts/dossier_l3/`](../../../scripts/dossier_l3) : si la CAO change, les relancer remet les cotes, les masses et les croquis à jour. **Ils écrasent les fichiers
Word** : garder ailleurs ceux qui sont déjà remplis.

```
python scripts/dossier_l3/plans.py              # les 34 feuilles et la liste des cotes à contrôler
python scripts/dossier_l3/poids_et_vent.py      # éléments finis : poids et vent sur la structure, puis sur le moyeu seul
python scripts/dossier_l3/midi.py               # écart de pointage de midi, jour par jour
python scripts/dossier_l3/documents.py          # les cinq documents, en Word et en PDF
```

| Fichier de `scripts/dossier_l3/` | Rôle |
|---|---|
| `plans.py`, `mise_en_plan.py` | Les feuilles, et le moteur de dessin : vues projetées de la CAO, cotes mesurées dessus (une cote fausse arrête le script) |
| `croquis.py` | Les croquis cotés des fiches d'interface et de l'éprouvette |
| `schemas.py`, `midi.py` | Bête à cornes, pieuvre, FAST, schéma cinématique, basculement, passage de midi |
| `documents.py`, `mise_en_page.py` | Le texte des cinq documents, et leur mise en page |
| `poids_et_vent.py` | L'étude statique du cahier des charges, avec gmsh et CalculiX |

Il faut `reportlab`, `python-docx`, LibreOffice et poppler (`pdftoppm`), en plus de CadQuery. La police des plans est **osifont** (`osifont-lgpl3fe.ttf`), sous licence
GNU LGPL v3 avec exception pour les documents : [son texte](../../../scripts/dossier_l3/osifont-LICENCE.txt).
