"""Images rendues par « scene.py images » -> images de la page (WebP), et page/scenes.json.

    python images.py lun|ter

Avec CARTE_SORTIE (essai), scenes.json va dans ce dossier et page/ ne bouge pas."""

import glob
import json
import os
import sys

from PIL import Image

import chemins


def convertir(source, cible, qualite, methode):
    Image.open(source).save(cible, quality=qualite, method=methode)
    return os.path.getsize(cible)


if __name__ == "__main__":
    k = sys.argv[1]
    print(
        "accueil",
        convertir(
            chemins.images(k, "hero.png"), chemins.site("img", "accueil_lune.webp" if k == "lun" else "accueil_terre.webp"), 82, 6
        ),
        "octets",
    )
    print("image finale", convertir(chemins.images(k, "fin.png"), chemins.site("img", k + "_fin.webp"), 80, 5), "octets")
    suite = sorted(glob.glob(chemins.images(k, "f_*.png")))
    t = [convertir(f, chemins.site("img", k + "_seq", f"{int(f[-8:-4]):02d}.webp"), 72, 5) for f in suite]
    print("mouvement de caméra", len(t), "images", sum(t), "octets")
    scenes = json.load(open(chemins.scenes_json()))
    info = json.load(open(chemins.images(k, "info.json")))
    scenes[0 if k == "lun" else 1] = {c: info[c] for c in ("seq", "fin") if c in info}
    json.dump(scenes, open(chemins.scenes_json(ecrire=True), "w"), separators=(",", ":"))
