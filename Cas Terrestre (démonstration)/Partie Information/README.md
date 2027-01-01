# 💻 Partie Information : commande, capteurs et programmes

[⬅ README du cas terrestre](../README.md) · [Partie Matière](../Partie%20Mati%C3%A8re/README.md) · [Partie Energie](../Partie%20Energie/README.md)

Tout ce qui décide, mesure et communique : la carte **Heltec WiFi LoRa 32 V4**, l'**ESP32-C3** qui fait tourner les moteurs, le capteur solaire, les origines des axes et la radio LoRa.

![Implantation de la boîte de l'électronique](Images/implantation_boitier.png)

## Ce qu'il y a dans ce dossier

| Élément | Contenu |
|---|---|
| **[`Programmes/tracker_heltec/`](Programmes/tracker_heltec/tracker_heltec.ino)** | Le programme principal : origines, suivi du Soleil, pannes, énergie, LoRa, écran. Seul [`reglages.h`](Programmes/tracker_heltec/reglages.h) est à modifier |
| **[`Programmes/moteurs_esp32c3/`](Programmes/moteurs_esp32c3/moteurs_esp32c3.ino)** | Le programme qui pilote les deux 28BYJ-48 |
| **[`Programmes/essai_moteur/`](Programmes/essai_moteur/essai_moteur.ino)** | Le programme du banc d'essai : un moteur, un bouton |
| **[`Implantation_Boitier.fzz`](Implantation_Boitier.fzz)** | La place de chaque carte et de chaque fil (Fritzing) |
| [`Images/`](Images) | Brochage, implantation, plaque à pastilles, journées simulées |
| [`../Partie Energie/Schema_Electrique.pdf`](../Partie%20Energie/Schema_Electrique.pdf) | Le schéma électrique complet, commun aux deux parties. Le **folio 2** (brochage et liaisons) est celui de la partie Information |

## Le brochage

![Brochage du Heltec V4](Images/brochage_heltec.png)

| Liaison | Broches |
|---|---|
| Heltec ↔ ESP32-C3 (série) | 47 → 20 et 48 ← 21, 0 V commun |
| ESP32-C3 → ULN2003A | 0, 1, 3, 4 : élévation ; 5, 6, 7, 10 : azimut |
| Bus I²C (capteur solaire, wattmètres) | 3 (SDA), 4 (SCL) |
| Fin de course d'élévation, capteur Hall d'azimut | 44, 6 |

## Le capteur solaire

Quatre photodiodes BPW34 sous une croix d'ombre : la différence entre elles dit de quel côté est le Soleil. Quand un nuage passe, le programme suit la position calculée.

| Le capteur (images communes aux deux cas) | Ses photodiodes, en coupe |
|---|---|
| ![Capteur solaire](../../Cas%20Lunaire/Partie%20Information/Images/capteur_solaire.png) | ![Coupe du capteur](../../Cas%20Lunaire/Partie%20Information/Images/capteur_solaire_coupe.png) |

## Ce que fait le programme d'une journée

![Deux journées simulées](Images/journees_simulees.png)

Les deux programmes sont compilés pour les vraies cartes et essayés ensemble sur PC : 72 essais réussis sur 72. **Rien n'est encore essayé sur la vraie carte.**

## Où lire le détail

| Sujet | Paragraphe |
|---|---|
| Commande, programmes, commandes USB, pannes, LoRa | [README du cas terrestre, § 6](../README.md#6-commande--heltec-wifi-lora-32-v4-et-28byj-48) |
| Capteur solaire et suivi | [§ 7](../README.md#7-capteur-solaire-de-la-démonstration) |
| Cartes et composants à acheter | [`Liste-composants.md`](../Liste-composants.md) |
| Fiches d'interface à signer (capteurs, moteurs, boîte, câbles) | [`Fiches_interface.pdf`](../Partie%20Mati%C3%A8re/Dossier%20L3/Fiches_interface.pdf) |

## Scripts de cette partie (à lancer depuis la racine du dépôt)

`essai_programme_heltec.py` et `essai_programme_moteurs.py` (essais sur PC), `generate_implantation_fritzing.py` (implantation).
