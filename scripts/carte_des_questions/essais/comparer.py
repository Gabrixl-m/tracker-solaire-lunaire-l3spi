"""Écart de couleur entre une photo de la page (cliche.cjs) et une vue de Blender (rendus_3d.py vue), zone par zone.

    python comparer.py page.png blender.png

Trois lignes de quatre zones : écart moyen en rouge, vert, bleu, sur 255. Le ciel n'est pas compté : Blender le laisse
transparent, c'est la page qui le dessine."""

import sys

import numpy as np
from PIL import Image

page, blender = (np.asarray(Image.open(f).convert("RGBA").resize((960, 540)), float) for f in sys.argv[1:3])
plein = blender[..., 3] > 250
ecart = page[..., :3] - blender[..., :3]
for y in range(3):
    ligne = []
    for x in range(4):
        z = (slice(y * 180, y * 180 + 180), slice(x * 240, x * 240 + 240))
        ligne.append("%4d %4d %4d" % tuple(np.round(ecart[z][plein[z]].mean(0))) if plein[z].mean() > 0.05 else "      ciel    ")
    print("  ".join(ligne))
print("écart moyen par pixel :", round(float(np.abs(ecart[plein]).mean()), 1))
