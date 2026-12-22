"""Grain du sol vu de près : une dalle de 60 cm qui se raccorde à elle-même, éclairée par le Soleil de la scène.

    python grain.py ter|lun

Poussière, petits cailloux et micro-cratères (Lune) ou terre (prairie), avec leurs ombres portées."""

import sys

import numpy as np
from PIL import Image

import chemins

K = sys.argv[1]
LUN = K == "lun"
sun = np.load(chemins.scene(K, "scene.npz"))["sun"]
n = 1024
T = 0.60
px = T / n
g = np.random.default_rng(3 if LUN else 4)
f = np.fft.fftfreq(n, 1 / n)
FX, FY = np.meshgrid(f, f)
R = np.hypot(FX, FY)
R[0, 0] = 1


def bruit(beta, f0, f1):  # bruit périodique, spectre en puissance entre deux fréquences (par dalle)
    A = R ** (-beta / 2) * np.exp(-((R / f1) ** 4)) * (1 - np.exp(-((R / f0) ** 2)))
    A[0, 0] = 0
    z = np.fft.ifft2(A * np.exp(2j * np.pi * g.random((n, n)))).real
    return z / z.std()


h = (0.0011 if LUN else 0.0009) * bruit(3.4, 5, 300) + (0.00016 if LUN else 0.00011) * bruit(1.2, 60, 420)
X, Y = np.meshgrid(np.arange(n), np.arange(n))
teinte = np.ones((n, n))


def poser(N, r0, r1, a, forme):
    for _ in range(N):
        r = min(r1, r0 * (1 - g.random()) ** (-1 / a))
        cx, cy = g.random(2) * n
        m = int(np.ceil(2.2 * r / px)) + 1
        ix = int(cx) + np.arange(-m, m + 1)
        iy = int(cy) + np.arange(-m, m + 1)
        jx, jy = np.meshgrid(ix, iy)
        dx, dy = (jx - cx) * px, (jy - cy) * px
        forme(r, dx, dy, np.ix_(iy % n, ix % n))


def cratere(r, dx, dy, w):
    q = np.hypot(dx, dy) / r
    p = g.uniform(0.10, 0.24) * r
    h[w] += np.where(q < 1, -p * (1 - q * q) + 0.25 * p * q**3, 0.25 * p * np.exp(-(((q - 1) / 0.35) ** 2))) * (q < 2.2)


def caillou(r, dx, dy, w):
    a = g.uniform(0, np.pi)
    e = g.uniform(0.6, 1)
    u = (dx * np.cos(a) + dy * np.sin(a)) / r
    v = (-dx * np.sin(a) + dy * np.cos(a)) / (r * e)
    q = np.abs(u) ** 2.4 + np.abs(v) ** 2.4
    b = np.where(q < 1, np.maximum(1 - q, 0) ** 0.42, 0) * r * g.uniform(0.45, 0.95)
    h[w] = np.where(b > 0, h[w].mean() * 0.5 + h[w] * 0.5 + b, h[w])
    teinte[w] = np.where(b > 0, g.uniform(0.75, 1.35), teinte[w])


if LUN:
    poser(520, 0.0025, 0.022, 1.6, cratere)
poser(3600 if LUN else 1500, 0.0007, 0.0055 if LUN else 0.006, 2.1, caillou)
gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px), (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px)
nz = 1 / np.sqrt(1 + gx * gx + gy * gy)
nl = np.maximum((-gx * sun[0] - gy * sun[1] + sun[2]) * nz, 0)
# ombres portées : on avance vers le Soleil
vis = np.ones((n, n))
s = sun[:2] / np.hypot(*sun[:2])
pente = sun[2] / np.hypot(*sun[:2]) * px
for k in range(1, 46):
    dx, dy = s * k
    i, j = int(np.floor(dx)), int(np.floor(dy))
    u, v = dx - i, dy - j
    r = lambda a, b: np.roll(h, (-b, -a), (0, 1))
    z = (r(i, j) * (1 - u) + r(i + 1, j) * u) * (1 - v) + (r(i, j + 1) * (1 - u) + r(i + 1, j + 1) * u) * v
    vis = np.minimum(vis, np.clip(1 - (z - h - k * pente) / (0.12 * px * np.sqrt(k)), 0, 1))
amb = 0.05 if LUN else 0.34
L = teinte * (nl * vis + amb)
L /= L.mean()
print(K, "contraste", L.std().round(3), np.percentile(L, [1, 50, 99]).round(2))
# ligne 0 = y minimal ; blanc = 2,4 fois la moyenne
Image.fromarray((np.clip(L / 2.4, 0, 1) * 255).astype(np.uint8)).save(chemins.cuisson(f"grain_{K}.png"))
