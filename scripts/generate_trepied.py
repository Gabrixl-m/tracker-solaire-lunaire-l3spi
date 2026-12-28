#!/usr/bin/env python3
"""
Le trépied du groupe (cas terrestre), sans sa rotule, élargi : la base de la tête serre son manchon.

D'où viennent les cotes :
  - le haut (manchon, collerette, corps, niveau à bulle, molette, manivelle, articulations des jambes) est relevé sur sept photos, avec un
    réglet en acier dans le champ. Manchon et collerette : à 0,3 mm près. Corps, niveau, molette, manivelle et articulations : à 2 mm près ;
  - le bas (verrous, tubes, barres, moyeu) est relevé sur quatre photos du trépied ouvert, à l'échelle du haut : à 5 mm près, et 0,5° pour
    l'ouverture des jambes ;
  - deux cotes ont été mesurées au mètre en octobre 2026, tubes du bas rentrés : 600 mm du sol au plateau de l'ancienne rotule, 230 mm de l'axe au bout
    des pieds. Les photos donnent la même ouverture.

Élargi : avec les barres d'origine, les pieds ne sont qu'à 230 mm de l'axe, et il fallait du lest. Chaque barre est sciée au milieu et rallongée par un
plat calé dans son U ; les tubes du bas sortent de 15 cm. Les pieds sont alors à 500 mm de l'axe, et la tête à la même hauteur. Les rivets
d'origine restent en place.

À mesurer sur le vrai trépied : le diamètre du manchon et la largeur intérieure du U (pied à coulisse), la hauteur de la collerette, la masse. Pas
encore vérifié : que les articulations du haut s'ouvrent jusqu'à 44° (22° aujourd'hui).

Repère : Z vers le haut, sol en z = 0, axe de la colonne, trépied tourné comme il se place sous la tête (+Y = nord) : une jambe au sud, la jambe
qui reçoit les câbles à 30°, les deux vis de serrage de la base du côté libre (210°), sans molette ni manivelle.
Les photos donnent des angles vus de dessus dans le sens horaire et des hauteurs comptées vers le bas depuis le bord du manchon : pt() les convertit.

Utilisation : python scripts/generate_trepied.py   (contrôle les pièces et affiche les cotes ; les fichiers sont écrits par generate_fourche.py)
"""
import math
import os
import sys

import cadquery as cq
from cadquery import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_tracker as G
from generate_tracker import box_span, cyl_dir, cyl_z, ring_z

# --- relevé sur les photos (mm) : hauteurs comptées vers le bas depuis le bord du manchon ----------------------------------
MANCHON = dict(d_haut=20.65, d_bas=20.97, h=16.2, alesage=15.9, bossage=10.1, prof=6.4, taraudage=4.1, collerette=39.4)
CORPS = dict(z=27.6, disque=43.2, r=46.0, plat=38.0, conge=10.0, bas=56.0, bas_joues=71.0)     # cercle de rayon r, coupé par trois méplats
A_JAMBES, A_PLATS = (78.0, 198.0, 318.0), (18.0, 138.0, 258.0)       # jambes ; méplats : manivelle, molette et niveau, côté libre
NIVEAU = dict(r=29.2, a=138.0, z=29.8, d=15.8, bulle=13.2)
MOLETTE = dict(a=138.0, r_corps=36.2, r0=43.5, r1=60.5, z_vis=52.8, z=53.0, l=29.0, e=13.0, pente=23.0, d_vis=8.0)
MANIVELLE = dict(a=47.6, x=39.6, y=21.5, z=44.0, d=19.0)
JAMBE = dict(r=33.5, z=62.5, tube=(33.0, 19.0), bride=30.2, face=43.0)        # axe d'articulation ; tube ovale (largeur, profondeur) ; bride

# --- relevé sur les photos du trépied ouvert -------------------------------------------------------------------------------
VERROUS = ((398.0, 446.0, 39.0, 25.0), (446.0, 481.0, 34.0, 21.0))    # deux verrous empilés : début, fin le long de la jambe, section ovale
TUBE_BAS = (23.0, 15.0)                       # le tube qui sort, ovale
ATTACHE = dict(s=402.0, dec=17.0)             # rivet d'une barre, côté jambe : distance à l'articulation, décalage vers la colonne
BARRE = dict(large=16.0, haut=8.0, e=1.0, long=153.0, rivet=5.0)      # barre d'origine, en U renversé ; longueur entre ses deux rivets
MOYEU = dict(r=17.0, corps=33.0, bague=(33.0, 36.5, 25.0))            # rayon des rivets ; corps ; bague de serrage : diamètres en haut, en bas, hauteur
COLONNE = (24.0, 1.5, 94.0)                   # diamètre, épaisseur, hauteur du bas au-dessus du sol

# --- mesuré au mètre, puis choisi ------------------------------------------------------------------------------------------
H_COLLERETTE = 540.0                          # sol -> dessus de la collerette : 600 mesurés, moins l'ancienne rotule (estimé, à mesurer)
R_ORIGINE = 230.0                             # mesuré : axe -> bout des pieds, barres d'origine et tubes rentrés
R_PIEDS = 500.0                               # choisi : barres rallongées, tubes du bas sortis de 15 cm, collerette à la même hauteur
R_EMBOUT = 10.0
PLAT = dict(long=255.0, large=12.0, e=3.0)    # rallonge : plat en aluminium, calé sous le dessus du U (large : à ajuster à l'intérieur du U)
VIS_PLAT, D_VIS = (24.0, 60.0), 4.5           # deux vis M4 par moitié de barre : distance au rivet, trou

A0 = 108.0                                    # met la jambe de face des photos (78°) à 30°, sous la sortie des câbles de la tête
JAMBES = tuple((A0 - a) % 360 for a in A_JAMBES)                     # 30°, 270° (sud) et 150°, dans le repère de la tête
H_BORD = H_COLLERETTE + MANCHON["h"]

NOIR, BLEU, GRIS, ALU = cq.Color(0.10, 0.10, 0.11), cq.Color(0.06, 0.27, 0.50), cq.Color(0.38, 0.39, 0.41), cq.Color(0.80, 0.81, 0.80)
ORANGE, FIOLE, ROUGE = cq.Color(0.95, 0.47, 0.10), cq.Color(0.86, 0.87, 0.55), cq.Color(0.70, 0.12, 0.08)
PLASTIQUE, ALUMINIUM, VISSERIE = "Plastique (trépied)", "Al (trépied)", "Acier (visserie)"
G.MAT.setdefault(PLASTIQUE, 1150.0)
G.MAT.setdefault(ALUMINIUM, 2700.0)


def pt(r, a, z):
    """Point relevé sur les photos (rayon, angle en degrés, profondeur sous le bord du manchon) -> repère de la tête, sol en z = 0."""
    t = math.radians(A0 - a)
    return Vector(r * math.cos(t), r * math.sin(t), H_BORD - z)


def dirp(a):
    """Direction horizontale d'angle a (photos), dans le repère de la tête."""
    t = math.radians(A0 - a)
    return Vector(math.cos(t), math.sin(t), 0)


def profil(pts, z0=H_BORD):
    """Solide de révolution autour de la colonne : [(rayon, profondeur sous le bord)]."""
    return cq.Workplane("XZ").polyline([(r, z0 - z) for r, z in pts]).close().revolve(360, (0, 0, 0), (0, 1, 0))


def barre(p0, p1, large, haut, cote):
    """Barre droite de p0 à p1, de section large (selon cote) x haut."""
    v = p1 - p0
    return cq.Workplane(cq.Plane(origin=p0, xDir=cote, normal=v.normalized())).rect(large, haut).extrude(v.Length)


# ---------------------------------------------------------------------------
# LE HAUT, RELEVÉ SUR LES PHOTOS

def p_manchon():
    """Manchon, collerette et col : le haut de la colonne, d'une seule pièce."""
    m, ri = MANCHON, 24.1 / 2
    h = m["h"]
    pts = [(0, 0), (m["d_haut"] / 2 - 0.3, 0), (m["d_haut"] / 2, 0.3), (m["d_bas"] / 2, h), (m["collerette"] / 2 - 0.3, h), (m["collerette"] / 2, h + 0.3),
           (m["collerette"] / 2, h + 1.1)]
    c = Vector(19.7, h + 1.1)                                        # dessous en cuvette, jusqu'au col
    pts += [(c.x - 6.3 * math.sin(t), c.y + 5.0 * (1 - math.cos(t))) for t in (math.radians(10 * i) for i in range(1, 10))]
    p = profil(pts + [(ri, h + 6.1), (ri, 60), (0, 60)])
    p = p.cut(profil([(m["bossage"] / 2, m["prof"]), (m["bossage"] / 2, 20), (m["alesage"] / 2, 20), (m["alesage"] / 2, -1), (0, -1), (0, m["prof"])]))
    for k in range(4):                                               # quatre nervures tiennent le bossage taraudé
        n = box_span(m["bossage"] / 2 - 0.5, m["alesage"] / 2 + 0.3, -0.8, 0.8, H_BORD - 20.5, H_BORD - m["prof"] - 1.0)
        p = p.union(n.rotate((0, 0, 0), (0, 0, 1), A0 - 17.0 + 90 * k))
    p = p.cut(cyl_z(3.3, 16, z=H_BORD - m["prof"] - 14)).cut(cyl_z(m["taraudage"], 1.0, z=H_BORD - m["prof"] - 1.0))
    for a, r, d in ((0.0, 15.0, 6.0), (121.0, 15.0, 6.0), (61.0, 14.2, 3.0)):                       # marques de moulage
        q = pt(r, a, h)
        p = p.cut(cyl_z(d, 1, q.x, q.y, q.z - 0.15))
    return p


def contour(dec=0.0):
    """Contour du corps vu de dessus (grandi de dec), extrudé sur 100 mm sous le bord du manchon."""
    c = cyl_z(2 * (CORPS["r"] + dec), 100, z=H_BORD - 100)
    for a in A_PLATS:
        t = A0 - a
        c = c.cut(box_span(CORPS["plat"] + dec, 90, -90, 90, H_BORD - 101, H_BORD + 1).rotate((0, 0, 0), (0, 0, 1), t))
    return c.edges("|Z").fillet(CORPS["conge"] + dec)


def p_corps():
    """Corps noir : dôme à trois lobes, disque à anneaux, cuvette du niveau, guide de la manivelle, joues des jambes."""
    z0, rd = CORPS["z"], CORPS["disque"] / 2
    dome = [(0, z0), (rd - 0.4, z0), (rd, z0 + 0.4), (rd + 0.1, z0 + 1.0), (25.1, z0 + 1.2), (29.2, z0 + 1.7), (34.0, z0 + 3.0), (37.5, z0 + 4.4), (40.2, z0 + 6.0),
            (42.1, z0 + 7.7), (43.6, z0 + 9.6), (44.7, z0 + 11.7), (45.5, z0 + 14.2), (45.9, z0 + 17.0), (46.0, z0 + 19.5), (45.4, CORPS["bas"])]
    c = contour().intersect(profil(dome + [(0, CORPS["bas"])]))
    rond = (cq.Workplane("XZ").moveTo(34.86, H_BORD - 20).lineTo(34.86, H_BORD - 30.9).threePointArc((37.14, H_BORD - 32.8), (38.0, H_BORD - 35.6))
            .lineTo(60, H_BORD - 35.6).lineTo(60, H_BORD - 20).close().extrude(60, both=True))
    for a in A_PLATS:                                                # arrondi de 5 mm en haut des trois méplats
        c = c.cut(rond.rotate((0, 0, 0), (0, 0, 1), A0 - a))
    creux = contour(-2.5).intersect(profil([(0, z0 + 3.0), (26.0, z0 + 4.0), (35.0, z0 + 6.2), (40.0, z0 + 9.5), (43.4, z0 + 16.0), (43.4, 90), (0, 90)]))
    c = c.cut(creux)                                                 # coque de 2,5 mm
    for r in (13.8, 15.3, 16.8, 18.3):                               # anneaux du disque
        c = c.union(ring_z(2 * r + 0.8, 2 * r - 0.8, 0.9, H_BORD - z0 - 0.3))
    # articulations : le contour prolongé vers le bas, avec une encoche par jambe et le trou de son axe
    j = contour(-0.8).intersect(profil([(0, CORPS["bas"] - 0.5), (60, CORPS["bas"] - 0.5), (60, 66.0), (41.0, CORPS["bas_joues"]), (0, CORPS["bas_joues"])]))
    c = c.union(j)
    for a in A_JAMBES:
        t = A0 - a
        c = c.cut(box_span(21.0, 60, -JAMBE["bride"] / 2 - 0.4, JAMBE["bride"] / 2 + 0.4, H_BORD - 90, H_BORD - CORPS["bas"] + 0.1).rotate((0, 0, 0), (0, 0, 1), t))
        q, u = pt(JAMBE["r"], a, JAMBE["z"]), dirp(a + 90)
        c = c.cut(cyl_dir(7.0, 90, tuple(q - u * 45), tuple(u)))
    n = pt(NIVEAU["r"], NIVEAU["a"], NIVEAU["z"])                     # cuvette du niveau
    c = c.union(cyl_z(NIVEAU["d"], 13, n.x, n.y, n.z - 13)).cut(cyl_z(NIVEAU["d"] - 1.2, 8, n.x, n.y, n.z)).cut(cyl_z(NIVEAU["bulle"] + 0.2, 4, n.x, n.y, n.z - 3.5))
    m, u = MANIVELLE, dirp(MANIVELLE["a"])                             # guide de l'axe de la manivelle
    q = pt(math.hypot(m["x"], m["y"]), math.degrees(math.atan2(m["y"], m["x"])), m["z"])
    c = c.union(cyl_dir(m["d"] - 1.0, 19, tuple(q - u * 20.8), tuple(u))).union(cyl_z(6.0, 11.0, *(q - u * 4.6).toTuple()[:2], H_BORD - 55.5))
    v = pt(MOLETTE["r_corps"], MOLETTE["a"], MOLETTE["z_vis"])
    c = c.union(cyl_dir(14, 4, tuple(v - dirp(MOLETTE["a"]) * 3.0), tuple(dirp(MOLETTE["a"]))))
    return c.cut(cyl_z(25.0, 80, z=H_BORD - 90)).cut(cyl_dir(MOLETTE["d_vis"] + 0.4, 40, tuple(v - dirp(MOLETTE["a"]) * 24.5), tuple(dirp(MOLETTE["a"]))))


def p_niveau():
    n = pt(NIVEAU["r"], NIVEAU["a"], NIVEAU["z"])
    b = cyl_z(NIVEAU["bulle"], 2.9, n.x, n.y, n.z - 3.4)
    r = cyl_z(6.4, 0.25, n.x, n.y, n.z - 0.5).cut(cyl_z(5.4, 1, n.x, n.y, n.z - 1))
    return b, r


def p_molette():
    """Molette orange : une grosse oreille striée, au bout d'une vis de 8 mm."""
    m, d, l = MOLETTE, dirp(MOLETTE["a"]), dirp(MOLETTE["a"] + 90)
    c, t = pt(0, 0, m["z"]) + d * m["r0"], math.radians(m["pente"])
    grand = l * math.cos(t) + Vector(0, 0, 1) * math.sin(t)
    pl = cq.Plane(origin=c, xDir=grand, normal=d)
    b = cq.Workplane(pl).rect(m["l"], m["e"]).extrude(m["r1"] - m["r0"]).edges(cq.selectors.ParallelDirSelector(d)).fillet(4.8)
    b = b.faces(cq.selectors.DirectionMinMaxSelector(d, True)).edges().fillet(2.0)
    for s in (-1, 1):                                                # rainure et stries sur les deux bouts
        for y, large, prof in ((0.0, 1.6, 2.4), (-2.9, 0.6, 1.0), (2.9, 0.6, 1.0)):
            b = b.cut(cq.Workplane(pl).center(s * m["l"] / 2, y).rect(prof, large).extrude(60))
        for x in (8.2, 9.8, 11.4):
            b = b.cut(cq.Workplane(pl).center(s * x, m["e"] / 2).rect(0.6, 0.7).extrude(60)).cut(cq.Workplane(pl).center(s * x, -m["e"] / 2).rect(0.6, 0.7).extrude(60))
    v0 = pt(0, 0, m["z_vis"]) + d * (m["r_corps"] - 14.0)
    return b, cyl_dir(m["d_vis"], m["r0"] - m["r_corps"] + 14.0 + 0.2, tuple(v0), tuple(d))


def p_manivelle():
    """Manivelle noire, repliée le long du corps : bague, chape, bras coudé et poignée, dans le plan vertical de son axe."""
    m, u, bas = MANIVELLE, dirp(MANIVELLE["a"]), Vector(0, 0, -1)
    c, n = pt(math.hypot(m["x"], m["y"]), math.degrees(math.atan2(m["y"], m["x"])), m["z"]) - u * 1.6, dirp(m["a"] - 90)
    b = cyl_dir(m["d"] + 0.6, 3.0, tuple(c), tuple(u)).union(cyl_dir(m["d"], 16.0, tuple(c), tuple(u)))
    b = b.cut(cq.Workplane(cq.Plane(origin=c + u * 7.4 + n * 0.8, xDir=n, normal=u)).rect(9.6, 40).extrude(20))
    b = b.union(cyl_dir(4.0, 15.0, tuple(c + u * 11.6 - n * 7.0), tuple(n)))                           # axe du bras, dans la chape
    p = lambda a, z: c + u * a + bas * z + n * 0.8
    chemin, haut = [p(11.8, -2.5), p(12.6, 14.0), p(1.0, 26.5), p(0.5, 47.0)], (6.4, 7.6, 7.0)
    for i, (q0, q1) in enumerate(zip(chemin, chemin[1:])):
        b = b.union(barre(q0, q1, 9.0, haut[i], n))
        if i < 2:                                                    # coudes arrondis
            b = b.union(cyl_dir(7.0, 9.0, tuple(q1 - n * 4.5), tuple(n)))
    return b


# ---------------------------------------------------------------------------
# LES JAMBES, LEURS BARRES ET LE MOYEU

def jambe(a):
    """(point d'articulation, direction de la jambe vers le pied, tangente, normale vers l'extérieur, longueur jusqu'au centre de l'embout)."""
    p0 = pt(JAMBE["r"], a, JAMBE["z"])
    e = dirp(a)
    p1 = e * R_PIEDS + Vector(0, 0, R_EMBOUT)
    d = (p1 - p0).normalized()
    t = dirp(a + 90)
    return p0, d, t, d.cross(t) * (1 if d.cross(t).dot(e) > 0 else -1), (p1 - p0).Length


def section_ovale(pl, large, prof, dec=0.0):
    """Contour ovale fait de quatre arcs de cercle, rétréci de dec."""
    a, b = large / 2, prof / 2
    r = 0.74 * b                                                     # petits arcs, aux deux bouts ; les grands leur sont tangents
    c, d = a - r, ((a - r) ** 2 - (b - r) ** 2) / (2 * (b - r))
    u, v = c / math.hypot(c, d), d / math.hypot(c, d)
    x, y, a, b = c + (r - dec) * u, (r - dec) * v, a - dec, b - dec
    return (cq.Workplane(pl).moveTo(-x, y).threePointArc((0, b), (x, y)).threePointArc((a, 0), (x, -y))
            .threePointArc((0, -b), (-x, -y)).threePointArc((-a, 0), (-x, y)).close())


def ovale(p0, p1, large, prof, t, e=None):
    """Tube ovale (plein si e est absent) de p0 à p1, grand axe le long de la tangente t."""
    v = p1 - p0
    pl = cq.Plane(origin=p0, xDir=t, normal=v.normalized())
    b = section_ovale(pl, large, prof).extrude(v.Length)
    return b if e is None else b.cut(section_ovale(pl, large, prof, e).extrude(v.Length))


def p_bride(a):
    """Bride bleue d'une jambe, dessinée jambe repliée (face avant ronde, à 43 mm de la colonne), puis ouverte avec la jambe autour de son axe."""
    p0, d, t, n, _l = jambe(a)
    e, lb = dirp(a), JAMBE["bride"] / 2
    demi = [(lb, 6.4), (lb, -8.5), (18.2, -9.0), (20.1, -11.0), (20.2, -14.5), (18.6, -19.5), (16.4, -22.8), (12.5, -24.6), (0, -25.6)]
    face = demi + [(-x, y) for x, y in reversed(demi[:-1])]
    pl = lambda q: cq.Plane(origin=q, xDir=e.cross(Vector(0, 0, 1)) * -1, normal=e)
    b = cq.Workplane(pl(p0 - e * 11.5)).polyline(face).close().extrude(40)
    b = b.intersect(cyl_z(2 * JAMBE["face"], 60, z=p0.z - 40)).cut(cq.Workplane(pl(p0 + e * 4.0)).center(0, 5.5).rect(25.0, 5.0).extrude(20))
    for x, inc in ((-9.4, 9.0), (0.0, 0.0), (9.4, -9.0)):            # trois rainures en éventail
        r = math.sqrt(JAMBE["face"] ** 2 - x * x) - JAMBE["r"]
        b = b.cut(cq.Workplane(pl(p0 + e * (r - 0.9))).center(x * 0.88, -15.0).transformed(rotate=(0, 0, inc)).slot2D(12.5, 3.4, 90).extrude(10))
    beta = math.degrees(math.atan2(d.dot(e), -d.z))
    axe = e.cross(Vector(0, 0, 1))                                   # tourne la verticale vers la jambe ouverte
    s = b.val()
    essais = [s.rotate(p0, p0 + axe, k * beta) for k in (-1, 1)]
    return cq.Workplane().add(max(essais, key=lambda q: q.Center().dot(e)))


def rivets(a):
    """Les deux rivets d'une barre : (côté moyeu, côté jambe). Le moyeu coulisse sur la colonne quand sa bague est desserrée : on le monte à la hauteur des
    rivets des jambes. La barre est alors à plat, et la jambe ne peut pas s'ouvrir davantage."""
    p0, d, _t, n, _l = jambe(a)
    q = p0 + d * ATTACHE["s"] - n * ATTACHE["dec"]
    return dirp(a) * MOYEU["r"] + Vector(0, 0, q.z), q


def entraxe():
    p, q = rivets(A_JAMBES[0])
    return (q - p).Length


def le_long(forme, a, cote_jambe=False):
    """Met en place une forme dessinée le long de +X depuis un rivet : celui du moyeu, ou celui de la jambe (la forme va alors vers le moyeu)."""
    p, q = rivets(a)
    return forme.rotate((0, 0, 0), (0, 0, 1), A0 - a + (180 if cote_jambe else 0)).translate(q if cote_jambe else p)


def p_demi_barre():
    """Moitié de la barre d'origine : U renversé, scié au milieu ; le rivet en x = 0, deux trous pour la rallonge."""
    b, l = BARRE, BARRE["long"] / 2 - 0.5
    u = box_span(-4.0, l, -b["large"] / 2, b["large"] / 2, -b["haut"] / 2, b["haut"] / 2).edges("|Y and <X").fillet(3.9)
    creux = b["large"] / 2 - b["e"]
    u = u.cut(box_span(-9, l + 1, -creux, creux, -b["haut"], b["haut"] / 2 - b["e"])).cut(box_span(-9, 9, -creux, creux, -b["haut"], b["haut"]))
    for x in VIS_PLAT:
        u = u.cut(cyl_z(D_VIS, 20, x, 0, -10))
    return u


def p_rallonge():
    """Plat percé de quatre trous, calé dans les deux moitiés de la barre ; x compté depuis le rivet du moyeu."""
    l, z = entraxe(), BARRE["haut"] / 2 - BARRE["e"]
    p = box_span((l - PLAT["long"]) / 2, (l + PLAT["long"]) / 2, -PLAT["large"] / 2, PLAT["large"] / 2, z - PLAT["e"], z)
    for x in VIS_PLAT:
        p = p.cut(cyl_z(D_VIS, 20, x, 0, -10)).cut(cyl_z(D_VIS, 20, l - x, 0, -10))
    return p


def p_rivet():
    r, l = BARRE["rivet"], BARRE["large"]
    return cyl_dir(r, l, (0, -l / 2, 0), (0, 1, 0)).union(cyl_dir(7.5, 1.6, (0, -l / 2 - 1.6, 0), (0, 1, 0))).union(cyl_dir(7.5, 1.6, (0, l / 2, 0), (0, 1, 0)))


def p_moyeu():
    """(corps noir avec ses trois oreilles et ses mâchoires, bague orange) : la bague serre les mâchoires sur la colonne."""
    z, (d1, d2, h), dc = rivets(A_JAMBES[0])[0].z, MOYEU["bague"], COLONNE[0]
    c = cyl_z(MOYEU["corps"], 19, z=z - 6).union(cyl_z(27, 5, z=z - 11)).union(cyl_z(30, h - 4, z=z + 13))
    for a in A_JAMBES:
        c = c.union(box_span(8, MOYEU["r"] + 5, -5.7, 5.7, z - 4.5, z + 4.5).edges("|Y and >X").fillet(4).rotate((0, 0, 0), (0, 0, 1), A0 - a))
        c = c.cut(box_span(dc / 2, 20, -3, 3, z + 18, z + 60).rotate((0, 0, 0), (0, 0, 1), A0 - a + 60))              # fentes entre les mâchoires
    b = cq.Workplane("XY", origin=(0, 0, z + 13)).circle(d2 / 2).workplane(offset=h).circle(d1 / 2).loft().cut(cyl_z(30.2, h + 2, z=z + 12))
    return c.cut(cyl_z(dc + 0.2, 80, z=z - 20)), b


def vis_d_une_barre():
    """[(pièce, distance au rivet du moyeu, hauteur au-dessus de l'axe des rivets)] : quatre vis, tête dessus, écrou frein dans le creux du U."""
    l, z = entraxe(), BARRE["haut"] / 2
    dessous = z - BARRE["e"] - PLAT["e"]
    return [(piece, x, dz) for x in (*VIS_PLAT, l - VIS_PLAT[1], l - VIS_PLAT[0])
            for piece, dz in (("Vis_M4x12_bombee", z), ("Rondelle_M4", dessous - 0.8), ("Ecrou_frein_M4", dessous - 0.8 - 5.0))]


def visserie():
    """[(pièce, repère, nom)] : les vis, rondelles et écrous des trois rallonges, en place."""
    r = []
    for i, a in enumerate(A_JAMBES, 1):
        for k, (piece, x, dz) in enumerate(vis_d_une_barre()):
            q = rivets(a)[0] + dirp(a) * x
            r.append((piece, G.trans(q.x, q.y, q.z + dz), f"{piece}_rallonge{i}_{k // 3 + 1}"))
    return r


def pieces():
    """{nom : (pièce déjà en place, couleur, matière, description)}, sans les chevauchements, qui sont retirés par enregistrer()."""
    b, r = p_niveau()
    mo, vis = p_molette()
    p = {"Manchon": (p_manchon(), NOIR, PLASTIQUE, "manchon et collerette, en haut de la colonne"), "Corps": (p_corps(), NOIR, PLASTIQUE, "corps"),
         "Niveau": (b, FIOLE, PLASTIQUE, "niveau à bulle"), "Niveau_Repere": (r, ROUGE, PLASTIQUE, "cercle du niveau"),
         "Molette": (mo, ORANGE, PLASTIQUE, "molette de blocage"), "Vis_Molette": (vis, G.COL["steel"], VISSERIE, "vis de la molette"),
         "Manivelle": (p_manivelle(), NOIR, PLASTIQUE, "manivelle, repliée")}
    dc, ec, zb = COLONNE
    p["Colonne"] = (cyl_z(dc, H_BORD - 60 - zb, z=zb).cut(cyl_z(dc - 2 * ec, 600, z=zb - 1)), ALU, ALUMINIUM, "colonne")
    moyeu, bague = p_moyeu()
    p["Moyeu"], p["Bague"] = (moyeu, NOIR, PLASTIQUE, "moyeu des barres, qui coulisse sur la colonne"), (bague, ORANGE, PLASTIQUE, "bague de serrage du moyeu")
    lt, pr = JAMBE["tube"]
    for i, a in enumerate(A_JAMBES, 1):
        p0, d, t, n, long = jambe(a)
        p[f"Charniere_{i}"] = (p_bride(a), BLEU, PLASTIQUE, "bride articulée d'une jambe")
        fin = VERROUS[0][1] - 6.0                                    # bout du tube du haut, dans son verrou
        p[f"Tube_Haut_{i}"] = (ovale(p0 + d * 20.0, p0 + d * fin, lt, pr, t, 1.0), ALU, ALUMINIUM, "tube du haut d'une jambe")
        for k, (s0, s1, large, prof) in enumerate(VERROUS, 1):
            v = ovale(p0 + d * s0, p0 + d * s1, large, prof, t).cut(ovale(p0 + d * (s0 - 1), p0 + d * (s1 + 1), TUBE_BAS[0] + 0.3, TUBE_BAS[1] + 0.3, t))
            if k == 1:
                v = v.cut(ovale(p0 + d * (s0 - 1), p0 + d * (fin + 0.2), lt + 0.3, pr + 0.3, t))
            p[f"Verrou_{i}_{k}"] = (v, BLEU, PLASTIQUE, "verrou d'une jambe")
            c, m = p0 + d * ((s0 + s1) / 2) - t * (large / 2 + 1.5) - n * 4.0, (s1 - s0) / 2 - 7.0
            p[f"Clip_{i}_{k}"] = (barre(c - d * m, c + d * m, 15.0, 6.0, n), ORANGE, PLASTIQUE, "clip d'un verrou")
        q = rivets(a)[1]
        p[f"Attache_{i}"] = (barre(p0 + d * ATTACHE["s"] - n * 8.0, q - n * 5.0, 11.4, 11.0, t), BLEU, PLASTIQUE, "attache de la barre, sur le verrou")
        for k, cote in enumerate((False, True), 1):
            p[f"Entretoise_{i}_{k}"] = (le_long(p_demi_barre(), a, cote), ALU, ALUMINIUM, "moitié d'une barre d'origine, sciée au milieu")
            p[f"Rivet_{i}_{k}"] = (le_long(p_rivet(), a, cote), GRIS, ALUMINIUM, "rivet d'origine")
        p[f"Rallonge_{i}"] = (le_long(p_rallonge(), a), ALU, ALUMINIUM, "rallonge d'une barre : plat calé dans le U")
        p[f"Tube_Bas_{i}"] = (ovale(p0 + d * (fin + 0.4), p0 + d * (long - 28.0), *TUBE_BAS, t, 1.0), ALU, ALUMINIUM, "tube du bas d'une jambe")
        emb = ovale(p0 + d * (long - 30.0), p0 + d * long, 26.0, 2 * R_EMBOUT, t)
        p[f"Embout_{i}"] = (emb.union(cq.Workplane().add(cq.Solid.makeSphere(R_EMBOUT, p0 + d * long, angleDegrees1=-90))), NOIR, PLASTIQUE, "embout d'un pied (estimé)")
    return p


# une pièce est évidée de celles qui la précèdent : pas de chevauchement
PRIORITE = ("Niveau", "Vis_Molette", "Molette", "Manchon", "Manivelle", "Clip", "Charniere", "Verrou", "Rivet", "Attache", "Entretoise", "Rallonge", "Bague", "Moyeu", "Tube_Haut", "Embout",
            "Tube_Bas", "Corps", "Colonne")


def enregistrer():
    """Pièces du trépied dans G.PARTS (« Trepied_... », déjà en place) ; renvoie leurs noms."""
    p = pieces()
    ordre = sorted(p, key=lambda n: next(i for i, k in enumerate(PRIORITE) if n.startswith(k)))
    boites, noms = {}, []
    for n in ordre:
        s = cq.Compound.makeCompound(p[n][0].vals())
        b = s.BoundingBox()
        for m, (q, c) in boites.items():
            if not (b.xmin > c.xmax or c.xmin > b.xmax or b.ymin > c.ymax or c.ymin > b.ymax or b.zmin > c.zmax or c.zmin > b.zmax):
                s = s.cut(q)
        s = max(s.Solids(), key=lambda q: q.Volume())                  # sans les éclats laissés par les découpes
        boites[n] = (s if s.isValid() else s.fix(), b)
    for n, (_w, couleur, matiere, quoi) in p.items():
        G.reg(f"Trepied_{n}", cq.Workplane().add(boites[n][0]), matiere, couleur, f"Trépied du groupe : {quoi}")
        noms.append(f"Trepied_{n}")
    for nom, forme, quoi in (("Vis_M4x12_bombee", cyl_z(7.6, 2.2).edges(">Z").fillet(1.5).union(cyl_z(4.0, 12.0, z=-12.0)), "Vis M4 x 12 à tête bombée (ISO 7380) : rallonges du trépied"),
                             ("Rondelle_M4", cyl_z(9.0, 0.8).cut(cyl_z(4.3, 2, z=-1)), "Rondelle M4 (ISO 7089)"),
                             ("Ecrou_frein_M4", cq.Workplane("XY").polygon(6, 7.0 / math.cos(math.radians(30))).extrude(5.0).cut(cyl_z(4.0, 7, z=-1)), "Écrou frein M4 (DIN 985)")):
        G.reg(nom, forme, VISSERIE, G.COL["vis" if nom.startswith("Vis") else "rondelle"], quoi)
    return noms


def main():
    noms = enregistrer()
    m = 0.0
    for n in noms:
        v = cq.Compound.makeCompound(G.PARTS[n][0].vals())
        b = v.BoundingBox()
        g = v.Volume() * G.MAT[G.PARTS[n][1]] * 1e-6
        m += g
        print(f"  {n:24s} {'valide' if v.isValid() else 'À REVOIR'} ; {len(v.Solids())} solide(s) ; {g:6.0f} g ; z de {b.zmin:.0f} à {b.zmax:.0f} mm")
    p0, d, _t, _n, long = jambe(A_JAMBES[0])
    rentre = math.hypot(R_ORIGINE - JAMBE["r"], p0.z - R_EMBOUT)
    print(f"  trépied : {m / 1000:.2f} kg d'après la CAO ; collerette à {H_COLLERETTE:.0f} mm du sol, bord du manchon à {H_BORD:.1f} ; jambes à "
          + ", ".join(f"{a:.0f}°" for a in JAMBES))
    print(f"  pieds à {R_PIEDS:.0f} mm de l'axe, {R_PIEDS * math.sqrt(3):.0f} mm entre deux pieds ; jambes ouvertes à {math.degrees(math.acos(-d.z)):.1f}° "
          f"({math.degrees(math.atan((R_ORIGINE - JAMBE['r']) / (p0.z - R_EMBOUT))):.1f}° à l'origine), tubes du bas sortis de {long - rentre:.0f} mm")
    print(f"  barres : {entraxe():.0f} mm entre rivets au lieu de {BARRE['long']:.0f} ; moyeu monté de {rivets(A_JAMBES[0])[0].z - (H_BORD - 450.0):.0f} mm")


if __name__ == "__main__":
    main()
