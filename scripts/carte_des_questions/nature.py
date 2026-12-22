"""Herbe, cailloux et lumière ambiante d'une scène, pour la page (après emballer.py).

    python nature.py ter|lun

Chaque brin d'herbe reçoit sa part de Soleil et de ciel à trois hauteurs (cuisson/cuire_herbe.cpp)."""

import json
import subprocess
import sys

import numpy as np

import chemins
import preparer_cuisson as C

K = sys.argv[1]
O = chemins.paquet(K)
LUN = K == "lun"
d = C.d
F = json.load(open(O + "/fiche.json"))
flux = F["flux"]
g = np.random.default_rng(5)


def ecrire(nom, a, pas, mode):
    a.tofile(f"{O}/{nom}.bin")
    flux[nom] = dict(n=int(a.shape[0]), pas=pas, mode=mode)


def decompose(M):  # (n,3,4) -> position, angles, échelle, échelle en z
    A = M[:, :, :3]
    s = np.linalg.norm(A[:, :, 0], axis=1)
    sz = np.linalg.norm(A[:, :, 2], axis=1)
    R = A / np.stack([s, s, sz], 1)[:, None, :]
    return (
        M[:, :, 3],
        np.stack(
            [np.arctan2(R[:, 2, 1], R[:, 2, 2]), -np.arcsin(np.clip(R[:, 2, 0], -1, 1)), np.arctan2(R[:, 1, 0], R[:, 0, 0])], 1
        ),
        s,
        sz,
    )


def pose16(M, L, smax):  # 8 entiers de 16 bits par objet
    p, a, s, sz = decompose(M)
    q = np.concatenate([p[:, :2] / L, p[:, 2:] / 4.0, a / np.pi, (s / smax)[:, None], (sz / smax)[:, None]], 1)
    assert np.abs(q).max() <= 1.0001, np.abs(q).max(0)
    return np.round(np.clip(q, -1, 1) * 32767).astype(np.int16)


def decoupe(xy, anneaux):  # morceaux : anneaux et secteurs, pour n'afficher que ce qui est dans le champ
    r = np.hypot(*xy.T)
    a = np.arctan2(xy[:, 1], xy[:, 0])
    k = np.zeros(len(r), int)
    base = 0
    for r0, r1, n in anneaux:
        f = (r >= r0) & (r < r1)
        k[f] = base + np.floor((a[f] + np.pi) / (2 * np.pi) * n).astype(int) % n
        base += n
    return k


# ---- cailloux
RM = d["rocs_m"]
r = np.hypot(RM[:, 0, 3], RM[:, 1, 3])
R_ = d["rocs_R"]
f = r < 9 if not LUN else (r < 9) | ((R_ >= 0.045) & (r < 60))
M, T, Rr, r = RM[f], d["rocs_t"][f], R_[f], r[f]
v = d["rocs_v"]
fa = d["rocs_f"]
niv = np.where((Rr / np.maximum(r, 1) > 0.02) & (r < 6), 0, np.where(Rr / np.maximum(r, 1) > 0.006, 1, 2))
o = np.lexsort((r, T, niv))
M, T, niv = M[o], T[o], niv[o]
nv = v.shape[1]
vm = float(np.abs(v).max())
ecrire("roc_v", np.round(v / vm * 32767).astype(np.int16).ravel(), 2, "b2")
ecrire("roc_f", fa.astype(np.uint16).ravel(), 2, "roc")
ecrire("roc_i", pose16(M, 60.0 if LUN else 9.0, 3.0 if LUN else 1.5).ravel(), 2, "b8")
lots = []
i = 0
while i < len(T):
    j = i
    while j < len(T) and T[j] == T[i] and niv[j] == niv[i]:
        j += 1
    lots.append([int(niv[i]), int(T[i]), i, j - i])
    i = j
F["rocs"] = dict(
    n=len(T),
    nv=nv,
    vm=vm,
    L=60.0 if LUN else 9.0,
    s=3.0 if LUN else 1.5,
    lots=lots,
    c=[[0.10, 0.098, 0.094], [0.24, 0.235, 0.225]] if LUN else [[0.025, 0.024, 0.024], [0.07, 0.065, 0.06]],
)
print("cailloux", len(T), "niveaux", np.bincount(niv), "sommets", nv, "triangles par caillou", len(fa))
# ---- herbe
if not LUN:
    RMAX = 14.5
    TM = d["touffes_m"]
    Tt = d["touffes_t"]
    rt = np.hypot(TM[:, 0, 3], TM[:, 1, 3])
    f = rt < RMAX
    AN = [(0, 1.2, 6), (1.2, 2.6, 10), (2.6, 4.2, 14), (4.2, 6.2, 18), (6.2, 8.6, 22), (8.6, 11.3, 26), (11.3, 14.5, 30)]
    M, T = TM[f], Tt[f]
    k = decoupe(M[:, :2, 3], AN)
    o = np.lexsort((g.random(len(k)), k))
    M, T, k = M[o], T[o], k[o]
    defs = []
    for i in range(12):
        V = d[f"tv{i}"].reshape(-1, 6, 2, 3)
        c = V.mean(2)
        u = d[f"tr{i}"].reshape(-1, 12)[:, 0]
        c0, c2, c5 = c[:, 0], c[:, 2], c[:, 5]
        Q = (c5 - c0 - (c2 - c0) / 0.4) / 0.6
        U = c5 - c0 - Q
        W = V[:, 0, 1] - V[:, 0, 0]
        defs.append(np.concatenate([c0[:, :2], U[:, 2:], Q, W[:, :2], u[:, None]], 1))
    nb = np.array([len(x) for x in defs])
    deb = np.concatenate([[0], np.cumsum(nb)])
    br = []
    for m_, t in zip(M, T):
        D = defs[t]
        A = m_[:, :3]
        b = np.c_[D[:, :2], np.zeros(len(D))] @ A.T + m_[:, 3]
        U = np.c_[np.zeros((len(D), 2)), D[:, 2]] @ A.T
        Q = D[:, 3:6] @ A.T
        br.append(np.c_[b, U, Q])
    br = np.vstack(br).astype(np.float32)
    # occulteurs : toutes les touffes à moins de 16 m, le tracker, le sol
    tm = TM[rt < 16.5]
    tt = Tt[rt < 16.5]
    hp = d["hp"].reshape(256, 6, 256, 6).mean((1, 3))
    L = float(d["hpL"])
    q = ((np.arange(256) + 0.5) / 256 * 2 - 1) * L
    X, Y = np.meshgrid(q, q)
    HV = np.stack([X.ravel(), Y.ravel(), hp.ravel() - 0.006], 1).astype(np.float32)
    a = (np.arange(255)[:, None] * 256 + np.arange(255)).ravel()
    HF = np.concatenate([np.c_[a, a + 1, a + 257], np.c_[a, a + 257, a + 256]]).astype(np.int32)
    with open(chemins.cuisson("herbe_in.bin"), "wb") as w:
        np.array([12, len(tm), len(br), len(C.V), len(C.m["F"]), len(HV), len(HF), 0], np.int32).tofile(w)
        d["sun"].astype(np.float32).tofile(w)
        for i in range(12):
            V = d[f"tv{i}"].astype(np.float32)
            Fq = d[f"tf{i}"]
            Ft = np.concatenate([Fq[:, [0, 1, 2]], Fq[:, [0, 2, 3]]]).astype(np.int32)
            np.array([len(V), len(Ft)], np.int32).tofile(w)
            V.tofile(w)
            Ft.tofile(w)
        tt.astype(np.int32).tofile(w)
        tm.astype(np.float32).tofile(w)
        C.V.tofile(w)
        C.m["F"].astype(np.int32).tofile(w)
        HV.tofile(w)
        HF.tofile(w)
        br.tofile(w)
    subprocess.run(
        [chemins.cuisson("cuire_herbe"), chemins.cuisson("herbe_in.bin"), chemins.cuisson("herbe_out.bin")], check=True
    )
    lum = np.fromfile(chemins.cuisson("herbe_out.bin"), np.uint8).reshape(-1, 6)
    print("Soleil moyen", (lum[:, :3].mean(0) / 15).round(2), "ciel", (lum[:, 3:].mean(0) / 15).round(2))
    ecrire(
        "hb_l",
        np.stack([lum[:, 0] | lum[:, 1] << 4, lum[:, 2] | lum[:, 3] << 4, lum[:, 4] | lum[:, 5] << 4], 1)
        .astype(np.uint8)
        .T.ravel(),
        1,
        "x",
    )
    ecrire("hb_t", T.astype(np.uint8), 1, "x")
    ecrire("hb_i", pose16(M, RMAX, 2.0).ravel(), 2, "b8")
    ecrire("hb_d", np.vstack(defs).astype(np.float32).ravel(), 4, "x")
    nbt = nb[T]
    cum = np.concatenate([[0], np.cumsum(nbt)])
    ch = []
    for c in range(k.max() + 1):
        i = np.flatnonzero(k == c)
        if len(i):
            p = M[i][:, :, 3]
            lo, hi = p.min(0), p.max(0)
            m_ = (lo + hi) / 2
            m_[2] += 0.1
            ch.append(
                [
                    int(cum[i[0]]),
                    int(cum[i[-1] + 1] - cum[i[0]]),
                    *np.round(m_, 3).tolist(),
                    round(float(np.linalg.norm(hi - lo) / 2 + 0.3), 3),
                ]
            )
    F["herbe"] = dict(n=len(br), L=RMAX, s=2.0, deb=deb.tolist(), lots=ch)
    print("brins", len(br), "touffes", len(T), "morceaux", len(ch))
# ---- lumière ambiante selon la direction : ajustement c0 + c1.n
env = np.load(chemins.scene(K, "env.npy"))[..., :3]
H, W = env.shape[:2]
la = (0.5 - (np.arange(H) + 0.5) / H) * np.pi
lo_ = ((np.arange(W) + 0.5) / W - 0.5) * 2 * np.pi
q = 8
e = env.reshape(H // q, q, W // q, q, 3).mean((1, 3))
la, lo_ = la.reshape(-1, q).mean(1), lo_.reshape(-1, q).mean(1)
LA, LO = np.meshgrid(la, lo_, indexing="ij")
D = np.stack([np.sin(LO) * np.cos(LA), np.cos(LO) * np.cos(LA), np.sin(LA)], -1)
w = np.cos(LA) * (np.pi / len(la)) * (2 * np.pi / len(lo_))
b = open(chemins.cuisson(K + "_in.bin"), "rb")
h = np.fromfile(b, np.int32, 8)
np.fromfile(b, np.float32, 9)
b.seek(12 * h[0] * 2 + 12 * h[1] + 4 * h[1] + 16 * h[2] + 12 * h[3] * h[4], 1)
gr = np.fromfile(b, np.float32, 512 * 512 * 3).reshape(512, 512, 3)
sol = gr.mean((0, 1))
F["solmoy"] = sol.tolist()
Lr = e.copy()
ba = D[..., 2] < 0
s = d["sun"]
t_ = -(D @ s) + s[2] * D[..., 2]
ret = np.maximum(0, 1 + np.where(t_ > 0, t_ / np.maximum(s[2], -D[..., 2]), t_)) if LUN else np.ones_like(t_)
Lr[ba] = (sol * ret[..., None])[ba]
n = g.normal(size=(400, 3))
n /= np.linalg.norm(n, axis=1, keepdims=True)
Mn = np.stack([(np.maximum(D @ x, 0)[..., None] * w[..., None] * Lr).sum((0, 1)) / np.pi for x in n])
A = np.c_[np.ones(400), n]
c = np.linalg.lstsq(A, Mn, rcond=None)[0]
F["sh"] = np.round(c, 5).tolist()
print("ambiance", c.round(3).tolist(), "sol moyen", sol.round(3))
# ---- ciel reflété : celui de Blender pour les rayons réfléchis (atténué à 20 %), préfiltré pour six rugosités
RUG = [0.0, 0.15, 0.3, 0.5, 0.75, 1.0]
hh, ww = 32, 64
if LUN:
    R6 = np.full((6, hh, ww, 3), 0.0022, np.float32)
else:
    m = 4
    e = env.reshape(H // m, m, W // m, m, 3).mean((1, 3)) * 0.2
    h_, w_ = e.shape[:2]
    la = (0.5 - (np.arange(h_) + 0.5) / h_) * np.pi
    lo2 = ((np.arange(w_) + 0.5) / w_ - 0.5) * 2 * np.pi
    LA, LO = np.meshgrid(la, lo2, indexing="ij")
    ok = LA > 0.005
    Di = np.stack([np.sin(LO) * np.cos(LA), np.cos(LO) * np.cos(LA), np.sin(LA)], -1)[ok].astype(np.float32)
    Li = e[ok].astype(np.float32)
    wi = np.cos(LA)[ok].astype(np.float32)
    la = (0.5 - (np.arange(hh) + 0.5) / hh) * np.pi
    lo2 = ((np.arange(ww) + 0.5) / ww - 0.5) * 2 * np.pi
    LA, LO = np.meshgrid(la, lo2, indexing="ij")
    Do = np.stack([np.sin(LO) * np.cos(LA), np.cos(LO) * np.cos(LA), np.sin(LA)], -1).reshape(-1, 3).astype(np.float32)
    Do[:, 2] = np.maximum(Do[:, 2], 0.02)
    Do /= np.linalg.norm(Do, axis=1, keepdims=True)
    R6 = []
    for r_ in RUG:
        al = max(r_ * r_, 0.012)
        c_ = np.maximum(Do @ Di.T, 0)
        nh2 = (1 + c_) / 2
        dd = nh2 * (al * al - 1) + 1
        w2 = wi * c_ / (dd * dd)
        R6.append((w2 @ Li / w2.sum(1, keepdims=True)).reshape(hh, ww, 3))
    R6 = np.stack(R6)
ecrire("cielr", np.concatenate([R6, np.ones_like(R6[..., :1])], -1).astype(np.float16).view(np.int16).reshape(-1), 2, "x")
F["cielr"] = dict(l=ww, h=hh, r=RUG)
print("ciel reflété : haut", R6[0][4].mean(0).round(3), "horizon", R6[0][15].mean(0).round(3), "max", R6.max().round(2))
json.dump(F, open(O + "/fiche.json", "w"))
