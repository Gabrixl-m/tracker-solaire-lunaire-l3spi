#!/usr/bin/env python3
"""
Cas terrestre : le tracker tient-il debout dans toutes les positions de la tête ?

Toutes les positions que permettent les butées (azimut ±170,6°, élévation de -4,5 à 94,5°), avec un vent venant de tous les côtés. Masses, centres de
gravité et surfaces au vent viennent de la CAO (generate_fourche.py, generate_trepied.py). Dans chaque position, et pour chacune des trois arêtes
entre les pieds, on compare le moment qui renverse et celui qui retient. Deux calculs du vent :
  - courant : la force mesurée en soufflerie sur une plaque presque carrée (Hoerner) : coefficient de 1,2 face au vent, mais 1,7 quand il la prend à 40°, et
              une force décalée vers le bord d'attaque ;
  - sévère  : 1,8, avec la force décalée d'un quart du panneau (NF EN 1991-1-4, § 7.4.3, panneaux de signalisation) en largeur, en hauteur ou dans un coin,
              un vent incliné de ±10°, et 30 % de traînée en plus sur la tête et les jambes. Sous 25° d'incidence, la force baisse comme l'angle.
La boîte de l'électronique est derrière le panneau, sur la tête : elle
prend le vent quand il ne l'abrite pas. De la tête et de la boîte, on compte donc ce que le vent voit dépasser du panneau, dans chaque position.
Deux trépieds, sans lest : élargi (pieds à 50 cm de l'axe, barres rallongées) et tel que vendu (pieds à 23 cm). La solidité du trépied élargi est dans
verification_trepied.py.

Tout est calculé, rien n'est mesuré. La masse et la hauteur du trépied sont estimées : le dernier cas les prend toutes dans le mauvais sens.
Écrit « Cas Terrestre (démonstration)/Partie Matière/Calculs/ » : stabilite_positions.csv et stabilite_positions.png.
Utilisation : python scripts/verification_positions.py            (deux minutes sur 4 cœurs)
              python scripts/verification_positions.py gardes     (collisions sur toute la course ; 8 minutes de plus sur 4 cœurs)
"""
import csv
import math
import multiprocessing
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_fourche as F
import generate_tracker as G
import generate_trepied as TR
import verification_moteurs as VM

G0, RHO_AIR = 9.81, 1.2
AZ = np.unique(np.r_[np.arange(-170.0, 170.1, 2.0), -170.6, 170.6])
EL = np.unique(np.r_[np.arange(-4.5, 94.6, 1.5), 0.0, 90.0])
VENTS = np.radians(np.arange(0.0, 360.0, 5.0))                       # direction vers laquelle souffle le vent
COURANT, SEVERE = dict(norme=False, pentes=(0.0,), autres=1.0), dict(norme=True, pentes=(-10.0, 0.0, 10.0), autres=1.3)
BASES = ((TR.R_PIEDS / 1000, "trépied élargi"), (TR.R_ORIGINE / 1000, "trépied d'origine"))         # distance de l'axe au bout d'un pied (m)
PAS_VENT, EL_VUES = 15.0, (-4.5, 0.0, 15.0, 30.0, 45.0, 60.0, 75.0, 90.0, 94.5)          # vues de la tête : directions du vent et élévations calculées
CX_TETE, CX_JAMBES = 1.2, 1.1
LARGEUR, HAUTEUR = 1200, 1200                                       # vue d'un vent : une image de 1 mm par point, l'axe d'azimut au milieu
FROTTEMENT_SOL = 0.3                                                 # caoutchouc sur sol lisse, prudent

pression = lambda v: 0.5 * RHO_AIR * v * v


class Corps:
    """Masses (kg), centres de gravité (m), surfaces au vent (m², Cx compris) : la tête à l'azimut 0, panneau à plat."""

    def __init__(self):
        F.construire()
        D, noms = F.sur_trepied()
        G.MASS_TARGET.update({n: g / 1000 for n, g in F.MASSE_IMPRIMEE.items()})
        groupes = {}
        for n, s in G.flatten(D.assemblage(0.0, 90.0, noms, "positions")):
            k = "trepied" if "/SA_Trepied/" in n else "fixe" if "/SA_Tete_Fixe/" in n else "bascule" if "/SA_Panneau/" in n else "tourne"
            groupes.setdefault(k, []).append((n, s))
        for k, l in groupes.items():
            m, c = D.masse_cdg(l)
            setattr(self, k, (m, np.array([c.x, c.y, c.z]) / 1000))
        self.axe, self.collerette, self.pieds, self.jambes = (D.z_tete() + F.ZT) / 1000, (D.z_tete() + F.Z_COLL) / 1000, D.TREPIED_DEMO["r_pieds"] / 1000, D.TREPIED_DEMO["phis"]
        self.panneau = np.array([G.P["pan_H"], G.P["pan_L"], G.P["pan_T"]]) / 1000        # largeur (le long de l'axe), longueur, épaisseur
        self.dos = G.P["pan_back"] / 1000
        v = [masque(facettes(groupes["trepied"]), p) for p in range(0, 180, 30)]
        self.s_trep, self.z_trep = CX_JAMBES * max(aire(m)[0] for m in v), float(np.mean([aire(m)[1] for m in v]))
        self.vues(facettes(groupes["fixe"] + groupes["tourne"]), facettes(groupes["bascule"]))

    def vues(self, tete, panneau):
        """Surface de la tête et de la boîte qui dépasse du panneau, hauteur de son centre et distance de ce centre à l'axe d'azimut : [direction du vent par
        rapport à la tête, élévation]. Un vent opposé donne la même vue, en miroir."""
        angles = np.arange(0.0, 180.0, PAS_VENT)
        t = np.zeros((3, len(angles), len(EL_VUES)))
        for i, a in enumerate(angles):
            m = masque(tete, a)
            for j, e in enumerate(EL_VUES):
                c, s, h = math.cos(math.radians(e - 90)), math.sin(math.radians(e - 90)), self.axe * 1000          # repère Y vers le haut : l'élévation tourne autour de x
                p = [(np.column_stack([v[:, 0], (v[:, 1] - h) * c - v[:, 2] * s + h, (v[:, 1] - h) * s + v[:, 2] * c]), f) for v, f in panneau]
                t[:, i, j] = aire(m & ~masque(p, a))
        fin = np.array([[np.interp(EL, EL_VUES, l) for l in k] for k in t])
        self.s_tete, self.z_tete, self.u_tete = CX_TETE * fin[0], fin[1], fin[2]

    def variante(self, m_trepied=None, hausse=0.0, pieds=None):
        """Le même, avec un trépied plus léger, plus haut ou plus étroit que prévu."""
        c = object.__new__(Corps)
        c.__dict__.update(self.__dict__)
        monte = np.array([0.0, 0.0, hausse])
        c.trepied = (m_trepied or self.trepied[0], self.trepied[1])
        c.fixe, c.tourne, c.bascule = ((m, g + monte) for m, g in (self.fixe, self.tourne, self.bascule))
        c.axe, c.collerette, c.z_tete, c.pieds = self.axe + hausse, self.collerette + hausse, self.z_tete + hausse, pieds or self.pieds
        return c


def facettes(pieces):
    """[(points, triangles)] des pièces, dans le repère de l'assemblage (Y vers le haut, en mm)."""
    r = []
    for _n, forme in pieces:
        pts, tri = forme.tessellate(0.4, 0.3)
        r.append((np.array([(v.x, v.y, v.z) for v in pts]), np.array(tri)))
    return r


def masque(mailles, psi):
    """Ce que voit un vent horizontal qui souffle vers psi : image de 1 mm par point, [hauteur, largeur], l'axe d'azimut au milieu."""
    from PIL import Image, ImageDraw
    c, s = math.cos(math.radians(psi)), math.sin(math.radians(psi))
    im = Image.new("1", (LARGEUR, HAUTEUR))
    d = ImageDraw.Draw(im)
    for v, f in mailles:
        q = np.column_stack([-v[:, 0] * s - v[:, 2] * c + LARGEUR / 2, v[:, 1]])[f].reshape(-1, 6)
        for t in q[np.ptp(q[:, 1::2], axis=1) + np.ptp(q[:, ::2], axis=1) > 0.2].tolist():
            d.polygon(t, fill=1)
    return np.asarray(im)


def aire(m):
    """(aire en m², hauteur de son centre, distance de ce centre à l'axe, en m)"""
    if not m.any():
        return 0.0, 0.0, 0.0
    n = m.sum()
    return n * 1e-6, (m.sum(1) * np.arange(m.shape[0])).sum() / n / 1000, abs((m.sum(0) * (np.arange(m.shape[1]) - LARGEUR / 2 + 0.5)).sum() / n) / 1000


class Positions:
    """Tout ce qui dépend de la position : tableaux [azimut, élévation]."""

    def __init__(self, c):
        self.c = c
        a, e = np.radians(AZ)[:, None], np.radians(EL - 90.0)[None, :]
        tour = lambda x, y, z: np.broadcast_arrays(x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a), z)
        bascule = lambda x, y, z: tour(x, y * np.cos(e) - z * np.sin(e), y * np.sin(e) + z * np.cos(e))
        axe = np.array([0.0, 0.0, c.axe])[:, None, None]
        self.normale, self.large, self.long = (np.array(bascule(*v)) for v in ((0, 0, 1.0), (1.0, 0, 0), (0, 1.0, 0)))
        self.centre = np.array(bascule(0.0, 0.0, c.dos + c.panneau[2] / 2)) + axe
        g = np.array(bascule(*(c.bascule[1] - [0, 0, c.axe]))) + axe
        gt = np.array(tour(*c.tourne[1]))
        corps = [(c.trepied[0], c.trepied[1][:, None, None]), (c.fixe[0], c.fixe[1][:, None, None]), (c.tourne[0], gt), (c.bascule[0], g)]
        self.masse, self.masse_tete = sum(m for m, _g in corps), sum(m for m, _g in corps[1:])
        self.cdg = sum(m * np.broadcast_to(p, g.shape) for m, p in corps) / self.masse
        self.cdg_tete = sum(m * np.broadcast_to(p, g.shape) for m, p in corps[1:]) / self.masse_tete
        self.haut = self.centre[2] + np.abs(self.long[2]) * c.panneau[1] / 2 + np.abs(self.normale[2]) * c.panneau[2] / 2       # bord haut du panneau
        self.aretes = [(math.cos(math.radians(p + 60)), math.sin(math.radians(p + 60))) for p in c.jambes]                       # normales sortantes
        self.bras = c.pieds / 2                                                                                                  # du centre à une arête

    def prise(self, psi):
        """(surface au vent de la tête et de la boîte, hauteur et écart de son centre à l'axe) pour un vent qui souffle vers psi (radians), dans chaque position."""
        t = np.degrees(psi) - AZ
        i, w = np.floor(t / PAS_VENT).astype(int), (t / PAS_VENT % 1.0)[:, None]
        n = self.c.s_tete.shape[0]
        return [(1 - w) * v[i % n] + w * v[(i + 1) % n] for v in (self.c.s_tete, self.c.z_tete, self.c.u_tete)]

    def efforts(self, norme, pentes, autres):
        """Pour chaque vent : (direction, force sur le panneau, son point d'application, traînées [(m², hauteur, écart à l'axe d'azimut)]), par unité de pression."""
        c, (b, l, e) = self.c, self.c.panneau
        coins = [(du, dv) for du in (-0.25, 0.0, 0.25) for dv in (-0.25, 0.0, 0.25)]
        for pente in np.radians(pentes):
            for psi in VENTS:
                s_tete, z_tete, u_tete = self.prise(psi)
                w = np.array([math.cos(psi) * math.cos(pente), math.sin(psi) * math.cos(pente), math.sin(pente)])
                s = np.tensordot(w, self.normale, 1)
                incidence = np.degrees(np.arcsin(np.minimum(1.0, np.abs(s))))
                cf = 1.8 * np.minimum(1.0, incidence / 25) if norme else np.where(incidence < 40, 1.7 * incidence / 40, 1.2)
                force = cf * b * l * np.sign(s) * self.normale
                tranche = CX_TETE * l * e * np.sqrt(np.maximum(0.0, 1 - s * s))
                freine = [(autres * s_tete, z_tete, u_tete), (autres * c.s_trep, c.z_trep, 0.0), (autres * tranche, c.axe, 0.0)]
                if norme:
                    points = [self.centre + du * b * self.large + dv * l * self.long for du, dv in coins]
                else:                                                               # vers le bord d'attaque, le long du vent dans le plan du panneau
                    long_ = w[:, None, None] - s * self.normale
                    long_ = long_ / np.maximum(np.sqrt((long_ ** 2).sum(0)), 1e-9)
                    corde = np.minimum(b / np.maximum(np.abs((long_ * self.large).sum(0)), 1e-6), l / np.maximum(np.abs((long_ * self.long).sum(0)), 1e-6))
                    decale = np.where(incidence < 38, 0.30 - 0.22 * incidence / 38, 0.08 * np.maximum(0.0, np.cos(np.radians(2 * (incidence - 38)))))
                    points = [self.centre - decale * np.minimum(corde, math.hypot(b, l)) * long_]
                for q in points:
                    yield psi, w, force, q, freine

    def renverse(self, **vent):
        """(plus grand moment qui renverse, par unité de pression, en m³ ; direction de ce vent), pour chaque arête et chaque position."""
        r, qui = np.full((3,) + self.haut.shape, -1e9), np.zeros((3,) + self.haut.shape)
        for psi, w, f, p, freine in self.efforts(**vent):
            for i, (mx, my) in enumerate(self.aretes):
                m = (f[0] * mx + f[1] * my) * p[2] + f[2] * (self.bras - p[0] * mx - p[1] * my) + (w[0] * mx + w[1] * my) * sum(s * z for s, z, _u in freine)
                k = m > r[i]
                r[i][k], qui[i][k] = m[k], math.degrees(psi)
        return r, qui

    def retient(self, pente=0.0):
        """Moment qui retient (N·m), pour chaque arête et chaque position, sur un sol qui descend vers l'arête."""
        a, (x, y, z) = math.radians(pente), self.cdg
        return np.array([G0 * self.masse * (math.cos(a) * (self.bras - x * mx - y * my) - math.sin(a) * z) for mx, my in self.aretes])

    def pente_limite(self):
        x, y, z = self.cdg
        return np.array([np.degrees(np.arctan2(self.bras - x * mx - y * my, z)) for mx, my in self.aretes])

    def glisse(self, **vent):
        """Plus petite pression du vent qui fait glisser les pieds (frottement FROTTEMENT_SOL), en Pa."""
        pire = 1e9
        for _psi, w, f, _p, freine in self.efforts(**vent):
            s = sum(x for x, _z, _u in freine)
            h, haut = np.hypot(f[0] + w[0] * s, f[1] + w[1] * s), f[2] + w[2] * s
            pire = min(pire, float((FROTTEMENT_SOL * self.masse * G0 / np.maximum(h + FROTTEMENT_SOL * haut, 1e-9)).min()))
        return pire

    def base(self, v, **vent):
        """(moment qui décolle la tête de la collerette, couple qui la fait tourner), les pires, en N·m."""
        q, z0, p, pire = pression(v), self.c.collerette, self.masse_tete * G0, [0.0, 0.0]
        for _psi, w, f, a, freine in self.efforts(**vent):
            h, d = a[2] - z0, sum(s * (z - z0) for s, z, _u in (freine[0], freine[2]))
            mx = q * (a[1] * f[2] - h * f[1] - d * w[1]) - p * self.cdg_tete[1]
            my = q * (h * f[0] - a[0] * f[2] + d * w[0]) + p * self.cdg_tete[0]
            tourne = np.abs(a[0] * f[1] - a[1] * f[0]) + freine[0][0] * freine[0][2]                   # panneau et boîte, dans le même sens (prudent)
            pire = [max(pire[0], float(np.hypot(mx, my).max())), max(pire[1], float((q * tourne).max()))]
        return pire


def le_pire(t):
    """(plus petite valeur, arête, azimut, élévation)"""
    i = np.unravel_index(np.argmin(t), t.shape)
    return float(t[i]), i


def km_h(coefficient_a_1):
    """Vent (km/h) qui renverse, à partir de la pression qui renverse."""
    return 3.6 * math.sqrt(2 * coefficient_a_1 / RHO_AIR)


# ---------------------------------------------------------------------------
def _renverse(corps, base, vent):
    """Dans un processus à part : ce qui renverse, pour une base et un vent."""
    c = object.__new__(Corps)
    c.__dict__.update(corps)
    p = Positions(c.variante(**base))
    return (*p.renverse(**vent), km_h(p.glisse(**vent)))


def calculer(c):
    p = Positions(c)
    ecarts = {n: float(np.hypot(*g[:2]).max()) * 1000 for n, g in (("tête et panneau", p.cdg_tete), ("ensemble", p.cdg))}
    print(f"{len(AZ)} azimuts x {len(EL)} élévations = {len(AZ) * len(EL)} positions ; vent de {len(VENTS)} directions")
    print(f"  masse {p.masse:.2f} kg, sans lest ; centre de gravité, au plus loin de l'axe : " + ", ".join(f"{n} {v:.0f} mm" for n, v in ecarts.items()))
    print(f"  surfaces au vent, Cx compris : tête et boîte, ce qui dépasse du panneau, {c.s_tete.min() * 1e4:.0f} à {c.s_tete.max() * 1e4:.0f} cm² à {c.z_tete.mean() * 1000:.0f} mm du sol, "
          f"trépied {c.s_trep * 1e4:.0f} cm² à {c.z_trep * 1000:.0f} mm")
    faux = dict(m_trepied=0.6, hausse=0.06, pieds=TR.R_PIEDS / 1000 - 0.03)
    juste = dict(pieds=TR.R_PIEDS / 1000 - 0.05)
    hyp = {"courant": COURANT, "sévère": SEVERE}
    travaux = [(dict(pieds=b), h) for b, _n in BASES for h in hyp] + [(juste, "sévère"), (faux, "sévère")]
    # « spawn » : un processus simplement copié après la construction de la CAO peut rester bloqué (fils d'exécution d'OpenCascade)
    with multiprocessing.get_context("spawn").Pool(min(4, os.cpu_count() or 1)) as pool:
        r = pool.starmap(_renverse, [(c.__dict__, b, hyp[h]) for b, h in travaux], chunksize=1)
    plat, lignes, cartes = np.abs(EL - 90.0) < 0.01, [], {}
    for n, (base, h) in enumerate(travaux[:2 * len(BASES)]):
        nom, q = next(x for b, x in BASES if b == base["pieds"]), Positions(c.variante(**base))
        pente, tient, (r_, qui, glisse) = le_pire(q.pente_limite())[0], q.retient(), r[n]
        pousse = float((tient.min(0) / q.haut).min())
        if n % 2 == 0:
            print(f"\n{nom}, pieds à {base['pieds'] * 100:.0f} cm : sans vent, bascule à {pente:.1f}° de pente ; une main qui pousse le haut du panneau le renverse avec {pousse:.0f} N ({pousse / G0:.1f} kg)")
        t = tient / np.maximum(r_, 1e-9)
        v, i = le_pire(t)
        pente3 = le_pire(q.retient(3.0) / np.maximum(r_, 1e-9))[0]
        a_plat = le_pire(t[:, :, plat])[0]
        lignes.append((nom, round(base["pieds"] * 1000), h, pente, v / pression(5), pente3 / pression(5), v / pression(8), km_h(v), AZ[i[1]], EL[i[2]], qui[i], km_h(a_plat), pousse, glisse))
        cartes[nom, h] = t.min(0)
        print(f"  {h:8s} 5 m/s : x{v / pression(5):.1f} (x{pente3 / pression(5):.1f} sur une pente de 3°) ; 8 m/s : x{v / pression(8):.1f} (x{pente3 / pression(8):.1f}) ; bascule à {km_h(v):.0f} km/h "
              f"(azimut {AZ[i[1]]:g}°, élévation {EL[i[2]]:g}°, vent vers {qui[i]:.0f}°) ; panneau à plat : {km_h(a_plat):.0f} km/h, x{a_plat / pression(40 / 3.6):.1f} à 40 km/h ; "
              f"les pieds glissent à {glisse:.0f} km/h (frottement {FROTTEMENT_SOL:g})")
    for n, (base, texte) in enumerate(((juste, "pieds à {0:.0f} cm seulement"), (faux, "tout faux dans le mauvais sens (trépied de 0,6 kg, 6 cm plus haut, pieds à {0:.0f} cm)")), 2 * len(BASES)):
        q = Positions(c.variante(**base))
        k = 1 / np.maximum(r[n][0], 1e-9)
        print(f"\n{texte.format(base['pieds'] * 100)}, vent sévère : bascule à {km_h(le_pire(q.retient() * k)[0]):.0f} km/h ; à 5 m/s sur une pente de 3°, x{le_pire(q.retient(3.0) * k)[0] / pression(5):.1f}")
    print("\nbase serrée sur le manchon (à comparer à verification_base.py, papier de verre et serrage tassé de moitié : 8,9 N·m pour la décoller, 4,2 pour la faire tourner) :")
    for v in (5.0, 8.0):
        for nom, h in hyp.items():
            m, t = p.base(v, **h)
            print(f"  {v:g} m/s, {nom} : {m:.1f} N·m pour la décoller, {t:.2f} pour la tourner")
    for nom, h in hyp.items():
        print(f"  décollée de la collerette (8,9 N·m) à partir de {3.6 * next(x for x in np.arange(8.0, 30.0, 0.25) if p.base(x, **h)[0] > 8.9):.0f} km/h ({nom}), panneau dans la pire position")
    return lignes, cartes


def ecrire(lignes):
    os.makedirs(VM.SORTIE, exist_ok=True)
    with open(os.path.join(VM.SORTIE, "stabilite_positions.csv"), "w", newline="", encoding="utf-8") as f:
        e = csv.writer(f)
        e.writerow(["base", "pieds_mm", "calcul_du_vent", "pente_limite_sans_vent_deg", "coefficient_5_m_s", "coefficient_5_m_s_pente_3_deg", "coefficient_8_m_s", "vent_de_basculement_km_h",
                    "pire_azimut_deg", "pire_elevation_deg", "vent_souffle_vers_deg", "vent_de_basculement_panneau_a_plat_km_h", "poussee_en_haut_N", "vent_de_glissement_km_h"])
        for l in lignes:
            e.writerow([*l[:3]] + [round(float(v), k) for v, k in zip(l[3:], (1, 3, 3, 3, 1, 1, 1, 0, 1, 1, 0))])


def dessiner(cartes):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.ticker import FuncFormatter
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    virgule = FuncFormatter(lambda v, _p: f"{v:g}".replace(".", ","))
    fig, (g, d) = plt.subplots(1, 2, figsize=(11.5, 4.8), gridspec_kw=dict(width_ratios=(1.25, 1)))
    t = cartes[BASES[0][1], "sévère"] / pression(5)
    rampe = LinearSegmentedColormap.from_list("bleu", ("#dbe9fa", "#8fbdf0", "#257de0", "#123f73"))
    im = g.pcolormesh(AZ, EL, t.T, cmap=rampe, vmin=math.floor(t.min()), vmax=math.ceil(np.percentile(t, 98)), shading="gouraud", rasterized=True)
    i = np.unravel_index(np.argmin(t), t.shape)
    g.plot(AZ[i[0]], EL[i[1]], "o", ms=8, mfc=VM.ORANGE, mec="white", mew=1.5, clip_on=False)
    g.annotate(f"le plus faible : ×{VM.fr(t.min(), 1)}", (AZ[i[0]], EL[i[1]]), xytext=(-9, 9), textcoords="offset points", ha="right", color=VM.ENCRE, fontweight="bold")
    VM.axe_propre(g, f"Coefficient de stabilité à 5 m/s, pieds à {BASES[0][0] * 100:.0f} cm, sans lest", "azimut (°)", "élévation (°)")
    g.grid(False)
    g.set_xticks(range(-150, 151, 50))
    g.set_yticks((0, 30, 60, 90))
    b = fig.colorbar(im, ax=g, pad=0.02, format=virgule)
    b.outline.set_visible(False)
    b.ax.tick_params(colors=VM.ENCRE2, length=0)
    b.set_label("retient / renverse", color=VM.ENCRE2)
    for (r, nom), coul in zip(BASES, ("#123f73", "#7fb2ee")):
        v = np.array([km_h(x) for x in cartes[nom, "sévère"].min(0)])
        d.plot(EL, v, color=coul, lw=2.2, solid_capstyle="round")
        d.annotate(f"pieds à\n{r * 100:.0f} cm", (EL[-1], v[-1]), xytext=(6, 0), textcoords="offset points", va="center", color=VM.ENCRE, bbox=dict(fc="white", ec="none", pad=1))
    for v, texte in ((18, "5 m/s : cahier des charges"), (28.8, "8 m/s : limite de suivi")):
        d.plot((EL[0], EL[-1]), (v, v), color=VM.ENCRE2, lw=1.2, ls=(0, (6, 4)))
        d.annotate(texte, (-4, v), xytext=(0, -11), textcoords="offset points", color=VM.ENCRE2, fontsize=8.5)
    VM.axe_propre(d, "Vent qui renverse, au pire azimut, sans lest", "élévation du panneau (°) ; 0 : vertical, 90 : à plat", "vent (km/h)")
    d.set_xlim(-4.5, 110)
    d.set_xticks((0, 30, 60, 90))
    d.set_ylim(0, 1.12 * km_h(cartes[BASES[0][1], "sévère"].min(0).max()))
    fig.text(0.995, 0.012, "vent sévère (coefficient de 1,8, force décalée jusque dans les coins), de tous les côtés", ha="right", color=VM.ENCRE2, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(os.path.join(VM.SORTIE, "stabilite_positions.png"), dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------------------
# COLLISIONS SUR TOUTE LA COURSE

def _controle(t):
    quoi, v = t
    return t, F.garde(v) if quoi == "garde" else F.interferences(v, 0.0, mobiles=True) if quoi == "élévation" else F.interferences(40.0, v, mobiles=True)


def gardes():
    """Panneau tous les degrés, pièces mobiles tous les 5° en élévation et tous les 20° en azimut."""
    travaux = ([("garde", float(e)) for e in [-4.5] + list(range(-4, 95)) + [94.5]] + [("élévation", float(e)) for e in [-4.4] + list(range(0, 91, 5)) + [94.4]]
               + [("azimut", float(a)) for a in range(-170, 171, 20)])
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    # « spawn » : un processus simplement copié après la construction de la CAO peut rester bloqué (fils d'exécution d'OpenCascade)
    with multiprocessing.get_context("spawn").Pool(min(4, os.cpu_count() or 1), initializer=F.construire) as pool:
        r = pool.map(_controle, travaux, chunksize=1)
    d = min((x for (q, _v), x in r if q == "garde"), key=lambda x: x[0])
    print(f"panneau, tous les degrés de {travaux[0][1]:g} à 94,5° : au moins {d[0]:.1f} mm ({d[1]} / {d[2]})")
    for quoi in ("élévation", "azimut"):
        l = [(v, x) for (q, v), x in r if q == quoi]
        mal = [(v, x[1]) for v, x in l if x[1]]
        print(f"pièces mobiles, {len(l)} positions en {quoi} : {sum(x[0] for _v, x in l)} paires contrôlées, chevauchements : {mal or 'aucun'}")


def hauteurs():
    """Ce qui bouge reste au-dessus de ce qui ne bouge pas : vrai pour tous les azimuts à la fois. Hauteurs au-dessus de la collerette, en mm."""
    def bornes(garder, el=0.0):
        b = [s.BoundingBox() for n, s in G.flatten(F.assembler(el, 0.0, False)) if garder(n)]
        return min(x.zmin for x in b) - F.Z_COLL, max(x.zmax for x in b) - F.Z_COLL
    panneau = min(bornes(lambda n: "/SA_Panneau/" in n, float(e))[0] for e in np.arange(-4.5, 94.6, 4.5))
    fixe = bornes(lambda n: "/SA_Tete_Fixe/" in n)[1]
    dedans = ("Moyeu", "Roulement_6806", "Vis_H_M8x80", "Rondelle_M8")                  # ils tournent dans le socle
    tourne = bornes(lambda n: "/SA_Tete_Orientable/" in n and not any(k in n for k in dedans))[0]
    trepied = max(G.PARTS[n][0].val().BoundingBox().zmax for n in G.PARTS if n.startswith("Trepied_") and n != "Trepied_Manchon") - TR.H_COLLERETTE
    print(f"hauteurs au-dessus de la collerette : le panneau descend à {panneau:.0f} mm, la partie fixe de la tête monte à {fixe:.0f} ; "
          f"la fourche descend à {tourne:.0f}, le trépied (hors manchon, enfermé dans le socle) monte à {trepied:.0f}")


def main():
    F.regler()
    c = Corps()
    hauteurs()
    if "gardes" in sys.argv[1:]:
        gardes()
    lignes, cartes = calculer(c)
    ecrire(lignes)
    dessiner(cartes)
    print(f"\nécrit : {VM.SORTIE}/stabilite_positions.csv et .png")


if __name__ == "__main__":
    main()
