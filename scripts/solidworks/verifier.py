#!/usr/bin/env python3
"""
Les pièces décrites pour SolidWorks (recettes.py) sont-elles identiques aux pièces d'origine ?

Chaque pièce est reconstruite fonction par fonction, puis comparée au fichier STEP du dépôt, celui qu'on imprime :
  - les deux formes sont soustraites l'une de l'autre, dans les deux sens : il ne doit rien rester ;
  - pour les pièces à filet ou à dents (surfaces en hélice, trop longues ou trop délicates à soustraire), des centaines de points pris sur toutes les faces de
    chaque forme doivent se trouver sur l'autre.
On vérifie aussi que toutes les esquisses sont totalement contraintes, que chaque fonction change vraiment la pièce, et qu'aucune étape ne crée de matière d'épaisseur
nulle (OpenCascade l'accepte, pas SolidWorks). Les volumes, surfaces et centres de gravité après chaque fonction, et un point sur chaque face, sont écrits dans references.json : la macro s'y compare.

Utilisation : python scripts/solidworks/verifier.py [pièce...]        (une minute et demie pour tout)
"""
import json
import math
import multiprocessing
import os
import sys
import time

import cadquery as cq
from cadquery import Vector
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
from esquisses import PLANS, coter
import recettes as R

F = R.F
REFERENCES = os.path.join(ICI, "references.json")
PAR_POINTS = ("Vis_Sans_Fin", "Molette_Vis", "Couronne_Azimut", "Ferrure_Secteur", "Eprouvette_Ajustements")
TOL_POINTS = 1e-4                             # mm
NB_DENTS = 100                                # points de contrôle sur les dents, qui se répètent ; partout ailleurs, un point par face


def fichier_step(nom):
    return os.path.join(F.OUT_IMPR, F.nom_fichier(nom) + ".step") if nom in F.IMPRIMEES else os.path.join(F.OUT, nom + ".step")


def orientation(nom):
    return F.ORIENT.get(nom, ()) if nom in F.IMPRIMEES else [(F.X_, 90)] if nom == "Support_Essai" else []


def proprietes(s, eps=1e-6):
    """(volume, centre de gravité, surface), par une intégration fine : le calcul ordinaire se trompe de 0,03 % sur les filets coupés en biais."""
    v, a = GProp_GProps(), GProp_GProps()
    for x in s.Solids():
        g = GProp_GProps()
        BRepGProp.VolumeProperties_s(x.wrapped, g, eps, False, False)
        v.Add(g)
    BRepGProp.SurfaceProperties_s(s.wrapped, a, eps, False)
    c = v.CentreOfMass()
    return v.Mass(), (c.X(), c.Y(), c.Z()), a.Mass()


def boite(s):
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(s.wrapped, b, False, False)
    return b.Get()


def volume(s):
    return sum(x.Volume() for x in s.Solids()) if s.Solids() else 0.0


def centrer(s):
    """La forme posée sur z = 0 et centrée, d'après ses dimensions exactes."""
    x0, y0, z0, x1, y1, _z1 = boite(s)
    return s.moved(cq.Location(Vector(-(x0 + x1) / 2, -(y0 + y1) / 2, -z0)))


def coucher(s, p):
    """La pièce reconstruite, remise dans le repère d'origine puis couchée comme dans le fichier à imprimer."""
    s = s.moved(p.vers.inverse)
    for axe, a in orientation(p.nom):
        s = s.rotate(Vector(0, 0, 0), Vector(*axe), a)
    return centrer(s)


def aretes_nulles(s):
    """Arêtes qui ne séparent pas deux faces : matière d'épaisseur nulle."""
    from OCP.BRep import BRep_Tool
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
    from OCP.TopExp import TopExp
    from OCP.TopoDS import TopoDS
    from OCP.TopTools import TopTools_IndexedDataMapOfShapeListOfShape
    m = TopTools_IndexedDataMapOfShapeListOfShape()
    TopExp.MapShapesAndAncestors_s(s.wrapped, TopAbs_EDGE, TopAbs_FACE, m)
    return sum(1 for i in range(1, m.Extent() + 1) if not BRep_Tool.Degenerated_s(TopoDS.Edge_s(m.FindKey(i))) and m.FindFromIndex(i).Size() != 2)


def points(s, n):
    """Au plus n points pris sur les faces, toutes représentées : les sommets d'un maillage grossier, qui sont exactement sur les surfaces."""
    faces = s.Faces()
    k, out = max(1, n // len(faces)), []
    for f in faces:
        v, _t = f.tessellate(0.2, 0.5)
        pas = max(1, len(v) // k)
        out += v[::pas][:k]
    return out[::max(1, len(out) // n)]


def ecart_points(a, b, n=400):
    """Plus grande distance entre des points des faces de a et la surface de b."""
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    coque = cq.Compound.makeCompound(b.Faces()).wrapped
    d = BRepExtrema_DistShapeShape()
    d.LoadS2(coque)
    pire = 0.0
    for p in points(a, n):
        d.LoadS1(cq.Vertex.makeVertex(*p.toTuple()).wrapped)
        d.Perform()
        pire = max(pire, d.Value())
    return pire


def point_de(f):
    """Un point au milieu de la face, exactement sur sa surface et dans ses contours."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf
    sommet = lambda p: cq.Vertex.makeVertex(*p.toTuple()).wrapped

    def candidats():
        v, t = f.tessellate(0.1, 0.3)
        for k in sorted(t, key=lambda k: (v[k[1]] - v[k[0]]).cross(v[k[2]] - v[k[0]]).Length, reverse=True):
            yield (v[k[0]] + v[k[1]] + v[k[2]]) / 3
        for a in f.Edges():                                       # anneau très étroit : à mi-chemin entre deux arêtes
            for b in f.Edges():
                if not a.isSame(b):
                    p = a.positionAt(0.37)
                    yield (p + Vector(BRepExtrema_DistShapeShape(sommet(p), b.wrapped).PointOnShape2(1))) / 2
    for c in candidats():
        q = Vector(GeomAPI_ProjectPointOnSurf(c.toPnt(), BRep_Tool.Surface_s(f.wrapped)).NearestPoint())
        if BRepExtrema_DistShapeShape(sommet(q), f.wrapped).Value() < 1e-6:
            return [round(x, 6) for x in q.toTuple()]
    raise AssertionError("face sans point de contrôle")


def points_de_controle(s):
    """Un point sur chaque face. Sur les flancs des dents, NB_DENTS points répartis : les dents se répètent."""
    dents = [f for f in s.Faces() if f.geomType() == "BSPLINE"]
    return [point_de(f) for f in [f for f in s.Faces() if f.geomType() != "BSPLINE"] + dents[::max(1, math.ceil(len(dents) / NB_DENTS))]]


def esquisses(p):
    """Contrôle de la cotation : [(fonction, degrés de liberté restants, nombre de cotes)]."""
    out = []
    for f in p.fonctions:
        if f.genre == "extrusion":
            _r, c, libre = coter(f.contours, ["XYZ"[i] for i in PLANS[f.axe]])
            out.append((f.nom, libre, len(c)))
    return out


def controler(i):
    """Une pièce : (nom, identique ?, phrase, références)."""
    t0 = time.time()
    p = R.PIECES[i][0]()
    nuls, vaines, etapes = [], [], []

    def etape(f, x):
        v, c, a = proprietes(x)
        if abs(v - (etapes[-1][1] if etapes else 0)) < 1e-4:
            vaines.append(f.nom)
        etapes.append([f.nom, v, *c, a])
        if aretes_nulles(x) or not x.isValid():
            nuls.append(f.nom)
    s = p.construire(etape)
    ref = cq.importers.importStep(fichier_step(p.nom))
    ref = centrer(ref.val() if ref.size() == 1 else cq.Compound.makeCompound(ref.vals()))
    t = coucher(s, p)
    (va, ca, sa), (vb, cb, sb) = proprietes(t), proprietes(ref)
    dim = max(abs(a - b) for a, b in zip(boite(t), boite(ref)))
    if p.nom in PAR_POINTS:
        e = max(ecart_points(t, ref), ecart_points(ref, t))
        ok, dit = e < TOL_POINTS, f"écart entre les surfaces {e:.5f} mm"
    else:
        a, b = volume(t.cut(ref)), volume(ref.cut(t))
        ok, dit = a + b < 1e-3 and abs(va - vb) < 1e-3 and abs(sa - sb) < 1e-2 and math.dist(ca, cb) < 1e-5, f"en trop {a:.6f}, en moins {b:.6f} mm3"
    e = esquisses(p)
    libres = [n for n, l, _c in e if l]
    ok = ok and dim < 1e-3 and not nuls and not libres and not vaines
    phrase = (f"{'identique' if ok else 'DIFFÉRENTE':10s} {p.nom:26s} {len(p.fonctions):3d} fonctions, {sum(x[2] for x in e):3d} cotes ; {dit} ; volume {va:.3f} / {vb:.3f}, "
              f"surface {sa:.3f} / {sb:.3f} ; {time.time() - t0:.0f} s" + (f" ; épaisseur nulle : {nuls}" if nuls else "") + (f" ; sous-contraintes : {libres}" if libres else "") + (f" ; sans effet, SolidWorks les refuserait : {vaines}" if vaines else ""))
    return p.nom, ok, phrase, dict(etapes=etapes, fonctions=len(p.fonctions), cotes=sum(x[2] for x in e), faces=len(s.Faces()), points=points_de_controle(s))


def main():
    choix, t0 = sys.argv[1:], time.time()
    noms = {r().nom: i for i, (r, _n) in enumerate(R.PIECES)}
    lents = ["Couronne_Azimut", "Eprouvette_Ajustements", "Ferrure_Secteur", "Vis_Sans_Fin", "Molette_Vis"]
    a_faire = sorted((i for n, i in noms.items() if not choix or n in choix), key=lambda i: next((k for k, n in enumerate(lents) if noms[n] == i), 99))
    memo = json.load(open(REFERENCES, encoding="utf-8")) if os.path.exists(REFERENCES) else {}
    mauvaises = 0
    with multiprocessing.get_context("spawn").Pool(min(4, len(a_faire))) as pool:
        for nom, ok, phrase, ref in pool.imap_unordered(controler, a_faire):
            print(phrase, flush=True)
            mauvaises += not ok
            memo[nom] = ref
    with open(REFERENCES, "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(f'"{n}": {json.dumps(memo[n], ensure_ascii=False)}' for n in noms if n in memo) + "\n}\n")      # une ligne par pièce
    print(f"{sum(memo[n]['fonctions'] for n in noms if n in memo)} fonctions, {sum(memo[n]['cotes'] for n in noms if n in memo)} cotes ; {mauvaises} pièce(s) différente(s) ; {time.time() - t0:.0f} s")
    return mauvaises


if __name__ == "__main__":
    sys.exit(main())
