#!/usr/bin/env python3
"""
Cas terrestre : le trépied élargi (generate_trepied.py) porte-t-il le tracker ? Jambes, barres rallongées, colonne et moyeu.

Calcul de structure en poutres 3D. Les jambes sont articulées en haut, les barres tournent autour de leurs rivets, le moyeu est serré sur la colonne. Les pieds
sont posés : celui qui se soulève n'appuie plus. Deux sols : très glissant (les barres retiennent tout) et très accrochant ; on garde le pire.
Charges : le poids de la tête, décalé par la boîte de l'électronique, dans 24 directions, et un vent qui pousse du même côté ; puis quelqu'un qui
s'appuie sur la tête. La stabilité est dans verification_positions.py.

Tout est calculé, rien n'est mesuré. Supposé : des tubes et des barres de 1 mm d'épaisseur, en aluminium courant (110 MPa).
Écrit « Cas Terrestre (démonstration)/Partie Matière/Calculs/trepied.csv ». Utilisation : python scripts/verification_trepied.py            (quelques secondes)
"""
import csv
import math
import os
import sys

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(_v, "1")                                   # petites matrices : plusieurs fils se gênent
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_trepied as TR
import verification_moteurs as VM

E_ALU, LIMITE, G0 = 69000.0, 110.0, VM.PESANTEUR
MASSE_TETE, DECALAGE = 5.84, 48.0                                    # kg, et mm entre son centre de gravité et l'axe (verification_positions.py)
MASSE_TREPIED = 1.0                                                  # kg, estimée ; comptée en haut des jambes (sans elle, le calcul renverse le trépied trop tôt)
S_PANNEAU, S_TETE = 0.0901, 0.0802                                   # m² ; tête et boîte dans la pire direction, Cx compris
Z_VENT = 846.0 - (TR.H_BORD - TR.JAMBE["z"])                         # mm, de l'articulation des jambes à l'axe d'élévation
CHARGES = (("poids du tracker", 0.0, 0.0, 0.0), ("vent de 5 m/s", 5.0, 1.8, 0.0), ("vent de 8 m/s", 8.0, 1.8, 0.0), ("vent de 40 km/h", 40 / 3.6, 1.2, 0.0),
           ("10 kg posés sur la tête", 0.0, 0.0, 10.0), ("quelqu'un s'appuie dessus, 20 kg", 0.0, 0.0, 20.0))          # vent (m/s), coefficient de force, masse en plus


def ovale(large, prof, e):
    """Tube ovale : In, flexion dans le plan de la jambe ; It, de côté ; cn et ct, distances aux fibres extrêmes."""
    a, b, c, d = large, prof, large - 2 * e, prof - 2 * e
    return dict(A=math.pi / 4 * (a * b - c * d), In=math.pi / 64 * (a * b ** 3 - c * d ** 3), It=math.pi / 64 * (b * a ** 3 - d * c ** 3), cn=b / 2, ct=a / 2)


def profil_u(large, haut, e):
    """U renversé."""
    a1, a2, z1, z2 = large * e, 2 * (haut - e) * e, e / 2, e + (haut - e) / 2
    zg = (a1 * z1 + a2 * z2) / (a1 + a2)
    i = large * e ** 3 / 12 + a1 * (zg - z1) ** 2 + 2 * e * (haut - e) ** 3 / 12 + a2 * (z2 - zg) ** 2
    return dict(A=a1 + a2, In=i, It=e * large ** 3 / 12 + a2 * ((large - e) / 2) ** 2, cn=haut - zg, ct=large / 2)


def rectangle(large, e):
    return dict(A=large * e, In=large * e ** 3 / 12, It=e * large ** 3 / 12, cn=e / 2, ct=large / 2)


SECTIONS = {"tube du haut": ovale(*TR.JAMBE["tube"], 1.0), "tube du bas": ovale(*TR.TUBE_BAS, 1.0), "barre": profil_u(TR.BARRE["large"], TR.BARRE["haut"], TR.BARRE["e"]),
            "rallonge": rectangle(TR.PLAT["large"], TR.PLAT["e"]), "colonne": ovale(TR.COLONNE[0], TR.COLONNE[0], TR.COLONNE[1]), "rigide": dict(A=3e3, In=3e6, It=3e6, cn=1.0, ct=1.0)}


class Cadre:
    """Petit calcul de poutres en 3D : nœuds, poutres, pivots."""

    def __init__(self):
        self.points, self.poutres, self.pivots, self.matrices = [], [], [], None

    def noeud(self, p):
        self.points.append(np.array(tuple(p), float))
        return len(self.points) - 1

    def poutre(self, i, j, section, cote):
        self.poutres.append((i, j, section, np.array(tuple(cote), float)))

    def raideur(self, poutre):
        """(matrice dans le repère de la poutre, passage du repère général à ce repère)"""
        i, j, nom, cote = poutre
        c, v = SECTIONS[nom], self.points[j] - self.points[i]
        l = np.linalg.norm(v)
        x = v / l
        y = cote - (cote @ x) * x
        y /= np.linalg.norm(y)
        k, ea, gj = np.zeros((12, 12)), E_ALU * c["A"] / l, E_ALU / 2.6 * 2 * min(c["In"], c["It"]) / l
        for a, r in ((0, ea), (3, gj)):
            k[a, a] = k[a + 6, a + 6] = r
            k[a, a + 6] = k[a + 6, a] = -r
        for a, b, signe, inertie in ((1, 5, 1, c["It"]), (2, 4, -1, c["In"])):
            q = E_ALU * inertie / l ** 3
            bloc = q * np.array([[12, 6 * l * signe, -12, 6 * l * signe], [6 * l * signe, 4 * l * l, -6 * l * signe, 2 * l * l], [-12, -6 * l * signe, 12, -6 * l * signe], [6 * l * signe, 2 * l * l, -6 * l * signe, 4 * l * l]])
            k[np.ix_((a, b, a + 6, b + 6), (a, b, a + 6, b + 6))] = bloc
        return k, np.kron(np.eye(4), np.array([x, y, np.cross(x, y)]))

    def assembler(self):
        """Matrice de toute la structure, sans ses appuis ; gardée, avec celles des poutres."""
        n = 6 * len(self.points)
        self.k, self.matrices = np.eye(n) * 1e-6, []
        for p in self.poutres:
            m, t = self.raideur(p)
            ddl = np.r_[6 * p[0] + np.arange(6), 6 * p[1] + np.arange(6)]
            self.k[np.ix_(ddl, ddl)] += t.T @ m @ t
            self.matrices.append((p[2], ddl, m @ t))
        for i, j, axe in self.pivots:                                # deux nœuds confondus, libres de tourner autour de l'axe
            for debut, m in ((0, np.eye(3) * 1e6), (3, (np.eye(3) - np.outer(axe, axe)) * 1e8)):
                a, b = 6 * i + debut + np.arange(3), 6 * j + debut + np.arange(3)
                for u, v, s in ((a, a, 1), (b, b, 1), (a, b, -1), (b, a, -1)):
                    self.k[np.ix_(u, v)] += s * m

    def resoudre(self, force, appuis):
        if self.matrices is None:
            self.assembler()
        k = self.k.copy()
        for ddl, raideur in appuis:
            k[ddl, ddl] += raideur
        return np.linalg.solve(k, force)

    def efforts(self, u):
        """{section : (contrainte la plus forte en MPa, traction la plus forte, compression la plus forte, en N)}"""
        r = {}
        for nom, ddl, m in self.matrices:
            if nom == "rigide":
                continue
            c, f = SECTIONS[nom], m @ u[ddl]
            s = max(abs(f[a]) / c["A"] + abs(f[a + 4]) * c["cn"] / c["In"] + abs(f[a + 5]) * c["ct"] / c["It"] for a in (0, 6))
            v = r.get(nom, (0.0, 0.0, 0.0))
            r[nom] = (max(v[0], s), max(v[1], f[6]), max(v[2], -f[6]))
        return r


def trepied():
    """(cadre, nœud du corps, nœuds des pieds)"""
    c = Cadre()
    z_corps, z_moyeu = TR.H_BORD - TR.JAMBE["z"], TR.rivets(TR.A_JAMBES[0])[0].z
    corps, haut, moyeu = c.noeud((0, 0, z_corps)), c.noeud((0, 0, TR.H_BORD - TR.CORPS["bas_joues"])), c.noeud((0, 0, z_moyeu))
    c.poutre(corps, haut, "rigide", (1, 0, 0))
    c.poutre(haut, moyeu, "colonne", (1, 0, 0))
    pieds = []
    for a in TR.A_JAMBES:
        p0, d, t, _n, long = TR.jambe(a)
        axe = np.array(tuple(t))
        fixe, mobile = c.noeud(p0), c.noeud(p0)
        c.poutre(corps, fixe, "rigide", t)
        c.pivots.append((fixe, mobile, axe))
        attache, verrou = c.noeud(p0 + d * TR.ATTACHE["s"]), c.noeud(p0 + d * TR.VERROUS[1][1])
        c.poutre(mobile, attache, "tube du haut", t)
        c.poutre(attache, verrou, "tube du haut", t)
        pieds.append(c.noeud(p0 + d * long))
        c.poutre(verrou, pieds[-1], "tube du bas", t)
        p, q = TR.rivets(a)
        u, moitie = (q - p).normalized(), TR.BARRE["long"] / 2
        n = [c.noeud(x) for x in (p, p + u * moitie, q - u * moitie, q)]
        for i, j, s in ((0, 1, "barre"), (1, 2, "rallonge"), (2, 3, "barre")):
            c.poutre(n[i], n[j], s, t)
        for bout, support, x in ((n[0], moyeu, p), (n[3], attache, q)):
            k = c.noeud(x)
            c.poutre(support, k, "rigide", t)
            c.pivots.append((k, bout, axe))
    return c, corps, pieds


def poser(c, corps, pieds, force, moment, accroche):
    """Déplacements et appui de chaque pied. accroche : raideur horizontale du sol sous un pied (N/mm)."""
    f, poses, appui = np.zeros(6 * len(c.points)), {0, 1, 2}, 1e5
    f[6 * corps:6 * corps + 3], f[6 * corps + 3:6 * corps + 6] = force, moment
    while True:
        u = c.resoudre(f, [(6 * pieds[i] + 2, appui) for i in poses] + [(6 * pieds[i] + d, accroche) for i in poses for d in (0, 1)])
        n = {i: -appui * u[6 * pieds[i] + 2] for i in poses}
        leve = {i for i in poses if n[i] < 0}
        if not leve and abs(u).max() < 1e3:
            return u, n
        poses -= leve
        if len(poses) < 2 or abs(u).max() > 1e3:
            raise ValueError("il bascule")


def main():
    c, corps, pieds = trepied()
    lignes, propre = [], np.array([0, 0, -MASSE_TREPIED * G0])
    print(f"pieds à {TR.R_PIEDS:.0f} mm de l'axe, barres de {TR.entraxe():.0f} mm entre rivets ; limite de l'aluminium {LIMITE:.0f} MPa")
    for nom, vent, cf, masse in CHARGES:
        pire = dict.fromkeys(("appui", "tire", "pousse", "clips", "tube du haut", "tube du bas", "barre", "colonne", "descend", "penche"), 0.0)
        poids, f_vent = np.array([0, 0, -MASSE_TETE * G0]), 0.6 * vent ** 2 * (cf * S_PANNEAU + (1.3 if cf > 1.5 else 1.0) * S_TETE)
        for angle in np.radians(np.arange(0, 360, 15)):
            d = np.array([math.cos(angle), math.sin(angle), 0])
            plus = np.array([0, 0, -masse * G0])                      # posé du même côté que la boîte, à 6 cm de l'axe
            moment = np.cross(d * DECALAGE, poids) + np.cross(d * 60, plus) + np.cross([0, 0, Z_VENT], d * f_vent)
            for accroche in (0.5, 500.0):
                u, n = poser(c, corps, pieds, poids + propre + plus + d * f_vent, moment, accroche)
                e = c.efforts(u)
                v = {"appui": max(n.values()), "tire": max(e["barre"][1], e["rallonge"][1]), "pousse": max(e["barre"][2], e["rallonge"][2]), "clips": e["tube du bas"][2],
                     "tube du haut": e["tube du haut"][0], "tube du bas": e["tube du bas"][0], "barre": max(e["barre"][0], e["rallonge"][0]), "colonne": e["colonne"][0],
                     "descend": -u[6 * corps + 2], "penche": math.degrees(math.hypot(u[6 * corps + 3], u[6 * corps + 4]))}
                pire = {k: max(pire[k], v[k]) for k in pire}
        securite = LIMITE / max(pire[k] for k in ("tube du haut", "tube du bas", "barre", "colonne"))
        lignes.append([nom, *(round(pire[k]) for k in ("appui", "tire", "pousse", "clips")), *(round(pire[k], 1) for k in ("tube du haut", "tube du bas", "barre", "colonne", "descend")), round(pire["penche"], 2), round(securite, 1)])
        print(f"{nom:34s} un pied {pire['appui']:3.0f} N, un clip {pire['clips']:3.0f} N ; une barre tire {pire['tire']:3.0f} N, pousse {pire['pousse']:2.0f} N ; jambe {pire['tube du haut']:3.0f} MPa en haut, {pire['tube du bas']:3.0f} en bas ; "
              f"barre {pire['barre']:3.0f}, colonne {pire['colonne']:3.0f} MPa ; la tête descend de {pire['descend']:.1f} mm et penche de {pire['penche']:.2f}° ; sécurité x{securite:.1f}")
    with open(os.path.join(VM.SORTIE, "trepied.csv"), "w", newline="", encoding="utf-8") as f:
        e = csv.writer(f)
        e.writerow(["charge", "un_pied_N", "barre_tire_N", "barre_pousse_N", "un_clip_N", "tube_du_haut_MPa", "tube_du_bas_MPa", "barre_MPa", "colonne_MPa", "la_tete_descend_mm", "elle_penche_deg", "securite"])
        e.writerows(lignes)
    print(f"écrit : {VM.SORTIE}/trepied.csv")


if __name__ == "__main__":
    main()
