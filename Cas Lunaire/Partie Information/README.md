# 💻 Partie Information : commande et suivi du Soleil sur la Lune

[⬅ README du cas lunaire](../README.md) · [Partie Matière](../Partie%20Mati%C3%A8re/README.md) · [Partie Energie](../Partie%20Energie/README.md)

Comment le tracker trouve le Soleil sans GPS, et ce qui pilote ses moteurs.

> **Aucun programme n'a été écrit pour la Lune** : le cas lunaire est une maquette de conception. Les programmes du projet sont ceux du cas terrestre, dans sa
> [Partie Information](../../Cas%20Terrestre%20%28d%C3%A9monstration%29/Partie%20Information/README.md). Le principe de suivi est le même.

## Le capteur solaire

Quatre photodiodes sous une croix d'ombre : la différence entre elles dit de quel côté est le Soleil.

| Le capteur | Ses photodiodes, en coupe |
|---|---|
| ![Capteur solaire](Images/capteur_solaire.png) | ![Coupe du capteur](Images/capteur_solaire_coupe.png) |

(Les images, communes aux deux cas, montrent la version imprimée en PETG. Pour la Lune, le boîtier est en aluminium anodisé noir, avec une fenêtre en silice fondue.)

## L'essentiel

| Point | Choix pour la Lune |
|---|---|
| Qui pilote | Les photodiodes : elles n'ont besoin ni de la position, ni du nord |
| Secours | Le calcul : site connu de la mission, horloge de bord, accéléromètre, nord appris au premier pointage |
| Cadence | Le Soleil avance de 0,5° par heure : une correction par heure environ |
| Moteurs | NEMA 17 (élévation) et NEMA 11 (azimut), pilotés par un ESP32 et des TMC2209 |
| Pour un vol | Remplacer l'ESP32 et les TMC2209 par des équivalents résistants aux rayonnements |

## Où lire le détail

| Sujet | Paragraphe |
|---|---|
| Suivi du Soleil sur la Lune | [README du cas lunaire, § 2](../README.md#2-suivi-du-soleil-sur-la-lune) |
| Quel angle viser selon le site | [§ 4](../README.md#4-choix-de-langle) |
| Commande, pour le vol | [§ 1](../README.md#commande-pour-le-vol) |
| Capteur solaire et commande, communs aux deux cas | [README principal, § 4](../../README.md#4-le-capteur-solaire) et [§ 5](../../README.md#5-la-commande) |

## Scripts de cette partie (à lancer depuis la racine du dépôt)

`render_explications.py` (images du capteur).
