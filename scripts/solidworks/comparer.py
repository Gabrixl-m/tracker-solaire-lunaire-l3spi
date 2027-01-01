#!/usr/bin/env python3
"""
Les pièces sorties du vrai SolidWorks sont-elles les mêmes que celles dessinées par les scripts Python ?

À côté de chaque .SLDPRT, la macro enregistre la même pièce en STEP. Ce script compare chacun de ces STEP à la pièce que scripts/generate_fourche.py dessine au moment où on le lance :
  - des points pris sur toutes les faces de chaque forme, dans les deux sens, doivent se trouver sur l'autre ;
  - l'encombrement et le nombre de corps doivent être les mêmes ;
  - sur les pièces sans filet ni dents, les deux formes sont aussi soustraites l'une de l'autre, dans les deux sens : il ne doit rien rester.
C'est un contrôle extérieur : il ne se sert ni des mesures de la macro, ni de references.json.

L'assemblage et les pièces achetées sont relus par relire.py.

Utilisation : python scripts/solidworks/comparer.py ["dossier Pieces SolidWorks"] [pièce...]        (quelques minutes pour tout ; la couronne est la plus longue)
"""
import multiprocessing
import os
import sys
import time

import cadquery as cq
import numpy as np
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verifier as V

DOSSIER = os.path.join(V.R.F.RG.SOLIDWORKS, "Pieces SolidWorks")
TOL = 0.01                                    # mm et mm3 : la même limite que la macro
MORCEAUX = 8                                  # chaque liste de faces est partagée en 8, pour occuper tous les processeurs
_memo = {}


def d_un_bloc(x):
    """Ce que rend CadQuery (plan de travail ou forme) -> une seule forme."""
    return x if isinstance(x, cq.Shape) else x.val() if x.size() == 1 else cq.Compound.makeCompound(x.vals())


def formes(dossier, i):
    """(nom, pièce de SolidWorks, pièce de Python), dans le même repère."""
    if i not in _memo:
        p = V.R.PIECES[i][0]()
        s = d_un_bloc(cq.importers.importStep(os.path.join(dossier, "STEP", p.nom + ".STEP")))
        _memo[i] = p.nom, s.moved(p.vers.inverse), d_un_bloc(p.original())
    return _memo[i]


def surfaces(t):
    """Une part des faces de l'une contre l'autre : (pièce, plus grand écart en mm, nombre de points)."""
    dossier, i, sens, k = t
    _nom, a, b = formes(dossier, i)
    if sens:
        a, b = b, a
    cibles = b.Faces()
    bt = np.array([(x.xmin, x.ymin, x.zmin, x.xmax, x.ymax, x.zmax) for x in (f.BoundingBox() for f in cibles)])
    faces = a.Faces()
    par_face, pire, n = 4 if len(faces) > 500 else 12, 0.0, 0
    for f in faces[k::MORCEAUX]:
        pts, _triangles = f.tessellate(0.05, 0.2)
        for p in pts[::max(1, len(pts) // par_face)][:par_face]:
            q, sommet, d = np.array(p.toTuple()), cq.Vertex.makeVertex(*p.toTuple()).wrapped, float("inf")
            loin = np.linalg.norm(np.maximum(np.maximum(bt[:, :3] - q, q - bt[:, 3:]), 0), axis=1)
            for j in np.argsort(loin):                                  # les faces les plus proches d'abord
                if loin[j] >= d or d < 1e-7:
                    break
                d = min(d, BRepExtrema_DistShapeShape(sommet, cibles[j].wrapped).Value())
            pire, n = max(pire, d), n + 1
    return i, pire, n


def matiere(t):
    """(pièce, nom, écart d'encombrement, corps de chaque forme, matière en trop et en moins, ou None pour un filet ou des dents)."""
    dossier, i = t
    nom, a, b = formes(dossier, i)
    boite = max(abs(x - y) for x, y in zip(V.boite(a), V.boite(b)))
    return i, nom, boite, (len(a.Solids()), len(b.Solids())), None if nom in V.PAR_POINTS else (V.volume(a.cut(b)), V.volume(b.cut(a)))


def main():
    choix, t0 = sys.argv[1:], time.time()
    dossier = choix.pop(0) if choix and os.path.isdir(choix[0]) else DOSSIER
    if not os.path.isdir(os.path.join(dossier, "STEP")):
        print(__doc__)
        return 2
    noms = [r().nom for r, _n in V.R.PIECES]
    a_faire = [i for i, n in enumerate(noms) if not choix or n in choix]
    absents = [noms[i] for i in a_faire if not os.path.exists(os.path.join(dossier, "STEP", noms[i] + ".STEP"))]
    a_faire = [i for i in a_faire if noms[i] not in absents]
    bonnes = total = 0
    with multiprocessing.get_context("spawn").Pool(min(8, os.cpu_count() or 1)) as pool:
        attente = {i: [0.0, 0, 2 * MORCEAUX] for i in a_faire}
        m = pool.map_async(matiere, [(dossier, i) for i in a_faire], 1)
        for i, d, n in pool.imap(surfaces, [(dossier, i, s, k) for i in a_faire for s in (0, 1) for k in range(MORCEAUX)]):
            e = attente[i]
            e[0], e[1], e[2] = max(e[0], d), e[1] + n, e[2] - 1
        for i, nom, boite, corps, reste in m.get():
            d, n, _ = attente[i]
            ok = n > 0 and d < TOL and boite < TOL and corps[0] == corps[1] and (reste is None or max(reste) < TOL)
            bonnes, total = bonnes + ok, total + n
            print(f"{'identique' if ok else 'DIFFÉRENTE':10s} {nom:26s} écart maxi {d:.5f} mm sur {n} points, encombrement {boite:.5f} mm, corps {corps[0]}/{corps[1]}"
                  + ("" if reste is None else f", matière en trop {reste[0]:.5f}, en moins {reste[1]:.5f} mm3"))
    for n in absents:
        print(f"ABSENTE    {n}")
    print(f"=== {bonnes} pièce(s) identique(s) sur {len(a_faire) + len(absents)}, {total} points, {time.time() - t0:.0f} s ===")
    return 0 if bonnes and bonnes == len(a_faire) + len(absents) else 1


if __name__ == "__main__":
    sys.exit(main())
