#!/usr/bin/env python3
"""
Cas terrestre : qu'est-ce qui casse si un moteur force, si le panneau est bloqué, ou si on pousse la tête ?

Calcul par éléments finis (maillage gmsh, solveur CalculiX) sur la CAO de generate_fourche.py :
  - dents     : une dent de la couronne ou du secteur, et le partage de l'effort entre les dents en prise, avec les défauts d'impression ;
  - pieces    : vis sans fin (avec sa tige de métal, libre dans son trou, et sans elle), berceau, palier, secteur, moyeu et couronne quand un moteur force à fond ;
  - structure : bras, éclisse, potence, moyeu, paliers et berceau, collés là où ils sont boulonnés : vent de 20 m/s, poussée de 5 kg ;
  - boite     : la boîte de l'électronique et ses deux consoles, tenues par leurs crochets et leurs boulons : son poids, puis 5 kg poussés en haut, 10 kg posés dessus.
Efforts : un moteur courant bloqué (2,4 N·m à la roue), et le plus fort imaginable (5,7 N·m : voir verification_moteurs.py).
Matière : PETG imprimé, 1900 MPa. Les vis sans fin, les roues, les ferrures, les paliers, le moyeu, la potence et l'éclisse sont pleins (README, § 2). Les autres pièces, berceaux compris,
remplies à 40 %, ont une paroi pleine (4 périmètres, 5 et 4 couches) et un cœur cinq fois plus souple ; la contrainte donnée est celle du plastique
lui-même. Limites : 45 MPa en traction, 16 en travers des couches.

Tout est calculé, rien n'a été mesuré sur une pièce imprimée.
Besoins en plus : pip install gmsh ; CalculiX (« ccx », paquet calculix-ccx).
Écrit « Cas Terrestre (démonstration)/Partie Matière/Calculs/ » : casse.csv et casse.png.      Utilisation : python scripts/verification_casse.py   (environ 7 minutes)
"""
import csv
import math
import multiprocessing
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import cadquery as cq
import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_boite as BO
import generate_fourche as F
import generate_tracker as G
import verification_moteurs as VM
from generate_tracker import box_span, rot, trans

E_PLEIN, E_COEUR, POISSON = 1900.0, 380.0, 0.38               # MPa : matière pleine ; cœur en gyroïde à 40 % (un cinquième)
E_ACIER = 200000.0                                             # MPa : tige au cœur de la vis sans fin
MASSE_VOL = 1.27e-9                                            # t/mm³ : PETG plein ; le cœur en pèse 40 %
PEAU, PEAU_DESSUS = 1.8, 0.9                                   # mm : 4 périmètres de 0,45 ; couches pleines dessus et dessous
LIMITE, LIMITE_COUCHES = 45.0, 16.0                            # MPa : traction dans les couches, et en travers
COUPLE = {"courant": VM.CALE_COURANT / 1000 * F.ZR * float(VM.rendement(VM.FROTTEMENT[1])), "fort": VM.CALE_FORT / 1000 * F.ZR * float(VM.rendement(VM.FROTTEMENT[0]))}
MAILLE = 2.0                                                   # mm, taille des éléments d'une pièce seule
TMP = os.path.join(tempfile.gettempdir(), "verification_casse")


F.CONE, F.FOND_ROND = 0.0, 1.1                 # deux détails qui ne portent rien : sinon la coupe du calcul tombe pile sur le fond d'un trou, et le mailleur refuse

# ---------------------------------------------------------------------------
# CALCUL PAR ÉLÉMENTS FINIS

def modules(X, q, couches):
    """Module de chaque élément d'une pièce remplie à 40 % : mélange de la paroi et du cœur, selon la part de l'élément qui est dans la paroi.
    couches : axe (0, 1, 2) dans lequel les couches sont empilées."""
    faces = np.concatenate([q[:, [1, 2, 3]], q[:, [0, 2, 3]], q[:, [0, 1, 3]], q[:, [0, 1, 2]]])
    _u, premier, nombre = np.unique(np.sort(faces, axis=1), axis=0, return_index=True, return_counts=True)
    a, b, c = (X[faces[premier[nombre == 1]][:, i]] for i in range(3))                 # facettes de la peau
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n, axis=1)[:, None]
    k = int(np.ceil(np.sqrt(np.median(np.linalg.norm(np.cross(b - a, c - a), axis=1))) / 0.8))
    w = np.array([(i, j, k - i - j) for i in range(k + 1) for j in range(k + 1 - i)]) / k
    semis = np.concatenate([u * a + v * b + t * c for u, v, t in w])
    numero = np.tile(np.arange(len(a)), len(w))
    w = np.array([(i, j, l, 4 - i - j - l) for i in range(5) for j in range(5 - i) for l in range(5 - i - j)]) * 0.8 / 4 + 0.05
    points = np.concatenate([sum(u[i] * X[q[:, i]] for i in range(4)) for u in w])      # 35 points par élément
    f = numero[cKDTree(semis).query(points)[1]]
    profondeur = np.abs(np.einsum("ij,ij->i", points - a[f], n[f]))
    part = (profondeur < np.where(np.abs(n[f][:, couches]) > 0.7, PEAU_DESSUS, PEAU)).reshape(len(w), -1).mean(0)
    return np.round(E_COEUR + np.round(part * 20) / 20 * (E_PLEIN - E_COEUR), 1)


def calculer(nom, corps, maille, appuis, cas, zone=None, pesanteur=None):
    """corps : [(forme, None si elle est pleine, l'axe d'empilement des couches si elle est remplie à 40 %, ou « acier »)] ; appuis(x, y, z) : [(noeuds, (bloqué x, y, z))] ; cas : {nom : efforts(x, y, z) -> [(noeuds, (N, N, N))]} ;
    zone : (taille fine, x0, x1, y0, y1, z0, z1) ; pesanteur : {cas : mm/s²}, si les pièces pèsent (vers -z). Renvoie (positions, numéros des noeuds de chaque corps, noeuds tenus ou chargés, {cas : (U, S)}),
    S : contrainte du plastique, tirée de la déformation avec le module de la matière pleine."""
    import gmsh
    fic = os.path.join(TMP, nom)
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    volumes, module = [], []
    for i, (forme, couches) in enumerate(corps):
        cq.Workplane().add(forme).val().exportBrep(f"{fic}_{i}.brep")
        v = gmsh.model.occ.importShapes(f"{fic}_{i}.brep")
        volumes += v
        module += [(i, couches)] * len(v)
    gmsh.model.occ.synchronize()
    par = {t: m for (_d, t), m in zip(volumes, module)}
    if len(volumes) > 1:                                            # pièces boulonnées : maillage commun aux surfaces de contact
        _o, corr = gmsh.model.occ.fragment(volumes, [])
        gmsh.model.occ.synchronize()
        par = {t: m for m, l in zip(module, corr) for _d, t in l}
    opt = {"Mesh.MeshSizeMax": maille, "Mesh.MeshSizeMin": maille / 3, "Mesh.MeshSizeFromCurvature": 0, "Mesh.ElementOrder": 2, "Mesh.SecondOrderLinear": 1,
           "Mesh.Algorithm3D": 1 if len(volumes) == 1 else 10, "Mesh.Optimize": 1, "Mesh.OptimizeNetgen": 1, "General.NumThreads": 2}
    if zone:
        b = gmsh.model.mesh.field.add("Box")
        for k, v in zip(("VIn", "XMin", "XMax", "YMin", "YMax", "ZMin", "ZMax", "VOut", "Thickness"), tuple(zone) + (maille, 3.0)):
            gmsh.model.mesh.field.setNumber(b, k, v)
        gmsh.model.mesh.field.setAsBackgroundMesh(b)
        opt.update({"Mesh.MeshSizeExtendFromBoundary": 0, "Mesh.MeshSizeFromPoints": 0, "Mesh.MeshSizeMin": zone[0]})
    for k, v in opt.items():
        gmsh.option.setNumber(k, v)
    gmsh.model.mesh.generate(3)
    tags, xyz, _ = gmsh.model.mesh.getNodes()
    X = np.zeros((int(tags.max()) + 1, 3))
    X[tags.astype(int)] = xyz.reshape(-1, 3)
    elements = {}
    for t, m in par.items():
        for genre, _g, n in zip(*gmsh.model.mesh.getElements(3, t)):
            assert genre == 11, "tétraèdres à 10 noeuds attendus"
            elements.setdefault(m, []).append(n.reshape(-1, 10).astype(int)[:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]])
    gmsh.finalize()
    for m in elements:
        q = np.concatenate(elements[m])
        v = np.einsum("ij,ij->i", np.cross(X[q[:, 1]] - X[q[:, 0]], X[q[:, 2]] - X[q[:, 0]]), X[q[:, 3]] - X[q[:, 0]]) / 6
        elements[m] = q[v > 2e-7]                                   # écarte les rares éléments plats
    decoupes, elements = elements, {}
    for (i, couches), q in decoupes.items():
        e = np.full(len(q), E_PLEIN if couches is None else E_ACIER) if couches in (None, "acier") else modules(X, q, couches)
        for v in np.unique(e):
            elements[i, float(v)] = q[e == v]
    util = np.unique(np.concatenate([q.ravel() for q in elements.values()]))
    x, y, z = X[util].T
    touches = set()
    with open(fic + ".inp", "w") as h:
        h.write("*NODE,NSET=NALL\n" + "".join(f"{n},{X[n, 0]:.6f},{X[n, 1]:.6f},{X[n, 2]:.6f}\n" for n in util))
        k = 0
        for (i, e), q in elements.items():
            c = f"{i}_{e:.0f}"
            h.write(f"*ELEMENT,TYPE=C3D10,ELSET=E{c}\n" + "".join(f"{k + j + 1}," + ",".join(map(str, l)) + "\n" for j, l in enumerate(q)))
            h.write(f"*MATERIAL,NAME=M{c}\n*ELASTIC\n{e},{POISSON}\n*DENSITY\n{MASSE_VOL * (0.4 + 0.6 * (e - E_COEUR) / (E_PLEIN - E_COEUR)):.4e}\n*SOLID SECTION,ELSET=E{c},MATERIAL=M{c}\n")
            k += len(q)
        h.write("*BOUNDARY\n")
        for masque, bloque in appuis(x, y, z):
            assert masque.any(), f"{nom} : appui introuvable"
            touches |= set(map(int, util[masque]))
            for i in range(3):
                if bloque[i]:
                    h.write("".join(f"{n},{i + 1},{i + 1}\n" for n in util[masque]))
        for k, efforts in cas.items():
            h.write("*STEP\n*STATIC\n*DLOAD,OP=NEW\n" + "".join(f"E{i}_{e:.0f},GRAV,{pesanteur[k]},0.,0.,-1.\n" for i, e in elements if pesanteur) + "*CLOAD,OP=NEW\n")
            cumul = {}
            for masque, force in efforts(x, y, z):
                assert masque.sum() > 3, f"{nom} : effort introuvable"
                for n in util[masque]:
                    cumul[int(n)] = cumul.get(int(n), 0) + np.array(force, float) / masque.sum()
            touches |= set(cumul)
            h.write("".join(f"{n},{i + 1},{f[i]:.6e}\n" for n, f in cumul.items() for i in range(3) if f[i]) + "*NODE FILE\nU\n*EL FILE\nE\n*END STEP\n")
    o = subprocess.run(["ccx", "-i", fic], cwd=TMP, capture_output=True, text=True, env=dict(os.environ, OMP_NUM_THREADS="2"))
    assert "*ERROR" not in o.stdout, o.stdout[-1500:]
    blocs, cours = [], None
    for l in open(fic + ".frd"):
        if l.startswith(" -4"):
            cours = (l.split()[1], {})
            blocs.append(cours)
        elif l.startswith(" -3"):
            cours = None
        elif l.startswith(" -1") and cours is not None:
            cours[1][int(l[3:13])] = np.array([float(l[13 + 12 * i:25 + 12 * i]) for i in range((len(l.rstrip("\n")) - 13) // 12)])
    U, S = ([b[1] for b in blocs if b[0] == t] for t in ("DISP", "TOSTRAIN"))
    mu, lame = E_PLEIN / (2 + 2 * POISSON), E_PLEIN * POISSON / ((1 + POISSON) * (1 - 2 * POISSON))
    S = [{n: 2 * mu * e[:6] + np.array([1, 1, 1, 0, 0, 0]) * lame * e[:3].sum() for n, e in s.items()} for s in S]
    noeuds = {}
    for (i, _e), q in elements.items():
        noeuds.setdefault(i, set()).update(map(int, q[:, :4].ravel()))
    return X, noeuds, touches, dict(zip(cas, zip(U, S)))


def traction(s):
    """Plus grande contrainte principale (MPa)."""
    return float(np.linalg.eigvalsh([[s[0], s[3], s[5]], [s[3], s[1], s[4]], [s[5], s[4], s[2]]])[-1])


def von_mises(s):
    return math.sqrt(0.5 * ((s[0] - s[1]) ** 2 + (s[1] - s[2]) ** 2 + (s[2] - s[0]) ** 2) + 3 * (s[3] ** 2 + s[4] ** 2 + s[5] ** 2))


def maximum(valeurs):
    """Maximum, en écartant le millième le plus haut (pointes du maillage)."""
    v = sorted(valeurs, reverse=True)
    return v[max(3, len(v) // 1000)]


# ---------------------------------------------------------------------------
# 1. LES DENTS

def forme_dents():
    """Cinq pas de la roue, avec les trois creux qui bordent deux dents."""
    pa, e = 2 * math.pi / F.ZR, F.E_SECT / 2
    part = [(0, 0)] + [(80 * math.cos(q * pa), 80 * math.sin(q * pa)) for q in (-2, 3)]
    b = G.ring_z(2 * F.RT, 2 * (F.RP - 8), F.E_SECT, -e).intersect(cq.Workplane("XY").polyline(part).close().extrude(F.E_SECT).translate((0, 0, -e)))
    return F.tailler(b, -1, 2).val()


def une_dent(ou):
    """(raideur en N/mm, traction maximale en MPa pour 1 N). La vis ne touche une dent hélicoïdale que sur 2 mm de large ; ou : « milieu » (roue en
    face de la vis) ou « cote » (roue décalée de 2 mm)."""
    pa, al = 2 * math.pi / F.ZR, F.ALPHA
    milieu = {"milieu": 0.0, "cote": 2.0}[ou]
    grille, _g, flanc = F.bords_creux(0.0, 40)

    def contact(x, y, z):
        r, a = np.hypot(x, y), np.arctan2(y, x)
        bord = np.interp(r, grille, flanc) + F.VRILLE * z - pa / 2
        return (np.abs(z - milieu) < 1.02) & (r < F.RT + 1e-3) & (r > F.C - F.RC_V) & (np.abs(a - bord) * r < 0.02)
    d = np.array([-math.sin(al), math.cos(al), 0.0])
    fixe = lambda x, y, z: [((np.hypot(x, y) < F.RP - 7.95) | (np.arctan2(y, x) < -2 * pa + 1e-6) | (np.arctan2(y, x) > 3 * pa - 1e-6), (1, 1, 1))]
    X, _n, touches, r = calculer(f"dent_{ou}", [(forme_dents(), None)], 1.1, fixe, {"1 N": lambda x, y, z: [(contact(x, y, z), d)]},
                                 (0.19, F.FOND - 0.3, F.RT + 1, -F.PAS / 2 - 0.6, F.PAS / 2 + 0.6, -5.1, 5.1))
    U, S = r["1 N"]
    rho, ang = np.hypot(X[:, 0], X[:, 1]), np.arctan2(X[:, 1], X[:, 0]) - F.VRILLE * X[:, 2]
    ici = [n for n in S if n not in touches and abs(ang[n]) < 0.55 * pa and rho[n] > F.FOND - 0.25]
    v = sorted((traction(S[n]) for n in ici), reverse=True)
    charge = contact(*X.T)
    return 1 / float(np.mean([U[n][:3] @ d for n in U if charge[n]])), v[max(2, len(v) // 400)]


def partage(raideur, effort, defaut=0.05, tirages=400):
    """Effort (N) sur la dent la plus chargée : (cas courant, pire cas sur 100), avec des défauts de pas imprimés tirés entre ±defaut mm."""
    h, plus = np.random.default_rng(3), []
    for ecarts in VM.jeu_denture(detail=True, phases=20)[2]:
        for _ in range(tirages):
            q = np.sort(ecarts + h.uniform(-defaut, defaut, len(ecarts)))
            q -= q[0]
            i = np.arange(1, len(q) + 1)
            d = (effort / raideur + np.cumsum(q)) / i                        # enfoncement si les i premières dents portent
            suivante = np.append(q[1:], np.inf)
            plus.append(raideur * d[int(np.argmax(d <= suivante))])
    return float(np.median(plus)), float(np.percentile(plus, 99))


# ---------------------------------------------------------------------------
# 2. LES PIÈCES QUE TRAVERSE L'EFFORT D'UN MOTEUR BLOQUÉ (calcul fait pour le moteur le plus fort)

T = COUPLE["fort"]                                             # N·m
FT, FR = T / F.RP * 1000, T / F.RP * 1000 * math.tan(F.ALPHA)        # N : poussée de la vis sur la denture, et effort qui l'écarte


def secteur(el):
    """Le secteur, avec ses vraies dents seulement devant la vis, à l'élévation el ; ailleurs, la jante s'arrête au fond des creux (prudent, et calcul plus léger)."""
    vrai, pa = F.tailler, 360.0 / F.ZR

    def tailler(roue, k0, k1, z=0.0):
        k = round(-el / pa)
        w = [(200 * math.cos(math.radians(a)), 200 * math.sin(math.radians(a))) for a in ((k - 4) * pa, (k + 4) * pa)]
        devant = cq.Workplane("XY").polyline([(0, 0)] + w).close().extrude(40).translate((0, 0, -20))
        lisse = roue.intersect(G.cyl_z(2 * F.FOND, 40, z=-20))
        return vrai(roue.intersect(devant), k - 4, k + 4, z).union(lisse.cut(devant))
    F.tailler = tailler
    try:
        return F.p_ferrure_secteur().val()
    finally:
        F.tailler = vrai


def vis_sans_fin(avec_tige):
    """La vis sans fin, moteur le plus fort bloqué : (traction maximale, traction en travers des couches, en MPa ; de combien elle plie, en mm), puis la traction maximale avec un
    moteur courant. Couches empilées selon x. Ses deux bouts pivotent librement dans leurs roulements (prudent : un roulement la guide un peu), et sa poussée s'étale sur son
    épaulement. La tige est libre dans son trou : elle ne porte qu'une fois le jeu rattrapé, en touchant le trou au milieu et à ses deux bouts. Calcul fait avec la moins bonne des
    tiges, une M4 filetée ; une barre lisse en aluminium, moins raide mais mieux ajustée, donne 10,2 MPa dans la vis et 86 MPa dans la tige, une en acier 9,6 et 98.
    Le jeu compte plus que la matière : une barre en acier de 3,8 mm donne 12,9 MPa, une de 3,7 16 ; et avec un trou de 4,4 au lieu de 4,2, une de 4 mm monte à 12,7."""
    h, c, jeu, utile = np.hypot, F.COEUR, F.COEUR["trou"] - 3.9, 3.35          # la moins raide des tiges de 4 mm, et la plus fine : une tige filetée M4 (Ø3,9, 3,35 mm de métal utile)
    bout, milieu = F.U0 + F.R6800["B"], F.U0 + F.R6800["B"] / 2                # sans le filet du bout, qui ne porte que la molette ; les appuis sont au milieu des deux portées
    a, b, tour = c["fond"] + 2.0, bout - 2.0, FT * F.PAS / (2 * math.pi * F.RP_V) * 2.2          # bouts de la tige ; effort qui fait tourner la vis, frottement compris
    ecart = np.array([0, -FR, tour]) / h(FR, tour)                             # direction dans laquelle la vis plie
    entiere = cq.Shape.importBrep(os.path.join(TMP, "Vis_Sans_Fin.brep")).intersect(box_span(-60, bout, -20, 20, -20, 20).val())
    forme = [entiere.intersect(box_span(u, v, -20, 20, -20, 20).val()) for u, v in ((-60, -milieu), (-milieu, milieu), (milieu, 60))]

    def appuis(x, y, z):
        rond = lambda x0: (np.abs(h(y, z) - F.D_PORTEE / 2) < 0.03) & (np.abs(x - x0) < 0.01)
        un, k = np.zeros(len(x), bool), np.nonzero(rond(milieu))[0]
        un[k[np.argmin(np.abs(y[k]))]] = True                                  # un seul noeud tenu selon x : la poussée est déjà équilibrée
        return [(rond(milieu), (0, 1, 1)), (rond(-milieu), (0, 1, 1)), (un, (1, 0, 0))]

    def libre(x, y, z):                                                        # le flanc du filet tourné vers -x, en face de la roue : trois dents en prise
        r, t = h(y, z), np.arctan2(z, y)
        bord = F.PAS * (t / (2 * math.pi) - 0.25) - (F.PAS / 4 - math.tan(F.ALPHA) * (r - F.RP_V))          # le filet passe en x = -PAS / 4, en face de la roue
        flanc = lambda n: (r > 3.7) & (r < 5.0) & (np.abs(t) < 0.35) & (np.abs(x - n * F.PAS - bord) < 0.05)
        return [(flanc(n), (FT / 3, -FR / 3, tour / 3)) for n in (-1, 0, 1)] + [((np.abs(x - F.U0) < 0.02) & (r > F.D_PORTEE / 2 + 0.02), (-FT, 0, 0))]

    def tige(x, y, z):                                                         # la tige repousse la vis avec 100 N
        trou, u = np.abs(h(y, z) - c["trou"] / 2) < 0.03, -(y * ecart[1] + z * ecart[2])
        return [(trou & (np.abs(x) < 4) & (u > 1.2), -100 * ecart), (trou & (np.abs(x - a) < 3) & (u < -1.2), 100 * b / (b - a) * ecart), (trou & (np.abs(x - b) < 3) & (u < -1.2), -100 * a / (b - a) * ecart)]

    X, noeuds, touches, r = calculer("vis_" + ("avec" if avec_tige else "sans"), [(f, None) for f in forme], 0.9, appuis, {"libre": libre, "tige": tige})
    libres = [n for n in r["libre"][1] if any(n in noeuds[i] for i in range(3)) and n not in touches]
    S = {k: np.array([r[k][1][n] for n in libres]) for k in r}

    def axe(k, x0):                                                            # déplacement moyen de l'axe de la vis en x0
        U = r[k][0]
        return np.mean([np.asarray(U[n])[:3] for n in (U if isinstance(U, dict) else range(len(U))) if abs(X[n][0] - x0) < 1.0 and h(X[n][1], X[n][2]) < F.RF_V], axis=0)
    fleche = lambda k: (axe(k, 0) - axe(k, a) * b / (b - a) + axe(k, b) * a / (b - a)) @ ecart          # entre le milieu et les bouts de la tige
    plie_tige = 100 * (a * b) ** 2 / (3 * E_ACIER * math.pi / 64 * utile ** 4 * (b - a))

    def cas(k):                                                                # k : part de l'effort du moteur le plus fort
        p = max(0.0, (k * fleche("libre") - jeu) / (plie_tige - fleche("tige"))) if avec_tige else 0.0
        s, u = k * S["libre"] + p * S["tige"], k * axe("libre", 0) + p * axe("tige", 0)
        return maximum(traction(q) for q in s), maximum(s[:, 0].tolist()), float(h(*u[1:]))
    return *cas(1.0), cas(COUPLE["courant"] / T)[0]


def piece(cas):
    """(traction maximale, traction en travers des couches) en MPa ; pour une vis sans fin, voir vis_sans_fin()."""
    if cas.startswith("vis sans fin"):
        return vis_sans_fin("sans sa" not in cas)
    h = np.hypot
    P = lambda n: cq.Shape.importBrep(os.path.join(TMP, n + ".brep"))
    if cas in ("secteur", "secteur contre la butée"):
        contre = cas != "secteur"
        el, couches = F.EL_BUTEES[1] if contre else 45.0, 0
        forme, a = secteur(el).moved(rot((1, 0, 0), el - 90.0)), math.radians(90.0 - el)
        vis = [(-F.AX[0] + y, -F.AX[1] + z) for y, z in F.VIS_FERR[1]]
        vis = [(y * math.cos(a) + z * math.sin(a), z * math.cos(a) - y * math.sin(a)) for y, z in vis]

        def appuis(x, y, z):
            axe = (h(y, z) < 4.2) & (x > F.HW + 6)
            cadre = np.any([(h(y - vy, z - vz) < 3.3) & (x < F.HW + 7.1) for vy, vz in vis], axis=0)
            return [(axe, (0, 1, 1)), ((h(y, z) < 19) & (x < F.HW + 0.05), (1, 0, 0)) if contre else (cadre, (1, 1, 1))]

        def efforts(x, y, z):
            q = [((np.abs(x - F.XS) < 3.2) & (z < -(F.RP - 0.35)) & (np.abs(y) < 1.6), (0, FT, FR))]
            if contre:
                q.append(((np.abs(y - F.L_DOIGT) < 0.03) & (z > 20.4) & (z < 29.6) & (x > F.XS - F.E_SECT / 2 + 0.9), (0, T * 1000 / F.R_DOIGT, 0)))
            return q
    elif cas == "palier et son doigt de butée":
        forme, couches, f = P("Palier_Axe").moved(trans(0, 0, -F.ZT)), 0, T * 1000 / F.R_DOIGT

        def appuis(x, y, z):
            vis = np.any([(h(y - vy, z - vz) < 7.5) & (x > F.XD + 15.05) for vy, vz in F.VIS_PALIER], axis=0)
            return [(vis, (1, 1, 1)), (np.abs(np.abs(y) - 20.15) < 0.02, (0, 1, 0))]

        def efforts(x, y, z):
            loge = (np.abs(h(y, z) - F.D608 / 2) < 0.03) & (x < F.XD - 4.3)
            return [((np.abs(y + F.L_DOIGT) < 0.02) & (z > 20.4) & (z < 29.6) & (x < F.XS + F.E_SECT / 2 + 0.1), (0, f, 0)),
                    (loge & (y < -8), (0, -(f + FT), 0)), (loge & (z > 8), (0, 0, FR))]
    elif cas == "berceau":                                           # repère du bloc : x le long de la vis, y vers la roue (couches empilées selon y), z = dehors
        forme, couches = P("Berceau"), 1

        def appuis(x, y, z):
            return [(np.any([(h(x - vx, y - vy) < 7.5) & (z > F.W_EXT - 0.02) for vx, vy in F.V_M5], axis=0), (1, 1, 1))]

        def efforts(x, y, z):                                         # poussée sur une lèvre, roulements au fond des deux selles
            fond = lambda s: (np.abs(h(y, z) - F.D6800 / 2) < 0.06) & (y < -4) & (s * x > F.U0 - 0.2) & (s * x < F.U0 + 5.2)
            levre = (np.abs(x - F.U0 - F.R6800["B"] - F.JEU_LONG) < 0.02) & (h(np.minimum(y, 0), z) < F.D6800 / 2 + 0.02) & (y < 9.5)
            return [(levre, (FT, 0, 0)), (fond(1), (0, -FR / 2, 0)), (fond(-1), (0, -FR / 2, 0))]
    else:
        f, couches = T * 1000 / 50.7, 2
        if cas == "moyeu contre la butée":
            forme = P("Moyeu").intersect(box_span(-60, 60, 10, 60, F.ZP[0] - 12, F.ZP[0] + 1).val())
            appuis = lambda x, y, z: [(y < 10.02, (1, 1, 1)), ((z > F.ZP[0] - 0.02) & (y < 20) & (np.abs(x) < 40), (0, 0, 1))]
            efforts = lambda x, y, z: [((np.abs(x - 4.0) < 0.02) & (y > F.R_BRIDE + 0.7), (-f, 0, 0))]
        else:
            forme = P("Couronne_Azimut").intersect(box_span(-20, 20, -62, -30, F.Z_SOCLE - 1, F.ZA + 6).val())
            appuis = lambda x, y, z: [((y > -30.02) | (np.abs(np.abs(x) - 20) < 0.02), (1, 1, 1))]
            efforts = lambda x, y, z: [((np.abs(x - 4.0) < 0.02) & (y > -54.2) & (z > F.Z_VOILE + 1.6), (-f, 0, 0))]
    _X, _n, touches, r = calculer(cas.replace(" ", "_"), [(forme, couches if cas == "berceau" else None)], MAILLE, appuis, {"bloqué": efforts})        # seul le berceau est à 40 %
    S = r["bloqué"][1]
    libres = [n for n in S if n not in touches]
    return maximum(traction(S[n]) for n in libres), maximum(float(S[n][couches]) for n in libres)


PIECES = ("secteur", "secteur contre la butée", "palier et son doigt de butée", "berceau", "vis sans fin", "vis sans fin sans sa tige", "moyeu contre la butée",
          "couronne contre la butée")


# ---------------------------------------------------------------------------
# 3. LA STRUCTURE

def corps_structure():
    """Pièces de structure (nom, forme, axe des couches, remplie à 40 % ?) sans leurs trous de vis, à leur place, avec les cales qui les collent là où elles sont
    boulonnées ; et l'étendue de ces cales (x0, x1, z0, z1), larges de 40 mm en y."""
    garde = {k: getattr(F, k) for k in ("trou_insert", "TROUS_PIED", "V_M5", "VIS_PALIER", "CRETES")}
    F.regler()
    F.trou_insert = lambda wp, *a, **k: wp
    F.TROUS_PIED, F.V_M5, F.VIS_PALIER, F.CRETES = [], (), (), dict(haut=(), bas=(), potence=(), h=2.0)
    try:
        palier = F.p_palier_axe().val()
        l = [("bras droit", F.p_bras(1).val(), 1, True), ("bras gauche", F.p_bras(-1).val(), 1, True), ("potence", F.p_potence().val(), 2, False),
             ("éclisse", F.p_eclisse().val(), 2, False), ("moyeu", F.p_moyeu().val(), 2, False), ("palier droit", palier, 0, False),
             ("palier gauche", palier.moved(trans(F.XG + F.XD, 0, 0) * rot((0, 0, 1), 180)), 0, False),
             ("berceau d'élévation", F.p_berceau().val().moved(cq.Location(F.PLAN_EL)), 2, True)]
    finally:
        for k, v in garde.items():
            setattr(F, k, v)
    zt, ze, xd, xg = F.ZT, F.ZT - F.C, F.XD, F.XG
    cales = ((xd + 10, xd + 10.1, zt - F.Z_JUPE, F.H_PROF), (xg - 10.1, xg - 10, zt - F.Z_JUPE, F.H_PROF),
             (xd + 10, xd + 10.1, ze + F.V0, ze + F.V1))
    return l + [("cale", box_span(x0, x1, -20, 20, z0, z1).val(), 0, False) for x0, x1, z0, z1 in cales], cales


def bord_colle(X, cale, rayon=3.0):
    """Points à moins de rayon mm du bord d'une cale : pointe de calcul due au collage, qui n'existe pas avec des boulons."""
    (x0, x1, z0, z1), (x, y, z) = cale, X.T
    dx, dy, dz = np.maximum(np.maximum(x0 - x, x - x1), 0), np.abs(y) - 20, np.maximum(z0 - z, z - z1)
    au_bord = np.where((dy < 0) & (dz < 0), np.minimum(-dy, -dz), np.hypot(np.maximum(dy, 0), np.maximum(dz, 0)))
    return np.hypot(dx, au_bord) < rayon


def coffret(force, bras):
    """Ce que les deux consoles de la boîte transmettent aux pieds des bras : effort vers le bas (N), et sa distance à leur face arrière (mm). En haut, le crochet tire ;
    en bas, le pied de la console appuie."""
    def e(x, y, z):
        pied = [(np.abs(y + 20) < 0.02) & (sg * x > F.X_CONSOLE[0]) & (sg * x < F.X_CONSOLE[-1]) for sg in (1, -1)]
        crochet = [(np.abs(y - F.RAINURE[0]) < 0.02) & (z > F.ZP[1] - F.RAINURE[3] - 0.01) & (sg * x > F.X_CONSOLE[0] - 0.6) & (sg * x < F.X_CONSOLE[1] + 0.6) for sg in (1, -1)]
        c = force / 2 * bras / 18.0                                 # couple repris entre le crochet et le bas du pied, à 18 mm l'un de l'autre
        return [t for p, q in zip(pied, crochet) for t in ((p & (z > 82) & (z < 106), (0, 0, -force / 2)), (q, (0, -c, 0)), (p & (z < 90), (0, c, 0)))]
    return e


def structure():
    """{cas : (déplacement de l'axe droit, écartement de la vis et de la roue en mm, {pièce : (von Mises, traction en travers des couches) en MPa})}."""
    (corps, cales), h = corps_structure(), np.hypot
    zt, ze, r608 = F.ZT, F.ZT - F.C, F.D608 / 2
    tube = lambda x, y, z: [((np.abs(h(x, y) - (30 + G.AJ["moyeu"]) / 2) < 0.05) & (((z > F.Z_BAS - 0.01) & (z < F.Z_BAS + 7.01)) | ((z > 57.99) & (z < 65.01))), (1, 1, 1))]
    axe = lambda sg, x, y, z: (np.abs(h(y, z - zt) - r608) < 0.06) & ((x > F.XD - 10.51) & (x < F.XD - 4.3) if sg > 0 else (x > F.XG + 4.3) & (x < F.XG + 10.51))
    joue = lambda s, x, y, z: (np.abs(h(x - F.XS, z - ze) - F.D6800 / 2) < 0.06) & (s * y > F.U0 - 0.01) & (s * y < F.U0 + 5.11)

    def chaine(couple):                                             # poussée de la vis sur sa selle, et sa réaction sur l'axe
        ft = couple / F.RP * 1000
        fr = ft * math.tan(F.ALPHA)
        return lambda x, y, z: [(axe(1, x, y, z), (0, -ft, fr)), (joue(1, x, y, z), (0, ft, -fr / 2)), (joue(-1, x, y, z), (0, 0, -fr / 2))]

    poids = coffret(BO.MASSE * 9.81, 70.0)                          # la boîte est toujours là
    vent = lambda x, y, z: [(axe(1, x, y, z), (0, -12.6, 0)), (axe(-1, x, y, z), (0, -12.6, 0))] + chaine(4 * VM.VENT_10["élévation"])(x, y, z)      # 20 m/s
    avec = lambda e: lambda x, y, z: e(x, y, z) + poids(x, y, z)
    cas = {"vent de 20 m/s, panneau vertical": avec(vent), "moteur le plus fort, panneau bloqué": avec(chaine(COUPLE["fort"])),
           "5 kg poussés sur le haut d'un bras": avec(lambda x, y, z: [(axe(1, x, y, z), (-50.0, 0, 0))]), "10 kg posés sur la boîte": avec(coffret(98.0, 110.0))}
    X, noeuds, touches, r = calculer("structure", [(f, c if creuse else None) for _n, f, c, creuse in corps], 5.0, tube, cas)
    ecartes = touches | set(map(int, np.nonzero(np.any([bord_colle(X, c) for c in cales], axis=0))[0]))
    m_axe, m_vis = axe(1, *X.T), joue(1, *X.T) | joue(-1, *X.T)
    sortie = {}
    for nom, (U, S) in r.items():
        u, v = (np.mean([U[n][:3] for n in map(int, np.nonzero(m)[0]) if n in U], axis=0) for m in (m_axe, m_vis))
        sortie[nom] = float(np.linalg.norm(u)), float(u[2] - v[2]), {}
        for i, ns in noeuds.items():
            n, (piece_, _f, couches, _c) = [n for n in ns if n in S and n not in ecartes], corps[i]
            if piece_ != "cale":
                sortie[nom][2][piece_] = maximum(von_mises(S[k]) for k in n), maximum(float(S[k][couches]) for k in n)
    return sortie


# ---------------------------------------------------------------------------
# 4. LA BOÎTE DE L'ÉLECTRONIQUE ET SES CONSOLES

PAROI_BOITE = 2.2                                              # mm : 2,5 mm de polypropylène (1300 MPa) aussi raides que 2,2 mm de PETG


def boite():
    """{cas : (von Mises et traction en travers des couches dans les consoles, von Mises dans la boîte, en MPa ; déplacement du haut de la boîte en mm)}. La boîte
    est vissée au milieu de chaque console et posée sur sa semelle ; on ne compte pas la joue qui la guide (prudent)."""
    y0, z0, t = F.Y_BOITE, F.Z_BOITE, PAROI_BOITE
    corps_ = BO.rectangle(*BO.FOND, 7, 0, BO.P_CORPS, BO.DEPOUILLE).cut(BO.rectangle(BO.FOND[0] - 2 * t, BO.FOND[1] - 2 * t, 5, -t, BO.P_CORPS, BO.DEPOUILLE))
    r, (l, h, e) = 2 * math.tan(math.radians(BO.DEPOUILLE)) * BO.P_CORPS, BO.COUVERCLE
    couv = BO.rectangle(l, h, 11, -BO.P_CORPS, e).cut(BO.rectangle(BO.FOND[0] + r - 2 * t, BO.FOND[1] + r - 2 * t, 5, -BO.P_CORPS + 1, e - t + 1))
    coque = corps_.union(couv).translate((0, y0 - 1.0, z0)).val()                         # 1 mm entre la boîte et les consoles, comblé sous les vis
    F.regler()
    consoles = [F.p_console(sg).val() for sg in (1, -1)]
    cales = [G.cyl_dir(15, 1.0, (x, y0, z0 + z), (0, -1, 0)).val() for x, z in BO.TROUS_FOND]
    zs = z0 - BO.FOND[1] / 2 - 1.0                                                         # la mousse, entre la semelle et le dessous de la boîte
    cales += [box_span(*sorted((sg * 82.0, sg * 102.0)), y0 - 62.0, y0 - 44.0, zs - 1.5, zs + 1.2).cut(cq.Workplane().add(coque)).cut(cq.Workplane().add(c)).val() for sg, c in zip((1, -1), consoles)]
    bas, haut = z0 - BO.FOND[1] / 2, z0 + h / 2

    def appuis(x, y, z):
        pied, y1 = np.abs(y + 20) < 0.02, F.RAINURE[0] + 0.2
        boulon = pied & (np.hypot(np.abs(x) - F.X_VIS_BRAS, z - F.Z_VIS_BRAS) < 7)
        return [(boulon, (1, 1, 1)), ((np.abs(y - y1) < 0.02) & (z < F.ZP[1] - F.RAINURE[2]), (0, 1, 0)), (pied & (z < F.ZP[0] + 2), (0, 1, 0))]

    def avec_poids(zone, force):
        def e(x, y, z):
            poids = [((z < bas + t + 0.6) & (z > bas - 2) & (y < y0 - 20) & (y > y0 - 66) & (np.abs(x) < 85), (0, 0, -BO.MASSE * 9.81))]
            return poids + ([(zone(x, y, z), force)] if zone else [])
        return e
    dessus, cote = lambda x, y, z: (z > haut - 0.05) & (y < y0 - BO.P_CORPS), lambda x, y, z: (x > l / 2 - 0.05) & (z > z0 + 40)
    cas = {"son poids": avec_poids(None, None), "5 kg poussés en haut, vers le panneau": avec_poids(dessus, (0, 49, 0)), "5 kg tirés en haut, vers l'arrière": avec_poids(dessus, (0, -49, 0)),
           "5 kg poussés en haut, de côté": avec_poids(cote, (-49, 0, 0)), "10 kg posés dessus": avec_poids(dessus, (0, 0, -98))}
    X, noeuds, touches, r = calculer("boite", [(c, 0) for c in consoles] + [(coque, None)] + [(c, None) for c in cales], 6.5, appuis, cas,
                                     zone=(3.5, -112, 112, y0 - 1, -19, F.ZP[0] - 1, 150))
    sous_vis = np.min([np.linalg.norm(X - np.array([x, y0 - 0.5, z0 + z]), axis=1) for x, z in BO.TROUS_FOND], axis=0) < 9.5
    en_haut = list(map(int, np.nonzero((X[:, 2] > haut - 0.05) & (X[:, 1] < y0 - BO.P_CORPS))[0]))
    sortie = {}
    for nom, (U, S) in r.items():
        c, b = ([n for i in q for n in noeuds[i] if n in S and n not in touches and not sous_vis[n]] for q in ((0, 1), (2,)))
        sortie[nom] = (maximum(von_mises(S[n]) for n in c), maximum(float(S[n][0]) for n in c), maximum(von_mises(S[n]) for n in b),
                       float(np.mean([np.linalg.norm(U[n][:3]) for n in en_haut if n in U])))
    return sortie


# ---------------------------------------------------------------------------
# RAPPORT

def tache(t):
    return une_dent(t[1]) if t[0] == "dent" else piece(t[1]) if t[0] == "piece" else boite() if t[0] == "boite" else structure()


def graphique(lignes):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    fig, ax = plt.subplots(figsize=(10, 4.6))
    y = np.arange(len(lignes))[::-1]
    for dy, k, coul, nom in ((0.19, 1, VM.BLEU, "moteur courant, graisse ordinaire"), (-0.19, 2, VM.ORANGE, "le plus fort moteur imaginable, très bien graissé")):
        ax.barh(y + dy, [l[k] for l in lignes], height=0.34, color=coul, label=nom)
        for yy, l in zip(y, lignes):
            ax.annotate(VM.fr(l[k], 0 if l[k] >= 9.5 else 1), (l[k], yy + dy), xytext=(4, 0), textcoords="offset points", va="center", color=VM.ENCRE, fontsize=9)
    ax.axvline(LIMITE, color=VM.ENCRE2, lw=1.2)
    ax.annotate("rupture du PETG imprimé : 45 MPa", (LIMITE, len(lignes) - 0.45), xytext=(-5, 0), textcoords="offset points", ha="right", color=VM.ENCRE2, fontsize=8.5)
    ax.set_yticks(y, [l[0] for l in lignes])
    VM.axe_propre(ax, "Moteur bloqué, il force à fond : contrainte dans chaque pièce", "contrainte (MPa)", "")
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=VM.GRILLE, lw=0.8)
    ax.set_xlim(0, 50)
    ax.set_ylim(-0.6, len(lignes) - 0.2)
    ax.legend(loc="lower right", bbox_to_anchor=(0.89, 0.0), frameon=False, labelcolor=VM.ENCRE, fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(VM.SORTIE, "casse.png"), dpi=150)
    plt.close(fig)


def main():
    os.makedirs(TMP, exist_ok=True)
    F.construire()
    for n in ("Palier_Axe", "Berceau", "Vis_Sans_Fin", "Moyeu", "Couronne_Azimut"):
        G.PARTS[n][0].val().exportBrep(os.path.join(TMP, n + ".brep"))
    taches = [("structure", ""), ("boite", "")] + [("dent", o) for o in ("milieu", "cote")] + [("piece", c) for c in PIECES]
    # « spawn » : un processus simplement copié après la construction de la CAO peut rester bloqué (fils d'exécution d'OpenCascade)
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) // 2), mp_context=multiprocessing.get_context("spawn"), initializer=F.regler) as p:
        r = dict(zip(taches, p.map(tache, taches)))
    part = COUPLE["courant"] / COUPLE["fort"]
    print(f"moteur bloqué : courant {COUPLE['courant']:.2f} N·m à la roue ({COUPLE['courant'] / F.RP * 1000:.0f} N sur la denture), le plus fort {T:.2f} N·m ({FT:.0f} N)")
    raideur, contact = r["dent", "milieu"]
    decale = r["dent", "cote"][1]
    print(f"1. DENTS : raideur {raideur:.0f} N/mm ; {contact:.2f} MPa par newton (roue en face de la vis), {decale:.2f} (roue décalée de 2 mm)")
    dents = {}
    for nom, couple in (("vent de 10 m/s", 0.03 + VM.VENT_10["élévation"]), ("vent de 20 m/s", 0.03 + 4 * VM.VENT_10["élévation"]), ("moteur courant bloqué", COUPLE["courant"]),
                        ("moteur le plus fort bloqué", T)):
        c, p99 = partage(raideur, couple / F.RP * 1000)
        dents[nom] = c * contact, p99 * decale
        print(f"   {nom:28s} {couple:5.2f} N·m ; dent la plus chargée {c:5.1f} N : {c * contact:5.1f} MPa ; pire cas sur 100, roue décalée : {p99 * decale:5.1f} MPa")
    print("2. PIÈCES, moteur bloqué (MPa) : moteur courant ; le plus fort ; en travers des couches, le plus fort")
    lignes = [("Dent la plus chargée", dents["moteur courant bloqué"][0], dents["moteur le plus fort bloqué"][0], None)]
    for c in PIECES:
        t, q, *vis = r["piece", c]
        courant = vis[1] if vis else t * part                       # la tige de la vis sans fin ne porte qu'une fois son jeu rattrapé : ce n'est pas proportionnel
        if "sans sa" not in c:
            lignes.append(("Secteur denté, panneau bloqué" if c == "secteur" else c[0].upper() + c[1:], courant, t, q))
        print(f"   {c:30s} {courant:5.1f} ; {t:5.1f} ; {q:5.1f}" + (f" ; elle plie de {vis[0]:.2f} mm" if vis else ""))
    print(f"   limites : {LIMITE:.0f} MPa, et {LIMITE_COUCHES:.0f} en travers des couches")
    print("3. STRUCTURE")
    prise = F.RT - (F.C - F.RC_V)
    for nom, (dep, ecart, c) in r["structure", ""].items():
        print(f"   {nom} : l'axe bouge de {dep:.1f} mm ; la vis et la roue s'écartent de {ecart:.2f} mm (en prise sur {prise:.1f}) ; contraintes (MPa ; en travers des couches) : " + ", ".join(f"{k} {v:.1f} ; {q:.1f}" for k, (v, q) in c.items()))
        if nom.startswith("moteur"):
            v, q = (max(l) for l in zip(*(x for k, x in c.items() if not k.startswith(("palier", "berceau")))))      # ces deux-là ont leur propre calcul
            lignes.append(("Bras, potence, moyeu", v * part, v, q))
    print("4. BOÎTE ET CONSOLES, tenues par un crochet, un boulon et une semelle chacune")
    for nom, (c, q, b, d) in r["boite", ""].items():
        print(f"   {nom:40s} consoles {c:5.1f} MPa (en travers des couches {q:4.1f}) ; boîte {b:4.1f} MPa ; le haut de la boîte bouge de {d:.1f} mm")
    if "--rien-ecrire" not in sys.argv:
        os.makedirs(VM.SORTIE, exist_ok=True)
        graphique(lignes)
        with open(os.path.join(VM.SORTIE, "boite.csv"), "w", newline="", encoding="utf-8") as f:
            e = csv.writer(f)
            e.writerow(["effort", "consoles_MPa", "consoles_en_travers_des_couches_MPa", "boite_MPa", "haut_de_la_boite_mm", "limite_MPa", "limite_en_travers_MPa"])
            for nom, v in r["boite", ""].items():
                e.writerow([nom] + [round(x, 1) for x in v] + [LIMITE, LIMITE_COUCHES])
        with open(os.path.join(VM.SORTIE, "casse.csv"), "w", newline="", encoding="utf-8") as f:
            e = csv.writer(f)
            e.writerow(["piece", "moteur_courant_bloque_MPa", "moteur_le_plus_fort_bloque_MPa", "en_travers_des_couches_MPa", "limite_MPa"])
            for l in lignes:
                e.writerow([l[0], round(l[1], 1), round(l[2], 1), "" if l[3] is None else round(l[3], 1), LIMITE])
        print(f"écrit : {VM.SORTIE}")


if __name__ == "__main__":
    main()
