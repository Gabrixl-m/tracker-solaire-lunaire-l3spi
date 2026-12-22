# Carte des questions

Tout ce qui fabrique la page web « Carte des questions » : les images réalistes du tracker (cas lunaire et
cas terrestre), les questions avec leurs réponses, et la 3D du bouton « Naviguer ».

Les images, les textures et la 3D calculées (environ 15 Mo) ne sont pas dans le dépôt : elles se refont avec
`refaire.py`, et la page en ligne les contient déjà. Toutes les commandes se lancent depuis ce dossier.

## Changer une question ou un texte

1. Modifier [`page/donnees.js`](page/donnees.js). Une question s'écrit : libellé court, question, réponse, exemple.
2. `python refaire.py page`
3. `node essais/donnees.cjs` vérifie qu'il ne manque rien.

La page est dans `sortie/site/carte_des_questions.html`. Elle a besoin des dossiers `img/` et `nav/` à côté d'elle :
ceux de la page en ligne conviennent tant que les trackers n'ont pas changé.

Un nouveau thème demande aussi une ancre : le point de l'image finale qu'il montre. Ajouter `[x, y]` au même rang dans
`fin.anchors` ([`page/scenes.json`](page/scenes.json)) ; x et y vont de 0 à 1 depuis le coin en haut à gauche. Ajouter
aussi la pièce dans `TER_A` ou `LUN_A` ([`scene.py`](scene.py)) : l'ancre sera recalculée quand les images seront refaites.

## Refaire les images ou la 3D quand la CAO a changé

```bash
python refaire.py 3d ter --rapide    # essai en basse qualité, dans sortie_rapide/ : quelques minutes
python refaire.py images ter         # images du cas terrestre : 1 à 2 heures (cas lunaire : 20 minutes)
python refaire.py 3d ter             # 3D du cas terrestre : environ 45 minutes (cas lunaire : pareil)
python refaire.py tout               # tout, pour les deux cas
```

Durées mesurées sur 4 cœurs, sans carte graphique. Après une interruption, relancer la même commande avec `--reprendre`.
`--dire` montre les commandes sans les lancer. `lun` désigne le cas lunaire, `ter` le cas terrestre.

Il faut Linux (sous Windows : WSL, pas essayé), 16 Go de mémoire et 10 Go de disque :

```bash
# Python 3.11 obligatoire : Blender 4.2 ne s'installe pas avec un autre
pip install cadquery==2.8.0 bpy==4.2.0 numpy scipy pillow triangle
sudo apt install g++ libembree-dev libtbb-dev      # Embree 4 : Ubuntu 24.04 ou plus récent
# Node.js 20 ou plus récent : https://nodejs.org
```

## Comment ça marche

| Étape | Fichier | Ce qu'il fait |
|---|---|---|
| 1 | `maillages.py` | Prend les deux trackers dans la CAO du dépôt (`generate_tracker.py`, `generate_fourche.py`) et les découpe en triangles |
| 2 | `scene.py`, `matieres.py` | Construit la scène Blender : tracker, sol, herbe ou cailloux, montagnes, Soleil. Calcule les images de la page, ou complète la scène tout autour pour la 3D |
| 3 | `images.py` | Convertit les images pour le web et note où se trouve chaque pièce visée par un thème |
| 4 | `rendus_3d.py`, `grain.py` | Calcule le sol, le panorama à 360°, le ciel et les couleurs exactes de Blender |
| 5 | `preparer_cuisson.py`, `cuisson/` | Calcule la lumière reçue par chaque point du tracker et chaque brin d'herbe (C++ et Embree) |
| 6 | `emballer.py`, `nature.py`, `textures.py` | Range tout ça pour la page |
| 7 | `visionneuse/` | Le programme de la 3D (WebGL 2, sans moteur 3D tout fait) et la compression des données |
| 8 | `page.py`, `page/` | Assemble la page : mise en page (`tete.html`), questions (`donnees.js`), animations (`code.js`) |

`chemins.py` range les fichiers calculés. La 3D démarre exactement sur l'image finale : les étapes 2 et 4 partent
de la même scène, avec la même caméra.

## Vérifier la page

Les essais ouvrent la page dans un vrai navigateur et s'en servent comme un visiteur. Chaque ligne affiche « bon » ou
« ERREUR ». Il faut Playwright (`npm install -g playwright`, puis `npx playwright install chromium`) et un
`sortie/site/` complet.

```bash
node essais/donnees.cjs         # questions complètes, sans doublon, une pièce visée par thème
node essais/parcours.cjs ter    # Naviguer, tourner, zoomer, monter, revenir, lire une question (aussi : lun)
node essais/telephone.cjs ter   # les mêmes gestes au doigt
node essais/robustesse.cjs      # annulation, fichier absent, carte graphique perdue, touche Échap
```

Pour essayer un autre dossier : `CARTE_SORTIE=sortie_rapide node essais/parcours.cjs ter`. Pour comparer la 3D à Blender
sous un angle précis : `rendus_3d.py … vue`, `essais/cliche.cjs` et `essais/comparer.py`.

Pas encore fait : essayer la 3D sur un ordinateur et un téléphone équipés d'une vraie carte graphique. Les essais la
calculent sur le processeur.

## Images et bibliothèques venues d'ailleurs

| Quoi | Source | Licence |
|---|---|---|
| Lune (`page/img/lune_*.jpg`) | NASA / LRO, [SVS 4720](https://svs.gsfc.nasa.gov/4720) | domaine public |
| Terre (`page/img/terre_*.jpg`, images réduites) | [Solar System Scope](https://www.solarsystemscope.com/textures/) | CC BY 4.0 |
| [fflate](https://github.com/101arrowz/fflate), [meshoptimizer](https://github.com/zeux/meshoptimizer), [esbuild](https://esbuild.github.io) | npm | MIT |

Le reste est sous la licence du projet (voir le README à la racine).
