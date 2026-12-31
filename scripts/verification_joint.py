#!/usr/bin/env python3
"""
Cas terrestre : avec deux fois moins de vis, le centre de la tête est-il encore aussi rigide ?

verification_casse.py colle les pièces là où elles sont boulonnées. Ici, rien n'est collé : le moyeu, la potence, les pieds des deux bras et l'éclisse se touchent,
frottent, glissent ou s'écartent, et seuls les boulons les serrent. On pousse 5 kg de côté, tout en haut du bras droit, et on regarde de combien le joint seul
le laisse pencher (le bras lui-même plie en plus : verification_casse.py).

Prudent : on ne compte que la moitié du serrage (le PETG se tasse), et les boulons ne se tendent pas davantage quand on pousse. Les crêtes en V, à 45°, sont
remplacées par des faces planes qui frottent comme elles : tan(45° + angle de frottement), soit 1,5 pour un frottement de 0,2.
La version précédente (12 boulons M5 fraisés, 4 vis M4, sans crêtes) a été calculée avec le même modèle, le même serrage et la même poussée : voir ANCIEN.

Tout est calculé, rien n'est mesuré. Besoins en plus : gmsh et CalculiX, comme verification_casse.py.
Écrit « docs (extra)/verification_moteurs/joint.csv ».      Utilisation : python scripts/verification_joint.py   (environ 8 minutes)
"""
import csv
import math
import multiprocessing
import os
import subprocess
import sys

import cadquery as cq
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_fourche as F
import verification_casse as C
import verification_moteurs as VM
from generate_tracker import box_span

SERRAGE = 500.0                                 # N par boulon M5 : la moitié de ce que donnent 1 N·m utile (verification_visserie.py) ; le M8 central serre 3,75 fois plus
MU, MU_CRETES = 0.2, 1.5                        # frottement entre deux faces ; entre deux faces à crêtes
POUSSEE = 50.0                                  # N : 5 kg
BOUT = 80.0                                     # mm : les pieds des bras sont coupés là, à 80 mm de l'axe
ANCIEN = {"vers le milieu": 5.25, "vers l'extérieur": 5.3}           # mm en haut du bras : la version précédente, même calcul
FACES = ((0, 1, 2), (0, 3, 1), (1, 3, 2), (2, 3, 0))                # faces S1 à S4 d'un tétraèdre, dans l'ordre de CalculiX
Z0, Z1 = F.ZP                                   # dessous et dessus des pieds
ZE = Z1 - F.ECLISSE["ep"]                       # dessous de l'éclisse


def pieces():
    """{nom : (forme, axe d'empilement des couches, ou None si elle est pleine)}, sans trous d'inserts, coupées à BOUT."""
    F.regler()
    coupe = lambda w, x0, x1, y0=-60, y1=60: w.intersect(box_span(x0, x1, y0, y1, 0, 130)).val()
    return {"moyeu": (coupe(F.p_moyeu(), -60, 60, -60, 47.4), None), "potence": (coupe(F.p_potence(), -30, 30, -24, 30), 2), "droit": (coupe(F.p_bras(1), 0, BOUT), 1),
            "gauche": (coupe(F.p_bras(-1), -BOUT, 0), 1), "eclisse": (F.p_eclisse().val(), None)}


def mailler(formes, fic):
    """(positions des noeuds, {pièce : (éléments, module de chacun)}) : un maillage par pièce, sans aucun noeud commun."""
    import gmsh
    noeuds, elements, dec = [], {}, 0
    for n, (forme, couches) in formes.items():
        gmsh.initialize()
        gmsh.option.setNumber("General.Terminal", 0)
        cq.Workplane().add(forme).val().exportBrep(f"{fic}_{n}.brep")
        gmsh.model.occ.importShapes(f"{fic}_{n}.brep")
        gmsh.model.occ.synchronize()
        for k, x in {"Mesh.MeshSizeMax": 10.0, "Mesh.MeshSizeMin": 3.0, "Mesh.ElementOrder": 2, "Mesh.SecondOrderLinear": 1, "Mesh.Algorithm3D": 1, "Mesh.Optimize": 1,
                     "General.NumThreads": 2, "Mesh.MeshSizeExtendFromBoundary": 0}.items():
            gmsh.option.setNumber(k, x)
        b = gmsh.model.mesh.field.add("Box")                             # plus fin là où les pièces se touchent
        for k, x in dict(VIn=5.5, VOut=9.0, XMin=-50, XMax=50, YMin=-25, YMax=25, ZMin=Z0 - 12, ZMax=Z0 + 5, Thickness=10).items():
            gmsh.model.mesh.field.setNumber(b, k, x)
        gmsh.model.mesh.field.setAsBackgroundMesh(b)
        gmsh.model.mesh.generate(3)
        tag, xyz, _ = gmsh.model.mesh.getNodes()
        X = np.zeros((int(tag.max()) + 1, 3))
        X[tag.astype(int)] = xyz.reshape(-1, 3)
        q = np.concatenate([e.reshape(-1, 10).astype(int) for g, _t, e in zip(*gmsh.model.mesh.getElements(3)) if g == 11])[:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]
        gmsh.finalize()
        volume = np.einsum("ij,ij->i", np.cross(X[q[:, 1]] - X[q[:, 0]], X[q[:, 2]] - X[q[:, 0]]), X[q[:, 3]] - X[q[:, 0]]) / 6
        q = q[volume > 1e-6]
        e = np.full(len(q), C.E_PLEIN) if couches is None else C.modules(X, q, couches)
        noeuds.append(X)
        elements[n] = (q + dec, np.round(e / 76) * 76)
        dec += len(X)
    return np.concatenate(noeuds), elements


def pencher(sens):
    """De combien le joint seul laisse aller le haut du bras droit (mm), poussé « vers le milieu » ou « vers l'extérieur »."""
    os.makedirs(C.TMP, exist_ok=True)
    fic = os.path.join(C.TMP, "joint_" + ("milieu" if "milieu" in sens else "dehors"))
    X, elements = mailler(pieces(), fic)
    h, k, premier = open(fic + ".inp", "w"), 0, {}
    util = np.unique(np.concatenate([q.ravel() for q, _e in elements.values()]))
    h.write("*NODE,NSET=NALL\n" + "".join(f"{i + 1},{X[i, 0]:.6f},{X[i, 1]:.6f},{X[i, 2]:.6f}\n" for i in util))
    for n, (q, e) in elements.items():
        premier[n] = k
        for v in np.unique(e):
            nom = f"{n}{v:.0f}"
            h.write(f"*ELEMENT,TYPE=C3D10,ELSET={nom}\n" + "".join(f"{k + i + 1}," + ",".join(str(a + 1) for a in q[i]) + "\n" for i in np.nonzero(e == v)[0]))
            h.write(f"*MATERIAL,NAME=M{nom}\n*ELASTIC\n{v},{C.POISSON}\n*SOLID SECTION,ELSET={nom},MATERIAL=M{nom}\n")
        k += len(q)

    def surface(nom, n, ici):
        q, l = elements[n][0], []
        for i, f in enumerate(FACES):
            l += [(premier[n] + j + 1, i + 1) for j in np.nonzero(np.all([ici(*X[q[:, a]].T) for a in f], axis=0))[0]]
        assert l, f"surface {nom} introuvable"
        h.write(f"*SURFACE,NAME={nom},TYPE=ELEMENT\n" + "".join(f"{a},S{b}\n" for a, b in l))
        return nom
    plan_z = lambda z0, x0=-99.0, x1=99.0: lambda x, y, z: (np.abs(z - z0) < 0.02) & (x >= x0) & (x <= x1)
    plan_x = lambda x0: lambda x, y, z: np.abs(x - x0) < 0.02
    bouts = [f(X[np.unique(elements[n][0])][:, 0]) for f, n in ((np.min, "droit"), (np.max, "gauche"))]
    contacts = [(surface("PD", "droit", plan_z(Z0, x1=47)), surface("MD", "moyeu", plan_z(Z0, x0=17)), MU_CRETES),
                (surface("PG", "gauche", plan_z(Z0, x0=-47)), surface("MG", "moyeu", plan_z(Z0, x1=-17)), MU_CRETES),
                (surface("PP", "potence", plan_z(Z0)), surface("MP", "moyeu", plan_z(Z0, -24, 24)), MU_CRETES),
                (surface("BD", "droit", plan_x(bouts[0])), surface("QD", "potence", plan_x(20.0)), MU), (surface("BG", "gauche", plan_x(bouts[1])), surface("QG", "potence", plan_x(-20.0)), MU),
                (surface("ED", "eclisse", plan_z(ZE, x0=18)), surface("FD", "droit", plan_z(ZE, x1=78)), MU_CRETES),
                (surface("EG", "eclisse", plan_z(ZE, x1=-18)), surface("FG", "gauche", plan_z(ZE, x0=-78)), MU_CRETES),
                (surface("EP", "eclisse", plan_z(ZE, -22, 22)), surface("FP", "potence", plan_z(ZE)), MU_CRETES)]
    for i, (a, b, mu) in enumerate(contacts):
        h.write(f"*SURFACE INTERACTION,NAME=I{i}\n*SURFACE BEHAVIOR,PRESSURE-OVERCLOSURE=LINEAR\n8000.,0.02\n*FRICTION\n{mu},3000.\n*CONTACT PAIR,INTERACTION=I{i},TYPE=SURFACE TO SURFACE\n{a},{b}\n")

    x, y, z = X.T
    piece = np.zeros(len(X), int)
    for j, n in enumerate(elements):
        piece[np.unique(elements[n][0])] = j + 1
    de = lambda n, m: np.nonzero((piece == list(elements).index(n) + 1) & m)[0]
    tube = de("moyeu", (np.abs(np.hypot(x, y) - (30 + F.G.AJ["moyeu"]) / 2) < 0.05) & (((z > F.Z_BAS - 0.2) & (z < F.Z_BAS + 7)) | ((z > 58) & (z < 65))))          # tenu par les deux 6806
    assert len(tube) > 20
    h.write("*BOUNDARY\n" + "".join(f"{i + 1},1,3\n" for i in tube))
    charge = {}

    def poser(noeuds, force):
        assert len(noeuds) > 5, "appui de vis introuvable"
        for i in noeuds:
            charge[i] = charge.get(i, 0) + np.array(force, float) / len(noeuds)
    sous = lambda n, x0, y0, z0, r0, r1: de(n, (np.abs(z - z0) < 0.03) & (np.hypot(x - x0, y - y0) > r0) & (np.hypot(x - x0, y - y0) < r1))
    for x0, y0 in F.TROUS_PIED:                                          # chaque boulon : une force sous la rondelle, la même sous l'écrou
        poser(sous("eclisse", x0, y0, Z1 - F.ECLISSE["lamage"], 2.7, 7.9), (0, 0, -SERRAGE))
        poser(sous("moyeu", x0, y0, Z0 - 5.4, 2.7, 5.0), (0, 0, SERRAGE))
    poser(sous("potence", 0, 0, F.Z_SERRE, 4.1, 12.1), (0, 0, -3.75 * SERRAGE))
    poser(de("moyeu", z < X[piece == 1][:, 2].min() + 0.02), (0, 0, 3.75 * SERRAGE))
    bout = de("droit", np.abs(x - BOUT) < 0.02)                         # la poussée du haut du bras, ramenée au bout coupé du pied : un effort et un moment
    zc = z[bout].mean()
    inertie, f = ((z[bout] - zc) ** 2).sum(), -POUSSEE if "milieu" in sens else POUSSEE
    pousse = {i: v.copy() for i, v in charge.items()}
    for i in bout:
        pousse[i] = pousse.get(i, np.zeros(3)) + np.array([f / len(bout) + f * (F.ZT - zc) * (z[i] - zc) / inertie, 0, 0])
    for efforts in (charge, pousse):
        h.write("*STEP,INC=60,NLGEOM=NO\n*STATIC\n1.,1.,0.05,1.\n*CLOAD,OP=NEW\n" + "".join(f"{i + 1},{d + 1},{v[d]:.6e}\n" for i, v in efforts.items() for d in range(3) if abs(v[d]) > 1e-9))
        h.write("*NODE FILE\nU\n*END STEP\n")
    h.close()
    subprocess.run(["ccx", "-i", fic], cwd=C.TMP, stdout=open(fic + ".out", "w"), env=dict(os.environ, OMP_NUM_THREADS="2"))
    U, temps, etapes = None, None, {}                                   # déplacements à la fin de chaque étape
    for l in open(fic + ".frd"):
        if l.startswith("  100C"):
            temps = float(l[12:24])
        elif l.startswith(" -4  DISP"):
            U = {}
        elif l.startswith(" -3") and U is not None:
            etapes[temps], U = U, None
        elif l.startswith(" -1") and U is not None:
            U[int(l[3:13]) - 1] = float(l[13:25])
    assert 2.0 in etapes, f"poussé {sens} : pas d'équilibre, le joint cède"
    angle = lambda u: float((np.array([u[i] for i in bout]) * (z[bout] - zc)).sum() / inertie)
    a = angle(etapes[2.0]) - angle(etapes[1.0])                         # radians, une fois le serrage enlevé
    return abs(a) * (F.ZT - zc), math.degrees(abs(a))


def main():
    with multiprocessing.get_context("spawn").Pool(2) as p:
        r = dict(zip(ANCIEN, p.map(pencher, ANCIEN)))
    for sens, (mm, degres) in r.items():
        print(f"5 kg poussés {sens}, en haut du bras droit : le joint penche de {degres:.2f}°, soit {mm:.1f} mm en haut du bras ; version précédente {ANCIEN[sens]:g} mm")
        assert mm < ANCIEN[sens], "moins rigide qu'avant"
    if "--rien-ecrire" not in sys.argv:
        with open(os.path.join(VM.SORTIE, "joint.csv"), "w", newline="", encoding="utf-8") as f:
            e = csv.writer(f)
            e.writerow(["5_kg_pousses_en_haut_du_bras_droit", "joint_seul_mm", "joint_seul_degres", "version_precedente_mm"])
            for sens, (mm, degres) in r.items():
                e.writerow([sens, round(mm, 1), round(degres, 2), ANCIEN[sens]])
        print(f"écrit : {VM.SORTIE}")


if __name__ == "__main__":
    main()
