"""
Un faux SolidWorks pour les assemblages, en plus de faux_solidworks.py : composants, contraintes, et un vrai calcul des positions (voir essai_assemblage.py).

Quand la macro déplace un composant, les autres suivent : on cherche, par la méthode de Newton, les positions les plus proches qui respectent toutes les contraintes.
Un déplacement impossible est refusé, comme dans le vrai. Ce que la documentation ne dit pas clairement se règle encore par humeurs : la macro doit réussir avec toutes.
"""
import json
import math
import os

import cadquery as cq
import numpy as np

import faux_solidworks as FS
from faux_solidworks import Faux, Fonction, Refus

HUMEURS = {
    # insertion : ce que AddComponents3 fait des places ; deplacer : versions de SetTransformAndSolve qui existent ; nommer : les repères des composants se choisissent par
    # leur nom complet ; proche : l'alignement « le plus proche » est accepté ; engrenage : l'angle de chaque roue se compte par rapport à l'autre, ou par rapport au sol ;
    # dents : le rapport se donne comme des nombres de dents, ou à l'envers ; sens : sens de rotation par défaut ; incline : la façon de demander un plan incliné qui marche
    "documentee": dict(insertion="bonne", deplacer=(2, 3), nommer=True, proche=True, engrenage="relatif", dents=True, sens=1, incline=0, titre=".SLDASM"),
    # vu dans le vrai SolidWorks 2026 : SetTransformAndSolve ramène d'où il vient un composant tenu lui-même par une butée ou un engrenage, et l'engrenage d'élévation
    # doit être inversé, pas celui d'azimut
    "reelle": dict(insertion="bonne", deplacer=(2, 3), nommer=True, proche=True, engrenage="relatif", dents=True, sens=1, incline=0, titre=".SLDASM", rappel=True, sens_elevation=-1),
    "contraire": dict(insertion="origine", deplacer=(2,), nommer=False, proche=False, engrenage="absolu", dents=False, sens=-1, incline=3, titre=""),
}


def rot(w):
    """Matrice de rotation d'un vecteur (axe x angle), appliquée aux colonnes."""
    a = np.linalg.norm(w)
    if a < 1e-15:
        return np.eye(3)
    k = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]]) / a
    return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * k @ k


class Transfo(Faux):
    """16 nombres : les images des axes X, Y et Z, l'origine (mètres), l'échelle, trois zéros."""
    INTERFACES = ("IMathTransform",)

    def __init__(self, R, t):
        self.R, self.t = np.array(R, float), np.array(t, float)            # colonnes de R : images des axes

    def lire_ArrayData(self):
        return tuple(float(x) for x in self.R.T.ravel()) + tuple(float(x) for x in self.t) + (1.0, 0.0, 0.0, 0.0)


class MathsAsm(FS.Maths):
    def CreateTransform(self, a):
        assert len(a) == 16 and a[12] == 1 and a[13:] == (0, 0, 0), f"place illisible : {a}"
        R = np.array(a[:9], float).reshape(3, 3).T
        assert np.abs(R.T @ R - np.eye(3)).max() < 1e-9 and np.linalg.det(R) > 0, f"ce n'est pas une rotation : {a}"
        return Transfo(R, a[9:12])


class PlanAsm(Faux):
    INTERFACES = ("IRefPlane",)

    def __init__(self, normale, o):
        self.n, self.o = np.array(normale, float), np.array(o, float)

    def lire_Transform(self):
        x = np.cross((0, 1, 0) if abs(self.n[1]) < 0.9 else (0, 0, 1), self.n)
        x /= np.linalg.norm(x)
        return Transfo(np.array([x, np.cross(self.n, x), self.n]).T, self.o)


class AxeAsm(Faux):
    INTERFACES = ("IRefAxis",)

    def __init__(self, d, o):
        self.d, self.o = np.array(d, float), np.array(o, float)

    def GetRefAxisParams(self):
        return tuple(float(x) for x in np.concatenate([self.o - 0.05 * self.d, self.o + 0.05 * self.d]))


class FonctionAsm(Fonction):
    """Une fonction de l'arbre : le dossier des contraintes reste toujours le dernier."""
    def __init__(self, doc, genre, nom, objet=None):
        super().__init__(doc, genre, nom)
        self.objet = objet
        if len(doc.arbre) > 1 and doc.arbre[-2].sorte == "MateGroup":
            doc.arbre[-2:] = [self, doc.arbre[-2]]

    def GetFirstSubFeature(self):
        return self.doc.contraintes[0] if self.sorte == "MateGroup" and self.doc.contraintes else None


class Contrainte(Faux):
    """Une contrainte, et sa ligne dans l'arbre."""
    INTERFACES = ("IMate2", "IFeature")

    def __init__(self, asm, genre, a, b, **k):
        self.asm, self.sorte, self.a, self.b, self.nom = asm, genre, a, b, f"Contrainte{len(asm.contraintes) + 1}"
        self.__dict__.update(k)

    def lire_Name(self):
        return self.nom

    def ecrire_Name(self, n):
        assert n not in [c.nom for c in self.asm.contraintes if c is not self], f"contrainte « {n} » en double"
        self.nom = n

    def GetNextSubFeature(self):
        k = self.asm.contraintes.index(self)
        return self.asm.contraintes[k + 1] if k + 1 < len(self.asm.contraintes) else None

    def GetErrorCode(self):
        tout, self.asm.contraintes = self.asm.contraintes, [self]
        r = np.abs(self.asm.residus()).max()
        self.asm.contraintes = tout
        return 0 if r < 1e-9 else 47

    def GetTypeName2(self):
        return {0: "MateCoincident", 6: "MatePlanarAngleDim", 10: "MateGearDim"}[self.sorte]

    def Select2(self, ajoute, marque):
        self.asm.choisir(self, ajoute, marque)
        return True


class RepereComposant(Faux):
    """Un plan ou un axe d'un composant, vu depuis l'assemblage."""
    INTERFACES = ("IFeature",)

    def __init__(self, c, f):
        self.c, self.f = c, f

    def Select2(self, ajoute, marque):
        self.c.asm.choisir(self, ajoute, marque)
        return True

    def monde(self):
        """(direction, point) dans l'assemblage."""
        o = self.f.objet
        return self.c.R @ (o.n if isinstance(o, PlanAsm) else o.d), self.c.R @ o.o + self.c.t


class Composant(Faux):
    INTERFACES = ("IComponent2",)

    def __init__(self, asm, chemin, R, t):
        self.asm, self.chemin, self.R, self.t, self.fixe = asm, chemin, np.array(R, float), np.array(t, float), not asm.composants
        nom = os.path.splitext(os.path.basename(chemin))[0]
        self.nom = f"{nom}-{1 + sum(c.chemin == chemin for c in asm.composants)}"
        asm.composants.append(self)
        FonctionAsm(asm, "Reference", self.nom)

    def lire_Name2(self):
        return self.nom

    def lire_Transform2(self):
        return Transfo(self.R, self.t)

    def ecrire_Transform2(self, x):
        if not self.fixe:
            self.asm.resoudre(self, x)

    def GetPathName(self):
        return self.chemin

    def IsFixed(self):
        return self.fixe

    def Select2(self, ajoute, marque):
        self.asm.choisir(self, ajoute, marque)
        return True

    def FeatureByName(self, nom):
        d = self.asm.app.fichiers.get(self.chemin)
        f = [f for f in (d.arbre if d else []) if f.nom == nom]
        return RepereComposant(self, f[0]) if f else None

    def ecrire_MaterialPropertyValues(self, v):
        assert len(v) == 9 and all(0 <= x <= 1 for x in v), f"couleur illisible : {v}"

    def _deplacer(self, x, version):
        if version not in self.asm.app.h["deplacer"]:
            raise FS.Absente(f"cette version de SolidWorks n'a pas SetTransformAndSolve{version}")
        if self.asm.app.h.get("rappel") and any(self in (c.a.c, c.b.c) and (c.sorte == 10 or c.sorte == 6 and self is c.a.c) for c in self.asm.contraintes):
            return False
        return not self.fixe and self.asm.resoudre(self, x)

    def SetTransformAndSolve2(self, x):
        return self._deplacer(x, 2)

    def SetTransformAndSolve3(self, x, _celle_ci):
        return self._deplacer(x, 3)


class GestionAsm(Faux):
    INTERFACES = ("IFeatureManager",)

    def __init__(self, asm):
        self.asm = asm

    def InsertRefPlane(self, c1, d1, c2, d2, c3, d3):
        a = self.asm
        assert c3 == 0 and d3 == 0
        if c1 in (8, 264):
            assert c2 == 0 and d1 > 0
            p = a.choisis(0)[0].objet
            o = PlanAsm(p.n, p.o + p.n * d1 * a.app.humeur["plan"] * (-1 if c1 == 264 else 1))
        else:
            k = (0 if c1 == 4 else 2) + (1 if 272 in (c1, c2) else 0)
            (axe,), (p,) = (a.choisis(0), a.choisis(1)) if c1 == 4 else (a.choisis(1), a.choisis(0))
            assert {c1, c2} in ({4, 16}, {4, 272}) and isinstance(axe.objet, AxeAsm) and isinstance(p.objet, PlanAsm)
            if k < a.app.h["incline"]:
                return None
            angle = (d2 if c1 == 4 else d1) * (-1 if k % 2 else 1) * a.app.humeur["axe"]
            o = PlanAsm(rot(axe.objet.d * angle) @ p.objet.n, axe.objet.o)
        a.nb_plans += 1
        FonctionAsm(a, "RefPlane", f"Plan{a.nb_plans}", o)
        return o


class ExtensionAsm(Faux):
    INTERFACES = ("IModelDocExtension",)

    def __init__(self, asm):
        self.asm = asm

    def DeleteSelection2(self, options):
        a = self.asm
        for o, _m in a.selection:
            if isinstance(o, Contrainte):
                a.contraintes.remove(o)
            else:
                assert o.sorte in ("RefPlane", "RefAxis"), o
                a.arbre.remove(o)
        a.selection = []
        return True

    def GetLastFeatureAdded(self):
        return self.asm.contraintes[-1] if self.asm.contraintes and self.asm.app.h["nommer"] else self.asm.arbre[-2]

    def SelectByID2(self, nom, genre, x, y, z, ajoute, marque, _appel, _option):
        a = self.asm
        m = nom.split("@")
        if not a.app.h["nommer"]:
            return False
        assert len(m) == 3 and genre in ("PLANE", "AXIS") and (x, y, z) == (0, 0, 0), (nom, genre)
        c = [c for c in a.composants if c.nom == m[1]]
        f = c[0].FeatureByName(m[0]) if c and m[2] == a.nom else None
        if f is None or f.f.sorte != {"PLANE": "RefPlane", "AXIS": "RefAxis"}[genre]:
            return False
        a.choisir(f, ajoute, marque)
        return True

    def SaveAs(self, chemin, version, options, _donnees, _e, _w):
        a = self.asm
        if chemin.endswith(".jpg"):
            open(chemin, "w").write("image")
            return True
        assert chemin.endswith(".SLDASM") and not os.path.exists(chemin), chemin
        a.chemin, a.nom = chemin, os.path.basename(chemin)[:-7]
        del a.app.docs[a.titre]
        a.titre = a.nom + a.app.h["titre"]
        a.app.docs[a.titre] = a
        a.app.fichiers[chemin] = a
        return a.ecrire()


class Assemblage(Faux):
    INTERFACES = ("IAssemblyDoc", "IModelDoc2")

    def __init__(self, app, titre):
        self.app, self.titre, self.nom, self.chemin = app, titre, titre, None
        self.arbre, self.composants, self.contraintes, self.selection, self.nb_plans = [], [], [], [], 0
        Fonction(self, "CommentsFolder", "Commentaires")
        for axe, nom in zip(app.humeur["ordre"], ("Plan de face", "Plan de dessus", "Plan de droite")):
            FonctionAsm(self, "RefPlane", nom, PlanAsm(np.eye(3)[axe], (0, 0, 0)))
        Fonction(self, "OriginProfileFeature", "Origine")
        FonctionAsm(self, "MateGroup", "Contraintes")
        self.fonc, self.ext = GestionAsm(self), ExtensionAsm(self)

    choisir, choisis = FS.Document.choisir, FS.Document.choisis

    def lire_FeatureManager(self):
        return self.fonc

    def lire_Extension(self):
        return self.ext

    def FirstFeature(self):
        return self.arbre[0]

    def GetTitle(self):
        return self.titre

    def GetType(self):
        return 2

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

    def ecrire(self):
        with open(self.chemin, "w", encoding="utf-8") as f:
            json.dump([(c.chemin, c.R.tolist(), c.t.tolist(), c.fixe) for c in self.composants], f)
        return True

    def Save3(self, options, _e, _w):
        assert options == 1 and self.chemin
        return self.ecrire()

    def InsertAxis2(self, _taille):
        p, r = [o.objet for o in self.choisis(0)]
        d = np.cross(p.n, r.n) * self.app.humeur["axe"]
        d /= np.linalg.norm(d)
        o = np.linalg.solve(np.array([p.n, r.n, d]), [p.n @ p.o, r.n @ r.o, 0.0])
        FonctionAsm(self, "RefAxis", f"Axe{sum(f.sorte == 'RefAxis' for f in self.arbre) + 1}", AxeAsm(d, o))
        return True

    # --- composants
    def AddComponents3(self, noms, places, reps):
        assert len(places) == 16 * len(noms) == 16 * len(reps), "tableaux de tailles différentes"
        out, mode = [], self.app.h["insertion"]
        if mode == "rien":
            return None
        for i, chemin in enumerate(noms):
            if not os.path.exists(chemin):
                continue
            t = MathsAsm().CreateTransform(tuple(places[16 * i:16 * i + 16]))
            out.append(Composant(self, chemin, *((t.R, t.t) if mode == "bonne" else (np.eye(3), np.zeros(3)))))
        return tuple(out)

    def AddComponent5(self, chemin, option, nouvelle, reference, existante, x, y, z):
        if chemin not in self.app.ouverts:
            return None                                                     # le fichier doit être ouvert
        return Composant(self, chemin, np.eye(3), (x + 0.001, y, z))

    def GetDragOperator(self):
        return Glisseur(self)

    def _fixer(self, v):
        c = [o for o, _m in self.selection]
        assert c and all(isinstance(x, Composant) for x in c), "aucun composant choisi"
        for x in c:
            x.fixe = v

    def FixComponent(self):
        self._fixer(True)

    def UnfixComponent(self):
        self._fixer(False)

    # --- contraintes
    def AddMate5(self, genre, al, inverse, dist, dmax, dmin, num, den, angle, amax, amin, positionner, bloquer, largeur, _e):
        sel, h = self.choisis(1), self.app.h
        assert len(sel) == 2 and len(self.selection) == 2, "il faut deux repères choisis, avec la marque 1"
        if al == 2 and not h["proche"]:
            return None
        a, b = sel
        plans = [isinstance(x.f.objet, PlanAsm) for x in sel]
        if genre == 0:
            assert plans[0] == plans[1]
            s = math.copysign(1, a.monde()[0] @ b.monde()[0]) if al == 2 else 1 - 2 * al
            c = Contrainte(self, 0, a, b, s=s, plan=plans[0])
        elif genre == 6:
            assert all(plans) and 0 < amin <= angle <= amax < math.pi
            if amin == amax and not h.get("provisoire", True) and any(c.sorte in (6, 10) for c in self.contraintes):
                return None                                                 # « surcontraint »
            s = 1 if al == 2 else 1 - 2 * al
            c = Contrainte(self, 6, a, b, s=s, maxi=amax, mini=amin)
        elif genre == 10:
            assert not any(plans) and num > 0 and den > 0
            n1, n2 = (num, den) if h["dents"] else (den, num)
            n2 *= h.get("sens_elevation", 1) if "elevation" in b.f.nom else 1
            c = Contrainte(self, 10, a, b, n1=n1, n2=n2 * h["sens"] * (-1 if inverse else 1), zero=None, memoire=[(x.c.R.copy(), x.monde()[0]) for x in (a, b)])
            c.zero = self.angles(c)
        else:
            raise Refus(f"contrainte {genre}")
        self.contraintes.append(c)
        if not self.resoudre(None, None):
            self.contraintes.remove(c)
            return None
        return c

    def angles(self, c):
        """Angles des deux roues d'un engrenage."""
        out = []
        (d1, p1), (d2, p2) = c.a.monde(), c.b.monde()
        u = np.cross(d1, d2)                                                # la perpendiculaire commune : le repère où les deux axes sont fixes
        if np.linalg.norm(u) < 1e-9:
            u = (p2 - p1) - ((p2 - p1) @ d1) * d1
        u /= np.linalg.norm(u)
        for (R0, axe0), x, d in zip(c.memoire, (c.a, c.b), (d1, d2)):
            if self.app.h["engrenage"] == "relatif":
                v = np.linalg.inv(x.c.R) @ np.eye(3)[:, 0]
                w0 = np.linalg.inv(R0) @ axe0                                # l'axe, dans le composant
                v = np.cross(w0, (1, 0, 0) if abs(w0[0]) < 0.9 else (0, 1, 0))
                v = x.c.R @ (v / np.linalg.norm(v))
                out.append(math.atan2(np.cross(u, v) @ d, u @ v))
            else:
                Q = x.c.R @ R0.T                                            # rotation depuis la pose, vue du sol : sa part autour de l'axe
                q = np.array([Q[2, 1] - Q[1, 2], Q[0, 2] - Q[2, 0], Q[1, 0] - Q[0, 1]])
                out.append(2 * math.atan2(q @ d, (1 + np.trace(Q)) * 1.0) if 1 + np.trace(Q) > 1e-9 else math.pi)
        return out

    def residus(self):
        r = []
        for c in self.contraintes:
            (d1, p1), (d2, p2) = c.a.monde(), c.b.monde()
            if c.sorte == 0:
                r += list((d1 - c.s * d2) * 0.1)
                e = p1 - p2
                r += [e @ d2] if c.plan else list(e - (e @ d2) * d2)
            elif c.sorte == 6:
                a = math.acos(np.clip(c.s * d1 @ d2, -1, 1))
                r.append(0.1 * (a - c.maxi if a > c.maxi else a - c.mini if a < c.mini else 0.0))
            else:
                a = [x - z for x, z in zip(self.angles(c), c.zero)]
                v = c.n1 * a[0] + c.n2 * a[1]
                r.append(0.001 * ((v + math.pi) % (2 * math.pi) - math.pi))
        return np.array(r) if r else np.zeros(1)

    def resoudre(self, k, x):
        """Met le composant k à la place x, puis ramène tout le monde sur les contraintes, en bougeant le moins possible, et k en dernier."""
        avant = [(c.R.copy(), c.t.copy()) for c in self.composants]
        if k is not None:
            k.R, k.t = x.R.copy(), x.t.copy()
        libres = [c for c in self.composants if not c.fixe]
        for fige in ((True, False) if k is not None else (False,)):
            mobiles = [c for c in libres if not (fige and c is k)]
            for _tour in range(60):
                r = self.residus()
                if np.abs(r).max() < 1e-13:
                    return True
                if not mobiles:
                    break
                J = np.zeros((len(r), 6 * len(mobiles)))
                for i, c in enumerate(mobiles):
                    R, t = c.R, c.t
                    for j in range(6):
                        h = 1e-7
                        w = np.zeros(6)
                        w[j] = h
                        c.R, c.t = rot(w[:3]) @ R, t + w[3:] * 0.1
                        J[:, 6 * i + j] = (self.residus() - r) / h
                    c.R, c.t = R, t
                pas = -np.linalg.pinv(J, rcond=1e-6) @ r
                pas *= min(1, 0.5 / max(np.abs(pas).max(), 1e-12))
                for i, c in enumerate(mobiles):
                    c.R, c.t = rot(pas[6 * i:6 * i + 3]) @ c.R, c.t + pas[6 * i + 3:6 * i + 6] * 0.1
                    u, _s, v = np.linalg.svd(c.R)
                    c.R = u @ v
            if np.abs(self.residus()).max() < 1e-11:
                return True
        for c, (R, t) in zip(self.composants, avant):
            c.R, c.t = R, t
        return False


class Glisseur(Faux):
    """Le glisser de la souris : le mouvement demandé part de la place actuelle, et toutes les contraintes sont respectées."""
    INTERFACES = ("IDragOperator",)

    def __init__(self, asm):
        self.asm, self.c, self.ouvert, self.reglages = asm, None, False, {}

    def AddComponent(self, c, ajoute):
        assert isinstance(c, Composant) and not ajoute
        self.c = c
        return True

    def ecrire_CollisionDetectionEnabled(self, v):
        assert not v

    ecrire_DynamicClearanceEnabled = ecrire_CollisionDetectionEnabled

    def ecrire_TransformType(self, v):
        assert v == 1

    def ecrire_DragMode(self, v):
        assert v in (0, 1, 2)

    def BeginDrag(self):
        self.ouvert = self.c is not None and not self.c.fixe
        return self.ouvert

    def Drag(self, x):
        assert self.ouvert, "Drag sans BeginDrag"
        c = self.c
        return self.asm.app.h.get("glisser", True) and self.asm.resoudre(c, Transfo(x.R @ c.R, x.R @ c.t + x.t))

    def EndDrag(self):
        self.ouvert = False
        return True


class DonneesStep(Faux):
    INTERFACES = ("IImportStepData",)


class ApplicationAsm(FS.Application):
    def __init__(self, humeur, chemin):
        super().__init__("documentee" if humeur == "reelle" else humeur, chemin)
        self.h, self.fichiers, self.ouverts, self.nb_asm, self.entiers = dict(HUMEURS[humeur]), {}, {}, 0, {}

    def GetMathUtility(self):
        return MathsAsm()

    def GetUserPreferenceStringValue(self, n):
        return super().GetUserPreferenceStringValue(8).replace("Piece.prtdot", "Assemblage.asmdot") if n == 9 else super().GetUserPreferenceStringValue(n)

    def GetUserPreferenceIntegerValue(self, n):
        return self.entiers.get(n, 0)

    def SetUserPreferenceIntegerValue(self, n, v):
        self.entiers[n] = v
        return True

    def NewDocument(self, modele, p, l, h):
        return self.NewAssembly() if modele.endswith(".asmdot") else super().NewDocument(modele, p, l, h)

    def NewAssembly(self):
        assert self.prefs[226] is False, "la page « Insérer des composants » s'ouvrirait"
        self.nb_asm += 1
        d = Assemblage(self, f"Assemblage{self.nb_asm}")
        self.docs[d.titre] = d
        return d

    def CloseDoc(self, titre):
        for c, d in list(self.ouverts.items()):
            if d.titre == titre:
                del self.ouverts[c]
        if titre in self.docs:                                              # déjà fermé : le vrai ne dit rien
            super().CloseDoc(titre)

    def OpenDoc6(self, chemin, genre, options, config, _e, _w):
        if not os.path.exists(chemin) or not chemin.upper().endswith({1: ".SLDPRT", 2: ".SLDASM"}[genre]):
            return None
        if genre == 2:
            d = self.fichiers[chemin]
        else:
            d = FS.Document(self, os.path.basename(chemin))
        self.docs[d.titre] = self.ouverts[chemin] = d
        return d

    def ActivateDoc3(self, nom, _pref, option, _e):
        return self.docs.get(nom + self.h["titre"])

    def GetOpenDocumentByName(self, chemin):
        return self.ouverts.get(chemin)

    def GetImportFileData(self, chemin):
        return DonneesStep()

    def LoadFile4(self, chemin, mots, donnees, _e):
        assert mots == "r" and os.path.exists(chemin) and self.prefs[691] is False and self.entiers[579] == 2
        d = self.NewPart()
        d.corps = list(cq.importers.importStep(chemin).solids().vals())
        return d
