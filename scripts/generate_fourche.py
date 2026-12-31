#!/usr/bin/env python3
"""
Cas terrestre : tête à fourche entièrement imprimée en PETG, deux moteurs 28BYJ-48 (azimut et élévation).

  - vis sans fin imprimées, un filet au pas de 3 mm, à flancs inclinés de 25° pour s'imprimer debout. Une tige de métal de 4 mm au cœur de chacune la raidit ;
    l'arbre du moteur entre directement dans son bout : ni accouplement, ni bague d'arrêt ;
  - roues de 132 dents au pas de 3 mm : une couronne en azimut, un secteur en élévation (il ne tourne que de 99°). Dents hélicoïdales,
    inclinées de 6,4° comme le filet de la vis et ouvertes aux deux bouts : la roue n'a pas besoin d'être juste en face de la vis ;
  - le secteur fait corps avec la ferrure vissée au cadre : aucune vis de pression ne transmet le couple au panneau ;
  - deux bras-caissons en L, chacun serré sur le moyeu par deux boulons M5 ; un boulon central M8 serre la potence, le moyeu et sa bague ;
  - un berceau d'une pièce, le même pour les deux axes : la vis s'y pose avec ses deux 6800, dans deux selles ouvertes vers la roue, qui l'empêche d'en
    sortir. Il coulisse sur le bras (ou la potence) pour régler le jeu ;
  - axe d'élévation au centre de gravité de ce qui bascule ; roulements d'azimut écartés de 32 mm ;
  - butées mécaniques sur les deux axes, dans les pièces imprimées ;
  - base posée sur la collerette du trépied (generate_trepied.py) et serrée autour de son manchon par un mors et deux boulons M5 ;
  - boîte de l'électronique (generate_boite.py) debout derrière le panneau, sur deux consoles accrochées aux pieds des bras : elle tourne
    avec la tête, aucun câble ne descend au trépied.

Ce que porte chaque vis : verification_visserie.py.

La première tête (plateau d'aluminium, roues de module 0,8) est archivée dans .modele_terrestre_v1/.
Repère de la tête : celui de generate_tracker.py (Z vertical, axe d'azimut = Z, élévation = axe X à z = ZT) ; panneau vers +Y à l'azimut 0.

Écrit dans « Fichiers 3D (CAO)/Cas Terrestre (démonstration)/ » :
  - Tete_Rotative_Fourche.step : la tête, avec toute sa visserie ;
  - Demo_Trepied.step : la tête sur le trépied, élargi ;
  - a_imprimer/ : les pièces imprimées, posées comme sur le plateau de l'imprimante (STL + STEP) ;
  - Eprouvette_Ajustements : à imprimer en premier.

Utilisation : python scripts/generate_fourche.py [pieces] [assemblage] [controles] [trepied]        (tout, si rien n'est précisé ; un quart d'heure)
  controles : interférences dans dix positions, garde du panneau, engrènement, butées, montage pas à pas, masses, encombrement.
"""
import math
import os
import sys
import time

import cadquery as cq
import numpy as np
from cadquery import Location, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_boite as BO
import generate_tracker as G
import generate_trepied as TR
from generate_tracker import box_span, cyl_x, cyl_y, cyl_z, goutte, ring_z, rot, trans

OUT = os.path.join(G.RACINE, "Fichiers 3D (CAO)", "Cas Terrestre (démonstration)")
OUT_IMPR = os.path.join(OUT, "a_imprimer")

# --- transmission : vis sans fin imprimées, un filet au pas de 3, et roues de 132 dents ------------------------------
PAS, ZR = 3.0, 132
RP = PAS * ZR / (2 * math.pi)                 # 63,03 mm, rayon primitif des roues
RC_V, RP_V, RF_V = 5.2, 4.25, 3.25            # vis : crête, primitif, fond du filet
ALPHA = math.radians(25.0)                    # flanc du filet : imprimé debout, il ne laisse aucun cordon dans le vide (15° sur une tige trapézoïdale du commerce)
SAILLIE, AMINCI = 0.75, 0.30                  # dent : hauteur au-dessus du primitif ; jeu total entre filet et dents (mm)
JEU_ENTRAXE = 0.10
C = RP + RP_V + JEU_ENTRAXE                  # entraxe vis / roue
RT = RP + SAILLIE                             # rayon de tête des roues
GAMMA = math.atan(PAS / (2 * math.pi * RP_V))        # pente du filet, 6,4°

# --- implantation ----------------------------------------------------------------------------------------------------
ZT = 299.0                                    # axe d'élévation
HW = 126.5                                    # demi-largeur du panneau le long de l'axe d'élévation (côté de 253 mm)
VIS_FERR = {1: ((-15.0, -2.0), (15.0, -2.0), (0.0, -9.0)), -1: ((-15.0, -2.0), (15.0, -2.0))}      # vis des ferrures dans le cadre (y, z, repère du cadre) : trois à droite,
                                              # où passe l'effort du moteur (si l'une se desserre, les deux autres suffisent), deux à gauche
ECROU_X = HW - 1.5                            # face extérieure des écrous, dans le cadre
DEC_PAN = -(G.P["pan_back"] + G.P["pan_T"] / 2)      # centre du cadre -> origine du repère du cadre
AX = (-4.2, 7.9)                              # axe d'élévation dans le repère du cadre (y, z) : au centre de gravité
E_BASE, E_SECT = 12.5, 10.0                   # ferrure droite : base contre le cadre, puis secteur denté
XS = HW + E_BASE + E_SECT / 2                 # plan de la vis d'élévation (144)
E_GAUCHE = 12.0                               # ferrure gauche
W_INT = -13.3                                 # face du bloc d'entraînement côté panneau (3 mm de garde avec le cadre)
D_PROF = 16.5                                 # du plan de la vis au milieu du tenon 40 x 20 du bras ou de la potence
XD, XG = XS + D_PROF, -(HW + E_GAUCHE + 1.0 + 10.5)      # milieux des montants droit et gauche
ZP = (82.0, 111.0)                            # pieds des bras et cœur de la potence
ZA = ZP[0] + 10.0 - D_PROF                    # plan de la vis d'azimut (75,5) : tenon de la potence de z = 82 à 102
H_PROF = ZT - 18.7                            # haut des bras : 200 mm au-dessus du bas de leurs crêtes
R_BRIDE = 47.5                                # bride du moyeu
TROUS_PIED = [(sx * 33.0, sy * 11.0) for sx in (-1, 1) for sy in (-1, 1)]      # deux boulons M5 x 40 par pied de bras, jusque dans la bride du moyeu
RONDELLE_5, H_ECROU_5, RONDELLE_8 = TR.RONDELLE_5, TR.H_ECROU_5, (18.0, 1.5)      # rondelles moyennes et écrous ordinaires des sachets de vis de magasin
Z_SERRE = 88.0                                # boulon central M8 x 80 : appui de sa rondelle, dans la potence ; il serre potence, moyeu et bague
ECLISSE = dict(ep=9.0, demi=48.0, lamage=2.7)  # plaque noyée dans le dessus des deux pieds et posée sur la potence, serrée par les boulons des pieds : une seule poutre
CRETES = dict(haut=(24.5, 42.5), bas=(24.5, 41.0), potence=(16.0,), h=2.0)      # crêtes en V des pieds et de la potence, dans des rainures de l'éclisse et du moyeu : rien
                                              # ne glisse, même si le plastique se tasse et que les boulons se détendent
Y_POT = -(C + 24.0)                           # bout de la potence
Z_BAS = 26.0                                  # dessous du 6806 bas
Z_SOCLE = 64.0                                # dessus du socle : le 6806 haut (58 à 65) dépasse de 1 mm et centre la couronne
EL_BUTEES = (-4.5, 94.5)                      # butées mécaniques d'élévation
Z_HAUT = 341.9                                # point le plus haut de la tête (support du fin de course)

# --- base : posée sur la collerette du trépied, elle serre son manchon entre le fond et un mors ------------------------------
Z_COLL, Z_FOND, EP_TOIT = -7.5, 10.5, 1.2     # dessous du fond (sur la collerette) ; dessus, plat, où glissent les fils ; épaisseur du toit
A_BASE = 120.0                                # la base est dessinée boulons vers +Y, puis tournée : têtes à 210°, sortie des câbles à 30°
X_SERRE, Y_TETE, Y_ECROU = 15.5, 18.0, -13.0  # boulons M5 x 40 du mors : axe, appui de la rondelle côté tête, côté écrou
ZM = Z_COLL + TR.MANCHON["h"] / 2             # leur hauteur : au milieu du manchon
JEU_MANCHON = 0.3                             # sur le diamètre, avant serrage
R_VIS_FOND, A_VIS_FOND = 26.2, (90.0, 184.0, 356.0)      # vis M3 x 12 du fond dans le socle
L_ENCOCHE = 32.0                              # sortie des câbles, sous le socle

# --- boîte de l'électronique : debout derrière le panneau, couvercle vers l'arrière, sur deux consoles en miroir ------------------------
Y_BOITE, Z_BOITE = -48.0, 196.0               # dessous de son fond ; son milieu. Le bas du cadre passe à y = -37 (élévation -4,5°), le panneau à plat à z = 291
X_CONSOLE = (80.0, 104.5, 106.5, 110.5)       # console, du milieu vers l'extérieur : dos et semelle, âme sous la semelle, joue contre le côté de la boîte
X_VIS_BRAS, Z_VIS_BRAS = 92.0, 93.0           # son boulon M5 dans le pied du bras ; au-dessus, elle s'accroche dans une rainure

# --- bloc d'entraînement (repère local : x le long de la vis, moteur du côté -x ; y vers la roue ; z vers le tenon) ----
U0, U1 = 29.5, 37.0                           # selles : le 6800 (5 mm) puis une lèvre de 2,3 mm. La roue passe à 1,3 mm des roulements
CONE = 0.3                                    # petit cône au pied des épaulements de la vis sans fin : le chanfrein du 6800 le recouvre
FOND_ROND = 1.0                               # le trou rond du moteur descend 1 mm plus bas que la partie ronde de son arbre
JEU_LONG = 0.2                                # jeu en long de la vis sans fin, de chaque côté : le berceau peut rétrécir de 0,3 % en refroidissant sans pincer les roulements
D_EPAUL, D_PORTEE = 11.8, 9.95                # vis : épaulement contre la bague intérieure du 6800 ; portée dans cette bague
FILET = 5.5 * PAS                             # demi-longueur filetée (la roue ne touche la vis que sur 14 mm de chaque côté)
U_MOT = -U1                                   # face du moteur, contre le berceau
A_MOT = 45.0                                  # corps du moteur tourné de 45° : ses oreilles passent entre la roue et le panneau
JEU_ARBRE, JEU_MOLETTE = 0.4, 0.2             # douille à méplats de la vis, sur l'arbre du moteur : large, pour qu'un moteur mal centré ne force pas ; trou de la molette
COEUR = dict(d=4.0, L=62.0, trou=4.2, fond=-23.0)      # tige de métal glissée au cœur de la vis imprimée, n'importe laquelle de 4 mm (filetée M4, lisse), de 55 à 64 mm ; son trou, borgne
BOUT = dict(d=9.5, pas=2.0, creux=0.75, jeu=0.4, x0=U0 + 5.5, x1=U0 + 12.5)            # filet imprimé au bout libre : la molette s'y visse, comme un bouchon. jeu : sur le diamètre
MOLETTE = dict(d=20.0, bord=23.0, bout=U1 + 9.0, moyeu=14.4)                 # molette du bout libre : gorge Ø20 pour la ficelle, bords, face extérieure ; moyeu dans l'ouverture Ø16 du berceau
W_EXT = D_PROF + 10.1 + 5.0                   # face extérieure
V0, V1 = -22.0, 15.5                          # étendue du bloc le long du tenon ; V0 est posé sur le plateau de l'imprimante
V_M5 = ((-10.0, -12.0), (10.0, 6.0))          # ses deux boulons M5 (x, y), en diagonale
R608 = G.ROULEMENTS["608"]
D608 = R608["D"] + 0.15
G.ROULEMENTS.setdefault("6800", dict(d=10.0, D=19.0, B=5.0, bi=12.0, be=17.0, joints=0.015))      # vis sans fin
R6800 = G.ROULEMENTS["6800"]
D6800 = R6800["D"] + 0.15


def regler():
    """Cotes de la version imprimée et moteurs 28BYJ-48."""
    G.set_ajustements("petg")
    G.set_variante("28byj")
    G.Z_T = ZT


def trou_insert(wp, pt, d, genre="C"):
    """Perçage d'un insert à chaud : genre « L » (long, 5,7 mm) ou « C » (court, 3 mm), depuis pt vers d."""
    i = G.INSERT[genre]
    return wp.cut(G.cyl_dir(i["d_trou"], i["prof"] + 1.0, tuple(Vector(*pt) - Vector(*d)), d))


# ---------------------------------------------------------------------------
# DENTURE

R_CREUX = 5.6                                 # rayon du fond des creux, autour de l'axe de la vis : 0,4 mm de jeu en crête
FOND = C - R_CREUX                            # le même fond, vu de l'axe de la roue
CHANF = 0.20                                  # chanfrein au pied des dents : la crête de la vis n'y touche pas
VRILLE = math.tan(GAMMA) / RP                 # rad par mm de largeur : dents hélicoïdales, à droite, inclinées comme le filet de la vis


def bords_creux(w, n=4, rho_j=None):
    """(rayons, demi-angles à gauche, à droite) du creux entre deux dents, dans le plan à la distance w de l'axe de la vis. Le profil est
    l'enveloppe exacte du filet dans le plan de la vis (w = 0) quand la roue tourne, plus AMINCI / 2 de jeu sur chaque flanc ; d'un plan à
    l'autre, il tourne avec la pente du filet."""
    r = np.linspace(RF_V - 0.15, R_CREUX + 0.25, 500)
    dv = PAS / 4 - math.tan(ALPHA) * (r - RP_V)
    rho_j = np.linspace(FOND, RT + 0.3, n) if rho_j is None else np.array(rho_j)
    m = np.full(len(rho_j), -np.inf)
    for p in np.linspace(-0.30, 0.30, 1041):
        a = RP * p + dv
        rho, ang = np.hypot(C - r, a), np.arctan2(a, C - r) - p
        m = np.maximum(m, np.interp(rho_j, rho[::-1], ang[::-1], left=-np.inf, right=-np.inf))
    m += AMINCI / 2 / rho_j
    return rho_j, m - VRILLE * w, m + VRILLE * w


def creux_dent(z, bas, haut):
    """Volume entre deux dents, de la cote bas à la cote haut le long de l'axe de la roue ; centré sur l'angle 0 dans le plan de la vis (cote z)."""
    rayons, fils = (FOND, FOND + CHANF, (FOND + CHANF + RT + 0.3) / 2, RT + 0.3), []
    for h in (bas, (bas + haut) / 2, haut):
        rho, g, d = bords_creux(h - z, rho_j=rayons)
        g[0], d[0] = g[0] - CHANF / FOND, d[0] - CHANF / FOND
        pts = [(q, -a) for q, a in zip(rho, g)] + [(q, a) for q, a in zip(rho[::-1], d[::-1])]
        fils.append(cq.Wire.makePolygon([Vector(q * math.cos(a), q * math.sin(a), h) for q, a in pts], close=True))
    return cq.Solid.makeLoft(fils, False)


def tailler(roue, k0, k1, z=0.0):
    """Taille dans une roue lisse, sur toute sa largeur, les creux qui suivent les dents k0 à k1 - 1 (dent k centrée sur 360° / ZR x k dans le plan de la
    vis, à la cote z)."""
    b = roue.val().BoundingBox()
    c = creux_dent(z, b.zmin - 0.5, b.zmax + 0.5)
    return cq.Workplane().add(roue.val().cut(*[c.rotate(Vector(0, 0, 0), Vector(0, 0, 1), 360.0 / ZR * (k + 0.5)) for k in range(k0, k1)]))


# ---------------------------------------------------------------------------
# VIS SANS FIN, ET PIÈCES DU COMMERCE

def filet_bout(z0, z1, jeu=0.0, lisse=False):
    """Filet du bout libre, plein, axe Z, de z0 à z1 : pas de 2, flancs à 45° pour s'imprimer debout. jeu : sur le diamètre, pour le creux de la molette."""
    b, p = BOUT, BOUT["pas"]
    r, plat = (b["d"] + jeu) / 2, (p / 2 - b["creux"]) / 2
    rf, d0 = r - b["creux"], b["x0"] - 2 * p                 # même départ d'hélice pour la vis et la molette : elles sont en phase
    if lisse:
        return cyl_z(2 * r, z1 - z0, z=z0)
    w, h = plat + b["creux"] + 0.1, b["x1"] - b["x0"] + 4 * p
    prof = cq.Workplane("XZ").polyline([(rf - 0.1, d0 - w), (r, d0 - plat), (r, d0 + plat), (rf - 0.1, d0 + w)]).close()
    f = prof.sweep(cq.Workplane().add(cq.Wire.makeHelix(pitch=p, height=h, radius=rf, center=Vector(0, 0, d0))), isFrenet=True)
    return cyl_z(2 * rf, h + 4 * p, z=d0 - 2 * p).union(f).intersect(cyl_z(3 * r, z1 - z0, z=z0))


def p_vis_sans_fin(lisse=False):
    """Vis sans fin imprimée, axe X, centrée sur la roue : filet hélicoïdal, deux épaulements qui poussent directement sur les bagues intérieures des
    6800, deux portées Ø10 dans ces bagues. Côté moteur (-x), une douille à deux méplats reçoit l'arbre. De l'autre côté, un filet reçoit la molette, et un trou
    borgne la tige de métal qui la raidit. S'imprime debout, côté moteur en bas, sans support. lisse : les filets remplacés par leur cylindre de tête, pour les plans."""
    ta, larg = math.tan(ALPHA), PAS / 2                  # larg : épaisseur du filet au primitif
    z0 = -FILET - 2 * PAS
    helice = cq.Wire.makeHelix(pitch=PAS, height=2 * FILET + 4 * PAS, radius=RF_V, center=Vector(0, 0, z0))
    w0, w1 = larg / 2 + ta * (RP_V - RF_V + 0.3), larg / 2 - ta * (RC_V - RP_V)
    prof = cq.Workplane("XZ").polyline([(RF_V - 0.3, z0 - w0), (RC_V, z0 - w1), (RC_V, z0 + w1), (RF_V - 0.3, z0 + w0)]).close()
    f = prof.sweep(cq.Workplane().add(helice), isFrenet=True)
    v = cyl_z(2 * RC_V, 2 * FILET, z=-FILET) if lisse else cyl_z(2 * RF_V, 2 * FILET + 4 * PAS + 4, z=z0 - 2).union(f).intersect(cyl_z(3 * RC_V, 2 * FILET, z=-FILET))
    re, rp, xa, xb, m = D_EPAUL / 2, D_PORTEE / 2, U1 - G.MOT_28["boss_h"] - 0.5, U0 + R6800["B"] - 0.3, G.MOT_28
    for sg, bout in ((-1, xa), (1, xb)):
        pts = [(0, sg * FILET), (RF_V, sg * FILET), (re, sg * (FILET + 3.5)), (re, sg * U0), *([(rp + CONE, sg * U0), (rp, sg * (U0 + CONE))] if CONE else [(rp, sg * U0)]), (rp, sg * (bout - 0.5)), (rp - 0.5, sg * bout), (0, sg * bout)]
        v = v.union(cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 1, 0)))
    r, plat, fin = 2.5 + JEU_ARBRE / 2, (m["meplat"] + JEU_ARBRE) / 2, U1 - m["arbre"] - 0.7            # douille : ronde, puis à deux méplats, 0,7 mm plus profonde que l'arbre
    v = v.cut(cyl_z(2 * r, xa - U1 + m["arbre"] - m["l_meplat"] + FOND_ROND, z=-xa))                # 1 mm de plus que la partie ronde de l'arbre : le moteur ne pousse jamais la vis
    v = v.cut(cyl_z(2 * r, xa - fin, z=-xa).intersect(box_span(-9, 9, -plat, plat, -U1, 0)))
    v = v.cut(cq.Workplane().add(cq.Solid.makeCone(r + 0.6, r, 0.6, Vector(0, 0, -xa), Vector(0, 0, 1))))
    b = BOUT                                             # bout libre : col, puis filet de la molette, chanfreiné pour qu'elle s'y engage seule
    rb = b["d"] / 2
    f = filet_bout(b["x0"], b["x1"], lisse=lisse).intersect(cq.Workplane("XZ").polyline([(0, b["x0"]), (rb - 0.85, b["x0"]), (rb, b["x0"] + 0.85), (rb, b["x1"] - 1.0), (rb - 1.0, b["x1"]), (0, b["x1"])]).close()
                                                            .revolve(360, (0, 0, 0), (0, 1, 0)))
    v = v.union(cyl_z(2 * (rb - b["creux"]), b["x0"] - xb + 1.0, z=xb - 0.5)).union(f)
    v = v.cut(cyl_z(COEUR["trou"], b["x1"] + 1 - COEUR["fond"], z=COEUR["fond"]))
    return v.rotate((0, 0, 0), (0, 1, 0), 90)            # +Z -> +X


def p_molette(lisse=False):
    """Molette du bout libre (repère de la vis), vissée à la main au bout de la vis sans fin : elle serre la bague intérieure du 6800, enferme la tige de métal,
    sert à tourner la vis à la main, et sa gorge Ø20 reçoit la ficelle des essais. Le trou à méplats de sa face extérieure épouse l'arbre du moteur, pour
    l'essayer seul ; la tige de 4 mm n'y passe pas. S'imprime sur sa face extérieure."""
    q, x0, fond = MOLETTE, U0 + R6800["B"], BOUT["x1"] + 0.5
    rg, rb, x1 = q["d"] / 2, q["bord"] / 2, U1 + 0.8
    pts = [(x0, 0), (x0, D_EPAUL / 2), (x0 + 0.5, D_EPAUL / 2), (x0 + 0.5, q["moyeu"] / 2), (x1, q["moyeu"] / 2), (x1, rb), (x1 + 1.0, rb), (x1 + 2.5, rg), (q["bout"] - 2.5, rg), (q["bout"] - 1.0, rb),
           (q["bout"], rb), (q["bout"], 0)]
    m = cq.Workplane("XY").polyline(pts).close().revolve(360, (0, 0, 0), (1, 0, 0))
    for k in range(12):                                  # crans pour les doigts, sur les deux bords seulement
        m = m.cut(cyl_x(3.0, 30, x0, rb + 0.3, 0).rotate((0, 0, 0), (1, 0, 0), 30 * k))
    r, plat = 2.5 + JEU_MOLETTE / 2, (G.MOT_28["meplat"] + JEU_MOLETTE) / 2
    ro = (BOUT["d"] + BOUT["jeu"]) / 2
    entree = cq.Workplane().add(cq.Solid.makeCone(ro + 0.12, ro - 0.83, 0.95, Vector(0, 0, x0 - 0.02), Vector(0, 0, 1)))
    creux = filet_bout(x0 - 0.5, fond, BOUT["jeu"], lisse).union(entree).rotate((0, 0, 0), (0, 1, 0), 90)
    return m.cut(creux).cut(cyl_x(2 * r, 30, x0).intersect(box_span(0, 90, -plat, plat, -9, 9)))


def p_6800():
    """Roulement 6800, avec le chanfrein de 0,3 mm des deux bouts de son trou : la vis sans fin s'y loge."""
    r, b = G.roulement_x("6800"), R6800["B"]
    for x, s in ((0.0, 1), (b, -1)):
        r = r.cut(cq.Workplane().add(cq.Solid.makeCone(R6800["d"] / 2 + 0.3, R6800["d"] / 2, 0.3, Vector(x, 0, 0), Vector(s, 0, 0))))
    return r


def p_moteur(arbre):
    """Le 28BYJ-48 en deux morceaux : son corps, et l'arbre qui tourne avec la vis."""
    b, h = G.p_28byj(), G.MOT_28["boss_h"]
    z = cyl_z(5.4, 20, z=h)
    return b.intersect(z) if arbre else b.cut(z)


def p_vis_m5(L, rondelle=True):
    """Vis M5 à tête bombée (ISO 7380), sur une rondelle moyenne Ø12 s'il y en a une : appui en z = 0, corps vers -Z."""
    e = RONDELLE_5[1] if rondelle else 0.0
    v = cyl_z(9.5, 2.7, z=e).cut(cq.Workplane("XY").polygon(6, 3 / math.cos(math.pi / 6)).extrude(3).translate((0, 0, e + 1.0)))
    v = v.union(cyl_z(4.2, L + 0.5, z=e - L))
    return v.union(cyl_z(RONDELLE_5[0], e)) if rondelle else v


def p_ecrou_m5():
    """Écrou M5 ordinaire (ISO 4032), 8 sur plats, 4,7 mm : posé sur z = 0."""
    return cq.Workplane("XY").polygon(6, 8 / math.cos(math.pi / 6)).extrude(H_ECROU_5).cut(cyl_z(4.25, 7, z=-1))


def hexa(plan, s, prof):
    """Logement hexagonal (s sur plats) de profondeur prof depuis un plan, vers sa normale."""
    return cq.Workplane(plan).polygon(6, s / math.cos(math.pi / 6)).extrude(prof)


def p_vis_h_m8(L):
    """Vis M8 à tête hexagonale : sous tête en x = 0, corps vers +X."""
    t = cq.Workplane("YZ").polygon(6, 13 / math.cos(math.pi / 6)).extrude(-5.3)
    return t.union(cyl_x(8.0, L, 0))


def p_ecrou_m8():
    """Écrou M8 ordinaire (ISO 4032), 13 sur plats, 6,8 mm : posé sur x = 0."""
    return cq.Workplane("YZ").polygon(6, 13 / math.cos(math.pi / 6)).extrude(6.8).cut(cyl_x(8.05, 10, -1))


def p_cadre():
    """Cadre du panneau (celui de generate_tracker.py, sans les trous des rails), avec les 5 trous Ø3,4 des ferrures dans les grands
    côtés (le cadre est ensuite tourné de 90° : l'axe d'élévation suit le côté de 253 mm) et celui de l'équerre du capteur."""
    L, H, T_, z0 = G.P["pan_L"], G.P["pan_H"], G.P["pan_T"], G.P["pan_back"]
    lip, w = 12.0, 1.5
    f = box_span(-L / 2, L / 2, -H / 2, H / 2, z0, z0 + T_)
    f = f.cut(box_span(-L / 2 + w, L / 2 - w, -H / 2 + w, H / 2 - w, z0 + w, z0 + T_ - w))
    f = f.cut(box_span(-L / 2 + lip, L / 2 - lip, -H / 2 + lip, H / 2 - lip, z0 + T_ - w - 1, z0 + T_ + 1))
    f = f.cut(box_span(-L / 2 + lip, L / 2 - lip, -H / 2 + lip, H / 2 - lip, z0 - 1, z0 + w + 1))
    zc = z0 + T_ / 2
    for sg in (-1, 1):                                                                 # une fois le cadre tourné de 90°, son côté +y passe à gauche
        for xl, z in VIS_FERR[-sg]:
            f = f.cut(cyl_y(3.4, w + 2, xl, (H / 2 - w - 1) if sg > 0 else -(H / 2 + 1), zc + z))
    return f.cut(cyl_x(3.4, w + 2, -L / 2 - 1, 0, G.CAPTEUR["z_vis"]))


# ---------------------------------------------------------------------------
# PIÈCES IMPRIMÉES

def fente(d, x0, x1):
    """Logement d'axe x, de x0 à x1, ouvert vers la roue (+y) : demi-cylindre et parois droites. La vis s'y pose avec ses roulements."""
    return cyl_x(d, x1 - x0, x0).union(box_span(x0, x1, 0, 60, -d / 2, d / 2))


def oreilles():
    """(y, z) des deux vis du moteur, dans le repère du bloc."""
    t, e, d = math.radians(A_MOT), G.MOT_28["entraxe"] / 2, G.MOT_28["decal"]
    return [(s * e * math.cos(t) - d * math.sin(t), s * e * math.sin(t) + d * math.cos(t)) for s in (1, -1)]


def p_berceau():
    """Bloc d'entraînement en une pièce, le même pour l'azimut et l'élévation : il entoure le tenon 40 x 20 du bras ou de la potence, porte le moteur et,
    dans deux selles ouvertes vers la roue, les roulements de la vis. On y pose la vis ; la roue, en face, l'empêche d'en sortir, et chaque selle a une
    lèvre qui retient la poussée. S'imprime les selles vers le haut, sans support."""
    b = box_span(-U1, U1, V0, V1, W_INT, W_EXT).edges("|Y").fillet(3)
    b = b.cut(box_span(-20.15, 20.15, V0 - 1, V1 + 1, D_PROF - 10.1, W_EXT - 5))       # passage du tenon
    b = b.cut(box_span(-20.15, 20.15, V0 + 5, V1 + 1, W_INT - 1, D_PROF - 9))          # la vis et la roue, au-dessus d'un plancher de 5 mm
    b = b.cut(fente(D_EPAUL + 3.2, -U0, U0))                                           # épaulements de la vis
    for s in (-1, 1):
        b = b.cut(fente(D6800, *sorted((s * (U0 - 0.5), s * (U0 + R6800["B"] + JEU_LONG))))).cut(fente(16.0, *sorted((s * U0, s * (U1 + 1)))))     # roulement, puis lèvre
    b = b.cut(cyl_z(2 * (RT + 1.3), 30, 0, C, 6.5 - 30))                               # passage de la roue
    for (y, z), vers in zip(oreilles(), (V1 + 1, V0 - 1)):                             # moteur : deux vis M3 x 12, écrous glissés par le dessus et par le dessous
        b = b.cut(cyl_x(3.5, 12.5, -U1 - 0.5, y, z))
        b = b.cut(box_span(U_MOT + 6.4, U_MOT + 9.0, *sorted((y - math.copysign(3.25, vers), vers)), z - 2.9, z + 2.9))
    for x, y in V_M5:                                                                  # deux boulons M5, dans des lumières : réglage du jeu
        b = b.cut(G.lumiere_y(5.6, x, y, W_EXT - 6, W_EXT + 1, 2.0))
    return b


GORGE_608 = 1.4                               # profondeur de la gorge des ferrures : son fond est un pont de 20 mm, qui peut s'affaisser de quelques dixièmes sans toucher le 608


def base_ferrure(sg, ep):
    """Base d'une ferrure (repère de l'axe) : plaque contre le grand côté du cadre et moyeu, tête de vis M8 noyée côté cadre."""
    y0, z0 = -AX[0], -AX[1]
    x0, x1 = sorted((sg * HW, sg * (HW + ep)))
    return box_span(x0, x1, y0 - 22, y0 + 22, z0 - 14.5, z0 + 14.5).edges("|X").fillet(4).union(cyl_x(34, ep, x0))


def percer_ferrure(f, sg, ep):
    y0, z0 = -AX[0], -AX[1]
    x0, _ = sorted((sg * (HW - 1), sg * (HW + ep + 1)))
    f = f.cut(cyl_x(8.3, ep + 2, x0))
    hx = cq.Workplane("YZ").polygon(6, 13.3 / math.cos(math.pi / 6)).extrude(sg * 6.6).translate((sg * (HW - 1), 0, 0))
    f = f.cut(hx)                                                     # tête de vis M8 : 5,6 mm de profondeur
    x1, g = sg * (HW + ep), GORGE_608                                 # seule la bague intérieure du 608 touche la ferrure : gorge devant le reste
    f = f.cut(cyl_x(23.5, g, x1 - g if sg > 0 else x1).cut(cyl_x(12.0, 2 * g, x1 - g)))
    for y, z in VIS_FERR[sg]:
        xs = sg * (HW + 7.0)
        a, b = sorted((sg * (HW - 1), xs))
        f = f.cut(cyl_x(3.5, b - a + 0.5, a - 0.25, y0 + y, z0 + z))
        a, b = sorted((xs, sg * (HW + ep + 1)))
        f = f.cut(cyl_x(6.3, b - a, a, y0 + y, z0 + z))
    return f


def en_yz(x, y, z):
    """Repère plan de la roue d'élévation : (x, y, z) local -> (z, x, y) monde."""
    return Vector(z, x, y)


PHI_DENTS = (-104.7, 14.7)                    # secteur denté, angles dans le repère du panneau (0 = +Y, 90 = devant)
PHI_PISTE, R_PISTE = -114.0, C - RC_V - 0.1  # piste lisse qui actionne le fin de course : son bout ; son rayon (la vis ne l'atteint jamais)
R_DOIGT, L_DOIGT = 25.0, 5.5                  # butée : rayon moyen et demi-largeur du doigt fixe et des ergots
FICELLE = (56.0, 9.0)                         # trou où pend le poids du banc d'essai : rayon, angle (repère du panneau)


def ergot(el, sg):
    """Ergot de butée du secteur (repère du panneau). À l'élévation el, sa face est à plat contre le flanc du doigt fixe, du côté
    sg de l'axe (repère de la tête) : la poussée se répartit sur toute la face, et la base est plus large que le sommet."""
    a = math.radians(90.0 - el)
    pts = [(sg * L_DOIGT, 11.0), (sg * L_DOIGT, R_DOIGT + 4.5), (sg * (L_DOIGT + 7.0), R_DOIGT + 4.5), (sg * (L_DOIGT + 15.0), 13.0)]
    pts = [(y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)) for y, z in pts]
    return cq.Workplane("XY").polyline(pts).close().extrude(E_SECT).translate((0, 0, -E_SECT / 2))


def p_secteur_plat():
    """Le secteur denté seul, dans le plan XY, épaisseur selon Z, centrée sur 0."""
    pas = 360.0 / ZR
    k0, k1 = math.ceil(PHI_DENTS[0] / pas), math.floor(PHI_DENTS[1] / pas)

    def part(r, a0, a1):                                              # part de disque
        a0, a1 = math.radians(a0), math.radians(a1)
        q = [(0, 0)] + [(80 * math.cos(a0 + (a1 - a0) * i / 12), 80 * math.sin(a0 + (a1 - a0) * i / 12)) for i in range(13)]
        return cyl_z(2 * r, E_SECT, z=-E_SECT / 2).intersect(cq.Workplane("XY").polyline(q).close().extrude(E_SECT).translate((0, 0, -E_SECT / 2)))
    s = part(RT, *PHI_DENTS)
    s = tailler(s, k0 - 1, k1 + 1).union(part(R_PISTE, PHI_PISTE, PHI_DENTS[0] + 3.5))     # dents (un creux de plus à chaque bout : sans lui, le filet bute dans la matière
                                                                                           # à -2° et à 92°), puis piste lisse du fin de course
    s = s.union(cyl_z(38, E_SECT, z=-E_SECT / 2))
    # le disque s'élargit derrière, là où le doigt de butée ne passe jamais
    ar = [(0, 0)] + [(25 * math.cos(math.radians(t)), 25 * math.sin(math.radians(t))) for t in range(212, 262, 6)]
    s = s.union(cq.Workplane("XY").polyline(ar).close().extrude(E_SECT).translate((0, 0, -E_SECT / 2)))
    for a in (-6.0, -32.0, -59.0, -85.0):                              # allègements
        t = math.radians(a)
        s = s.cut(cyl_z(15, E_SECT + 2, 40.0 * math.cos(t), 40.0 * math.sin(t), -E_SECT / 2 - 1))
    s = s.union(ergot(EL_BUTEES[0], -1)).union(ergot(EL_BUTEES[1], 1))  # ergots de butée
    q, a = FICELLE[0], math.radians(FICELLE[1])
    return s.cut(cyl_z(3.2, E_SECT + 2, q * math.cos(a), q * math.sin(a), -E_SECT / 2 - 1))


def p_ferrure_secteur():
    """Ferrure droite et secteur d'élévation en une pièce (repère de l'axe) : le couple va de la denture au cadre par la matière."""
    s = p_secteur_plat().val()
    pl = cq.Plane(origin=(XS, 0, 0), xDir=(0, 1, 0), normal=(1, 0, 0))
    f = base_ferrure(1, E_BASE).union(cq.Workplane().add(s.moved(Location(pl))))
    return percer_ferrure(f, 1, E_BASE + E_SECT)


def p_ferrure_gauche():
    return percer_ferrure(base_ferrure(-1, E_GAUCHE), -1, E_GAUCHE)


Z_JUPE, VIS_PALIER = 48.0, ((-10.0, -26.5), (10.0, -40.0))      # palier de l'axe : bas de la jupe ; ses deux boulons M5 (y, z sous l'axe), en diagonale
LEVRE, D_LEVRE, GARDE_LEVRE = 3.5, 13.2, 1.1  # lèvre du palier, entre le 608 et la bague d'axe ; son trou ; la garde qui les sépare (la lèvre est un pont, elle peut s'affaisser)
Z_VIS_FDC = -30.0                             # vis M3 du support de fin de course, sur le flanc du palier droit


def p_palier_axe():
    """Palier d'un bout de l'axe d'élévation, coiffé sur le montant droit (repère de la tête) : 608, doigt de butée.
    Le gauche est la même pièce, tournée d'un demi-tour. S'imprime sur sa face extérieure, logement du 608 vers le haut."""
    x0, xl, x1 = XD - 10.5, XD - 10.0, XD + 15.1
    toit = H_PROF - ZT                                                                 # le palier est posé sur le haut du bras
    pts = [(-25.2, toit), (25.2, toit), (25.2, -11), (13.1, 8.24), (-13.1, 8.24), (-25.2, -11)]
    b = cq.Workplane("YZ").polyline(pts).close().extrude(x1 - x0).translate((x0, 0, ZT)).union(cyl_x(31, x1 - x0, x0, 0, ZT))
    b = b.union(box_span(XD + 10.1, x1, -25.2, 25.2, ZT - Z_JUPE, H_PROF + 1))
    for s in (-1, 1):
        a, c = sorted((s * 20.15, s * 25.2))
        b = b.union(box_span(xl, x1, a, c, ZT - Z_JUPE, H_PROF + 1))
    b = b.union(box_span(x0, x1, -L_DOIGT, L_DOIGT, ZT + 10, ZT + R_DOIGT + 5))        # doigt : dépasse au-dessus du secteur
    b = b.union(box_span(XS - E_SECT / 2 + 1.0, x0 + 0.1, -L_DOIGT, L_DOIGT, ZT + 20.5, ZT + R_DOIGT + 5))
    xf = x0 - 1.0 + R608["B"] + 0.1                                                    # le 608 dépasse de 1 mm : il touche la ferrure, pas le palier
    xe = xf + LEVRE                                                                    # face extérieure de la lèvre
    b = b.cut(cyl_x(D608, xf - x0 + 1.0, x0 - 1.0, 0, ZT)).cut(cyl_x(D_LEVRE, LEVRE + 2, xf - 1, 0, ZT))
    b = b.cut(cyl_x(25.0, 40, xe, 0, ZT))                                              # bague d'axe, écrou M8, clé de 13
    rond, r = cyl_x(25.0, 1, xe - 0.5, 0, ZT), D_LEVRE / 2                             # pontage en deux couches croisées : pas de support
    b = b.cut(rond.intersect(box_span(xe - 0.25, xe + 0.1, -r, r, ZT - 15, ZT + 15)))
    b = b.cut(rond.intersect(box_span(xe - 0.5, xe - 0.2, -r, r, ZT - r, ZT + r)))
    for y, z in VIS_PALIER:
        b = b.cut(cyl_x(5.6, 8, XD + 9, y, ZT + z))
    xv, zv = XD - 5.0, ZT + Z_VIS_FDC                                                  # support du fin de course : une vis M3, écrou noyé côté bras
    b = b.cut(cyl_y(3.5, 8, xv, -26, zv)).cut(hexa(cq.Plane(origin=(xv, -19.0, zv), xDir=(1, 0, 0), normal=(0, -1, 0)), 5.75, 1.15 + 2.6))
    n = cq.Workplane("XY").polyline([(xv + 5.2, -25.0), (xv + 5.2, -26.7), (xv + 6.6, -26.7), (xv + 8.3, -25.0)]).close().extrude(24).translate((0, 0, zv - 12))
    return b.union(n)                                                                  # nervure : le support s'appuie dessus, il ne tourne pas


def p_bague_axe():
    """Bague d'axe, serrée sous l'écrou M8 : son fût traverse la lèvre du palier et touche la bague intérieure du 608, sa collerette retient le palier.
    Dessinée sur +X, contre le 608 en x = 0. S'imprime sur sa collerette."""
    return cyl_x(12.0, LEVRE + GARDE_LEVRE, 0).union(cyl_x(23.0, 3.0, LEVRE + GARDE_LEVRE)).cut(cyl_x(8.3, 20, -1))


SW = (19.8, 6.4, 10.2)                        # micro-rupteur à levier SPS75GCC ou KW12-3 : longueur, épaisseur, hauteur du corps
EL_FDC = -2.0                                 # élévation où il bascule


def plan_fdc():
    """Repère du micro-rupteur : origine sur le bord du secteur, x dans le sens où le secteur arrive (charnière du levier en -x), y vers
    l'extérieur, z vers le bras. Le secteur passe sous le levier sans jamais pousser le corps : aucune course ne peut l'écraser."""
    a = math.radians(PHI_PISTE + EL_FDC - 90 - 1.3)
    return cq.Plane(origin=(XD - 10.0, R_PISTE * math.cos(a), ZT + R_PISTE * math.sin(a)), xDir=(0, math.sin(a), -math.cos(a)), normal=(1, 0, 0))


def signe_fdc():
    """+1 si l'axe y de plan_fdc() s'éloigne de l'axe d'élévation, -1 sinon."""
    pl = plan_fdc()
    q = pl.toWorldCoords((0, 1.0))
    return 1 if math.hypot(q.y, q.z - ZT) > R_PISTE else -1


def p_micro_rupteur():
    """Micro-rupteur à levier (repère de plan_fdc, posé sur la face z = 0 de son support, corps vers -z), levier dessiné enfoncé."""
    L, e, h = SW
    s = signe_fdc()
    y = lambda a, b: sorted((s * a, s * b))
    b = box_span(-L / 2, L / 2, *y(0.9, 0.9 + h), -e, 0)
    for x in (-4.75, 4.75):
        b = b.cut(cyl_z(2.3, e + 2, x, s * (0.9 + h - 2.9), -e - 1))
    return b.union(box_span(-7.0, 7.5, *y(0.05, 0.45), -e / 2 - 2, -e / 2 + 2)).union(box_span(-7.0, -6.4, *y(0.05, 1.0), -e / 2 - 2, -e / 2 + 2))


def p_support_fdc():
    """Support du fin de course (repère de la tête) : un bras à plat, tenu contre le flanc du palier droit par une vis M3 dans une lumière (réglage de
    ±1,5 mm). Le micro-rupteur s'enfile sur deux pions, dont on écrase le bout au fer à souder. S'imprime à plat, pions vers le haut."""
    pl, s = plan_fdc(), signe_fdc()
    x0, xv, zv, y0 = XD - 10.0, XD - 5.0, ZT + Z_VIS_FDC, -25.25
    p = lambda x, y: (lambda q: (q.y, q.z))(pl.toWorldCoords((x, s * y)))
    pts = [(y0, zv + 12), (y0, zv - 12), (y0 - 7.0, zv - 12), (y0 - 7.0, zv + 4), p(-11.5, 11.6), p(11.5, 11.6), p(11.5, 2.5), p(2.0, 2.5)]
    b = cq.Workplane("YZ").polyline(pts).close().extrude(10.0).translate((x0, 0, 0)).cut(box_span(XD - 30, XD + 30, -120, 0, Z_HAUT, ZT + 80))
    for k in range(-3, 4):
        b = b.cut(cyl_y(3.5, 40, xv, -60, zv + 0.5 * k))
    b = b.cut(box_span(xv - 3.2, xv + 3.2, -90, y0 - 7.0, zv - 4.8, zv + 4.8))                                    # place de la tête
    for x in (-4.75, 4.75):
        y, z = p(x, 0.9 + SW[2] - 2.9)
        b = b.union(cyl_x(2.2, SW[1] + 1.6, x0 - SW[1] - 1.5, y, z))
    return b


def cone_manchon(jeu, z0, z1):
    """Le manchon du trépied, grossi de jeu sur le diamètre, de z0 à z1 (il est un peu plus large en bas)."""
    m = TR.MANCHON
    r0, r1 = ((m["d_bas"] + (m["d_haut"] - m["d_bas"]) * (z - Z_COLL) / m["h"] + jeu) / 2 for z in (z0, z1))
    return cq.Workplane().add(cq.Solid.makeCone(r0, r1, z1 - z0, Vector(0, 0, z0), Vector(0, 0, 1)))


def contour_mors(j=0.0):
    """Contour du mors vu de dessus ; j : jeu tout autour, pour son logement dans le fond."""
    xb, y1 = 21.0 + j, 0.0 if j else -1.2                             # 1,2 mm à rattraper en serrant
    demi = [(xb, y1), (xb, -19.2), (xb - 3.2, -22.2 - j), (8.0 + j, -25.4 - j)]
    return demi + [(-x, y) for x, y in reversed(demi)]


def vis_fond(tour=0.0):
    """Axes (x, y) des trois vis du fond : repère de la base, ou repère de la tête si tour = A_BASE."""
    return [(R_VIS_FOND * math.cos(math.radians(a + tour)), R_VIS_FOND * math.sin(math.radians(a + tour))) for a in A_VIS_FOND]


def en_base(wp):
    """Pièce dessinée dans le repère de la base, tournée à sa place dans la tête."""
    return cq.Workplane().add(wp.val().moved(rot((0, 0, 1), A_BASE)))


def p_fond():
    """Fond du socle, posé sur la collerette du trépied : la moitié du serrage, le logement du mors et un toit de 1,2 mm qui sépare les fils
    du manchon. S'imprime le toit en bas, sans support."""
    zb, zt = Z_COLL, Z_FOND - EP_TOIT
    f = cyl_z(G.SOCLE_OD, Z_FOND - zb, z=zb)
    f = f.cut(cq.Workplane("XY").polyline(contour_mors(0.5)).close().extrude(zt - zb + 1).translate((0, 0, zb - 1)))
    f = f.cut(cone_manchon(JEU_MANCHON, zb - 1, zt)).cut(cyl_z(36.2, 0.5, z=zb))      # gorge : congé du manchon, marques de moulage de la collerette
    for s in (-1, 1):
        f = f.cut(box_span(*sorted((s * 9.6, s * 32)), Y_TETE, 32, zb - 1, zt))            # encoche ouverte : la clé arrive droit sur la vis
        f = f.cut(G.cyl_dir(5.6, 41.0, (s * X_SERRE, Y_TETE + 1, ZM), (0, -1, 0)))
    for x, y in vis_fond():
        f = f.cut(cyl_z(3.5, 20, x, y, zb - 0.01)).cut(cyl_z(6.2, Z_FOND - 5.8 - zb, x, y, zb - 0.01))
    return en_base(f)


def p_mors():
    """Mors : l'autre moitié du serrage. Glissé par-dessous dans le fond, tiré par deux boulons M5 x 40, chacun avec sa rondelle moyenne et son écrou, glissés dedans par-dessous."""
    zb, zt = Z_COLL + 0.2, Z_FOND - EP_TOIT - 0.3
    m = cq.Workplane("XY").polyline(contour_mors()).close().extrude(zt - zb).translate((0, 0, zb))
    m = m.cut(cone_manchon(JEU_MANCHON, zb - 1, zt + 1)).cut(cyl_z(36.2, 0.5, z=zb))
    for s in (-1, 1):
        x = s * X_SERRE
        m = m.cut(G.cyl_dir(5.6, 60, (x, 5, ZM), (0, -1, 0)))
        r = RONDELLE_5[0] / 2 + 0.25
        m = m.cut(box_span(*sorted((s * (X_SERRE - r), s * 30)), Y_ECROU - 1.2, Y_ECROU, zb - 1, ZM + r))
        m = m.cut(box_span(x - 4.15, x + 4.15, Y_ECROU - 6.2, Y_ECROU, zb - 1, ZM + 4.9))
    return en_base(m)


TOUR_ECROU_M3 = 0                             # pointes de l'écrou dans l'axe de la fente
PEAU_M3, H_FENTE_M3 = (3.2, 3.4), 2.6         # socle : plastique entre chaque écrou M3 et la face du fond, puis celle de la couronne ; hauteur des fentes


def fente_ecrou_m3(x, y, z):
    """Fente radiale, ouverte vers l'extérieur : un écrou M3 ordinaire y glisse par le côté et ne peut pas tourner (5,5 mm sur plats, 5,7 de large)."""
    return box_span(math.hypot(x, y) - 3.3, 40, -2.85, 2.85, z, z + H_FENTE_M3).rotate((0, 0, 0), (0, 0, 1), math.degrees(math.atan2(y, x)))


def p_socle():
    """Socle Ø62 : les deux 6806 écartés de 32 mm, trois piliers pour les vis du fond, et la sortie des câbles, ouverte par-dessous (les câbles se
    posent dedans avant de fermer le fond)."""
    d42, be = 42 + G.AJ["roulement"], G.ROULEMENTS["6806"]["be"]
    od, idia, zb, zc = G.SOCLE_OD, G.SOCLE_ID, Z_FOND, Z_BAS - 7
    s = ring_z(od, idia, 59 - zb, zb).union(cyl_z(od, Z_SOCLE - 59, z=59))
    s = s.union(ring_z(50, d42, 59 - Z_BAS, Z_BAS)).union(ring_z(d42 + 0.5, be, 58 - Z_BAS - 7, Z_BAS + 7))
    for k in range(6):                                                                  # nervures entre le fourreau et le socle
        s = s.union(box_span(24.5, idia / 2 + 0.5, -2, 2, Z_BAS, 60).rotate((0, 0, 0), (0, 0, 1), 60 * k + 30))
    cone = cq.Solid.makeCone(idia / 2, 21.0, 7.0, Vector(0, 0, zc), Vector(0, 0, 1))
    s = s.union(cyl_z(idia + 0.5, 7, z=zc).cut(cq.Workplane().add(cone)))
    for a in A_VIS_FOND:                                                                # piliers, fondus dans la paroi
        p = cyl_z(9, zc - zb + 0.5, R_VIS_FOND, 0, zb).union(box_span(R_VIS_FOND, idia / 2 + 0.5, -4.5, 4.5, zb, zc + 0.5)).intersect(cyl_z(od - 1, 60, z=zb))
        s = s.union(en_base(p.rotate((0, 0, 0), (0, 0, 1), a)))
    s = s.cut(cyl_z(d42, 8, z=58)).cut(cyl_z(be, 60, z=20)).cut(cyl_z(d42, 7, z=Z_BAS))
    l, h, sortie = L_ENCOCHE / 2, zc - zb - 0.6, G.P["phi_box"]                         # encoche des câbles, à flancs de 45°
    n = cq.Workplane("YZ").polyline([(-l, zb - 1), (l, zb - 1), (l, zb), (l - h, zb + h), (h - l, zb + h), (-l, zb)]).close().extrude(12).translate((idia / 2 - 4, 0, 0))
    for da in (-42, 42):                                                                # deux fentes pour attacher les câbles à la paroi
        n = n.union(box_span(idia / 2 - 3, od, -1.6, 1.6, zb + 2.5, zb + 8).rotate((0, 0, 0), (0, 0, 1), da))
    s = s.cut(n.rotate((0, 0, 0), (0, 0, 1), sortie))
    for x, y in vis_fond(A_BASE):
        s = s.cut(cyl_z(3.5, 8.2, x, y, zb)).cut(fente_ecrou_m3(x, y, zb + PEAU_M3[0]))                    # 1,5 mm libres au bout de la vis
    for x, y in TROUS_COURONNE:
        a = math.degrees(math.atan2(y, x))                                              # une petite table sous l'écrou, entre le fourreau et la paroi
        s = s.union(box_span(24.5, idia / 2 + 0.5, -4.5, 4.5, 55.0, 59.5).rotate((0, 0, 0), (0, 0, 1), a))
        s = s.cut(cyl_z(3.5, Z_SOCLE - 53.0, x, y, 54.0)).cut(fente_ecrou_m3(x, y, Z_SOCLE - PEAU_M3[1] - H_FENTE_M3))
    return s


TROUS_COURONNE = [(27.0 * math.cos(math.radians(120 * k)), 27.0 * math.sin(math.radians(120 * k))) for k in range(3)]
Z_VOILE = 69.5                                # dessus du voile de la couronne
TETE_M3 = 3.3                                 # profondeur des lamages de ses vis
GORGE = (31.4, 38.2, 2.0)                     # gorge de la couronne, sous les vis M5 des pieds : rayons, profondeur


R_AIMANT, R_HALL = 57.7, 58.4                 # origine d'azimut : aimant sur le dessus de la couronne (1,6 mm de matière de chaque côté), capteur au-dessus


def p_couronne():
    """Couronne d'azimut fixe, 132 dents au pas de 3 mm, centrée par la bague extérieure du 6806 haut, vissée sur le socle
    (3 vis M3 à tête noyée), avec l'ergot de butée."""
    r = tailler(ring_z(2 * RT, 108, ZA + E_SECT / 2 - Z_SOCLE, Z_SOCLE), 0, ZR, ZA)
    r = r.union(ring_z(109, G.ROULEMENTS["6806"]["be"], Z_VOILE - Z_SOCLE, Z_SOCLE))
    r = r.cut(cyl_z(42 + G.AJ["roulement"], 65.1 - Z_SOCLE, z=Z_SOCLE))                 # logement de centrage
    r = r.cut(ring_z(2 * GORGE[1], 2 * GORGE[0], 5, Z_VOILE - GORGE[2]))                 # le bout des vis des pieds tourne au-dessus sans rien toucher
    for x, y in TROUS_COURONNE:
        r = r.cut(cyl_z(3.5, 8, x, y, 63)).cut(cyl_z(6.4, 5, x, y, Z_VOILE - TETE_M3))
    r = r.union(box_span(R_BRIDE + 1.2, 54.5, -4, 4, Z_VOILE - 1, ZA + 2.5).rotate((0, 0, 0), (0, 0, 1), -90))
    r = r.union(box_span(53.5, 54.5, -4, 4, Z_VOILE - 1, ZA + E_SECT / 2).rotate((0, 0, 0), (0, 0, 1), -90))      # épaisseur derrière l'aimant
    a = math.radians(-90)                                                               # aimant Ø5 x 2, au milieu de la course (azimut 0)
    return r.cut(cyl_z(5.1, 3.0, R_AIMANT * math.cos(a), R_AIMANT * math.sin(a), ZA + E_SECT / 2 - 2.6))


EP_BAGUE, JEU_6806 = 4.5, 0.4                 # bague du moyeu ; le tube dépasse de 0,4 mm du 6806 bas. Serré, il se tasse de 0,1 ; le reste rattrape les arrondis du trancheur et l'épaulement du
                                              # socle, imprimé en surplomb : les roulements ne sont jamais pincés. Le poids tient la tête en bas : ce jeu en hauteur ne se sent pas
D_M8 = 8.4                                    # passage du boulon central
R_ERGOT = 52.6                                # bout de l'ergot de butée : 1,2 mm avant la paroi de la couronne


def crete(x, z0, sens):
    """Profil (x, z) d'une crête en V d'un pied de bras, à 45°, qui dépasse de la face z0 vers sens (+1 : le haut) ; sommet plat de 0,6 mm."""
    h = CRETES["h"]
    return [(x - h, z0), (x - 0.3, z0 + sens * (h - 0.3)), (x + 0.3, z0 + sens * (h - 0.3)), (x + h, z0)]


def rainurer(wp, xs, z0, sens, y=(-60.0, 60.0)):
    """Creuse dans la face z0 les rainures en V où entrent les crêtes, de part et d'autre du milieu, de y[0] à y[1]."""
    h = CRETES["h"]
    for x in xs:
        for sg in (-1, 1):
            v = [(sg * x - h - 0.5, z0 - sens * 0.5), (sg * x, z0 + sens * h), (sg * x + h + 0.5, z0 - sens * 0.5)]
            wp = wp.cut(cq.Workplane("XZ").polyline(v).close().extrude(y[1] - y[0]).translate((0, y[1], 0)))
    return wp


def p_moyeu():
    """Moyeu tournant : tube Ø30 dans les deux 6806 et bride Ø95 qui porte les bras, la potence et l'ergot de butée. Le boulon central M8 le traverse."""
    m = cyl_z(30 + G.AJ["moyeu"], ZP[0] - Z_BAS + JEU_6806, z=Z_BAS - JEU_6806).union(cyl_z(G.ROULEMENTS["6806"]["bi"], 2, z=65))
    m = m.union(cyl_z(2 * R_BRIDE, 11, z=ZP[0] - 11))
    m = m.union(box_span(R_BRIDE - 2, R_ERGOT, -4, 4, ZP[0] - 11, ZP[0]).rotate((0, 0, 0), (0, 0, 1), 90))
    m = m.cut(cyl_z(D_M8, 80, z=20))
    for x, y in TROUS_PIED:
        m = m.cut(cyl_z(5.6, 14, x, y, ZP[0] - 12))
        m = m.cut(hexa(cq.Plane(origin=(x, y, ZP[0] - 12), xDir=(1, 0, 0), normal=(0, 0, 1)), 8.25, 1 + 5.6))
    return rainurer(rainurer(m, CRETES["bas"], ZP[0], -1), CRETES["potence"], ZP[0], -1, (-24.3, 20.3))


def p_bague_moyeu():
    """Bague d'arrêt sous le 6806 bas, serrée contre le tube par le boulon central, qui garde aussi les couches du tube comprimées."""
    return ring_z(G.ROULEMENTS["6806"]["bi"], D_M8, EP_BAGUE, Z_BAS - JEU_6806 - EP_BAGUE)


def p_potence():
    """Potence, serrée sur le moyeu par le boulon central M8. Ses crêtes, dessous et dessus, la bloquent sur le moyeu et sous l'éclisse. Son tenon 40 x 20
    porte le bloc d'entraînement d'azimut. S'imprime sur le côté, sans support."""
    z0, z1 = ZP[0], ZP[1] - ECLISSE["ep"]
    b = box_span(-20, 20, Y_POT, 20, z0, z1)
    for x in CRETES["potence"]:
        for sg in (-1, 1):
            for z, s in ((z0, -1), (z1, 1)):
                b = b.union(cq.Workplane("XZ").polyline(crete(sg * x, z, s)).close().extrude(44).translate((0, 20, 0)))
    b = b.cut(cyl_z(D_M8, 40, z=z0 - 5)).cut(goutte(26.0, 40, (0, 0, Z_SERRE), (0, 0, 1), (1, 0, 0)))        # rondelle, écrou M8, clé à douille de 13
    b = b.cut(box_span(-2.4, 2.4, -R_HALL - 3, -24, z0 - 1, z0 + 2.2))              # capteur Hall A3144 à plat et ses fils
    for x, v in V_M5:
        b = b.cut(cyl_z(5.6, 30, x, -C + v, z0 - 1))
        b = b.cut(hexa(cq.Plane(origin=(x, -C + v, z0 - 1), xDir=(0, 1, 0), normal=(0, 0, 1)), 8.25, 1 + 6.0))
    return b


def p_eclisse():
    """Éclisse : relie les deux pieds et la potence par-dessus, prise sous les boulons des pieds. Les crêtes des pieds et de la potence entrent dans ses
    rainures : poussée ou tirée, elle ne glisse pas. S'imprime à plat, rainures dessous, sans support."""
    d, z0, z1 = ECLISSE["demi"], ZP[1] - ECLISSE["ep"], ZP[1]
    pts = [(-d, z1), (d, z1), (d, z0 + 2.3), (d - 2.3, z0), (-d + 2.3, z0), (-d, z0 + 2.3)]        # chanfrein : congé au fond de l'entaille du pied ; il laisse 1,2 mm au bord des rainures
    e = cq.Workplane("XZ").polyline(pts).close().extrude(40).translate((0, 20, 0)).edges("|Z").fillet(3)
    e = rainurer(e, CRETES["haut"] + CRETES["potence"], z0, 1)
    for x, y in TROUS_PIED:                                           # rondelle, et la tête de vis à moitié noyée : le cadre du panneau passe au-dessus
        e = e.cut(cyl_z(5.6, 20, x, y, z0 - 5)).cut(cyl_z(15.6, 5, x, y, z1 - ECLISSE["lamage"]))
        e = e.cut(box_span(x - 7.8, x + 7.8, *sorted((y, math.copysign(21.0, y))), z1 - ECLISSE["lamage"], z1 + 1))      # ouvert sur le bord : pas de paroi de 1,2 mm, et l'eau s'écoule
    return e


BLEU = cq.Color(0.10, 0.45, 0.75)              # couleur des vis sans fin et de leurs molettes, dans les fichiers 3D
X_GENOU, Z_GENOU = 134.0, 200.0               # renfort intérieur du bras : de x = 134 au pied à la largeur du tenon à z = 200
RAINURE = (-13.2, -8.7, 5.0, 9.3)             # encoche du pied où s'accroche la console de la boîte : rainure (y, y), profondeur de l'encoche, de la rainure


def percer_tenon(b, xc, sg, bloc_):
    """Trous des boulons du palier, et du bloc d'entraînement si bloc_, dans le haut d'un bras (face côté panneau en xc) ; écrous noyés côté panneau."""
    for y, z in [(sg * y, ZT + z) for y, z in VIS_PALIER] + ([(x, ZT - C + v) for x, v in V_M5] if bloc_ else []):
        b = b.cut(cyl_x(5.6, 40, xc - 5, y, z))
        b = b.cut(hexa(cq.Plane(origin=(xc - 1, y, z), xDir=(0, 0, 1), normal=(1, 0, 0)), 8.25, 1 + 6.0))
    return b


def p_bras(sg):
    """Bras-caisson en L (sg = 1 : droit) : pied boulonné sur la bride du moyeu, montant renforcé vers l'intérieur, tenon
    40 x 20 en haut pour le palier de l'axe (et le bloc d'élévation à droite). 200 mm de haut, 40 mm d'épaisseur constante :
    s'imprime couché, sans support, avec les couches dans le plan des efforts."""
    xe = XD + 10 if sg > 0 else -(XG - 10)
    xc = xe - 20.0
    xb, ze, xf = 20.1, ZP[1] - ECLISSE["ep"], ECLISSE["demi"] + 0.2                                   # bout du pied, fond de l'entaille de l'éclisse
    pts = [(xb, ZP[0])] + [p for x in CRETES["bas"] for p in crete(x, ZP[0], -1)] + [(xe, ZP[0]), (xe, H_PROF), (xc, H_PROF), (xc, Z_GENOU), (X_GENOU, ZP[1]),
           (xf, ZP[1]), (xf, ze + 2), (xf - 2, ze)] + [p for x in reversed(CRETES["haut"]) for p in reversed(crete(x, ze, 1))] + [(xb, ze)]
    b = cq.Workplane("XZ").polyline(pts).close().extrude(40).translate((0, 20, 0))
    b = b.edges(cq.selectors.BoxSelector((X_GENOU - 1, -30, ZP[1] - 1), (X_GENOU + 1, 30, ZP[1] + 1))).fillet(10)
    b = b.edges(cq.selectors.BoxSelector((xe - 1, -30, ZP[0] - 1), (xe + 1, 30, ZP[0] + 1))).fillet(6)
    for x, y in TROUS_PIED:
        if x > 0:
            b = b.cut(cyl_z(5.6, 40, x, y, ZP[0] - 5))
    b = percer_tenon(b, xc, sg, sg > 0)
    if sg > 0:
        b = b.cut(cyl_y(4.5, 2.5, XD - 5.0, -21.0, ZT + Z_VIS_FDC))   # le bout de la vis du fin de course ne touche pas le bras
    x, z, (y0, y1, p, q) = X_VIS_BRAS, Z_VIS_BRAS, RAINURE            # console de la boîte : son boulon, l'écrou glissé par-dessous, et l'encoche du crochet
    b = b.cut(cyl_y(5.6, 14, x, -21, z)).cut(box_span(x - 4.1, x + 4.1, -15.4, -10.0, ZP[0] - 1, z + 4.75))
    r = cq.Workplane("YZ").polyline([(-21, ZP[1] + 1), (-21, ZP[1] - p), (y0, ZP[1] - p), (y0, ZP[1] - q), (y1, ZP[1] - q), (y1 + q, ZP[1]), (y1 + q, ZP[1] + 1)]).close()
    b = b.cut(r.extrude(X_CONSOLE[3] - X_CONSOLE[0] + 1.0).translate((X_CONSOLE[0] - 0.5, 0, 0)))
    return b if sg > 0 else b.mirror("YZ")


def p_console(sg):
    """Console de la boîte (sg = 1 : droite) : un pied contre le bras, dont le crochet entre dans une rainure et porte le poids, un dos où la boîte se
    visse, une semelle qui la porte (1 mm de mousse entre les deux), et une joue à l'extérieur, qui ferme l'angle. Le dos n'a que 8 mm d'épaisseur là
    où passe le bas du cadre du panneau. S'imprime couchée sur sa joue, sans support, avec les couches dans le plan des efforts."""
    zb, dz = Z_BOITE + BO.VIS_FOND[1], 12.0
    bas, haut, bout = Z_BOITE - BO.FOND[1] / 2 - 1.0, zb + dz, Y_BOITE - 64.0
    y0, y1, p, q = RAINURE
    crochet = [(-20, ZP[1] - p + 0.2), (y0 + 0.2, ZP[1] - p + 0.2), (y0 + 0.2, ZP[1] - q + 0.3), (y1 - 0.3, ZP[1] - q + 0.3), (y1 - 0.3, ZP[1])]
    devant = [(-37.2, ZP[1]), (-40.2, ZP[1] + 3), (-40.2, 139), (-37, 142.2), (-37, haut - 4), (-41, haut), (Y_BOITE, haut)]
    semelle = [(Y_BOITE, bas), (bout, bas - 64.0 * math.tan(math.radians(BO.DEPOUILLE)))]
    joue = [(Y_BOITE, 174), (-58, 148), (-66, 132), (bout, 121)]
    dessous = [(bout, 110), (-104, 105), (-43, 105), (-43, ZP[0])]
    ame = [(bout, 108), (-86, 90), (-60, ZP[0])]
    x0, x1, x2, x3 = X_CONSOLE
    tranche = lambda a, b, pts: cq.Workplane("YZ").polyline([(-20, ZP[0]), *crochet] + devant + pts).close().extrude(b - a).translate((a, 0, 0))
    c = tranche(x0, x1, semelle + dessous).union(tranche(x1, x2, semelle + ame)).union(tranche(x2, x3, joue + ame))          # le crochet descend jusqu'au plateau
    x, z, haut_ = X_VIS_BRAS, Z_VIS_BRAS, (-1, 0, 0)                  # boulon du bras : tête derrière, dans un puits
    c = c.cut(goutte(5.6, 30, (x, -19, z), (0, -1, 0), haut_)).cut(goutte(16.0, 30, (x, -33.0, z), (0, -1, 0), haut_).intersect(box_span(x0 - 1, x1, -50, -30, 0, 104)))
    x = BO.VIS_FOND[0]                                                # boulon de la boîte : écrou noyé côté panneau
    c = c.cut(cyl_y(5.6, 30, x, -50, zb)).cut(hexa(cq.Plane(origin=(x, Y_BOITE + 6.0, zb), xDir=(1, 0, 0), normal=(0, 1, 0)), 8.25, 12))
    return c if sg > 0 else c.mirror("YZ")


def p_capteur_boitier():
    """Boîtier du capteur solaire, celui de generate_tracker.py : quatre logements où les BPW34 entrent par en dessous, un plancher percé d'une fenêtre
    au-dessus de chaque puce, une croix d'ombre de 20 mm. Deux rainures le long de ses flancs glissent dans les rails de l'équerre : aucune vis."""
    c = G.CAPTEUR
    a, m, e = c["cote"] / 2, c["mur"] / 2, c["plancher"]
    b = box_span(-a, a, -a, a, -c["corps"], e)
    b = b.union(box_span(-m, m, -a, a, e - 0.5, e + c["h"])).union(box_span(-a, a, -m, m, e - 0.5, e + c["h"]))
    lx, ly, f = c["bpw"][0] / 2 + c["jeu"], c["bpw"][1] / 2 + c["jeu"], c["fenetre"] / 2
    for x, y in G.xy_photodiodes():
        b = b.cut(box_span(x - lx, x + lx, y - ly, y + ly, -c["corps"] - 1, 0)).cut(box_span(x - f, x + f, y - f, y + f, -1, e + 0.01))
    z0 = -c["corps"]
    for sg in (-1, 1):                                                # rainures à 45° vers le haut : elles s'impriment sans support
        r = [(sg * (a + 1), z0 + 1.8), (sg * (a - 1.7), z0 + 1.8), (sg * (a - 1.7), z0 + 3.4), (sg * (a + 1), z0 + 6.1)]
        b = b.cut(cq.Workplane("XZ").polyline(r).close().extrude(2 * a + 2).translate((0, a + 1, 0)))
    return b


def p_capteur_support():
    """Équerre du capteur solaire, un profilé qui s'imprime debout : âme contre le petit côté du cadre, tenue par une seule vis M3 (un rebord sous le
    cadre l'empêche de tourner), et deux rails où le boîtier glisse jusqu'à une butée. Les fils passent dans la fente."""
    c = G.CAPTEUR
    a, t = c["cote"] / 2, c["ep"]
    x0, zp = G.P["pan_L"] / 2 - G.X_CAPTEUR, -c["corps"]                                # face du cadre ; dessous du boîtier
    zd = G.P["pan_back"] - c["z"]                                                       # dos du cadre
    j = 0.15
    pts = [(x0, zd - j), (x0 - 7, zd - j), (x0 - 7, zd - j - 2.4), (x0 + t, zd - j - 2.4), (x0 + t, zp - t - 3), (x0 + t + 3, zp - t), (a + 3.5, zp - t)]
    pts += [(a + 3.5, zp + 5.0), (a - 1.5 + j, zp + 3.4 - 2 * j), (a - 1.5 + j, zp + 1.8 + j), (a + j, zp + 1.8 + j), (a + j, zp)]
    pts += [(-a - j, zp), (-a - j, zp + 1.8 + j), (-a + 1.5 - j, zp + 1.8 + j), (-a + 1.5 - j, zp + 3.4 - 2 * j), (x0, zp + 5.6)]
    s = cq.Workplane("XZ").polyline(pts).close().extrude(2 * a + 2.0).translate((0, a, 0))                      # de y = -a - 2 à a
    s = s.union(box_span(x0, a + 3.5, -a - 2.0, -a - j, zp - t, zp + 5.0))                                       # butée
    p = c["passage"] / 2
    s = s.cut(box_span(-p, p, -p, a + 1, zp - t - 7, zp + 0.01).cut(box_span(x0 - 1, x0 + t, -99, 99, -99, 99)))
    return s.cut(goutte(3.5, t + 2, (x0 - 1, 0, c["z_vis"] - c["z"]), (1, 0, 0), (0, 1, 0)))


# ---------------------------------------------------------------------------
# ENREGISTREMENT ET ASSEMBLAGE

IMPRIMEES = {"Fond_Socle": 1, "Mors_Trepied": 1, "Socle": 1, "Couronne_Azimut": 1, "Moyeu": 1, "Bague_Moyeu": 1, "Berceau": 2, "Vis_Sans_Fin": 2, "Molette_Vis": 2,
             "Palier_Axe": 2, "Bague_Axe": 2, "Bras_Droit": 1, "Bras_Gauche": 1, "Potence": 1, "Eclisse": 1, "Console_Boite_Droite": 1, "Console_Boite_Gauche": 1,
             "Ferrure_Secteur": 1, "Ferrure_Gauche": 1, "Support_Fin_Course": 1, "Capteur_Solaire_Boitier": 1, "Capteur_Solaire_Support": 1, "Support_Plaque": 1}
# Masse réelle d'une pièce imprimée (g), d'après PrusaSlicer avec les réglages du README § 2 (4 périmètres, 40 % ou 100 %). Les contrôles
# prennent les pièces pleines, plus lourdes (prudent pour les moteurs) ; le basculement prend celles-ci (plus légère, la tête bascule plus tôt).
MASSE_IMPRIMEE = {"Fond_Socle": 35.7, "Mors_Trepied": 13.7, "Socle": 73.5, "Couronne_Azimut": 121.4, "Moyeu": 133.3, "Bague_Moyeu": 4.5, "Berceau": 46.3,
                  "Vis_Sans_Fin": 5.9, "Molette_Vis": 3.6, "Palier_Axe": 51.5, "Bague_Axe": 1.7, "Bras_Droit": 209, "Bras_Gauche": 192, "Potence": 102.5, "Eclisse": 38.8,
                  "Console_Boite_Droite": 65.9, "Console_Boite_Gauche": 65.9, "Ferrure_Secteur": 80.2, "Ferrure_Gauche": 20.4, "Support_Fin_Course": 9.5,
                  "Capteur_Solaire_Boitier": 18.1, "Capteur_Solaire_Support": 11.7, "Support_Plaque": 20.8}
PLAN_EL = cq.Plane(origin=(XS, 0, ZT - C), xDir=(0, 1, 0), normal=(1, 0, 0))
PLAN_AZ = cq.Plane(origin=(0, -C, ZA), xDir=(1, 0, 0), normal=(0, 0, 1))


def pieces_communes():
    """Fond du socle, moteurs, roulements, visserie M3, panneau et capteur solaire : fonctions de generate_tracker.py."""
    reg, acier, petg, col = G.reg, "Acier (visserie)", "PETG", G.COL
    reg("Roulement_6806", G.roulement_z("6806"), "Acier 440C", col["roulement"], "Roulement d'azimut 6806ZZ 30 x 42 x 7")
    reg("Roulement_608", G.roulement_x("608"), "Acier 440C", col["roulement"], "Roulement d'élévation 608ZZ 8 x 22 x 7")
    reg("Roulement_6800", p_6800(), "Acier 440C", col["roulement"], "Roulement des vis sans fin 6800ZZ 10 x 19 x 5")
    for axe, nom in (("Azimut", "d'azimut"), ("Elevation", "d'élévation")):
        reg(f"Moteur_{axe}_28BYJ", p_moteur(False), "moteur", cq.Color(0.74, 0.75, 0.78), f"Moteur pas à pas {nom} : {G.MOT_28['nom']}")
    reg("Arbre_28BYJ", p_moteur(True), "Laiton", col["brass"], "Arbre du 28BYJ-48, Ø5 à deux méplats")
    reg("Ecrou_M3", G.p_ecrou_m3(), acier, col["rondelle"], "Écrou M3 (ISO 4032)")
    reg("Vis_CHC_M3x12", G.p_vis_chc(3.0, 12.0), acier, col["vis"], "Vis CHC M3x12 (ISO 4762)")
    reg("Cadre_Panneau", p_cadre(), "Al 6063-T5", col["alu"], "Cadre du panneau 356 x 253 x 30, percé pour les ferrures")
    reg("Lamine_PV", G.p_lamine(), "Verre 3,2 mm + EVA + backsheet (eq)", col["pv_bg"], "Verre + EVA + face arrière")
    cellules, cw, ch = G.p_cellules()
    reg("Cellules_PV", cellules, "Silicium polycristallin", col["pv"], f"{G.P['cell_nx'] * G.P['cell_ny']} cellules {cw:.1f}x{ch:.1f}")
    reg("Boite_Jonction", G.p_boite_jonction(), "PPO (boîte de jonction)", col["black"], "Boîte de jonction + presse-étoupe")
    reg("Capteur_Solaire_Boitier", p_capteur_boitier(), petg, col["black"], f"Capteur solaire : boîtier noir, croix d'ombre de {G.CAPTEUR['h']:g} mm")
    reg("Capteur_Solaire_Support", p_capteur_support(), petg, col["u"], "Équerre du capteur solaire, vissée sur le petit côté du cadre")
    reg("Photodiode_BPW34", G.p_bpw34(), "Époxy transparent + silicium", col["cell"], "Photodiode BPW34 (Vishay)")
    # le verre reçoit ce qui manque pour que le panneau complet ait sa masse
    G.MASS_TARGET["Lamine_PV"] = G.P["pan_masse"] - sum(v.Volume() * G.MAT[G.PARTS[k][1]] * 1e-9 for k in ("Cadre_Panneau", "Cellules_PV", "Boite_Jonction")
                                                        for v in G.PARTS[k][0].vals())


def construire():
    """Construit toutes les pièces dans G.PARTS (environ une minute)."""
    regler()
    G.PARTS.clear()
    pieces_communes()
    reg, acier, petg = G.reg, "Acier (visserie)", "PETG"
    reg("Fond_Socle", p_fond(), petg, G.COL["socle"], "Fond du socle, serré sur le manchon du trépied")
    reg("Mors_Trepied", p_mors(), petg, G.COL["chape"], "Mors : serre le manchon du trépied contre le fond")
    reg("Socle", p_socle(), petg, G.COL["socle"], "Socle, roulements d'azimut écartés")
    reg("Couronne_Azimut", p_couronne(), petg, G.COL["brass"], "Couronne d'azimut, 132 dents")
    reg("Moyeu", p_moyeu(), petg, G.COL["chape"], "Moyeu d'azimut")
    reg("Bague_Moyeu", p_bague_moyeu(), petg, G.COL["chape"], "Bague d'arrêt du moyeu")
    reg("Berceau", p_berceau(), petg, G.COL["chape"], "Berceau : bloc d'entraînement (le même pour les deux axes)")
    reg("Palier_Axe", p_palier_axe(), petg, G.COL["u"], "Palier de l'axe d'élévation (le même des deux côtés)")
    reg("Ferrure_Secteur", p_ferrure_secteur(), petg, G.COL["brass"], "Ferrure droite et secteur d'élévation")
    reg("Ferrure_Gauche", p_ferrure_gauche(), petg, G.COL["u"], "Ferrure gauche")
    reg("Bras_Droit", p_bras(1), petg, G.COL["u"], "Bras droit, caisson en L")
    reg("Bras_Gauche", p_bras(-1), petg, G.COL["u"], "Bras gauche, caisson en L")
    reg("Potence", p_potence(), petg, G.COL["socle"], "Cœur et potence d'azimut")
    reg("Eclisse", p_eclisse(), petg, G.COL["chape"], "Éclisse : relie les deux pieds des bras")
    reg("Console_Boite_Droite", p_console(1), petg, G.COL["chape"], "Console droite de la boîte électronique")
    reg("Console_Boite_Gauche", p_console(-1), petg, G.COL["chape"], "Console gauche de la boîte électronique")
    BO.enregistrer()
    reg("Support_Fin_Course", p_support_fdc(), petg, G.COL["chape"], "Support du fin de course d'élévation")
    reg("Micro_Rupteur", p_micro_rupteur(), "PPO (boîte de jonction)", G.COL["black"], "Micro-rupteur du fin de course")
    reg("Vis_Sans_Fin", p_vis_sans_fin(), petg, BLEU, "Vis sans fin imprimée, un filet au pas de 3 (la même pour les deux axes)")
    reg("Molette_Vis", p_molette(), petg, BLEU, "Molette du bout de la vis sans fin")
    reg("Bague_Axe", p_bague_axe(), petg, G.COL["chape"], "Bague de l'axe d'élévation")
    reg("Vis_M5x25", p_vis_m5(25), acier, G.COL["vis"], "Vis M5 x 25 à tête bombée (ISO 7380) et rondelle de 12")
    reg("Vis_M5x40", p_vis_m5(40, False), acier, G.COL["vis"], "Vis M5 x 40 à tête bombée (ISO 7380)")
    reg("Rondelle_M5", cyl_z(*RONDELLE_5).cut(cyl_z(5.3, 3, z=-1)), acier, G.COL["rondelle"], "Rondelle moyenne M5, 12 x 1")
    reg("Ecrou_M5", p_ecrou_m5(), acier, G.COL["rondelle"], "Écrou M5 (ISO 4032)")
    reg("Vis_H_M8x80", p_vis_h_m8(80), acier, G.COL["vis"], "Vis H M8 x 80, boulon central de la tête")
    reg("Vis_H_M8x40", p_vis_h_m8(40), acier, G.COL["vis"], "Vis H M8 x 40, axe d'élévation")
    reg("Vis_H_M8x30", p_vis_h_m8(30), acier, G.COL["vis"], "Vis H M8 x 30, ou M8 x 80 sciée, axe d'élévation")
    reg("Ecrou_M8", p_ecrou_m8(), acier, G.COL["rondelle"], "Écrou M8 (ISO 4032)")
    reg("Rondelle_M8", cyl_x(*RONDELLE_8, 0).cut(cyl_x(8.4, 4, -1)), acier, G.COL["rondelle"], "Rondelle moyenne M8, 18 x 1,5")
    reg("Tige_Coeur", cyl_x(COEUR["d"], COEUR["L"], COEUR["fond"]), acier, G.COL["vis"], "Tige en métal de 4 mm, longue de 62, au cœur de la vis sans fin")


def loc_x(x, y, z, sens=1):
    """Pose une pièce d'axe X (origine à sa face x = 0) en (x, y, z), retournée si sens = -1."""
    return trans(x, y, z) * (Location() if sens > 0 else rot((0, 0, 1), 180))


def bloc(nom, plan, kappa):
    """Bloc d'entraînement complet (berceau, vis sans fin et ses roulements, molette, moteur) ; kappa : angle de la vis."""
    a = cq.Assembly(name=f"SA_Bloc_{nom}", loc=Location(plan))
    G.add(a, "Berceau", None, f"Berceau_{nom}")
    tour = rot((1, 0, 0), kappa)                                       # filet vrai, centré sur la roue
    G.add(a, "Vis_Sans_Fin", tour, f"Vis_Sans_Fin_{nom}")
    G.add(a, "Molette_Vis", tour, f"Molette_Vis_{nom}")
    G.add(a, "Tige_Coeur", tour, f"Tige_Coeur_{nom}")
    for s in (-1, 1):
        G.add(a, "Roulement_6800", trans(U0 if s > 0 else -U0 - R6800["B"], 0, 0), f"Roulement_6800_{nom}_{s}")
    G.add(a, "Arbre_28BYJ", tour * Location(cq.Plane(origin=(U_MOT, 0, 0), xDir=(0, 0, -1), normal=(1, 0, 0))), f"Arbre_28BYJ_{nom}")
    G.add(a, f"Moteur_{nom}_28BYJ", rot((1, 0, 0), A_MOT) * Location(cq.Plane(origin=(U_MOT, 0, 0), xDir=(0, -1, 0), normal=(1, 0, 0))))
    for i, (y, z) in enumerate(oreilles()):
        G.add(a, "Vis_CHC_M3x12", G.loc_vis((U_MOT - G.MOT_28["oreille_ep"], y, z), (1, 0, 0)), f"Vis_CHC_M3x12_{nom}_{i}")
        G.add(a, "Ecrou_M3", trans(U_MOT + 9.0, y, z) * rot((0, 1, 0), -90) * rot((0, 0, 1), 30), f"Ecrou_M3_{nom}_{i}")
    for i, (x, y) in enumerate(V_M5):
        G.add(a, "Vis_M5x25", trans(x, y, W_EXT), f"Vis_M5x25_{nom}_{i}")
        G.add(a, "Ecrou_M5", trans(x, y, D_PROF - 4.0 - H_ECROU_5) * rot((0, 0, 1), 30), f"Ecrou_M5_{nom}_{i}")
    return a


def serrage():
    """[(nom, pièce, pose)] : les deux boulons M5 x 40 qui serrent le mors sur le manchon du trépied, têtes du côté libre."""
    vers = lambda x, y, s: rot((0, 0, 1), A_BASE) * Location(cq.Plane(origin=(x, y, ZM), xDir=(1, 0, 0), normal=(0, s, 0)))
    r = []
    for i, x in enumerate((-X_SERRE, X_SERRE)):
        r += [(f"Vis_M5x40_serrage_{i}", "Vis_M5x40", vers(x, Y_TETE + 1.0, 1)), (f"Rondelle_M5_serrage_{i}", "Rondelle_M5", vers(x, Y_TETE, 1)),
              (f"Rondelle_M5_serrage_ecrou_{i}", "Rondelle_M5", vers(x, Y_ECROU, -1)), (f"Ecrou_M5_serrage_{i}", "Ecrou_M5", vers(x, Y_ECROU - RONDELLE_5[1], -1) * rot((0, 0, 1), 30))]
    return r


def boite(visserie=True):
    """La boîte et son contenu, ses deux consoles et leur visserie (repère de la tête)."""
    a = cq.Assembly(name="SA_Boite")
    for n in (*BO.MASSES, "Support_Plaque"):
        G.add(a, n, trans(0, Y_BOITE, Z_BOITE))
    for nom, piece, loc in BO.traversees():                                               # presse-étoupes, interrupteur, aérateur, antenne
        G.add(a, piece, trans(0, Y_BOITE, Z_BOITE) * loc, nom)
    for sg, cote in ((1, "Droite"), (-1, "Gauche")):
        G.add(a, f"Console_Boite_{cote}")
    if visserie:
        vers = lambda x, y, z, s: Location(cq.Plane(origin=(x, y, z), xDir=(1, 0, 0), normal=(0, s, 0)))
        for i, sg in enumerate((1, -1)):                                                  # têtes derrière la console, écrous dans le pied du bras
            G.add(a, "Vis_M5x25", vers(sg * X_VIS_BRAS, -33.0, Z_VIS_BRAS, -1), f"Vis_M5x25_console_{i}")
            G.add(a, "Ecrou_M5", vers(sg * X_VIS_BRAS, -15.0, Z_VIS_BRAS, 1) * rot((0, 0, 1), 30), f"Ecrou_M5_console_{i}")
        for i, (x, dz) in enumerate(BO.TROUS_FOND):                                       # têtes dans la boîte, écrous côté panneau
            y, z = Y_BOITE - BO.PAROI, Z_BOITE + dz
            G.add(a, "Vis_M5x25", vers(x, y - BO.JOINT, z, -1), f"Vis_M5x25_boite_{i}")
            G.add(a, "Ecrou_M5", vers(x, Y_BOITE + 6.0, z, 1), f"Ecrou_M5_boite_{i}")
    return a


def assembler(el=40.0, az=0.0, visserie=True, panneau=True, electronique=True):
    A = cq.Assembly(name="Tete_Rotative_Fourche")
    f = cq.Assembly(name="SA_Tete_Fixe")
    G.add(f, "Fond_Socle")
    G.add(f, "Mors_Trepied")
    G.add(f, "Socle")
    G.add(f, "Roulement_6806", trans(0, 0, 58.0), "Roulement_6806_1")
    G.add(f, "Roulement_6806", trans(0, 0, Z_BAS), "Roulement_6806_2")
    G.add(f, "Couronne_Azimut")
    if visserie:
        for k, p in enumerate(vis_fond(A_BASE)):
            G.add(f, "Vis_CHC_M3x12", G.loc_vis((*p, Z_FOND - 5.8), (0, 0, 1)), f"Vis_CHC_M3x12_fond_{k}")
            G.add(f, "Ecrou_M3", trans(*p, Z_FOND + PEAU_M3[0]) * rot((0, 0, 1), math.degrees(math.atan2(p[1], p[0])) + TOUR_ECROU_M3), f"Ecrou_M3_fond_{k}")
        for nom, piece, loc in serrage():
            G.add(f, piece, loc, nom)
        for k, (x, y) in enumerate(TROUS_COURONNE):
            G.add(f, "Vis_CHC_M3x12", G.loc_vis((x, y, Z_VOILE - TETE_M3), (0, 0, -1)), f"Vis_CHC_M3x12_couronne_{k}")
            G.add(f, "Ecrou_M3", trans(x, y, Z_SOCLE - PEAU_M3[1] - 2.4) * rot((0, 0, 1), math.degrees(math.atan2(y, x)) + TOUR_ECROU_M3), f"Ecrou_M3_couronne_{k}")
    A.add(f, name="SA_Tete_Fixe")

    h = cq.Assembly(name="SA_Tete_Orientable")
    for n in ("Moyeu", "Bague_Moyeu", "Bras_Droit", "Bras_Gauche", "Potence", "Eclisse"):
        G.add(h, n)
    G.add(h, "Palier_Axe", None, "Palier_Axe_D")
    G.add(h, "Palier_Axe", trans(XG + XD, 0, 0) * rot((0, 0, 1), 180), "Palier_Axe_G")
    G.add(h, "Roulement_608", trans(HW + E_BASE + E_SECT, 0, ZT), "Roulement_608_Axe_D")
    G.add(h, "Roulement_608", trans(-(HW + E_GAUCHE) - R608["B"], 0, ZT), "Roulement_608_Axe_G")
    h.add(bloc("Azimut", PLAN_AZ, 90.0 + ZR * az), name="SA_Bloc_Azimut")
    h.add(bloc("Elevation", PLAN_EL, 90.0 - ZR * el), name="SA_Bloc_Elevation")
    G.add(h, "Support_Fin_Course")
    G.add(h, "Micro_Rupteur", Location(plan_fdc()))
    if visserie:
        G.add(h, "Vis_CHC_M3x12", G.loc_vis((XD - 5.0, -32.25, ZT + Z_VIS_FDC), (0, 1, 0)), "Vis_CHC_M3x12_fdc")
        G.add(h, "Ecrou_M3", Location(cq.Plane(origin=(XD - 5.0, -22.7, ZT + Z_VIS_FDC), xDir=(1, 0, 0), normal=(0, 1, 0))), "Ecrou_M3_fdc")
        debout = rot((0, 1, 0), -90)                                                    # +X -> +Z : boulon central, tête en bas, écrou dans la potence
        bas = Z_BAS - JEU_6806 - EP_BAGUE - RONDELLE_8[1]
        for nom, piece, z in (("Vis_H_M8x80", "Vis_H_M8x80", bas), ("Rondelle_M8_1", "Rondelle_M8", bas), ("Rondelle_M8_2", "Rondelle_M8", Z_SERRE),
                              ("Ecrou_M8_moyeu", "Ecrou_M8", Z_SERRE + RONDELLE_8[1])):
            G.add(h, piece, trans(0, 0, z) * debout, nom)
        for i, (x, y) in enumerate(TROUS_PIED):                                         # éclisse et pieds des bras sur la bride du moyeu
            G.add(h, "Rondelle_M5", trans(x, y, ZP[1] - ECLISSE["lamage"]), f"Rondelle_M5_pied_{i}")
            G.add(h, "Vis_M5x40", trans(x, y, ZP[1] - ECLISSE["lamage"] + RONDELLE_5[1]), f"Vis_M5x40_pied_{i}")
            G.add(h, "Ecrou_M5", trans(x, y, ZP[0] - 5.5 - H_ECROU_5), f"Ecrou_M5_base_{i}")
        for sg, x, sx in (("D", XD, 1), ("G", XG, -1)):                                 # paliers de l'axe sur les bras
            for i, (y, z) in enumerate(VIS_PALIER):
                pl = cq.Plane(origin=(x + sx * 15.1, sx * y, ZT + z), xDir=(0, 1, 0), normal=(sx, 0, 0))
                G.add(h, "Vis_M5x25", Location(pl), f"Vis_M5x25_palier_{sg}{i}")
                pl = cq.Plane(origin=(x - sx * (4.0 + H_ECROU_5), sx * y, ZT + z), xDir=(0, 1, 0), normal=(sx, 0, 0))
                G.add(h, "Ecrou_M5", Location(pl) * rot((0, 0, 1), 30), f"Ecrou_M5_palier_{sg}{i}")
    if electronique:
        h.add(boite(visserie), name="SA_Boite")
    h.add(panneau_assy(visserie, panneau), name="SA_Panneau", loc=trans(0, 0, ZT) * rot((1, 0, 0), el - 90.0))
    A.add(h, name="SA_Tete_Orientable", loc=rot((0, 0, 1), az))
    return A


def panneau_assy(visserie=True, panneau=True):
    """Partie qui bascule (repère de l'axe d'élévation)."""
    p = cq.Assembly(name="SA_Panneau")
    G.add(p, "Ferrure_Secteur")
    G.add(p, "Ferrure_Gauche")
    xt = HW + 5.6                                                     # dessous des têtes M8
    # empilage : ferrure, 608, bague d'axe au travers de la lèvre du palier, écrou
    for sg, xf, vis, cote in ((1, HW + E_BASE + E_SECT, "Vis_H_M8x40", "D"), (-1, HW + E_GAUCHE, "Vis_H_M8x30", "G")):      # 40 mm à gauche : la tête ferait 351 mm de large
        pose = lambda n, d, nom: G.add(p, n, loc_x(sg * d, 0, 0, sg), nom)
        pose(vis, xt, f"{vis}_{cote}")
        pose("Bague_Axe", xf + R608["B"], f"Bague_Axe_{cote}")
        pose("Ecrou_M8", xf + R608["B"] + LEVRE + GARDE_LEVRE + 3.0, f"Ecrou_M8_{cote}")
    y0, z0 = -AX[0], -AX[1]
    if visserie:
        for sg in (-1, 1):
            for i, (y, z) in enumerate(VIS_FERR[sg], 1):
                G.add(p, "Vis_CHC_M3x12", G.loc_vis((sg * (HW + 7.0), y0 + y, z0 + z), (-sg, 0, 0)), f"Vis_CHC_M3x12_{sg}_{i}")
                G.add(p, "Ecrou_M3", trans(sg * ECROU_X, y0 + y, z0 + z) * rot((0, 1, 0), -90 * sg), f"Ecrou_M3_ferrure_{sg}_{i}")
    if panneau:
        pan = cq.Assembly(name="Panneau")
        for n in ("Cadre_Panneau", "Lamine_PV", "Cellules_PV", "Boite_Jonction"):
            G.add(pan, n)
        cap, c = cq.Assembly(name="Capteur"), G.CAPTEUR
        lc = trans(G.X_CAPTEUR, 0, c["z"])
        G.add(cap, "Capteur_Solaire_Support", lc)
        G.add(cap, "Capteur_Solaire_Boitier", lc)
        for i, (x, y) in enumerate(G.xy_photodiodes(), 1):
            G.add(cap, "Photodiode_BPW34", lc * trans(x, y, 0), f"Photodiode_BPW34_{i}")
        if visserie:
            G.add(cap, "Vis_CHC_M3x12", G.loc_vis((G.P["pan_L"] / 2 + c["ep"], 0, c["z_vis"]), (-1, 0, 0)), "Vis_CHC_M3x12_capteur")
            G.add(cap, "Ecrou_M3", trans(G.P["pan_L"] / 2 - 1.5, 0, c["z_vis"]) * rot((0, 1, 0), -90), "Ecrou_M3_capteur")
        pan.add(cap, name="Capteur", loc=rot((0, 0, 1), 180))
        p.add(pan, name="SA_Cadre", loc=trans(0, y0, z0 + DEC_PAN) * rot((0, 0, 1), 90))
    return p


# ---------------------------------------------------------------------------
# FICHIERS À IMPRIMER

X_, Y_, Z_ = (1, 0, 0), (0, 1, 0), (0, 0, 1)
ORIENT = {                                    # rotations (axe, angle) qui posent chaque pièce sur le plateau de l'imprimante
    "Fond_Socle": [(X_, 180)], "Mors_Trepied": [(X_, 180)], "Moyeu": [(X_, 180)], "Potence": [(Y_, -90)], "Berceau": [(X_, 90)], "Vis_Sans_Fin": [(Y_, -90)], "Molette_Vis": [(Y_, 90)],
    "Palier_Axe": [(Y_, 90)], "Bague_Axe": [(Y_, 90)], "Bras_Droit": [(X_, 90)], "Bras_Gauche": [(X_, 90)], "Console_Boite_Droite": [(Y_, 90)],
    "Console_Boite_Gauche": [(Y_, -90)], "Ferrure_Secteur": [(Y_, 90)], "Ferrure_Gauche": [(Y_, -90)], "Support_Fin_Course": [(Y_, 90)], "Capteur_Solaire_Support": [(X_, 90)],
    "Support_Plaque": [(X_, -90)]}


def poser(wp, rotations=()):
    """Pièce orientée pour l'impression, posée sur z = 0 et centrée."""
    for axe, a in rotations:
        wp = wp.rotate((0, 0, 0), axe, a)
    b = cq.Compound.makeCompound(wp.vals()).BoundingBox()
    return wp.translate((-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, -b.zmin))


def eprouvette():
    """À imprimer en premier, avec une vis sans fin : un morceau de couronne de 15 dents (elle doit y rouler sans forcer), trois logements de 6800 (jeu -0,1 ;
    prévu ; +0,1), un logement de 608, un logement d'écrou M5 et un bout de vis : il entre dans un 6800 et reçoit l'arbre du moteur. Et, pour l'azimut, un logement
    de 6806 et, posé à part au milieu, un bout du tube du moyeu : il entre dans le 6806."""
    n = 15
    pas = 2 * math.pi / ZR
    a0 = math.pi / 2 - n / 2 * pas
    part = [(0, 0)] + [(80 * math.cos(a0 + (n + 1) * pas * i / 6 - pas / 2), 80 * math.sin(a0 + (n + 1) * pas * i / 6 - pas / 2)) for i in range(7)]
    s = ring_z(2 * RT, 2 * (RT - 9), E_SECT, 0).intersect(cq.Workplane("XY").polyline(part).close().extrude(E_SECT))
    c = creux_dent(E_SECT / 2, -0.5, E_SECT + 0.5)
    s = cq.Workplane().add(s.val().cut(*[c.rotate(Vector(0, 0, 0), Vector(0, 0, 1), math.degrees(a0 + (i + 0.5) * pas)) for i in range(n)]))
    e = s.translate((0, -(RT - 9) + 2.0, 0)).union(box_span(-36, 36, -52, 3.0, 0, 6).edges("|Z").fillet(3))
    for i, d in enumerate((-0.1, 0.0, 0.1)):
        e = e.cut(cyl_z(D6800 + d, 5.2, -23 + 23 * i, -12, 1.0)).cut(cyl_z(14, 8, -23 + 23 * i, -12, -1))
    e = e.cut(cyl_z(D608, 5.2, -20, -36, 1.0)).cut(cyl_z(17, 8, -20, -36, -1)).cut(cyl_z(5.6, 8, 22, -36, -1))
    plat = (G.MOT_28["meplat"] + JEU_ARBRE) / 2                       # un bout de vis sans fin : portée d'un 6800 et douille de l'arbre
    e = e.union(cyl_z(D_PORTEE, 7.0, 3, -36, 5.5))
    e = e.cut(cyl_z(5 + JEU_ARBRE, 15, 3, -36, -1).intersect(box_span(-9, 15, -36 - plat, -36 + plat, -2, 15)))
    e = e.cut(hexa(cq.Plane(origin=(22, -36, 1.5), xDir=X_, normal=Z_), 8.25, 6))
    a = ring_z(50, 38, 6, 0).cut(cyl_z(42 + G.AJ["roulement"], 5.2, z=1.0)).union(ring_z(30 + G.AJ["moyeu"], 24, 9, 0))
    return e.union(a.translate((0, -74, 0)))


Z_BANC = 190.0                                # dessous de la semelle du support d'essai : le dessus de la table (repère de la tête)


def support_essai():
    """Support du banc d'essai : le haut du bras droit, sur une semelle à serrer au bord d'une table. On y monte les vraies pièces de l'axe d'élévation
    (berceau, vis sans fin, molette, moteur, palier, ferrure du secteur) et le moteur lève un poids, avant d'imprimer le reste de la tête. Rempli à 15 %."""
    x0, x1, z0 = XD - 10.0, XD + 10.0, Z_BANC
    pts = [(x0, z0), (x1 + 55, z0), (x1 + 55, z0 + 7), (x1 + 12, z0 + 7), (x1 + 2, z0 + 10), (x1, z0 + 12), (x1, H_PROF), (x0, H_PROF)]
    b = percer_tenon(cq.Workplane("XZ").polyline(pts).close().extrude(40).translate((0, 20, 0)), x0, 1, True)
    for x in (22.0, 45.0):                                            # vis à bois, si on n'a pas de serre-joint
        b = b.cut(cyl_z(5.0, 20, x1 + x, 0, z0 - 5))
    return b


def banc(el=61.0):
    """Le banc d'essai monté : [(nom, forme)], poids non compris."""
    tete = [(n, s) for n, s in G.flatten(assembler(el, 0.0, panneau=False, electronique=False)) if any(k in n for k in (
        "/SA_Bloc_Elevation/", "Palier_Axe_D", "Roulement_608_Axe_D", "palier_D", "Ferrure_Secteur", "Vis_H_M8x40_D", "Bague_Axe_D", "Ecrou_M8_D"))]
    return [("Support_Essai", support_essai().val())] + tete


def nom_fichier(n):
    """Nom du fichier d'une pièce : le suffixe _x2 rappelle celles qu'il faut imprimer deux fois."""
    return n + (f"_x{IMPRIMEES[n]}" if IMPRIMEES[n] > 1 else "")


def ecrire_pieces():
    os.makedirs(OUT_IMPR, exist_ok=True)
    for f in os.listdir(OUT_IMPR):
        if f.endswith((".stl", ".step")):
            os.remove(os.path.join(OUT_IMPR, f))
    liste = [(os.path.join(OUT_IMPR, nom_fichier(n)), poser(G.PARTS[n][0], ORIENT.get(n, ()))) for n in IMPRIMEES]
    liste.append((os.path.join(OUT, "Eprouvette_Ajustements"), poser(eprouvette())))
    liste.append((os.path.join(OUT, "Support_Essai"), poser(support_essai(), [(X_, 90)])))
    for chemin, wp in liste:
        cq.exporters.export(wp, chemin + ".stl", tolerance=0.02, angularTolerance=0.15)
        cq.exporters.export(wp, chemin + ".step")
        b = cq.Compound.makeCompound(wp.vals()).BoundingBox()
        print(f"  {os.path.basename(chemin):28s} {b.xlen:6.1f} x {b.ylen:6.1f} x {b.zlen:5.1f} mm")
    print(f"  {sum(IMPRIMEES.values())} pièces à imprimer ({len(IMPRIMEES)} fichiers) ; avant elles, l'éprouvette et le support du banc d'essai -> {OUT}", flush=True)


def ecrire_step(assemblage, nom):
    chemin = os.path.join(OUT, nom)
    assemblage.export(chemin)
    G.clean_step_names(chemin)
    print(f"  {chemin} ({os.path.getsize(chemin) / 1e6:.1f} Mo)", flush=True)


# ---------------------------------------------------------------------------
# CONTRÔLES

def court(chemin):
    return chemin.split("/")[-1]


def groupe(n):
    """Ensemble rigide auquel appartient une pièce : seules les paires entre ensembles différents changent avec la position."""
    if any(k in n for k in ("Vis_Sans_Fin", "Molette_Vis", "Tige_Coeur", "Arbre_28BYJ")):
        return "vis_az" if "Azimut" in n else "vis_el"
    return "fixe" if "/SA_Tete_Fixe/" in n else "panneau" if "/SA_Panneau/" in n else "tete"


def disjoints(a, b):
    return a.xmin > b.xmax or b.xmin > a.xmax or a.ymin > b.ymax or b.ymin > a.ymax or a.zmin > b.zmax or b.zmin > a.zmax


def interferences(el, az, mobiles=False, tol=0.5):
    """(nombre de paires proches, [(pièce, pièce, mm³)]) ; mobiles : seulement entre pièces qui bougent l'une par rapport à l'autre.
    Les paires vis / denture sont contrôlées à part, par engrenement()."""
    fl = [(n, s, s.BoundingBox(), groupe(n)) for n, s in G.flatten(assembler(el, az))]
    paires, trouvees = 0, []
    for i, (na, a, ba, ga) in enumerate(fl):
        for nb, b, bb, gb in fl[i + 1:]:
            if (mobiles and ga == gb) or disjoints(ba, bb):
                continue
            if {court(na)[:9], court(nb)[:9]} in ({"Vis_Sans_", "Couronne_"}, {"Vis_Sans_", "Ferrure_S"}):
                continue
            paires += 1
            v = a.intersect(b).Volume()
            if v > tol:
                trouvees.append((court(na), court(nb), round(v, 1)))
    return paires, trouvees


def garde(el):
    """Plus petite distance entre le panneau (avec le capteur) et ce qui ne bascule pas."""
    fl = G.flatten(assembler(el, 0.0))
    mobile = [(n, s) for n, s in fl if "/SA_Panneau/" in n and any(k in n for k in ("Cadre_Panneau", "Lamine_PV", "Capteur", "Boite_Jonction", "Photodiode"))]
    d = G.min_clearance(mobile, [(n, s) for n, s in fl if "/SA_Panneau/" not in n], 60.0)
    return d[0], court(d[1]), court(d[2])


def garde_azimut(az=0.0):
    """Plus petite distance entre ce qui tourne en azimut et ce qui reste fixe, hors roulements, engrènement et butée."""
    fl = G.flatten(assembler(60.0, az))
    ergot = box_span(-6, 6, -54.4, -48, Z_VOILE - 2, ZA + 6).val()
    fixe = [(n, s.cut(ergot) if "Couronne" in n else s) for n, s in fl if groupe(n) == "fixe" and "Roulement" not in n]
    tourne = [(n, s) for n, s in fl if groupe(n) != "fixe" and not any(k in n for k in ("Roulement", "Vis_Sans_Fin"))]
    d = G.min_clearance(tourne, fixe, 20.0)
    return d[0], court(d[1]), court(d[2])


def engrenement(axe, angle, moments=3):
    """(recouvrement en mm³, plus petit écart en mm) entre la vis et la denture, à trois moments du passage d'une dent (un seul aux bouts de la course)."""
    vis = G.PARTS["Vis_Sans_Fin"][0].val()
    if axe == "azimut":
        plan, roue = PLAN_AZ, G.PARTS["Couronne_Azimut"][0].val()
        pose, tour = lambda a: rot((0, 0, 1), -a), lambda a: 90.0 + ZR * a
        zone = box_span(-24, 24, -70, -52, ZA - 5.5, ZA + 5.5).val()
    else:
        plan, roue = PLAN_EL, G.PARTS["Ferrure_Secteur"][0].val()
        pose, tour = lambda e: trans(0, 0, ZT) * rot((1, 0, 0), e - 90.0), lambda e: 90.0 - ZR * e
        zone = box_span(XS - 5.5, XS + 5.5, -24, 24, ZT - 70, ZT - 52).val()
    morceau = roue.moved(pose(angle)).intersect(zone)
    r = []
    for k in range(moments):
        d = angle + k * 360 / ZR / 3
        p, q = morceau.moved(pose(d) * pose(angle).inverse), vis.moved(Location(plan) * rot((1, 0, 0), tour(d)))
        r.append((p.intersect(q).Volume(), p.distance(q)))
    return max(x[0] for x in r), min(x[1] for x in r)


def butees():
    """Angles où les butées mécaniques touchent : ((élévation basse, haute), (azimut +, azimut -))."""
    def contact(recouvrement, libre, bloque):
        assert recouvrement(libre) < 1e-6 < 1e-3 < recouvrement(bloque)
        for _ in range(18):
            m = (libre + bloque) / 2
            libre, bloque = (libre, m) if recouvrement(m) > 1e-6 else (m, bloque)
        return libre
    p = lambda n: G.PARTS[n][0].val()
    doigt = p("Palier_Axe").intersect(box_span(XS - 6, XD - 10.4, -6, 6, ZT + 19, ZT + 31).val())
    ergots = p("Ferrure_Secteur").intersect(box_span(XS - 6, XS + 6, -31, 31, -31, 31).val())
    fixe = p("Couronne_Azimut").intersect(box_span(-6, 6, -54.4, -48, Z_VOILE + 0.1, ZA + 3).val())
    tourne = p("Moyeu").intersect(box_span(-6, 6, R_BRIDE + 0.5, 54, ZP[0] - 12, ZP[0] + 1).val())
    el = lambda e: doigt.intersect(ergots.moved(trans(0, 0, ZT) * rot((1, 0, 0), e - 90.0))).Volume()
    az = lambda a: fixe.intersect(tourne.moved(rot((0, 0, 1), a))).Volume()
    return (contact(el, 0, -8), contact(el, 90, 98)), (contact(az, 160, 178), contact(az, -160, -178))


def montage():
    """[(étape, "" ou ce qui coince)] : chaque ensemble est amené en place le long de son trajet, avec tout ce qui est déjà posé."""
    fl = dict(G.flatten(assembler(40.0, 0.0)))

    def pris(*cles, sauf=()):
        return {n: s for n, s in fl.items() if any(c in n for c in cles) and not any(c in n for c in sauf)}
    socle, moyeu = pris("/SA_Tete_Fixe/"), pris("/Moyeu", "Ecrou_M5_base")
    bague, potence = pris("Bague_Moyeu", "Vis_H_M8x80", "Rondelle_M8_1"), pris("Potence", "Ecrou_M5_Azimut")
    fond = {n: s for n, s in socle.items() if any(k in n for k in ("Fond_Socle", "Mors_", "_serrage_")) or ("fond" in n and "Ecrou_M3" not in n)}
    ouvert = {n: s for n, s in socle.items() if n not in fond}
    bras = pris("Bras_", "Ecrou_M5_palier", "Ecrou_M5_Elevation", "Ecrou_M5_console")
    coeur = {**moyeu, **bague, **potence, **pris("Rondelle_M8_2", "Ecrou_M8_moyeu")}
    eclisse = pris("/Eclisse", "Vis_M5x40_pied", "Rondelle_M5_pied")
    structure = {**coeur, **bras, **eclisse}
    blocs = {a: pris(f"/SA_Bloc_{a}/", sauf=("Vis_M5x25", "Ecrou_M5")) for a in ("Elevation", "Azimut")}
    vis = {n: s for n, s in blocs["Azimut"].items() if any(k in n for k in ("Vis_Sans_Fin", "Molette_Vis", "Tige_Coeur", "Roulement_6800"))}
    moteur = {n: s for n, s in blocs["Azimut"].items() if "28BYJ" in n}
    berceau = {n: s for n, s in blocs["Azimut"].items() if "/Berceau" in n}
    bloc_el, bloc_az = blocs["Elevation"], blocs["Azimut"]
    panneau = pris("/SA_Panneau/", sauf=("Bague_Axe", "Ecrou_M8"))
    palier_d, palier_g = pris("Palier_Axe_D", "Roulement_608_Axe_D", "Ecrou_M3_fdc"), pris("Palier_Axe_G", "Roulement_608_Axe_G")
    bas = {n: s.moved(trans(0, 0, -6)) for n, s in bloc_el.items()}
    consoles, coffret = pris("Console_Boite", "Ecrou_M5_boite"), pris("/SA_Boite/", sauf=("Console_Boite", "_console_", "Ecrou_M5_boite"))
    reste = {**structure, **consoles, **panneau, **bloc_el}
    haut, dessous, bout = (0, 0, 1), (0, 0, -1), (0, -1, 0)
    etapes = (("vis sans fin et ses roulements posés dans le berceau", vis, berceau, (0, 1, 0), (0, 2, 5, 9, 14, 25)),
              ("moteur poussé dans le bout de la vis", moteur, {**berceau, **vis}, (-1, 0, 0), (0, 2, 5, 9, 15)),
              ("moyeu descendu dans la couronne et les deux 6806", moyeu, socle, haut, (0, 3, 8, 15, 30, 45, 60)),
              ("bague et boulon central, par-dessous, avant le fond", bague, {**ouvert, **moyeu}, dessous, (0, 3, 8, 15, 25, 40, 60, 85)),
              ("potence posée sur le boulon central", potence, {**ouvert, **moyeu, **bague}, haut, (0, 3, 10, 20, 30)),
              ("bras posés de chaque côté de la potence", bras, {**ouvert, **coeur}, haut, (0, 3, 10, 30)),
              ("éclisse posée sur les deux pieds, avec ses boulons", eclisse, {**ouvert, **coeur, **bras}, haut, (0, 1, 3, 10, 30, 45)),
              ("fond, avec son mors, posé par-dessous", fond, {**ouvert, **moyeu, **bague}, dessous, (0, 2, 5, 10, 20, 40)),
              ("consoles de la boîte accrochées aux pieds des bras, par le dessus", consoles, {**structure, **socle}, haut, (0, 2, 5, 9.4, 12, 20, 40)),
              ("berceau d'élévation glissé par le haut du bras droit", bloc_el, structure, haut, (-6, -3, 0, 5, 15, 30, 45, 60, 75, 90)),
              ("berceau d'azimut glissé par le bout de la potence", bloc_az, {**structure, **socle, **consoles}, bout, (3, 6, 10, 20, 35, 50, 70, 90)),
              ("panneau descendu entre les bras, berceau d'élévation 6 mm plus bas", panneau, {**structure, **consoles, **bas}, haut, (0, 2, 5, 10, 20, 35, 60, 90, 130)),
              ("palier droit poussé par le côté", palier_d, reste, (1, 0, 0), (0.5, 3, 8, 15, 25, 40)),
              ("palier gauche poussé par le côté", palier_g, reste, (-1, 0, 0), (0.5, 3, 8, 15, 25, 40)),
              ("support du fin de course posé contre le palier droit", pris("Support_Fin_Course", "Micro_Rupteur"), {**reste, **palier_d}, bout, (0, 3, 8, 20)),
              ("boîte posée sur ses consoles, par l'arrière", coffret, {n: s for n, s in fl.items() if n not in coffret}, bout, (0, 5, 15, 30, 60, 100, 130)))
    r = []
    for nom, mobile, fixe, sens, pas in etapes:
        boites, coince = [(n, s, s.BoundingBox()) for n, s in fixe.items()], ""
        for d in pas:
            for n, s in mobile.items():
                m = s.moved(trans(*(d * v for v in sens)))
                b = m.BoundingBox()
                for k, q, bq in boites:
                    if not disjoints(b, bq) and m.intersect(q).Volume() > 0.5:
                        coince = f"{court(n)} touche {court(k)} à {d} mm de sa place"
        r.append((nom, coince))
    return r


def mesures():
    """Masses, équilibre et encombrement, panneau à plat."""
    fl = G.flatten(assembler(90.0, 0.0))
    _r, m, c = G.mass_properties([x for x in fl if "/SA_Panneau/" in x[0]])
    print(f"  bascule : {m:.2f} kg, centre de gravité à {math.hypot(c.y, c.z - ZT):.1f} mm de l'axe d'élévation")
    _r, m, c = G.mass_properties([x for x in fl if "/SA_Tete_Orientable/" in x[0]])
    print(f"  tourne en azimut : {m:.2f} kg, centre de gravité à {math.hypot(c.x, c.y):.0f} mm de l'axe d'azimut")
    r, m, c = G.mass_properties(fl)
    petg = sum(x[4] for x in r if x[2] == "PETG")
    print(f"  tête complète avec le panneau : {m:.2f} kg si toutes les pièces imprimées étaient pleines ({petg * 1000:.0f} g de PETG)")
    b = [s.BoundingBox() for n, s in fl if not any(k in n for k in ("Cadre_Panneau", "Lamine_PV", "Cellules_PV", "Boite_Jonction", "/Capteur"))]
    e = [max(getattr(x, k + "max") for x in b) - min(getattr(x, k + "min") for x in b) for k in "xyz"]
    print(f"  encombrement sans le panneau (cahier des charges : 350 x 350 x 350) : {e[0]:.0f} x {e[1]:.0f} x {e[2]:.0f} mm", flush=True)


POSITIONS = ((-4.4, 90.0), (-4.4, 150.0), (0.0, 60.0), (20.0, -100.0), (55.0, -130.0), (70.0, 110.0), (92.0, -45.0), (94.4, -170.0), (94.4, 90.0))


def controler():
    n, h = interferences(40.0, 0.0)
    print(f"  interférences, élévation 40°, azimut 0° : {n} paires proches, {h or 'aucune'}", flush=True)
    for el, az in POSITIONS:
        n, h = interferences(el, az, mobiles=True)
        print(f"  interférences, élévation {el:g}°, azimut {az:g}° : {n} paires mobiles, {h or 'aucune'}", flush=True)
    print("  garde du panneau : " + ", ".join(f"{e:g}° : {garde(e)[0]:.1f} mm" for e in (-4.0, 0.0, 2.0, 3.0, 4.0, 6.0, 8.0, 15.0, 30.0, 45.0, 60.0, 90.0, 94.0)), flush=True)
    print("  passage au-dessus de la couronne : {:.1f} mm ({} / {})".format(*garde_azimut()), flush=True)
    for axe, angles, bouts in (("azimut", (0.0, -100.0), ()), ("élévation", (5.0, 41.0, 88.0), (-4.4, -2.0, 92.0, 94.4))):
        r = [engrenement(axe, a) for a in angles] + [engrenement(axe, a, 1) for a in bouts]
        ou = " jusqu'aux butées" if bouts else ""
        print(f"  engrènement, {axe}{ou} : recouvrement {max(x[0] for x in r):.2f} mm³, plus petit écart vis / dents {min(x[1] for x in r):.2f} mm", flush=True)
        assert max(x[0] for x in r) < 0.01 and min(x[1] for x in r) > 0.10, f"{axe} : la vis touche la denture"
    (eb, eh), (ap, am) = butees()
    print(f"  butées : élévation {eb:.1f}° et {eh:.1f}°, azimut {am:.1f}° et {ap:.1f}°", flush=True)
    for nom, coince in montage():
        print(f"  montage, {nom} : {coince or 'passe'}", flush=True)
    mesures()


# ---------------------------------------------------------------------------
# SUR LE TRÉPIED

PRISE_AU_VENT = 0.030 * 1.2                   # m² x Cx : ce qui dépasse du panneau vertical, vent de face (la boîte est derrière lui)
VUES_DE_BIAIS = ((0.0820, 695.0), (0.0579, 278.0))         # m² x Cx et hauteur (mm) : tête et boîte dans la pire direction, trépied (verification_positions.py)


def sur_trepied():
    """Prépare generate_demo_trepied.py (stabilité) pour cette tête et pour le trépied élargi de generate_trepied.py, sans lest ; renvoie (module, noms des
    pièces du trépied)."""
    import generate_demo_trepied as D
    noms = TR.enregistrer()
    D.TREPIED_DEMO.update(h_plateau=TR.H_COLLERETTE, r_pieds=TR.R_PIEDS, phis=TR.JAMBES)
    D.NOMS_LEST, D.LESTS = (), (0.0,)
    D.z_tete = lambda: TR.H_COLLERETTE - Z_COLL               # le fond est posé sur la collerette

    def assemblage(az, el, noms_, name="Demo_Trepied", lest=False):
        """lest : paramètre de generate_demo_trepied.py, sans effet ici."""
        root, sa = cq.Assembly(name=name), cq.Assembly(name="SA_Trepied")
        for n in noms_:
            G.add(sa, n)
        for piece, repere, nom in TR.visserie():
            G.add(sa, piece, repere, nom)
        root.add(sa, name="SA_Trepied", loc=G.TO_YUP)
        root.add(assembler(el, az), name="Tete", loc=G.TO_YUP * trans(0, 0, D.z_tete()))
        return root
    D.assemblage = assemblage
    D.ANNEXES = VUES_DE_BIAIS
    G.build_panel = lambda with_panel=True: panneau_assy()
    G.P["pan_back"] = -G.P["pan_T"] / 2 - AX[1]                # centre du panneau, vu de l'axe d'élévation
    return D, noms


def controler_trepied(D, noms):
    """La base et le trépied : chevauchements, pose de la tête sur le manchon, garde de ce qui tourne."""
    fl = G.flatten(D.assemblage(0.0, 40.0, noms))
    trep, base = ([(n, s, s.BoundingBox()) for n, s in fl if k in n] for k in ("/SA_Trepied/", "/SA_Tete_Fixe/"))
    touche = [(court(a), court(b), round(v, 1)) for i, (a, s, p) in enumerate(trep) for b, t, q in (trep[i + 1:] + base) if not disjoints(p, q) for v in [s.intersect(t).Volume()] if v > 0.5]
    print(f"  chevauchements dans le trépied, et entre le trépied et la base : {touche or 'aucun'}", flush=True)
    a = math.radians(A_BASE)
    recul = Vector(0.45 * math.sin(a), -0.45 * math.cos(a), 0)          # le mors a 0,5 mm de jeu derrière lui
    fond, mors = G.PARTS["Fond_Socle"][0].val(), G.PARTS["Mors_Trepied"][0].val().translate(recul)
    manchon = G.PARTS["Trepied_Manchon"][0].val().translate(Vector(0, 0, Z_COLL - TR.H_COLLERETTE))
    coince = [d for d in (0.0, 1.0, 3.0, 8.0, 14.0, 20.0) if any(manchon.translate(Vector(0, 0, -d)).intersect(p).Volume() > 0.05 for p in (fond, mors))]
    print(f"  tête posée sur le manchon, mors desserré : {'passe' if not coince else f'coince à {coince} mm'}")
    pire = {}
    for az, el in ((0.0, 0.0), (60.0, 0.0), (120.0, 0.0), (180.0, 0.0), (240.0, 0.0), (300.0, 0.0), (0.0, 92.0)):
        tour = [(n, s) for n, s in G.flatten(D.assemblage(az, el, noms)) if "/SA_Tete_Orientable/" in n]
        for quoi, l in (("dans la base", [x for x in tour if "Vis_H_M8x80" in x[0] or "Bague_Moyeu" in x[0]]), ("dehors", [x for x in tour if not any(k in x[0] for k in ("Vis_H_M8x80", "Rondelle_M8", "Bague_Moyeu", "/Moyeu", "Roulement_6806"))])):
            d = G.min_clearance(l, [(n, s) for n, s, _b in trep], 120.0)
            pire[quoi] = min(pire.get(quoi, (1e9,)), (d[0], court(d[1]), court(d[2]), az, el), key=lambda t: t[0])
    for quoi, (d, a, b, az, el) in pire.items():
        print(f"  garde entre ce qui tourne et le trépied, {quoi} : {d:.1f} mm ({a} / {b}, azimut {az:g}°, élévation {el:g}°)", flush=True)


def trepied(ecrire=True):
    D, noms = sur_trepied()
    if ecrire:
        ecrire_step(D.assemblage(0.0, 40.0, noms), "Demo_Trepied.step")
    controler_trepied(D, noms)
    pleine = D.stabilite(noms)["m_charge"]
    G.MASS_TARGET.update({n: g_ / 1000 for n, g_ in MASSE_IMPRIMEE.items()})
    s = D.stabilite(noms)
    for n in MASSE_IMPRIMEE:
        del G.MASS_TARGET[n]
    print(f"  trépied {s['m_trepied']:.2f} kg (estimé), tête et panneau {s['m_charge']:.2f} kg (pièces imprimées à leur masse réelle ; {pleine:.2f} kg pleines), axe d'élévation à {s['z_axe']:.0f} mm du sol ; "
          f"centre de gravité de la tête à {s['e_max']:.0f} mm de l'axe au plus : {s['m_charge'] * 9.81 * s['e_max'] / 1000:.2f} N·m")
    (ang, _a, _e), (v, _b, _c, _d), _f = s["res"][0.0]
    print(f"  pieds à {TR.R_PIEDS:.0f} mm de l'axe, sans lest : bascule à {ang:.1f}° de pente sans vent ; vent de basculement {v:.1f} m/s = {v * 3.6:.0f} km/h", flush=True)


def main():
    choix = [a for a in sys.argv[1:] if not a.startswith("-")] or ["pieces", "assemblage", "controles", "trepied"]
    t0 = time.time()
    construire()
    print(f"{len(G.PARTS)} pièces construites en {time.time() - t0:.0f} s ; axe d'élévation à z = {ZT:g} mm, entraxe vis / roue {C:.2f} mm, "
          f"rapport {ZR} : 1 sur les deux axes", flush=True)
    for n in IMPRIMEES:
        assert G.PARTS[n][0].val().isValid() and len(G.PARTS[n][0].solids().vals()) == 1, f"{n} : solide à revoir"
        assert n in MASSE_IMPRIMEE, f"{n} : masse imprimée à ajouter"
    if "pieces" in choix:
        ecrire_pieces()
    if "assemblage" in choix:
        ecrire_step(assembler(40.0, 0.0), "Tete_Rotative_Fourche.step")
    if "controles" in choix:
        controler()
    if "trepied" in choix:
        trepied()
    print(f"({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
