# 🔋 Partie Energie : panneau, batterie et câblage

[⬅ README du cas terrestre](../README.md) · [Partie Matière](../Partie%20Mati%C3%A8re/README.md) · [Partie Information](../Partie%20Information/README.md)

Tout ce qui produit, stocke et distribue le courant : le panneau de 10 W, le régulateur, la batterie de 12 V, les fusibles, les câbles et le bilan sur un an.

![Schéma électrique complet](Images/schema_electrique.png)

## Ce qu'il y a dans ce dossier

| Élément | Contenu |
|---|---|
| **[`Schema_Electrique.pdf`](Schema_Electrique.pdf)** · [`.qet`](Schema_Electrique.qet) | Le schéma complet en 3 folios (A3), et sa source QElectroTech. Il sert aussi à la partie Information (folio 2) |
| [`Images/`](Images) | Le schéma et la section des fils, en images |
| **[`Bilan sur un an/`](Bilan%20sur%20un%20an)** | Production et consommation mois par mois à La Réunion : six graphiques et un tableau ([`bilan_mensuel.csv`](Bilan%20sur%20un%20an/bilan_mensuel.csv)) |

## La chaîne d'énergie

| Élément | Choix |
|---|---|
| Panneau | Velleman SOL10P, 10 W ; environ 8 W utiles en plein soleil avec ce régulateur |
| Régulateur | PWM Velleman SOL10UC3 : **batteries au plomb seulement** |
| Batterie | Plomb étanche (AGM) 12 V, 5 Ah : 1 à 2 jours sans soleil |
| Protection | Deux fusibles de 3 A, dont un à moins de 10 cm du + de la batterie ; interrupteur S1 |
| 5 V | Petit abaisseur pour les cartes ; les moteurs, eux, sont en 12 V |
| Mesure | Deux wattmètres INA219 : ce que produit le panneau, ce que consomme le tracker |

**Ordre de branchement : la batterie, puis le panneau, puis la sortie LOAD.** On débranche dans l'ordre inverse.

![Section des fils](Images/cablage_sections.png)

## Le bilan sur un an (estimation)

![Production et consommation](Bilan%20sur%20un%20an/2_production_et_consommation.png)

* Production : de 43 Wh par jour (juillet) à 70 (novembre).
* Consommation : de 13 à 32 Wh par jour selon le mode du Heltec.
* **Le tracker produit plus qu'il ne consomme tous les mois**, de ×1,4 à ×5,2.

| Rapport production / consommation | Journées types |
|---|---|
| ![Rapport](Bilan%20sur%20un%20an/3_rapport_production_consommation.png) | ![Journées types](Bilan%20sur%20un%20an/4_journees_types.png) |
| ![Consommation par poste](Bilan%20sur%20un%20an/1_consommation_par_poste.png) | ![Autonomie](Bilan%20sur%20un%20an/5_autonomie.png) |

![Gain du suivi](Bilan%20sur%20un%20an/6_gain_du_suivi_et_ecart.png)

## Où lire le détail

| Sujet | Paragraphe |
|---|---|
| Câblage, wattmètres, régulateur | [README du cas terrestre, § 6](../README.md#6-commande--heltec-wifi-lora-32-v4-et-28byj-48) |
| La boîte étanche derrière le panneau | [§ 6 bis](../README.md#6-bis-la-boîte-de-lélectronique-derrière-le-panneau) |
| Bilan d'énergie complet | [§ 8 bis](../README.md#8-bis-bilan-dénergie-sur-un-an--toit-de-luniversité-de-la-réunion) |
| Composants à acheter | [`Liste-composants.md`](../Liste-composants.md) |
| Fiches d'interface à signer (batterie, régulateur, convertisseur, fusibles, panneau) | [`Fiches_interface.pdf`](../Partie%20Mati%C3%A8re/Dossier%20L3/Fiches_interface.pdf) |

## Scripts de cette partie (à lancer depuis la racine du dépôt)

`generate_schema_electrique.py` puis `exporter_schema.py` (schéma), `bilan_energie_reunion.py` (bilan).
