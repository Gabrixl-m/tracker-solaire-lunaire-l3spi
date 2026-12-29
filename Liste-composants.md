# Liste des composants — cas terrestre (tête à fourche imprimée en PETG, moteurs 28BYJ-48)

Tout ce qu'il faut acheter pour **une tête complète** et son **capteur solaire**, en plus des pièces imprimées de
`Fichiers 3D (CAO)/Cas Terrestre (démonstration)/a_imprimer/` ([README du cas terrestre](Fichiers%203D%20%28CAO%29/Cas%20Terrestre%20%28d%C3%A9monstration%29/README.md), § 2).

> **Nouvelle tête (décembre 2026).** Les vis sans fin ne sont plus imprimées : ce sont des **tiges trapézoïdales en acier** du
> commerce. **La structure est entièrement imprimée** : plus de plateau d'aluminium à faire découper, plus de tiges Ø8 et Ø5 à limer,
> plus de roulements 685. Si tu avais déjà commandé pour la première tête, le § 0 dit ce qui sert encore.
> La liste de la première tête est archivée dans [`.modele_terrestre_v1/`](.modele_terrestre_v1/Liste-composants.md), et la liste
> envoyée au professeur (ancien modèle à moteurs NEMA) reste dans [`tracker_solaire_composants.pdf`](tracker_solaire_composants.pdf).

* La colonne « À chercher » donne le nom à taper sur les sites marchands (AliExpress, Amazon, etc.), où ces pièces sont presque
  toujours vendues sous leur nom anglais.
* Les prix sont **indicatifs** (ordre de grandeur, par article) : ce ne sont pas des devis.
* Les roulements sont en **rose** dans les fichiers 3D, les vis en **orange**, les rondelles et les écrous en **vert clair**.

| Un berceau : la tige, ses deux roulements et le moteur | La tête, sans le panneau |
|---|---|
| ![Berceau éclaté](docs%20%28extra%29/explications/fourche_berceau_eclate.png) | ![Structure](docs%20%28extra%29/fourche_structure.png) |

---

## 0. Déjà acheté pour la première tête ?

| | Articles |
|---|---|
| **Sert encore** | Les 2 moteurs 28BYJ-48 et toute l'électronique, les 2 × 6806ZZ, les 2 × 608ZZ, les vis CHC M3 × 8, × 10 et × 12, les écrous M3, les inserts M3, la graisse PTFE, la Loctite 243, le panneau percé |
| **Ne sert plus** | Plateau d'aluminium de 5 mm, tiges Ø8 et Ø5, 4 × 685ZZ, accouplements 5 × 5 mm, vis sans tête M3, vis fraisées M3 × 6, rondelles M3, rondelles de calage de 0,5 mm, écrou 1/4"-20 (la tête serre maintenant le manchon du trépied) |
| **À acheter en plus** | Tout le § 1 sauf les 6806 et les 608, et les vis M2, M4, M5 et M8 du § 3 |

## 1. Mécanique : tiges, roulements, accouplements

| Article | Caractéristiques | Qté | À chercher | Où il va | ≈ Prix |
|---|---|---|---|---|---|
| **Tige trapézoïdale Tr10 × 3, un filet**, acier | Ø10 mm, **pas de 3 mm, un seul filet**, pas à droite, **250 mm au moins** | 1 | `tige filetée trapézoïdale TR 10x3`, `Tr10x3 lead screw 250mm` (par exemple [Accu, 250 mm](https://accu-components.com/fr/carbon-stahl-c15-trapez-bleischrauben/139421-L-Tr10x3-1R-250-C15), ou [PGB, 1 m](https://pgb-europe.com/fr-fr/251456/tige-filetee-trapezoidale-tr-10x3x1000)) | À couper en **2 × 105 mm** : les deux vis sans fin | 8–20 € |
| **Roulement 6800ZZ** (61800-2Z) | 10 × 19 × 5 mm | 4 | `6800ZZ bearing 10x19x5` | Deux par tige, dans les joues de chaque berceau | 1–3 € pièce |
| **Roulement 6806ZZ** (61806-2Z) | 30 × 42 × 7 mm | 2 | `6806ZZ bearing 30x42x7` | Azimut : dans le socle, autour du moyeu | 3 € pièce |
| **Roulement 608ZZ** | 8 × 22 × 7 mm | 2 | `608ZZ bearing 8x22x7` | Élévation : un dans chaque palier, en haut des bras | 1 € pièce |
| **Accouplement flexible 5 × 10 mm** | Alésages **Ø5 et Ø10**, extérieur Ø19 ou 20, **longueur 25 mm**, alu, à vis de serrage | 2 | `flexible shaft coupling 5mm x 10mm D20 L25` (ou [5 mm vers 10 mm d'Adafruit](https://thepihut.com/products/aluminum-flex-shaft-coupler-5mm-to-10mm)) | Relie l'arbre de chaque moteur (Ø5) à sa tige (Ø10) | 3–6 € pièce |
| **Bague d'arrêt Ø10** (DIN 705, forme A) | 10 × 20 × 10 mm, vis de serrage M5 | 4 | `DIN 705 shaft collar 10mm`, `set collar 10mm bore` | Deux par tige : elles l'empêchent de glisser en long | 1–2 € pièce |
| **Rondelle de calage 10 × 16 × 0,5** (DIN 988) | Acier ou inox | 4 | `DIN 988 shim washer 10x16x0.5` | Entre chaque bague d'arrêt et son 6800 : elle n'appuie que sur la bague intérieure | 2 € le lot |
| **Rondelle de calage 8 × 14 × 1** (DIN 988) | Acier ou inox | 8 | `DIN 988 shim washer 8x14x1` | Axe d'élévation : 4 de chaque côté, autour du 608 | 2 € le lot |

**Pièges à éviter** :
* **Tige : Tr10 × 3 à UN filet.** Les tiges d'imprimante 3D (T8, T10) sont souvent à plusieurs filets (« P2 L8 », « 4 start ») : leur
  pente est trop forte, elles n'engrènent pas avec ces roues et ne bloqueraient pas le panneau. Pas de Tr10 × 2 non plus : les dents
  sont faites pour le pas de 3 mm. Vérifier à réception : **10 filets sur 30 mm**, et la tige avance de 3 mm par tour.
* **Un morceau de tige se teste sur l'éprouvette** avant d'imprimer la couronne (7 h) : [README du cas terrestre](Fichiers%203D%20%28CAO%29/Cas%20Terrestre%20%28d%C3%A9monstration%29/README.md), § 4.
* **ZZ plutôt que 2RS.** Mêmes cotes, mais les joints en caoutchouc des 2RS freinent : pour de si petits moteurs, c'est du couple perdu.
* **Accouplement : 5 mm d'un côté, 10 mm de l'autre.** Longueur 25 mm : la place dans le berceau est faite pour cette longueur.
* **Bagues d'arrêt** : celles à vis sans tête (DIN 705), pas les bagues fendues en deux, plus larges.

## 2. Moteurs et électronique

| Article | Caractéristiques | Qté | À chercher | Rôle | ≈ Prix |
|---|---|---|---|---|---|
| **Moteur 28BYJ-48, 12 V**, avec sa carte **ULN2003** (kit courant) | **12 V**, unipolaire, 5 fils, bobines de 200 Ω (60 mA), réducteur intégré 63,68:1, **34,3 mN·m** à l'arbre, 28 mm de diamètre, 2 oreilles à 35 mm, arbre Ø5 à méplats court et décentré de 8 mm, 30 g | 2 (**+ 1 de rechange**) | `28BYJ-48 12V stepper motor ULN2003 driver board` | Élévation et azimut. **Tester les 3 avant montage et monter les 2 plus forts, le meilleur en azimut** : ils sont très dispersés, et leur réducteur est en plastique (README du cas terrestre, § 9) | 3–5 € pièce |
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
| **Fin de course** | Micro-rupteur à levier SPS75GCC (Gotronic), ou KW12 : corps de 19,8 × 6,4 × 10,2 mm, trous à 9,5 mm. Branché sur son contact NC | 2 (1 de rechange) | `SPS75GCC`, `KW12 micro limit switch` | Origine de l'élévation, à −2° ; vissé sur la pièce `Support_Fin_Course` (2 vis M2, § 3) | 3 € |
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
| **Plaque d'essais ECS1/2** (Gotronic, code 12041) | Époxy FR4, 80 × 100 mm, **pastilles carrées séparées** au pas de 2,54 mm, non étamée. L'implantation en utilise 24 × 34 : la couper à **28 × 38 trous** (≈ 71 × 97 mm, deux trous de marge tout autour), à la scie à métaux, puis, dans chaque coin, percer à Ø 3,2 mm le trou de la 2e rangée et de la 2e colonne (celui du bord est trop près de la découpe) pour les entretoises M3. Trous de 1 mm : bons pour toutes les pattes, sauf peut-être celles des borniers KF301, plus grosses ; s'ils forcent, agrandir leurs 10 trous à Ø 1,2 mm. Frotter le cuivre (gomme abrasive) juste avant de souder. Moins cher pour en avoir deux : l'ECS1 de 100 × 160 mm (code 12046, 7,20 €), coupée en deux. À défaut, une plaque 7 × 10 cm double face générique, si elle a bien 24 × 34 trous | 1 | Gotronic 12041 | Reçoit toute l'électronique de commande | 5,90 € |
| **Barrettes femelles** au pas de 2,54 mm | Barrettes de 40 broches, à couper : 2 × 18 (Heltec), 1 × 10 (ADS1115), 2 × 8 (ESP32-C3) ; les ULN2003A vont sur des supports DIP | 2 barrettes de 40 | `female header 2.54mm 40 pin` | Modules démontables | 2 € |
| **Barrette mâle** au pas de 2,54 mm, double rangée | À couper : 2 × 4 broches | 1 | `male header 2x40 2.54mm` | J1 : bus I²C des deux wattmètres (3V3, GND, SDA, SCL pour chacun) | 1 € |
| **Borniers à vis KF301**, pas de 5,08 mm | 1 de 2 pôles (+ 1 de rechange) | 2 | `KF301 2P 5.08mm` | X1 (12 V : 2 pôles) | 1 € |
| **Borniers à vis au pas de 2,54 mm** (DG308 ou équivalent) | Fils AWG 26 à 18, 6 A ; un de 2 pôles, un de 3, trois de 5. Deux fois moins larges que les KF301 | 1 + 1 + 3 | `DG308 2.54mm screw terminal 2P`, `3P`, `5P` | X2 et X3 (moteurs, 5 pôles chacun), X4 (fin de course), X5 (Hall), X6 (capteur solaire) | 2 € |
| **Boîte de dérivation étanche IP55, 220 × 170 × 90 mm** — **déjà en ta possession** | Plastique clair, couvercle opaque à 4 vis, entrées de câble à découper. **À percer selon le plan** (README du cas terrestre, § 6 bis). Une autre boîte convient si elle fait au moins 200 × 150 × 85 mm à l'intérieur : changer alors ses cotes dans `scripts/generate_boite.py` et réimprimer les consoles | 1 | `junction box IP55 220x170` | Reçoit toute l'électronique : plaque, régulateur, wattmètres, batterie, fusibles. Vissée derrière le panneau, elle tourne avec la tête | déjà là |
| **Adhésif double face d'extérieur** (type VHB) | 19 à 25 mm de large | 1 rouleau | `VHB outdoor double sided tape 25mm` | Colle le régulateur au fond de la boîte, sans la percer | 5 € |
| **Colliers** de 2,5 mm et embases adhésives | | 20 + 6 | `cable ties 2.5mm`, `adhesive cable tie mount` | Attachent les câbles le long des bras, et les fils dans la boîte | 3 € |
| **Presse-étoupes PG7** étanches (IP68) | Pour câbles de Ø3 à 6,5 mm | 6 + 1 de rechange | `PG7 cable gland IP68` | Câbles de la tête : moteurs M1 et M2, fin de course, Hall, capteur solaire, panneau | 4 € |
| **Entretoises M3** de 6 mm et vis M3 × 6 | Nylon ou laiton | 6 + 6 | `M3 standoff 6mm` | Portent la plaque (4, collées sur le régulateur) et le SEN0291 (2, collées au fond de la boîte) | 2 € |
| **Aérateur à membrane** M12, IP67 | Laisse passer l'air, pas l'eau | 1 | `M12 vent plug IP67 breathable` | Évite la condensation dans la boîte fermée ; laisse sortir les gaz de la batterie | 2 € |
| **Mousse** et sachet de gel de silice | Une plaque de 10 mm d'épaisseur ; une bande adhésive de 1 mm | 1 + 1 + 1 | `foam sheet 10mm`, `foam tape 1mm`, `silica gel pack` | La plaque cale la batterie (1,9 kg) sous le couvercle ; la bande se met entre la boîte et ses consoles ; le gel absorbe l'humidité | 4 € |
| **Entretoises M2,5** de 6 mm et vis M2,5 × 6 | Nylon ou laiton | 4 + 4 | `M2.5 standoff 6mm` | Portent l'INA219B d'Adafruit (trous de 2,5 mm), collées au fond de la boîte | 2 € |
| Câble IPEX (U.FL) vers **traversée SMA femelle étanche** (avec joint), et antenne 868 MHz articulée à connecteur SMA | Environ 10 cm | 1 + 1 | `IPEX to SMA female bulkhead waterproof`, `868MHz SMA antenna` | Sort l'antenne de la boîte fermée (elle porte plus loin) ; à droite, rabattue vers le bas | 6 € |

Le câblage complet est sur le **schéma électrique**
([`Electronique/Schema_Electrique.pdf`](Electronique/Schema_Electrique.pdf), projet QElectroTech
`Electronique/Schema_Electrique.qet`) : 28BYJ-48 de 12 V, ULN2003 et ESP32-C3, sans TMC2209 ni MCP23017. Le brochage du Heltec V4, les 28BYJ-48 avec l'ESP32-C3 et les
bibliothèques sont décrits dans le [README du cas terrestre](Fichiers%203D%20%28CAO%29/Cas%20Terrestre%20%28d%C3%A9monstration%29/README.md), § 6. Le branchement du
capteur solaire est au § 7.

## 3. Visserie

Tout est **métrique à pas standard**. Prendre de l'**inox A2-70** (il ne rouille pas dehors),
sinon de l'acier zingué 8.8. La longueur d'une vis se mesure sous la tête, sauf pour une vis fraisée : hors tout. Les quantités sont
celles de la CAO, sans rechange. La même liste, à cocher : [`Liste-visserie.pdf`](Liste-visserie.pdf).

**Les gros efforts passent par des boulons M5 qui traversent les pièces** et serrent le plastique entre une tête et un écrou, pas par
des vis dans des inserts. Les vis M3 ne tiennent que de petites pièces.

| Vis (norme) | Qté | Où | Se visse dans | Clé |
|---|---|---|---|---|
| **M5 × 40 à tête fraisée** (ISO 10642) | 8 | Traversent l'éclisse, les bras ou la potence, et le moyeu | Écrou frein M5 pris dans le moyeu | 3 mm |
| **M5 × 25 à tête fraisée** (ISO 10642) | 4 | Bouts de l'éclisse sur les pieds des bras | Écrou frein M5 pris sous le bras | 3 mm |
| **M5 × 25 à tête bombée** (ISO 7380), **pas plus longues** | 20 | 4 par berceau, 4 par palier d'élévation, 4 au fond de la boîte de l'électronique, chacune sur une rondelle large | Écrou frein M5 pris dans le bras, la potence ou la console | 3 mm |
| **M5 × 40 CHC** (ISO 4762), **pas plus longues** | 2 | Serrent la base sur le manchon du trépied, une rondelle sous la tête et une sous l'écrou | Écrou frein M5 pris dans le mors | **4 mm** |
| **M5 × 60 CHC** (ISO 4762) | 4 | Consoles de la boîte de l'électronique, à travers les pieds des bras, une rondelle sous la tête | Écrou frein M5 glissé dans la console | **4 mm** |
| **M8 × 40 à tête hexagonale** (ISO 4017) | 1 | Axe d'élévation, côté du secteur denté | Écrou frein M8 | 13 mm |
| **M8 × 30 à tête hexagonale** (ISO 4017) | 1 | Axe d'élévation, l'autre côté | Écrou frein M8 | 13 mm |
| **M4 × 60 CHC** (ISO 4762) | 4 | Bague du moyeu, par-dessous : elles serrent le tube du moyeu sur toute sa hauteur | Écrou M4 pris dans le moyeu | 3 mm |
| **M4 × 12 à tête bombée** (ISO 7380) | 12 | Rallonges des barres du trépied, 4 par barre, tête dessus (§ 6) | Écrou frein M4, dans le creux du U | 2,5 mm |
| **M3 × 10 CHC** (ISO 4762) | 8 | Moteurs (4), capteur solaire (4) | Inserts longs (2), écrous M3 (6) | 2,5 mm |
| **M3 × 12 CHC** (ISO 4762) | 11 | Ferrures sur les grands côtés du cadre du panneau (4 + 4), fond du socle (3) | Écrou M3 posé dans le cadre (8), inserts longs (3) | 2,5 mm |
| **M3 × 8 CHC** (ISO 4762) | 2 | Support du fin de course sur le palier droit | Inserts courts | 2,5 mm |
| **M3 × 10 à tête fraisée** (ISO 10642) | 6 | Couronne d'azimut sur le socle, têtes affleurantes | Inserts courts | 2 mm |
| **M2 × 12** (tête cylindrique) | 2 | Micro-rupteur sur son support | Écrou M2 | selon la vis |

| Écrous et rondelles | Dimensions | Qté | Où |
|---|---|---|---|
| **Écrou frein M5** (DIN 985, Nylstop) | 8 mm sur plats, 5 mm d'épaisseur | 38 | Un par vis M5, noyé dans le plastique |
| **Écrou frein M8** (DIN 985) | 13 mm sur plats | 2 | Axe d'élévation |
| **Écrou frein M4** (DIN 985, Nylstop) | 7 mm sur plats, 5 mm d'épaisseur | 12 | Rallonges des barres du trépied |
| **Écrou M4** (ISO 4032) | 7 mm sur plats | 4 | Dessus du moyeu |
| **Écrou M3** (ISO 4032) | 5,5 mm sur plats | 14 | Cadre du panneau (10 : ferrures et capteur), moteurs (4) |
| **Écrou M2** | 4 mm sur plats | 2 | Micro-rupteur |
| **Rondelle large M5** (DIN 9021) | 5,3 × 15 × 1,2 mm | 20 | Sous les 20 vis à tête bombée |
| **Rondelle d'étanchéité M5** en caoutchouc (EPDM) | 5,3 × 15 × 1,5 mm environ | 4 | Dans la boîte de l'électronique, sous la rondelle large des 4 vis du fond |
| **Rondelle M5** (ISO 7089, DIN 125) | 5,3 × 10 × 1 mm | 8 | Serrage sur le trépied : sous la tête et sous l'écrou des 2 vis CHC × 40 (**pas de rondelle large ici** : elle n'entre pas). Consoles : sous la tête des 4 vis CHC × 60 |
| **Rondelle M4** (ISO 7089, DIN 125) | 4,3 × 9 × 0,8 mm | 12 | Rallonges des barres du trépied, sous les écrous |
| **Rondelle large M8** (DIN 9021) | 8,4 × 24 × 2 mm | 2 | Axe d'élévation, derrière la lèvre du palier |

**Serrage**
* **M5 : environ 2 N·m** (clé courte, sans forcer), en croix, en deux fois. L'écrou est pris dans son logement : il ne tourne pas.
* **Les deux M5 du trépied : 0,8 N·m seulement**, en alternance : pousser le bout de la clé comme pour soulever un kilo. Plus fort, on risque de
  fendre le manchon du trépied.
* **Les quatre M5 du fond de la boîte : doucement**, jusqu'à ce que la rondelle en caoutchouc s'écrase un peu. C'est du plastique mince.
* **M4 du moyeu : 1 N·m**, en croix. Elles mettent les couches du tube en compression : c'est ce qui l'empêche de se fendre.
* **M4 des barres du trépied : 1,5 N·m**, jusqu'à ce que le plat soit plaqué sous le dessus du U.
* **M8 de l'axe : 3 N·m environ**, jusqu'à ce que tout l'empilage soit serré. On serre la bague intérieure du 608, pas le plastique : le
  panneau doit rester libre.
* **M3 dans un insert ou sur le PETG : 0,5 N·m** (petit bras de la clé). Plus fort, la tête s'enfonce.
* **Frein-filet moyen (Loctite 243)** : vis des bagues d'arrêt, des accouplements, et vis M3 dans les inserts. Essuyer ce qui dépasse : il
  attaque le plastique.

**Clés** : six pans de 2, 2,5, 3 et 4 mm ; plates de 8 et 13 mm, douille de 7 mm (écrous dans le creux des barres du trépied) ; celle des bagues et des accouplements (2 à 2,5 mm selon la marque).

**Le plus simple** : un coffret CHC M3 inox (8, 10 et 12 mm), un lot de M5 × 25 bombées, un lot de M5 fraisées (25 et 40 mm), un sachet de
50 écrous frein M5, 25 rondelles larges M5, un sachet de M4 × 12 avec leurs écrous freins, et le reste à l'unité. Compter 28 à 38 € en tout.

## 3 bis. Inserts filetés à chaud (laiton)

Seulement **13** (la première tête en avait 32) :

| Insert | Qté | À chercher | Trou imprimé | Où |
|---|---|---|---|---|
| **M3 × 5,7 mm** (long, Ø extérieur ≈ 4,6 mm) | 5 | `M3 heat set insert 5.7mm` | Ø4,0 × 6,5 mm | 3 dans les piliers du socle (fond), 2 dans le boîtier du capteur solaire |
| **M3 × 3 mm** (court, même diamètre) | 8 | `M3 heat set insert 3mm` | Ø4,0 × 3,8 mm | 6 sur le dessus du socle (couronne), 2 sur le palier droit (support du fin de course) |

**Pose** : fer à souder à **220-250 °C** avec une pointe d'insert M3 (température à valider sur une chute). Poser l'insert sur la pointe,
l'engager droit, laisser le fer descendre sous son poids jusqu'à ce que l'insert affleure, retirer le fer, dresser avec une surface plane,
laisser refroidir une minute. Seul le palier **droit** reçoit ses 2 inserts.

## 4. Le cadre du panneau, à percer

Le panneau est le seul élément à usiner : **8 trous Ø3,4 dans les deux grands côtés** (356 mm ; 4 de chaque côté : à 15 mm de part et
d'autre du milieu, à 7 mm sous et 3 mm au-dessus du plan médian du cadre), pour les ferrures, et **2 trous Ø3,4 dans un petit côté**
(253 mm), pour l'équerre du capteur solaire. **Ce sont les mêmes trous que pour la première tête.** Le gabarit est la ferrure elle-même.
Les parois ne font que 1,5 mm : les écrous se posent **dans** le cadre, par le dos du panneau.

## 5. Consommables

| Article | Qté | À chercher | ≈ Prix |
|---|---|---|---|
| **Filament PETG 1,75 mm**, teinte claire | **2 bobines de 1 kg** : 1,4 kg utilisé, le reste pour l'éprouvette et les ratés | `PETG filament 1.75mm 1kg` | 20 € le kilo |
| **PETG noir** pour le boîtier du capteur solaire, qui doit être opaque | Environ 20 g | `black PETG filament` | — |
| **Graisse PTFE** (tiges et roues : **obligatoire** ; pas les roulements, graissés d'origine) | 1 tube | `PTFE grease` | 8 € |
| **Frein-filet moyen** (Loctite 243) | 1 | `Loctite 243` | 8 € |
| **Pointe d'insert M3** pour fer à souder | 1 | `heat set insert tip M3` | 5–8 € |
| Colle époxy ou colle chaude (photodiodes, capteur Hall, aimant) | 1 | `epoxy glue` | 3 € |

## 6. Élargir le trépied

Tel qu'il est vendu, le trépied a les pieds à 23 cm de l'axe : chargé, il bascule sur une pente de 6°. On rallonge ses trois barres pour les porter à **50 cm**. Il tient
alors **sans aucun lest** : plus de sacs de sable à acheter (README du cas terrestre, § 8).

| Article | Qté | Pour quoi | ≈ Prix |
|---|---|---|---|
| **Plat en aluminium**, 12 mm de large, 3 mm d'épaisseur au moins, 1 m | 1 | Trois morceaux de 25,5 cm, calés dans le U des barres. **Mesurer d'abord l'intérieur du U** au pied à coulisse (environ 14 mm d'après les photos) et prendre la largeur juste en dessous | 5 € |
| Vis M4 × 12, écrous freins et rondelles M4 | 12 de chaque | Quatre par barre (§ 3) | 3 € |
| Scie à métaux, foret de 4,5 mm, lime | — | Couper les barres et les plats, percer, casser les angles | — |

---

Le panneau est un **Velleman SOL10P** (Gotronic, réf. 27128, 36,50 €) : 10 W, 17,6 V et 0,61 A au point de puissance maximale, 21,8 V à
vide, 356 × 253 × 30 mm, 1,16 kg. C'est celui de la CAO. Sa sortie est sur cosses à souder : souder le câble souple 2 × AWG 20.

**Ordre de grandeur total** : environ **95 à 145 €** avec une alimentation secteur, capteur solaire compris, sans compter le trépied, le
panneau, la boîte, ni les deux wattmètres (déjà là). Pour la démonstration en extérieur, il faut ajouter 36 € pour le régulateur SOL10UC3 (la
batterie est fournie). **Estimation, pas un devis.**
