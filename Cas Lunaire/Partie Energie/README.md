# 🔋 Partie Energie : panneau, unité au sol et consommation

[⬅ README du cas lunaire](../README.md) · [Partie Matière](../Partie%20Mati%C3%A8re/README.md) · [Partie Information](../Partie%20Information/README.md)

Ce qui produit, stocke et consomme le courant sur la Lune.

> **Ce dossier ne contient que ce document** : aucun schéma électrique ni bilan annuel n'a été fait pour la Lune. Ceux du projet concernent le cas terrestre, dans sa
> [Partie Energie](../../Cas%20Terrestre%20%28d%C3%A9monstration%29/Partie%20Energie/README.md).

![Vue d'ensemble, avec l'unité de contrôle au sol](../Partie%20Mati%C3%A8re/Images/apercu_latitudemoyenne_iso.png)

## L'essentiel

| Point | Valeur |
|---|---|
| Panneau | Velleman SOL10P, 356 × 253 mm, 10 W crête **sur Terre** ; un panneau terrestre ne tiendrait ni le vide ni les écarts de température |
| Stockage | Batterie dans l'unité de contrôle posée au sol, avec son radiateur ; son intérieur n'est pas modélisé (masse forfaitaire de 17 kg) |
| Moteurs alimentés | Environ 5,5 W (NEMA 17) et 6 W (NEMA 11) |
| Moteurs à l'arrêt | 0 W : le panneau tient sans courant |
| Consommation du suivi | Moins de 0,5 Wh par jour |
| La nuit lunaire | 14 jours terrestres sans Soleil : c'est elle qui fixerait la taille de la batterie. Ce calcul reste à faire |

## Où lire le détail

| Sujet | Paragraphe |
|---|---|
| Énergie des moteurs | [README du cas lunaire, § 1](../README.md#bilan-de-dimensionnement--est-ce-surdimensionné-) |
| Tenue moteurs coupés | [§ 1](../README.md#tenue-moteurs-coupés) |
| Ce que la Lune impose | [§ 3](../README.md#3-conditions-lunaires-et-réponses-de-conception) |
| Le panneau, commun aux deux cas | [README principal, § 3](../../README.md#3-le-panneau-photovoltaïque) |
