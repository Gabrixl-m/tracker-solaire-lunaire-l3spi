#!/usr/bin/env python3
"""
Les pièces achetées de la tête (vis, écrous, roulements, moteurs, panneau, boîte électronique...), décrites pour SolidWorks comme les pièces imprimées de recettes.py.

La macro d'assemblage les dessine avant de tout monter. Chaque recette est reconstruite, puis comparée à la forme que generate_fourche.py place dans son assemblage.
Deux formes ne sont pas tout à fait les mêmes, et ce sont des objets du commerce : la batterie (ses huit coins) et le corps de la boîte électronique (les trous y sont percés
droit, et non perpendiculaires à ses parois inclinées de 1,3°).

Utilisation : python scripts/solidworks/achats.py [pièce...]        (compare, et écrit references_achats.json ; une demi-minute)
"""
import json
import math
import multiprocessing
import os
import sys
import time

import cadquery as cq

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import verifier as W
from esquisses import Contour, Piece, cercle, hexagone, oblong, polygone, rect, rond_coupe
from recettes import BO, F, G, tourner_z

REFERENCES = os.path.join(ICI, "references_achats.json")
ACIER, INOX, PLASTIQUE = "Acier", "Acier inoxydable", "Plastique"
NOIR, GRIS, METAL, ALU = (0.13, 0.13, 0.14), (0.86, 0.87, 0.88), (0.66, 0.67, 0.69), (0.80, 0.81, 0.82)


def piece(nom, titre, forme, matiere, couleur, vers=None, tolerance=0.0, mesure=(0.0, 0.0)):
    """tolerance : matière en trop et en moins acceptée (mm3) pour un objet du commerce dessiné un peu plus simplement. mesure : erreur de SolidWorks sur les volumes de
    cette pièce, à chaque fonction (mm3) et à la fin (fraction) ; vue dans SolidWorks 2026, où tous les points de contrôle tombaient pourtant sur la pièce."""
    p = Piece(nom, titre, forme, vers)
    p.matiere, p.couleur, p.tolerance, p.mesure = matiere, couleur, tolerance, mesure
    return p


# --- visserie ---------------------------------------------------------------------------------------------------------------

def vis_m5(L, rondelle):
    def r():
        p = piece(f"Vis_M5x{L}", f"Vis M5 x {L} à tête bombée (ISO 7380)" + (" et sa rondelle" if rondelle else ""), lambda: F.p_vis_m5(L, rondelle), ACIER, METAL)
        e = F.RONDELLE_5[1] if rondelle else 0.0
        if rondelle:
            p.plus("Rondelle", "Z", 0, e, cercle(0, 0, F.RONDELLE_5[0]))
        p.plus("Tete", "Z", e, e + 2.7, cercle(0, 0, 9.5))
        p.moins("Six pans creux", "Z", e + 1, e + 2.7, hexagone(0, 0, 3, "u"))
        p.plus("Corps", "Z", e - L, 0, cercle(0, 0, 4.2))
        return p
    return r


def vis_m8(L):
    def r():
        p = piece(f"Vis_H_M8x{L}", f"Vis H M8 x {L}", lambda: F.p_vis_h_m8(L), ACIER, METAL)
        p.plus("Tete", "X", -5.3, 0, hexagone(0, 0, 13, "u"))
        p.plus("Corps", "X", 0, L, cercle(0, 0, 8))
        return p
    return r


def vis_m3():
    p = piece("Vis_CHC_M3x12", "Vis CHC M3 x 12 (ISO 4762)", lambda: G.p_vis_chc(3.0, 12.0), ACIER, METAL)
    p.plus("Tete", "Z", 0, 3, cercle(0, 0, 5.5))
    p.plus("Corps", "Z", -12, 0, cercle(0, 0, 2.4))
    return p


def ecrou(nom, titre, forme, axe, s, h, d):
    def r():
        p = piece(nom, titre, forme, ACIER, METAL)
        p.plus("Ecrou", axe, 0, h, hexagone(0, 0, s, "u"), cercle(0, 0, d))
        return p
    return r


def rondelle(nom, titre, axe, taille, d):
    def r():
        forme = (lambda: F.cyl_z(*taille).cut(F.cyl_z(d, 3, z=-1))) if axe == "Z" else (lambda: F.cyl_x(*taille, 0).cut(F.cyl_x(d, 4, -1)))
        p = piece(nom, titre, forme, ACIER, METAL)
        p.plus("Rondelle", axe, 0, taille[1], cercle(0, 0, taille[0]), cercle(0, 0, d))
        return p
    return r


def tige():
    c = F.COEUR
    p = piece("Tige_Coeur", "Tige en métal de 4 mm, longue de 62, au coeur de la vis sans fin", lambda: F.cyl_x(c["d"], c["L"], c["fond"]), ACIER, METAL)
    p.plus("Tige", "X", c["fond"], c["fond"] + c["L"], cercle(0, 0, c["d"]))
    return p


# --- roulements et moteur ------------------------------------------------------------------------------------------------------

def roulement(ref, axe, titre, chanfrein=0.0):
    def r():
        t = G.ROULEMENTS[ref]
        forme = F.p_6800 if chanfrein else (lambda: (G.roulement_z if axe == "Z" else G.roulement_x)(ref))
        p = piece(f"Roulement_{ref}", titre, forme, "Acier 100Cr6", (0.72, 0.73, 0.75))
        b, e, c, ri, r0, r1, re_ = t["B"], G.RETRAIT_PROTECTION - 0.01, chanfrein, t["d"] / 2, t["bi"] / 2, t["be"] / 2, t["D"] / 2
        trou = [(0, ri + c), (c, ri), (b - c, ri), (b, ri + c)] if c else [(0, ri), (b, ri)]
        p.tour_plus("Bagues et protections", axe, trou + [(b, r0), (b - e, r0), (b - e, r1), (b, r1), (b, re_), (0, re_), (0, r1), (e, r1), (e, r0), (0, r0)])
        return p
    return r


def moteur():
    m = G.MOT_28
    p = piece("Moteur_28BYJ48", "Moteur pas à pas 28BYJ-48 12 V, sans son arbre", lambda: F.p_moteur(False), "Divers", (0.74, 0.75, 0.78))
    y, ep = -m["decal"], m["oreille_ep"]
    w, sa, h = m["conn"]
    p.plus("Corps", "Z", -m["L"], 0, cercle(0, y, m["d"]))
    p.plus("Oreilles", "Z", -ep, 0, oblong(0, y, m["oreille_l"], m["entraxe"] / 2, "u"))
    p.moins("Trous des oreilles", "Z", -ep, 0, *[cercle(s * m["entraxe"] / 2, y, m["oreille_trou"]) for s in (-1, 1)])
    p.plus("Bloc de connexion", "Z", -m["L"], -m["L"] + h, rect(-w / 2, w / 2, y - m["d"] / 2 - sa, y - m["d"] / 2 + 6))
    p.plus("Bossage", "Z", 0, m["boss_h"], cercle(0, 0, m["boss_d"]))
    return p


def arbre():
    m = G.MOT_28
    p = piece("Arbre_28BYJ48", "Arbre du moteur 28BYJ-48, 5 mm à deux méplats", lambda: F.p_moteur(True), "Laiton", (0.80, 0.65, 0.30), tourner_z(90))
    z = m["arbre"] - m["l_meplat"]
    p.plus("Partie ronde", "Z", m["boss_h"], z, cercle(0, 0, 5))
    p.plus("Partie a deux meplats", "Z", z, m["arbre"], rond_coupe(0, 0, 5, m["meplat"] / 2))
    return p


def micro_rupteur():
    L, e, h = F.SW
    s = F.signe_fdc()
    p = piece("Micro_Rupteur", "Micro-rupteur à levier du fin de course", F.p_micro_rupteur, PLASTIQUE, NOIR)
    p.plus("Corps", "Z", -e, 0, rect(-L / 2, L / 2, *sorted((s * 0.9, s * (0.9 + h)))))
    p.moins("Trous de fixation", "Z", -e, 0, *[cercle(x, s * (0.9 + h - 2.9), 2.3) for x in (-4.75, 4.75)])
    p.plus("Levier", "Z", -e / 2 - 2, -e / 2 + 2, polygone([(x, s * y) for x, y in ((-7, 0.05), (7.5, 0.05), (7.5, 0.45), (-6.4, 0.45), (-6.4, 0.9), (-7, 0.9))][::s]))
    return p


# --- panneau et capteur ----------------------------------------------------------------------------------------------------------

def cadre():
    L, H, T, z0 = G.P["pan_L"] / 2, G.P["pan_H"] / 2, G.P["pan_T"], G.P["pan_back"]
    b, w = 12.0, 1.5
    p = piece("Cadre_Panneau", "Cadre du panneau solaire, 356 x 253 x 30", F.p_cadre, "Aluminium 6063", ALU)
    p.plus("Cadre", "Z", z0, z0 + T, rect(-L, L, -H, H), rect(-L + b, L - b, -H + b, H - b))
    p.moins("Creux du profile", "Z", z0 + w, z0 + T - w, rect(-L + w, L - w, -H + w, H - w))
    for s, cote in ((1, "plus"), (-1, "moins")):
        p.moins(f"Percages des ferrures cote {cote}", "Y", *sorted((s * (H - w), s * H)), *[cercle(x, z0 + T / 2 + z, 3.4) for x, z in F.VIS_FERR[-s]])
    p.moins("Percage du capteur", "X", -L, -L + w, cercle(0, G.CAPTEUR["z_vis"], 3.4))
    return p


def lamine():
    L, H, (z0, z1) = G.P["pan_L"] / 2 - 2, G.P["pan_H"] / 2 - 2, G._z_laminate()
    p = piece("Lamine_PV", "Verre et face arrière du panneau solaire", G.p_lamine, "Verre", (0.10, 0.13, 0.20))
    p.plus("Plaque", "Z", z0, z1, rect(-L, L, -H, H))
    return p


def cellules():
    z, nx, ny, j = G._z_laminate()[1], G.P["cell_nx"], G.P["cell_ny"], 2.0
    _w, l, h = G.p_cellules()
    p = piece("Cellules_PV", f"{nx * ny} cellules du panneau solaire", lambda: G.p_cellules()[0], "Silicium", (0.07, 0.14, 0.38))
    for i in range(nx):
        x = (i - (nx - 1) / 2) * (l + j)
        p.plus(f"Colonne {i + 1}", "Z", z, z + 0.15, *[rect(x - l / 2, x + l / 2, y - h / 2, y + h / 2) for y in ((k - (ny - 1) / 2) * (h + j) for k in range(ny))])
    return p


def boite_jonction():
    z = G._z_laminate()[0]
    p = piece("Boite_Jonction", "Boîte de jonction au dos du panneau", G.p_boite_jonction, PLASTIQUE, NOIR)
    p.plus("Boitier", "Z", z - 14.2, z - 0.2, rect(-30, 30, 40, 85, 4))
    p.plus("Presse etoupe", "Y", 85, 95, cercle(0, z - 7.2, 12))
    return p


def photodiode():
    (l, w, h), (x, d, n) = G.CAPTEUR["bpw"], G.CAPTEUR["pattes"]
    p = piece("Photodiode_BPW34", "Photodiode BPW34 du capteur solaire", G.p_bpw34, "Divers", (0.35, 0.38, 0.45))
    p.plus("Boitier", "Z", -h, 0, rect(-l / 2, l / 2, -w / 2, w / 2))
    p.plus("Pattes", "Z", -h - n, -h, cercle(-x, 0, d), cercle(x, 0, d))
    return p


# --- boîte électronique ------------------------------------------------------------------------------------------------------------

def boite_corps():
    (lx, lz), e, h, a = BO.FOND, BO.PAROI, BO.P_CORPS, BO.DEPOUILLE
    p = piece("Boite_Corps", "Boîte de dérivation étanche 220 x 170 x 90 : corps", BO.corps, PLASTIQUE, GRIS, tolerance=25.0, mesure=(25.0, 0.0004))
    p.plus("Corps", "Y", -h, 0, rect(-lx / 2, lx / 2, -lz / 2, lz / 2, 7), evase=a)
    p.moins("Interieur", "Y", -h, -e, rect(-lx / 2 + e, lx / 2 - e, -lz / 2 + e, lz / 2 - e, 5), evase=a)
    p.moins("Trous du fond", "Y", -e, 0, *[cercle(x, z, BO.D_FOND) for x, z in BO.TROUS_FOND])
    n, t = BO.ENTREES, math.tan(math.radians(a)) * BO.ENTREES["prof"]
    for taille, d in (("Grands", n["d"]), ("Petits", 14.0)):                           # entrées de câble : des cercles en creux, à découper selon le besoin
        for s, cote in ((1, "dessus"), (-1, "dessous")):
            z = s * (lz / 2 + t)
            p.moins(f"{taille} ronds {cote}", "Z", *sorted((z - s * 0.6, z + s * 0.2)), *[cercle(x, -n["prof"], d - k) for x in n["long"] for k in (0, 2.4)])
        for s, cote in ((1, "droite"), (-1, "gauche")):
            x = s * (lx / 2 + t)
            p.moins(f"{taille} ronds a {cote}", "X", *sorted((x - s * 0.6, x + s * 0.2)), *[cercle(-n["prof"], z, d - k) for z in n["court"] for k in (0, 2.4)])
    trous = {c: [(u, -prof, BO.PERCAGES[q]) for _r, q, paroi, u, prof in BO.TRAVERSEES if paroi == c] for c in ("dessous", "droite", "gauche")}
    p.moins("Percages dessous", "Z", -lz / 2 - 4, -lz / 2 + 6, *[cercle(u, y, d) for u, y, d in trous["dessous"]])
    for s, cote in ((1, "droite"), (-1, "gauche")):
        p.moins(f"Percages a {cote}", "X", *sorted((s * (lx / 2 - 6), s * (lx / 2 + 4))), *[cercle(y, u, d) for u, y, d in trous[cote]])
    return p


def boite_couvercle():
    (l, h, ep), e, y = BO.COUVERCLE, BO.PAROI, -BO.P_CORPS
    r = 2 * math.tan(math.radians(BO.DEPOUILLE)) * BO.P_CORPS
    rr = lambda a, b, c: rect(-a / 2, a / 2, -b / 2, b / 2, c)
    p = piece("Boite_Couvercle", "Boîte de dérivation étanche 220 x 170 x 90 : couvercle", BO.couvercle, PLASTIQUE, GRIS)
    p.plus("Dessus", "Y", y - ep, y - ep + e, rr(l, h, 11))
    p.plus("Jupe", "Y", y - ep + e, y, rr(l, h, 11), rr(l - 2 * e, h - 2 * e, 9))
    p.plus("Rebord", "Y", y - 2, y, rr(l - 1, h - 1, 10.5), rr(BO.FOND[0] + r - 2 * e, BO.FOND[1] + r - 2 * e, 5))
    p.moins("Tetes des vis", "Y", -BO.PROFONDEUR, -BO.PROFONDEUR + 1.5, *[cercle(sx * BO.VIS_COUVERCLE[0], sz * BO.VIS_COUVERCLE[1], 8) for sx in (-1, 1) for sz in (-1, 1)])
    return p


def batterie():
    x0, x1, y0, y1, z0, z1 = BO.BATTERIE
    c, j = 1.5, 0.5
    p = piece("Batterie_12V", "Batterie au plomb étanche 12 V 5 Ah", BO.batterie, "Divers", (0.20, 0.20, 0.22), tolerance=4.0)
    p.plus("Bac", "Z", z0, z1, polygone([(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]))
    coins = lambda a0, a1, b0, b1: [polygone([(a - s * j, b - t * j), (a + s * (c + j), b - t * j), (a - s * j, b + t * (c + j))][::s * t]) for a, s in ((a0, 1), (a1, -1)) for b, t in ((b0, 1), (b1, -1))]
    p.moins("Chanfreins le long de X", "X", x0 - 1, x1 + 1, *coins(y0, y1, z0, z1))
    p.moins("Chanfreins le long de Y", "Y", y0 - 1, y1 + 1, *coins(x0, x1, z0, z1))
    p.plus("Bornes", "Z", z1, z1 + BO.BORNES, *[rect(x - 3, x + 3, -32, -24) for x in (-80, -16)])
    return p


def regulateur():
    x0, x1, y0, y1, z0, z1 = BO.REGULATEUR
    p = piece("Regulateur_Charge", "Régulateur de charge 110 x 80 x 25", lambda: BO.bloc(BO.REGULATEUR).edges("|Y").fillet(4), "Divers", (0.10, 0.42, 0.80))
    p.plus("Boitier", "Y", y0, y1, rect(x0, x1, z0, z1, 4))
    return p


def plaque():
    (x0, x1, y0, y1, z0, z1), b, e = BO.PLAQUE, BO.BORD_PLAQUE, BO.E_PLAQUE
    p = piece("Plaque_Electronique", "Plaque à pastilles et ses modules", BO.plaque, "Divers", (0.80, 0.66, 0.38))
    p.plus("Plaque a pastilles", "Y", y1 - e, y1, rect(x0, x1, z0, z1))
    p.plus("Modules", "Y", y0, y1 - e, rect(x0 + b, x1 - b, z0 + 1.5, z1 - 1.5))
    return p


def wattmetres():
    a, b = BO.WATTMETRES
    p = piece("Wattmetres", "Deux wattmètres INA219", BO.wattmetres, "Divers", (0.10, 0.45, 0.30))
    p.plus("Modules", "Y", a[2], a[3], rect(a[0], a[1], a[4], a[5]), rect(b[0], b[1], b[4], b[5]))
    return p


def presse_etoupe():
    i = -BO.PAROI
    p = piece("Presse_Etoupe_PG7", "Presse-étoupe PG7 et l'amorce de son câble", BO.presse_etoupe, PLASTIQUE, (0.20, 0.20, 0.22))
    p.tour_plus("Presse etoupe et cable", "Z", polygone([(-10, 0), (-10, 2.75), (-8, 2.75), (-8, 6.15), (i - 5.1, 6.15), (i - 5.1, 10), (i - 0.1, 10), (i - 0.1, 6.15), (0, 6.15), (0, 9.5), (5, 9.5), (5, 8),
                                                         (19, 8), (19, 2.75), (38, 2.75), (38, 0)], {12: 4}))
    return p


def interrupteur():
    i = -BO.PAROI
    p = piece("Interrupteur_S1", "Interrupteur étanche S1, sous son capuchon", BO.interrupteur, PLASTIQUE, (0.75, 0.10, 0.10), mesure=(0.5, 0.0))
    p.tour_plus("Corps et capuchon", "Z", polygone([(-9, 0), (-9, 5.9), (i - 3.1, 5.9), (i - 3.1, 8.5), (i - 0.1, 8.5), (i - 0.1, 5.9), (0, 5.9), (0, 8.5), (3, 8.5), (3, 6), (17, 6), (17, 0)], {10: 4}))
    p.plus("Bloc de contacts", "Z", -23, -9, rect(-6.5, 6.5, -6.5, 6.5))
    return p


def aerateur():
    i = -BO.PAROI
    p = piece("Aerateur_M12", "Aérateur à membrane M12", BO.aerateur, PLASTIQUE, (0.20, 0.20, 0.22))
    p.tour_plus("Aerateur", "Z", polygone([(-10, 0), (-10, 5.9), (i - 4.1, 5.9), (i - 4.1, 8.5), (i - 0.1, 8.5), (i - 0.1, 5.9), (0, 5.9), (0, 8.5), (9, 8.5), (9, 0)], {8: 2}))
    return p


def antenne():
    i, r, z = -BO.PAROI, 5.5, 16.0
    p = piece("Antenne_LoRa", "Antenne LoRa 868 MHz articulée", BO.antenne, PLASTIQUE, (0.20, 0.20, 0.22))
    pts = [(z + r, 0.0), (-12.0, 0.0), (-12.0, 3.15), (i - 2.6, 3.15), (i - 2.6, 5.5), (i - 0.1, 5.5), (i - 0.1, 3.15), (0.0, 3.15), (0.0, 4.5), (3.0, 4.5), (3.0, 3.15), (z - math.sqrt(r * r - 3.15 ** 2), 3.15)]
    p.tour_plus("Traversee et rotule", "Z", Contour([("L", a, b) for a, b in zip(pts, pts[1:])] + [("A", pts[-1], pts[0], (z, 0.0), -1)], [("Rayon", "R", (f"{len(pts) - 1}c",), r)]))
    p.plus("Brin", "X", -105, 0, cercle(0, z, 9.5))
    return p


# le nom de chaque forme dans generate_fourche.py (G.PARTS), et sa recette
ACHATS = {"Vis_CHC_M3x12": vis_m3, "Ecrou_M3": ecrou("Ecrou_M3", "Écrou M3 (ISO 4032)", G.p_ecrou_m3, "Z", 5.5, 2.4, 2.6),
          "Vis_M5x25": vis_m5(25, True), "Vis_M5x40": vis_m5(40, False), "Rondelle_M5": rondelle("Rondelle_M5", "Rondelle moyenne M5, 12 x 1", "Z", F.RONDELLE_5, 5.3),
          "Ecrou_M5": ecrou("Ecrou_M5", "Écrou M5 (ISO 4032)", F.p_ecrou_m5, "Z", 8, F.H_ECROU_5, 4.25),
          "Vis_H_M8x80": vis_m8(80), "Vis_H_M8x40": vis_m8(40), "Vis_H_M8x30": vis_m8(30), "Rondelle_M8": rondelle("Rondelle_M8", "Rondelle moyenne M8, 18 x 1,5", "X", F.RONDELLE_8, 8.4),
          "Ecrou_M8": ecrou("Ecrou_M8", "Écrou M8 (ISO 4032)", F.p_ecrou_m8, "X", 13, 6.8, 8.05), "Tige_Coeur": tige,
          "Roulement_6806": roulement("6806", "Z", "Roulement d'azimut 6806ZZ 30 x 42 x 7"), "Roulement_608": roulement("608", "X", "Roulement d'élévation 608ZZ 8 x 22 x 7"),
          "Roulement_6800": roulement("6800", "X", "Roulement des vis sans fin 6800ZZ 10 x 19 x 5", 0.3),
          "Moteur_Azimut_28BYJ": moteur, "Moteur_Elevation_28BYJ": moteur, "Arbre_28BYJ": arbre, "Micro_Rupteur": micro_rupteur,
          "Cadre_Panneau": cadre, "Lamine_PV": lamine, "Cellules_PV": cellules, "Boite_Jonction": boite_jonction, "Photodiode_BPW34": photodiode,
          "Boite_Corps": boite_corps, "Boite_Couvercle": boite_couvercle, "Batterie_12V": batterie, "Regulateur_Charge": regulateur, "Plaque_Electronique": plaque, "Wattmetres": wattmetres,
          "Presse_Etoupe_PG7": presse_etoupe, "Interrupteur_S1": interrupteur, "Aerateur_M12": aerateur, "Antenne_LoRa": antenne}
RECETTES = list(dict.fromkeys(ACHATS.values()))                                 # les deux moteurs sont le même fichier


def controler(i):
    """Une pièce : (nom, identique ?, phrase, références) ; les mêmes contrôles que verifier.py, contre la forme de generate_fourche.py."""
    t0, p = time.time(), RECETTES[i]()
    nuls, vaines, etapes = [], [], []

    def etape(f, x):
        v, c, a = W.proprietes(x)
        if abs(v - (etapes[-1][1] if etapes else 0)) < 1e-4:
            vaines.append(f.nom)
        etapes.append([f.nom, v, *c, a])
        if W.aretes_nulles(x) or not x.isValid():
            nuls.append(f.nom)
    s = p.construire(etape)
    o = cq.Compound.makeCompound(p.original().vals()).moved(p.vers)
    plus, moins = W.volume(s.cut(o)), W.volume(o.cut(s))
    dim = max(abs(a - b) for a, b in zip(W.boite(s), W.boite(o)))
    e = W.esquisses(p)
    libres = [n for n, l, _c in e if l]
    ok = plus + moins < max(1e-3, p.tolerance) and dim < 1e-3 and len(s.Solids()) == len(o.Solids()) and not nuls and not libres and not vaines
    phrase = (f"{'identique' if ok and plus + moins < 1e-3 else 'acceptée' if ok else 'DIFFÉRENTE':10s} {p.nom:22s} {len(p.fonctions):2d} fonctions, {sum(x[2] for x in e):3d} cotes ; en trop {plus:.4f}, "
              f"en moins {moins:.4f} mm3 sur {etapes[-1][1]:.0f} ; {time.time() - t0:.0f} s" + "".join(f" ; {n} : {l}" for n, l in (("épaisseur nulle", nuls), ("sous-contraintes", libres), ("sans effet", vaines)) if l))
    pts = W.points_de_controle(s)                                              # un par face, 200 au plus : les 72 cellules du panneau se répètent
    return p.nom, ok, phrase, dict(etapes=etapes, fonctions=len(p.fonctions), cotes=sum(x[2] for x in e), faces=len(s.Faces()), points=pts[::1 + len(pts) // 200])


def main():
    t0, choix = time.time(), sys.argv[1:]
    noms = [r().nom for r in RECETTES]
    memo = json.load(open(REFERENCES, encoding="utf-8")) if os.path.exists(REFERENCES) else {}
    mauvaises = 0
    with multiprocessing.get_context("spawn").Pool(4) as pool:
        for nom, ok, phrase, ref in pool.imap(controler, [i for i, n in enumerate(noms) if not choix or n in choix]):
            print(phrase, flush=True)
            mauvaises += not ok
            memo[nom] = ref
    with open(REFERENCES, "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(f'"{n}": {json.dumps(memo[n], ensure_ascii=False)}' for n in noms if n in memo) + "\n}\n")
    print(f"{len(memo)} pièces achetées ; {mauvaises} différente(s) ; {time.time() - t0:.0f} s")
    return mauvaises


if __name__ == "__main__":
    sys.exit(main())
