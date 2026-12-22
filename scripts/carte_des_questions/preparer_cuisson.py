"""Prépare l'entrée de cuisson/cuire.cpp : maillage dans le repère de la scène, couleurs, ciel et sol lumineux.

    python preparer_cuisson.py ter|lun

emballer.py et nature.py s'en servent aussi comme module (maillage V, N, m et matières des pièces)."""

import sys

import numpy as np

import chemins
import matieres

K = sys.argv[1]
LUN = K == "lun"
d = np.load(chemins.scene(K, "scene.npz"))
m = np.load(chemins.maillages(K + "_3d.npz"))
a = float(d["root_rot"])
c, s = np.cos(a), np.sin(a)


def monde(V, k=1.0):  # Y en haut, mm -> Z en haut, m, puis rotation de la scène
    x, y, z = V[:, 0] * k, -V[:, 2] * k, V[:, 1] * k
    return np.stack([c * x - s * y, s * x + c * y, z], 1).astype(np.float32)


V, N = monde(m["V"], 1e-3), monde(m["N"])


# les cellules (0,15 mm d'épaisseur) deviennent une image sur le stratifié : pas de lignes qui scintillent de loin
class _M(dict):
    pass


_i = [i for i, n in enumerate(m["noms"]) if str(n) == "Cellules_PV"]
_g = ~np.isin(m["part"], _i)
m = _M(V=m["V"], N=m["N"], F=m["F"][_g], part=m["part"][_g], noms=m["noms"])
MAT = dict(matieres.MATIERES, cellules=matieres.CELLULES)
BASE = {k: x["base"] for k, x in MAT.items()}
METAL = {k: float(x["metallic"]) for k, x in MAT.items()}
ROUGH = {k: float(x["rough"]) for k, x in MAT.items()}
cles = [matieres.matiere_de(str(n), LUN) for n in m["noms"]]
if __name__ == "__main__":
    props = np.array(
        [[*(np.array(BASE[k]) * (0.85 if METAL[k] > 0.5 else 1)), 2.0 if k == "cellules" else METAL[k]] for k in cles], np.float32
    )
    env = np.load(chemins.scene(K, "env.npy"))[..., :3].astype(np.float32)
    g = np.load(chemins.scene(K, "solB.npy" if LUN else "solH.npy"))[::-1]  # ligne 0 = y minimal
    r = g.shape[0] // 512
    al = g[..., 3:4]
    g = np.where(al > 0.5, g[..., :3], g[..., :3][al[..., 0] > 0.5].mean(0))
    if r > 1:
        g = g[: 512 * r, : 512 * r].reshape(512, r, 512, r, 3).mean((1, 3))
    hp = d["hp"]
    q = 6
    hp = hp.reshape(256, q, 256, q).mean((1, 3)).astype(np.float32)
    sunE = np.array([1.0, 0.985, 0.96]) * 5.0 if LUN else np.array([1.0, 0.80, 0.58]) * 4.2
    ref = 0.35 if LUN else 0.9
    with open(chemins.cuisson(K + "_in.bin"), "wb") as f:
        np.array([len(V), len(m["F"]), len(props), env.shape[1], env.shape[0], 512, 256, int(LUN)], np.int32).tofile(f)
        np.array([*d["sun"], *sunE, 7.0, float(d["hpL"]), ref], np.float32).tofile(f)
        V.tofile(f)
        N.tofile(f)
        m["F"].astype(np.int32).tofile(f)
        m["part"].astype(np.int32).tofile(f)
        props.tofile(f)
        env.tofile(f)
        g.astype(np.float32).tofile(f)
        hp.tofile(f)
    print(
        K,
        "sol moyen",
        g.mean((0, 1)).round(4),
        "max",
        g.max((0, 1)).round(3),
        "z min",
        V[:, 2].min(),
        "sol sous les pieds",
        hp[126:130, 126:130].mean(),
    )
