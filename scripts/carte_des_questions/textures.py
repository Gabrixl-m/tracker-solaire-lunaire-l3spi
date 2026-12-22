"""Rendus Blender -> textures de la page (WebP), et réglages dans la fiche (après nature.py, avant visionneuse/emballer.mjs).

    python textures.py ter|lun

Il écrit sortie/site/nav/ : sol, grain, panorama en trois morceaux, cellules solaires."""

import json
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

import chemins

K = sys.argv[1]
B = chemins.scene(K)
W = os.path.dirname(chemins.site("nav", "-"))
LUN = K == "lun"
F = json.load(open(chemins.paquet(K, "fiche.json")))
srgb = lambda x: np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(np.maximum(x, 1e-9), 1 / 2.4) - 0.055)


def boucher(a):  # petit trou du maillage au centre : couleur de son pourtour
    a = np.asarray(a, np.float32)
    m = a[..., 3] < 0.5
    a = a[..., :3].copy()
    if m.any():
        y, x = np.nonzero(m)
        y0, y1, x0, x1 = y.min() - 6, y.max() + 7, x.min() - 6, x.max() + 7
        p = a[y0:y1, x0:x1]
        k = m[y0:y1, x0:x1]
        p[k] = p[~k].mean(0)
    return a


def sol(nom, src, L, q):
    a = boucher(np.load(f"{B}/{src}.npy", mmap_mode="r"))[::-1]
    k = float(np.percentile(a.max(-1), 99.95)) * 1.08
    im = Image.fromarray((srgb(np.clip(a / k, 0, 1)) * 255 + 0.5).astype(np.uint8))
    im.save(f"{W}/{K}_{nom}.webp", quality=q, method=5)
    print(
        nom,
        im.size,
        "échelle",
        round(k, 4),
        "moyenne",
        a[::4, ::4].mean((0, 1), dtype=np.float64).round(4),
        os.path.getsize(f"{W}/{K}_{nom}.webp") // 1024,
        "Ko",
    )
    return a, dict(L=L, k=k)


a, F["solA"] = sol("solA", "solA", 2.0, 80)
b, F["solB"] = sol("solB", "solB", 7.0, 76)
if not LUN:
    h = np.load(B + "/solH.npy")
    F["solB"]["teinte"] = float(h[..., :3].mean() / b.mean())
F["solmoy"] = b[::4, ::4].mean((0, 1), dtype=np.float64).tolist()
# ---- grain : dalle de 60 cm (grain.py)
Image.open(chemins.cuisson(f"grain_{K}.png")).save(f"{W}/{K}_grain.webp", quality=80, method=5)
# ---- panorama en trois morceaux, avec 16 pixels de recouvrement
p = Image.open(B + "/pano.png").convert("RGBA")
n = p.width // 3
g = np.asarray(p)
H = p.height
tw = 4096
bord = 16
ut = tw - 2 * bord
bas, haut = -16, 14
# Lune : lumière linéaire divisée par le renvoi du régolithe (vingt fois plus sombre à contre-jour), que la page remultiplie :
# pas de teinte ni d'escalier dans le sombre
if LUN:
    l = (
        np.asarray(Image.open(chemins.cuisson("lut.png")).convert("RGB"))[::-1]
        .reshape(48, 48, 48, 3)
        .transpose(1, 0, 2, 3)
        .astype(np.float32)
    )
    gris = l[np.arange(48), np.arange(48), np.arange(48)].mean(-1)
    gris = np.maximum.accumulate(gris + np.arange(48) * 1e-4)
    x = np.interp(g[..., :3].astype(np.float32).mean(-1), gris, np.arange(48))
    L = (2 ** (x / 47 * 16.5 - 12.47393) - 2**-12.47393).astype(np.float32)
    s_ = np.load(B + "/scene.npz")["sun"]
    lo = ((np.arange(p.width) + 0.5) / p.width - 0.5) * 2 * np.pi
    la = np.radians(haut - (np.arange(H) + 0.5) / H * (haut - bas))
    LA, LO = np.meshgrid(la, lo, indexing="ij")
    v = -np.stack([np.sin(LO) * np.cos(LA), np.cos(LO) * np.cos(LA), np.minimum(np.sin(LA), -0.01)], -1)
    t = v @ s_ - s_[2] * v[..., 2]
    t = np.where(t > 0, t / np.maximum(s_[2], v[..., 2]), t)
    ret = np.maximum(0.12, 1 + t).astype(np.float32)
    N_ = L / ret
    al = g[..., 3] > 128
    k = float(np.percentile(N_[al], 99.9)) * 1.05
    e = (srgb(np.clip(N_ / k, 0, 1)) * 255).astype(np.float32)
    F["pano_k"] = k
    c0 = np.median(b[::8, ::8], (0, 1)).astype(float)
    F["pano_c"] = (c0 / (c0 @ [0.2126, 0.7152, 0.0722])).round(4).tolist()
    del v, t, LA, LO
    print("panorama lunaire, échelle", round(k, 3))
    g = np.stack([e, e, e, g[..., 3].astype(np.float32)], -1)
else:
    g = g.astype(np.float32)
for i in range(3):
    ech = n / ut
    e_ = int(np.ceil(bord * ech)) + 2
    c = np.take(g, np.arange(i * n - e_, (i + 1) * n + e_), axis=1, mode="wrap")
    x0 = e_ - bord * ech
    pl = [Image.fromarray(c[..., q]).transform((tw, H), Image.AFFINE, (ech, 0, x0, 0, 1, 0), Image.BICUBIC) for q in range(4)]
    if H != 1024:
        pl = [q.resize((tw, 1024), Image.LANCZOS) for q in pl]
    q = np.clip(np.stack([np.asarray(z) for z in pl], -1) + 0.5, 0, 255).astype(np.uint8)
    # couleur prolongée sous la partie transparente : pas de liseré au bord des montagnes
    mm = q[..., 3] < 8
    ii = distance_transform_edt(mm, return_distances=False, return_indices=True)
    q[..., :3] = q[ii[0], ii[1], :3]
    q[mm, 3] = 0
    Image.fromarray(q).save(f"{W}/{K}_pano_{i}.webp", quality=84 if LUN else 80, method=5, exact=True)
    print("pano", i, os.path.getsize(f"{W}/{K}_pano_{i}.webp") // 1024, "Ko")
F["pano"] = dict(p=[0, 0, 1.5], b=[np.radians(-16), np.radians(14)])
F["anneau"] = [5.4, 6.9]  # au-delà de 5,4 à 6,9 m, le sol vient du panorama
if not os.path.exists(W + "/cellules.webp") or K == "ter":
    q = np.asarray(Image.open(B + "/cellules.png").convert("RGBA")).astype(np.float32) / 255
    a_ = q[..., 3:]
    lin = np.where(q[..., :3] <= 0.04045, q[..., :3] / 12.92, ((q[..., :3] + 0.055) / 1.055) ** 2.4)
    rub = np.clip((lin[..., 1:2] - 0.12) / 0.25, 0, 1) * a_
    d_ = lin * (1 - rub) * a_ + np.array([0.80, 0.81, 0.82]) * (1 - a_)  # rubans : métal (alpha), sans couleur diffuse
    Image.fromarray((np.concatenate([srgb(d_), rub], -1) * 255 + 0.5).astype(np.uint8)).save(
        W + "/cellules.webp", quality=88, method=5, exact=True
    )
json.dump(F, open(chemins.paquet(K, "fiche.json"), "w"))
