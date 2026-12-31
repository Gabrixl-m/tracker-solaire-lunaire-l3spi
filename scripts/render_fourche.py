#!/usr/bin/env python3
"""
Images de la tête à fourche du cas terrestre, écrites dans docs (extra)/ :
  - fourche_*.png et trepied_fourche_*.png : vues d'ensemble, de détail, pièces à imprimer, tête sur le trépied ;
  - explications/fourche_*.png : vues éclatées et coupes annotées, pour le montage et la pose sur le trépied.
Sur serveur : xvfb-run -a python scripts/render_fourche.py [ensemble] [roues] [ficelle] [banc] [montage] [boite] [serrage] [elargi] [trepied]      (tout, si rien n'est précisé)
"""
import math
import os
import sys

import cadquery as cq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_fourche as F
import generate_tracker as G
import generate_trepied as TR
import render_apercu as RA
from render_apercu import build_renderer, shoot

SUN = tuple(v / math.sqrt(0.5 ** 2 + 0.8 ** 2 + 0.6 ** 2) for v in (0.5, 0.8, 0.6))
JOUR = tuple(v / math.sqrt(0.45 ** 2 + 0.75 ** 2 + 0.6 ** 2) for v in (0.45, 0.75, -0.6))


CIEL = (0.88, 0.92, 0.96)


def cam(f, off, k):
    return tuple(f[i] + k * off[i] for i in range(3))


def scene(assy):
    r = build_renderer(assy, SUN, ground=False)
    r.SetBackground(*CIEL)
    return r


def plateau():
    """Pièces à imprimer, dans leur orientation d'impression, rangées côte à côte."""
    assy = cq.Assembly(name="plateau")
    x = y = rang = larg = 0.0
    for n, q in sorted(F.IMPRIMEES.items(), key=lambda t: -cq.Compound.makeCompound(F.poser(G.PARTS[t[0]][0], F.ORIENT.get(t[0], ())).vals()).BoundingBox().ylen):
        wp = F.poser(G.PARTS[n][0], F.ORIENT.get(n, ()))
        bb = cq.Compound.makeCompound(wp.vals()).BoundingBox()
        for i in range(q):
            if x + bb.xlen > 660:
                larg, x, y, rang = max(larg, x), 0.0, y + rang + 20, 0.0
            noir = n == "Capteur_Solaire_Boitier"
            assy.add(wp, name=f"{n}_{i}", loc=G.TO_YUP * G.trans(x + bb.xlen / 2, -(y + bb.ylen / 2), 0),
                     color=cq.Color(0.16, 0.16, 0.18) if noir else cq.Color(0.95, 0.45, 0.10))
            x += bb.xlen + 20
            rang = max(rang, bb.ylen)
    larg, prof = max(larg, x), y + rang
    shoot(scene(assy), "fourche_pieces_a_imprimer.png", (larg / 2, 1.22 * larg, prof / 2 + 0.40 * larg), focal=(larg / 2, 0, prof / 2 + 5), angle=39)


BOITE = ("Boite_Corps", "Boite_Couvercle", "Batterie_12V", "Regulateur_Charge", "Plaque_Electronique", "Wattmetres", "Presse_Etoupe", "Interrupteur", "Aerateur", "Antenne_LoRa",
         "Vis_M5x25_boite", "Joint_EPDM", "Support_Plaque")


def tete(el, panneau=True, boite=True):
    """La tête seule. boite=False : sans la boîte de l'électronique, qui cache la mécanique vue de derrière ; ses deux consoles restent."""
    root = cq.Assembly(name="tete")
    if boite:
        root.add(F.assembler(el, 0.0, True, panneau), name="Tete", loc=G.TO_YUP)
        return root
    for i, (n, s) in enumerate(G.flatten(F.assembler(el, 0.0, True, panneau))):
        if not any(k in n for k in BOITE):
            root.add(cq.Workplane().add(s), name=f"p{i}", loc=G.TO_YUP, color=G.PARTS[G.part_key(n)][2])
    return root


def ensemble():
    zt = F.ZT
    plateau()
    f0 = (0, zt - 75, 0)
    r = scene(tete(40.0))
    shoot(r, "fourche_iso.png", cam(f0, (900, 330, 1000), 0.66), focal=f0, angle=34)
    shoot(r, "fourche_arriere.png", cam(f0, (-850, 280, -950), 0.66), focal=f0, angle=34)
    shoot(r, "fourche_cote.png", cam(f0, (1300, 20, 80), 0.68), focal=f0, angle=34)
    r = scene(tete(40.0, boite=False))
    f1 = (150, zt - 45, 0)
    shoot(r, "fourche_detail_elevation.png", cam(f1, (330, 70, 360), 0.8), focal=f1, angle=34)
    f2 = (0, 82, 55)
    shoot(r, "fourche_detail_azimut.png", cam(f2, (-280, 70, 330), 0.85), focal=f2, angle=34)
    r = scene(tete(40.0, False, False))
    shoot(r, "fourche_structure.png", cam((0, zt - 120, 0), (780, 230, 900), 0.6), focal=(0, zt - 120, 0), angle=34)
    for nom in ("detail_elevation", "detail_azimut", "structure"):
        RA.legende(os.path.join(RA.OUT, f"fourche_{nom}.png"), fond=tuple(round(255 * v) for v in CIEL))
    for el, nom, haut, recul in ((0.0, "vertical", 45, 0.78), (92.0, "a_plat", 0, 0.66)):
        f3 = (0, f0[1] + haut, 0)
        shoot(scene(tete(el)), f"fourche_{nom}.png", cam(f3, (900, 330, 1000), recul), focal=f3, angle=34)


def roues():
    """Chaque grande roue avec sa vis et son moteur, le reste de la tête caché : les dents hélicoïdales et le filet qui les pousse."""
    tout = G.flatten(F.assembler(40.0, 0.0))
    for nom, roue, f, off, angle in (("Azimut", "Couronne_Azimut", (-19, F.ZA - 2, 36), (-50, 163, 254), 24), ("Elevation", "Ferrure_Secteur", (F.XS, F.ZT - 42, 22), (250, 70, 142), 25)):
        a = cq.Assembly(name="roue")
        for i, (n, s) in enumerate(tout):
            if roue in n or any(f"SA_Bloc_{nom}/{k}" in n for k in ("Vis_Sans_Fin", "Vis_CHC_M4x60", "Molette", "Moteur", "Arbre", "Roulement")):
                a.add(cq.Workplane().add(s), name=str(i), color=G.PARTS[G.part_key(n)][2], loc=G.TO_YUP)
        r = build_renderer(a, SUN, ground=False, fin=True)
        r.SetBackground(1, 1, 1)
        shoot(r, f"explications/fourche_roue_{nom.lower()}.png", cam(f, off, 1.0), focal=f, angle=angle)


def ficelle():
    """Le test à la ficelle, avec les vraies pièces : le moteur seul au bord d'une table (250 g), puis la tête sans moteur (125 g)."""
    from render_explications import rendu
    boite_ = lambda x0, x1, y0, y1, z0, z1: cq.Workplane().add(cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0)))
    rayon = F.MOLETTE["d"] / 2 + 0.6
    gorge = (F.U1 + 0.8 + 2.5 + F.MOLETTE["bout"] - 2.5) / 2                             # milieu de la gorge de la molette, dans le repère de la vis

    def fil(a, x, y, z, bas):
        """Quatre tours dans la gorge de la molette, d'axe X, centrée en (x, y, z), puis le brin qui descend jusqu'à la hauteur bas, du côté de la caméra."""
        for i in range(4):
            a.add(cq.Workplane().add(cq.Solid.makeTorus(rayon, 0.5, cq.Vector(x + 0.8 * (i - 1.5), y, z), cq.Vector(1, 0, 0))), name=f"tour_{i}", color=cq.Color(0.80, 0.05, 0.25))
        a.add(cq.Workplane().add(cq.Solid.makeCylinder(0.5, y - bas, cq.Vector(x - 1.2, bas, z + rayon), cq.Vector(0, 1, 0))), name="brin", color=cq.Color(0.80, 0.05, 0.25))

    # 1. le moteur seul, tenu par du ruban adhésif au bord d'une table (repère du berceau, y vers le haut)
    a = cq.Assembly(name="essai_moteur")
    pose = G.Location(cq.Plane(origin=(F.U_MOT, 0, 0), xDir=(0, 0, 1), normal=(1, 0, 0)))
    for n in ("Moteur_Azimut_28BYJ", "Arbre_28BYJ"):
        a.add(G.PARTS[n][0], name=n, loc=pose, color=G.PARTS[n][2])
    c = cq.Compound.makeCompound(a.toCompound().Solids()).BoundingBox()
    sol, haut = c.ymin, c.ymin + G.MOT_28["d"]                                          # il est posé sur son boîtier rond, Ø28
    dx = F.U_MOT + 6.0 - (F.U0 + F.R6800["B"])                                           # la molette seule, sur les méplats de l'arbre, à 6 mm de la face du moteur
    a.add(G.PARTS["Molette_Vis"][0], name="molette", loc=G.trans(dx, 0, 0) * G.rot((1, 0, 0), 90), color=G.PARTS["Molette_Vis"][2])
    a.add(boite_(-215, F.U_MOT - 3, sol - 20, sol, -75, 75), name="table", color=cq.Color(0.72, 0.53, 0.34))
    ruban, x0 = cq.Color(0.93, 0.90, 0.78), F.U_MOT - 9
    a.add(boite_(x0, x0 + 6, haut, haut + 0.6, -15, 15).union(boite_(x0, x0 + 6, sol, sol + 0.6, 14.4, 45)).union(boite_(x0, x0 + 6, sol, sol + 0.6, -45, -14.4))
          .union(boite_(x0, x0 + 6, sol, haut + 0.6, 14.4, 15)).union(boite_(x0, x0 + 6, sol, haut + 0.6, -15, -14.4)), name="ruban", color=ruban)
    x, bas = gorge + dx, -95.0
    fil(a, x, 0, 0, bas)
    a.add(boite_(x - 52.6, x + 47.4, bas - 65, bas, rayon - 21, rayon + 21), name="beurre", color=cq.Color(0.97, 0.86, 0.45))
    rendu(a, "fourche_ficelle_moteur.png", (120, 60, 430), (x - 18, -62, 0), 31, [
        ("Moteur tenu au bord\nd'une table", (F.U_MOT - 6, sol + 18, 15), (60, 60)),
        ("La molette, enfilée\nsur l'arbre du moteur", (dx + F.MOLETTE["bout"] - 1, 9, 5), (1080, 60)),
        ("Ficelle : quatre tours", (x + 3, -7, 8), (1130, 260)),
        ("250 g : une plaquette de beurre.\nLe moteur doit la monter", (x + 40, bas - 30, 20), (940, 960)),
    ])

    # 2. la tête, sans moteur : l'azimut (l'élévation se fait pareil)
    a, acc = cq.Assembly(name="essai_tete"), None
    for i, (n, s) in enumerate(G.flatten(F.assembler(40.0, 0.0))):
        if "Couronne_Azimut" in n or any(f"SA_Bloc_Azimut/{k}" in n for k in ("Berceau", "Vis_Sans_Fin", "Vis_CHC_M4x60", "Molette", "Roulement")):
            a.add(cq.Workplane().add(s), name=str(i), color=G.PARTS[G.part_key(n)][2], loc=G.TO_YUP)
            if "Molette" in n:
                acc = s.moved(G.TO_YUP).BoundingBox()
    x, y, z = acc.xmax - F.MOLETTE["bout"] + gorge, acc.center.y, acc.center.z
    bas = y - 95
    fil(a, x, y, z, bas)
    pot = cq.Workplane().add(cq.Solid.makeCone(25, 32, 62, cq.Vector(x - 2.6, bas - 64, z + rayon), cq.Vector(0, 1, 0)))
    a.add(pot, name="pot", color=cq.Color(0.93, 0.95, 0.98))
    a.add(cq.Workplane().add(cq.Solid.makeCylinder(34, 2, cq.Vector(x - 2.6, bas - 2, z + rayon), cq.Vector(0, 1, 0))), name="couvercle", color=cq.Color(0.25, 0.50, 0.85))
    rendu(a, "fourche_ficelle_tete.png", (x + 40, y + 330, z + 330), (x - 30, y - 42, z), 31, [
        ("Pas encore\nde moteur", (x - 79, y, z), (40, 120)),
        ("La vis doit tourner\ntoute seule", (x - 42 - 9, y + 3, z), (330, 40)),
        ("Les dents de la\ngrande roue", (x + 6, y + 4, z - 26), (1180, 150)),
        ("Ficelle : quatre tours\ndans la gorge de la molette", (x + 2, y + 6, z + 9), (1010, 480)),
        ("125 g : un pot de\nyaourt plein", (x + 24, bas - 30, z + 34), (1120, 900)),
    ])


def banc():
    """Le banc d'essai : les vraies pièces de l'axe d'élévation sur leur support, au bord d'une table ; le moteur monte une bouteille d'eau de 1 litre."""
    from render_explications import rendu
    boite_ = lambda x0, x1, y0, y1, z0, z1: cq.Workplane().add(cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0)))
    a, el = cq.Assembly(name="banc"), 61.0
    for i, (n, s) in enumerate(F.banc(el)):
        k = None if n == "Support_Essai" else G.part_key(n)
        a.add(cq.Workplane().add(s), name=str(i), loc=G.TO_YUP, color=cq.Color(0.95, 0.45, 0.10) if k is None else G.PARTS[k][2])
    z0 = F.Z_BANC
    a.add(boite_(F.XD - 8, F.XD + 170, -95, 95, z0 - 18, z0), name="table", loc=G.TO_YUP, color=cq.Color(0.72, 0.53, 0.34))
    t = math.radians(F.FICELLE[1] + el - 90.0)                                              # la ficelle pend du trou au bout du secteur
    y, z, bas = F.FICELLE[0] * math.cos(t), F.ZT + F.FICELLE[0] * math.sin(t), 158.0
    rouge, x = cq.Color(0.80, 0.05, 0.25), F.XS - 6
    a.add(cq.Workplane().add(cq.Solid.makeCylinder(0.7, z - bas, cq.Vector(x, y, bas))), name="ficelle", loc=G.TO_YUP, color=rouge)
    a.add(cq.Workplane().add(cq.Solid.makeCylinder(0.7, 14, cq.Vector(x - 1, y, z), cq.Vector(1, 0, 0))), name="noeud", loc=G.TO_YUP, color=rouge)
    profil = [(0, bas), (14, bas), (14, bas - 14), (12, bas - 14), (12, bas - 24), (39, bas - 66), (39, bas - 235), (0, bas - 235)]
    a.add(cq.Workplane("XZ", origin=(x, y, 0)).polyline(profil).close().revolve(360, (0, 0, 0), (0, 1, 0)), name="bouteille", loc=G.TO_YUP, color=cq.Color(0.62, 0.82, 0.97))
    yup = lambda x_, y_, z_: (x_, z_, -y_)
    rendu(a, "fourche_banc_essai.png", yup(-250, 250, 350), yup(F.XS + 10, 6, 214), 33, [
        ("Secteur denté", yup(F.XS - 5, 26, F.ZT - 30), (60, 60)),
        ("Molette : un trait de\nfeutre, pour voir si le\nmoteur perd des pas", yup(F.XS - 6, F.MOLETTE["bout"], F.ZT - F.C + 6), (40, 330)),
        ("Bouteille d'eau de 1 litre :\nle moteur doit la monter", yup(x - 20, y + 10, bas - 66), (40, 930)),
        ("Palier et\nroulement 608", yup(F.XD - 8, 0, F.ZT + 30), (1290, 60)),
        ("Moteur\n28BYJ-48", yup(F.XS, -52, F.ZT - F.C + 10), (1330, 330)),
        ("Vis sans fin imprimée,\ndans son berceau", yup(F.XS - 5, -9, F.ZT - F.C), (1140, 560)),
        ("Support d'essai : la seule\npièce en plus", yup(F.XD - 10, -8, 195), (900, 920)),
        ("Bord d'une table,\net un serre-joint", yup(F.XD - 8, -75, 176), (1190, 710)),
    ])


# ---------------------------------------------------------------------------
# VUES ÉCLATÉES ET COUPE, ANNOTÉES

def montage():
    from render_explications import rendu
    trans, rot = G.trans, G.rot
    yup = lambda x, y, z: (x, z, -y)

    def ajouter(a, n, loc, nom=None):
        a.add(G.PARTS[n][0], name=nom or n, loc=loc, color=G.PARTS[n][2])

    # 1. un bloc d'entraînement : la vis et ses roulements au-dessus de leurs deux selles, le moteur en bout (repère du berceau, y vers le haut)
    a, h, m = cq.Assembly(name="berceau"), 62.0, G.MOT_28
    ajouter(a, "Berceau", G.Location())
    ajouter(a, "Vis_Sans_Fin", trans(0, h, 0))
    b = F.R6800["B"]
    ajouter(a, "Roulement_6800", trans(-F.U0 - b - 16, h, 0), "r1")
    ajouter(a, "Roulement_6800", trans(F.U0 + 16, h, 0), "r2")
    ajouter(a, "Molette_Vis", trans(28, h, 0))
    a.add(F.p_vis_m4("vrai"), name="Vis_CHC_M4x60", loc=trans(141, h, 0) * G.loc_vis((0, 0, 0), (-1, 0, 0)), color=G.PARTS["Vis_CHC_M4x60"][2])
    dm = -46.0
    ajouter(a, "Moteur_Azimut_28BYJ", trans(dm, 0, 0) * rot((1, 0, 0), F.A_MOT) * G.Location(cq.Plane(origin=(F.U_MOT, 0, 0), xDir=(0, -1, 0), normal=(1, 0, 0))))
    ajouter(a, "Arbre_28BYJ", trans(dm, 0, 0) * G.Location(cq.Plane(origin=(F.U_MOT, 0, 0), xDir=(0, 0, -1), normal=(1, 0, 0))))
    for i, (y, z) in enumerate(F.oreilles()):
        ajouter(a, "Vis_CHC_M3x12", G.loc_vis((F.U_MOT + dm - 30, y, z), (1, 0, 0)), f"vis_{i}")
        ajouter(a, "Ecrou_M3", trans(F.U_MOT + 9.0, y + (20 if i == 0 else -16), z) * rot((0, 1, 0), -90) * rot((0, 0, 1), 30), f"ecrou_{i}")
    rendu(a, "fourche_berceau_eclate.png", (105, 215, -330), (2, 22, 6), 33, [
        ("Vis sans fin imprimée", (-6, h + 5, 0), (610, 40)),
        ("Roulement 6800ZZ", (-F.U0 - b / 2 - 16, h + 8, 0), (1000, 40)),
        ("Roulement 6800ZZ", (F.U0 + b / 2 + 16, h + 8, 0), (330, 100)),
        ("Molette imprimée", (68, h + 9, 0), (110, 210)),
        ("Vis M4 × 60, filetée au bout :\nelle se visse au cœur de la vis\nimprimée et la raidit", (112, h - 2, 0), (30, 560)),
        ("Moteur 28BYJ-48 :\nson arbre entre\ndirectement dans la vis", (F.U_MOT + dm - 10, 4, -8), (1130, 380)),
        ("2 vis M3 × 12\net 2 écrous", (F.U_MOT + dm - 28, F.oreilles()[1][0], F.oreilles()[1][1]), (1250, 800)),
        ("Berceau imprimé : la vis se pose\ndans ses deux selles", (33, -14, -13), (60, 900)),
    ])

    # la vis sans fin coupée en deux : ce que fait la M4 à l'intérieur
    a, c = cq.Assembly(name="coeur"), F.COEUR
    moitie = lambda n, loc=G.Location(): G.PARTS[n][0].val().located(loc).intersect(G.box_span(-90, 90, -40, 40, 0, 40).val())
    clair, gris = cq.Color(0.55, 0.76, 1.0), cq.Color(0.84, 0.86, 0.90)       # la face coupée tourne le dos au soleil : teintes claires
    for n, loc, nom, coul in (("Vis_Sans_Fin", G.Location(), "vis", clair), ("Molette_Vis", G.Location(), "molette", gris),
                              ("Roulement_6800", trans(-F.U0 - b, 0, 0), "r1", G.PARTS["Roulement_6800"][2]), ("Roulement_6800", trans(F.U0, 0, 0), "r2", G.PARTS["Roulement_6800"][2])):
        a.add(moitie(n, loc), name=nom, color=coul)
    a.add(F.p_vis_m4("vrai"), name="Vis_CHC_M4x60", loc=G.loc_vis((c["appui"], 0, 0), (-1, 0, 0)), color=G.PARTS["Vis_CHC_M4x60"][2])
    for n, y in (("Moteur_Azimut_28BYJ", -1), ("Arbre_28BYJ", 0)):
        ajouter(a, n, (rot((1, 0, 0), F.A_MOT) if y else G.Location()) * G.Location(cq.Plane(origin=(F.U_MOT, 0, 0), xDir=(0, y, 0) if y else (0, 0, -1), normal=(1, 0, 0))))
    rendu(a, "fourche_vis_coupe.png", (12, 70, -345), (-4, 0, 0), 15.5, [
        ("Vis sans fin imprimée,\ncoupée en deux", (6, 4.0, 0), (560, 190)),
        ("Molette : la tête de la M4\nla serre", (F.MOLETTE["bout"] - 2.5, 7.5, 0), (40, 190)),
        ("Vis M4 × 60, partie lisse : 40 mm", (18, -1.2, -1.6), (60, 850)),
        ("Partie filetée : 20 mm. Au bout, elle taille\nson filet dans le plastique, sur 9 mm", (c["appui"] - c["L"] + 5, -1.2, -1.6), (680, 950)),
        ("Arbre du moteur,\ndans sa douille", (-F.U1 + 5.0, -1.2, -2.2), (1230, 800)),
        ("Roulement 6800ZZ", (-F.U0 - b / 2, 8.2, 0), (1080, 240)),
    ])

    # 2. la base d'azimut, de haut en bas
    a = cq.Assembly(name="base")
    haut = {"Moyeu": 96.0, "Couronne_Azimut": 46.0, "Socle": 0.0, "Bague_Moyeu": -52.0, "Fond_Socle": -136.0, "Mors_Trepied": -164.0}
    for n, d in haut.items():
        ajouter(a, n, G.TO_YUP * trans(0, 0, d))
    ajouter(a, "Roulement_6806", G.TO_YUP * trans(0, 0, 58.0 + 26), "r_haut")
    ajouter(a, "Roulement_6806", G.TO_YUP * trans(0, 0, F.Z_BAS - 42), "r_bas")
    t = math.radians(90 + F.A_BASE)
    for nom, piece, loc in F.serrage():                              # vis et rondelles côté tête, tirées ; écrous et rondelles au-dessous du mors
        dehors = nom.endswith(("serrage_0", "serrage_1")) and piece.startswith("Vis") or nom.endswith("a")
        ajouter(a, piece, G.TO_YUP * trans(*((48 * math.cos(t), 48 * math.sin(t), -136.0) if dehors else (0, 0, -194.0))) * loc, nom)
    for k, (x, y) in enumerate(F.TROUS_COURONNE):
        ajouter(a, "Vis_CHC_M3x12", G.TO_YUP * G.loc_vis((x, y, F.Z_VOILE + 74), (0, 0, -1)), f"couronne_{k}")
    debout = rot((0, 1, 0), -90)
    ajouter(a, "Vis_H_M8x80", G.TO_YUP * trans(0, 0, F.Z_BAS - 122) * debout)
    ajouter(a, "Rondelle_Large_M8", G.TO_YUP * trans(0, 0, F.Z_BAS - 90) * debout)
    for k, (x, y) in enumerate(F.vis_fond(F.A_BASE)):
        ajouter(a, "Vis_CHC_M3x12", G.TO_YUP * G.loc_vis((x, y, -168.0), (0, 0, 1)), f"m3_{k}")
    rendu(a, "fourche_base_eclatee.png", (330, 230, 520), (0, 10, 0), 39, [
        ("Moyeu : tourne\navec la tête", yup(46, 10, F.ZP[0] + 90), (1200, 100)),
        ("3 vis M3 × 12", yup(27, 0, F.Z_VOILE + 74), (1200, 260)),
        ("Couronne de 132 dents :\nfixe, vissée sur le socle", yup(-62, -8, F.ZA + 46), (40, 210)),
        ("6806 haut : dépasse de\n1 mm, centre la couronne", yup(20, -5, 89), (1060, 370)),
        ("Socle", yup(-31, 0, 40), (120, 400)),
        ("6806 bas, 32 mm\nplus bas que l'autre", yup(-20, 0, -12), (60, 530)),
        ("Bague du moyeu", yup(16, 0, -28), (1080, 560)),
        ("Boulon central M8 × 80 :\nil serre la bague, le moyeu\net la potence", yup(4, 0, -88), (1040, 660)),
        ("2 vis M5 × 40\net rondelles", yup(-55, -45, -135), (60, 740)),
        ("Fond, posé sur la\ncollerette du trépied", yup(16.4, -26.3, -138), (1080, 830)),
        ("3 vis M3 × 12", yup(*F.vis_fond(F.A_BASE)[0], -164), (420, 1000)),
        ("Mors : glissé dans\nle fond par-dessous", yup(22, -1, -168), (1130, 930)),
        ("2 écrous freins M5\net rondelles", yup(22, -5, -193), (860, 1020)),
    ])

    # 3. la structure : un boulon central pour la potence, et quatre boulons qui serrent ensemble l'éclisse, les deux bras et le moyeu
    a = cq.Assembly(name="structure")
    dx, dz, de = 55.0, 50.0, 62.0
    for n, d in (("Moyeu", (0, 0, -dz)), ("Potence", (0, 0, 0)), ("Bras_Droit", (dx, 0, 0)), ("Bras_Gauche", (-dx, 0, 0)), ("Eclisse", (0, 0, de))):
        ajouter(a, n, G.TO_YUP * trans(*d))
    debout = rot((0, 1, 0), -90)
    ajouter(a, "Vis_H_M8x80", G.TO_YUP * trans(0, 0, F.Z_BAS - dz - 64) * debout)
    ajouter(a, "Rondelle_Large_M8", G.TO_YUP * trans(0, 0, F.ZP[0] + 31) * debout)
    ajouter(a, "Ecrou_Frein_M8", G.TO_YUP * trans(0, 0, F.ZP[0] + 41) * debout)
    for i, (x, y) in enumerate(F.TROUS_PIED):
        ajouter(a, "Vis_M5x40", G.TO_YUP * trans(x, y, F.ZP[1] + de + 62), f"m5x40_{i}")
        ajouter(a, "Rondelle_Large_M5", G.TO_YUP * trans(x, y, F.ZP[1] + de + 10), f"r_{i}")
        ajouter(a, "Ecrou_M5", G.TO_YUP * trans(x, y, F.ZP[0] - 11 - dz - 22), f"e_{i}")
    rendu(a, "fourche_structure_eclatee.png", (330, 330, 760), (10, 150, 0), 36, [
        ("4 vis M5 × 40 et rondelles\nlarges : elles serrent tout", yup(33, -11, F.ZP[1] + de + 58), (860, 60)),
        ("Éclisse : relie\nles deux bras", yup(-44, -20, F.ZP[1] + de - 4), (470, 130)),
        ("Bras gauche", yup(F.XG - dx, -20, 230), (30, 170)),
        ("Bras droit", yup(F.XD + dx, -20, 250), (1330, 120)),
        ("Crêtes en V : rien\nne peut glisser", yup(42 + dx, -20, F.ZP[1] - F.ECLISSE["ep"] + 1), (1240, 620)),
        ("Écrou M8 et rondelle", yup(-6, 0, F.ZP[0] + 46), (60, 560)),
        ("Potence : porte le\nberceau d'azimut", yup(0, F.Y_POT, 92), (900, 800)),
        ("Moyeu", yup(-44, -15, F.ZP[0] - dz - 6), (220, 780)),
        ("Écrous M5 noyés\ndans le moyeu", yup(32, -11, F.ZP[0] - dz - 32), (960, 940)),
        ("Boulon central M8 × 80", yup(3, 0, F.Z_BAS - dz - 60), (240, 980)),
    ])

    # 4. coupe par l'axe d'élévation, côté droit : ce qui tourne et ce qui est serré
    zt = F.ZT
    garde = cq.Solid.makeBox(90, 60, 62, cq.Vector(118, 0, zt - 30))
    a = cq.Assembly(name="axe")
    for i, (n, s) in enumerate(G.flatten(F.assembler(90.0, 0.0))):
        b = s.BoundingBox()
        if b.xmax < 118 or b.zmax < zt - 30 or b.ymax < 0:
            continue
        c = s if n.split("/")[-1].startswith(("Vis_H_M8", "Ecrou_Frein")) else s.intersect(garde)
        if c.Volume() > 1e-3:
            a.add(c, name=f"m{i}", loc=G.TO_YUP, color=G.PARTS[G.part_key(n)][2])
    xf = F.HW + F.E_BASE + F.E_SECT
    rendu(a, "fourche_axe_coupe.png", (100, zt + 45, 175), (155, zt, 0), 34, [
        ("Vis M8 × 40, tête prise\ndans la ferrure", (F.HW + 3, zt - 4, 0), (30, 760)),
        ("Ferrure et secteur\ndenté, d'une pièce", (F.XS, zt + 14, 0), (40, 200)),
        ("Roulement 608", (xf + 3.5, zt + 9, 0), (560, 40)),
        ("Lèvre du palier : retient\nla bague extérieure du 608", (xf + 8.8, zt + 9.5, 0), (980, 40)),
        ("Bague d'axe imprimée, au\ntravers de la lèvre", (xf + 12, zt - 8, 0), (560, 960)),
        ("Écrou frein M8 : tout\ntourne librement", (xf + 17, zt + 2, 0), (1110, 480)),
        ("Palier, boulonné\nsur le bras", (F.XD + 13, zt - 14, 0), (1150, 800)),
    ], avec_legende=True)


def serrage():
    """La tête sur le vrai trépied : ce qui se serre, puis la coupe par l'axe du serrage."""
    from render_explications import rendu
    TR.enregistrer()
    trans, z0 = G.trans, F.Z_COLL - TR.H_COLLERETTE
    yup = lambda x, y, z: (x, z, -y)
    sur = lambda r, angle, z: yup(r * math.cos(math.radians(angle)), r * math.sin(math.radians(angle)), z)

    def ajouter(a, n, loc, nom=None, forme=None):
        a.add(cq.Workplane().add(forme) if forme is not None else G.PARTS[n][0], name=nom or n, loc=G.TO_YUP * loc, color=G.PARTS[n][2])
    haut_trepied = [n for n in G.PARTS if n.startswith("Trepied_") and not any(k in n for k in ("Verrou", "Clip", "Bas_", "Embout", "Entretoise", "Rallonge", "Rivet", "Attache", "Moyeu", "Bague"))]
    coupe = G.box_span(-120, 120, -120, 120, TR.H_COLLERETTE - 110, 700).val()

    # 1. éclaté : la tête descend sur le manchon, le mors est dans le fond, les vis arrivent par le côté libre
    a, dz = cq.Assembly(name="serrage"), 58.0
    for n in haut_trepied:
        f = cq.Compound.makeCompound(G.PARTS[n][0].vals()).intersect(coupe)
        if f.Volume() > 1:
            ajouter(a, n, trans(0, 0, z0), None, f)
    ajouter(a, "Fond_Socle", trans(0, 0, dz))
    ajouter(a, "Socle", trans(0, 0, dz))
    ajouter(a, "Mors_Trepied", trans(0, 0, dz - 27))
    t = math.radians(90 + F.A_BASE)
    for nom, piece, loc in F.serrage():
        dehors = piece.startswith("Vis") or nom.endswith("a")
        ajouter(a, piece, trans(*((42 * math.cos(t), 42 * math.sin(t), dz) if dehors else (0, 0, dz - 27))) * loc, nom)
    rendu(a, "fourche_trepied_serrage.png", sur(345, 240, 170), (0, 14, 0), 36, [
        ("Socle de la tête", sur(31, 250, dz + 45), (980, 60)),
        ("Fond", sur(31, 262, dz + 2), (1080, 250)),
        ("Mors : serre le manchon\ncontre le fond", sur(24, 285, dz - 27), (1080, 380)),
        ("Manchon du trépied", sur(10.4, 250, F.Z_COLL + 9), (1100, 540)),
        ("Collerette : elle\nporte la tête", sur(19, 262, F.Z_COLL), (1120, 650)),
        ("Corps du trépied", sur(44, 262, F.Z_COLL - 28), (1130, 800)),
        ("2 vis M5 × 40, serrées\npar le côté libre", sur(66, 197.5, dz + F.ZM), (30, 330)),
        ("Jambe tournée\nvers le sud", sur(54, 270, F.Z_COLL - 72), (1080, 960)),
    ])

    # 2. coupe par l'axe du serrage, vue du sud-est
    a = cq.Assembly(name="coupe")
    garde = G.box_span(-75, 75, 0, 75, -45, 66).rotate((0, 0, 0), (0, 0, 1), 30).val()
    fixes = [(n, s) for n, s in G.flatten(F.assembler(90.0, 0.0, True, False)) if "/SA_Tete_Fixe/" in n or any(k in n for k in ("Moyeu", "Vis_H_M8x80", "Rondelle_Large_M8_1"))]
    fixes += [(n, cq.Compound.makeCompound(G.PARTS[n][0].vals()).translate(cq.Vector(0, 0, z0))) for n in haut_trepied if "Charniere" not in n and "Tube" not in n]
    for i, (n, s) in enumerate(fixes):
        if s.BoundingBox().zmin < 64 and "Couronne" not in n and not "_couronne_" in n:
            if "Vis_Molette" in n:
                continue
            c = s.intersect(G.cyl_z(80, 110, z=-45).val()) if "Vis_H_M8x80" in n else s.intersect(garde)
            if c.Volume() > 1e-2:
                a.add(cq.Workplane().add(c), name=f"c{i}", loc=G.TO_YUP, color=G.PARTS[G.part_key(n)][2])
    rendu(a, "fourche_trepied_coupe.png", sur(250, 300, 75), (0, 10, 0), 27, [
        ("Socle", sur(29.5, 210, 52), (60, 60)),
        ("Moyeu et son boulon\ncentral : ils tournent", sur(12, 240, 30), (40, 220)),
        ("Fond", sur(16, 210, 2), (60, 420)),
        ("Collerette : elle\nporte la tête", sur(18.5, 210, F.Z_COLL - 0.5), (60, 640)),
        ("4 mm libres sous\nle boulon central", sur(8, 30, F.Z_FOND + 2), (1080, 230)),
        ("Manchon du trépied,\nserré sur toute sa hauteur", sur(9.3, 30, 4), (1120, 400)),
        ("Mors, tiré par\nles 2 vis M5", sur(18, 30, 2), (1160, 600)),
        ("Colonne", sur(12, 210, -24), (420, 960)),
        ("Corps du trépied", sur(38, 30, -26), (1150, 860)),
    ], avec_legende=True)


def elargi():
    """Le trépied élargi : une barre et sa rallonge, vues éclatées, puis le trépied et ses cotes."""
    from render_explications import rendu
    noms = TR.enregistrer()
    yup = lambda p: (p[0], p[2], -p[1])
    a1 = TR.A_JAMBES[0]
    e, (p, q) = TR.dirp(a1), TR.rivets(a1)
    sur = lambda s, h=0.0, y=0.0: yup((p + e * s + cq.Vector(0, 0, h) + e.cross(cq.Vector(0, 0, 1)) * y).toTuple())        # s mm après le rivet du moyeu, h au-dessus

    # 1. une barre : le plat descend, les vis montent, les écrous tombent
    a, l = cq.Assembly(name="rallonge"), TR.entraxe()
    garde = G.box_span(-400, 400, -400, 400, p.z - 105, p.z + 105).val()
    for n in noms:
        if any(k in n for k in ("_Colonne", "_Moyeu", "_Bague", "Tube_Haut_1", "Tube_Bas_1", "Verrou_1", "Clip_1", "Attache_1", "Entretoise_1", "Rivet_1", "Rallonge_1")):
            f = cq.Compound.makeCompound(G.PARTS[n][0].vals()).intersect(garde)
            a.add(cq.Workplane().add(f), name=n, loc=G.TO_YUP * G.trans(0, 0, -38 if "Rallonge" in n else 0), color=G.PARTS[n][2])
    for piece, loc, nom in TR.visserie():
        if "rallonge1" in nom:
            a.add(G.PARTS[piece][0], name=nom, loc=G.TO_YUP * G.trans(0, 0, 34 if piece.startswith("Vis") else -62 if piece.startswith("Rondelle") else -76) * loc, color=G.PARTS[piece][2])
    c, w = p + e * (l / 2), e.cross(cq.Vector(0, 0, 1))
    oeil = c + w * 560 + cq.Vector(0, 0, 210) - e * 60
    v = TR.VIS_PLAT[0]
    rendu(a, "fourche_trepied_rallonge.png", yup(oeil.toTuple()), yup((c - cq.Vector(0, 0, 12)).toTuple()), 32, [
        ("Bague orange : la desserrer pour que\nle moyeu coulisse, puis la resserrer", sur(-17, 26, 8), (30, 40)),
        ("Vis M5 × 12, tête dessus", sur(v, 38), (430, 200)),
        ("Barre d'origine en U,\nsciée au milieu", sur(l - v - 14, 2, 6), (625, 400)),
        ("Rivet d'origine :\non n'y touche pas", sur(l, 0, 9), (1190, 60)),
        ("Plat en aluminium, 255 mm :\nil se cale dans le U, par-dessous", sur(l / 2, -38, 6), (560, 930)),
        ("Rondelle et\nécrou frein M5", sur(l - v, -78), (1230, 940)),
        ("Moyeu", sur(-17, -8, 13), (30, 860)),
    ])

    # 2. le trépied entier, posé, avec ses cotes au sol ; en gris, la place des pieds d'origine
    a, rouge = cq.Assembly(name="elargi"), cq.Color(0.75, 0.08, 0.08)
    for n in noms:
        a.add(G.PARTS[n][0], name=n, loc=G.TO_YUP, color=G.PARTS[n][2])
    for piece, loc, nom in TR.visserie():
        a.add(G.PARTS[piece][0], name=nom, loc=G.TO_YUP * loc, color=G.PARTS[piece][2])
    a.add(G.cyl_z(1180, 2, z=-4), name="sol", loc=G.TO_YUP, color=cq.Color(0.90, 0.90, 0.88))
    pied = [TR.dirp(b) * TR.R_PIEDS for b in TR.A_JAMBES]
    trait = lambda u, v_: cq.Workplane().add(cq.Solid.makeCylinder(2.6, (v_ - u).Length, u, v_ - u))
    haut = cq.Vector(0, 0, 3)
    sud, est, ouest = sorted(pied, key=lambda k: k.y)[0], max(pied, key=lambda k: k.x), min(pied, key=lambda k: k.x)
    for i, (u, v_) in enumerate(((sud, est), (sud, ouest), (est, ouest), (cq.Vector(), est))):
        a.add(trait(u + haut, v_ + haut), name=f"cote{i}", loc=G.TO_YUP, color=rouge)
    for i, b in enumerate(TR.A_JAMBES):
        d = TR.dirp(b) * TR.R_ORIGINE
        a.add(G.cyl_z(26, 3, d.x, d.y, -1), name=f"origine{i}", loc=G.TO_YUP, color=cq.Color(0.45, 0.46, 0.48))
    m = (sud + est) * 0.5
    p0, d, _t, _n, long = TR.jambe(TR.A_JAMBES[TR.JAMBES.index(min(TR.JAMBES, key=lambda b: abs(b - 270)))])
    rendu(a, "fourche_trepied_elargi.png", (760, 620, 1010), (20, 200, 30), 39, [
        ("87 cm entre\ndeux pieds", yup((m.x, m.y, 3)), (1240, 930)),
        ("Par terre : 50 cm\nde l'axe au pied", yup((est * 0.68).toTuple()), (880, 655)),
        ("Pieds d'origine :\n23 cm de l'axe", yup((TR.dirp(TR.A_JAMBES[TR.JAMBES.index(min(TR.JAMBES, key=lambda b: abs(b - 270)))]) * TR.R_ORIGINE).toTuple()), (560, 1010)),
        ("Dernier tube\nsorti de 15 cm", yup((p0 + d * (long - 110)).toTuple()), (40, 740)),
        ("Barre à plat :\n28,3 cm de rivet à rivet", yup((TR.rivets(TR.A_JAMBES[TR.JAMBES.index(min(TR.JAMBES, key=lambda b: abs(b - 270)))])[0] * 1.0 + cq.Vector(0, -l / 2, 4)).toTuple()), (40, 470)),
        ("Bague orange serrée", yup((14, -14, p.z + 26)), (1090, 330)),
        ("La tête se serre ici,\nà la même hauteur qu'avant", yup((0, 0, TR.H_BORD - 6)), (980, 60)),
    ])


def boite():
    """La boîte de l'électronique : comment elle se fixe, et ce qu'il y a dedans."""
    from render_explications import rendu
    yup = lambda x, y, z: (x, z, -y)
    recul = lambda n: (-215.0 if "Couvercle" in n else -60.0 if any(k in n for k in ("Vis_M5x25_boite", "Joint_EPDM")) else -95.0 if any(k in n for k in BOITE)
                       else -85.0 if "_console_" in n and "Ecrou" not in n else -22.0 if any(k in n for k in ("Console_Boite", "Ecrou_M5_boite")) else 0.0)
    garder = ("Bras_", "Potence", "SA_Boite", "Couronne", "Socle", "Moyeu", "SA_Bloc_Azimut", "Vis_M5x40_pied", "Rondelle_Large_M5", "Ecrou_Frein_M8_moyeu")
    a = cq.Assembly(name="boite")
    for i, (n, s) in enumerate(G.flatten(F.assembler(90.0, 0.0))):
        if any(k in n for k in garder) and not any(k in n for k in ("Bague_Moyeu", "Insert")):
            a.add(cq.Workplane().add(s.moved(G.trans(0, recul(n), 0))), name=f"p{i}", loc=G.TO_YUP, color=G.PARTS[G.part_key(n)][2])
    xv, zv, z0, zp = *F.BO.VIS_FOND, F.Z_BOITE, F.Z_VIS_BRAS
    rendu(a, "fourche_boite_eclatee.png", (-560, 400, 660), (10, 172, 118), 33, [
        ("Console gauche : son crochet\nse pose dans une encoche\ndu bras", yup(-108, -60, 118), (30, 830)),
        ("Un boulon M5 × 25\npar console", yup(-F.X_VIS_BRAS, -33 - 85, zp), (330, 990)),
        ("2 vis M5 × 25, têtes et joints\ndans la boîte", yup(-xv, F.Y_BOITE - 66, z0 + zv + 5), (440, 60)),
        ("Boîte étanche 220 × 170 × 90,\nvissée par l'intérieur", yup(30, F.Y_BOITE - 140, z0 + 81), (900, 190)),
        ("Couvercle : il s'ouvre\nvers l'arrière", yup(-60, F.Y_BOITE - 306, z0 - 70), (900, 1010)),
    ])
    a = cq.Assembly(name="ouverte")
    for i, (n, s) in enumerate(G.flatten(F.assembler(20.0, 0.0))):
        if "Boite_Couvercle" not in n:
            a.add(cq.Workplane().add(s), name=f"p{i}", loc=G.TO_YUP, color=G.PARTS[G.part_key(n)][2])
    y = F.Y_BOITE
    rendu(a, "fourche_boite_ouverte.png", (-150, 330, 590), (0, 190, 60), 34, [
        ("Batterie 12 V 5 Ah,\ndebout, à gauche", yup(-48, y - 78, z0 - 40), (40, 860)),
        ("Régulateur, contre le fond", yup(76, y - 33, z0 + 66), (1090, 60)),
        ("Plaque électronique,\ndevant le régulateur", yup(40, y - 61, z0 - 5), (1150, 780)),
        ("Wattmètres, fusibles", yup(-46, y - 14, z0 + 56), (40, 130)),
        ("Panneau et\ncapteur solaire", yup(-122, y - 62, z0 + 41), (40, 300)),
        ("Moteurs, fin de course,\ncapteur Hall : par-dessous", yup(30, y - 62, z0 - 100), (900, 1010)),
        ("Interrupteur,\nantenne", yup(116, y - 62, z0 + 34), (1300, 560)),
    ])


def trepied():
    D, noms = F.sur_trepied()
    pre, f0 = "trepied_fourche_", (0, 455, 0)
    assy = D.assemblage(0.0, 40.0, noms)
    r = build_renderer(assy, JOUR)
    r.SetBackground(0.80, 0.86, 0.93)
    shoot(r, pre + "iso.png", (1500, 1080, -1670), focal=f0, angle=34)
    shoot(r, pre + "profil.png", (2550, 560, 0), focal=f0, angle=30)
    shoot(r, pre + "arriere.png", (-1340, 1030, 1670), focal=f0, angle=34)
    r = build_renderer(assy, JOUR, ground=False)
    r.SetBackground(0.80, 0.86, 0.93)
    shoot(r, pre + "detail.png", (-470, 860, 440), focal=(0, 665, 0), angle=34, avec_legende=True)


def main():
    os.makedirs(RA.OUT, exist_ok=True)
    choix = sys.argv[1:] or ["ensemble", "roues", "ficelle", "banc", "montage", "boite", "serrage", "elargi", "trepied"]
    F.construire()
    for nom, vue in (("ensemble", ensemble), ("roues", roues), ("ficelle", ficelle), ("banc", banc), ("trepied", trepied), ("montage", montage), ("boite", boite), ("serrage", serrage), ("elargi", elargi)):
        if nom in choix:
            vue()


if __name__ == "__main__":
    main()
