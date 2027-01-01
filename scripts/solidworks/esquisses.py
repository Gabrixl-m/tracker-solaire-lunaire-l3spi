"""
Esquisses et fonctions des pièces à construire dans SolidWorks, et leur reconstruction ici (OpenCascade) pour les comparer aux pièces d'origine.

Une pièce (Piece) est une liste de fonctions, comme dans l'arbre de création de SolidWorks :
  plus / moins      extrusion d'une esquisse, qui ajoute ou enlève de la matière, d'une cote à une autre le long d'un axe ;
  tour_plus / tour_moins   révolution autour d'un axe ;
  filet_plus / filet_moins   balayage d'un profil le long d'une hélice ;
  creux_lisse       enlèvement lissé à travers trois sections (un creux entre deux dents) ;
  repeter           répétition circulaire de fonctions.

Plans : l'axe X est normal au plan (y, z), l'axe Y au plan (x, z), l'axe Z au plan (x, y). Cotes en mm, angles en degrés.
"""
import math
import re

import cadquery as cq
import numpy as np
from cadquery import Vector

PLANS = {"X": (1, 2), "Y": (0, 2), "Z": (0, 1)}          # indices des deux coordonnées du plan normal à chaque axe
RANG = {"X": 0, "Y": 1, "Z": 2}


class V(float):
    """Cote qui porte un nom : elle devient une variable globale de la pièce, et toutes les cotes qui l'utilisent la suivent."""
    def __new__(cls, nom, valeur):
        o = float.__new__(cls, valeur)
        o.nom = nom
        return o


def nom_de(x):
    return getattr(x, "nom", None)


# ---------------------------------------------------------------------------
# CONTOURS : listes de traits ("L", p, q), ("A", p, q, centre, sens) et ("C", centre, diamètre) ; sens : +1 dans le sens (u vers v)

class Contour:
    """Un contour fermé, et les cotes à poser en premier : [(nom, genre, repères, valeur)]."""
    def __init__(self, traits, cotes=()):
        self.traits, self.cotes = traits, list(cotes)


def cercle(u, v, d, nom="Diametre"):
    return Contour([("C", (float(u), float(v)), float(d))], [(nom, "D", ("0c",), d)])


def polygone(points, conges=None, cotes=()):
    """Polygone fermé ; conges : {rang du sommet: rayon}."""
    conges, n, bouts = conges or {}, len(points), []
    for i, p in enumerate(points):
        p = np.array(p, float)
        if i not in conges:
            bouts.append((p, p, None))
            continue
        r = float(conges[i])
        a, b = (np.array(points[(i + d) % n], float) - p for d in (-1, 1))
        a, b = a / np.hypot(*a), b / np.hypot(*b)
        t = r / math.tan(math.acos(np.clip(a @ b, -1, 1)) / 2)
        c = p + (a + b) / np.hypot(*(a + b)) * math.hypot(r, t)
        bouts.append((p + a * t, p + b * t, (c, 1 if np.cross(a, b) < 0 else -1)))
    traits = []
    for i, (e, s, arc) in enumerate(bouts):
        if arc:
            traits.append(("A", tuple(e), tuple(s), tuple(arc[0]), arc[1]))
        traits.append(("L", tuple(s), tuple(bouts[(i + 1) % n][0])))
    return Contour(traits, cotes)


def rect(u0, u1, v0, v1, r=0.0, L=None, H=None, noms=("Largeur", "Hauteur")):
    """Rectangle ; r : rayon de ses coins ; L, H : ses cotes si elles portent un nom."""
    c = polygone([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], {i: r for i in range(4)} if r else None)
    k = [i for i, t in enumerate(c.traits) if t[0] == "L"]                         # bas, droite, haut, gauche
    c.cotes = [(noms[0], "U", (f"{k[3]}s", f"{k[1]}s"), L if L is not None else float(u1) - float(u0)),
               (noms[1], "V", (f"{k[0]}s", f"{k[2]}s"), H if H is not None else float(v1) - float(v0))]
    if r:
        c.cotes.append(("Rayon", "R", (f"{[i for i, t in enumerate(c.traits) if t[0] == 'A'][0]}c",), r))
    return c


def hexagone(u, v, s, pointe):
    """Hexagone de s sur plats ; pointe : « u » ou « v », l'axe qui passe par deux sommets."""
    a0 = 0.0 if pointe == "u" else math.pi / 2
    r = float(s) / math.cos(math.pi / 6) / 2
    c = polygone([(u + r * math.cos(a0 + k * math.pi / 3), v + r * math.sin(a0 + k * math.pi / 3)) for k in range(6)])
    c.hexa = (float(u), float(v), s)
    k = [i for i, t in enumerate(c.traits) if abs(t[1][1 if pointe == "u" else 0] - t[2][1 if pointe == "u" else 0]) < 1e-9]      # ses deux côtés droits
    c.cotes = [("Sur_plats", "V" if pointe == "u" else "U", (f"{k[0]}s", f"{k[1]}s"), s)]
    return c


def goutte(u, v, d, vers, tronque=0.6):
    """Trou rond imprimable sans support (G.goutte) : deux pans à 45° vers « +u », « -u », « +v » ou « -v », et une pointe coupée."""
    r = float(d) / 2
    sc, h = r * math.sqrt(0.5), r + tronque
    e = r * math.sqrt(2) - h
    assert e > 0
    w = {"+u": (1, 0), "-u": (-1, 0), "+v": (0, 1), "-v": (0, -1)}[vers]
    t = (w[1], -w[0])                                                          # (t, w) : repère direct
    q = lambda a, b: (u + a * t[0] + b * w[0], v + a * t[1] + b * w[1])
    A, B, C_, D = q(sc, sc), q(e, h), q(-e, h), q(-sc, sc)
    return Contour([("L", A, B), ("L", B, C_), ("L", C_, D), ("A", D, A, (float(u), float(v)), 1)], [("Diametre", "D", ("3c",), d)])


def oblong(u, v, d, course, vers):
    """Trou de diamètre d, allongé de course de part et d'autre, le long de u ou de v."""
    r, a, b = float(d) / 2, *((course, 0.0) if vers == "u" else (0.0, course))
    n = (0.0, -1.0) if vers == "u" else (1.0, 0.0)
    p = lambda s, k: (u + s * a + k * r * n[0], v + s * b + k * r * n[1])
    return Contour([("L", p(-1, 1), p(1, 1)), ("A", p(1, 1), p(1, -1), (u + a, v + b), 1), ("L", p(1, -1), p(-1, -1)), ("A", p(-1, -1), p(-1, 1), (u - a, v - b), 1)],
                   [("Diametre", "D", ("1c",), d), ("Course", "U" if vers == "u" else "V", ("3c", "1c"), 2 * course)])


def rond_coupe(u, v, d, demi, nom="Meplats"):
    """Cercle coupé par deux méplats, à ± demi du centre le long de u."""
    r, m = float(d) / 2, float(demi)
    h = math.sqrt(r * r - m * m)
    c = (float(u), float(v))
    P = [(u - m, v - h), (u + m, v - h), (u + m, v + h), (u - m, v + h)]
    return Contour([("A", P[0], P[1], c, 1), ("L", P[1], P[2]), ("A", P[2], P[3], c, 1), ("L", P[3], P[0])], [("Diametre", "D", ("0c",), d), (nom, "U", ("3s", "1s"), 2 * m)])


def fente(d, fond, ouverture):
    """Logement en U de largeur d, à fond rond centré en (fond, 0), ouvert vers +u jusqu'à ouverture."""
    r, f, o = float(d) / 2, float(fond), float(ouverture)
    return Contour([("A", (f, r), (f, -r), (f, 0.0), 1), ("L", (f, -r), (o, -r)), ("L", (o, -r), (o, r)), ("L", (o, r), (f, r))], [("Diametre", "D", ("0c",), d)])


def secteur(R, a0, a1, r=0.0):
    """Part de disque entre deux angles, de rayon R, évidée au rayon r."""
    a0, a1, R, r = math.radians(a0), math.radians(a1), float(R), float(r)
    p = lambda q, a: (q * math.cos(a), q * math.sin(a))
    o = (0.0, 0.0)
    t = [("L", p(r, a0) if r else o, p(R, a0)), ("A", p(R, a0), p(R, a1), o, 1), ("L", p(R, a1), p(r, a1) if r else o)]
    return Contour(t + ([("A", p(r, a1), p(r, a0), o, -1)] if r else []), [("Rayon", "R", ("1c",), R)])


def chapelet(u, v, d, pas, n):
    """Réunion de n cercles alignés le long de v, serrés au pas donné (lumière de réglage) : contour exact."""
    r, m = float(d) / 2, (n - 1) / 2
    w = math.sqrt(r * r - pas * pas / 4)
    c = [(float(u), v + pas * (k - m)) for k in range(n)]
    i = [v + pas * (k + 0.5 - m) for k in range(n - 1)]                         # hauteur des rencontres de deux cercles voisins
    t = [("A", (u - w, i[0]), (u + w, i[0]), c[0], 1)]
    t += [("A", (u + w, i[k - 1]), (u + w, i[k]), c[k], 1) for k in range(1, n - 1)]
    t += [("A", (u + w, i[-1]), (u - w, i[-1]), c[-1], 1)]
    t += [("A", (u - w, i[k]), (u - w, i[k - 1]), c[k], 1) for k in range(n - 2, 0, -1)]
    return Contour(t, [("Diametre", "D", ("0c",), d)])


# ---------------------------------------------------------------------------
# COTATION : relations et cotes qui contraignent totalement chaque esquisse, sans redondance

def _points(contours):
    """Traits numérotés de tous les contours, et points distincts : (traits, {repère: numéro du point}, positions)."""
    traits, rep, pos = [], {}, []

    def point(p):
        for i, q in enumerate(pos):
            if abs(q[0] - p[0]) < 1e-7 and abs(q[1] - p[1]) < 1e-7:
                return i
        pos.append((float(p[0]), float(p[1])))
        return len(pos) - 1
    for c in contours:
        c.debut = len(traits)
        for t in c.traits:
            n = len(traits)
            if t[0] == "C":
                rep[f"{n}c"] = point(t[1])
            else:
                rep[f"{n}s"], rep[f"{n}e"] = point(t[1]), point(t[2])
                if t[0] == "A":
                    rep[f"{n}c"] = point(t[3])
            traits.append(t)
    return traits, rep, pos


def rayon(t):
    return t[2] / 2 if t[0] == "C" else math.hypot(t[1][0] - t[3][0], t[1][1] - t[3][1])


def coter(contours, lettres, fixe=False):
    """Relations et cotes d'une esquisse. lettres : noms des axes u et v. Rend (relations, cotes, degrés de liberté restants) :
    relations [(genre, repères)], cotes [(nom, genre, repère a, repère b, valeur, expression)] où l'expression relie la cote à une variable globale ou à une
    autre cote de la même esquisse (écrite {nom})."""
    traits, rep, pos = _points(contours)
    ronds = [i for i, t in enumerate(traits) if t[0] in "AC"]
    n, rang_r = 2 * len(pos) + len(ronds), {i: 2 * len(pos) + k for k, i in enumerate(ronds)}
    lignes, J = [], np.zeros((0, n))

    def ligne(termes):
        x = np.zeros(n)
        for k, a in termes:
            x[k] += a
        return x

    def ajoute(eqs):
        """Ajoute des équations si chacune retire vraiment un degré de liberté."""
        nonlocal J
        M = np.vstack([J] + [e / np.linalg.norm(e) for e in eqs if np.linalg.norm(e) > 1e-12])
        if len(M) - len(J) < len(eqs) or np.linalg.matrix_rank(M, tol=1e-7) < len(M):
            return False
        J = M
        return True
    U, W = (lambda p: 2 * p), (lambda p: 2 * p + 1)
    for i in ronds:                                                            # un arc passe par ses deux bouts
        t = traits[i]
        if t[0] == "A":
            c = rep[f"{i}c"]
            for b in "se":
                p = rep[f"{i}{b}"]
                du, dv = pos[p][0] - pos[c][0], pos[p][1] - pos[c][1]
                ajoute([ligne([(U(p), du), (U(c), -du), (W(p), dv), (W(c), -dv), (rang_r[i], -rayon(t))])])
    if fixe:                                                                   # profil calculé : ses traits seront simplement fixés
        return [], [], 0
    relations, cotes, noms = [], [], {}

    def nommer(base):
        noms[base] = noms.get(base, 0) + 1
        return base if noms[base] == 1 else f"{base}_{noms[base]}"

    def dir_(i, p):                                                            # direction du trait i à son bout p
        t = traits[i]
        if t[0] == "L":
            d = (t[2][0] - t[1][0], t[2][1] - t[1][1])
        else:
            d = (-(pos[p][1] - t[3][1]), pos[p][0] - t[3][0])
        q = math.hypot(*d)
        return d[0] / q, d[1] / q
    # 1. traits parallèles aux axes
    for i, t in enumerate(traits):
        if t[0] == "L":
            a, b = rep[f"{i}s"], rep[f"{i}e"]
            if abs(t[1][1] - t[2][1]) < 1e-8 and ajoute([ligne([(W(a), 1), (W(b), -1)])]):
                relations.append(("H", (str(i),)))
            elif abs(t[1][0] - t[2][0]) < 1e-8 and ajoute([ligne([(U(a), 1), (U(b), -1)])]):
                relations.append(("V", (str(i),)))
    # 2. arcs tangents à leurs voisins
    for i, t in enumerate(traits):
        for j in range(i + 1, len(traits)):
            s = traits[j]
            if "C" in (t[0], s[0]) or (t[0], s[0]) == ("L", "L"):
                continue
            for p in {rep[f"{i}s"], rep[f"{i}e"]} & {rep[f"{j}s"], rep[f"{j}e"]}:
                a, b = dir_(i, p), dir_(j, p)
                if abs(a[0] * b[1] - a[1] * b[0]) > 1e-7:
                    continue
                arc, autre = (i, j) if t[0] == "A" else (j, i)
                c = rep[f"{arc}c"]
                if traits[autre][0] == "L":                                    # (p - c) . direction du trait = 0
                    e, f = rep[f"{autre}s"], rep[f"{autre}e"]
                    d = (pos[f][0] - pos[e][0], pos[f][1] - pos[e][1])
                    g = (pos[p][0] - pos[c][0], pos[p][1] - pos[c][1])
                    eq = ligne([(U(p), d[0]), (W(p), d[1]), (U(c), -d[0]), (W(c), -d[1]), (U(f), g[0]), (U(e), -g[0]), (W(f), g[1]), (W(e), -g[1])])
                else:                                                          # deux arcs : centres et point alignés
                    k = rep[f"{autre}c"]
                    x1, y1, x2, y2 = pos[p][0] - pos[c][0], pos[p][1] - pos[c][1], pos[p][0] - pos[k][0], pos[p][1] - pos[k][1]
                    eq = ligne([(U(p), y2 - y1), (W(p), x1 - x2), (U(c), -y2), (W(c), x2), (U(k), y1), (W(k), -x1)])
                if ajoute([eq]):
                    relations.append(("T", (str(i), str(j))))
    # 3. centres sur l'origine ; centres et sommets alignés avec elle
    vus = set()
    for r in [q for q in rep if q.endswith("c")] + [q for q in rep if q.endswith("s")]:
        p = rep[r]
        if p in vus:
            continue
        vus.add(p)
        zu, zv = abs(pos[p][0]) < 1e-8, abs(pos[p][1]) < 1e-8
        if zu and zv and ajoute([ligne([(U(p), 1)]), ligne([(W(p), 1)])]):
            relations.append(("O", (r,)))
            continue
        if zu and ajoute([ligne([(U(p), 1)])]):
            relations.append(("VO", (r,)))
        if zv and ajoute([ligne([(W(p), 1)])]):
            relations.append(("HO", (r,)))
    # 4. rayons égaux, puis cotes demandées
    for k, i in enumerate(ronds):
        for j in ronds[:k]:
            if abs(rayon(traits[i]) - rayon(traits[j])) < 1e-9 and ajoute([ligne([(rang_r[i], 1), (rang_r[j], -1)])]):
                relations.append(("E", (str(j), str(i))))
                break

    def cote(nom, genre, a, b, valeur, expr=None):
        expr = expr or (f'"{nom_de(valeur)}"' if nom_de(valeur) else None)
        if genre == "D" and traits[int(a[:-1])][0] == "A":                     # un arc se cote par son rayon
            nom, genre, valeur, expr = "Rayon" if nom == "Diametre" else nom, "R", valeur / 2, expr and expr + " / 2"
        if genre in "DR":
            ok = ajoute([ligne([(rang_r[int(a[:-1])], 1)])])
        else:
            f, p, q = (U if genre == "U" else W), rep[a], rep[b] if b != "O" else None
            ok = ajoute([ligne([(f(p), 1)] + ([(f(q), -1)] if q is not None else []))])
        if ok:
            cotes.append((nommer(nom), genre, a, b, float(valeur), expr))
        return ok
    for c in contours:
        for nom, genre, reps, val in c.cotes:
            reps = [f"{int(q[:-1]) + c.debut}{q[-1]}" for q in reps]
            cote(nom, genre, reps[0], reps[1] if len(reps) > 1 else "", val)
    for i in ronds:
        cote("Diametre" if traits[i][0] == "C" else "Rayon", "D" if traits[i][0] == "C" else "R", f"{i}c", "", rayon(traits[i]) * (2 if traits[i][0] == "C" else 1))
    # 5. alignements entre centres, puis entre sommets
    reps = {}
    for r in sorted(rep, key=lambda q: (not q.endswith("c"), int(q[:-1]), q)):
        reps.setdefault(rep[r], r)
    for centres in (True, False):
        liste = [p for p in reps if reps[p].endswith("c") == centres]
        for k, p in enumerate(liste):
            for g, f, c in (("VP", U, 0), ("HP", W, 1)):
                for q in liste[:k]:
                    if abs(pos[p][c] - pos[q][c]) < 1e-8 and ajoute([ligne([(f(p), 1), (f(q), -1)])]):
                        relations.append((g, (reps[q], reps[p])))
                        break
    # 6. positions : une largeur entre deux points symétriques (et sa moitié jusqu'à l'origine), sinon une distance à l'origine
    for g, f, c in (("U", U, 0), ("V", W, 1)):
        for p in reps:
            x = pos[p][c]
            if abs(x) < 1e-8:
                continue
            sym = next((q for q in reps if abs(pos[q][c] + x) < 1e-8), None)
            deja = next((k for k in cotes if k[1] == g and k[3] != "O" and {round(pos[rep[k[2]]][c], 7), round(pos[rep[k[3]]][c], 7)} == {round(x, 7), round(-x, 7)}), None)
            nom = lettres[0 if g == "U" else 1]
            if sym is not None and not deja:
                if cote(f"{nom}{len(cotes) + 1}", g, reps[p], reps[sym], 2 * abs(x)):
                    deja = cotes[-1]
            cote(f"Demi_{deja[0]}" if deja else f"{nom}{len(cotes) + 1}", g, reps[p], "O", abs(x), f'"{{{deja[0]}}}" / 2' if deja else None)
    return relations, cotes, n - len(J)


# ---------------------------------------------------------------------------
# FONCTIONS

class Fonction:
    def __init__(self, genre, nom, **k):
        self.genre, self.nom = genre, nom
        self.__dict__.update(k)


def _fil(contour, axe, h):
    def P(p):
        q = [0.0, 0.0, 0.0]
        q[PLANS[axe][0]], q[PLANS[axe][1]], q[RANG[axe]] = p[0], p[1], h
        return Vector(*q)
    aretes = []
    for t in contour.traits:
        if t[0] == "L":
            aretes.append(cq.Edge.makeLine(P(t[1]), P(t[2])))
        elif t[0] == "A":
            a = math.atan2(t[1][1] - t[3][1], t[1][0] - t[3][0])
            b = math.atan2(t[2][1] - t[3][1], t[2][0] - t[3][0])
            d = (b - a) % (2 * math.pi) if t[4] > 0 else -((a - b) % (2 * math.pi))
            r, m = rayon(t), a + d / 2
            aretes.append(cq.Edge.makeThreePointArc(P(t[1]), P((t[3][0] + r * math.cos(m), t[3][1] + r * math.sin(m))), P(t[2])))
        else:
            n = [0, 0, 0]
            n[RANG[axe]] = 1
            return cq.Wire.assembleEdges([cq.Edge.makeCircle(t[2] / 2, P(t[1]), Vector(*n))])
    return cq.Wire.assembleEdges(aretes)


def _dedans(a, b):
    """Le contour a est-il dans le contour b ? (boîtes englobantes : les contours d'une esquisse ne se croisent pas)"""
    def bornes(c):
        pts = []
        for t in c.traits:
            if t[0] == "C":
                pts += [(t[1][0] + s * t[2] / 2, t[1][1] + s * t[2] / 2) for s in (-1, 1)]
            else:
                pts += [t[1], t[2]]
                if t[0] == "A":
                    a0 = math.atan2(t[1][1] - t[3][1], t[1][0] - t[3][0])
                    d = math.atan2(t[2][1] - t[3][1], t[2][0] - t[3][0]) - a0
                    d = d % (2 * math.pi) if t[4] > 0 else -((-d) % (2 * math.pi))
                    pts += [(t[3][0] + rayon(t) * math.cos(a0 + d * k / 24), t[3][1] + rayon(t) * math.sin(a0 + d * k / 24)) for k in range(1, 24)]
        x, y = zip(*pts)
        return min(x), max(x), min(y), max(y)
    p, q = bornes(a), bornes(b)
    return p[0] >= q[0] and p[1] <= q[1] and p[2] >= q[2] and p[3] <= q[3] and p != q


def prisme(axe, a, b, contours, evase=0.0):
    """Extrusion de a à b ; evase : angle (degrés) dont elle s'élargit en allant de b vers a."""
    v = [0, 0, 0]
    if evase:
        (c,), v[RANG[axe]] = contours, a - b
        return [cq.Solid.extrudeLinear(_fil(c, axe, b), [], Vector(*v), -evase)]
    v[RANG[axe]] = b - a
    dehors = [c for c in contours if not any(_dedans(c, d) for d in contours if d is not c)]
    sol = []
    for c in dehors:
        trous = [_fil(d, axe, a) for d in contours if d is not c and _dedans(d, c)]
        sol.append(cq.Solid.extrudeLinear(_fil(c, axe, a), trous, Vector(*v)))
    return sol


def echange(c):
    """Le même contour, ses deux coordonnées échangées."""
    w = lambda p: (p[1], p[0])
    return Contour([("L", w(t[1]), w(t[2])) if t[0] == "L" else ("C", w(t[1]), t[2]) if t[0] == "C" else ("A", w(t[1]), w(t[2]), w(t[3]), -t[4]) for t in c.traits],
                   [(n, {"U": "V", "V": "U"}.get(g, g), r, v) for n, g, r, v in c.cotes])


def tourne(axe, points):
    """Solide de révolution autour d'un axe : points (position le long de l'axe, rayon), ou un contour avec des arcs dans ces coordonnées."""
    if isinstance(points, Contour):
        plan = {"X": "Z", "Z": "Y"}[axe]                                        # esquisse dans le plan (x, y) ou (x, z), comme dans la macro
        d = [0, 0, 0]
        d[RANG[axe]] = 1
        return [cq.Solid.revolve(_fil(points if axe == "X" else echange(points), plan, 0.0), [], 360.0, Vector(0, 0, 0), Vector(*d))]
    c = polygone(points)
    autre = {"X": "Y", "Y": "X", "Z": "X"}[axe]                                 # direction du rayon dans l'esquisse
    def P(p):
        q = [0.0, 0.0, 0.0]
        q[RANG[axe]], q[RANG[autre]] = p
        return Vector(*q)
    w = cq.Wire.makePolygon([P(t[1]) for t in c.traits], close=True)
    d = [0, 0, 0]
    d[RANG[axe]] = 1
    return [cq.Solid.revolve(w, [], 360.0, Vector(0, 0, 0), Vector(*d))]


class Piece:
    def __init__(self, nom, titre, original, vers=None):
        self.nom, self.titre, self.original, self.vers = nom, titre, original, vers or cq.Location()
        self.fonctions = []

    def _ajoute(self, f):
        # lettres, chiffres et espaces seulement : une apostrophe dans un nom coupe les équations de SolidWorks
        assert re.fullmatch(r"[A-Za-z0-9 _]{1,44}", f.nom) and f.nom not in [g.nom for g in self.fonctions], f.nom
        self.fonctions.append(f)
        return f

    def plus(self, nom, axe, a, b, *contours, ep=None, evase=0.0):
        return self._ajoute(Fonction("extrusion", nom, signe=1, axe=axe, a=float(a), b=float(b), contours=contours, ep=ep, evase=evase))

    def moins(self, nom, axe, a, b, *contours, ep=None, evase=0.0):
        return self._ajoute(Fonction("extrusion", nom, signe=-1, axe=axe, a=float(a), b=float(b), contours=contours, ep=ep, evase=evase))

    def tour_plus(self, nom, axe, *profils):
        return self._ajoute(Fonction("revolution", nom, signe=1, axe=axe, profils=profils))

    def tour_moins(self, nom, axe, *profils):
        return self._ajoute(Fonction("revolution", nom, signe=-1, axe=axe, profils=profils))

    def filet(self, nom, signe, depart, hauteur, pas, r, profil, forme):
        """Filet à droite autour de X : hélice de rayon r qui part du plan x = depart, du côté -z ; profil (x, distance à l'axe) dans le plan (x, z)."""
        return self._ajoute(Fonction("filet", nom, signe=signe, axe="X", depart=depart, hauteur=hauteur, pas=pas, r=r, profil=profil, forme=forme))

    def creux_lisse(self, nom, axe, sections, forme):
        """sections : [(cote le long de l'axe, points)], forme : le même creux, en volume."""
        return self._ajoute(Fonction("lisse", nom, signe=-1, axe=axe, sections=sections, forme=forme))

    def repeter(self, nom, axe, noms, n, angle):
        return self._ajoute(Fonction("repetition", nom, axe=axe, noms=noms, n=n, angle=angle))

    # --- reconstruction ici
    def outils(self, f):
        if f.genre == "extrusion":
            return [(f.signe, prisme(f.axe, f.a, f.b, f.contours, f.evase))]
        if f.genre == "revolution":
            return [(f.signe, [s for p in f.profils for s in tourne(f.axe, p)])]
        if f.genre in ("filet", "lisse"):
            return [(f.signe, f.forme())]
        d = [0, 0, 0]
        d[RANG[f.axe]] = 1
        sources = [o for g in self.fonctions if g.nom in f.noms for o in self.outils(g)]
        return [(sg, [s.rotate(Vector(0, 0, 0), Vector(*d), f.angle * k) for k in range(1, f.n) for s in sol]) for sg, sol in sources]

    def construire(self, etape=None):
        """Rejoue les fonctions ; etape(fonction, forme) est appelée après chacune."""
        s = None
        for f in self.fonctions:
            for sg, sol in self.outils(f):
                if s is None:
                    s, sol = sol[0], sol[1:]
                if sol:
                    s = (s.fuse(*sol) if sg > 0 else s.cut(*sol)).clean()
            if etape:
                etape(f, s)
        return s


def miroir_x(p, nom, titre, original):
    """La pièce symétrique par rapport au plan (y, z)."""
    q = Piece(nom, titre, original, p.vers)

    def contour(c, axe):
        if axe == "X":
            return c
        m = Contour([("L", (-t[1][0], t[1][1]), (-t[2][0], t[2][1])) if t[0] == "L" else ("C", (-t[1][0], t[1][1]), t[2]) if t[0] == "C" else
                     ("A", (-t[1][0], t[1][1]), (-t[2][0], t[2][1]), (-t[3][0], t[3][1]), -t[4]) for t in c.traits], c.cotes)
        return m
    for f in p.fonctions:
        assert f.genre == "extrusion"
        a, b = (-f.b, -f.a) if f.axe == "X" else (f.a, f.b)
        q._ajoute(Fonction("extrusion", f.nom, signe=f.signe, axe=f.axe, a=a, b=b, contours=[contour(c, f.axe) for c in f.contours], ep=f.ep, evase=f.evase))
    return q
