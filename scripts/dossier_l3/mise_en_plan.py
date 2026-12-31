"""Mise en plan des pièces de la CAO : vues projetées, coupes, cotes et tolérances sur des feuilles A3 (PDF).

  - projection du premier dièdre (européenne), traits de l'ISO 128, cotation de l'ISO 129-1, tolérances géométriques de l'ISO 1101 ;
  - la valeur de chaque cote est mesurée entre deux points de la vue, et ces points doivent exister dans la CAO : sinon le script
    s'arrête. Une cote ne peut donc pas être fausse, même si la CAO change.

Coordonnées d'une vue : u vers la droite, v vers le haut, en millimètres réels (u = X et v = Z sur une vue de face, par exemple).
Coordonnées d'une feuille : millimètres sur le papier, depuis le coin en bas à gauche."""
import math
import os

import cadquery as cq
import numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepLib import BRepLib
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from OCP.GeomAbs import GeomAbs_Circle, GeomAbs_Line
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

pdfmetrics.registerFont(TTFont("osifont", os.path.join(os.path.dirname(os.path.abspath(__file__)), "osifont-lgpl3fe.ttf")))
POLICE = "osifont"
FORT, FIN, MOYEN = 0.5, 0.18, 0.25                   # épaisseurs de trait (mm)
FLECHE = 3.0
POSE = 1.3                                           # des chiffres à leur ligne : la virgule descend de 0,8 mm
# direction du regard (de la pièce vers l'œil) et axe horizontal de la vue
SENS = {"face": ((0, -1, 0), (1, 0, 0)), "arriere": ((0, 1, 0), (-1, 0, 0)), "gauche": ((-1, 0, 0), (0, -1, 0)), "droite": ((1, 0, 0), (0, 1, 0)),
        "dessus": ((0, 0, 1), (1, 0, 0)), "dessous": ((0, 0, -1), (1, 0, 0)), "iso": ((1, -1, 0.9), (1, 1, 0)), "iso_g": ((-1, -1, 0.9), (1, -1, 0)),
        "iso_b": ((1, -1, -0.9), (1, 1, 0))}


NOMS_GEO = dict(coaxialite="Coaxialité", perpendicularite="Perpendicularité", parallelisme="Parallélisme", planeite="Planéité", localisation="Localisation", battement="Battement", symetrie="Symétrie")


class CoteFausse(Exception):
    pass


def nombre(x, dec=2):
    """12.50 -> « 12,5 »"""
    s = f"{x:.{dec}f}".rstrip("0").rstrip(".") if dec else f"{x:.0f}"
    return ("0" if s in ("-0", "") else s).replace(".", ",")


def _aretes(forme):
    e = TopExp_Explorer(forme, TopAbs_EDGE)
    while e.More():
        yield TopoDS.Edge_s(e.Current())
        e.Next()


def _courbes(forme, pas):
    """Arêtes projetées -> (polyligne, None) ou (polyligne, (centre, rayon)) pour un cercle ou un arc vu de face."""
    if forme is None or forme.IsNull():
        return []
    BRepLib.BuildCurves3d_s(forme)
    r = []
    for a in _aretes(forme):
        c = BRepAdaptor_Curve(a)
        t = c.GetType()
        if t == GeomAbs_Line:
            p, q = c.Value(c.FirstParameter()), c.Value(c.LastParameter())
            r.append((np.array([[p.X(), p.Y()], [q.X(), q.Y()]]), None))
            continue
        g = GCPnts_QuasiUniformDeflection(c, pas)
        pts = np.array([[g.Value(i + 1).X(), g.Value(i + 1).Y()] for i in range(g.NbPoints())]) if g.IsDone() and g.NbPoints() > 1 else np.zeros((0, 2))
        if len(pts):
            r.append((pts, ((c.Circle().Location().X(), c.Circle().Location().Y()), c.Circle().Radius()) if t == GeomAbs_Circle else None))
    return r


def _solides(forme):
    v = forme.vals() if isinstance(forme, cq.Workplane) else forme if isinstance(forme, (list, tuple)) else [forme]
    return [s for x in v for s in (x.Solids() or [x])]


def _repere(sens):
    d, x = (np.array(q, float) for q in (SENS[sens] if isinstance(sens, str) else sens))
    d, x = d / np.linalg.norm(d), x / np.linalg.norm(x)
    return d, x, np.cross(d, x)


class Projection:
    """Une vue d'une ou plusieurs pièces. coupe : cote du plan de coupe le long du regard (tout ce qui est devant est enlevé)."""

    def __init__(self, formes, sens="face", coupe=None, cachees=False, pas=0.02, entieres=(), section=False, gardees=()):
        """entieres : pièces d'un ensemble qu'on ne coupe pas (vis, écrous, arbres dans leur longueur) ; celles qui sont devant le plan
        de coupe sont enlevées, sauf les gardees (un moteur décentré, que le plan traverse). Dans un ensemble, chaque pièce a ses hachures."""
        self.d, self.x, self.y = _repere(sens)
        sol, pleins = _solides(formes), _solides(list(entieres)) if entieres else []
        if coupe is not None:
            pleins = [q for q in pleins if np.dot(self.d, q.Center().toTuple()) < coupe + 0.05] + (_solides(list(gardees)) if gardees else [])
        self.faces, self.styles = [], []                                            # faces coupées : [contours], et leurs hachures
        if coupe is not None:
            pl = cq.Plane(origin=tuple(self.d * coupe), xDir=tuple(self.x), normal=tuple(self.d))
            devant = cq.Workplane(pl).rect(4000, 4000).extrude(4000).val()
            reste = []
            for i, s in enumerate(sol):
                b = s.BoundingBox()
                c = [np.dot(self.d, p) for p in ((x, y, z) for x in (b.xmin, b.xmax) for y in (b.ymin, b.ymax) for z in (b.zmin, b.zmax))]
                if min(c) >= coupe:
                    continue
                k = s.cut(devant) if max(c) > coupe else s
                for q in k.Solids():
                    reste.append(q)
                    for f in q.Faces():
                        if f.geomType() == "PLANE":
                            c, n = f.Center(), f.normalAt()
                            if n.x * self.d[0] + n.y * self.d[1] + n.z * self.d[2] > 0.9999 and abs(np.dot(self.d, (c.x, c.y, c.z)) - coupe) < 1e-3:
                                self.faces.append([self._contour(w) for w in [f.outerWire()] + list(f.innerWires())])
                                self.styles.append(((45, 2.2), (135, 2.2), (45, 1.3), (135, 1.3), (45, 3.2), (135, 3.2))[i % 6] if len(sol) > 1 else (45, 2.2))
            sol = reste
        algo = HLRBRep_Algo()
        for s in sol + pleins:
            algo.Add(s.wrapped)
        algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*self.d), gp_Dir(*self.x))))
        algo.Update()
        algo.Hide()
        h = HLRBRep_HLRToShape(algo)
        self.vis = _courbes(h.VCompound(), pas) + _courbes(h.OutLineVCompound(), pas)
        self.lisses = _courbes(h.Rg1LineVCompound(), pas)
        self.cach = _courbes(h.HCompound(), pas) + _courbes(h.OutLineHCompound(), pas) if cachees else []
        if section:                                                                 # la section seule, sans ce qui se voit derrière
            self.vis, self.lisses = [(np.vstack([w, w[:1]]), None) for f in self.faces for w in f], []
        tout = np.vstack([c[0] for c in self.vis])
        self.boite = (*tout.min(0), *tout.max(0))
        # points auxquels une cote peut s'accrocher : bouts des traits, centres et quadrants des cercles, contours coupés
        P = [c[0][[0, -1]] for c in self.vis + self.cach + self.lisses]
        for c in self.vis + self.cach:
            if c[1]:
                (a, b), r = c[1]
                P.append(np.array([[a, b], [a + r, b], [a - r, b], [a, b + r], [a, b - r]]))
        P += [w for f in self.faces for w in f]
        self.points = np.vstack(P + [tout[:0]])

    def _contour(self, w):
        pts = []
        for e in w.Edges():
            n = 1 if e.geomType() == "LINE" else 48
            pts.append(np.array([(np.dot(self.x, p.toTuple()), np.dot(self.y, p.toTuple())) for p in (e.positionAt(i / n) for i in range(n + 1))]))
        # met les arêtes bout à bout
        c, reste = pts[0], pts[1:]
        while reste:
            k, inv = min(((i, j) for i in range(len(reste)) for j in (0, 1)), key=lambda t: np.linalg.norm(reste[t[0]][-1 if t[1] else 0] - c[-1]))
            q = reste.pop(k)
            c = np.vstack([c, (q[::-1] if inv else q)[1:]])
        return c

    def existe(self, u=None, v=None, tol=0.02):
        """Points de la vue à l'abscisse u (ou à l'ordonnée v)."""
        k = np.ones(len(self.points), bool)
        if u is not None:
            k &= np.abs(self.points[:, 0] - u) < tol
        if v is not None:
            k &= np.abs(self.points[:, 1] - v) < tol
        return self.points[k]

    def cercle(self, centre, d, tol=0.02):
        return any(c[1] and abs(2 * c[1][1] - d) < 2 * tol and math.hypot(c[1][0][0] - centre[0], c[1][0][1] - centre[1]) < tol for c in self.vis + self.cach)


# ---------------------------------------------------------------------------- la feuille
_CAP = pdfmetrics.getFont(POLICE).face.capHeight / 1000 or 0.7


def propre(s):
    """La police n'a pas le signe moins typographique : un tiret demi-cadratin le remplace."""
    return s.replace("\u2212", "\u2013")


def largeur(s, h):
    """Largeur d'un texte de hauteur h (mm), hauteur prise sur une capitale."""
    return pdfmetrics.stringWidth(propre(s), POLICE, h / _CAP) if s else 0


class Dossier:
    """Un PDF de plusieurs feuilles A3. feuilles : fonctions qui dessinent chacune la leur."""

    def __init__(self, chemin, titre, projet, organisme, date, total):
        self.c = canvas.Canvas(chemin, pagesize=landscape(A3))
        self.c.setTitle(titre)
        self.c.setAuthor(organisme)
        self.c.setSubject(projet)
        self.c.setCreator("scripts/dossier_l3")
        self.projet, self.organisme, self.date, self.total, self.n = projet, organisme, date, total, 0
        self.controles, self.alertes = [], []

    def fin(self):
        self.c.save()


class Feuille:
    L, H = 420.0, 297.0
    X0, Y0, X1, Y1 = 20.0, 10.0, 410.0, 287.0         # cadre : 20 mm à gauche pour la reliure, 10 mm ailleurs (ISO 5457)
    CART = (180.0, 50.0)                               # cartouche

    def __init__(self, dos, numero, titre, ech="1:1", matiere="PETG", masse="", quantite="", type_doc="Plan de définition", notes=(), tolerances=True, modele=""):
        self.dos, self.c, self.numero, self.titre = dos, dos.c, numero, titre
        dos.n += 1
        self.folio, self.boites, self.traits, self.vues, self.nctrl = dos.n, [], [], [], 0
        self.tol_gen = "± 0,3" if tolerances else ""
        self._cadre()
        self._cartouche(ech, matiere, masse, quantite, type_doc, modele)
        self._notes(notes, tolerances)

    def controle(self, quoi, nominal, tol, moyen):
        """Ajoute une ligne à la fiche de contrôle ; rend son numéro, à mettre dans la bulle."""
        self.nctrl += 1
        self.dos.controles.append(dict(plan=self.numero, piece=self.titre, n=self.nctrl, quoi=quoi, nominal=nominal, tol=" / ".join(tol) if isinstance(tol, tuple) else tol, moyen=moyen))
        return self.nctrl

    # ---- dessin élémentaire (mm sur le papier)
    def trait(self, pts, ep=FIN, style="plein", couleur=0):
        c = self.c
        c.setLineWidth(ep * mm)
        c.setStrokeGray(couleur)
        c.setLineCap(1 if style == "plein" else 0)
        c.setLineJoin(1)
        c.setDash(*{"plein": ([], 0), "cache": ([2.6 * mm, 1.1 * mm], 0), "axe": ([7 * mm, 1.0 * mm, 0.7 * mm, 1.0 * mm], 0), "fantome": ([7 * mm, 1 * mm, 0.7 * mm, 1 * mm, 0.7 * mm, 1 * mm], 0)}[style])
        p = c.beginPath()
        p.moveTo(pts[0][0] * mm, pts[0][1] * mm)
        for q in pts[1:]:
            p.lineTo(q[0] * mm, q[1] * mm)
        c.drawPath(p, stroke=1, fill=0)

    def rond(self, x, y, r, ep=FIN, plein=None, style="plein"):
        c = self.c
        c.setLineWidth(ep * mm)
        c.setStrokeGray(0)
        c.setDash(*(([], 0) if style == "plein" else ([5 * mm, 1 * mm, 0.7 * mm, 1 * mm], 0)))
        if plein is not None:
            c.setFillGray(plein)
        c.circle(x * mm, y * mm, r * mm, stroke=1, fill=plein is not None)
        c.setFillGray(0)

    def fleche(self, x, y, ang, L=FLECHE):
        """Flèche pleine, pointe en (x, y), venant de la direction ang (rad)."""
        c, a = self.c, 0.16
        c.setFillGray(0)
        c.setDash([], 0)
        p = c.beginPath()
        p.moveTo(x * mm, y * mm)
        for s in (-1, 1):
            p.lineTo((x + L * math.cos(ang + s * a)) * mm, (y + L * math.sin(ang + s * a)) * mm)
        p.close()
        c.drawPath(p, stroke=0, fill=1)

    def texte(self, x, y, s, h=3.5, ancre="g", angle=0, note=True, gris=0):
        c, w = self.c, largeur(s, h)
        dx = {"g": 0, "c": -w / 2, "d": -w}[ancre]
        c.saveState()
        if note:                                        # fond blanc : un trait d'axe ne barre pas le texte
            c.saveState()
            c.translate(x * mm, y * mm)
            c.rotate(angle)
            c.setFillGray(1)
            c.rect((dx - 0.3) * mm, -0.35 * mm, (w + 0.6) * mm, (h + 0.8) * mm, stroke=0, fill=1)
            c.restoreState()
        c.setFillGray(gris)
        c.setFont(POLICE, h / _CAP * mm)
        c.translate(x * mm, y * mm)
        c.rotate(angle)
        c.drawString(dx * mm, 0, propre(s))
        c.restoreState()
        a = math.radians(angle)
        co = [(x + p * math.cos(a) - q * math.sin(a), y + p * math.sin(a) + q * math.cos(a)) for p in (dx, dx + w) for q in (0, h)]
        if note:
            self.boites.append((min(p[0] for p in co), min(p[1] for p in co), max(p[0] for p in co), max(p[1] for p in co), s))
        return w

    # ---- habillage
    def _cadre(self):
        a, b, c, d = self.X0, self.Y0, self.X1, self.Y1
        self.trait([(a, b), (c, b), (c, d), (a, d), (a, b)], 0.7)
        nx, ny = 8, 6                                   # repères de zones
        for i in range(nx):
            x = a + (c - a) * (i + 0.5) / nx
            for y in (b - 4.5, d + 1.6):
                self.texte(x, y, str(i + 1), 2.5, "c", note=False)
            if i:
                x = a + (c - a) * i / nx
                self.trait([(x, b - 5), (x, b)])
                self.trait([(x, d), (x, d + 5)])
        for i in range(ny):
            y = b + (d - b) * (i + 0.5) / ny - 1.2
            for x in (a - 3.4, c + 3.4):
                self.texte(x, y, "FEDCBA"[i], 2.5, "c", note=False)
            if i:
                y = b + (d - b) * i / ny
                self.trait([(a - 5, y), (a, y)])
                self.trait([(c, y), (c + 5, y)])

    def _cartouche(self, ech, matiere, masse, quantite, type_doc, modele):
        W, H = self.CART
        x, y = self.X1 - W, self.Y0
        self.trait([(x, y), (x, y + H), (x + W, y + H)], 0.7)
        L1, L2, L3, L4 = y + 10, y + 20, y + 30, y + 37
        for v in (L1, L2, L3, L4):
            self.trait([(x, v), (x + W, v)], 0.25)

        def case(x0, y0, etiquette, valeur, h=3.2, w=None):
            self.texte(x0 + 1.2, y0 + 7.1, etiquette, 1.7, note=False, gris=0.25)
            while w and largeur(valeur, h) > w - 2.4:
                h -= 0.1
            self.texte(x0 + 1.2, y0 + 1.9, valeur, h, note=False)
        cols = [(0, 40, "Dessiné par", ""), (40, 40, "Vérifié par", ""), (80, 40, "Approuvé par", ""), (120, 30, "Date", self.dos.date), (150, 30, "Indice", "A")]
        for a, w, e, v in cols:
            case(x + a, y, e, v, w=w)
            if a:
                self.trait([(x + a, y), (x + a, L1)], 0.25)
        cols = [(0, 60, "Matière", matiere), (60, 30, "Masse imprimée", masse), (90, 30, "Nombre par tracker", quantite), (120, 60, "Fichier de la pièce", modele)]
        for a, w, e, v in cols:
            case(x + a, L1, e, v, w=w)
            if a:
                self.trait([(x + a, L1), (x + a, L2)], 0.25)
        cols = [(0, 60, "Type de document", type_doc), (60, 30, "Échelle", ech), (90, 30, "Format", "A3"), (120, 30, "Folio", f"{self.folio}/{self.dos.total}")]
        for a, w, e, v in cols:
            case(x + a, L2, e, v, w=w)
            if a:
                self.trait([(x + a, L2), (x + a, L3)], 0.25)
        self.trait([(x + 150, L2), (x + 150, L3)], 0.25)
        self._diedre(x + 165, L2 + 5)
        self.texte(x + 1.8, L3 + 2.0, self.dos.organisme, 2.5, note=False)
        self.texte(x + W - 1.8, L3 + 2.0, "Tolérancement ISO 8015", 2.0, "d", note=False)
        h = 5.0
        while largeur(self.titre, h) > 118:
            h -= 0.1
        self.texte(x + 1.8, L4 + 5.2, self.titre, h, note=False)
        h = 2.2
        while largeur(self.dos.projet, h) > 119:
            h -= 0.05
        self.texte(x + 1.8, L4 + 1.4, self.dos.projet, h, note=False, gris=0.2)
        self.trait([(x + 124, L4), (x + 124, y + H)], 0.25)
        self.texte(x + 125.2, L4 + 9.6, "Numéro du plan", 1.7, note=False, gris=0.25)
        self.texte(x + 152, L4 + 3.2, self.numero, 5.0, "c", note=False)
        self.boites.append((x, y, x + W, y + H, "[cartouche]"))

    def _diedre(self, x, y):
        """Symbole de la projection du premier dièdre : tronc de cône, puis sa vue de gauche."""
        self.trait([(x - 11, y - 1.5), (x - 11, y + 1.5), (x - 4, y + 3), (x - 4, y - 3), (x - 11, y - 1.5)], 0.3)
        self.trait([(x - 12.5, y), (x - 2.5, y)], FIN, "axe")
        for r in (1.5, 3):
            self.rond(x + 5, y, r, 0.3)
        self.trait([(x + 0.8, y), (x + 9.2, y)], FIN, "axe")
        self.trait([(x + 5, y - 4.2), (x + 5, y + 4.2)], FIN, "axe")

    def _notes(self, notes, tolerances):
        n = list(notes)
        if tolerances:
            n = ["Cotes en mm. Sans indication : ± 0,3 mm, angles ± 0,5°.", "Le modèle 3D donne toute la forme ; ce plan donne les cotes de fonction et de contrôle.", "Casser les arêtes vives. Pas de support d'impression."] + n
        W, H = self.CART
        x, y = self.X1 - W, self.Y0 + H + 3.2
        lignes = []
        for i, t in enumerate(n):
            mots, l = t.split(" "), ""
            for m in mots:
                if largeur((l + " " + m).strip(), 2.5) > W - 8:
                    lignes.append((i, l))
                    l = m
                    i = None
                else:
                    l = (l + " " + m).strip()
            lignes.append((i, l))
        for k, (i, l) in enumerate(reversed(lignes)):
            if i is not None:
                self.texte(x, y + 4.0 * k, f"{i + 1}.", 2.5)
            self.texte(x + 5, y + 4.0 * k, l, 2.5)
        self.haut_notes = y + 4.0 * len(lignes) + 1

    def tableau(self, x, y, lignes, w, h=5.0, titre=None, t=2.5):
        """Tableau dont le coin haut gauche est en (x, y). lignes : textes par colonne ; w : largeurs."""
        if titre:
            self.texte(x, y + 1.5, titre, 3.2)
        for i, l in enumerate(lignes):
            Y, X = y - h * (i + 1), x
            for q, b in zip(l, w):
                self.trait([(X, Y), (X + b, Y), (X + b, Y + h), (X, Y + h), (X, Y)], FIN)
                e = t
                while largeur(q, e) > b - 2:
                    e -= 0.05
                self.texte(X + 1, Y + (h - e) / 2, q, e, note=False)
                X += b
        return y - h * len(lignes)

    # ---- vues
    def vue(self, proj, x, y, ref=None, ech=1.0, nom=None, axes=True):
        """Pose une projection : le point ref (u, v) de la vue va en (x, y) sur la feuille ; sans ref, le milieu de sa boîte."""
        return Vue(self, proj, x, y, ref, ech, nom)

    def fermer(self):
        """Contrôle de la feuille (textes qui se touchent ou sortent du cadre), puis page suivante."""
        B = self.boites
        for i, a in enumerate(B):
            if a[0] < self.X0 or a[1] < self.Y0 or a[2] > self.X1 or a[3] > self.Y1:
                self.dos.alertes.append(f"{self.numero} : « {a[4]} » sort du cadre")
            for b in B[:i]:
                if min(a[2], b[2]) - max(a[0], b[0]) > 0.3 and min(a[3], b[3]) - max(a[1], b[1]) > 0.3:
                    self.dos.alertes.append(f"{self.numero} : « {a[4]} » touche « {b[4]} »")
        if self.traits:
            P = np.vstack([np.hstack([t[:-1], t[1:]]) for t in self.traits if len(t) > 1])
            D = P[:, 2:4] - P[:, 0:2]
            D[np.abs(D) < 1e-9] = 1e-9
            for a in B:
                if a[4] == "[cartouche]":
                    continue
                m = 0.35                                            # le fond blanc du texte ne doit effacer aucun trait
                t = np.stack([(np.array(a[0:2]) - m - P[:, 0:2]) / D, (np.array(a[2:4]) + m - P[:, 0:2]) / D])
                if (np.maximum(t.min(0).max(1), 0) < np.minimum(t.max(0).min(1), 1)).any():
                    self.dos.alertes.append(f"{self.numero} : « {a[4]} » est sur un trait")
        self.c.showPage()


# ---------------------------------------------------------------------------- symboles de l'ISO 1101
def symbole(f, nom, x, y, h):
    """Dessine un symbole de tolérance géométrique dans un carré de côté h, coin bas gauche en (x, y)."""
    m, e = h / 2, 0.3
    T = lambda *p: f.trait([(x + a * h, y + b * h) for a, b in p], e)
    if nom == "coaxialite":
        f.rond(x + m, y + m, 0.36 * h, e)
        f.rond(x + m, y + m, 0.18 * h, e)
    elif nom == "perpendicularite":
        T((0.15, 0.2), (0.85, 0.2))
        T((0.5, 0.2), (0.5, 0.85))
    elif nom == "parallelisme":
        T((0.2, 0.15), (0.5, 0.85))
        T((0.5, 0.15), (0.8, 0.85))
    elif nom == "planeite":
        T((0.08, 0.25), (0.68, 0.25), (0.92, 0.75), (0.32, 0.75), (0.08, 0.25))
    elif nom == "localisation":
        f.rond(x + m, y + m, 0.26 * h, e)
        T((0.06, 0.5), (0.94, 0.5))
        T((0.5, 0.06), (0.5, 0.94))
    elif nom == "battement":
        T((0.2, 0.15), (0.72, 0.8))
        f.fleche(x + 0.8 * h, y + 0.9 * h, math.atan2(-0.65, -0.52), 0.34 * h)
    elif nom == "symetrie":
        T((0.12, 0.5), (0.88, 0.5))
        T((0.27, 0.74), (0.73, 0.74))
        T((0.27, 0.26), (0.73, 0.26))
    else:
        raise ValueError(nom)


class Vue:
    ECART, PAS = 9.0, 7.5                             # première ligne de cote, puis les suivantes (mm)

    def __init__(self, f, proj, x, y, ref, ech, nom):
        self.f, self.p, self.ech = f, proj, ech
        b = proj.boite
        u, v = ref if ref is not None else ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
        self.ox, self.oy = x - u * ech, y - v * ech
        (self.x0, self.y0), (self.x1, self.y1) = self.S(b[0], b[1]), self.S(b[2], b[3])
        self._dessiner()
        f.vues.append(self)
        if nom:
            f.texte((self.x0 + self.x1) / 2, self.y1 + 4 if not isinstance(nom, tuple) else nom[1], nom if isinstance(nom, str) else nom[0], 5, "c")

    def S(self, u, v):
        return self.ox + u * self.ech, self.oy + v * self.ech

    def _dessiner(self):
        f = self.f
        for contours, st in zip(self.p.faces, self.p.styles):
            self._hachures(contours, *st)
        tr = lambda c: [self.S(*q) for q in c[0]]
        for c in self.p.cach:
            f.trait(tr(c), FIN, "cache")
        for c in self.p.lisses if self.ech >= 1 else []:
            f.trait(tr(c), 0.13, couleur=0.45)
        for c in self.p.vis:
            f.trait(tr(c), FORT)
            f.traits.append(np.array(tr(c)))

    def _hachures(self, contours, angle, pas):
        c = self.f.c
        c.saveState()
        p, B = c.beginPath(), []
        for w in contours:
            q = [self.S(*z) for z in w]
            B += q
            p.moveTo(q[0][0] * mm, q[0][1] * mm)
            for z in q[1:]:
                p.lineTo(z[0] * mm, z[1] * mm)
            p.close()
        c.clipPath(p, stroke=0, fill=0, fillMode=canvas.FILL_EVEN_ODD)
        B = np.array(B)
        (x0, y0), (x1, y1) = B.min(0), B.max(0)
        a, d = math.radians(angle), math.hypot(x1 - x0, y1 - y0) + 2
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        k0 = (cx * -math.sin(a) + cy * math.cos(a)) / pas           # mêmes lignes d'une face à l'autre
        n = int(d / pas / 2) + 2
        for k in range(-n, n + 1):
            o = (math.floor(k0) + k) * pas - k0 * pas
            X, Y = cx - o * math.sin(a), cy + o * math.cos(a)
            self.f.trait([(X - d * math.cos(a), Y - d * math.sin(a)), (X + d * math.cos(a), Y + d * math.sin(a))], 0.13)
        c.restoreState()

    # ---- axes et repères de coupe
    def axe(self, u0, v0, u1, v1, ext=3.0):
        (a, b), (c, d) = self.S(u0, v0), self.S(u1, v1)
        L = math.hypot(c - a, d - b) or 1
        e, g = (c - a) / L * ext, (d - b) / L * ext
        self.f.trait([(a - e, b - g), (c + e, d + g)], FIN, "axe")

    def croix(self, centre, d, ext=2.5):
        u, v, r = *centre, d / 2
        self.axe(u - r, v, u + r, v, ext)
        self.axe(u, v - r, u, v + r, ext)

    def cercle_axe(self, centre, d):
        """Cercle en trait mixte : cercle de perçage, primitif d'une roue."""
        x, y = self.S(*centre)
        self.f.rond(x, y, d / 2 * self.ech, FIN, style="axe")

    def arc_axe(self, centre, r, a0, a1):
        """Arc en trait mixte, de a0 à a1 (degrés) : primitif d'un secteur denté."""
        n = max(8, int(abs(a1 - a0) / 2))
        self.f.trait([self.S(centre[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), centre[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], FIN, "axe")

    def trace_coupe(self, lettre, u=None, v=None, sens=1, ext=(9.0, 9.0)):
        """Trace d'un plan de coupe vertical (u) ou horizontal (v) ; sens : côté vers lequel on regarde (+1 : droite ou haut) ;
        ext : dépassement en bas (à gauche), puis en haut (à droite)."""
        f, (e0, e1) = self.f, ext if isinstance(ext, tuple) else (ext, ext)
        if u is not None:
            x, _ = self.S(u, 0)
            P, Q, n = (x, self.y0 - e0), (x, self.y1 + e1), (sens, 0)
        else:
            _, y = self.S(0, v)
            P, Q, n = (self.x0 - e0, y), (self.x1 + e1, y), (0, sens)
        f.trait([P, Q], FIN, "axe")
        L = math.hypot(Q[0] - P[0], Q[1] - P[1])
        t = ((Q[0] - P[0]) / L, (Q[1] - P[1]) / L)
        for E, s in ((P, 1), (Q, -1)):
            f.trait([E, (E[0] + s * t[0] * 5, E[1] + s * t[1] * 5)], FORT)
            q = (E[0] + n[0] * 7, E[1] + n[1] * 7)
            f.trait([E, q], FIN)
            f.traits.append(np.array([(E[0] + s * t[0] * 5, E[1] + s * t[1] * 5), E, q]))
            f.fleche(*q, math.atan2(-n[1], -n[0]))
            if n[0]:                                        # plan vertical : la lettre est au bout de la trace
                f.texte(E[0], E[1] + (1.2 if s < 0 else -6.2), lettre, 5, "c")
            else:
                f.texte(E[0] + (1.4 if s < 0 else -1.4), E[1] - 2.5, lettre, 5, "g" if s < 0 else "d")

    def fleche_vue(self, lettre, u, v, dx, dy, L=11.0):
        """Flèche qui désigne une vue prise dans une autre direction (ISO 128-3) : pointe vers (u, v), venant de (dx, dy)."""
        x, y = self.S(u, v)
        n = math.hypot(dx, dy)
        dx, dy = dx / n, dy / n
        P = (x + dx * 2, y + dy * 2)
        Q = (P[0] + dx * L, P[1] + dy * L)
        self.f.trait([P, Q], MOYEN)
        self.f.fleche(*P, math.atan2(dy, dx), 4)
        self.f.texte(Q[0] + (2.2 if abs(dy) > abs(dx) else 0), Q[1] + (-2.5 if abs(dy) > abs(dx) else 1.2), lettre, 5, "g" if abs(dy) > abs(dx) else "c")

    # ---- cotes
    def _point(self, u=None, v=None, vers=None, libre=False):
        """Le point de la vue à l'abscisse u (ou à l'ordonnée v), le plus proche du côté « vers » : celui d'où part la ligne d'attache."""
        q = self.p.existe(u, v)
        if not len(q):
            if libre:
                return None
            raise CoteFausse(f"{self.f.numero} : rien dans la vue à {'u' if v is None else 'v'} = {u if v is None else v:.3f}")
        k = 1 if v is None else 0
        return q[q[:, k].argmax() if vers > 0 else q[:, k].argmin()]

    def _valeur(self, x, pre, suf, tol, texte, dec):
        s = texte if texte is not None else pre + nombre(x, dec) + suf
        return s, tol                                   # au dixième ; au centième (dec=2) pour les ajustements

    def _ecrire(self, x, y, ang, s, tol, h=3.5, ancre="c", ctrl=None):
        """Texte d'une cote, avec sa tolérance et sa bulle de contrôle, posé sur la ligne en (x, y)."""
        f, a = self.f, math.radians(ang)
        haut, bas = tol if isinstance(tol, tuple) else (None, None)
        s2 = s + (" " + tol if isinstance(tol, str) else "")
        w = largeur(s2, h) + (max(largeur(haut, 2.3), largeur(bas, 2.3)) + 0.8 if haut else 0) + (6.0 if ctrl else 0)
        g = {"c": -w / 2, "g": 0, "d": -w}[ancre]
        P = lambda p, q: (x + p * math.cos(a) - q * math.sin(a), y + p * math.sin(a) + q * math.cos(a))
        if ctrl:                                                # (quoi, moyen, nominal, tolérance) : ce qui manque vient de la cote
            quoi, moyen, nominal, admis = tuple(ctrl) + (None,) * (4 - len(ctrl))
            n = f.controle(quoi, nominal or s, admis or tol or f.tol_gen, moyen or "pied à coulisse")
            b = P(g + 2.3, h / 2)
            f.rond(*b, 2.3, FIN)
            f.texte(b[0] - (0 if not ang else -1.0), b[1] - (1.0 if not ang else 0), str(n), 2.0, "c", ang)
            g += 6.0
        f.texte(*P(g, 0), s2, h, "g", ang)
        if haut:
            g += largeur(s2, h) + 0.8
            f.texte(*P(g, 2.4), haut, 2.3, "g", ang)
            f.texte(*P(g, -0.4), bas, 2.3, "g", ang)
        return w

    def _ligne(self, P, Q, s, tol, ctrl=None, dehors=None, decal=0.0, geo=None, ref=None, vers=1):
        f = self.f
        ang = math.degrees(math.atan2(Q[1] - P[1], Q[0] - P[0]))
        if ang > 90.01 or ang <= -89.99:
            P, Q = Q, P
            ang = math.degrees(math.atan2(Q[1] - P[1], Q[0] - P[0]))
        if abs(ang + 90) < 0.01:
            P, Q, ang = Q, P, 90.0
        L, a = math.hypot(Q[0] - P[0], Q[1] - P[1]), math.radians(ang)
        t, n = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        s2 = s + (" " + tol if isinstance(tol, str) else "")
        w = largeur(s2, 3.5) + (max(map(lambda q: largeur(q, 2.3), tol)) + 0.8 if isinstance(tol, tuple) else 0) + (6.0 if ctrl else 0)
        ext = L < 2 * FLECHE + 1.5                              # flèches à l'extérieur
        dehors = ("d" if w > L - 0.6 else None) if dehors is None else dehors or None
        p0, p1 = P, Q
        if ext:
            p0, p1 = (P[0] - t[0] * 6, P[1] - t[1] * 6), (Q[0] + t[0] * 6, Q[1] + t[1] * 6)
        d0 = (FLECHE + 4.0 if ext else 1.5)
        if dehors == "d":
            C = (Q[0] + t[0] * d0, Q[1] + t[1] * d0)
            p1 = (Q[0] + t[0] * (d0 + w), Q[1] + t[1] * (d0 + w))
            an = "g"
        elif dehors == "g":
            C = (P[0] - t[0] * d0, P[1] - t[1] * d0)
            p0 = (P[0] - t[0] * (d0 + w), P[1] - t[1] * (d0 + w))
            an = "d"
        else:
            C, an = ((P[0] + Q[0]) / 2 + t[0] * decal, (P[1] + Q[1]) / 2 + t[1] * decal), "c"
        f.trait([p0, p1], FIN)
        f.traits.append(np.array([p0, p1]))
        f.fleche(*P, a if not ext else a + math.pi)
        f.fleche(*Q, a + math.pi if not ext else a)
        self._ecrire(C[0] + n[0] * POSE, C[1] + n[1] * POSE, ang, s, tol, 3.5, an, ctrl)
        if geo or ref:
            x = C[0] - (0 if an == "c" else -w / 2 if an == "g" else w / 2)
            quoi = ctrl[0] if ctrl else None
            if ang == 0:
                self._cadres(x, C[1] - 1.2, geo or [], ref, "c", quoi)
            else:                                               # sous une cote verticale : cadre horizontal, relié à la ligne
                w = max([sum([6.0] + [max(6.0, largeur(q, 3.0) + 2.6) for q in k[1:]]) for k in geo or []] + [12.0])
                self._cadres(C[0] + 2.0 if vers > 0 else C[0] - 2.0 - w, p0[1], geo or [], ref, "g", quoi, "d" if vers > 0 else "g")
        return C

    def h(self, ua, ub, rang=1, cote="haut", va=None, vb=None, pre="", suf="", tol=None, ctrl=None, texte=None, y=None, dehors=None, decal=0.0, geo=None, ref=None, libre=False, dec=1):
        """Cote horizontale entre les abscisses ua et ub ; cote : au-dessus (« haut ») ou au-dessous (« bas ») de la vue."""
        s = 1 if cote == "haut" else -1
        Y = y if y is not None else (self.y1 + self.ECART + self.PAS * (rang - 1) if s > 0 else self.y0 - self.ECART - self.PAS * (rang - 1))
        P = []
        for u, v in ((ua, va), (ub, vb)):
            if v is None:
                q = self._point(u=u, vers=s, libre=libre)
                v = q[1] if q is not None else 0
            elif not libre and not len(self.p.existe(u=u)):
                raise CoteFausse(f"{self.f.numero} : rien dans la vue à u = {u:.3f}")
            X, V = self.S(u, v)
            sg = 1 if Y > V else -1
            if abs(Y - V) > 1:
                self.f.trait([(X, V + sg * 0.8), (X, Y + sg * 1.6)], FIN)
                self.f.traits.append(np.array([(X, V + sg * 0.8), (X, Y + sg * 1.6)]))
            P.append((X, Y))
        t, tol = self._valeur(abs(ub - ua), pre, suf, tol, texte, dec)
        return self._ligne(P[0], P[1], t, tol, ctrl, dehors, decal, geo, ref)

    def v(self, va, vb, rang=1, cote="droite", ua=None, ub=None, pre="", suf="", tol=None, ctrl=None, texte=None, x=None, dehors=None, decal=0.0, geo=None, ref=None, libre=False, dec=1):
        """Cote verticale entre les ordonnées va et vb ; cote : à droite ou à gauche de la vue."""
        s = 1 if cote == "droite" else -1
        X = x if x is not None else (self.x1 + self.ECART + self.PAS * (rang - 1) if s > 0 else self.x0 - self.ECART - self.PAS * (rang - 1))
        P = []
        for v, u in ((va, ua), (vb, ub)):
            if u is None:
                q = self._point(v=v, vers=s, libre=libre)
                u = q[0] if q is not None else 0
            elif not libre and not len(self.p.existe(v=v)):
                raise CoteFausse(f"{self.f.numero} : rien dans la vue à v = {v:.3f}")
            U, Y = self.S(u, v)
            sg = 1 if X > U else -1
            if abs(X - U) > 1:
                self.f.trait([(U + sg * 0.8, Y), (X + sg * 1.6, Y)], FIN)
                self.f.traits.append(np.array([(U + sg * 0.8, Y), (X + sg * 1.6, Y)]))
            P.append((X, Y))
        t, tol = self._valeur(abs(vb - va), pre, suf, tol, texte, dec)
        return self._ligne(P[0], P[1], t, tol, ctrl, dehors, decal, geo, ref, s)

    def _etagere(self, x, y, vers, lignes, ctrl=None, geo=None, ref=None, tol=None):
        """Texte posé au bout d'une ligne de repère, vers la droite (1) ou la gauche (-1)."""
        f = self.f
        lignes = [lignes] if isinstance(lignes, str) else lignes
        w = max(largeur(l + (" " + tol if isinstance(tol, str) and i == 0 else ""), 3.5 if i == 0 else 2.5) for i, l in enumerate(lignes))
        w += (max(largeur(q, 2.3) for q in tol) + 0.8 if isinstance(tol, tuple) else 0) + (6.0 if ctrl else 0)
        f.trait([(x, y), (x + vers * (w + 1.5), y)], FIN)
        g = x + 0.8 if vers > 0 else x - w - 0.8
        self._ecrire(g, y + POSE, 0, lignes[0], tol, 3.5, "g", ctrl)
        for i, l in enumerate(lignes[1:]):
            f.texte(g, y - 3.4 - 3.6 * i, l, 2.5)
        if geo or ref:
            self._cadres(g, y - 1.2 - 3.6 * (len(lignes) - 1), geo or [], ref, "g", ctrl[0] if ctrl else None)

    def dia(self, centre, d, ang=45, L=10.0, pre="", suf="", tol=None, ctrl=None, geo=None, ref=None, texte=None, plus=(), vers=None, dec=1):
        """Diamètre d'un cercle vu de face, sur une ligne de repère partant à l'angle ang (degrés)."""
        if not self.p.cercle(centre, d):
            raise CoteFausse(f"{self.f.numero} : pas de cercle Ø{d:.3f} en {centre}")
        a, (x, y) = math.radians(ang), self.S(*centre)
        r = d / 2 * self.ech
        P = (x + r * math.cos(a), y + r * math.sin(a))
        Q = (P[0] + L * math.cos(a), P[1] + L * math.sin(a))
        self.f.trait([P, Q], FIN)
        self.f.traits.append(np.array([P, Q]))
        self.f.fleche(*P, a)
        s = texte if texte is not None else pre + "Ø" + nombre(d, dec) + suf
        self._etagere(*Q, vers or (1 if math.cos(a) >= -1e-6 else -1), [s, *plus], ctrl, geo, ref, tol)

    def rayon(self, centre, r, ang, L=8.0, pre="", vers=None, tol=None, ctrl=None):
        if not any(c[1] and abs(c[1][1] - r) < 0.03 and math.hypot(c[1][0][0] - centre[0], c[1][0][1] - centre[1]) < 0.05 for c in self.p.vis + self.p.cach):
            raise CoteFausse(f"{self.f.numero} : pas d'arc de rayon {r:.3f} en {centre}")
        a, (x, y) = math.radians(ang), self.S(*centre)
        P = (x + r * self.ech * math.cos(a), y + r * self.ech * math.sin(a))
        Q = (P[0] + L * math.cos(a), P[1] + L * math.sin(a))
        self.f.trait([P, Q], FIN)
        self.f.traits.append(np.array([P, Q]))
        self.f.fleche(*P, a)
        self._etagere(*Q, vers or (1 if math.cos(a) >= -1e-6 else -1), [pre + "R" + nombre(r)], ctrl, None, None, tol)

    def note(self, u, v, lignes, dx, dy, vers=None, point=False, geo=None, ref=None, ctrl=None, tol=None):
        """Ligne de repère depuis un point de la vue vers un texte décalé de (dx, dy) mm."""
        x, y = self.S(u, v)
        Q = (x + dx, y + dy)
        self.f.trait([(x, y), Q], FIN)
        self.f.traits.append(np.array([(x, y), Q]))
        if point:
            self.f.rond(x, y, 0.5, FIN, 0)
        else:
            self.f.fleche(x, y, math.atan2(dy, dx))
        self._etagere(*Q, vers or (1 if dx >= 0 else -1), lignes, ctrl, geo, ref, tol)

    def bulle(self, u, v, num, x, y, r=4.2):
        """Repère de nomenclature (ISO 6433) : point sur la pièce en (u, v), numéro cerclé en (x, y) sur la feuille."""
        f, P = self.f, self.S(u, v)
        a = math.atan2(P[1] - y, P[0] - x)
        f.trait([P, (x + r * math.cos(a), y + r * math.sin(a))], FIN)
        f.rond(*P, 0.55, FIN, 0)
        f.rond(x, y, r, MOYEN, 1)
        f.texte(x, y - 1.6, str(num), 3.2, "c", note=False)
        f.boites.append((x - r, y - r, x + r, y + r, f"[repère {num}]"))

    # ---- tolérances géométriques
    def _cadres(self, x, y, cadres, ref, ancre="g", quoi=None, bulle="d"):
        """Cadres de tolérance empilés sous (x, y), puis la référence éventuelle : [(symbole, valeur, référence...), ...]
        quoi : l'élément tolérancé, pour la fiche de contrôle ; bulle : de quel côté du cadre mettre son numéro."""
        f, H = self.f, 6.0
        for k, c in enumerate(cadres):
            w = [H] + [max(H, largeur(q, 3.0) + 2.6) for q in c[1:]]
            X = x - (sum(w) / 2 if ancre == "c" else 0)
            Y = y - H * (k + 1)
            f.c.setFillGray(1)
            f.c.rect(X * mm, Y * mm, sum(w) * mm, H * mm, stroke=0, fill=1)
            f.c.setFillGray(0)
            f.trait([(X, Y), (X + sum(w), Y), (X + sum(w), Y + H), (X, Y + H), (X, Y)], MOYEN)
            symbole(f, c[0], X, Y, H)
            if quoi:
                n = f.controle(f"{NOMS_GEO[c[0]]} : {quoi[0].lower() + quoi[1:]}, réf. {c[2]}", "", c[1], "comparateur")
                b = (X + sum(w) + 3.0 if bulle == "d" else X - 3.0, Y + H / 2)
                f.rond(*b, 2.3, FIN, 1)
                f.texte(b[0], b[1] - 1.0, str(n), 2.0, "c", note=False)
                f.boites.append((b[0] - 2.3, b[1] - 2.3, b[0] + 2.3, b[1] + 2.3, f"[contrôle {n}]"))
            p = X + H
            for q, l in zip(c[1:], w[1:]):
                f.trait([(p, Y), (p, Y + H)], MOYEN)
                f.texte(p + l / 2, Y + 1.5, q, 3.0, "c", note=False)
                f.boites.append((p, Y, p + l, Y + H, "[tolérance " + q + "]"))
                p += l
        if ref:
            X, Y = x + (0 if ancre == "c" else 6), y - H * len(cadres)
            p = [(X - 1.6, Y), (X + 1.6, Y), (X, Y - 2.6)]
            self._triangle(p)
            f.trait([(X, Y - 2.6), (X, Y - 4.4)], FIN)
            f.trait([(X - 3, Y - 10.4), (X + 3, Y - 10.4), (X + 3, Y - 4.4), (X - 3, Y - 4.4), (X - 3, Y - 10.4)], MOYEN)
            f.texte(X, Y - 9.0, ref, 3.2, "c")

    def _triangle(self, p):
        c = self.f.c
        c.setFillGray(0)
        q = c.beginPath()
        q.moveTo(p[0][0] * mm, p[0][1] * mm)
        for z in p[1:]:
            q.lineTo(z[0] * mm, z[1] * mm)
        q.close()
        c.drawPath(q, stroke=0, fill=1)

    def geo(self, u, v, dx, dy, cadres, quoi, vers=None):
        """Tolérance géométrique d'une surface : flèche en (u, v), cadre au bout d'un décalage (dx, dy) ; quoi : nom de la surface."""
        x, y = self.S(u, v)
        f, Q = self.f, (x + dx, y + dy)
        f.trait([(x, y), Q], FIN)
        f.fleche(x, y, math.atan2(dy, dx))
        w = sum([6.0] + [max(6.0, largeur(q, 3.0) + 2.6) for q in cadres[0][1:]])
        vers = vers or (1 if dx >= 0 else -1)
        if abs(dx) < 0.01:
            self._cadres(Q[0] - w / 2, Q[1] + (6.0 * len(cadres) if dy > 0 else 0), cadres, None, quoi=quoi)
        else:
            self._cadres(Q[0] if vers > 0 else Q[0] - w, Q[1] + 3.0, cadres, None, quoi=quoi, bulle="d" if vers > 0 else "g")

    def ref(self, u, v, lettre, dx=0.0, dy=-1.0, L=5.0):
        """Référence posée sur une surface : triangle en (u, v), cadre dans la direction (dx, dy)."""
        x, y = self.S(u, v)
        f, n = self.f, math.hypot(dx, dy)
        d = (dx / n, dy / n)
        t = (-d[1], d[0])
        self._triangle([(x + t[0] * 1.7, y + t[1] * 1.7), (x - t[0] * 1.7, y - t[1] * 1.7), (x + d[0] * 2.8, y + d[1] * 2.8)])
        q = (x + d[0] * (2.8 + L), y + d[1] * (2.8 + L))
        f.trait([(x + d[0] * 2.8, y + d[1] * 2.8), q], FIN)
        c = (q[0] + d[0] * 3, q[1] + d[1] * 3)
        f.trait([(c[0] - 3, c[1] - 3), (c[0] + 3, c[1] - 3), (c[0] + 3, c[1] + 3), (c[0] - 3, c[1] + 3), (c[0] - 3, c[1] - 3)], MOYEN)
        f.texte(c[0], c[1] - 1.6, lettre, 3.2, "c")

    # ---- détail agrandi
    def detail(self, lettre, centre, r, x, y, ech, legende="g"):
        """Agrandit un cercle de rayon r (mm réels) de cette vue autour de centre, en (x, y) sur la feuille. Rend la vue du détail."""
        f = self.f
        X, Y = self.S(*centre)
        f.rond(X, Y, r * self.ech, FIN)
        a = math.radians(135 if legende == "g" else 45)
        f.texte(X + (r * self.ech + 1.2) * math.cos(a), Y + (r * self.ech + 1.2) * math.sin(a), lettre, 5, "d" if legende == "g" else "g")
        return Detail(self, lettre, centre, r, x, y, ech)


class Detail(Vue):
    def __init__(self, mere, lettre, centre, r, x, y, ech):
        f = self.f = mere.f
        self.p, self.ech = mere.p, ech
        self.ox, self.oy = x - centre[0] * ech, y - centre[1] * ech
        R = r * ech
        self.x0, self.y0, self.x1, self.y1 = x - R, y - R, x + R, y + R
        c = f.c
        c.saveState()
        p = c.beginPath()
        p.circle(x * mm, y * mm, R * mm)
        c.clipPath(p, stroke=0, fill=0)
        n = len(f.traits)
        self._dessiner()
        c.restoreState()
        del f.traits[n:]
        f.rond(x, y, R, FIN)
        f.texte(x, y + R + 2.5, f"{lettre} ({nombre(ech)}:1)", 5, "c")
        f.vues.append(self)
