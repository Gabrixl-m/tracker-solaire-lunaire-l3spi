"""
Un faux SolidWorks, pour essayer la macro sans SolidWorks (voir essai_macro.py).

Il répond aux commandes de l'API que la macro utilise. Chaque appel est d'abord contrôlé contre api_solidworks.json, tiré des définitions officielles de
SolidWorks 2015 et 2024 : la commande existe, avec ce nombre et ces types d'arguments. Les pièces sont vraiment construites, avec OpenCascade.

Il est volontairement tatillon :
  - une esquisse dont les traits ne partagent pas leurs bouts n'est pas fermée ;
  - une relation ou une cote fausse, ou en trop, est signalée ; les degrés de liberté restants sont calculés ;
  - une extrusion qui n'enlève rien, ou qui laisse de la matière d'épaisseur nulle, est refusée ;
  - ce que la documentation ne dit pas clairement (sens par défaut, sens des décalages, de l'hélice, des axes...) se règle par HUMEURS : la macro doit réussir
    avec toutes.
"""
import json
import math
import os
import re
import sys

import cadquery as cq
import numpy as np
from cadquery import Vector

ICI = os.path.dirname(os.path.abspath(__file__))
API = json.load(open(os.path.join(ICI, "api_solidworks.json"), encoding="utf-8"))

HUMEURS = {
    # cut : sens par défaut d'un enlèvement (-1 : contre la normale) ; decal : le décalage de départ se compte le long de la normale, ou dans le sens de la fonction ;
    # soude : les bouts confondus sont fusionnés d'office ; horaire : « Clockwised » donne un filet à droite ; base : angle de départ de l'hélice, en quarts de tour ;
    # axe : sens de l'axe créé par deux plans ; plan : sens d'un plan décalé ; vides : une esquisse vide est gardée ; balayage : alignement qui marche ;
    # noms : deux points s'alignent par le nom de la relation (sinon, seulement par son numéro) ; egal : deux rayons égaux sont acceptés ; origine : la façon de la
    # désigner qui marche ; matrice : on peut lire la matrice d'une esquisse
    "documentee": dict(cut=-1, decal="normale", soude=True, horaire=False, base=0, axe=1, plan=1, vides=False, balayage=0, ordre=(2, 1, 0), noms=True, egal=True, origine=0, matrice=True),
    "contraire": dict(cut=1, decal="sens", soude=False, horaire=True, base=1, axe=-1, plan=-1, vides=True, balayage=10, ordre=(0, 1, 2), noms=False, egal=False, origine=2, matrice=False),
}
# noms écrits dans la documentation de SketchAddConstraints, et numéro de chaque relation (swConstraintType_e) ; les autres noms sont ignorés sans rien dire
RELATIONS = {"sgHORIZONTAL2D": 4, "sgVERTICAL2D": 5, "sgTANGENT": 6, "sgCOINCIDENT": 9, "sgSAMELENGTH": 14, "sgFIXED": 17, "sgHORIZONTALPOINTS2D": 25, "sgVERTPOINTS2D": 26}


class Refus(Exception):
    """Erreur de programmation de la macro : commande inexistante, mauvais arguments..."""


class Absente(Refus):
    """Commande qui existe, mais pas dans la version de SolidWorks simulée : la macro doit s'en passer."""


BONS = {"double": (int, float), "int": (int, float), "short": (int, float), "bool": (bool, int), "string": (str,)}


class Faux:
    """Objet de SolidWorks simulé : ses méthodes et propriétés (lire_X, ecrire_X) sont contrôlées contre l'API."""
    INTERFACES = ()
    appels = {}

    def signature(self, nom, prefixe=""):
        for i in self.INTERFACES:
            if prefixe + nom in API[i]:
                return i, API[i][prefixe + nom]
        raise Refus(f"{'/'.join(self.INTERFACES)} n'a pas « {prefixe}{nom} »")

    def genre(self, nom):
        """(« m » méthode, « p » propriété ou « », nombre d'arguments)"""
        if hasattr(type(self), "lire_" + nom) or hasattr(type(self), "ecrire_" + nom):
            return "p", 0
        if nom[0].isupper() and callable(getattr(type(self), nom, None)):
            try:
                return "m", len(self.signature(nom)[1]["args"])
            except Refus:
                return "m", len(self.signature(nom, "get_")[1]["args"])     # propriété avec argument
        self.signature(nom, "" if any(nom in API[i] for i in self.INTERFACES) else "get_")
        raise Refus(f"{type(self).__name__}.{nom} existe dans l'API mais pas dans ce faux SolidWorks")

    def appeler(self, nom, params):
        try:
            i, sig = self.signature(nom)
        except Refus:
            i, sig = self.signature(nom, "get_")
        args = sig["args"]
        if len(args) != len(params):
            raise Refus(f"{i}.{nom} attend {len(args)} arguments, pas {len(params)}")
        for (n, t), v in zip(args, params):
            t = t.replace("ref ", "")
            if t in BONS and (not isinstance(v, BONS[t]) or t in ("double", "int", "short") and isinstance(v, bool)):
                raise Refus(f"{i}.{nom} : {n} doit être {t}, pas {v!r}")
            if t in ("int", "short") and float(v) != int(v):
                raise Refus(f"{i}.{nom} : {n} doit être entier, pas {v!r}")
        Faux.appels[f"{i}.{nom}"] = Faux.appels.get(f"{i}.{nom}", 0) + 1
        return getattr(self, nom)(*params)

    def lire(self, nom):
        if not hasattr(self, "lire_" + nom):
            return self.__dict__.get("valeur_" + nom, 0)                     # LibreOffice lit une propriété avant de l'écrire
        i, _s = self.signature(nom, "get_")
        Faux.appels[f"{i}.{nom}"] = Faux.appels.get(f"{i}.{nom}", 0) + 1
        return getattr(self, "lire_" + nom)()

    def ecrire(self, nom, v):
        i, _s = self.signature(nom, "set_")
        Faux.appels[f"{i}.{nom}"] = Faux.appels.get(f"{i}.{nom}", 0) + 1
        self.__dict__["valeur_" + nom] = v
        getattr(self, "ecrire_" + nom)(v)


# ---------------------------------------------------------------------------
# COORDONNÉES

class Transformation(Faux):
    INTERFACES = ("IMathTransform",)

    def __init__(self, M, o, lisible=True):
        self.M, self.o, self.lisible = M, o, lisible                        # p' = M (p - o), en mètres

    def appliquer(self, p):
        return self.M @ (np.array(p, float) - self.o)

    def lire_ArrayData(self):
        """16 nombres : les images des axes X, Y et Z, celle de l'origine, l'échelle, et trois nombres inutiles."""
        if not self.lisible:
            return None
        t = self.appliquer((0, 0, 0))
        return tuple(float(v) for e in np.eye(3) for v in self.appliquer(e) - t) + tuple(float(v) for v in t) + (1.0, 0.0, 0.0, 0.0)


class PointMath(Faux):
    INTERFACES = ("IMathPoint",)

    def __init__(self, p):
        self.p = [float(x) for x in p]

    def MultiplyTransform(self, t):
        return PointMath(t.appliquer(self.p))

    def lire_ArrayData(self):
        return tuple(float(x) for x in self.p)


class Maths(Faux):
    INTERFACES = ("IMathUtility",)

    def CreatePoint(self, a):
        assert len(a) == 3, a
        return PointMath(a)


# ---------------------------------------------------------------------------
# FONCTIONS DE L'ARBRE DE CRÉATION

class Dimension(Faux):
    INTERFACES = ("IDimension",)

    def __init__(self, nom, valeur, lieu):
        self.nom, self.valeur, self.lieu = nom, valeur, lieu                # valeur en mètres

    def lire_Name(self):
        return self.nom

    def ecrire_Name(self, n):
        assert n not in [d.nom for d in self.lieu.cotes if d is not self], f"cote « {n} » en double dans {self.lieu.nom}"
        self.nom = n

    def lire_SystemValue(self):
        return float(self.valeur)


class Affichage(Faux):
    INTERFACES = ("IDisplayDimension",)

    def __init__(self, d):
        self.d = d

    def GetDimension2(self, k):
        return self.d


class Fonction(Faux):
    INTERFACES = ("IFeature",)

    def __init__(self, doc, genre, nom):
        self.doc, self.sorte, self.nom = doc, genre, nom
        self.cotes, self.avant, self.outils = [], None, []
        doc.arbre.append(self)

    def lire_Name(self):
        return self.nom

    def ecrire_Name(self, n):
        assert n and "@" not in n and n not in [f.nom for f in self.doc.arbre if f is not self], f"nom de fonction « {n} » en double ou interdit"
        self.nom = n

    def GetTypeName2(self):
        return self.sorte

    def GetNextFeature(self):
        k = self.doc.arbre.index(self)
        return self.doc.arbre[k + 1] if k + 1 < len(self.doc.arbre) else None

    def Select2(self, ajoute, marque):
        assert self in self.doc.arbre, f"{self.nom} a été supprimée"
        self.doc.choisir(self, ajoute, marque)
        return True

    def GetSpecificFeature2(self):
        return getattr(self, "objet", None)

    def GetFirstDisplayDimension(self):
        self._aff = [Affichage(d) for d in self.cotes]
        return self._aff[0] if self._aff else None

    def GetNextDisplayDimension(self, a):
        k = next(i for i, x in enumerate(self._aff) if x.d is a.d)
        return self._aff[k + 1] if k + 1 < len(self._aff) else None


class Plan(Faux):
    """Plan de référence : axe normal (0, 1, 2), cote, et les directions x et y de ses esquisses."""
    INTERFACES = ("IRefPlane",)
    REPERES = {2: ((1, 0, 0), (0, 1, 0), (0, 0, 1)), 1: ((1, 0, 0), (0, 0, -1), (0, 1, 0)), 0: ((0, 0, -1), (0, 1, 0), (1, 0, 0))}

    def __init__(self, axe, h=0.0):
        self.axe, self.h = axe, h
        self.M = np.array(self.REPERES[axe], float)
        self.o = self.M[2] * h

    def monde(self, x, y):
        return self.o + self.M[0] * x + self.M[1] * y


# ---------------------------------------------------------------------------
# ESQUISSES

class PointEsq(Faux):
    INTERFACES = ("ISketchPoint",)

    def __init__(self, esq, x, y):
        self.esq, self.x, self.y = esq, float(x), float(y)

    def lire_X(self):
        return self.x

    def lire_Y(self):
        return self.y

    def Select4(self, ajoute, donnees):
        d = self.esq.doc
        if self is d.origine and d.humeur["origine"] != 0:
            return False
        d.choisir(self, ajoute, donnees.marque if donnees else 0)
        return True


class TraitEsq(Faux):
    INTERFACES = ("ISketchSegment",)

    def __init__(self, esq, genre, a=None, b=None, c=None, r=0.0, sens=1, axe=False):
        self.esq, self.sorte, self.a, self.b, self.c, self.r, self.sens, self.axe = esq, genre, a, b, c, r, sens, axe

    def Select4(self, ajoute, donnees):
        self.esq.doc.choisir(self, ajoute, donnees.marque if donnees else 0)
        return True


class Choix(Faux):
    INTERFACES = ("ISelectData",)
    marque = 0

    def ecrire_Mark(self, m):
        self.marque = m


class Esquisse(Faux):
    INTERFACES = ("ISketch",)

    def __init__(self, doc, plan):
        self.doc, self.plan, self.traits, self.relations, self.cotes = doc, plan, [], [], []

    def lire_ModelToSketchTransform(self):
        return Transformation(self.plan.M, self.plan.o, self.doc.humeur["matrice"])

    def lire_RelationManager(self):
        return GestionRelations(self)

    def points(self):
        out = []
        for t in self.traits:
            for p in (t.a, t.b, t.c):
                if p is not None and p not in out:
                    out.append(p)
        return out

    def GetSketchPoints2(self):
        p = self.points()
        return tuple(p) if p else None

    def GetSketchSegments(self):
        return tuple(self.traits) if self.traits else None

    def point(self, x, y):
        if self.doc.humeur["soude"]:
            for p in self.points():
                if abs(p.x - x) < 1e-9 and abs(p.y - y) < 1e-9:
                    return p
        return PointEsq(self, x, y)

    def ajouter(self, t):
        self.traits.append(t)
        return t

    # --- contraintes : rang du jacobien, par différences finies
    def degres(self):
        """(degrés de liberté restants, contraintes en trop)"""
        pts, ronds = self.points(), [t for t in self.traits if t.sorte != "L"]
        x0 = np.array([v for p in pts for v in (p.x, p.y)] + [t.r for t in ronds]) * 1000
        rang, rr = {id(p): 2 * i for i, p in enumerate(pts)}, {id(t): 2 * len(pts) + i for i, t in enumerate(ronds)}
        P = lambda x, p: x[rang[id(p)]:rang[id(p)] + 2] if id(p) in rang else np.zeros(2)     # l'origine

        def residus(x):
            e = []
            for t in ronds:
                if t.sorte == "A":
                    e += [np.hypot(*(P(x, q) - P(x, t.c))) - x[rr[id(t)]] for q in (t.a, t.b)]
            n_arcs = len(e)
            for g, o in self.relations + [("cote", d.def_) for d in self.cotes]:
                if g == 17:
                    for s in o:
                        for p in ([s] if isinstance(s, PointEsq) else [q for q in (s.a, s.b, s.c) if q]):
                            e += list(P(x, p))
                    continue
                if g == "cote":
                    k = o[0]
                    if k in "DR":
                        e.append(x[rr[id(o[1])]])
                    else:
                        e.append((P(x, o[1]) - P(x, o[2]))[0 if k == "x" else 1])
                    continue
                a, b = (list(o) + [None])[:2]
                if g in (4, 5):
                    e.append((P(x, a.a) - P(x, a.b))[1 if g == 4 else 0])
                elif g in (25, 26):
                    e.append((P(x, a) - P(x, b))[1 if g == 25 else 0])
                elif g == 9:
                    e += list(P(x, a) - P(x, b))
                elif g == 14:
                    e.append(x[rr[id(a)]] - x[rr[id(b)]])
                elif g == 6:
                    p = next(q for q in (a.a, a.b) if q in (b.a, b.b))
                    d = [P(x, t.b) - P(x, t.a) if t.sorte == "L" else np.array([-(P(x, p) - P(x, t.c))[1], (P(x, p) - P(x, t.c))[0]]) for t in (a, b)]
                    e.append((d[0][0] * d[1][1] - d[0][1] * d[1][0]) / np.hypot(*d[0]) / np.hypot(*d[1]) * 10)
                else:
                    raise Refus(f"relation {g}")
            return np.array(e), n_arcs
        e0, n_arcs = residus(x0)
        if not len(e0):
            return len(x0), 0
        J = np.zeros((len(e0), len(x0)))
        for i in range(len(x0)):
            h = np.zeros(len(x0))
            h[i] = 1e-4
            J[:, i] = (residus(x0 + h)[0] - residus(x0 - h)[0]) / 2e-4
        r = np.linalg.matrix_rank(J, tol=1e-6)
        fixes = any(g == 17 for g, _o in self.relations)
        return len(x0) - r, 0 if fixes else len(e0) - r

    def GetConstrainedStatus(self):
        libres, trop = self.degres()
        return 4 if trop else 3 if libres == 0 else 2

    # --- contours fermés
    def fils(self):
        """Contours fermés : listes de traits orientés, d'après les points PARTAGÉS. None s'il reste un bout libre."""
        reste, out = [t for t in self.traits if not t.axe], []
        while reste:
            t = reste.pop(0)
            if t.sorte == "C":
                out.append([(t, False)])
                continue
            fil, bout = [(t, False)], t.b
            while bout is not t.a:
                suite = [s for s in reste if s.sorte != "C" and (s.a is bout or s.b is bout)]
                if len(suite) != 1:
                    return None
                s = suite[0]
                reste.remove(s)
                fil.append((s, s.b is bout))
                bout = s.a if s.b is bout else s.b
            out.append(fil)
        return out

    def faces(self):
        """Faces planes de l'esquisse (mm), trous compris."""
        fils = self.fils()
        if not fils:
            return None
        V = lambda x, y: Vector(*(self.plan.monde(x, y) * 1000))
        w = []
        for f in fils:
            e = []
            for t, _inv in f:
                if t.sorte == "L":
                    e.append(cq.Edge.makeLine(V(t.a.x, t.a.y), V(t.b.x, t.b.y)))
                elif t.sorte == "C":
                    e.append(cq.Edge.makeCircle(t.r * 1000, V(t.c.x, t.c.y), Vector(*self.plan.M[2])))
                else:
                    a, b = (math.atan2(p.y - t.c.y, p.x - t.c.x) for p in (t.a, t.b))
                    d = (b - a) % (2 * math.pi) if t.sens > 0 else -((a - b) % (2 * math.pi))
                    e.append(cq.Edge.makeThreePointArc(V(t.a.x, t.a.y), V(t.c.x + t.r * math.cos(a + d / 2), t.c.y + t.r * math.sin(a + d / 2)), V(t.b.x, t.b.y)))
            w.append(cq.Wire.assembleEdges(e))
        pleines = [cq.Face.makeFromWires(x) for x in w]
        boites = [x.BoundingBox() for x in w]

        def dans(i, j):
            a, b = boites[i], boites[j]
            return i != j and pleines[i].Area() < pleines[j].Area() and a.xmin >= b.xmin - 1e-6 and a.xmax <= b.xmax + 1e-6 and a.ymin >= b.ymin - 1e-6 and a.ymax <= b.ymax + 1e-6 \
                and a.zmin >= b.zmin - 1e-6 and a.zmax <= b.zmax + 1e-6
        return [cq.Face.makeFromWires(w[j], [w[i] for i in range(len(w)) if dans(i, j)]) for j in range(len(w)) if not any(dans(j, k) for k in range(len(w)))]


class Relation(Faux):
    INTERFACES = ("ISketchRelation",)


class GestionRelations(Faux):
    INTERFACES = ("ISketchRelationManager",)

    def __init__(self, esq):
        self.esq = esq

    def GetRelationsCount(self, filtre):
        assert filtre == 0
        return len(self.esq.relations) + len(self.esq.cotes)

    def AddRelation(self, objets, genre):
        assert self.esq.doc.active is self.esq and isinstance(objets, tuple) and None not in objets
        return Relation() if self.esq.doc.relier(list(objets), int(genre)) else None


class GestionEsquisses(Faux):
    INTERFACES = ("ISketchManager",)

    def __init__(self, doc):
        self.doc, self.direct = doc, False

    def lire_ActiveSketch(self):
        return self.doc.active

    def ecrire_AddToDB(self, v):
        self.direct = bool(v)

    def ecrire_DisplayWhenAdded(self, v):
        pass

    def InsertSketch(self, _maj):
        d = self.doc
        if d.active is None:
            plan = d.choisis(0)
            assert len(plan) == 1 and isinstance(getattr(plan[0], "objet", None), Plan), "aucun plan choisi pour l'esquisse"
            d.active = Esquisse(d, plan[0].objet)
        else:
            e, d.active = d.active, None
            if e.traits or d.humeur["vides"]:
                d.nb_esq += 1
                f = Fonction(d, "ProfileFeature", f"Esquisse{d.nb_esq}")
                f.objet, f.cotes, e.nom = e, e.cotes, f.nom
                for c in e.cotes:
                    c.lieu = f
        d.selection = []

    def _esq(self):
        assert self.doc.active, "aucune esquisse ouverte"
        assert self.direct, "trait posé sans AddToDB : l'accrochage peut le déplacer"
        return self.doc.active

    def CreateLine(self, x1, y1, z1, x2, y2, z2):
        e = self._esq()
        if z1 or z2 or math.hypot(x2 - x1, y2 - y1) < 1e-7:
            return None                                                     # comme le vrai : un trait de longueur nulle est refusé sans rien dire
        a = e.point(x1, y1)
        return e.ajouter(TraitEsq(e, "L", a, e.point(x2, y2)))

    def CreateCenterLine(self, x1, y1, z1, x2, y2, z2):
        t = self.CreateLine(x1, y1, z1, x2, y2, z2)
        t.axe = True
        return t

    def CreateCircleByRadius(self, x, y, z, r):
        e = self._esq()
        return e.ajouter(TraitEsq(e, "C", c=e.point(x, y), r=r))

    def CreateArc(self, xc, yc, zc, x1, y1, z1, x2, y2, z2, sens):
        e = self._esq()
        assert sens in (1, -1)
        r = math.hypot(x1 - xc, y1 - yc)
        assert abs(r - math.hypot(x2 - xc, y2 - yc)) < 1e-9, "arc incohérent"
        a, b = e.point(x1, y1), e.point(x2, y2)
        return e.ajouter(TraitEsq(e, "A", a, b, e.point(xc, yc), r, int(sens)))


# ---------------------------------------------------------------------------
# CORPS

def epaisseur_nulle(s):
    from verifier import aretes_nulles
    return aretes_nulles(s) > 0


class FaceCorps(Faux):
    INTERFACES = ("IFace2",)

    def __init__(self, f):
        self.f, b = f, f.BoundingBox()
        self.lo, self.hi = np.array([b.xmin, b.ymin, b.zmin]), np.array([b.xmax, b.ymax, b.zmax])

    def GetBox(self):
        return tuple(float(v) for v in np.concatenate([self.lo, self.hi]) / 1000)

    def GetClosestPointOn(self, x, y, z):
        p = np.array([x, y, z]) * 1000
        q = np.clip(p, self.lo, self.hi)
        if np.linalg.norm(q - p) < 0.5:                                     # au-delà, le point le plus proche de sa boîte suffit : ce n'est pas la bonne face
            from OCP.BRepExtrema import BRepExtrema_DistShapeShape
            d = BRepExtrema_DistShapeShape(cq.Vertex.makeVertex(*p).wrapped, self.f.wrapped)
            k = d.PointOnShape2(1)
            q = np.array([k.X(), k.Y(), k.Z()])
        return tuple(float(v) for v in q / 1000) + (0.0, 0.0)

    def GetSurface(self):
        return Surface(self)


class Surface(Faux):
    """La surface qui porte une face ; ici, on ne la prolonge pas au-delà de la face."""
    INTERFACES = ("ISurface",)

    def __init__(self, face):
        self.face = face

    def Identity(self):
        return {"PLANE": 4001, "CYLINDER": 4002, "CONE": 4003}.get(self.face.f.geomType(), 4006)

    def GetClosestPointOn(self, x, y, z):
        return self.face.GetClosestPointOn(x, y, z)


class Corps(Faux):
    INTERFACES = ("IBody2",)

    def __init__(self, s):
        self.s = s

    def GetMassProperties(self, densite):
        from verifier import proprietes
        if not hasattr(self, "m"):
            v, c, a = proprietes(cq.Compound.makeCompound([self.s]), 1e-5)
            self.m = tuple(float(x) / 1000 for x in c) + (v * 1e-9, a * 1e-6, v * 1e-9 * densite) + (0.0,) * 6
        return self.m

    def GetFaces(self):
        if not hasattr(self, "f"):
            self.f = tuple(FaceCorps(x) for x in self.s.Faces())
        return self.f


# ---------------------------------------------------------------------------
# GESTION DES FONCTIONS

class GestionFonctions(Faux):
    INTERFACES = ("IFeatureManager",)

    def __init__(self, doc):
        self.doc = doc

    def _esquisse(self, marque=0):
        e = [o for o in self.doc.choisis(marque) if getattr(o, "sorte", "") == "ProfileFeature"]
        assert e, "aucune esquisse choisie"
        return e[0].objet

    def _appliquer(self, genre, nom, outils, cotes=()):
        """outils : [(signe, [solides])]. Rend la fonction, ou rien si SolidWorks la refuserait."""
        d = self.doc
        avant, corps = list(d.corps), list(d.corps)
        for sg, sol in outils:
            if sg > 0:
                tout = corps + sol
                x = tout[0].fuse(*tout[1:]).clean() if len(tout) > 1 else tout[0]
                corps = list(x.Solids())
            else:
                if not corps:
                    return None
                x = cq.Compound.makeCompound(corps) if len(corps) > 1 else corps[0]
                y = x.cut(*sol).clean()
                if abs(sum(c.Volume() for c in corps) - sum(c.Volume() for c in y.Solids())) < 1e-6:
                    return None                                             # n'enlève rien
                corps = list(y.Solids())
        if any(epaisseur_nulle(c) for c in corps):
            print("    (refus : matière d'épaisseur nulle)", file=sys.stderr)
            return None
        d.corps = corps
        d.nb_fon += 1
        f = Fonction(d, genre, f"{nom}{d.nb_fon}")
        f.avant, f.outils = avant, outils
        f.cotes = [Dimension(f"D{k + 1}", v, f) for k, v in enumerate(cotes)]
        d.cache = None
        return f

    def _extruder(self, creuse, un, sens, t1, d1, d2, t0, dec, dec_inv, depouille=0.0):
        """depouille : angle (radians) dont la section s'élargit en s'éloignant du plan."""
        e = self._esquisse()
        faces = e.faces()
        if not faces:
            print(f"    (refus : l'esquisse {e.nom} n'est pas fermée)", file=sys.stderr)
            return None
        h = self.doc.humeur
        s = (h["cut"] if creuse else 1) * (-1 if sens else 1)
        n = e.plan.M[2]
        dec = 0.0 if t0 != 3 else dec * (-1 if dec_inv else 1) * (1 if h["decal"] == "normale" else s)
        if t1 == 6:
            a, b = -d1 / 2, d1 / 2
        elif un:
            a, b = (0.0, d1) if s > 0 else (-d1, 0.0)
        else:
            a, b = (-d2, d1) if s > 0 else (-d1, d2)
        a, b = (a + dec) * 1000, (b + dec) * 1000
        if depouille:
            assert un and t1 == 0
            a, b = (a, b) if s > 0 else (b, a)                              # on part du plan de l'esquisse
            sol = [cq.Solid.extrudeLinear(f.outerWire().moved(cq.Location(Vector(*(n * a)))), [], Vector(*(n * (b - a))), -math.degrees(depouille)) for f in faces]
        else:
            sol = [cq.Solid.extrudeLinear(f.moved(cq.Location(Vector(*(n * a)))), Vector(*(n * (b - a)))) for f in faces]
        cotes = [d1] + ([] if un else [d2]) + ([abs(dec)] if t0 == 3 else [])
        return self._appliquer("Cut" if creuse else "Extrusion", "Enlev. mat.-Extru." if creuse else "Boss.-Extru.", [(-1 if creuse else 1, sol)], cotes)

    def FeatureExtrusion3(self, un, flip, sens, t1, t2, d1, d2, k1, k2, dd1, dd2, a1, a2, r1, r2, s1, s2, fusion, portee, auto, t0, dec, dec_inv):
        assert not (flip or k2 or r1 or r2 or s1 or s2) and fusion and portee and auto and t1 in (0, 6) and t2 == 0 and d1 > 0
        return self._extruder(False, un, sens, t1, d1, d2, t0, dec, dec_inv, (-a1 if dd1 else a1) if k1 else 0.0)

    def FeatureCut3(self, un, flip, sens, t1, t2, d1, d2, k1, k2, dd1, dd2, a1, a2, r1, r2, s1, s2, normale, portee, auto, p3, p4, p5, t0, dec, dec_inv):
        assert not (flip or k2 or r1 or r2 or s1 or s2 or normale or p5) and portee and auto and t1 in (0, 6) and t2 == 0 and d1 > 0
        return self._extruder(True, un, sens, t1, d1, d2, t0, dec, dec_inv, (-a1 if dd1 else a1) if k1 else 0.0)

    def FeatureRevolve2(self, un, plein, mince, creuse, inv, deux, t1, t2, a1, a2, r1, r2, o1, o2, tt, e1, e2, fusion, portee, auto):
        assert un and plein and not mince and abs(a1 - 2 * math.pi) < 1e-9 and fusion and portee and auto
        e = self._esquisse()
        axes, faces = [t for t in e.traits if t.axe], e.faces()
        if len(axes) != 1 or not faces:
            print(f"    (refus : révolution {e.nom} sans axe unique ou non fermée)", file=sys.stderr)
            return None
        P, Q = (Vector(*(e.plan.monde(p.x, p.y) * 1000)) for p in (axes[0].a, axes[0].b))
        sol = [cq.Solid.revolve(f, 360.0, P, Q) for f in faces]
        return self._appliquer("RevCut" if creuse else "Revolution", "Revolution", [(-1 if creuse else 1, sol)], [2 * math.pi])

    def InsertRefPlane(self, c1, d1, c2, d2, c3, d3):
        assert c1 in (8, 264) and c2 == c3 == 0 and d1 > 0
        p = self.doc.choisis(0)[0].objet
        d = self.doc
        d.nb_plans += 1
        f = Fonction(d, "RefPlane", f"Plan{d.nb_plans}")
        f.objet = Plan(p.axe, p.h + d1 * d.humeur["plan"] * (-1 if c1 == 264 else 1))
        f.cotes = [Dimension("D1", d1, f)]
        return f.objet

    def _helice(self, h, e, creuse):
        """Filet plein : le profil de l'esquisse e entraîné par le mouvement de vis de l'hélice h."""
        depart = h["centre"] + h["r"] * (math.cos(h["angle"]) * h["x"] + math.sin(h["angle"]) * h["y"])
        if abs((e.plan.M[2] @ depart) - e.plan.h * 1000) > 1e-6:
            return None                                                     # l'hélice ne part pas du plan du profil
        faces = e.faces()
        if not faces or len(faces) != 1:
            return None
        pts = [np.array(v.toTuple()) for v in faces[0].outerWire().Vertices()]
        fil = faces[0].outerWire()
        d = h["dir"]
        g = np.mean(pts, axis=0) - h["centre"]
        u = g - (g @ d) * d                                                 # direction radiale du profil
        u /= np.linalg.norm(u)
        x0 = h["centre"]
        pl = cq.Plane(origin=tuple(x0), xDir=tuple(u), normal=tuple(d))
        w = cq.Wire.makeHelix(h["pas"], h["hauteur"], h["r"], Vector(0, 0, 0), Vector(0, 0, 1), 360, not h["droite"]).moved(cq.Location(pl))
        s = cq.Solid.sweep(fil, [], w, True, True)
        if creuse:                                                          # l'âme est déjà enlevée : on la fond avec l'outil, pour OpenCascade
            k = x0 - d * 2 * h["pas"]
            ame = cq.Solid.makeCylinder(h["r"], h["hauteur"] + 4 * h["pas"], Vector(*k), Vector(*d))
            s = ame.fuse(s).clean()
            borne = cq.Solid.makeCylinder(4 * h["r"], h["hauteur"], Vector(*x0), Vector(*d))
            s = s.intersect(borne)
        return s

    def _balayer(self, creuse, alignement):
        d = self.doc
        prof, traj = d.choisis(1), d.choisis(4)
        assert len(prof) == 1 and len(traj) == 1 and traj[0].sorte == "Helix", "profil (marque 1) et trajectoire (marque 4) mal choisis"
        if alignement != d.humeur["balayage"]:
            return None
        s = self._helice(traj[0].helice, prof[0].objet, creuse)
        return s and self._appliquer("SweepCut" if creuse else "Sweep", "Balayage", [(-1 if creuse else 1, list(s.Solids()))])

    def InsertProtrusionSwept3(self, *a):
        assert a[2] == 0 and not a[7] and a[12] and a[13] and a[14]
        return self._balayer(False, a[11])

    def InsertCutSwept4(self, *a):
        assert a[2] == 0 and not a[7] and a[12] and a[13]
        return self._balayer(True, a[11])

    def InsertCutBlend(self, ferme, tangent, non_rat, facteur, t1, t2, mince, e1, e2, tt, portee, auto):
        assert not ferme and facteur == 1 and not mince and portee and auto
        s = [o for o in self.doc.choisis(1)]
        assert len(s) >= 2 and all(o.sorte == "ProfileFeature" for o in s), "sections du lissage mal choisies"
        fils = []
        for o in s:
            f = o.objet.faces()
            if not f or len(f) != 1:
                return None
            e = o.objet
            pts = [e.plan.monde(t.a.x, t.a.y) * 1000 for t, _i in e.fils()[0]]
            fils.append(cq.Wire.makePolygon([Vector(*p) for p in pts], close=True))
        return self._appliquer("BlendCut", "Enlev. mat.-Lissage", [(-1, [cq.Solid.makeLoft(fils, False)])])

    def FeatureCircularPattern4(self, n, pas, sens, nom, geom, egal, varie):
        d = self.doc
        ordre = [m for _o, m in d.selection]
        assert ordre == sorted(ordre, reverse=True) and ordre[-1] == 1 and ordre.count(1) == 1, "choisir les fonctions (4) avant l'axe (1)"
        sources, axe = d.choisis(4), d.choisis(1)[0]
        assert sources and axe.sorte == "RefAxis" and not egal and nom == "NULL"
        a = math.degrees(pas) * (-1 if sens else 1) * d.humeur["axe"]
        v = [0, 0, 0]
        v[axe.axe] = 1
        outils = [(sg, [s.rotate(Vector(0, 0, 0), Vector(*v), a * k) for k in range(1, int(n)) for s in sol]) for f in sources for sg, sol in f.outils]
        return self._appliquer("CirPattern", "Repetition circulaire", outils, [n, pas])


class Selection(Faux):
    INTERFACES = ("ISelectionMgr",)

    def ecrire_EnableContourSelection(self, v):
        pass

    def CreateSelectData(self):
        return Choix()


class Equations(Faux):
    INTERFACES = ("IEquationMgr",)

    def __init__(self, doc):
        self.doc, self.liste, self.valeurs = doc, [], {}

    def cote(self, nom):
        c, lieu = nom.split("@")
        f = [f for f in self.doc.arbre if f.nom == lieu]
        d = [x for x in (f[0].cotes if f else []) if x.nom == c]
        return d[0] if d else None

    def Add2(self, rang, texte, _resoudre):
        m = re.fullmatch(r'"([^"]+)" = (.+)', texte)
        assert rang == -1 and m and "'" not in texte, f"équation illisible : {texte}"      # une apostrophe commence un commentaire, même dans un nom
        nom, expr = m.groups()
        assert nom not in ("Epaisseur", "Thickness"), f"nom réservé à la tôlerie : {nom}"

        def val(k):
            k = k.group(1)
            return repr(self.cote(k).valeur * 1000 if "@" in k else self.valeurs[k])
        try:
            v = eval(re.sub(r'"([^"]+)"', val, expr))
            if "@" in nom:
                d = self.cote(nom)
                if abs(d.valeur * 1000 - v) > 1e-7:
                    print(f"!!! l'équation {texte} changerait la cote : {d.valeur * 1000} -> {v}", file=sys.stderr)
                    return -1
            else:
                self.valeurs[nom] = v
        except Exception as e:
            print(f"!!! équation refusée : {texte} ({type(e).__name__} {e})", file=sys.stderr)
            return -1
        self.liste.append((texte, v))
        return len(self.liste) - 1

    def EvaluateAll(self):
        return 0

    def GetCount(self):
        return len(self.liste)

    def Delete(self, i):
        self.liste.pop(i)
        return 0


class Proprietes(Faux):
    INTERFACES = ("ICustomPropertyManager",)

    def Add3(self, nom, genre, valeur, ecraser):
        return 0


class Extension(Faux):
    INTERFACES = ("IModelDocExtension",)

    def __init__(self, doc):
        self.doc = doc

    def SetUserPreferenceInteger(self, a, b, c):
        assert (a, b, c) == (263, 0, 5)
        return True

    def SetUserPreferenceDouble(self, a, b, c):
        return True

    def CustomPropertyManager(self, _config):
        return Proprietes()

    def DeleteSelection2(self, options):
        d = self.doc
        assert options == 0
        for f in [o for o, _m in d.selection]:
            if f.avant is not None:
                assert not [g for g in d.arbre[d.arbre.index(f) + 1:] if g.avant is not None], f"{f.nom} n'est pas la dernière fonction"
                d.corps, d.cache = f.avant, None
            d.arbre.remove(f)
        d.selection = []
        return True

    def SelectByID2(self, nom, genre, x, y, z, ajoute, marque, _appel, _option):
        d = self.doc
        if genre == "SKETCH":
            f = [o for o in d.arbre if o.nom == nom and o.sorte == "ProfileFeature"]
            if not f:
                return False
            e = f[0].objet
            assert min(np.linalg.norm(e.plan.monde(p.x, p.y) - np.array([x, y, z])) for p in e.points()) < 1e-9, "point de saisie hors de la section"
            d.choisir(f[0], ajoute, marque)
            return True
        if genre == "EXTSKETCHPOINT" and (x, y, z) == (0, 0, 0):
            if nom != {1: "Point1@Origine", 2: ""}.get(d.humeur["origine"]):
                return False
            d.choisir(d.origine, ajoute, marque)
            return True
        raise Refus("SelectByID2 " + genre)

    def SaveAs(self, chemin, version, options, _donnees, _e, _w):
        d = self.doc
        s = cq.Compound.makeCompound(d.corps)
        if chemin.upper().endswith(".STEP"):
            cq.exporters.export(cq.Workplane().add(s), chemin, exportType="STEP")
        else:
            assert chemin.endswith(".SLDPRT") and not os.path.exists(chemin)
            s.exportBrep(chemin)
            d.chemin = chemin
        return True


class Document(Faux):
    INTERFACES = ("IModelDoc2", "IPartDoc")

    def __init__(self, app, titre):
        self.app, self.titre, self.humeur = app, titre, app.humeur
        self.arbre, self.corps, self.selection, self.active, self.cache = [], [], [], None, None
        self.nb_esq = self.nb_fon = self.nb_plans = 0
        Fonction(self, "CommentsFolder", "Commentaires")
        for axe, nom in zip(self.humeur["ordre"], ("Plan de face", "Plan de dessus", "Plan de droite")):
            f = Fonction(self, "RefPlane", nom)
            f.objet = Plan(axe)
        o = Fonction(self, "OriginProfileFeature", "Origine")
        o.objet = Esquisse(self, Plan(2))
        p = PointEsq(o.objet, 0, 0)
        o.objet.points = lambda: [p]
        self.origine = p
        self.esqman, self.foncman, self.ext, self.sel, self.eq = GestionEsquisses(self), GestionFonctions(self), Extension(self), Selection(), Equations(self)

    def choisir(self, o, ajoute, marque):
        if not ajoute:
            self.selection = []
        self.selection.append((o, int(marque)))

    def choisis(self, marque):
        return [o for o, m in self.selection if m == marque]

    def lire_SketchManager(self):
        return self.esqman

    def lire_FeatureManager(self):
        return self.foncman

    def lire_Extension(self):
        return self.ext

    def lire_SelectionManager(self):
        return self.sel

    def GetEquationMgr(self):
        return self.eq

    def GetTitle(self):
        return self.titre

    def FirstFeature(self):
        return self.arbre[0]

    def FeatureByPositionReverse(self, n):
        return self.arbre[-1 - int(n)]

    def ClearSelection2(self, _tout):
        self.selection = []

    def ForceRebuild3(self, _haut):
        return True

    def EditRebuild3(self):
        return True

    def ShowNamedView2(self, nom, n):
        pass

    def ViewZoomtofit2(self):
        pass

    def GetBodies2(self, genre, _visibles):
        assert genre == 0
        if not self.corps:
            return None
        if self.cache is None:
            self.cache = tuple(Corps(s) for s in self.corps)
        return self.cache

    def ecrire_MaterialPropertyValues(self, v):
        assert len(v) == 9 and all(0 <= x <= 1 for x in v), f"couleur illisible : {v}"

    def GetType(self):
        return 1

    def InsertAxis2(self, _taille):
        p = [o.objet for o in self.choisis(0)]
        assert len(p) == 2 and p[0].axe != p[1].axe
        f = Fonction(self, "RefAxis", "Axe1")
        f.axe = 3 - p[0].axe - p[1].axe
        return True

    def InsertHelix(self, inverse, horaire, conique, dehors, defini, hauteur, pas, tours, angle_cone, depart):
        assert not conique and defini == 2 and abs(tours - hauteur / pas) < 1e-9
        e = self.choisis(0)[0].objet
        cercles = [t for t in e.traits if t.sorte == "C"]
        if len(cercles) != 1 or len(e.traits) != 1:
            return
        c, M = cercles[0], e.plan.M
        f = Fonction(self, "Helix", "Helice/Spirale1")
        d = M[2] * (-1 if inverse else 1)
        # vue depuis l'endroit du cercle : avancer vers soi dans le sens horaire fait un filet à gauche ; « horaire » inverse cette convention
        droite = (not horaire) ^ bool(inverse) ^ self.humeur["horaire"]
        f.helice = dict(centre=e.plan.monde(c.c.x, c.c.y) * 1000, r=c.r * 1000, x=M[0], y=M[1], dir=d, pas=pas * 1000, hauteur=hauteur * 1000, droite=droite,
                        angle=depart + self.humeur["base"] * math.pi / 2)

    def SketchAddConstraints(self, mot):
        """Une relation par son nom. Un nom inconnu, ou un choix qui ne convient pas, est ignoré sans rien dire, comme le vrai."""
        o, g = [x for x, _m in self.selection], RELATIONS.get(mot)
        assert self.active is not None and o, f"relation {mot} sans esquisse ou sans choix"
        if g and (self.humeur["noms"] or g not in (25, 26)):
            for x in ([[t] for t in o] if g == 17 else [o]):
                self.relier(x, g)

    def relier(self, o, g):
        """Ajoute la relation de numéro g (swConstraintType_e) entre les objets o ; refuse tout ce qui déplacerait l'esquisse. Rend True si elle est posée."""
        e = self.active
        H = lambda p, q: abs(p.y - q.y) < 1e-9
        W = lambda p, q: abs(p.x - q.x) < 1e-9
        if g == 42:
            a, b = o
            assert H(a, b) and W(a, b), "fusion de points éloignés"
            for t in e.traits:
                for k in "abc":
                    if getattr(t, k) is b:
                        setattr(t, k, a)
            return True
        if g == 14 and not self.humeur["egal"]:
            return False
        vrai = True
        if g in (4, 5):
            vrai = (H if g == 4 else W)(o[0].a, o[0].b)
        elif g in (25, 26):
            vrai = (H if g == 25 else W)(*o)
        elif g == 9:
            vrai = H(*o) and W(*o)
        elif g == 14:
            vrai = all(t.sorte != "L" for t in o) and abs(o[0].r - o[1].r) < 1e-9
        elif g == 6:
            a, b = o
            p = next((q for q in (a.a, a.b) if q in (b.a, b.b)), None)
            assert p is not None, "tangence entre deux traits qui ne se touchent pas"
            d = [(t.b.x - t.a.x, t.b.y - t.a.y) if t.sorte == "L" else (-(p.y - t.c.y), p.x - t.c.x) for t in o]
            vrai = abs(d[0][0] * d[1][1] - d[0][1] * d[1][0]) < 1e-6 * math.hypot(*d[0]) * math.hypot(*d[1])
        elif g != 17:
            raise Refus(f"relation inconnue : {g}")
        assert vrai, f"la relation {g} déplacerait l'esquisse"
        e.relations.append((g, tuple(o)))
        return True

    def _cote(self, genre, objets, valeur):
        e = self.active
        d = Dimension(f"D{len(e.cotes) + 1}", valeur, e)
        e.nom = "esquisse ouverte"
        d.def_ = (genre, *objets)
        e.cotes.append(d)
        return Affichage(d)

    def AddDimension2(self, x, y, z):
        o = [x for x, _m in self.selection]
        assert self.active and len(o) == 1 and o[0].sorte in "AC"
        return self._cote("D" if o[0].sorte == "C" else "R", o, o[0].r * (2 if o[0].sorte == "C" else 1))

    def AddHorizontalDimension2(self, x, y, z):
        a, b = [x for x, _m in self.selection]
        if abs(a.x - b.x) < 1e-9:
            return None
        return self._cote("x", (a, b), abs(a.x - b.x))

    def AddVerticalDimension2(self, x, y, z):
        a, b = [x for x, _m in self.selection]
        if abs(a.y - b.y) < 1e-9:
            return None
        return self._cote("y", (a, b), abs(a.y - b.y))


class Application(Faux):
    INTERFACES = ("ISldWorks",)

    def __init__(self, humeur, chemin):
        self.humeur, self.chemin, self.docs, self.nb, self.prefs = HUMEURS[humeur], chemin, {}, 0, {}

    def GetMathUtility(self):
        return Maths()

    def GetUserPreferenceStringValue(self, n):
        assert n == 8
        return "C:\\ProgramData\\SolidWorks\\templates\\Piece.prtdot" if self.humeur["soude"] else ""

    def NewDocument(self, modele, _p, _l, _h):
        assert modele.endswith(".prtdot")
        return self.NewPart()

    def NewPart(self):
        self.nb += 1
        d = Document(self, f"Pièce{self.nb}")
        self.docs[d.titre] = d
        return d

    def CloseDoc(self, titre):
        del self.docs[titre]

    def GetCurrentMacroPathName(self):
        return self.chemin

    def GetCurrentLanguage(self):
        return "french"

    def RevisionNumber(self):
        return "simulateur"

    def GetUserPreferenceToggle(self, n):
        return self.prefs.get(n, True)

    def SetUserPreferenceToggle(self, n, v):
        self.prefs[n] = v
