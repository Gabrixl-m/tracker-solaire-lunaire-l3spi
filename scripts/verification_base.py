#!/usr/bin/env python3
"""
Cas terrestre : la base serrée sur le manchon du trépied. Est-ce que ça casse, est-ce que ça glisse ?

  1. casse : éléments finis (gmsh, CalculiX) sur le fond, le mors et le manchon, collés là où ils se touchent. Serrage des deux boulons M5, puis une
     rafale plus forte que celle qui renverse le trépied élargi, dans les deux sens, ajoutée au décentrage de la boîte, et un moteur d'azimut bloqué contre sa butée. La collerette, qui porte pourtant la
     tête, n'est pas comptée : c'est prudent ;
  2. glissement : chaque demi-mâchoire pousse le manchon avec la force des deux boulons ; le couple et l'effort qu'il faut pour faire glisser la
     base valent au moins le frottement de ces deux appuis. Le PETG se tasse : on ne compte que la moitié du serrage, comme dans les autres calculs. Une bande de
     papier de verre fin, collée dans le fond et dans le mors, double au moins le frottement.

Matière et limites de verification_casse.py (PETG plein). Le plastique du manchon n'est pas connu : sa contrainte est donnée à titre indicatif.
Tout est calculé, rien n'est mesuré : l'essai à faire est dans le README du cas terrestre, § 8.
Écrit « Cas Terrestre (démonstration)/Partie Matière/Calculs/base_trepied.csv ».      Utilisation : python scripts/verification_base.py   (une minute ; gmsh et CalculiX)
"""
import csv
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_fourche as F
import generate_trepied as TR
import verification_casse as C
import verification_moteurs as VM
from generate_tracker import box_span, cyl_z

SERRAGE, TASSE = 500.0, 0.5                    # N par boulon M5 : 0,5 N·m ; part qui reste une fois le plastique tassé
FROTTEMENT = {"papier de verre": 0.40, "plastique contre plastique": 0.20}          # prudents tous les deux
RHO_AIR, CX, S_PANNEAU = 1.2, 1.2, 0.356 * 0.253
POIDS, BALOURD = 5.88 * 9.81, 5.88 * 9.81 * 0.048         # tête, panneau et boîte de l'électronique (N) ; leur centre de gravité est à 48 mm de l'axe (N·m) : verification_positions.py
VENTS = (5.0, 10.0, 13.5)                      # m/s : cahier des charges, vent fort, rafale (le trépied élargi bascule avant, à 13,0 : verification_positions.py)


def vent(v):
    """(poussée en N, moment au pied de la base en N·m) : vent de face sur le panneau vertical et sur la tête."""
    q = 0.5 * RHO_AIR * v * v
    p, t = q * CX * S_PANNEAU, q * F.PRISE_AU_VENT
    return p + t, (p * (F.ZT - F.Z_COLL) + t * (160.0 - F.Z_COLL)) / 1000


def formes():
    """Fond, mors et manchon, sans jeu (repère de la base : boulons vers +y)."""
    garde = F.JEU_MANCHON, F.A_BASE
    F.JEU_MANCHON, F.A_BASE = 0.0, 0.0
    try:
        fond, mors = F.p_fond().val(), F.p_mors().val()
    finally:
        F.JEU_MANCHON, F.A_BASE = garde
    c, z0, z1 = TR.MANCHON, F.Z_COLL - 3.0, F.Z_COLL + TR.MANCHON["h"]                   # le manchon, sans sa collerette ni ses arrondis
    m = F.cone_manchon(0.0, z0, z1).cut(cyl_z(c["alesage"], 40, z=z0 - 1)).union(cyl_z(c["bossage"], z1 - c["prof"] - z0, z=z0))
    for k in range(4):                                             # les quatre nervures du bossage
        n = box_span(c["bossage"] / 2 - 0.5, c["alesage"] / 2 + 0.3, -0.8, 0.8, z0, z1 - c["prof"] - 1.0)
        m = m.union(n.rotate((0, 0, 0), (0, 0, 1), TR.A0 - 17.0 - F.A_BASE + 90 * k))
    m = m.cut(cyl_z(3.3, 40, z=z0 - 1)).val()
    return fond, mors, m


def cas():
    """{nom : efforts}, pour verification_casse.calculer."""
    rho = lambda x, z, s: np.hypot(x - s * F.X_SERRE, z - F.ZM)
    appui = lambda x, y, z, s, y0, r: (np.abs(y - y0) < 0.02) & (rho(x, z, s) < r) & (rho(x, z, s) > 2.7)          # r : rondelle de 12 mm, des deux côtés
    dessus = lambda x, y, z: (np.abs(z - F.Z_FOND) < 0.02) & (np.hypot(x, y) > 27.5)                                # portée du socle

    def secteurs(x, y, z):
        a = np.degrees(np.arctan2(y, x)) % 360
        l = [dessus(x, y, z) & (a >= k) & (a < k + 30) for k in range(0, 360, 30)]
        return [(m, x[m].mean(), y[m].mean()) for m in l if m.sum() > 3]

    def boulons(x, y, z):
        return [(appui(x, y, z, s, F.Y_TETE, 6.05), (0, -SERRAGE, 0)) for s in (-1, 1)] + [(appui(x, y, z, s, F.Y_ECROU, 6.05), (0, SERRAGE, 0)) for s in (-1, 1)]

    def renverse(dx, dy, force, moment):
        def e(x, y, z):
            l = secteurs(x, y, z)
            c = np.array([u * dx + v * dy for _m, u, v in l])
            w = moment * 1000 / (c @ (c - c.mean()))
            return [(m, (force * dx / len(l), force * dy / len(l), -w * k - POIDS / len(l))) for (m, _u, _v), k in zip(l, c - c.mean())]
        return e

    def torsion(couple):
        def e(x, y, z):
            l = secteurs(x, y, z)
            w = couple * 1000 / sum(u * u + v * v for _m, u, v in l)
            return [(m, (-w * v, w * u, 0)) for m, u, v in l]
        return e
    force, moment = vent(VENTS[-1])
    moment = moment - force * (F.Z_FOND - F.Z_COLL) / 1000 + BALOURD          # ramené sur le dessus du fond
    return {"serrage": boulons, "rafale, dans l'axe des boulons": renverse(0, 1, force, moment), "rafale, en travers": renverse(1, 0, force, moment),
            "moteur courant bloqué": torsion(C.COUPLE["courant"]), "moteur le plus fort bloqué": torsion(C.COUPLE["fort"])}


def casse(maille=2.6):
    """[(cas, pièce, von Mises, traction en travers des couches en MPa, inclinaison de la base en degrés)], serrage compris."""
    os.makedirs(C.TMP, exist_ok=True)
    pied = lambda x, y, z: [(z < F.Z_COLL - 2.98, (1, 1, 1))]
    X, noeuds, touches, r = C.calculer("base_trepied", [(f, None) for f in formes()], maille, pied, cas())
    s0, lignes = r["serrage"][1], []
    haut = [n for n in noeuds[0] if abs(X[n, 2] - F.Z_FOND) < 0.02 and math.hypot(X[n, 0], X[n, 1]) > 27.5]
    for nom, (U, S) in r.items():
        A = np.column_stack([X[haut][:, :2], np.ones(len(haut))])
        pente = np.linalg.lstsq(A, np.array([U[n][2] for n in haut]), rcond=None)[0][:2]
        for i, piece in enumerate(("fond", "mors", "manchon du trépied")):
            n = [k for k in noeuds[i] if k in S and k not in touches]
            tot = {k: S[k] + (0 if nom == "serrage" else s0[k]) for k in n}
            lignes.append((nom + ("" if nom == "serrage" else ", serrage compris"), piece, C.maximum(C.von_mises(s) for s in tot.values()), C.maximum(float(s[2]) for s in tot.values()), math.degrees(math.hypot(*pente))))
    return lignes


def glissement(mu, serrage):
    """(couple qui fait tourner la base sur le manchon, moment qui la fait basculer sur la collerette, en N·m ; effort qui la soulève, en N)."""
    m, normale = TR.MANCHON, 4 * serrage        # deux demi-mâchoires, chacune tirée par deux boulons
    r = (m["d_haut"] + m["d_bas"]) / 4000
    return mu * normale * r, (mu * normale + POIDS) * m["collerette"] / 2000, mu * normale + POIDS


def main():
    F.regler()
    print(f"serrage : {SERRAGE:.0f} N par boulon M5 ; limites du PETG imprimé : {C.LIMITE:.0f} MPa, et {C.LIMITE_COUCHES:.0f} en travers des couches")
    lignes = casse()
    for nom, piece, vm, q, pente in lignes:
        suite = "" if piece.startswith("manchon") else f" (x{C.LIMITE / vm:.1f}) ; en travers {q:4.1f} MPa (x{C.LIMITE_COUCHES / max(q, 0.1):.1f})"
        print(f"  {nom:52s} {piece:20s} {vm:5.1f} MPa{suite} ; base inclinée de {pente:.2f}°")
    table = {}
    for quoi, mu in FROTTEMENT.items():
        for etat, part in (("tassé de moitié", TASSE), ("neuf", 1.0)):
            table[quoi, etat] = c, b, e = glissement(mu, SERRAGE * part)
            print(f"  {quoi} (frottement {mu:.1f}), serrage {etat} : la base tourne à partir de {c:.1f} N·m, se décolle à partir de {b:.1f} N·m, se soulève à partir de {e:.0f} N")
    print(f"  la boîte tire en permanence {BALOURD:.1f} N·m")
    for v in VENTS:
        f, m = vent(v)
        print(f"  vent de {v:g} m/s : {f:.1f} N, {m:.1f} N·m au pied de la base, {m + BALOURD:.1f} avec le balourd ; tenu " + ", ".join(f"x{table[k][1] / (m + BALOURD):.1f} ({k[0]}, {k[1]})" for k in table))
    print(f"  moteur d'azimut bloqué : {C.COUPLE['courant']:.2f} N·m (courant), {C.COUPLE['fort']:.2f} (le plus fort imaginable)")
    os.makedirs(VM.SORTIE, exist_ok=True)
    with open(os.path.join(VM.SORTIE, "base_trepied.csv"), "w", newline="", encoding="utf-8") as f:
        e = csv.writer(f)
        e.writerow(["calcul", "piece", "von_mises_MPa", "en_travers_des_couches_MPa", "inclinaison_deg", "securite", "securite_en_travers"])
        for nom, piece, vm, q, pente in lignes:
            manchon = piece.startswith("manchon")
            e.writerow([nom, piece, round(vm, 1), round(q, 1), round(pente, 2), "" if manchon else round(C.LIMITE / vm, 1), "" if manchon else round(C.LIMITE_COUCHES / max(q, 0.1), 1)])
        for (quoi, etat), (c, b, s) in table.items():
            e.writerow([f"glissement, {quoi}, serrage {etat}", f"couple {c:.1f} N·m ; basculement {b:.1f} N·m ; soulèvement {s:.0f} N".replace(".", ","), "", "", "", "", ""])
    print(f"écrit : {os.path.join(VM.SORTIE, 'base_trepied.csv')}")


if __name__ == "__main__":
    main()
