"""Range le tracker pour la page : maillage éclairé (sortie de cuisson/cuire), volume de distance, relief, matières, table de couleurs.

    python emballer.py ter|lun      puis nature.py, textures.py, et visionneuse/emballer.mjs qui compresse le tout

Le volume de distance empêche la caméra d'entrer dans les pièces, et dit quel point est sous le curseur."""

import json
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import chemins
import matieres
import preparer_cuisson as C

K = sys.argv[1]
LUN = K == "lun"
d = C.d
O = chemins.paquet(K)
flux = {}


def ecrire(nom, a, pas, mode):
    a.tofile(f"{O}/{nom}.bin")
    flux[nom] = dict(n=int(a.shape[0]), pas=pas, mode=mode)


# ---- tracker
b = open(chemins.cuisson(K + "_out.bin"), "rb")
nV, nF = np.fromfile(b, np.int32, 2)
P = np.fromfile(b, np.float32, nV * 3).reshape(-1, 3)
N = np.fromfile(b, np.float32, nV * 3).reshape(-1, 3)
F = np.fromfile(b, np.int32, nF * 3).reshape(-1, 3)
part = np.fromfile(b, np.int32, nF)
E = np.fromfile(b, np.float32, nV * 7).reshape(-1, 7)
# points noirs isolés (un sommet qui tombe dans une pièce voisine) : on prend la lumière des voisins
e_ = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
e_ = np.unique(np.sort(e_, 1), axis=0)
e_ = np.concatenate([e_, e_[:, ::-1]])
ao = E[:, 6]
h1 = ao.copy()
np.maximum.at(h1, e_[:, 0], ao[e_[:, 1]])
h2 = h1.copy()
np.maximum.at(h2, e_[:, 0], h1[e_[:, 1]])
h3 = h2.copy()
np.maximum.at(h3, e_[:, 0], h2[e_[:, 1]])
somb = (ao < 0.62 * h3) & (h3 > 0.3)
es = e_[somb[e_[:, 0]] & somb[e_[:, 1]]]
nc_, lab = connected_components(coo_matrix((np.ones(len(es)), (es[:, 0], es[:, 1])), shape=(nV, nV)), directed=False)
t_ = np.bincount(lab, somb, nc_)
iso = somb & (t_[lab] <= 7)
n_iso = int(iso.sum())
for _ in range(4):  # un petit îlot sombre se remplit depuis son bord
    bon = ~iso[e_[:, 1]] & iso[e_[:, 0]]
    nb_ = np.bincount(e_[bon, 0], minlength=nV)
    k_ = iso & (nb_ > 0)
    for c_ in range(7):
        E[k_, c_] = (np.bincount(e_[bon, 0], E[e_[bon, 1], c_], nV) / np.maximum(nb_, 1))[k_]
    iso = iso & ~k_
print("points isolés corrigés", n_iso, "îlots", len(np.unique(lab[somb & (t_[lab] <= 7)])))
cles = sorted(set(C.cles[p] for p in np.unique(part)))
mat = np.array([cles.index(C.cles[p]) if C.cles[p] in cles else 0 for p in range(len(C.cles))])
vm = np.zeros(nV, np.uint16)
vm[F.ravel()] = np.repeat(mat[part], 3)
lo, hi = P.min(0) - 1e-4, P.max(0) + 1e-4
q = np.zeros(nV, dtype=[("p", "<u2", 3), ("m", "<u2"), ("n", "<i2", 2), ("l", "u1", 4), ("b", "i1", 4)])
q["p"] = np.round((P - lo) / (hi - lo) * 65535)
q["m"] = vm
n = N / np.abs(N).sum(1, keepdims=True)
o = n[:, :2].copy()
neg = n[:, 2] < 0
sg = lambda x: np.where(x >= 0, 1.0, -1.0)
o[neg] = ((1 - np.abs(n[:, [1, 0]])) * sg(n[:, :2]))[neg]
q["n"] = np.round(o * 2047) * 16
lref = float(np.percentile(E[:, :3].max(1), 99.7)) * 1.15
q["l"][:, :3] = np.clip(np.round(np.sqrt(np.clip(E[:, :3] / lref, 0, 1)) * 255), 0, 255)
q["b"][:, :3] = np.round(np.clip(E[:, 3:6], -1, 1) * 127)
q["l"][:, 3] = np.round(np.clip(E[:, 6], 0, 1) * 255)
ecrire("som", q, 20, "v")
ecrire("tri", F.astype(np.uint32), 4, "i")
flux["tri"]["n"] = int(nF * 3)
# ---- volume de distance : la caméra ne peut pas entrer dans les pièces, et on sait quel point est sous le curseur
tri = P[F]
ar = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
g = np.random.default_rng(1)
k = g.choice(nF, 700000, p=ar / ar.sum())
u, v = g.random((2, len(k)))
f = u + v > 1
u[f], v[f] = 1 - u[f], 1 - v[f]
pts = tri[k, 0] + (tri[k, 1] - tri[k, 0]) * u[:, None] + (tri[k, 2] - tri[k, 0]) * v[:, None]
pts = np.vstack([pts, P])
h = 0.0125
mg = 0.17
a0 = lo - mg
dim = np.ceil((hi - lo + 2 * mg) / h).astype(int) + 1
df = (dim - 1) * 3 + 1
vx = np.ones(df, bool)
q_ = np.round((pts - a0) / (h / 3)).astype(int)
vx[q_[:, 0], q_[:, 1], q_[:, 2]] = False  # grille fine de 4 mm, puis un point sur trois
D = distance_transform_edt(vx)[::3, ::3, ::3] * h / 3
ecrire("dist", np.clip(np.round(D.transpose(2, 1, 0) * 1000), 0, 255).astype(np.uint8).ravel(), 1, "o")  # mm, z puis y puis x
# ---- relief
hp = d["hp"]
m = 384
hp2 = hp.reshape(m, 1536 // m, m, 1536 // m).mean((1, 3))
ecrire("hp", np.round(hp2 * 20000).astype(np.int16).ravel(), 2, "d2")
r = d["hlr"]
i = np.flatnonzero(r <= 1700)[::2]
hl = d["hl"][i][:, ::2]
ecrire("hl", np.round(hl * 500).astype(np.int16).ravel(), 2, "d2")
# ---- table de couleurs de Blender (48 x 48 x 48) : rouge le plus rapide, puis vert, puis bleu
a = np.asarray(Image.open(chemins.cuisson("lut.png")).convert("RGB"))[::-1]
a = a.reshape(48, 48, 48, 3).transpose(1, 0, 2, 3)  # (bleu, vert, rouge, 3)
ecrire("lut", a.reshape(-1, 3).T.copy().ravel(), 1, "o")
base = lambda k: [round(float(x), 4) for x in C.BASE[k]]
frame = d["frame"]
cad = np.load(chemins.scene(K, "cellules_cadre.npy"))
fiche = dict(
    kind=K,
    soleil=[round(float(x), 6) for x in d["sun"]],
    soleilE=[round(float(x), 4) for x in (np.array([1.0, 0.985, 0.96]) * 5.0 if LUN else np.array([1.0, 0.80, 0.58]) * 4.2)],
    cam=dict(az=float(d["a_cam1"]), d=float(d["d1"]), h=float(d["h1"]), hz=float(d["hz1"]), lens=float(d["lens1"])),
    boite=[lo.tolist(), hi.tolist()],
    lref=lref,
    mats=[dict(nom=k, base=base(k), metal=C.METAL[k], rug=C.ROUGH[k], coat=matieres.VERNIS.get(k, (0, 0))) for k in cles],
    cel=dict(o=frame[:3, 3].tolist(), e1=frame[:3, 0].tolist(), e2=frame[:3, 1].tolist(), cadre=cad.tolist()),
    dist=dict(o=a0.tolist(), h=h, dim=dim.tolist()),
    hp=dict(n=m, L=float(d["hpL"])),
    hl=dict(r=[round(float(x), 4) for x in r[i]], n=int(hl.shape[1])),
    flux=flux,
)
json.dump(fiche, open(f"{O}/fiche.json", "w"))
print(K, nV, "sommets", nF, "triangles", "matériaux", cles, "lref", round(lref, 3), "distance", dim, D.size)
