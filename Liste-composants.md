# Liste des composants — cas terrestre (tête à fourche imprimée en PETG, moteurs 28BYJ-48)

Tout ce qu'il faut acheter pour **une tête complète** et son **capteur solaire**, en plus des pièces imprimées de
`Fichiers 3D (CAO)/Cas Terrestre (démonstration)/a_imprimer/` ([README du cas terrestre](Fichiers%203D%20%28CAO%29/Cas%20Terrestre%20%28d%C3%A9monstration%29/README.md), § 2).

> **Dernière version (décembre 2026) : tout s'imprime, même les vis sans fin, et il ne reste que 43 vis** (95 avant). Plus de tige trapézoïdale, ni
> d'accouplement, de bague d'arrêt, de cale ou d'entretoise à acheter. Si tu avais déjà commandé pour une version précédente, le § 0 dit ce qui sert encore.
> **Commencer par le [banc d'essai](Fichiers%203D%20%28CAO%29/Cas%20Terrestre%20%28d%C3%A9monstration%29/README.md#4-bis-le-banc-dessai-avant-dimprimer-le-reste)** : un moteur, une vis sans fin et une bouteille d'eau, avant
> d'imprimer et d'acheter le reste.
> La liste de la première tête est archivée dans [`.modele_terrestre_v1/`](.modele_terrestre_v1/Liste-composants.md), et la liste
> envoyée au professeur (ancien modèle à moteurs NEMA) reste dans [`tracker_solaire_composants.pdf`](tracker_solaire_composants.pdf).

* La colonne « À chercher » donne le nom à taper sur les sites marchands (AliExpress, Amazon, etc.), où ces pièces sont presque
  toujours vendues sous leur nom anglais.
* Les prix sont **indicatifs** (ordre de grandeur, par article) : ce ne sont pas des devis.
* Les roulements sont en **rose** dans les fichiers 3D, les vis en **orange**, les rondelles et les écrous en **vert clair**.

| Un berceau : la vis sans fin, ses deux roulements et le moteur | La tête, sans le panneau |
|---|---|
| ![Berceau éclaté](docs%20%28extra%29/explications/fourche_berceau_eclate.png) | ![Structure](docs%20%28extra%29/fourche_structure.png) |

---

## 0. Déjà acheté pour une version précédente ?

| | Articles |
|---|---|
| **Sert encore** | Les moteurs 28BYJ-48 et toute l'électronique ; les roulements 6800ZZ, 6806ZZ et 608ZZ ; les vis M5 × 25 bombées, M8 × 40 et M8 × 30, CHC M3 × 12 ; les écrous freins M5 et M8, les écrous M3, les rondelles larges M5 et M8 ; les inserts M3 longs (5,7 mm) ; la graisse PTFE ; le panneau (s'il était déjà percé : 5 nouveaux trous à faire, § 4) |
| **Ne sert plus** | Tige trapézoïdale Tr10 × 3, accouplements 5 × 10 mm, bagues d'arrêt et cales ; vis fraisées, vis M5 × 60, M4 × 60, M4 × 12, M3 × 8, M3 × 10 et M2, écrous et rondelles M4, inserts courts ; entretoises ; Loctite 243. Et, de la toute première tête : plateau d'aluminium, tiges Ø8 et Ø5, roulements 685 |
| **À acheter en plus** | 1 vis M8 × 80 avec son écrou frein, 6 vis M5 × 40 et 6 vis M5 × 12 à tête bombée (§ 3) ; 1 m de rond en acier de 4 mm (§ 1) |

## 1. Mécanique : roulements et tige de 4 mm

**Les deux vis sans fin s'impriment** (§ 2 du README du cas terrestre) : il ne reste que des roulements à acheter, et une tige de 4 mm toute simple, vendue dans les magasins de bricolage.

| Article | Caractéristiques | Qté | À chercher | Où il va | ≈ Prix |
|---|---|---|---|---|---|
| **Roulement 6800ZZ** (61800-2Z) | 10 × 19 × 5 mm | 4 | `6800ZZ bearing 10x19x5` | Deux par vis sans fin, un de chaque côté du filet, dans les creux du berceau | 1–3 € pièce |
| **Roulement 6806ZZ** (61806-2Z) | 30 × 42 × 7 mm | 2 | `6806ZZ bearing 30x42x7` | Azimut : dans le socle, autour du moyeu | 3 € pièce |
| **Roulement 608ZZ** | 8 × 22 × 7 mm | 2 | `608ZZ bearing 8x22x7` | Élévation : un dans chaque palier, en haut des bras | 1 € pièce |
| **Tige en métal de 4 mm** | Rond lisse de préférence (acier, inox, aluminium ou laiton), ou tige filetée M4 ordinaire, en 1 m. Rien de précis : la scier en **2 × 62 mm** (de 55 à 64, ça va) | 1 | `rond acier étiré 4 mm 1 m`, `tige filetée M4 1 m` | Glissée au cœur des deux vis sans fin, enfermée par la molette : elle les empêche de plier | 1–6 € |

**Pièges à éviter** :
* **ZZ plutôt que 2RS.** Mêmes cotes, mais les joints en caoutchouc des 2RS freinent : pour de si petits moteurs, c'est du couple perdu.
* **6800, pas 6000.** Les deux ont un trou de 10 mm, mais le 6000 fait 26 mm de diamètre : il n'entre pas dans le berceau.

## 2. Moteurs et électronique

| Article | Caractéristiques | Qté | À chercher | Rôle | ≈ Prix |
|---|---|---|---|---|---|
| **Moteur 28BYJ-48, 12 V**, avec sa carte **ULN2003** (kit courant) | **12 V**, unipolaire, 5 fils, bobines de 200 Ω (60 mA), réducteur intégré 63,68:1, **34,3 mN·m** à l'arbre, 28 mm de diamètre, 2 oreilles à 35 mm, arbre Ø5 à méplats court et décentré de 8 mm, 30 g | **3** (2 montés, 1 de rechange) | `28BYJ-48 12V stepper motor ULN2003 driver board` | Élévation et azimut. **Essayer les 3 au banc d'essai et monter les 2 plus forts, le meilleur en azimut** : ils sont très dispersés, et leur réducteur est en plastique (README du cas terrestre, § 4 bis et § 9) | 3–5 € pièce |
| **Carte ESP32-C3** (type « SuperMini » : 22,5 × 18 mm, USB-C ; **déjà en ta possession**) | ESP32-C3, 3,3 V, USB-C, 2 × 8 broches au pas de 2,54 mm (5V, GND, 3V3, GPIO 0 à 10, 20, 21). Autre carte ESP32-C3 : mêmes GPIO, mais brochage physique à vérifier (la XIAO n'a pas les GPIO 0 et 1) | 1 | `ESP32-C3 SuperMini` | U4 : pilote les 2 moteurs en demi-pas sur les ordres du Heltec (liaison série, GPIO 47 et 48) ; remplace l'extension MCP23017. Programme : `Electronique/moteurs_esp32c3/` (simulé sur PC, pas encore essayé sur la carte) | 2–4 € |
| **Puce ULN2003A** (DIP-16) et son **support DIP-16** | 7 Darlington, 500 mA par sortie, diodes de roue libre (broche COM au +12 V) | 2 | `ULN2003A DIP16`, `DIP-16 IC socket` | Remplace sur la plaque la carte ULN2003 du kit (31 × 35 mm, qui ne tient pas) : une par moteur. Les cartes du kit restent en secours | 1 € |
| **Réseau de résistances 10 kΩ SIP-9** (8 résistances à borne commune) | Boîtier SIP-9, pas de 2,54 mm. À défaut : 8 résistances 10 kΩ 1/4 W séparées | 1 | `10k ohm resistor network SIP9 bussed` | RN1 : tirage vers la masse des 8 sorties de l'ESP32-C3 ; évite qu'une bobine s'allume à la mise sous tension (sorties en haute impédance) | 0,5 € |
| **Heltec WiFi LoRa 32 V4**, version 863–870 MHz | ESP32-S3R2 + radio LoRa SX1262, écran OLED, USB-C, antenne LoRa 868 MHz fournie (IPEX). Prendre le V4 standard, **pas la variante V4-R8** (brochage différent) | 1 | `Heltec WiFi LoRa 32 V4 868MHz` | Commande des moteurs, lecture des capteurs, envoi des données en LoRa | 20–30 € |
| Module GNSS L76K pour Heltec V4 (facultatif ; **conseillé si le tracker reste seul dehors**) | Se branche sur le connecteur GNSS de la carte | 1 | `Heltec V4 GNSS L76K` | Heure et position pour le calcul du Soleil. La carte n'a pas de pile : sans ce module ni WiFi, elle perd l'heure à chaque coupure et suit le Soleil avec ses photodiodes seules | 8–12 € |
| **Convertisseur ADS1115** (module) | 16 bits, 4 entrées, I²C (adresse 0x48), résistances de tirage I²C sur le module | 1 | `ADS1115 module 16 bit I2C` | Lit les 4 photodiodes du capteur solaire | 2–4 € |
| **Wattmètre INA219B d'Adafruit** (904, STEMMA QT) — **déjà en stock** | Shunt 0,1 Ω, ±3,2 A, 26 V au plus, I²C 0x40 ; 25,6 × 20,4 mm | 1 | `Adafruit 904 INA219` | A4 : ce que produit le panneau (README du cas terrestre, § 6) | 13 € |
| **Wattmètre SEN0291 de DFRobot** (INA219) — **déjà en stock** | Shunt 0,01 Ω, ±8 A, 26 V au plus, I²C 0x40 à 0x45 par micro-interrupteurs (**mettre 0x45**) ; 30 × 22 mm, câble Gravity fourni | 1 | `DFRobot SEN0291` | A5 : ce que consomme le tracker sur le 12 V | 8 € |
| Câble STEMMA QT / Qwiic vers broches femelles | JST SH 4 broches vers 4 fiches femelles au pas de 2,54 mm, 15 cm environ | 1 | `STEMMA QT to female socket cable` | Relie A4 à la barrette J1 de la plaque | 1 € |
| Bloc secteur 12 V 3 A (facultatif) | Pour l'établi seulement, couvercle enlevé : branché sur F1 à la place du régulateur et de la batterie. En intérieur, la batterie chargée tient 1 à 2 jours | 1 | `12V 3A power supply` | Essais sur l'établi | 10 € |
| **Batterie 12 V, en extérieur** — **fournie** | **Plomb étanche** (AGM, sans entretien), 12 V, 5 Ah (60 Wh), 88 × 70 × 100 mm, environ 1,9 kg. Debout dans la boîte de l'électronique, derrière le panneau (70 mm dans la profondeur) : elle tourne avec la tête, donc étanche obligatoirement. **Pas de LiFePO4** : le régulateur SOL10UC3 ne charge que le plomb, le gel et l'EFB | 1 | `12V 5Ah sealed lead acid battery` | Stocke l'énergie du panneau ; le tracker tient 1 à 2 jours sans soleil | fournie |
| **Régulateur de charge PWM 10 A Velleman SOL10UC3** (Gotronic, réf. 27118) | Batteries 12 ou 24 V (reconnues au branchement), plomb, gel ou EFB ; panneau 32 V au plus ; sortie LOAD coupée quand la batterie est basse ; port USB 5 V 1,2 A ; consommation < 6 mA ; 80 × 110 × 25 mm | 1 | `Velleman SOL10UC3` | A6 : le panneau recharge la batterie, le tracker se branche sur la sortie LOAD ; A4 mesure ce que produit le panneau | 35,80 € |
| **Fusible 3 A** et porte-fusible **en ligne** | Fusible 5 × 20 mm rapide ; porte-fusible pour fil AWG 18 | 2 (F1 près de la sortie LOAD ; F2 entre le régulateur et la batterie, **à moins de 10 cm de la batterie**) + 2 fusibles de rechange | `inline fuse holder 5x20 18AWG`, `fuse 3A 5x20` | Protège tout le câblage (une batterie au plomb débite des centaines d'ampères en court-circuit) | 4 € |
| **Petit interrupteur étanche** marche / arrêt | IP65 au moins : à levier, avec capuchon en silicone ; 12 V continu, 3 A au moins ; **30 mm de profondeur au plus** derrière la paroi | 1 | `waterproof toggle switch IP65 12V` | S1, en haut à droite de la boîte : coupe tout | 3 € |
| **Mini abaisseur 12 V → 5 V** | Module à découpage, entrée 5 à 30 V, **sortie fixe 5,0 V**, 3 A annoncés (1,5 à 2 A en réalité, il en faut **au moins 0,7 A** : Heltec, ESP32-C3 et Hall ; les moteurs de 12 V ne passent plus par lui), environ 18 × 13 mm. Vérifier à réception que c'est bien la version 5 V : **mesurer sa sortie (4,9 à 5,2 V) avant de brancher le Heltec** | 1 | `mini buck converter 5V fixed 3A 5-30V` | U1 : alimente le Heltec (par D1), l'ESP32-C3 et le capteur Hall (avant D1) | 2 € |
| **Diode Schottky 1N5819** | 1 A, 40 V | 1 | `1N5819` | Entre l'abaisseur et le Heltec : le 5 V de l'USB-C ne remonte pas dans l'abaisseur | 0,2 € |
| **Condensateur 100 µF 25 V** | Électrolytique | 1 | `100uF 25V capacitor` | C1, sur le 12 V, près des deux ULN2003A (commun aux deux : les moteurs ne tournent jamais ensemble) | 0,2 € |
| **Fin de course** | Micro-rupteur à levier SPS75GCC (Gotronic), ou KW12 : corps de 19,8 × 6,4 × 10,2 mm, trous à 9,5 mm. Branché sur son contact NC | 2 (1 de rechange) | `SPS75GCC`, `KW12 micro limit switch` | Origine de l'élévation, à −2° ; enfilé sur les deux pions imprimés de la pièce `Support_Fin_Course`, sans vis | 3 € |
| **Capteur à effet Hall + aimant** | Capteur **A3144 nu** + aimant néodyme 5 × 2 mm. Pas de module KY-003 : il tire sa sortie au 5 V, trop pour l'ESP32 | 1 + 1 | `A3144 hall sensor`, `neodymium magnet 5x2mm` | Origine de l'azimut : l'aimant se colle dans la couronne, le capteur dans la rainure de la potence | 2 € |
| **Résistance 10 kΩ**, 1/4 W | Résistances de tirage au 3,3 V | 2 | `10k ohm resistor 1/4W` | Fin de course (R6) et capteur Hall (R7) | 0,1 € |
| **Fil souple AWG 18** (0,82 mm²), rouge et noir | Multibrin, isolant PVC ou silicone | 1 m de chaque | `18AWG silicone wire red black` | Dans la boîte : sortie LOAD → F1 → S1 → A5 → X1 ; régulateur → F2 → batterie | 3 € |
| **Câble souple 2 conducteurs AWG 20** (0,52 mm²) | Multibrin, rouge et noir, gaine extérieure ronde (pour le presse-étoupe) | 1 m | `2 core 20AWG flexible cable` | Panneau → A4 (le +) et régulateur (le −), par la boucle de câble ; à souder sur les cosses du panneau | 2 € |
| **Fil AWG 20** (0,52 mm²), rouge et noir | Pour souder sur la plaque | 0,5 m de chaque | `20AWG hook up wire` | 12 V et 0 V de puissance sur la plaque (entrée de U1) ; A4 → régulateur | 2 € |
| **Fil AWG 22** (0,33 mm²), orange et noir | Pour souder sur la plaque | 0,5 m de chaque | `22AWG hook up wire` | 5 V : U1 → D1 → Heltec, U1 → capteur Hall | 2 € |
| **Fil de câblage monobrin AWG 24** (0,20 mm²) | Coffret de plusieurs couleurs | 1 coffret | `24AWG solid hook up wire kit` | Signaux et 3,3 V sur la plaque (IN1 à IN8, I²C, filtres) | 6 € |
| **Câble souple 5 conducteurs AWG 24** | Multibrin, gaine extérieure ronde (pour le presse-étoupe) ; un câble réseau multibrin ou un câble de commande convient | 2 × 0,5 m | `5 core 24AWG flexible cable` | Rallonge de chaque moteur (4 bobines et le commun rouge), des borniers X2 et X3 aux moteurs, dont le câble d'origine ne fait que 25 cm | 5 € |
| **Câble souple 4 conducteurs AWG 26** | Multibrin (on n'utilise que 2 ou 3 conducteurs) | 2 × 0,5 m | `4 core 26AWG flexible cable` | Fin de course (X4, 2 fils) et capteur Hall (X5, 3 fils) | 3 € |
| Fil à wrapper AWG 28 ou 30 | Fil fin isolé | quelques dizaines de cm | `30AWG wire wrap` | Pattes des photodiodes, dans le boîtier du capteur | 2 € |
| **Embouts de câblage** et pince à sertir | Coffret 0,25 / 0,5 / 0,75 mm² | 1 | `ferrule kit crimping tool` | Bouts des fils dans les borniers à vis | 10–15 € |
| **Photodiode BPW34** (Vishay ou Osram) | Photodiode PIN au silicium, boîtier 5,4 × 4,3 × 3,2 mm, surface sensible 7,5 mm² | 4 + 1 de rechange | `BPW34` (Gotronic : réf. 03472) | Capteur solaire, une par coin de la croix | 1 € |
| **Résistance 1 kΩ**, couche métallique, ±1 %, 1/4 W, 50 ppm/°C | Environ 1,5 V en plein soleil ; la même valeur sert en intérieur, l'ADS1115 changeant de calibre | 4 + 2 de rechange | `1k ohm metal film resistor 1% 1/4W` | Une par photodiode, de l'anode à la masse, à côté de l'ADS1115 | 0,1 € |
| **Condensateur céramique 100 nF**, 50 V, X7R | Filtre le bruit (constante de temps 0,1 ms avec 1 kΩ) | 4 | `100nF ceramic capacitor 50V` | Un par photodiode, en parallèle sur sa résistance | 0,1 € |
| **Câble souple blindé 6 conducteurs AWG 26** | Multibrin, avec blindage (tresse ou feuillard) relié au 0 V côté boîte seulement. À défaut : câble réseau blindé F/UTP multibrin | 1 m | `6 core 26AWG shielded cable` | Du capteur solaire au bornier X6 : 3,3 V et les 4 signaux | 3 € |
| Gaine thermorétractable fine | Ø1,5 à 2,5 mm | quelques cm | `heat shrink tube 2mm` | Isole les soudures des pattes des photodiodes | 1 € |

**La boîte de l'électronique**, derrière le panneau (voir le [README du cas terrestre](Fichiers%203D%20%28CAO%29/Cas%20Terrestre%20%28d%C3%A9monstration%29/README.md), § 6 et 6 bis ;
l'implantation `Electronique/Implantation_Boitier.fzz` est celle du modèle à 28BYJ-48 : les cartes ULN2003 du kit,
de 31 × 35 mm, sont remplacées sur la plaque par des puces ULN2003A) :

| Article | Caractéristiques | Qté | À chercher | Rôle | ≈ Prix |
|---|---|---|---|---|---|
| **Plaque d'essais ECS1/2** (Gotronic, code 12041) | Époxy FR4, 80 × 100 mm, **pastilles carrées séparées** au pas de 2,54 mm, non étamée. L'implantation en utilise 24 × 34 : la couper à **28 × 38 trous** (≈ 71 × 97 mm), à la scie à métaux. **Rien à percer** : elle glisse dans les deux rainures de son support imprimé ; laisser libres les deux rangées de trous du bord. Trous de 1 mm : bons pour toutes les pattes, sauf peut-être celles des borniers KF301, plus grosses ; s'ils forcent, agrandir leurs 10 trous à Ø 1,2 mm. Frotter le cuivre (gomme abrasive) juste avant de souder. Moins cher pour en avoir deux : l'ECS1 de 100 × 160 mm (code 12046, 7,20 €), coupée en deux. À défaut, une plaque 7 × 10 cm double face générique, si elle a bien 24 × 34 trous | 1 | Gotronic 12041 | Reçoit toute l'électronique de commande | 5,90 € |
| **Barrettes femelles** au pas de 2,54 mm | Barrettes de 40 broches, à couper : 2 × 18 (Heltec), 1 × 10 (ADS1115), 2 × 8 (ESP32-C3) ; les ULN2003A vont sur des supports DIP | 2 barrettes de 40 | `female header 2.54mm 40 pin` | Modules démontables | 2 € |
| **Barrette mâle** au pas de 2,54 mm, double rangée | À couper : 2 × 4 broches | 1 | `male header 2x40 2.54mm` | J1 : bus I²C des deux wattmètres (3V3, GND, SDA, SCL pour chacun) | 1 € |
| **Borniers à vis KF301**, pas de 5,08 mm | 1 de 2 pôles (+ 1 de rechange) | 2 | `KF301 2P 5.08mm` | X1 (12 V : 2 pôles) | 1 € |
| **Borniers à vis au pas de 2,54 mm** (DG308 ou équivalent) | Fils AWG 26 à 18, 6 A ; un de 2 pôles, un de 3, trois de 5. Deux fois moins larges que les KF301 | 1 + 1 + 3 | `DG308 2.54mm screw terminal 2P`, `3P`, `5P` | X2 et X3 (moteurs, 5 pôles chacun), X4 (fin de course), X5 (Hall), X6 (capteur solaire) | 2 € |
| **Boîte de dérivation étanche IP55, 220 × 170 × 90 mm** — **déjà en ta possession** | Plastique clair, couvercle opaque à 4 vis, entrées de câble à découper. **À percer selon le plan** (README du cas terrestre, § 6 bis). Une autre boîte convient si elle fait au moins 200 × 150 × 85 mm à l'intérieur : changer alors ses cotes dans `scripts/generate_boite.py` et réimprimer les consoles | 1 | `junction box IP55 220x170` | Reçoit toute l'électronique : plaque, régulateur, wattmètres, batterie, fusibles. Vissée derrière le panneau, elle tourne avec la tête | déjà là |
| **Adhésif double face d'extérieur** (type VHB) | 19 à 25 mm de large | 1 rouleau | `VHB outdoor double sided tape 25mm` | Colle le régulateur au fond de la boîte, le support de la plaque sur le régulateur, et les deux wattmètres (deux épaisseurs) : rien à percer, aucune entretoise | 5 € |
| **Colliers** de 2,5 mm et embases adhésives | | 20 + 6 | `cable ties 2.5mm`, `adhesive cable tie mount` | Attachent les câbles le long des bras, et les fils dans la boîte | 3 € |
| **Presse-étoupes PG7** étanches (IP68) | Pour câbles de Ø3 à 6,5 mm | 6 + 1 de rechange | `PG7 cable gland IP68` | Câbles de la tête : moteurs M1 et M2, fin de course, Hall, capteur solaire, panneau | 4 € |
| **Aérateur à membrane** M12, IP67 | Laisse passer l'air, pas l'eau | 1 | `M12 vent plug IP67 breathable` | Évite la condensation dans la boîte fermée ; laisse sortir les gaz de la batterie | 2 € |
| **Mousse** et sachet de gel de silice | Une plaque de 10 mm d'épaisseur ; une bande adhésive de 1 mm | 1 + 1 + 1 | `foam sheet 10mm`, `foam tape 1mm`, `silica gel pack` | La plaque cale la batterie (1,9 kg) sous le couvercle ; la bande se met entre la boîte et ses consoles ; le gel absorbe l'humidité | 4 € |
| Câble IPEX (U.FL) vers **traversée SMA femelle étanche** (avec joint), et antenne 868 MHz articulée à connecteur SMA | Environ 10 cm | 1 + 1 | `IPEX to SMA female bulkhead waterproof`, `868MHz SMA antenna` | Sort l'antenne de la boîte fermée (elle porte plus loin) ; à droite, rabattue vers le bas | 6 € |

Le câblage complet est sur le **schéma électrique**
([`Electronique/Schema_Electrique.pdf`](Electronique/Schema_Electrique.pdf), projet QElectroTech
`Electronique/Schema_Electrique.qet`) : 28BYJ-48 de 12 V, ULN2003 et ESP32-C3, sans TMC2209 ni MCP23017. Le brochage du Heltec V4, les 28BYJ-48 avec l'ESP32-C3 et les
bibliothèques sont décrits dans le [README du cas terrestre](Fichiers%203D%20%28CAO%29/Cas%20Terrestre%20%28d%C3%A9monstration%29/README.md), § 6. Le branchement du
capteur solaire est au § 7.

## 3. Visserie

Tout est **métrique à pas standard**. Prendre de l'**inox A2-70** (il ne rouille pas dehors),
sinon de l'acier zingué 8.8. La longueur d'une vis se mesure sous la tête. Les quantités sont
celles de la CAO, sans rechange. La même liste, à cocher : [`Liste-visserie.pdf`](Liste-visserie.pdf).

**43 vis, et chacune fait un travail utile** : `scripts/verification_visserie.py` compare chaque groupe à l'effort le plus dur qu'il puisse recevoir. Le plus juste le tient encore 2,6 fois. **Ce sont les
formes des pièces qui se bloquent entre elles** (crêtes en V, crochets, rails) ; les vis les gardent seulement serrées.

| Vis (norme) | Qté | Où | Se visse dans | Clé |
|---|---|---|---|---|
| **M8 × 80 à tête hexagonale** (ISO 4014 ou 4017) | 1 | Au centre de la tête : bague, moyeu et potence, une rondelle large à chaque bout | Écrou frein M8, dans la potence | 13 mm, et une douille de 13 |
| **M8 × 40 à tête hexagonale** (ISO 4017) | 1 | Axe d'élévation, côté du secteur denté | Écrou frein M8 | 13 mm |
| **M8 × 30 à tête hexagonale** (ISO 4017) | 1 | Axe d'élévation, l'autre côté | Écrou frein M8 | 13 mm |
| **M5 × 40 à tête bombée** (ISO 7380), **pas plus longues** | 6 | 4 traversent l'éclisse, les pieds des bras et le moyeu (rondelle large) ; 2 serrent la base sur le manchon du trépied (rondelles ordinaires) | Écrou frein M5 pris dans le moyeu, ou dans le mors | 3 mm |
| **M5 × 25 à tête bombée** (ISO 7380), **pas plus longues** | 12 | 2 par berceau, 2 par palier d'élévation, 1 par console de la boîte, 2 au fond de la boîte, chacune sur une rondelle large | Écrou frein M5 pris dans la pièce d'en face | 3 mm |
| **M5 × 12 à tête bombée** (ISO 7380) | 6 | Rallonges des barres du trépied, 2 par barre, tête dessus (§ 6) | Écrou frein M5, dans le creux du U | 3 mm |
| **M3 × 12 CHC** (ISO 4762) | 16 | Moteurs (4), ferrures du panneau (4), couronne (3), fond du socle (3), capteur solaire (1), fin de course (1) | Écrous M3 (10), inserts (6) | 2,5 mm |

| Écrous et rondelles | Dimensions | Qté | Où |
|---|---|---|---|
| **Écrou frein M8** (DIN 985) | 13 mm sur plats | 3 | Potence (1), axe d'élévation (2) |
| **Écrou frein M5** (DIN 985, Nylstop) | 8 mm sur plats, 5 mm d'épaisseur | 24 | Un par vis M5, noyé dans le plastique ; 6 dans le creux des barres du trépied |
| **Écrou M3** (ISO 4032) | 5,5 mm sur plats | 10 | Cadre du panneau (5 : ferrures et capteur), moteurs (4), palier droit (1 : fin de course) |
| **Rondelle large M8** (DIN 9021) | 8,4 × 24 × 2 mm | 2 | Boulon central |
| **Rondelle large M5** (DIN 9021) | 5,3 × 15 × 1,2 mm | 16 | Sous les vis M5 × 25 (12) et sous les 4 vis M5 × 40 de l'éclisse |
| **Rondelle M5** (ISO 7089, DIN 125) | 5,3 × 10 × 1 mm | 10 | Serrage sur le trépied : sous la tête et sous l'écrou des 2 vis (4 ; **pas de rondelle large ici** : elle n'entre pas). Barres du trépied : sous les écrous (6) |
| **Rondelle d'étanchéité M5** en caoutchouc (EPDM) | 5,3 × 15 × 1,5 mm environ | 2 | Dans la boîte de l'électronique, sous la rondelle large des 2 vis du fond |

![De 248 petites pièces à 116](docs%20%28extra%29/verification_moteurs/visserie.png)

**Serrage**
* **M5 : 1,3 N·m** (2 kg au bout d'une clé de 6,5 cm), en deux fois, en croix pour l'éclisse. L'écrou est pris dans son logement : il ne tourne pas. **Pas les 2 N·m de la version précédente** : le plastique s'écraserait.
* **M8 du centre : 7 N·m** (5 kg à 14 cm).
* **Les deux M5 du trépied : 0,8 N·m seulement**, en alternance : pousser le bout de la clé comme pour soulever un kilo. Plus fort, on risque de
  fendre le manchon du trépied.
* **Les deux M5 du fond de la boîte : doucement**, jusqu'à ce que la rondelle en caoutchouc s'écrase un peu. C'est du plastique mince.
* **Les deux molettes, au bout des vis sans fin : à la main**, sans pince. Elles se vissent sur un filet imprimé.
* **M8 de l'axe : 3 N·m environ**, jusqu'à ce que tout l'empilage soit serré. On serre la bague intérieure du 608, pas le plastique : le
  panneau doit rester libre.
* **M3 : 0,5 N·m** (petit bras de la clé). Plus fort, la tête s'enfonce.
* **Pas de frein-filet** : il n'y a plus de vis de pression, et ce produit peut fendre le PETG.

**Clés** : six pans de 2,5 et 3 mm ; plate de 13 mm, douilles de 8 et 13 mm, et 5,5 mm pour les écrous M3.

**En ligne** : un sachet de 20 CHC M3 × 12, un de M5 × 25 bombées, un de 25 écrous freins M5, 20 rondelles larges M5, et le reste à l'unité. Compter 20 à 28 € en tout.

**En magasin de bricolage** : six sachets de vis (M8 × 80, M8 × 40, M5 × 40, M5 × 25, M5 × 12, M3 × 12) et deux lots d'écrous frein (M5 et M8), environ 40 €. Les sachets contiennent aussi les rondelles et les écrous M3 : rien
d'autre à acheter pour les vis. Les noms exacts sont dans [`Liste-visserie.pdf`](Liste-visserie.pdf). Quatre détails changent au montage : voir « Avec des sachets de magasin » dans le
[README du cas terrestre](Fichiers%203D%20%28CAO%29/Cas%20Terrestre%20%28d%C3%A9monstration%29/README.md), § 5.

## 3 bis. Inserts filetés à chaud (laiton)

**6 seulement, tous pareils et tous dans le socle** :

| Insert | Qté | À chercher | Trou imprimé | Où |
|---|---|---|---|---|
| **M3 × 5,7 mm** (long, Ø extérieur ≈ 4,6 mm) | 6 | `M3 heat set insert 5.7mm` | Ø4,0 × 6,5 mm | Dans le socle : 3 dessous (fond), 3 dessus (couronne) |

**Pose** : fer à souder à **220-250 °C** avec une pointe d'insert M3 (température à valider sur une chute). Poser l'insert sur la pointe,
l'engager droit, laisser le fer descendre sous son poids jusqu'à ce que l'insert affleure, retirer le fer, dresser avec une surface plane,
laisser refroidir une minute.

## 4. Le cadre du panneau, à percer

Avec la boîte, le panneau est le seul élément à percer : **4 trous Ø3,4 dans les deux grands côtés** (356 mm ; 2 de chaque côté : à 15 mm de part et
d'autre du milieu, 2 mm plus près du dos que le milieu de l'épaisseur), pour les ferrures, et **1 trou Ø3,4 au milieu d'un petit côté**
(253 mm), pour l'équerre du capteur solaire. Le gabarit est la pièce imprimée elle-même. **Ces trous ne sont pas ceux des versions précédentes** : si le cadre était déjà percé, les nouveaux tombent entre les anciens, qui restent vides.
Les parois ne font que 1,5 mm : les écrous se posent **dans** le cadre, par le dos du panneau.

## 5. Consommables

| Article | Qté | À chercher | ≈ Prix |
|---|---|---|---|
| **Filament PETG 1,75 mm**, teinte claire | **2 bobines de 1 kg** : 1,4 kg utilisé, le reste pour l'éprouvette, le banc d'essai et les ratés | `PETG filament 1.75mm 1kg` | 20 € le kilo |
| **PETG noir** pour le boîtier du capteur solaire, qui doit être opaque | Environ 20 g | `black PETG filament` | — |
| **Graisse PTFE** (vis sans fin et roues : **obligatoire** ; pas les roulements, graissés d'origine) | 1 tube | `PTFE grease` | 8 € |
| **Pointe d'insert M3** pour fer à souder | 1 | `heat set insert tip M3` | 5–8 € |
| Colle époxy ou colle chaude (photodiodes, capteur Hall, aimant) | 1 | `epoxy glue` | 3 € |

## 6. Élargir le trépied

Tel qu'il est vendu, le trépied a les pieds à 23 cm de l'axe : chargé, il bascule sur une pente de 6°. On rallonge ses trois barres pour les porter à **50 cm**. Il tient
alors **sans aucun lest** : plus de sacs de sable à acheter (README du cas terrestre, § 8).

| Article | Qté | Pour quoi | ≈ Prix |
|---|---|---|---|
| **Plat en aluminium**, 12 mm de large, 3 mm d'épaisseur au moins, 1 m | 1 | Trois morceaux de 25,5 cm, calés dans le U des barres. **Mesurer d'abord l'intérieur du U** au pied à coulisse (environ 14 mm d'après les photos) et prendre la largeur juste en dessous | 5 € |
| Vis M5 × 12, écrous freins et rondelles M5 | 6 de chaque | Deux par barre, une dans chaque moitié (§ 3) | compris au § 3 |
| Scie à métaux, foret de 5,5 mm, lime | — | Couper les barres et les plats, percer, casser les angles | — |

---

Le panneau est un **Velleman SOL10P** (Gotronic, réf. 27128, 36,50 €) : 10 W, 17,6 V et 0,61 A au point de puissance maximale, 21,8 V à
vide, 356 × 253 × 30 mm, 1,16 kg. C'est celui de la CAO. Sa sortie est sur cosses à souder : souder le câble souple 2 × AWG 20.

**Ordre de grandeur total : environ 225 à 270 € pour tout acheter** : 40 à 60 € de mécanique (roulements, visserie, plat en aluminium), 95 à 115 € de moteurs, d'électronique et de
câbles, 36 € pour équiper la boîte, 55 à 60 € de filament et de consommables. Sans compter le trépied, le panneau, la boîte, la batterie, l'ESP32-C3 ni les deux wattmètres (déjà là), ni le
régulateur SOL10UC3 (36 €), nécessaire dehors. **Estimation, pas un devis.** (Le total écrit avant, 95 à 145 €, oubliait une partie des câbles, le filament et les outils.)
