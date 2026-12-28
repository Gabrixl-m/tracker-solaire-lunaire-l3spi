#!/usr/bin/env python3
"""Étude statique « poids + vent » du cahier des charges L3, sur les pièces de generate_fourche.py (gmsh et CalculiX).

  1. toute la structure, collée là où elle est boulonnée : poids de tout ce qui tourne, boîte de l'électronique comprise, et vent de face sur le
     panneau vertical : sans vent, à 5 m/s (cahier des charges) et à 20 m/s ; la boîte est derrière le panneau, elle ne prend pas ce vent-là ;
  2. le moyeu seul, la pièce la plus chargée : plein et d'une seule matière, c'est l'étude à refaire dans SolidWorks pour comparer les
     deux logiciels ; puis comme il est imprimé (paroi pleine, cœur à 40 %).

Matière et limites de scripts/verification_casse.py. Tout est calculé, rien n'est mesuré.
Écrit « docs (extra)/verification_moteurs/ » : poids_et_vent.csv et poids_et_vent.png.
Utilisation : python scripts/dossier_l3/poids_et_vent.py      (environ 3 minutes, dont la construction de la CAO)"""
import csv
import math
import os
import sys

import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ICI, os.path.dirname(ICI)]
import generate_fourche as F
import generate_tracker as G
import verification_casse as C
import verification_moteurs as VM

RHO_AIR, CX = 1.2, 1.2                          # comme generate_demo_trepied.py
S_PANNEAU = 0.356 * 0.253                       # m²
S_TETE = 0.012 * 1.1                            # m² x Cx : prise au vent des bras et des blocs moteurs
VENTS = (5, 20)
MAILLE_MOYEU = 3.0                              # mm ; avec 2 mm, les contraintes maximales baissent de 2 à 14 % et le calcul dure cinq fois plus longtemps
g = VM.PESANTEUR
VISSERIE = 1.29                                 # vis, écrous et roulements de la structure, comptés en alourdissant ses pièces (881 g pour 683 g de plastique)


def vent(v):
    """Poussée du vent (N) : sur le panneau face au vent, et sur la tête."""
    q = 0.5 * RHO_AIR * v * v
    return q * CX * S_PANNEAU, q * S_TETE


def peser():
    """{sous-ensemble : (kg, x, y, z du centre de gravité en mm)}, panneau vertical, pièces imprimées à leur vraie masse."""
    d = {}
    for chemin, k, m, *c in VM.masses(G.flatten(F.assembler(0.0, 0.0)), G.part_key, G.PARTS):
        nom = [p for p in chemin.split("/") if p.startswith("SA_")][-1]
        nom = {"SA_Cadre": "bascule", "SA_Panneau": "bascule", "SA_Bloc_Azimut": "bloc azimut", "SA_Bloc_Elevation": "bloc élévation", "SA_Boite": "boîte", "SA_Tete_Orientable": "structure"}.get(nom, "fixe")
        d.setdefault(nom, []).append([F.MASSE_IMPRIMEE.get(k, m) / 1000, *c])
    r = {}
    for nom, l in d.items():
        a = np.array(l)
        r[nom] = (a[:, 0].sum(), *(a[:, 0] @ a[:, 1:] / a[:, 0].sum()))
    return r


def peau(nom):
    """Triangles de la surface extérieure du maillage écrit par calculer()."""
    q, lire = [], False
    for l in open(os.path.join(C.TMP, nom + ".inp")):
        if l.startswith("*"):
            lire = l.startswith("*ELEMENT")
        elif lire:
            q.append([int(x) for x in l.split(",")[1:5]])
    q = np.array(q)
    faces = np.concatenate([q[:, [1, 2, 3]], q[:, [0, 3, 2]], q[:, [0, 1, 3]], q[:, [0, 2, 1]]])
    _u, premier, nombre = np.unique(np.sort(faces, axis=1), axis=0, return_index=True, return_counts=True)
    return faces[premier[nombre == 1]]


# ---------------------------------------------------------------------------
# 1. TOUTE LA STRUCTURE

def structure(masses):
    (corps, cales), h = C.corps_structure(), np.hypot
    zt, ze, r608 = F.ZT, F.ZT - F.C, F.D608 / 2
    tube = lambda x, y, z: [((np.abs(h(x, y) - (30 + G.AJ["moyeu"]) / 2) < 0.05) & (((z > F.Z_BAS - 0.01) & (z < F.Z_BAS + 7.01)) | ((z > 57.99) & (z < 65.01))), (1, 1, 1))]
    axe = lambda sg, x, y, z: (np.abs(h(y, z - zt) - r608) < 0.06) & ((x > F.XD - 10.51) & (x < F.XD - 3.49) if sg > 0 else (x > F.XG + 3.49) & (x < F.XG + 10.51))
    joue = lambda s, x, y, z: (np.abs(h(x - F.XS, z - ze) - F.D6800 / 2) < 0.06) & (s * y > F.U0 - 0.01) & (s * y < F.U0 + 5.11)
    p_bascule, p_az = masses["bascule"][0] * g, masses["bloc azimut"][0] * g
    boite = C.coffret(masses["boîte"][0] * g, -20 - masses["boîte"][2])                          # la boîte, son contenu et ses consoles, sur les pieds des bras
    p_el = masses["bloc élévation"][0] * g - F.MASSE_IMPRIMEE["Berceau"] / 1000 * g              # le berceau d'élévation est dans le calcul

    def charge(v):
        f = sum(vent(v))
        ft = (0.05 + VM.VENT_10["élévation"] * (v / 10) ** 2) / F.RP * 1000                      # N sur la denture : câbles et frottements, puis le vent
        fr = ft * math.tan(F.ALPHA)
        return lambda x, y, z: [(axe(1, x, y, z), (0, -f / 2 - ft, -p_bascule / 2 + fr)), (axe(-1, x, y, z), (0, -f / 2, -p_bascule / 2)),
                                (joue(1, x, y, z), (0, ft, (-fr - p_el) / 2)), (joue(-1, x, y, z), (0, 0, (-fr - p_el) / 2)),
                                ((np.abs(z - F.ZP[0]) < 0.02) & (y < -50) & (y > -88) & (np.abs(x) < 20), (0, 0, -p_az))] + boite(x, y, z)
    cas = {f"structure, {v} m/s": charge(v) for v in (0, *VENTS)}
    X, noeuds, touches, r = C.calculer("poids_et_vent", [(f, c if creuse else None) for _n, f, c, creuse in corps], 5.0, tube, cas, pesanteur={k: g * 1000 * VISSERIE for k in cas})
    ecartes = touches | set(map(int, np.nonzero(np.any([C.bord_colle(X, c) for c in cales], axis=0))[0]))
    m_axe, lignes = axe(1, *X.T), []
    for nom, (U, S) in r.items():
        u = float(np.linalg.norm(np.mean([U[n][:3] for n in map(int, np.nonzero(m_axe)[0]) if n in U], axis=0)))
        for i, ns in noeuds.items():
            n, (piece, _f, couches, _c) = [n for n in ns if n in S and n not in ecartes], corps[i]
            if piece != "cale":
                lignes.append((nom, piece, C.maximum(C.von_mises(S[k]) for k in n), C.maximum(float(S[k][couches]) for k in n), u))
    return lignes, (X, peau("poids_et_vent"), {k: C.von_mises(s) for k, s in r["structure, 5 m/s"][1].items()})


# ---------------------------------------------------------------------------
# 2. LE MOYEU SEUL

def moyeu(masses):
    forme, r_tube = G.PARTS["Moyeu"][0].val(), (30 + G.AJ["moyeu"]) / 2
    tourne = [masses[k] for k in ("bascule", "bloc azimut", "bloc élévation", "boîte", "structure")]
    m = sum(t[0] for t in tourne) - F.MASSE_IMPRIMEE["Moyeu"] / 1000
    cx, cy = (sum(t[0] * t[i] for t in tourne) / m for i in (1, 2))                              # le moyeu, centré, ne compte pas
    appui = lambda x, y, z: [((np.abs(np.hypot(x, y) - r_tube) < 0.05) & ((z < F.Z_BAS + 7.01) | ((z > 57.99) & (z < 65.01))), (1, 1, 1))]

    def charge(v):
        """Poids et vent ramenés sur la face du dessus, comme une « charge distante » : un effort par quart de face, de même somme et de mêmes moments."""
        f, bras = sum(vent(v)), F.ZT - F.ZP[0]

        def efforts(x, y, z):
            quarts = [(np.abs(z - F.ZP[0]) < 0.02) & (sx * x >= 0) & (sy * y > 0) for sx in (-1, 1) for sy in (-1, 1)]
            A = np.array([[1.0, x[q].mean(), y[q].mean()] for q in quarts]).T
            fz = A.T @ np.linalg.solve(A @ A.T, [-m * g, -m * g * cx, -m * g * cy + f * bras])
            n = sum(q.sum() for q in quarts)
            return [(q, (0, -f * q.sum() / n, fi)) for q, fi in zip(quarts, fz)]
        return efforts
    cas, lignes = {f"{v} m/s": charge(v) for v in VENTS}, []
    for nom, couches in (("moyeu seul, plein", None), ("moyeu seul, comme imprimé", 2)):
        X, _n, touches, r = C.calculer("moyeu_" + ("plein" if couches is None else "imprime"), [(forme, couches)], MAILLE_MOYEU, appui, cas)
        haut = np.abs(X[:, 2] - F.ZP[0]) < 0.02
        for k, (U, S) in r.items():
            libres = [n for n in S if n not in touches]
            u = float(np.linalg.norm(np.mean([U[n][:3] for n in map(int, np.nonzero(haut)[0]) if n in U], axis=0)))
            lignes.append((f"{nom}, {k}", "moyeu", C.maximum(C.von_mises(S[n]) for n in libres), C.maximum(float(S[n][2]) for n in libres), u))
        if couches is None:
            champ = (X, peau("moyeu_plein"), {n: C.von_mises(s) for n, s in r["5 m/s"][1].items()})
    return lignes, champ, dict(masse=m, x=cx, y=cy, poids=m * g, bras=F.ZT - F.ZP[0], vents={v: sum(vent(v)) for v in VENTS})


# ---------------------------------------------------------------------------
# IMAGE ET TABLEAU

def rendre(champ, regard, haut=(0, 0, 1), largeur=1500):
    """Image (hauteur, largeur) de la contrainte en surface, et le masque des arêtes à tracer en sombre."""
    X, tri, val = champ
    d = np.array(regard, float) / np.linalg.norm(regard)
    x = np.cross(haut, d)
    x /= np.linalg.norm(x)
    n = np.cross(X[tri[:, 1]] - X[tri[:, 0]], X[tri[:, 2]] - X[tri[:, 0]])
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    garde = n @ d > 1e-6
    tri, n = tri[garde], n[garde]
    P = np.stack([X @ x, X @ np.cross(d, x), X @ d], axis=1)
    lo, hi = P[np.unique(tri)][:, :2].min(0), P[np.unique(tri)][:, :2].max(0)
    k = (largeur - 40) / (hi[0] - lo[0])
    P[:, :2] = (P[:, :2] - lo) * k + 20
    H = int((hi[1] - lo[1]) * k + 40)
    V = np.array([val.get(i, 0.0) for i in range(len(X))])
    prof, image, normale = np.full((H, largeur), -np.inf), np.full((H, largeur), np.nan), np.zeros((H, largeur, 3))
    for t, nt in zip(tri, n):
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = P[t]
        aire = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if aire < 1e-9:
            continue
        x0, x1, y0, y1 = int(min(ax, bx, cx)), int(max(ax, bx, cx)) + 1, int(min(ay, by, cy)), int(max(ay, by, cy)) + 1
        u, v = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        b = ((u - ax) * (cy - ay) - (cx - ax) * (v - ay)) / aire
        c = ((bx - ax) * (v - ay) - (u - ax) * (by - ay)) / aire
        a = 1 - b - c
        z = a * az + b * bz + c * cz
        ici = (a > -1e-3) & (b > -1e-3) & (c > -1e-3) & (z > prof[v, u])
        prof[v[ici], u[ici]] = z[ici]
        image[v[ici], u[ici]] = (a * V[t[0]] + b * V[t[1]] + c * V[t[2]])[ici]
        normale[v[ici], u[ici]] = nt
    arete = np.zeros((H, largeur), bool)
    for dy, dx in ((0, 1), (1, 0)):
        p, q = (slice(0, H - dy), slice(0, largeur - dx)), (slice(dy, H), slice(dx, largeur))
        dedans = np.isfinite(prof[p]), np.isfinite(prof[q])
        with np.errstate(invalid="ignore"):
            saut = (np.einsum("ijk,ijk->ij", normale[p], normale[q]) < 0.86) | (np.abs(prof[p] - prof[q]) > 4.0)
        saut = (saut & dedans[0] & dedans[1]) | (dedans[0] != dedans[1])
        arete[p] |= saut
        arete[q] |= saut
    return image[::-1], arete[::-1]


def figure(champs):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    teinte = LinearSegmentedColormap.from_list("contrainte", ["#eef3fa", "#9dbfe6", "#4a84c4", "#1f4e8c", "#0b2447"])
    fig, axes = plt.subplots(1, 2, figsize=(10, 5.4), gridspec_kw=dict(width_ratios=[1.25, 1]))
    for ax, (titre, champ, regard) in zip(axes, champs):
        image, arete = rendre(champ, regard)
        p = ax.imshow(image, cmap=teinte, vmin=0, vmax=2.5, interpolation="nearest")
        ax.imshow(np.where(arete[..., None], np.array([0.1, 0.1, 0.12, 0.9]), 0.0), interpolation="antialiased")
        ax.set_title(titre, loc="left", fontsize=10.5, fontweight="bold", color=VM.ENCRE)
        ax.axis("off")
    barre = fig.colorbar(p, ax=axes, orientation="horizontal", fraction=0.045, pad=0.04, extend="max", ticks=[0, 0.5, 1, 1.5, 2, 2.5])
    barre.ax.set_xticklabels(["0", "0,5", "1", "1,5", "2", "2,5"])
    barre.set_label("contrainte de von Mises (MPa) ; le PETG imprimé tient 45 MPa, et 16 en travers des couches", color=VM.ENCRE2)
    fig.savefig(os.path.join(VM.SORTIE, "poids_et_vent.png"), dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    os.makedirs(C.TMP, exist_ok=True)
    F.construire()
    masses = peser()
    for k, v in masses.items():
        print(f"{k:16s} {v[0]:.3f} kg, centre de gravité ({v[1]:.1f} ; {v[2]:.1f} ; {v[3]:.1f}) mm")
    if "--image" in sys.argv:                                       # l'image seule, avec les calculs déjà faits
        return figure(np.load(os.path.join(C.TMP, "champs.npy"), allow_pickle=True))
    l2, c2, info = moyeu(masses)
    print(f"sur le moyeu : {info['masse']:.2f} kg, soit {info['poids']:.1f} N, à x = {info['x']:.1f} et y = {info['y']:.1f} mm de l'axe ; vent " +
          ", ".join(f"{v} m/s : {f:.2f} N" for v, f in info["vents"].items()) + f", {info['bras']:.0f} mm au-dessus de la bride")
    l1, c1 = structure(masses)
    for l in l1 + l2:
        print(f"{l[0]:36s} {l[1]:20s} von Mises {l[2]:5.2f} MPa (x{C.LIMITE / l[2]:.0f}) ; en travers {l[3]:5.2f} MPa (x{C.LIMITE_COUCHES / max(l[3], 1e-6):.1f}) ; déplacement {l[4]:.3f} mm")
    with open(os.path.join(VM.SORTIE, "poids_et_vent.csv"), "w", newline="", encoding="utf-8") as f:
        e = csv.writer(f)
        e.writerow(["calcul", "piece", "von_mises_MPa", "en_travers_des_couches_MPa", "deplacement_mm", "securite", "securite_en_travers"])
        for l in l1 + l2:
            e.writerow([l[0], l[1], round(l[2], 2), round(l[3], 2), round(l[4], 3), round(C.LIMITE / l[2], 1), round(C.LIMITE_COUCHES / max(l[3], 0.01), 1)])
    champs = [("La structure : poids et vent de 5 m/s", c1, (0.62, -0.70, 0.34)), ("Le moyeu seul, plein (vu de dessous)", c2, (0.55, -0.70, -0.42))]
    np.save(os.path.join(C.TMP, "champs.npy"), np.array(champs, dtype=object), allow_pickle=True)
    figure(champs)
    print(f"écrit : {VM.SORTIE}")


if __name__ == "__main__":
    main()
