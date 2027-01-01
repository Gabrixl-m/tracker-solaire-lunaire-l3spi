"""
Les pièces imprimées du cas terrestre, écrites comme on les construirait dans SolidWorks : esquisse, extrusion, perçage, hélice, répétition.

Les cotes viennent toutes de scripts/generate_fourche.py : rien n'est recopié à la main. Chaque recette est reconstruite puis soustraite de la pièce
d'origine par verifier.py : il ne doit rien rester.

Repères : celui de la tête (Z = axe d'azimut, X = axe d'élévation) pour tout ce qui ne sert qu'une fois ; posées sur la même origine, ces pièces
s'assemblent toutes seules. Exceptions, pour que leurs fonctions suivent les plans de base : le fond et le mors (repère de la base, avant leur rotation de
120°), le socle (tourné de -30° : la sortie des câbles est sur X). Le berceau, la vis sans fin, la molette, la bague d'axe, les ferrures, le capteur
solaire et le support de plaque ont le repère propre où generate_fourche.py les dessine.
"""
import math
import os
import sys

import cadquery as cq
from cadquery import Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import generate_boite as BO
import generate_fourche as F
import generate_tracker as G
import generate_trepied as TR
from esquisses import Contour, Piece, V, cercle, chapelet, fente, goutte, hexagone, miroir_x, oblong, polygone, rect, rond_coupe, secteur

F.regler()
COS30 = math.cos(math.pi / 6)
Z0, Z1 = F.ZP                                 # pieds des bras et coeur de la potence : 82 et 111
D42 = 42 + G.AJ["roulement"]
M5 = lambda: V("D_percage_M5", 5.6)
M3 = lambda: V("D_percage_M3", 3.5)
ECROU_M5 = lambda: V("Ecrou_M5_sur_plats", 8.25)
R6806 = G.ROULEMENTS["6806"]


def tourner_z(angle):
    return cq.Location(Vector(0, 0, 0), Vector(0, 0, 1), angle)


def quatre(points, d):
    d = d if isinstance(d, V) else float(d)
    return [cercle(x, y, d) for x, y in points]


def rainures(xs, z0, sens):
    """Rainures en V de F.rainurer : un triangle par crête, de part et d'autre du milieu."""
    h, c = F.CRETES["h"], []
    for x in xs:
        for sg in (-1, 1):
            c.append(polygone([(sg * x - h - 0.5, z0 - sens * 0.5), (sg * x, z0 + sens * h), (sg * x + h + 0.5, z0 - sens * 0.5)]))
    return c


# ---------------------------------------------------------------------------
# AZIMUT : BASE, SOCLE, COURONNE, MOYEU, POTENCE, ÉCLISSE

def cone_manchon(z0, z1):
    """Profil (z, rayon) de F.cone_manchon."""
    m = TR.MANCHON
    r = [(m["d_bas"] + (m["d_haut"] - m["d_bas"]) * (z - F.Z_COLL) / m["h"] + F.JEU_MANCHON) / 2 for z in (z0, z1)]
    return [(z0, 0), (z0, r[0]), (z1, r[1]), (z1, 0)]


def fond():
    p = Piece("Fond_Socle", "Fond du socle, serré sur le manchon du trépied", F.p_fond, tourner_z(-F.A_BASE))
    zb, zh, zt = F.Z_COLL, F.Z_FOND, F.Z_FOND - F.EP_TOIT
    p.plus("Disque", "Z", zb, zh, cercle(0, 0, V("D_exterieur", G.SOCLE_OD)))
    p.moins("Logement du mors", "Z", zb - 1, zt, polygone(F.contour_mors(0.5)))
    p.tour_moins("Passage du manchon", "Z", cone_manchon(zb - 1, zt))
    p.moins("Gorge du manchon", "Z", zb, zb + 0.5, cercle(0, 0, 36.2))
    p.moins("Encoches des cles", "Z", zb - 1, zt, *[rect(*sorted((s * 9.6, s * 32)), F.Y_TETE, 32) for s in (-1, 1)])
    p.moins("Percages M5 du mors", "Y", F.Y_TETE + 1 - 41, F.Y_TETE + 1, *quatre([(s * F.X_SERRE, F.ZM) for s in (-1, 1)], M5()))
    p.moins("Percages M3", "Z", zb - 0.01, zb + 19.99, *quatre(F.vis_fond(), M3()))
    p.moins("Puits des tetes M3", "Z", zb - 0.01, zb - 0.01 + F.Z_FOND - 5.8 - zb, *quatre(F.vis_fond(), 6.2))
    return p


def mors():
    p = Piece("Mors_Trepied", "Mors : serre le manchon du trépied contre le fond", F.p_mors, tourner_z(-F.A_BASE))
    zb, zt, r = F.Z_COLL + 0.2, F.Z_FOND - F.EP_TOIT - 0.3, F.RONDELLE_5[0] / 2 + 0.25
    p.plus("Bloc", "Z", zb, zt, polygone(F.contour_mors()))
    p.tour_moins("Passage du manchon", "Z", cone_manchon(zb - 1, zt + 1))
    p.moins("Gorge du manchon", "Z", zb, zb + 0.5, cercle(0, 0, 36.2))
    p.moins("Percages M5", "Y", 5 - 60, 5, *quatre([(s * F.X_SERRE, F.ZM) for s in (-1, 1)], M5()))
    p.moins("Fentes des rondelles", "Y", F.Y_ECROU - 1.2, F.Y_ECROU, *[rect(*sorted((s * (F.X_SERRE - r), s * 30)), zb - 1, F.ZM + r) for s in (-1, 1)])
    p.moins("Fentes des ecrous M5", "Y", F.Y_ECROU - 6.2, F.Y_ECROU, *[rect(s * F.X_SERRE - 4.15, s * F.X_SERRE + 4.15, zb - 1, F.ZM + 4.9) for s in (-1, 1)])
    return p


def socle():
    p = Piece("Socle", "Socle, roulements d'azimut écartés", F.p_socle, tourner_z(-G.P["phi_box"]))
    od, idia, zb, zc, be, zr = G.SOCLE_OD, G.SOCLE_ID, F.Z_FOND, F.Z_BAS - 7, R6806["be"], F.Z_BAS
    ext, log, bague = V("D_exterieur", od), V("D_logement_6806", D42), V("D_appui_bague", be)
    p.plus("Paroi", "Z", zb, 59, cercle(0, 0, ext), cercle(0, 0, V("D_interieur", idia)))
    p.plus("Dessus", "Z", 59, F.Z_SOCLE, cercle(0, 0, ext))
    p.plus("Fourreau", "Z", zr, 59, cercle(0, 0, 50), cercle(0, 0, log))
    p.plus("Entretoise des 6806", "Z", zr + 7, 58, cercle(0, 0, D42 + 0.5), cercle(0, 0, bague))
    p.plus("Nervure", "Z", zr, 60, rect(24.5, idia / 2 + 0.5, -2, 2))
    p.repeter("Nervures x6", "Z", ["Nervure"], 6, 60)
    p.tour_plus("Cone sous le fourreau", "Z", [(zc, idia / 2), (zc, idia / 2 + 0.25), (zc + 7, idia / 2 + 0.25), (zc + 7, 21.0)])
    a = math.radians(F.A_VIS_FOND[0] + F.A_BASE - G.P["phi_box"])                      # les trois piliers : à 180°, 274° et 86°, soit 180° et ± 94°
    assert abs(math.cos(a) + 1) < 1e-12 and {round((x - F.A_VIS_FOND[0]) % 360) for x in F.A_VIS_FOND} == {0, 94, 266}
    x0, x1 = -F.R_VIS_FOND, -29.0                                                     # le pilier finit dans l'épaisseur de la paroi
    p.plus("Pilier", "Z", zb, zc + 0.5, Contour([("A", (x0, -4.5), (x0, 4.5), (x0, 0.0), 1), ("L", (x0, 4.5), (x1, 4.5)), ("L", (x1, 4.5), (x1, -4.5)), ("L", (x1, -4.5), (x0, -4.5))],
                                                [("Diametre", "D", ("0c",), 9.0)]))
    p.repeter("Pilier a plus 94 degres", "Z", ["Pilier"], 2, 94)
    p.repeter("Pilier a moins 94 degres", "Z", ["Pilier"], 2, -94)
    p.moins("Logement du 6806 haut", "Z", 58, 66, cercle(0, 0, log))
    l, h = F.L_ENCOCHE / 2, zc - zb - 0.6
    p.moins("Sortie des cables", "X", idia / 2 - 4, idia / 2 + 8, polygone([(-l, zb - 1), (l, zb - 1), (l, zb), (l - h, zb + h), (h - l, zb + h), (-l, zb)]))
    fentes = []
    for da in (-42, 42):                                                               # deux fentes d'attache des câbles
        t = math.radians(da)
        fentes.append(polygone([(x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t)) for x, y in ((idia / 2 - 3, -1.6), (od, -1.6), (od, 1.6), (idia / 2 - 3, 1.6))]))
    p.moins("Fentes pour attacher les cables", "Z", zb + 2.5, zb + 8, *fentes)
    z = zb + F.PEAU_M3[0]
    p.moins("Percage M3 du fond", "Z", zb, zb + 8.2, cercle(x0, 0, M3()))
    p.moins("Fente pour ecrou M3 du fond", "Z", z, z + F.H_FENTE_M3, rect(-40, x0 + 3.3, -2.85, 2.85, H=V("Ecrou_M3_largeur", 5.7)))
    p.repeter("Vis du fond a plus 94 degres", "Z", ["Percage M3 du fond", "Fente pour ecrou M3 du fond"], 2, 94)
    p.repeter("Vis du fond a moins 94 degres", "Z", ["Percage M3 du fond", "Fente pour ecrou M3 du fond"], 2, -94)
    r, z = 27.0, F.Z_SOCLE - F.PEAU_M3[1] - F.H_FENTE_M3                               # vis de la couronne : à 90°, 210° et 330° dans ce repère
    p.plus("Table pour ecrou", "Z", 55.0, 59.5, rect(-4.5, 4.5, 24.5, idia / 2 + 0.5))
    p.repeter("Tables pour ecrous x3", "Z", ["Table pour ecrou"], 3, 120)
    p.moins("Percage M3 de la couronne", "Z", 54.0, F.Z_SOCLE + 1, cercle(0, r, M3()))
    p.moins("Fente pour ecrou M3 de la couronne", "Z", z, z + F.H_FENTE_M3, rect(-2.85, 2.85, r - 3.3, 40, L=V("Ecrou_M3_largeur", 5.7)))
    p.repeter("Vis de la couronne x3", "Z", ["Percage M3 de la couronne", "Fente pour ecrou M3 de la couronne"], 3, 120)
    return p


def section_creux(h, zm, k):
    """Contour du creux k (entre les dents k et k + 1) à la cote h, la vis étant à la cote zm : les sections de F.creux_dent."""
    rayons = (F.FOND, F.FOND + F.CHANF, (F.FOND + F.CHANF + F.RT + 0.3) / 2, F.RT + 0.3)
    rho, g, d = F.bords_creux(h - zm, rho_j=rayons)
    g[0], d[0] = g[0] - F.CHANF / F.FOND, d[0] - F.CHANF / F.FOND
    t = 2 * math.pi / F.ZR * (k + 0.5)
    pts = [(q, t - a) for q, a in zip(rho, g)] + [(q, t + a) for q, a in zip(rho[::-1], d[::-1])]
    return [(q * math.cos(a), q * math.sin(a)) for q, a in pts]


def creux(p, axe, zm, bas, haut, k, lieu=None):
    """Creux entre deux dents : lissage à travers trois sections, comme F.creux_dent. lieu : place du plan de la roue, si son axe n'est pas Z."""
    lieu = lieu or cq.Location()

    def forme():
        c = F.creux_dent(zm, bas, haut).rotate(Vector(0, 0, 0), Vector(0, 0, 1), 360.0 / F.ZR * (k + 0.5))
        return [c.moved(lieu)]
    dx = lieu.toTuple()[0]["XYZ".index(axe)]
    p.creux_lisse("Creux entre deux dents", axe, [(h + dx, section_creux(h, zm, k)) for h in (bas, (bas + haut) / 2, haut)], forme)


def couronne():
    p = Piece("Couronne_Azimut", "Couronne d'azimut, 132 dents", F.p_couronne)
    z0, z1 = F.Z_SOCLE, F.ZA + F.E_SECT / 2
    p.plus("Roue lisse", "Z", z0, z1, cercle(0, 0, V("D_tete_des_dents", 2 * F.RT)), cercle(0, 0, 108))
    creux(p, "Z", F.ZA, z0 - 0.5, z1 + 0.5, 0)
    p.repeter("Denture x132", "Z", ["Creux entre deux dents"], F.ZR, 360.0 / F.ZR)
    p.plus("Voile", "Z", z0, F.Z_VOILE, cercle(0, 0, 109), cercle(0, 0, R6806["be"]))
    p.moins("Centrage sur le 6806", "Z", z0, 65.1, cercle(0, 0, D42))
    p.moins("Gorge", "Z", F.Z_VOILE - F.GORGE[2], F.Z_VOILE - F.GORGE[2] + 5, cercle(0, 0, 2 * F.GORGE[1]), cercle(0, 0, 2 * F.GORGE[0]))
    p.moins("Percage M3", "Z", 63, 71, cercle(27.0, 0, M3()))
    p.moins("Lamage M3", "Z", F.Z_VOILE - F.TETE_M3, F.Z_VOILE - F.TETE_M3 + 5, cercle(27.0, 0, 6.4))
    p.repeter("Vis M3 x3", "Z", ["Percage M3", "Lamage M3"], 3, 120)
    p.plus("Ergot de butee", "Z", F.Z_VOILE - 1, F.ZA + 2.5, rect(-4, 4, -54.5, -(F.R_BRIDE + 1.2)))
    p.plus("Renfort pour aimant", "Z", F.Z_VOILE - 1, z1, rect(-4, 4, -54.5, -53.5))
    p.moins("Logement pour aimant", "Z", z1 - 2.6, z1 + 0.4, cercle(0, -F.R_AIMANT, 5.1))
    return p


def moyeu():
    p = Piece("Moyeu", "Moyeu d'azimut", F.p_moyeu)
    zt = F.Z_BAS - F.JEU_6806
    p.plus("Tube", "Z", zt, Z0, cercle(0, 0, V("D_tube", 30 + G.AJ["moyeu"])))
    p.plus("Epaulement du 6806", "Z", 65, 67, cercle(0, 0, R6806["bi"]))
    p.plus("Bride", "Z", Z0 - 11, Z0, cercle(0, 0, V("D_bride", 2 * F.R_BRIDE)), ep=V("Ep_bride", 11.0))
    p.plus("Ergot de butee", "Z", Z0 - 11, Z0, rect(-4, 4, F.R_BRIDE - 2, F.R_ERGOT), ep=V("Ep_bride", 11.0))
    p.moins("Passage du boulon M8", "Z", 20, 100, cercle(0, 0, V("D_percage_M8", F.D_M8)))
    p.moins("Percages M5", "Z", Z0 - 12, Z0 + 2, *quatre(F.TROUS_PIED, M5()))
    p.moins("Logements des ecrous M5", "Z", Z0 - 12, Z0 - 12 + 6.6, *[hexagone(x, y, ECROU_M5(), "u") for x, y in F.TROUS_PIED])
    p.moins("Rainures des bras", "Y", -60, 60, *rainures(F.CRETES["bas"], Z0, -1))
    p.moins("Rainures de la potence", "Y", -24.3, 20.3, *rainures(F.CRETES["potence"], Z0, -1))
    return p


def bague_moyeu():
    p = Piece("Bague_Moyeu", "Bague d'arrêt du moyeu", F.p_bague_moyeu)
    z = F.Z_BAS - F.JEU_6806
    ep = V("Ep_bague", F.EP_BAGUE)
    p.plus("Bague", "Z", z - F.EP_BAGUE, z, cercle(0, 0, V("D_exterieur", R6806["bi"])), ep=ep)
    p.moins("Passage du boulon M8", "Z", z - F.EP_BAGUE - 1, z + 1, cercle(0, 0, V("D_percage_M8", F.D_M8)))
    return p


def potence():
    p = Piece("Potence", "Coeur et potence d'azimut", F.p_potence)
    z0, z1 = Z0, Z1 - F.ECLISSE["ep"]
    p.plus("Poutre", "Z", z0, z1, rect(-20, 20, F.Y_POT, 20, L=V("Largeur_du_tenon", 40)), ep=V("Hauteur_du_tenon", 20))
    for nom, z, s in (("Cretes du dessous", z0, -1), ("Cretes du dessus", z1, 1)):
        p.plus(nom, "Y", -24, 20, *[polygone(F.crete(sg * x, z, s)) for x in F.CRETES["potence"] for sg in (-1, 1)])
    p.moins("Passage du boulon M8", "Z", z0 - 5, z0 + 35, cercle(0, 0, V("D_percage_M8", F.D_M8)))
    p.moins("Puits pour ecrou M8", "Z", F.Z_SERRE, F.Z_SERRE + 40, goutte(0, 0, 26.0, "+u"))
    p.moins("Logement du capteur Hall", "Z", z0 - 1, z0 + 2.2, rect(-2.4, 2.4, -F.R_HALL - 3, -24))
    trous = [(x, -F.C + v) for x, v in F.V_M5]
    p.moins("Percages M5 du berceau", "Z", z0 - 1, z0 + 29, *quatre(trous, M5()))
    p.moins("Logements des ecrous M5", "Z", z0 - 1, z0 + 6, *[hexagone(x, y, ECROU_M5(), "v") for x, y in trous])
    return p


def eclisse():
    p = Piece("Eclisse", "Éclisse : relie les deux pieds des bras", F.p_eclisse)
    d, z0, z1 = F.ECLISSE["demi"], Z1 - F.ECLISSE["ep"], Z1
    lam = z1 - F.ECLISSE["lamage"]
    p.plus("Plaque", "Z", z0, z1, rect(-d, d, -20, 20, 3), ep=V("Ep_eclisse", F.ECLISSE["ep"]))
    p.moins("Chanfreins", "Y", -21, 21, *[polygone([(s * (d - 2.8), z0 - 0.5), (s * (d + 0.5), z0 + 2.8), (s * (d + 0.5), z0 - 0.5)]) for s in (-1, 1)])
    p.moins("Rainures en V", "Y", -60, 60, *rainures(F.CRETES["haut"] + F.CRETES["potence"], z0, 1))
    p.moins("Percages M5", "Z", z0 - 5, z0 + 15, *quatre(F.TROUS_PIED, M5()))
    p.moins("Lamages des tetes M5", "Z", lam, lam + 5, *quatre(F.TROUS_PIED, V("D_lamage_M5", 15.6)))
    p.moins("Lamages ouverts sur le bord", "Z", lam, z1 + 1, *[rect(x - 7.8, x + 7.8, *sorted((y, math.copysign(21.0, y))), L=V("D_lamage_M5", 15.6)) for x, y in F.TROUS_PIED])
    return p


# ---------------------------------------------------------------------------
# BRAS, CONSOLES, PALIER, FERRURES

def bras_dessine(sg):
    """Le bras du côté x > 0 (le gauche en est l'image dans un miroir)."""
    xe = F.XD + 10 if sg > 0 else -(F.XG - 10)
    xc, xb, ze, xf = xe - 20.0, 20.1, Z1 - F.ECLISSE["ep"], F.ECLISSE["demi"] + 0.2
    p = Piece("Bras_Droit", "Bras droit, caisson en L", lambda: F.p_bras(1))
    pts = [(xb, Z0)] + [q for x in F.CRETES["bas"] for q in F.crete(x, Z0, -1)] + [(xe, Z0), (xe, F.H_PROF), (xc, F.H_PROF), (xc, F.Z_GENOU), (F.X_GENOU, Z1),
           (xf, Z1), (xf, ze + 2), (xf - 2, ze)] + [q for x in reversed(F.CRETES["haut"]) for q in reversed(F.crete(x, ze, 1))] + [(xb, ze)]
    p.plus("Bras en L", "Y", -20, 20, polygone(pts, {pts.index((F.X_GENOU, Z1)): 10, pts.index((xe, Z0)): 6}), ep=V("Largeur_du_bras", 40))
    p.moins("Percages M5 du pied", "Z", Z0 - 5, Z0 + 35, *quatre([(x, y) for x, y in F.TROUS_PIED if x > 0], M5()))
    tenon(p, xc, sg, sg > 0)
    if sg > 0:
        p.moins("Degagement de la vis du fin de course", "Y", -21, -18.5, cercle(F.XD - 5.0, F.ZT + F.Z_VIS_FDC, 4.5))
    x, z, (y0, y1, q, r) = F.X_VIS_BRAS, F.Z_VIS_BRAS, F.RAINURE
    p.moins("Percage M5 de la console", "Y", -21, -7, cercle(x, z, M5()))
    p.moins("Fente pour ecrou de la console", "Y", -15.4, -10.0, rect(x - 4.1, x + 4.1, Z0 - 1, z + 4.75))
    p.moins("Encoche du crochet", "X", F.X_CONSOLE[0] - 0.5, F.X_CONSOLE[3] + 0.5,
            polygone([(-21, Z1 + 1), (-21, Z1 - q), (y0, Z1 - q), (y0, Z1 - r), (y1, Z1 - r), (y1 + r, Z1), (y1 + r, Z1 + 1)]))
    return p


def tenon(p, xc, sg, bloc):
    """F.percer_tenon : boulons du palier, et du berceau si bloc."""
    trous = [(sg * y, F.ZT + z) for y, z in F.VIS_PALIER]
    p.moins("Percages M5 du palier", "X", xc - 5, xc + 35, *quatre(trous, M5()))
    p.moins("Logements des ecrous du palier", "X", xc - 1, xc + 6, *[hexagone(y, z, ECROU_M5(), "v") for y, z in trous])
    if bloc:
        trous = [(x, F.ZT - F.C + v) for x, v in F.V_M5]
        p.moins("Percages M5 du berceau", "X", xc - 5, xc + 35, *quatre(trous, M5()))
        p.moins("Logements des ecrous du berceau", "X", xc - 1, xc + 6, *[hexagone(y, z, ECROU_M5(), "v") for y, z in trous])


def bras_droit():
    return bras_dessine(1)


def bras_gauche():
    return miroir_x(bras_dessine(-1), "Bras_Gauche", "Bras gauche, caisson en L", lambda: F.p_bras(-1))


def console_droite():
    p = Piece("Console_Boite_Droite", "Console droite de la boîte électronique", lambda: F.p_console(1))
    yb, zb, dz = F.Y_BOITE, F.Z_BOITE + BO.VIS_FOND[1], 12.0
    bas, haut, bout = F.Z_BOITE - BO.FOND[1] / 2 - 1.0, zb + dz, yb - 64.0
    y0, y1, q, r = F.RAINURE
    dos = [(-20, Z0), (-20, Z1 - q + 0.2), (y0 + 0.2, Z1 - q + 0.2), (y0 + 0.2, Z1 - r + 0.3), (y1 - 0.3, Z1 - r + 0.3), (y1 - 0.3, Z1),
           (-37.2, Z1), (-40.2, Z1 + 3), (-40.2, 139), (-37, 142.2), (-37, haut - 4), (-41, haut), (yb, haut)]
    semelle = [(yb, bas), (bout, bas - 64.0 * math.tan(math.radians(BO.DEPOUILLE)))]
    joue = [(yb, 174), (-58, 148), (-66, 132), (bout, 121)]
    dessous, ame = [(bout, 110), (-104, 105), (-43, 105), (-43, Z0)], [(bout, 108), (-86, 90), (-60, Z0)]
    x0, x1, x2, x3 = F.X_CONSOLE
    p.plus("Dos et semelle", "X", x0, x1, polygone(dos + semelle + dessous))
    p.plus("Ame sous la semelle", "X", x1, x2, polygone(dos + semelle + ame))
    p.plus("Joue", "X", x2, x3, polygone(dos + joue + ame))
    x, z = F.X_VIS_BRAS, F.Z_VIS_BRAS
    p.moins("Percage M5 du bras", "Y", -49, -19, goutte(x, z, M5(), "-u"))
    p.moins("Puits de la tete M5", "Y", -50, -33, goutte(x, z, 16.0, "-u"))
    x = BO.VIS_FOND[0]
    p.moins("Percage M5 de la boite", "Y", -50, -20, cercle(x, zb, M5()))
    p.moins("Logement pour ecrou de la boite", "Y", yb + 6, yb + 18, hexagone(x, zb, ECROU_M5(), "u"))
    return p


def console_gauche():
    return miroir_x(console_droite(), "Console_Boite_Gauche", "Console gauche de la boîte électronique", lambda: F.p_console(-1))


def palier_axe():
    p = Piece("Palier_Axe", "Palier de l'axe d'élévation (le même des deux côtés)", F.p_palier_axe)
    zt, h = F.ZT, F.H_PROF
    x0, xl, x1 = F.XD - 10.5, F.XD - 10.0, F.XD + 15.1
    p.plus("Corps", "X", x0, x1, polygone([(-25.2, h), (25.2, h), (25.2, zt - 11), (13.1, zt + 8.24), (-13.1, zt + 8.24), (-25.2, zt - 11)]))
    p.plus("Bossage du 608", "X", x0, x1, cercle(0, zt, 31))
    p.plus("Jupe exterieure", "X", F.XD + 10.1, x1, rect(-25.2, 25.2, zt - F.Z_JUPE, h + 1))
    p.plus("Joues", "X", xl, x1, *[rect(*sorted((s * 20.15, s * 25.2)), zt - F.Z_JUPE, h + 1) for s in (-1, 1)])
    d, r = F.L_DOIGT, F.R_DOIGT
    p.plus("Doigt de butee", "X", x0, x1, rect(-d, d, zt + 10, zt + r + 5))
    p.plus("Bout du doigt", "X", F.XS - F.E_SECT / 2 + 1.0, x0 + 0.1, rect(-d, d, zt + 20.5, zt + r + 5))
    xf = x0 - 1.0 + F.R608["B"] + 0.1
    xe, rl = xf + F.LEVRE, F.D_LEVRE / 2
    p.moins("Logement du 608", "X", x0 - 1, xf, cercle(0, zt, V("D_logement_608", F.D608)))
    p.moins("Trou de la levre", "X", xf - 1, xe + 1, cercle(0, zt, V("D_levre", F.D_LEVRE)))
    p.moins("Logement pour bague et ecrou M8", "X", xe, xe + 40, cercle(0, zt, 25.0))
    p.moins("Pontage premiere couche", "X", xe - 0.25, xe + 0.1, rond_coupe(0, zt, 25.0, rl, "Largeur"))
    p.moins("Pontage deuxieme couche", "X", xe - 0.5, xe - 0.2, rect(-rl, rl, zt - rl, zt + rl))
    p.moins("Percages M5", "X", F.XD + 9, F.XD + 17, *quatre([(y, zt + z) for y, z in F.VIS_PALIER], M5()))
    xv, zv = F.XD - 5.0, zt + F.Z_VIS_FDC
    p.moins("Percage M3 du fin de course", "Y", -26, -18, cercle(xv, zv, M3()))
    p.moins("Logement pour ecrou M3", "Y", -19.0 - 3.75, -19.0, hexagone(xv, zv, 5.75, "u"))
    p.plus("Nervure de soutien", "Z", zv - 12, zv + 12, polygone([(xv + 5.2, -25.0), (xv + 5.2, -26.7), (xv + 6.6, -26.7), (xv + 8.3, -25.0)]))
    return p


def bague_axe():
    p = Piece("Bague_Axe", "Bague de l'axe d'élévation", F.p_bague_axe)
    L = F.LEVRE + F.GARDE_LEVRE
    p.plus("Fut", "X", 0, L, cercle(0, 0, V("D_fut", 12.0)), ep=V("Longueur_du_fut", L))
    p.plus("Collerette", "X", L, L + 3, cercle(0, 0, V("D_collerette", 23.0)))
    p.moins("Passage de la vis M8", "X", -1, 19, cercle(0, 0, V("D_percage_M8", 8.3)))
    return p


def percer_ferrure(p, sg, ep):
    """F.percer_ferrure."""
    def moins(nom, a, b, *c):
        p.moins(nom, "X", *sorted((sg * a, sg * b)), *c)
    y0, z0, hw = -F.AX[0], -F.AX[1], F.HW
    moins("Passage de la vis M8", hw - 1, hw + ep + 1, cercle(0, 0, V("D_percage_M8", 8.3)))
    moins("Logement de la tete M8", hw - 1, hw + 5.6, hexagone(0, 0, V("Tete_M8_sur_plats", 13.3), "u"))
    moins("Gorge devant le 608", hw + ep - F.GORGE_608, hw + ep, cercle(0, 0, 23.5), cercle(0, 0, 12.0))
    trous = [(y0 + y, z0 + z) for y, z in F.VIS_FERR[sg]]
    moins("Percages M3 du cadre", hw - 1.25, hw + 7.25, *quatre(trous, M3()))
    moins("Lamages M3 du cadre", hw + 7.0, hw + ep + 1, *quatre(trous, 6.3))


def base_ferrure(p, sg, ep):
    y0, z0 = -F.AX[0], -F.AX[1]
    a, b = sorted((sg * F.HW, sg * (F.HW + ep)))
    p.plus("Plaque contre le cadre", "X", a, b, rect(y0 - 22, y0 + 22, z0 - 14.5, z0 + 14.5, 4))
    p.plus("Moyeu du pivot", "X", a, b, cercle(0, 0, 34))


def ferrure_gauche():
    p = Piece("Ferrure_Gauche", "Ferrure gauche", F.p_ferrure_gauche)
    base_ferrure(p, -1, F.E_GAUCHE)
    percer_ferrure(p, -1, F.E_GAUCHE)
    return p


def ferrure_secteur():
    p = Piece("Ferrure_Secteur", "Ferrure droite et secteur d'élévation", F.p_ferrure_secteur)
    e, pas = F.E_SECT / 2, 360.0 / F.ZR
    a, b = F.XS - e, F.XS + e
    k0, k1 = math.ceil(F.PHI_DENTS[0] / pas) - 1, math.floor(F.PHI_DENTS[1] / pas) + 1
    lieu = cq.Location(cq.Plane(origin=(F.XS, 0, 0), xDir=(0, 1, 0), normal=(1, 0, 0)))
    ep = V("Ep_secteur", F.E_SECT)
    p.plus("Secteur lisse", "X", a, b, secteur(V("R_tete_des_dents", F.RT), *F.PHI_DENTS), ep=ep)
    creux(p, "X", 0.0, -e - 0.5, e + 0.5, k0, lieu)
    p.repeter("Denture", "X", ["Creux entre deux dents"], k1 - k0, pas)
    p.plus("Piste du fin de course", "X", a, b, secteur(F.R_PISTE, F.PHI_PISTE, F.PHI_DENTS[0] + 3.5), ep=ep)
    p.plus("Disque central", "X", a, b, cercle(0, 0, 38), ep=ep)
    p.plus("Elargissement du disque", "X", a, b, polygone([(0, 0)] + [(25 * math.cos(math.radians(t)), 25 * math.sin(math.radians(t))) for t in range(212, 262, 6)]), ep=ep)
    p.moins("Allegements", "X", a - 1, b + 1, *[cercle(40.0 * math.cos(math.radians(t)), 40.0 * math.sin(math.radians(t)), 15) for t in (-6.0, -32.0, -59.0, -85.0)])
    for nom, el, sg in (("Ergot de butee basse", F.EL_BUTEES[0], -1), ("Ergot de butee haute", F.EL_BUTEES[1], 1)):
        t = math.radians(90.0 - el)
        pts = [(sg * F.L_DOIGT, 11.0), (sg * F.L_DOIGT, F.R_DOIGT + 4.5), (sg * (F.L_DOIGT + 7.0), F.R_DOIGT + 4.5), (sg * (F.L_DOIGT + 15.0), 13.0)]
        p.plus(nom, "X", a, b, polygone([(y * math.cos(t) - z * math.sin(t), y * math.sin(t) + z * math.cos(t)) for y, z in pts]), ep=ep)
    q, t = F.FICELLE[0], math.radians(F.FICELLE[1])
    p.moins("Trou de la ficelle", "X", a - 1, b + 1, cercle(q * math.cos(t), q * math.sin(t), 3.2))
    base_ferrure(p, 1, F.E_BASE)
    percer_ferrure(p, 1, F.E_BASE + F.E_SECT)
    return p


# ---------------------------------------------------------------------------
# ENTRAÎNEMENT : BERCEAU, VIS SANS FIN, MOLETTE

def berceau():
    p = Piece("Berceau", "Berceau : bloc d'entraînement (le même pour les deux axes)", F.p_berceau)
    u0, u1, v0, v1, d = F.U0, F.U1, F.V0, F.V1, F.D_PROF
    p.plus("Bloc", "Y", v0, v1, rect(-u1, u1, F.W_INT, F.W_EXT, 3))
    p.moins("Passage du tenon", "Y", v0 - 1, v1 + 1, rect(-20.15, 20.15, d - 10.1, F.W_EXT - 5, L=V("Largeur_du_tenon", 40.3)))
    p.moins("Place de la vis et de la roue", "Y", v0 + 5, v1 + 1, rect(-20.15, 20.15, F.W_INT - 1, d - 9, L=V("Largeur_du_tenon", 40.3)))
    p.moins("Passage des epaulements", "X", -u0, u0, fente(F.D_EPAUL + 3.2, 0, 60))
    for nom, s in (("cote moteur", -1), ("cote molette", 1)):
        p.moins(f"Logement du 6800 {nom}", "X", *sorted((s * (u0 - 0.5), s * (u0 + F.R6800["B"] + F.JEU_LONG))), fente(V("D_logement_6800", F.D6800), 0, 60))
        p.moins(f"Levre {nom}", "X", *sorted((s * u0, s * (u1 + 1))), fente(V("D_levre", 16.0), 0, 60))
    p.moins("Passage de la roue", "Z", 6.5 - 30, 6.5, cercle(0, F.C, 2 * (F.RT + 1.3)))
    vis = F.oreilles()
    p.moins("Percages M3 du moteur", "X", -u1 - 0.5, -u1 + 12, *quatre(vis, M3()))
    for nom, (y, z), vers in (("dessus", vis[0], v1 + 1), ("dessous", vis[1], v0 - 1)):
        p.moins(f"Fente pour ecrou M3 par le {nom}", "X", F.U_MOT + 6.4, F.U_MOT + 9.0, rect(*sorted((y - math.copysign(3.25, vers), vers)), z - 2.9, z + 2.9, H=V("Ecrou_M3_largeur", 5.8)))
    p.moins("Lumieres de reglage M5", "Z", F.W_EXT - 6, F.W_EXT + 1, *[oblong(x, y, M5(), 2.0, "v") for x, y in F.V_M5])
    return p


X_VERS = cq.Location(Vector(0, 0, 0), Vector(0, 1, 0), 90)      # +Z -> +X


def filet(depart, hauteur, pas, r, prof, creux=None):
    """Le filet plein, balayé le long de son hélice, tourné sur l'axe X (comme dans F.p_vis_sans_fin). creux : (x0, x1) d'un filet intérieur ; son outil est
    alors fondu avec l'âme, déjà enlevée : même résultat, et un calcul plus sûr ici."""
    def forme():
        h = cq.Wire.makeHelix(pitch=pas, height=hauteur, radius=r, center=Vector(0, 0, depart))
        s = cq.Workplane("XZ").polyline([(q, x) for x, q in prof]).close().sweep(cq.Workplane().add(h), isFrenet=True)
        if creux:
            s = F.cyl_z(2 * r, hauteur + 4 * pas, z=depart - 2 * pas).union(s).intersect(F.cyl_z(4 * r, creux[1] - creux[0], z=creux[0]))
        return [s.val().moved(X_VERS)]
    return forme


def vis_sans_fin():
    p = Piece("Vis_Sans_Fin", "Vis sans fin imprimée, un filet au pas de 3 (la même pour les deux axes)", F.p_vis_sans_fin)
    b, pb, pas, fil, rc, rf, rp_, m = F.BOUT, F.BOUT["pas"], F.PAS, F.FILET, F.RC_V, F.RF_V, F.RP_V, G.MOT_28
    # filet du bout libre, puis son chanfrein d'entrée : rien d'autre n'existe encore, la coupe ne touche que lui
    r, plat = b["d"] / 2, (pb / 2 - b["creux"]) / 2
    rb, d0, w, h = r - b["creux"], b["x0"] - 2 * pb, plat + b["creux"] + 0.1, b["x1"] - b["x0"] + 4 * pb
    prof = [(d0 - w, rb - 0.1), (d0 - plat, r), (d0 + plat, r), (d0 + w, rb - 0.1)]
    p.plus("Ame du filet de la molette", "X", d0 - 2 * pb, d0 + h + 2 * pb, cercle(0, 0, 2 * rb))
    p.filet("Filet de la molette", 1, d0, h, pb, rb, prof, filet(d0, h, pb, rb, prof))
    x0, x1, g, d = b["x0"], b["x1"], d0 - 2 * pb - 1, d0 + h + 2 * pb + 1
    p.tour_moins("Bouts et chanfreins du filet", "X", [(g, 0), (g, 6), (x0 + 0.85 + 6 - r, 6), (x0, r - 0.85), (x0, 0)], [(x1, 0), (x1, r - 1.0), (x1 - 1.0 - 6 + r, 6), (d, 6), (d, 0)])
    # filet de la vis sans fin, coupé net aux deux bouts
    ta, larg, z0 = math.tan(F.ALPHA), pas / 2, -fil - 2 * pas
    w0, w1 = larg / 2 + ta * (rp_ - rf + 0.3), larg / 2 - ta * (rc - rp_)
    prof = [(z0 - w0, rf - 0.3), (z0 - w1, rc), (z0 + w1, rc), (z0 + w0, rf - 0.3)]
    p.plus("Ame du filet", "X", z0 - 2, -(z0 - 2), cercle(0, 0, V("D_fond_de_filet", 2 * rf)))
    p.filet("Filet au pas de 3", 1, z0, 2 * fil + 4 * pas, pas, rf, prof, filet(z0, 2 * fil + 4 * pas, pas, rf, prof))
    for nom, s in (("cote moteur", -1), ("cote molette", 1)):
        p.moins(f"Coupe du filet {nom}", "X", *sorted((s * fil, s * (2 - z0 + 1.5))), cercle(0, 0, 3 * rc))
    re, rq, xa, xb = F.D_EPAUL / 2, F.D_PORTEE / 2, F.U1 - m["boss_h"] - 0.5, F.U0 + F.R6800["B"] - 0.3
    for nom, s, bout in (("cote moteur", -1, xa), ("cote molette", 1, xb)):
        p.tour_plus(f"Epaulement et portee {nom}", "X", [(s * fil, 0), (s * fil, rf), (s * (fil + 3.5), re), (s * F.U0, re), (s * F.U0, rq + F.CONE), (s * (F.U0 + F.CONE), rq),
                                                          (s * (bout - 0.5), rq), (s * bout, rq - 0.5), (s * bout, 0)])
    rd, plat, fin = 2.5 + F.JEU_ARBRE / 2, (m["meplat"] + F.JEU_ARBRE) / 2, F.U1 - m["arbre"] - 0.7
    dd = V("D_douille", 2 * rd)
    p.moins("Douille ronde du moteur", "X", -xa, -F.U1 + m["arbre"] - m["l_meplat"] + F.FOND_ROND, cercle(0, 0, dd))
    p.moins("Douille a meplats du moteur", "X", -xa, -fin, rond_coupe(0, 0, dd, plat))
    p.tour_moins("Entree conique de la douille", "X", [(-xa, 0), (-xa, rd + 0.6), (-xa + 0.6, rd), (-xa + 0.6, 0)])
    p.plus("Col du filet de la molette", "X", xb - 0.5, x0 + 0.5, cercle(0, 0, 2 * rb))
    p.moins("Trou de la tige de 4 mm", "X", F.COEUR["fond"], x1 + 1, cercle(0, 0, V("D_trou_de_la_tige", F.COEUR["trou"])))
    return p


def molette():
    p = Piece("Molette_Vis", "Molette du bout de la vis sans fin", F.p_molette)
    q, b, x0, fond = F.MOLETTE, F.BOUT, F.U0 + F.R6800["B"], F.BOUT["x1"] + 0.5
    rg, rb, x1, e = q["d"] / 2, q["bord"] / 2, F.U1 + 0.8, F.D_EPAUL / 2
    p.tour_plus("Corps creux", "X", [(x0, 0), (x0, e), (x0 + 0.5, e), (x0 + 0.5, q["moyeu"] / 2), (x1, q["moyeu"] / 2), (x1, rb), (x1 + 1.0, rb), (x1 + 2.5, rg), (fond, rg), (fond, 0)])
    pb = b["pas"]                                                     # filet intérieur : il traverse ce corps ; le fond est ajouté après
    r, plat = (b["d"] + b["jeu"]) / 2, (pb / 2 - b["creux"]) / 2
    rf, d0, w, h = r - b["creux"], b["x0"] - 2 * pb, plat + b["creux"] + 0.1, b["x1"] - b["x0"] + 4 * pb
    prof = [(d0 - w, rf - 0.1), (d0 - plat, r), (d0 + plat, r), (d0 + w, rf - 0.1)]
    p.moins("Trou du filet", "X", x0 - 0.5, fond + 1, cercle(0, 0, 2 * rf))
    p.filet("Filet interieur", -1, d0, h, pb, rf, prof, filet(d0, h, pb, rf, prof, (x0 - 0.5, fond + 1)))
    ro = (b["d"] + b["jeu"]) / 2
    p.tour_moins("Entree conique", "X", [(x0 - 0.02, 0), (x0 - 0.02, ro + 0.12), (x0 + 0.93, ro - 0.83), (x0 + 0.93, 0)])
    p.tour_plus("Fond et deuxieme bord", "X", [(fond, 0), (fond, rg), (q["bout"] - 2.5, rg), (q["bout"] - 1.0, rb), (q["bout"], rb), (q["bout"], 0)])
    p.moins("Cran pour les doigts", "X", x0, x0 + 30, cercle(rb + 0.3, 0, 3.0))
    p.repeter("Crans x12", "X", ["Cran pour les doigts"], 12, 30)
    p.moins("Trou a meplats", "X", x0, x0 + 30, rond_coupe(0, 0, 5 + F.JEU_MOLETTE, (G.MOT_28["meplat"] + F.JEU_MOLETTE) / 2))
    return p


# ---------------------------------------------------------------------------
# PETITS SUPPORTS

def support_fdc():
    p = Piece("Support_Fin_Course", "Support du fin de course d'élévation", F.p_support_fdc)
    pl, s = F.plan_fdc(), F.signe_fdc()
    x0, xv, zv, y0 = F.XD - 10.0, F.XD - 5.0, F.ZT + F.Z_VIS_FDC, -25.25
    q = lambda x, y: (lambda w: (w.y, w.z))(pl.toWorldCoords((x, s * y)))
    pts = [(y0, zv + 12), (y0, zv - 12), (y0 - 7.0, zv - 12), (y0 - 7.0, zv + 4), q(-11.5, 11.6), q(11.5, 11.6), q(11.5, 2.5), q(2.0, 2.5)]
    p.plus("Bras plat", "X", x0, x0 + 10, polygone(pts), ep=V("Ep_du_bras", 10.0))
    p.moins("Coupe du haut", "X", x0 - 1, x0 + 11, rect(-120, 0, F.Z_HAUT, F.ZT + 80))
    p.moins("Lumiere de reglage M3", "Y", -60, -20, chapelet(xv, zv, M3(), 0.5, 7))
    p.moins("Place de la tete M3", "Y", -90, y0 - 7.0, rect(xv - 3.2, xv + 3.2, zv - 4.8, zv + 4.8))
    p.plus("Pions du micro rupteur", "X", x0 - F.SW[1] - 1.5, x0 + 0.1, *quatre([q(x, 0.9 + F.SW[2] - 2.9) for x in (-4.75, 4.75)], V("D_pions", 2.2)))
    return p


def capteur_boitier():
    p = Piece("Capteur_Solaire_Boitier", "Capteur solaire : boîtier noir, croix d'ombre", F.p_capteur_boitier)
    c = G.CAPTEUR
    a, m, e, z0 = c["cote"] / 2, c["mur"] / 2, c["plancher"], -c["corps"]
    lx, ly, f = c["bpw"][0] / 2 + c["jeu"], c["bpw"][1] / 2 + c["jeu"], c["fenetre"] / 2
    p.plus("Corps", "Z", z0, e, rect(-a, a, -a, a, L=V("Cote_du_boitier", 2 * a), H=V("Cote_du_boitier", 2 * a)))
    p.plus("Croix du capteur", "Z", e - 0.5, e + c["h"], polygone([(-a, -m), (-m, -m), (-m, -a), (m, -a), (m, -m), (a, -m), (a, m), (m, m), (m, a), (-m, a), (-m, m), (-a, m)],
                                                               cotes=[("Epaisseur_mur", "V", ("0s", "10s"), V("Epaisseur_des_murs", 2 * m))]))
    p.moins("Logements des photodiodes", "Z", z0 - 1, 0, *[rect(x - lx, x + lx, y - ly, y + ly) for x, y in G.xy_photodiodes()])
    p.moins("Fenetres", "Z", -1, e + 0.01, *[rect(x - f, x + f, y - f, y + f) for x, y in G.xy_photodiodes()])
    p.moins("Rainures de guidage", "Y", -a - 1, a + 1, *[polygone([(s * (a + 1), z0 + 1.8), (s * (a - 1.7), z0 + 1.8), (s * (a - 1.7), z0 + 3.4), (s * (a + 1), z0 + 6.1)]) for s in (-1, 1)])
    return p


def capteur_support():
    p = Piece("Capteur_Solaire_Support", "Équerre du capteur solaire, vissée sur le petit côté du cadre", F.p_capteur_support)
    c = G.CAPTEUR
    a, t, j = c["cote"] / 2, c["ep"], 0.15
    x0, zp, zd = G.P["pan_L"] / 2 - G.X_CAPTEUR, -c["corps"], G.P["pan_back"] - c["z"]
    pts = [(x0, zd - j), (x0 - 7, zd - j), (x0 - 7, zd - j - 2.4), (x0 + t, zd - j - 2.4), (x0 + t, zp - t - 3), (x0 + t + 3, zp - t), (a + 3.5, zp - t)]
    pts += [(a + 3.5, zp + 5.0), (a - 1.5 + j, zp + 3.4 - 2 * j), (a - 1.5 + j, zp + 1.8 + j), (a + j, zp + 1.8 + j), (a + j, zp)]
    pts += [(-a - j, zp), (-a - j, zp + 1.8 + j), (-a + 1.5 - j, zp + 1.8 + j), (-a + 1.5 - j, zp + 3.4 - 2 * j), (x0, zp + 5.6)]
    p.plus("Profil en equerre", "Y", -a - 2, a, polygone(pts))
    p.plus("Butee du boitier", "Y", -a - 2, -a - j, rect(x0, a + 3.5, zp - t, zp + 5.0))
    q = c["passage"] / 2
    p.moins("Fente des fils", "Z", zp - t - 7, zp + 0.01, rect(-q, q, -q, a + 1))
    p.moins("Percage M3", "X", x0 - 1, x0 + t + 1, goutte(0, c["z_vis"] - c["z"], M3(), "+u"))
    return p


def support_plaque():
    p = Piece("Support_Plaque", "Support imprimé de la plaque électronique", BO.support_plaque)
    x0, x1, _y0, y1, z0, z1 = BO.PLAQUE
    f, e, j, ep = BO.REGULATEUR[2] - 0.6, 2.0, 0.25, BO.E_PLAQUE
    rails = []
    for sg, x in ((-1, x0), (1, x1)):
        d = lambda u, y: (x + sg * u, y)
        rails.append(polygone([d(j + e, f), d(-4.0, f), d(-4.0, f - 2.4), d(-1.0, f - 5.4), d(-2.5, y1 + 1.5), d(-2.5, y1 + j), d(j, y1 + j), d(j, y1 - ep - j), d(-2.0, y1 - ep - 2.0 - 2 * j),
                               d(-2.0, y1 - ep - 3.2 - 2 * j), d(j + e, y1 - ep - 3.2 - 2 * j)]))
    p.plus("Rails", "Z", z0 - 2, z1 - 5, *rails)
    p.plus("Traverse basse", "Z", z0 - 2, z0 + 12, rect(x0 - j - e, x1 + j + e, f - 2.4, f), ep=V("Largeur_des_traverses", 14.0))
    p.plus("Traverse haute", "Z", z1 - 19, z1 - 5, rect(x0 - j - e, x1 + j + e, f - 2.4, f), ep=V("Largeur_des_traverses", 14.0))
    a, b = x0 + 8, x1 - 8
    p.plus("Butee du bas", "Z", z0 - 3.6, z0 - 0.2, polygone([(a, y1 - ep - 1.5), (a + 6, y1 - ep - 1.5), (a + 6, f - 2.4), (b - 6, f - 2.4), (b - 6, y1 - ep - 1.5), (b, y1 - ep - 1.5), (b, f), (a, f)]))
    return p


# ---------------------------------------------------------------------------
# À IMPRIMER EN PREMIER

def eprouvette():
    p = Piece("Eprouvette_Ajustements", "Éprouvette d'ajustements, à imprimer en premier", F.eprouvette)
    n, pas = 15, 360.0 / F.ZR
    a0 = 90 - n / 2 * pas
    dy = -(F.RT - 9) + 2.0                                             # le morceau de couronne est descendu : son axe est en (0, dy)

    def bas(c):
        d = lambda q: (q[0], q[1] + dy)
        c.traits = [("L", d(t[1]), d(t[2])) if t[0] == "L" else ("A", d(t[1]), d(t[2]), d(t[3]), t[4]) for t in c.traits]
        return c
    p.plus("Morceau de couronne", "Z", 0, F.E_SECT, bas(secteur(F.RT, a0 - pas / 2, a0 + (n + 0.5) * pas, F.RT - 9)))
    creux_deplaces(p, a0, dy, n)
    p.plus("Plaque", "Z", 0, 6, rect(-36, 36, -52, 3, 3))
    p.moins("Logements de 6800 du serre au large", "Z", 1, 6.2, *[cercle(-23 + 23 * i, -12, F.D6800 + d) for i, d in enumerate((-0.1, 0.0, 0.1))])
    p.moins("Trous sous les 6800", "Z", -1, 7, *[cercle(-23 + 23 * i, -12, 14) for i in range(3)])
    p.moins("Logement de 608", "Z", 1, 6.2, cercle(-20, -36, F.D608))
    p.moins("Trou sous le 608", "Z", -1, 7, cercle(-20, -36, 17))
    p.moins("Percage M5", "Z", -1, 7, cercle(22, -36, M5()))
    p.plus("Portee du 6800", "Z", 5.5, 12.5, cercle(3, -36, F.D_PORTEE))
    p.moins("Douille du moteur", "Z", -1, 14, tourner_plan(rond_coupe(-36, -3, 5 + F.JEU_ARBRE, (G.MOT_28["meplat"] + F.JEU_ARBRE) / 2)))
    p.moins("Logement pour ecrou M5", "Z", 1.5, 7.5, hexagone(22, -36, ECROU_M5(), "u"))
    p.plus("Anneau du 6806", "Z", 0, 6, cercle(0, -74, 50), cercle(0, -74, 38))
    p.moins("Logement de 6806", "Z", 1, 6.2, cercle(0, -74, D42), cercle(0, -74, 29.9 + 2))
    p.plus("Bout du tube du moyeu", "Z", 0, 9, cercle(0, -74, 30 + G.AJ["moyeu"]), cercle(0, -74, 24))
    return p


def tourner_plan(c):
    """Contour tourné d'un quart de tour : (u, v) -> (-v, u)."""
    q = lambda p: (-p[1], p[0])
    c.traits = [("L", q(t[1]), q(t[2])) if t[0] == "L" else ("A", q(t[1]), q(t[2]), q(t[3]), t[4]) for t in c.traits]
    c.cotes = [(n, {"U": "V", "V": "U"}.get(g, g), r, v) for n, g, r, v in c.cotes]
    return c


def creux_deplaces(p, a0, dy, n):
    """Les quinze creux de l'éprouvette : lissés un par un, puisque l'axe de la roue n'est pas celui de la pièce."""
    pas, h = 360.0 / F.ZR, F.E_SECT
    for i in range(n):
        t = a0 + (i + 0.5) * pas
        k = t / pas - 0.5

        def forme(t=t):
            return [F.creux_dent(h / 2, -0.5, h + 0.5).rotate(Vector(0, 0, 0), Vector(0, 0, 1), t).translate(Vector(0, dy, 0))]
        p.creux_lisse(f"Creux {i + 1}", "Z", [(z, [(x, y + dy) for x, y in section_creux(z, h / 2, k)]) for z in (-0.5, h / 2, h + 0.5)], forme)


def support_essai():
    p = Piece("Support_Essai", "Support du banc d'essai", F.support_essai)
    x0, x1, z0 = F.XD - 10.0, F.XD + 10.0, F.Z_BANC
    p.plus("Montant et semelle", "Y", -20, 20, polygone([(x0, z0), (x1 + 55, z0), (x1 + 55, z0 + 7), (x1 + 12, z0 + 7), (x1 + 2, z0 + 10), (x1, z0 + 12), (x1, F.H_PROF), (x0, F.H_PROF)]),
           ep=V("Largeur_du_montant", 40))
    tenon(p, x0, 1, True)
    p.moins("Trous de vis a bois", "Z", z0 - 5, z0 + 15, *[cercle(x1 + x, 0, 5.0) for x in (22.0, 45.0)])
    return p


# dans l'ordre du montage ; le nombre : combien il en faut
PIECES = [(bague_moyeu, 1), (bague_axe, 2), (moyeu, 1), (eclisse, 1), (potence, 1), (fond, 1), (mors, 1), (socle, 1), (couronne, 1), (berceau, 2), (vis_sans_fin, 2), (molette, 2),
          (palier_axe, 2), (ferrure_gauche, 1), (ferrure_secteur, 1), (bras_droit, 1), (bras_gauche, 1), (console_droite, 1), (console_gauche, 1), (support_fdc, 1),
          (capteur_boitier, 1), (capteur_support, 1), (support_plaque, 1), (eprouvette, 1), (support_essai, 1)]
