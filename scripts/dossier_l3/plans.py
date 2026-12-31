#!/usr/bin/env python3
"""Plans du tracker terrestre : ensembles, pièces imprimées, nomenclature (« Dossier L3/Plans_et_nomenclature.pdf »).

    python scripts/dossier_l3/plans.py                 toutes les feuilles
    python scripts/dossier_l3/plans.py palier socle    seulement ces feuilles, dans un PDF d'essai

Les pièces viennent de generate_fourche.py et les cotes sont mesurées dessus (mise_en_plan.py)."""
import csv
import math
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ICI, os.path.dirname(ICI)]
import cadquery as cq
import generate_fourche as F
import generate_tracker as G
import generate_trepied as TR
import numpy as np
from mise_en_plan import Dossier, Feuille, Projection, nombre

SORTIE = os.path.join(G.RACINE, "Dossier L3")
DATE = "31/12/2026"
PROJET = "Tracker solaire 2 axes, cas terrestre (28BYJ-48) · L3 Sciences pour l'ingénieur, coloration Matière"
ORGANISME = "Université de La Réunion · UFR Sciences et Technologies"
EPROUVETTE = "d'après l'éprouvette"
LOGEMENT = "Logements de roulement : cote du fichier à imprimer, à ajuster d'après l'éprouvette. Sur la pièce, le roulement doit entrer en forçant légèrement."


def piece(nom, dx=0.0, dy=0.0, dz=0.0, tour=0.0):
    """Forme d'une pièce, tournée autour de l'azimut puis déplacée pour que ses cotes partent d'un point utile."""
    v = [s for x in G.PARTS[nom][0].vals() for s in x.Solids()]
    return [s.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), tour).translate(cq.Vector(dx, dy, dz)) for s in v]


def masse(nom):
    g = F.MASSE_IMPRIMEE[nom]
    return f"{int(g + 0.5)} g ({'100' if nom.startswith(PLEINES) else '40'} %)"


PLEINES = ("Couronne", "Ferrure", "Palier", "Fond", "Mors", "Capteur_Solaire_Boitier", "Vis_Sans_Fin", "Molette", "Bague", "Moyeu", "Eclisse")


def sans_dents(fabrique):
    """La même roue sans ses dents : la norme (ISO 2203) les remplace par des cercles."""
    vrai = F.tailler
    F.tailler = lambda roue, *a, **k: roue
    try:
        w = fabrique()
    finally:
        F.tailler = vrai
    return [s for x in w.vals() for s in x.Solids()]


# ------------------------------------------------------------------------------------------------ axe d'azimut
def polaire(r, a):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))


def socle(dos):
    zf, sortie = F.Z_FOND, G.P["phi_box"]
    p, zb, d = piece("Socle", dz=-zf, tour=-sortie), F.Z_BAS - zf, 42 + G.AJ["roulement"]         # la sortie des câbles à droite
    H, haut, enc = F.Z_SOCLE - zf, 58 - zf, F.Z_BAS - 7 - zf - 0.6
    f = Feuille(dos, "TS-10", "Socle", "1:1", "PETG, 40 %", masse("Socle"), "1", modele="Socle",
                notes=[LOGEMENT, "6 inserts M3 longs posés à chaud (220 à 250 °C), à fleur : 3 dessus, 3 dessous. Imprimer debout, ouverture en bas."])
    a = f.vue(Projection(p, "face", coupe=0), 112, 218, (0, H / 2), nom=("A-A", 274))
    a.axe(0, 0, 0, H, 6)
    a.axe(-F.R_VIS_FOND, 0, -F.R_VIS_FOND, 7, 3)
    a.h(-d / 2, d / 2, 1, "haut", va=H, vb=H, pre="Ø", ctrl=("Logement du 6806 haut", None, None, EPROUVETTE), dec=2, geo=[("coaxialite", "Ø0,2", "A")])
    a.h(-d / 2, d / 2, 1, "bas", va=zb, vb=zb, pre="Ø", ctrl=("Logement du 6806 bas", None, None, EPROUVETTE), dec=2, ref="A", decal=0)
    a.v(0, zb, 1, "gauche", ub=-d / 2)
    a.v(zb, zb + 7, 1, "gauche", ua=-d / 2, ub=-d / 2)
    a.v(0, H, 2, "gauche")
    a.v(haut, H, 1, "droite", ua=d / 2, ctrl=("Profondeur du logement haut",))
    a.v(zb, haut, 2, "droite", ua=d / 2, ub=d / 2, ctrl=("Écart entre les deux appuis",))
    a.v(0, enc, 1, "droite", dehors="g", ctrl=("Hauteur de la sortie des câbles",))
    a.geo(-28, H, -10, 14, [("perpendicularite", "0,2", "A")], "Dessus du socle")
    h = f.vue(Projection(p, "dessus"), 112, 88, (0, 0))
    couronne_ = [polaire(27.0, 120 * k - sortie) for k in range(3)]
    h.croix((0, 0), 62)
    h.cercle_axe((0, 0), 54)
    for q in couronne_:
        h.croix(q, 4, 1)
    h.trace_coupe("A", v=0, sens=1)
    h.dia(couronne_[1], 4.0, 60, 30, pre="3 × ", plus=["profondeur 6,5, insert M3 long,", "puis Ø3,4 jusqu'à 10 ; également", "répartis sur Ø54"])
    h.dia((0, 0), 62, 215, 9)
    c = f.vue(Projection(p, "dessous"), 235, 214, (0, 0), nom=("C", 258))
    a.fleche_vue("C", -26, 0, 0, -1, 24)
    c.croix((0, 0), 62)
    c.cercle_axe((0, 0), 2 * F.R_VIS_FOND)
    trous = [(x, -y) for x, y in (polaire(F.R_VIS_FOND, a_ + F.A_BASE - sortie) for a_ in F.A_VIS_FOND)]          # vus de dessous
    for q in trous:
        c.croix(q, 4, 1)
    bas = min(trous, key=lambda q: q[1])
    c.dia(bas, 4.0, 300, 16, pre="3 × ", plus=["profondeur 6,5, insert M3 long", f"sur Ø{nombre(2 * F.R_VIS_FOND)}, à 94°, 94° et 172°"])
    c.dia((0, 0), 56, 145, 14)
    c.v(-F.L_ENCOCHE / 2, F.L_ENCOCHE / 2, 1, "droite", ctrl=("Largeur de la sortie des câbles",))
    c.note(*polaire(30.8, 42), ["2 fentes 3,2 × 5,5", "pour attacher les câbles"], 12, 13)
    f.vue(Projection(p, "iso_b"), 362, 130, ech=0.8)
    f.fermer()


def fond(dos):
    zb, m = F.Z_COLL, TR.MANCHON
    p = piece("Fond_Socle", dz=-zb, tour=-F.A_BASE)                                             # boulons vers le haut de la feuille
    H, toit, zv, db = F.Z_FOND - zb, F.Z_FOND - F.EP_TOIT - zb, F.ZM - zb, m["d_bas"] + F.JEU_MANCHON
    f = Feuille(dos, "TS-11", "Fond du socle", "1:1", "PETG, 100 %", masse("Fond_Socle"), "1", modele="Fond_Socle",
                notes=["Alésage : le manchon du trépied est relevé sur photos, à 0,3 mm près. Le mesurer au pied à coulisse avant d'imprimer (TS-07).", "Imprimer le toit en bas, sans support."])
    a = f.vue(Projection(p, "droite", coupe=0), 112, 243, (0, H / 2), nom=("A-A", 268))
    a.axe(0, 0, 0, H, 5)
    a.axe(F.R_VIS_FOND, 0, F.R_VIS_FOND, H, 3)
    a.v(0, H, 1, "droite")
    a.v(toit, H, 1, "gauche", ua=-25.9, dehors="d", ctrl=("Toit",))
    a.v(0, F.Z_FOND - 5.8 - zb, 2, "droite", ub=F.R_VIS_FOND + 3.1, ctrl=("Profondeur des lamages",))
    a.note(15, 0.5, ["gorge Ø36,2", "profondeur 0,5"], 9, -13)
    c = f.vue(Projection(p, "dessous"), 112, 152, (0, 0), nom=("C", 212))
    a.fleche_vue("C", -8, 0, 0, -1, 9)
    c.croix((0, 0), 62)
    c.trace_coupe("A", u=0, sens=-1, ext=(8, 17))
    c.dia((0, 0), db, 215, 34, ctrl=("Alésage du manchon, en bas", "pied à coulisse", None, "à ajuster au manchon"), plus=[f"conique : Ø{nombre(m['d_haut'] + F.JEU_MANCHON)} en haut"])
    c.dia((0, 0), 62, 140, 10)
    c.h(-21.5, 21.5, 1, "haut", ctrl=("Logement du mors",))
    x, y = polaire(F.R_VIS_FOND, 356)
    c.dia((x, -y), 3.5, 20, 16, pre="3 × ", plus=["lamage Ø6,2 dessous", f"sur Ø{nombre(2 * F.R_VIS_FOND)}, à 94°, 94° et 172°"])
    b = f.vue(Projection(p, "dessus", coupe=zv), 262, 220, (0, 0), nom=("B-B", 276))
    b.croix((0, 0), 62)
    for s_ in (-1, 1):
        b.axe(s_ * F.X_SERRE, -31, s_ * F.X_SERRE, 31, 3)
    b.v(0, F.Y_TETE, 1, "droite", ua=21.5, ctrl=("Appui des rondelles",))
    b.v(-25.9, 0, 1, "gauche", ub=-21.5)
    d = f.vue(Projection(p, "arriere"), 262, 142, (0, H / 2), nom=("D", 164))
    b.fleche_vue("D", 0, 31, 0, 1, 12)
    d.axe(0, 0, 0, H, 4)
    for s_ in (-1, 1):
        d.croix((s_ * F.X_SERRE, zv), 5.6, 2)
    d.trace_coupe("B", v=zv, sens=-1, ext=(19, 8))
    d.h(-F.X_SERRE, F.X_SERRE, 1, "bas", va=zv, vb=zv, ctrl=("Entraxe des boulons M5",))
    d.v(0, zv, 1, "gauche", ub=-F.X_SERRE, ctrl=("Hauteur des boulons M5",))
    d.dia((F.X_SERRE, zv), 5.6, 330, 26, pre="2 × ")
    f.vue(Projection(p, "iso_b"), 360, 205, ech=0.9)
    f.fermer()


def mors(dos):
    zb, m = F.Z_COLL + 0.2, TR.MANCHON
    p, zv = piece("Mors_Trepied", dz=-zb, tour=-F.A_BASE), F.ZM - zb
    H = F.Z_FOND - F.EP_TOIT - 0.3 - zb
    f = Feuille(dos, "TS-28", "Mors du trépied", "2:1", "PETG, 100 %", masse("Mors_Trepied"), "1", modele="Mors_Trepied",
                notes=["Alésage : comme celui du fond (TS-11), à ajuster au manchon mesuré.", "Imprimer les logements d'écrou vers le haut, sans support. Les écrous M5 s'y glissent par-dessous, sans rondelle."])
    c = f.vue(Projection(p, "dessous"), 108, 222, (0, 13), ech=2, nom=("C", 262))
    c.axe(0, -4, 0, 25.4, 5)
    c.h(-21, 21, 1, "bas", ctrl=("Largeur du mors",))
    c.v(1.2, 25.4, 1, "gauche")
    d_bas = m["d_bas"] + (m["d_haut"] - m["d_bas"]) * 0.2 / m["h"] + F.JEU_MANCHON
    c.dia((0, 0), d_bas, 50, 72, ctrl=("Alésage du manchon, en bas", "pied à coulisse", None, "à ajuster au manchon"), plus=[f"conique : Ø{nombre(m['d_haut'] + F.JEU_MANCHON)} en haut"])
    c.trace_coupe("A", u=F.X_SERRE, sens=-1, ext=(12, 8))
    c.h(-F.X_SERRE - 4.15, -F.X_SERRE + 4.15, 1, "haut", ctrl=("Logement des écrous M5",))
    d = f.vue(Projection(p, "arriere"), 108, 118, (0, H / 2), ech=2, nom=("D", 152))
    c.fleche_vue("D", -14, 1.2, 0, -1, 10)
    d.axe(0, 0, 0, H, 4)
    for s_ in (-1, 1):
        d.croix((s_ * F.X_SERRE, zv), 5.6, 2)
    d.h(-F.X_SERRE, F.X_SERRE, 1, "bas", va=zv, vb=zv, ctrl=("Entraxe des boulons M5",))
    d.v(0, zv, 1, "gauche", ub=-F.X_SERRE, ctrl=("Hauteur des boulons M5",))
    d.v(0, H, 1, "droite")
    d.dia((F.X_SERRE, zv), 5.6, 40, 26, pre="2 × ")
    a = f.vue(Projection(p, "droite", coupe=F.X_SERRE), 268, 215, (-12, H / 2), ech=2, nom=("A-A", 246))
    a.axe(-25, zv, 0, zv, 3)
    a.h(F.Y_ECROU, -1.2, 1, "haut", ctrl=("Appui des écrous, depuis le joint",))
    a.h(F.Y_ECROU - 1.2, F.Y_ECROU, 1, "bas", dehors="d")
    a.h(F.Y_ECROU - 6.2, F.Y_ECROU, 2, "bas")
    a.v(0, zv + 4.9, 1, "gauche", ub=F.Y_ECROU - 6.2)
    f.vue(Projection(p, "iso_b"), 350, 150, ech=1.4)
    f.fermer()


def moyeu(dos):
    z0 = F.Z_BAS - F.JEU_6806
    p, H = piece("Moyeu", dz=-z0), F.ZP[0] - z0
    d, (x1, x2), xp = 30 + G.AJ["moyeu"], F.CRETES["bas"], F.CRETES["potence"][0]
    f = Feuille(dos, "TS-12", "Moyeu tournant", "1:1", "PETG, 100 %", masse("Moyeu"), "1", modele="Moyeu",
                notes=["Tube : les deux bagues intérieures des 6806 s'y enfilent en forçant légèrement ; à ajuster d'après l'éprouvette.",
                       "Imprimer tube vers le haut, 100 %. Le boulon central M8 × 80 garde les couches du tube comprimées.",
                       "Rainures en V à 90°, profondeur 2 : les crêtes des bras et de la potence doivent y entrer à fond, à la main."])
    a = f.vue(Projection(p, "face", coupe=0), 118, 222, (0, H / 2), nom=("A-A", 270))
    a.axe(0, 0, 0, H, 5)
    a.h(-d / 2, d / 2, 1, "bas", pre="Ø", ctrl=("Tube, portée des 6806", None, None, EPROUVETTE), dec=2, ref="A")
    a.h(-F.R_BRIDE, F.R_BRIDE, 1, "haut", pre="Ø")
    a.v(0, H, 2, "gauche", ua=-d / 2)
    a.v(H - 11, H, 1, "droite", dehors="g")
    a.v(0, 65 - z0, 1, "gauche", ua=-d / 2, ub=-d / 2, ctrl=("Du bout du tube à l'épaulement Ø33",))
    a.geo(-38, H, -12, 16, [("perpendicularite", "0,2", "A")], "Dessus de la bride")
    h = f.vue(Projection(p, "dessus"), 118, 92, (0, 0))
    h.croix((0, 0), 95)
    h.trace_coupe("A", v=0, sens=1, ext=(27, 9))
    for x, y in F.TROUS_PIED:
        h.croix((x, y), 5.6, 1)
    h.h(-xp, xp, 1, "bas", va=-20, vb=-20, libre=True, ctrl=("Écart des rainures de la potence",))
    h.h(-x1, x1, 2, "bas", va=-30, vb=-30, libre=True, ctrl=("Écart des rainures intérieures des bras",))
    h.h(-x2, x2, 3, "bas", va=-24, vb=-24, libre=True)
    h.h(-33, 33, 1, "haut", va=11, vb=11, ctrl=("Entraxe des trous des bras",))
    h.v(-11, 11, 1, "gauche", ua=-33, ub=-33)
    h.dia((33, 11), 5.6, 25, 22, pre="4 × ")
    h.dia((0, 0), F.D_M8, 335, 56)
    h.note(0, F.R_ERGOT, "ergot de butée, largeur 8", 36, 2)
    c = f.vue(Projection(p, "dessous"), 268, 210, (0, 0), nom=("C", 264))
    a.fleche_vue("C", 30, H - 11, 0, -1, 14)
    c.croix((0, 0), 95)
    c.note(33, -11 + 8.25 / 2, ["4 logements d'écrou M5", "8,25 sur plats, profondeur 5,6"], 28, 22, ctrl=("Logement des écrous M5, sur plats", None, "8,25"))
    f.vue(Projection(p, "iso"), 365, 128, ech=0.62)
    f.fermer()


def bague(dos):
    p = piece("Bague_Moyeu", dz=-(F.Z_BAS - F.JEU_6806 - F.EP_BAGUE))
    f = Feuille(dos, "TS-13", "Bague du moyeu", "2:1", "PETG, 100 %", masse("Bague_Moyeu"), "1", modele="Bague_Moyeu",
                notes=["Serrée sous le 6806 bas par le boulon central M8 × 80, avec une rondelle de 18 mm."])
    a = f.vue(Projection(p, "face", coupe=0), 120, 215, (0, F.EP_BAGUE / 2), ech=2, nom=("A-A", 230))
    a.axe(0, 0, 0, F.EP_BAGUE, 5)
    a.v(0, F.EP_BAGUE, 1, "droite", ctrl=("Épaisseur de la bague",))
    h = f.vue(Projection(p, "dessus"), 120, 130, (0, 0), ech=2)
    h.croix((0, 0), 33)
    h.trace_coupe("A", v=0, sens=1)
    h.dia((0, 0), G.ROULEMENTS["6806"]["bi"], 320, 14)
    h.dia((0, 0), F.D_M8, 40, 50, ctrl=("Trou du boulon central",))
    f.vue(Projection(p, "iso"), 300, 200, ech=2)
    f.fermer()


DENTURE = lambda angle: [["Nombre de dents (au tour)", "132"], ["Pas, mesuré sur le primitif", "3 mm"], ["Diamètre primitif", f"{nombre(2 * F.RP)} mm"], ["Vis sans fin", "TS-23, 1 filet, à droite"],
                         ["Rapport de réduction", "132 : 1"], ["Entraxe avec la vis", f"{nombre(F.C)} mm, réglable"], ["Dents", "hélicoïdales, ouvertes"], ["Angle d'hélice", f"{nombre(math.degrees(F.GAMMA), 1)}°, à droite"],
                         ["Angle de flanc", f"{nombre(math.degrees(F.ALPHA))}°"], ["Jeu entre dents et filet", "0,30 mm"], ["Dents taillées", angle]]


def dents(roue, z, a0=0.0):
    """Quelques vraies dents autour de l'angle a0, dans la moitié z' <= z de la roue : pour le détail."""
    b = cq.Workplane("XY").box(9.0, 11, 40).translate((F.RT - 3.2, 0, z)).rotate((0, 0, 0), (0, 0, 1), a0)
    return [s for x in roue for s in x.intersect(b.val()).Solids()]


def couronne(dos):
    zs, zh = F.Z_SOCLE, F.ZA + F.E_SECT / 2
    p = [s.translate(cq.Vector(0, 0, -zs)) for s in sans_dents(F.p_couronne)]
    e, d = zh - zs, 42 + G.AJ["roulement"]
    f = Feuille(dos, "TS-14", "Couronne d'azimut", "1:1", "PETG, 100 %", masse("Couronne_Azimut"), "1", modele="Couronne_Azimut",
                notes=["Denture représentée selon l'ISO 2203 ; profil exact dans le modèle 3D (enveloppe du filet de la vis).", "Essayer d'abord une vis sans fin (TS-23) sur le morceau de couronne de l'éprouvette. Imprimer dents dans le plan du plateau, 100 %."])
    a = f.vue(Projection(p, "droite", coupe=0), 105, 240, (0, e / 2), nom="A-A")
    a.axe(0, 0, 0, e, 5)
    for s in (-1, 1):
        a.axe(s * F.RP, 0, s * F.RP, e, 3)
    a.h(-d / 2, d / 2, 1, "bas", va=0, vb=0, pre="Ø", ctrl=("Centrage sur le 6806", None, None, EPROUVETTE), dec=2, ref="A")
    a.v(0, e, 2, "droite")
    a.v(0, F.Z_VOILE - zs, 1, "droite", ub=54, dehors="g")
    h = f.vue(Projection(p, "dessus"), 105, 108, (0, 0))
    h.croix((0, 0), 2 * F.RT)
    h.cercle_axe((0, 0), 2 * F.RP)
    h.cercle_axe((0, 0), 54)
    h.trace_coupe("A", u=0, sens=-1, ext=(6, 6))
    h.dia((0, 0), 2 * F.RT, 150, 8, ctrl=("Diamètre de tête",))
    for x, y in F.TROUS_COURONNE:
        h.croix((x, y), 3.5, 1.5)
    h.dia(F.TROUS_COURONNE[0], 3.5, 30, 62, pre="3 × ", plus=["lamage Ø6,4, profondeur 3,3 : vis CHC M3", "également répartis sur Ø54"])
    g0, g1, gp = F.GORGE
    h.note(28.5, 20.0, [f"gorge de Ø{nombre(2 * g0)} à Ø{nombre(2 * g1)}", f"profondeur {nombre(gp)} : le bout des vis des pieds y passe"], 50, 38)
    h.v(-F.R_AIMANT, 0, 1, "droite", ua=0, ub=0, ctrl=("Rayon de l'aimant",))
    h.dia((0, -F.R_AIMANT), 5.1, 300, 14, plus=["profondeur 2,6 : aimant Ø5 × 2"], vers=1)
    vrai = [s.translate(cq.Vector(0, 0, -zs)) for s in piece("Couronne_Azimut")]
    q = Projection(dents(vrai, F.ZA - zs), "dessus", coupe=F.ZA - zs, section=True)
    f.vue(q, 262, 232, (F.RT - 3.2, 0), ech=5, nom=("Dents, coupe à mi-largeur (5:1)", 266))
    f.tableau(326, 262, DENTURE("toutes"), (44, 38), titre="Denture")
    f.vue(Projection(p, "iso"), 345, 140, ech=0.5)
    f.fermer()


# ------------------------------------------------------------------------------------------------ structure
LONG = ((0, 0, 1), (0, 1, 0))                          # vue de dessus, longueur de la potence (axe Y) à l'horizontale
LONG_B = ((0, 0, -1), (0, 1, 0))                       # la même, de dessous


def potence(dos):
    p, yb, e, k = piece("Potence", dz=-F.ZP[0]), F.Y_POT, F.ZP[1] - F.ECLISSE["ep"] - F.ZP[0], F.CRETES["h"] - 0.3
    xk, fond = F.CRETES["potence"][0], F.Z_SERRE - F.ZP[0]
    f = Feuille(dos, "TS-15", "Potence", "1:1", "PETG, 100 %", masse("Potence"), "1", modele="Potence",
                notes=["Le tenon 40 × 20 reçoit le berceau d'azimut, qui coulisse dessus pour régler le jeu de la denture.", "Imprimer sur le côté, sans support : les crêtes dessus et dessous restent dans le plan des couches.",
                       "Les crêtes entrent dans les rainures du moyeu (TS-12) et de l'éclisse (TS-16) : elles bloquent la potence."])
    a = f.vue(Projection(p, "droite", coupe=0), 118, 192, ((yb + 20) / 2, e / 2), nom=("A-A", 214))
    a.axe(0, 0, 0, e, 6)
    a.v(0, e, 1, "gauche", ctrl=("Épaisseur du tenon",))
    a.v(0, fond, 1, "droite", ub=4.3, ctrl=("Plancher sous l'écrou M8",))
    a.v(-k, e + k, 2, "droite", ua=20, ub=20, libre=True)
    a.ref(-50, 0, "A", 0, -1, L=2)
    a.geo(-82, e, 8, 9, [("parallelisme", "0,2", "A")], "Dessus du tenon")
    h = f.vue(Projection(p, LONG), 118, 118, ((yb + 20) / 2, 0))
    h.trace_coupe("A", v=0, sens=1, ext=(31, 26))
    h.croix((0, 0), 26)
    ym = [-F.C + v for _x, v in F.V_M5]
    for x, v in F.V_M5:
        h.croix((-F.C + v, -x), 5.6, 1.5)                                  # sur cette vue, x va vers le bas
    h.h(yb, 20, 3, "bas")
    h.h(-24, 20, 1, "bas", va=-xk, vb=-xk, libre=True, decal=10)
    h.h(ym[0], 0, 2, "bas", va=10, vb=0, decal=-12)
    h.h(ym[0], ym[1], 1, "haut", va=10, vb=-10, ctrl=("Entraxe des vis du berceau, en long",))
    h.v(-20, 20, 1, "gauche", ctrl=("Largeur du tenon",))
    h.v(-10, 10, 2, "gauche", ua=ym[0], ub=ym[1], ctrl=("Entraxe des vis du berceau, en travers",))
    h.v(-xk, xk, 1, "droite", ua=20, ub=20, libre=True, ctrl=("Écart des crêtes",))
    h.dia((ym[1], -10), 5.6, 20, 12, pre="2 × ")
    h.dia((0, 0), F.D_M8, 305, 36)
    h.note(9.2, 9.2, ["lamage Ø26, en goutte", "rondelle et écrou M8"], 24, 19)
    c = f.vue(Projection(p, LONG_B), 118, 247, ((yb + 20) / 2, 0), nom=("C", 271))
    a.fleche_vue("C", -80, 0, 0, -1, 12)
    c.note(ym[1], 10 + 8.25 / 2, ["2 logements d'écrou M5", "8,25 sur plats, profondeur 6"], 78, 13, ctrl=("Logement des écrous M5, sur plats", None, "8,25"))
    c.note(-40, -2.4, ["rainure du capteur Hall", "largeur 4,8, profondeur 2,2"], 85, -10)
    f.vue(Projection(p, "iso"), 320, 150)
    f.fermer()


def eclisse(dos):
    e, d = F.ECLISSE["ep"], F.ECLISSE["demi"]
    p, (x1, x2), xp = piece("Eclisse", dz=-(F.ZP[1] - e)), F.CRETES["haut"], F.CRETES["potence"][0]
    f = Feuille(dos, "TS-16", "Éclisse", "1:1", "PETG, 100 %", masse("Eclisse"), "1", modele="Eclisse",
                notes=["Six rainures en V à 90°, profondeur 2 : les crêtes des bras et de la potence y entrent à fond, sans jeu.", "Noyée dans le dessus des deux pieds, elle porte aussi sur la potence.", "Imprimer à plat, rainures dessous, 100 %."])
    a = f.vue(Projection(p, "face", coupe=0), 125, 232, (0, e / 2), nom="A-A")
    a.v(0, e, 1, "droite", ctrl=("Épaisseur",), dehors="d")
    a.h(-xp, xp, 1, "bas", va=2, vb=2, ctrl=("Écart des rainures de la potence",))
    a.h(-x1, x1, 2, "bas", va=2, vb=2, ctrl=("Écart des rainures intérieures",))
    a.h(-x2, x2, 3, "bas", va=2, vb=2, ctrl=("Écart des rainures extérieures",))
    h = f.vue(Projection(p, "dessus"), 125, 150, (0, 0))
    h.trace_coupe("A", v=0, sens=1, ext=(24, 18))
    for x, y in F.TROUS_PIED:
        h.croix((x, y), 15.6, 1)
    h.h(-33, 33, 1, "bas", va=-11, vb=-11, ctrl=("Entraxe des vis",))
    h.h(-d, d, 2, "bas")
    h.v(-20, 20, 2, "gauche", decal=9)
    h.v(-11, 11, 1, "gauche", ua=-33, ub=-33, decal=5)
    h.dia((33, 11), 5.6, 62, 32, pre="4 × ", plus=["lamage de 15,6 ouvert sur le bord,", "profondeur 2,7 : rondelle M5"])
    h.rayon((d - 3, -17), 3, 315, 8, pre="4 × ")
    f.vue(Projection(p, "iso_b"), 330, 170, ech=0.9)
    f.fermer()


def _bras(dos, sg):
    nom, x0, zb = ("Bras_Droit", 20.1, F.ZP[0]) if sg > 0 else ("Bras_Gauche", -20.1, F.ZP[0])
    p, k, ze = piece(nom, dx=-x0, dz=-zb), F.CRETES["h"] - 0.3, F.ZP[1] - F.ECLISSE["ep"] - zb
    xe, haut = (F.XD + 10 - x0) if sg > 0 else (F.XG - 10 - x0), F.H_PROF - zb
    xc = xe - sg * 20
    trous = [(sg * y, F.ZT + z - zb) for y, z in F.VIS_PALIER] + ([(x, F.ZT - F.C + v - zb) for x, v in F.V_M5] if sg > 0 else [])           # (y, z), palier puis berceau
    f = Feuille(dos, "TS-17" if sg > 0 else "TS-18", "Bras droit" if sg > 0 else "Bras gauche", "1:2", "PETG, 40 %", masse(nom), "1", modele=nom,
                notes=["Imprimer couché sur le grand côté : les couches restent dans le plan des efforts.", "Crêtes en V à 90°, hauteur 1,7, dessous (moyeu, TS-12) et dessus (éclisse, TS-16).",
                       "Les 2 trous du bas portent le berceau d'élévation, ceux du haut le palier." if sg > 0 else "Le bras gauche ne porte que le palier."])
    a = f.vue(Projection(p, "face"), 118, 185, (xe / 2, 100), ech=0.5)
    base, autre = ("gauche", "droite") if sg < 0 else ("droite", "gauche")
    a.v(-k, haut, 4.6, base)
    a.v(0, ze, 2, autre, ctrl=("Hauteur du pied sous l'éclisse",))
    a.v(0, F.ZP[1] - zb, 1, autre, ub=sg * (F.ECLISSE["demi"] + 0.2 - 20.1))
    a.h(0, xe, 3, "bas")
    a.h(xc, xe, 1, "haut", ctrl=("Épaisseur du tenon",))
    u33, uv, zv = sg * (33 - 20.1), sg * (F.X_VIS_BRAS - 20.1), F.Z_VIS_BRAS - zb
    a.axe(u33, 0, u33, ze, 4)
    a.croix((uv, zv), 5.6, 1.5)
    a.h(0, u33, 1, "bas", libre=True, va=0, vb=0, dehors="g" if sg > 0 else "d")
    a.h(0, uv, 2, "bas", libre=True, va=0, vb=zv)
    for _y, z in trous:
        a.axe(xc, z, xe, z, 3)
    a.note(uv - sg * 2, zv + 2, ["Ø5,6, à " + nombre(zv) + " de A :", "vis de la console de la boîte"], -sg * 6, 30, vers=-sg)
    a.ref(122 if sg > 0 else -112, 0, "A", 0, -1)
    a.geo(xe, 60, sg * 5, -10, [("perpendicularite", "0,3", "A")], "Face extérieure du bras")
    g = f.vue(Projection(p, "gauche" if sg > 0 else "droite"), 248, 185, (0, 100), ech=0.5, nom=("C", 260))
    a.fleche_vue("C", xc, 150, -sg, 0, 14)
    g.axe(0, 0, 0, haut, 5)
    s = -1 if sg > 0 else 1                                                  # la vue de gauche regarde +x : y y va vers la gauche
    for y, z in trous:
        g.croix((s * y, z), 5.6, 1.5)
    g.h(-20, 20, 1, "bas", ctrl=("Largeur du bras",))
    g.h(-10, 10, 1, "haut", va=trous[1][1], vb=trous[0][1], libre=True, ctrl=("Entraxe des vis du palier, en travers",))
    for i, (y, z) in enumerate(sorted(trous, key=lambda q: -q[1])):
        g.v(0, z, i + 1, "gauche", ua=-20, ub=s * y, ctrl=("Hauteur des vis " + ("du palier" if i < 2 else "du berceau"),) if i in (0, 2) else None)
    g.note(s * trous[1][0], trous[1][1] - 8.25 / 2 / math.cos(math.radians(30)) + 0.2, [f"{len(trous)} logements d'écrou M5", "8,25 sur plats, profondeur 6", f"{len(trous)} × Ø5,6 traversants"], 30 if s * trous[1][0] < 0 else 14, -14, vers=1)
    b = f.vue(Projection(p, "dessous"), 118, 265, (xe / 2, 0), ech=0.5, nom=("D", 277.5))
    a.fleche_vue("D", sg * 130, 0, 0, -1, 9)
    for y in (-11, 11):
        b.croix((u33, y), 5.6, 1.5)
    b.v(-11, 11, 1, autre, ua=u33, ub=u33, ctrl=("Entraxe des trous du pied",))
    b.note(uv, 12.5, ["fente de l'écrou M5, ouverte", "par-dessous, 8,2 × 5,4"], 40 if sg > 0 else -36, 2)
    f.vue(Projection(p, "iso" if sg < 0 else "iso_g"), 355, 180, ech=0.5)
    f.fermer()


def bras_droit(dos):
    _bras(dos, 1)


def bras_gauche(dos):
    _bras(dos, -1)


# ------------------------------------------------------------------------------------------------ transmission et axe d'élévation
def palier(dos):
    p = piece("Palier_Axe", -F.XD, 0, -F.ZT)
    f = Feuille(dos, "TS-20", "Palier de l'axe d'élévation", "1:1", "PETG, 100 %", masse("Palier_Axe"), "2", modele="Palier_Axe_x2",
                notes=[LOGEMENT, "Le même palier des deux côtés. Imprimer sur la face extérieure, logement du 608 vers le haut, 100 %.", "Écrou M3 dans le flanc, côté bras : seulement pour le palier de droite, qui porte le fin de course (TS-25)."])
    x0, x1, toit, j = -10.5, 15.1, F.H_PROF - F.ZT, F.Z_VIS_FDC
    v = f.vue(Projection(p, "droite"), 100, 190, (0, 0))
    v.croix((0, 0), 25)
    (y1, z1), (y2, z2) = F.VIS_PALIER
    for q in F.VIS_PALIER:
        v.croix(q, 5.6, 1.5)
    v.trace_coupe("A", u=0, sens=1, ext=(28, 9))
    v.trace_coupe("B", v=-33, sens=1, ext=(26, 19))
    v.h(y1, y2, 1, "bas", va=z1, vb=z2, ctrl=("Entraxe des vis, en travers",))
    v.h(-25.2, 25.2, 2, "bas")
    v.v(z1, z2, 1, "gauche", ua=y1, ub=y2, ctrl=("Entraxe des vis, en hauteur",))
    v.v(0, z1, 2, "gauche", ua=0, ub=y1)
    v.v(0, -F.Z_JUPE, 1, "droite", decal=-4)
    v.v(0, F.R_DOIGT + 5, 1, "droite", decal=7)
    v.dia((y2, z2), 5.6, 335, 30, pre="2 × ")
    v.dia((0, 0), 25.0, 25, 34, ctrl=("Lamage de la bague d'axe",))
    a = f.vue(Projection(p, "face", coupe=0), 230, 190, (0, 0), nom="A-A")
    a.axe(x0 - 10, 0, x1, 0)
    a.v(-F.D608 / 2, F.D608 / 2, 2, "gauche", pre="Ø", ctrl=("Logement du 608", None, None, EPROUVETTE), dec=2, geo=[("perpendicularite", "Ø0,2", "A")])
    a.h(x0, x0 + 6.1, 1, "bas", ctrl=("Profondeur du logement du 608",))
    a.h(x0, x1, 2, "bas")
    a.note(x0 + 6.1 + F.LEVRE / 2, -F.D_LEVRE / 2, [f"lèvre de {nombre(F.LEVRE)}, trou Ø{nombre(F.D_LEVRE)}"], 26, -19)
    a.ref(10.1, -40, "A", -1, 0, L=2)
    b = f.vue(Projection(p, "dessus", coupe=-33), 340, 215, (0, 0), nom="B-B")
    b.v(-20.15, 20.15, 1, "gauche", ctrl=("Largeur de la glissière",))
    b.v(-25.2, 25.2, 2, "gauche")
    f.vue(Projection(p, "iso"), 370, 120, ech=0.6)
    f.fermer()


def berceau(dos):
    p = piece("Berceau")
    f = Feuille(dos, "TS-19", "Berceau du moteur", "1:1", "PETG, 40 %", masse("Berceau"), "2", modele="Berceau_x2",
                notes=[LOGEMENT, "Le même berceau sert aux deux axes. Imprimer les deux creux vers le haut, sans support.", "La vis sans fin (TS-23) s'y pose avec ses deux 6800 : 0,4 mm de jeu en long, c'est voulu. La roue l'empêche d'en sortir."])
    a = f.vue(Projection(p, "face", coupe=0), 118, 226, (0, 9), nom=("A-A", 268))
    a.axe(-F.U1, 0, F.U1, 0, 5)
    lev = F.U0 + F.R6800["B"] + F.JEU_LONG
    for s in (-1, 1):
        a.v(-F.D6800 / 2, F.D6800 / 2, 1 if s > 0 else 2, "droite" if s > 0 else "gauche", ua=s * 32, ub=s * 32, pre="Ø", dec=2, libre=True,
            ctrl=("Logement du 6800 côté " + ("libre" if s > 0 else "moteur"), None, None, EPROUVETTE), geo=[("coaxialite", "Ø0,2", "A")] if s > 0 else None, ref="A" if s < 0 else None, dehors="g" if s > 0 else None)
    a.h(-lev, lev, 1, "bas", va=-9.5, vb=-9.5, ctrl=("Écart entre les deux lèvres",), libre=True)
    a.h(-F.U1, F.U1, 2, "bas")
    a.v(0, F.W_EXT - 5, 2, "droite", ub=20.15, ctrl=("De l'axe de la vis à la face d'appui",), libre=True)
    a.h(-20.15, 20.15, 1, "haut", va=20, vb=20, dec=2, ctrl=("Largeur de la glissière",), libre=True)
    a.geo(-14, F.W_EXT - 5, 4, -11, [("parallelisme", "0,2", "A")], "Face d'appui du berceau")
    h = f.vue(Projection(p, "dessus"), 118, 120, (0, 0))
    h.trace_coupe("A", v=0, sens=1, ext=(24, 27))
    (x1, y1), (x2, y2) = F.V_M5
    for x, y in F.V_M5:
        h.croix((x, y), 7.6, 2)
    h.h(x1, x2, 1, "haut", va=y1, vb=y2, libre=True, ctrl=("Entraxe des vis M5, en long",))
    h.v(y1, y2, 2, "droite", ua=x1, ub=x2, libre=True, ctrl=("Entraxe des vis M5, en travers",))
    h.v(F.V0, F.V1, 1, "gauche")
    h.note(x2 + 2.8, y2, ["2 lumières Ø5,6", "réglage ± 1 mm vers la roue"], 14, 24)
    g = f.vue(Projection(p, "gauche"), 268, 226, (0, 9), nom=("C", 268))
    a.fleche_vue("C", -F.U1, 20, -1, 0, 12)
    m, vis = G.MOT_28, [(-y, z) for y, z in F.oreilles()]
    g.axe(0, F.W_INT, 0, F.W_EXT, 4)
    for q in vis:
        g.croix(q, 3.5, 2)
    g.axe(*vis[0], *vis[1], 5)
    g.v(vis[1][1], vis[0][1], 1, "droite", ua=vis[1][0], ub=vis[0][0], libre=True)
    g.h(vis[0][0], vis[1][0], 1, "bas", va=vis[0][1], vb=vis[1][1], libre=True)
    g.dia(vis[0], 3.5, 140, 26, pre="2 × ", plus=["vis du moteur, à 45°", f"entraxe {nombre(m['entraxe'])}"], vers=-1, ctrl=("Entraxe des vis du moteur", None, nombre(m["entraxe"])))
    g.note(8 * math.cos(math.radians(200)), 8 * math.sin(math.radians(200)), ["ouverture Ø16"], -24, -14)
    f.vue(Projection(p, ((-0.9, 1.0, 0.7), (-1.0, -0.9, 0))), 345, 140, ech=0.8)
    f.fermer()


def ferrure_secteur(dos):
    p = [s.translate(cq.Vector(-F.HW, 0, 0)) for s in sans_dents(F.p_ferrure_secteur)]
    y0, z0, E = -F.AX[0], -F.AX[1], F.E_BASE + F.E_SECT
    f = Feuille(dos, "TS-21", "Ferrure droite et secteur d'élévation", "1:1", "PETG, 100 %", masse("Ferrure_Secteur"), "1", modele="Ferrure_Secteur",
                notes=["Denture représentée selon l'ISO 2203, mêmes dents que la couronne (TS-14). La ferrure est le gabarit de perçage du cadre.",
                       "Imprimer dents dans le plan du plateau, 100 %. La tête de la vis M8 est prise entre la ferrure et le cadre."])
    v = f.vue(Projection(p, "droite"), 128, 190, (0, 0))
    v.croix((0, 0), 40)
    v.arc_axe((0, 0), F.RP, F.PHI_DENTS[0] - 4, F.PHI_DENTS[1] + 4)
    trous = [(y0 + y, z0 + z) for y, z in F.VIS_FERR[1]]
    for q in trous:
        v.croix(q, 6.3, 1)
    v.trace_coupe("A", u=0, sens=-1, ext=(9, 29))
    v.note(F.RT * math.cos(math.radians(-45)), F.RT * math.sin(math.radians(-45)), ["R" + nombre(F.RT, 1)], 9, -9, ctrl=("Rayon de tête du secteur",))
    v.h(trous[0][0], trous[1][0], 1, "haut", va=trous[0][1], vb=trous[1][1], ctrl=("Entraxe des vis du cadre",))
    v.h(0, trous[1][0], 2, "haut", va=0, vb=trous[1][1], dehors="d")
    v.v(0, trous[0][1], 2, "gauche", ua=0, ub=trous[0][0], ctrl=("De l'axe aux vis du cadre",))
    v.v(trous[0][1], trous[2][1], 2, "gauche", ua=trous[0][0], ub=trous[2][0], ctrl=("Troisième vis, sous les deux autres et au milieu",))
    v.dia(trous[0], 6.3, 218, 48, pre="3 × ", plus=["trous Ø3,5 pour vis M3"])
    v.dia((F.FICELLE[0] * math.cos(math.radians(F.FICELLE[1])), F.FICELLE[0] * math.sin(math.radians(F.FICELLE[1]))), 3.2, 60, 20, plus=["ficelle du banc"], vers=1)
    v.note(-28, -8, ["ergots de butée", "à −4,5° et 94,5° d'élévation"], -14, 26, vers=-1)
    a = f.vue(Projection(p, "arriere", coupe=0), 238, 190, (-E / 2, 0), nom=("A-A", 236))
    a.axe(-E, 0, 0, 0, 5)
    a.v(-4.15, 4.15, 1, "droite", ua=-9, ub=-9, pre="Ø", ctrl=("Trou de la vis M8",), geo=[("perpendicularite", "Ø0,2", "A")], dehors="d", libre=True)
    a.h(0, -E, 2, "haut")
    a.h(-E, -F.E_BASE, 1, "haut", libre=True, ctrl=("Largeur de la denture",))
    a.ref(0, -18, "A", 1, 0)
    f.tableau(326, 262, DENTURE(f"{nombre(F.PHI_DENTS[1] - F.PHI_DENTS[0], 1)}° sur 360"), (44, 38), titre="Denture")
    f.vue(Projection(p, "iso"), 345, 150, ech=0.8)
    f.fermer()


def ferrure_gauche(dos):
    p = piece("Ferrure_Gauche", dx=F.HW)
    y0, z0, E = -F.AX[0], -F.AX[1], F.E_GAUCHE
    f = Feuille(dos, "TS-22", "Ferrure gauche", "1:1", "PETG, 100 %", masse("Ferrure_Gauche"), "1", modele="Ferrure_Gauche",
                notes=["La ferrure est le gabarit de perçage du cadre. La tête de la vis M8 est prise entre la ferrure et le cadre."])
    v = f.vue(Projection(p, "gauche"), 115, 200, (0, 0))
    v.croix((0, 0), 34)
    trous = [(-(y0 + y), z0 + z) for y, z in reversed(F.VIS_FERR[-1])]
    for q in trous:
        v.croix(q, 6.3, 1)
    v.trace_coupe("A", u=0, sens=1, ext=(20, 24))
    v.h(trous[0][0], trous[1][0], 1, "haut", va=trous[0][1], vb=trous[1][1], ctrl=("Entraxe des vis du cadre",))
    v.h(trous[0][0], 0, 1, "bas", va=trous[0][1], vb=0)
    v.v(0, trous[1][1], 1, "droite", ua=0, ub=trous[1][0], ctrl=("De l'axe aux vis du cadre",))
    v.v(z0 - 14.5, z0 + 14.5, 1, "gauche", libre=True)
    v.h(-(y0 + 22), -(y0 - 22), 2, "bas", libre=True, decal=-9)
    v.dia(trous[1], 6.3, 78, 44, pre="2 × ", plus=["trous Ø3,5 pour vis M3"])
    v.rayon((0, 0), 17, 140, 12)
    a = f.vue(Projection(p, "face", coupe=0), 215, 200, (-E / 2, 0), nom=("A-A", 243))
    a.axe(-E, 0, 0, 0, 5)
    a.v(-4.15, 4.15, 1, "gauche", ua=-9, ub=-9, pre="Ø", ctrl=("Trou de la vis M8",), geo=[("perpendicularite", "Ø0,2", "A")], libre=True)
    a.h(-E, 0, 1, "bas")
    a.h(-5.6, 0, 1, "haut", va=8, vb=14, libre=True, dehors="d", ctrl=("Profondeur de la tête M8",))
    a.ref(0, -12, "A", 1, 0)
    b = f.vue(Projection(p, "droite"), 300, 200, (0, 0), nom=("C", 240))
    a.fleche_vue("C", 0, 12, 1, 0, 12)
    b.croix((0, 0), 34)
    b.note(5.7, 3.4, ["hexagone 13,3 sur plats", "profondeur 5,6, tête de la vis M8"], 26, 16, ctrl=("Hexagone de la tête M8, sur plats", None, "13,3"))
    f.vue(Projection(p, "iso_g"), 330, 130, ech=1)
    f.fermer()


def vis_sans_fin(dos):
    lisse, vraie = [s for x in F.p_vis_sans_fin(lisse=True).vals() for s in x.Solids()], piece("Vis_Sans_Fin")        # filet remplacé par son cylindre de tête
    xa, xb, u0 = F.U1 - G.MOT_28["boss_h"] - 0.5, F.U0 + F.R6800["B"] - 0.3, F.U0
    f = Feuille(dos, "TS-23", "Vis sans fin", "2:1", "PETG, 100 %", masse("Vis_Sans_Fin"), "2", modele="Vis_Sans_Fin_x2",
                notes=["Filet dessiné par son cylindre de tête ; vraie forme dans le détail et dans le modèle 3D. UN SEUL filet, à droite.", "Imprimer debout, côté moteur en bas : couches de 0,12 mm, 100 %, bordure de 5 mm, sans support.",
                       "Une tige en métal de 4 mm, longue de 55 à 64, glisse dans le trou Ø4,2. La molette (TS-31) se visse au bout et l'enferme.", "Graisse PTFE au montage."])
    a = f.vue(Projection(lisse, "face", coupe=0), 150, 228, (0, 0), ech=2, nom=("A-A", 268))
    x0, x1, rb = F.BOUT["x0"], F.BOUT["x1"], F.BOUT["d"] / 2
    a.axe(-xa, 0, x1, 0, 6)
    for s in (-1, 1):                                                   # fond du filet du bout, en trait fin (ISO 6410)
        f.trait([a.S(x0, s * (rb - F.BOUT["creux"])), a.S(x1, s * (rb - F.BOUT["creux"]))])
    a.h(-u0, u0, 2, "bas", va=-5.5, vb=-5.5, ctrl=("Écart entre les deux épaulements",))
    a.h(-F.FILET, F.FILET, 1, "bas", va=-F.RC_V, vb=-F.RC_V, libre=True)
    a.h(-xa, x1, 3, "bas")
    a.v(-F.D_EPAUL / 2, F.D_EPAUL / 2, 2, "droite", ua=26, ub=26, libre=True, pre="Ø")
    a.v(-F.D_PORTEE / 2, F.D_PORTEE / 2, 3, "droite", ua=xb - 1, ub=xb - 1, libre=True, pre="Ø", dec=2, ctrl=("Portées des 6800", None, None, EPROUVETTE))
    a.v(-rb, rb, 1, "droite", ua=x1 - 1.5, ub=x1 - 1.5, libre=True, pre="Ø", ctrl=("Diamètre du filet du bout",))
    a.note(0, F.RC_V, [f"Ø{nombre(2 * F.RC_V)}, pas de 3, à droite"], 8, 20, ctrl=("Diamètre de tête du filet", None, f"Ø{nombre(2 * F.RC_V)}"))
    a.note(12, -F.COEUR["trou"] / 2, [f"Ø{nombre(F.COEUR['trou'])}, profondeur {nombre(x1 - F.COEUR['fond'])}", "tige en métal de 4 mm"], 62, 46, ctrl=("Trou de la tige", "tige de 4 mm", f"Ø{nombre(F.COEUR['trou'])}", "la tige y glisse"))
    a.note((x0 + x1) / 2, -rb, [f"filet à droite, pas de {nombre(F.BOUT['pas'])}", "flancs à 45° ; reçoit la molette"], 30, -24)
    a.trace_coupe("B", u=-32, sens=-1, ext=(26, 12))
    b = f.vue(Projection([s.intersect(G.box_span(-60, -32, -20, 20, -20, 20).val()) for s in lisse], "droite"), 300, 228, (0, 0), ech=2, nom=("B-B", 247))
    b.croix((0, 0), F.D_PORTEE, 4)
    plat = (G.MOT_28["meplat"] + F.JEU_ARBRE) / 2
    b.note(1.5, plat, ["2 méplats écartés de 3,4", "arbre du moteur, 0,4 de jeu"], 22, 10, ctrl=("Écart des méplats de l'arbre", None, "3,4"))
    q = Projection([s.intersect(G.box_span(-5.2, 5.2, -9, 9, 2.6, 9).val()) for s in vraie], "face", coupe=0, section=True)
    d = f.vue(q, 110, 118, (0, 4.2), ech=9, nom=("Filet, coupe par l'axe (9:1)", 150))
    e = F.PAS / 4 - math.tan(F.ALPHA) * (F.RC_V - F.RP_V)                              # demi-largeur du sommet du filet
    d.h(-e, F.PAS - e, 1, "haut", va=F.RC_V, vb=F.RC_V, ctrl=("Pas du filet, mesuré sur 10 filets", None, "3"))
    f.tableau(215, 150, [["Nombre de filets", "1, à droite"], ["Pas", "3 mm"], ["Diamètre primitif", f"{nombre(2 * F.RP_V)} mm"], ["Diamètre au fond du filet", f"{nombre(2 * F.RF_V)} mm"], ["Pente du filet", f"{nombre(math.degrees(F.GAMMA), 1)}°"],
                         ["Angle de flanc", f"{nombre(math.degrees(F.ALPHA))}°"], ["Roues menées", "132 dents, TS-14 et TS-21"]], (44, 46), titre="Filet")
    f.vue(Projection(lisse, "iso"), 362, 165, ech=1.1)
    f.fermer()


def molette(dos):
    q, x0, b_ = F.MOLETTE, F.U0 + F.R6800["B"], F.BOUT
    p, L, fond = piece("Molette_Vis", dx=-x0), q["bout"] - x0, b_["x1"] + 0.5 - x0
    lisse, d = [s.translate(cq.Vector(-x0, 0, 0)) for x in F.p_molette(lisse=True).vals() for s in x.Solids()], b_["d"] + b_["jeu"]
    f = Feuille(dos, "TS-31", "Molette de la vis sans fin", "2:1", "PETG, 100 %", masse("Molette_Vis"), "2", modele="Molette_Vis_x2",
                notes=["Se visse à la main au bout de la vis sans fin (TS-23), contre la bague intérieure du 6800. Elle enferme la tige en métal de 4 mm.",
                       "Sa gorge reçoit la ficelle des essais. Le trou à deux méplats épouse l'arbre du moteur, pour l'essayer seul.", "Imprimer sur la face extérieure, 100 %, sans support."])
    a = f.vue(Projection(p, "face", coupe=0), 105, 205, (L / 2, 0), ech=2, nom=("A-A", 246))
    a.axe(0, 0, L, 0, 6)
    a.h(0, L, 2, "bas")
    a.h(0, fond, 1, "bas", va=-d / 2, vb=-2, libre=True)
    a.v(-q["d"] / 2, q["d"] / 2, 1, "droite", ua=7, ub=7, libre=True, pre="Ø", ctrl=("Fond de la gorge",))
    a.v(-F.D_EPAUL / 2, F.D_EPAUL / 2, 1, "gauche", ua=0.2, ub=0.2, libre=True, pre="Ø")
    a.v(-q["moyeu"] / 2, q["moyeu"] / 2, 2, "gauche", ua=1.5, ub=1.5, libre=True, pre="Ø")
    a.note(fond / 2, d / 2, [f"filet intérieur Ø{nombre(d)}, à droite,", f"pas de {nombre(b_['pas'])}, flancs à 45°"], 34, 40, ctrl=("Filet intérieur", "vis sans fin", f"Ø{nombre(d)}", "se visse à la main"))
    b = f.vue(Projection(lisse, "droite"), 215, 205, (0, 0), ech=2, nom=None)
    b.croix((0, 0), 23, 4)
    b.trace_coupe("A", v=0, sens=1, ext=(9, 9))
    b.note(8.1, 8.1, ["12 crans pour les doigts"], 18, 14)
    b.note(1.2, -1.6, ["2 méplats écartés de 3,2", "arbre du moteur seul"], 40, -30, ctrl=("Écart des méplats de la molette", None, "3,2"))
    c = f.vue(Projection(lisse, "gauche"), 215, 118, (0, 0), ech=2, nom=("C", 146))
    a.fleche_vue("C", F.U1 + 0.8 - x0, 9.6, -1, 0, 12)
    c.croix((0, 0), 23, 4)
    f.vue(Projection(lisse, "iso"), 345, 205, ech=2.2)
    f.fermer()


def bague_axe(dos):
    p, L = piece("Bague_Axe"), F.LEVRE + F.GARDE_LEVRE + 3.0
    f = Feuille(dos, "TS-32", "Bague de l'axe d'élévation", "2:1", "PETG, 100 %", masse("Bague_Axe"), "2", modele="Bague_Axe_x2",
                notes=["Son fût traverse la lèvre du palier (TS-20) et touche la bague intérieure du 608 ; l'écrou M8 serre sa collerette.", "Seule la bague intérieure du 608 est serrée : le panneau tourne librement.", "Imprimer sur la collerette, 100 %."])
    a = f.vue(Projection(p, "face", coupe=0), 120, 205, (L / 2, 0), ech=2, nom=("A-A", 246))
    a.axe(0, 0, L, 0, 6)
    a.h(0, F.LEVRE + F.GARDE_LEVRE, 1, "bas", ctrl=("Longueur du fût",))
    a.h(0, L, 2, "bas")
    a.v(-6, 6, 1, "gauche", ua=1, ub=1, libre=True, pre="Ø", ctrl=("Diamètre du fût",))
    a.v(-11.5, 11.5, 1, "droite", pre="Ø", libre=True)
    b = f.vue(Projection(p, "droite"), 225, 205, (0, 0), ech=2)
    b.croix((0, 0), 23, 4)
    b.trace_coupe("A", v=0, sens=1, ext=(9, 9))
    b.dia((0, 0), 8.3, 50, 34, plus=["passage de la vis M8"])
    f.vue(Projection(p, "iso_g"), 340, 190, ech=2.5)
    f.fermer()


def cadre(dos):
    zb, L, H, T = G.P["pan_back"], G.P["pan_L"], G.P["pan_H"], G.P["pan_T"]
    p = piece("Cadre_Panneau", dz=-zb)
    f = Feuille(dos, "TS-24", "Perçage du cadre du panneau", "1:2", "Aluminium (panneau SOL10P)", "1,16 kg, panneau complet", "1", modele="Velleman SOL10P, fourni", type_doc="Plan de perçage", tolerances=False,
                notes=["Cotes en mm. Sans indication : ± 0,5 mm.", "Panneau fourni par l'université : demander l'accord de l'enseignant avant de percer.",
                       "Se servir des ferrures comme gabarit. Percer depuis l'extérieur, foret bloqué à 5 mm : les cellules sont juste derrière.", "Les écrous M3 se posent dans le cadre, par le dos ouvert du panneau."])
    f.tol_gen = "± 0,5"
    v = f.vue(Projection(p, "face"), 134, 236, (0, 15), ech=0.5)
    zc = T / 2
    for x, z in F.VIS_FERR[1]:
        v.croix((x, zc + z), 3.4, 1.5)
    v.axe(0, 0, 0, T, 5)
    zt, zu = zc + F.VIS_FERR[1][0][1], zc + F.VIS_FERR[1][2][1]
    v.h(-15, 15, 1, "haut", va=zt, vb=zt, ctrl=("Entraxe des trous de ferrure",))
    v.h(-L / 2, L / 2, 2, "haut")
    v.v(0, zt, 1, "droite", ub=15, ctrl=("Trous de ferrure, depuis le dos du cadre",), dehors="g")
    v.v(0, T, 2, "droite")
    v.v(0, zu, 1, "gauche", ub=0, ctrl=("Troisième trou, au milieu, depuis le dos du cadre",), dehors="g")
    v.dia((15, zt), 3.4, 30, 26, pre="3 × ", plus=["du côté du secteur ; en face, 2 (sans celui du milieu)"])
    b = f.vue(Projection(p, "dessous"), 134, 130, (0, 0), ech=0.5, nom=None)
    b.croix((0, 0), 1, 3)
    b.axe(-L / 2, 0, L / 2, 0, 5)
    b.axe(0, -H / 2, 0, H / 2, 5)
    b.v(-H / 2, H / 2, 1, "gauche")
    b.note(0, -H / 2, ["ferrure droite, avec le secteur"], 20, -10)
    b.note(0, H / 2, ["ferrure gauche"], -26, 8, vers=-1)
    b.note(-L / 2 + 12, 0, ["équerre du capteur solaire"], 14, -14)
    g = f.vue(Projection(p, "gauche"), 335, 236, (0, 15), ech=0.5, nom=("C", 262))
    v.fleche_vue("C", -L / 2, 22, -1, 0, 12)
    zv = G.CAPTEUR["z_vis"] - zb
    g.croix((0, zv), 3.4, 1.5)
    g.v(0, zv, 1, "gauche", ub=0, ctrl=("Trou de l'équerre, depuis le dos du cadre",))
    g.dia((0, zv), 3.4, 35, 26, plus=["au milieu du petit côté haut"])
    f.vue(Projection(p, "iso_b"), 335, 150, ech=0.25)
    f.fermer()


def support(dos):
    p = piece("Support_Fin_Course", dx=-(F.XD - 10), dy=25.25, dz=-F.ZT)
    f = Feuille(dos, "TS-25", "Support du fin de course", "1:1", "PETG, 40 %", masse("Support_Fin_Course"), "1", modele="Support_Fin_Course",
                notes=["Une vis M3 dans la lumière le tient contre le flanc du palier droit (TS-20) et règle le micro-rupteur : il doit basculer quand le panneau descend à −2°.",
                       "Le micro-rupteur s'enfile sur les deux pions ; écraser leur bout au fer à souder.", "Imprimer à plat, pions vers le haut."])
    q = Projection(p, "gauche")
    b = q.boite
    v = f.vue(q, 125, 190, ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2))
    v.h(b[0], b[2], 1, "haut")
    v.v(b[1], b[3], 1, "gauche")
    pl, s = F.plan_fdc(), F.signe_fdc()
    c = [pl.toWorldCoords((x, s * (0.9 + F.SW[2] - 2.9))) for x in (-4.75, 4.75)]
    for k in c:
        v.croix((-(k.y + 25.25), k.z - F.ZT), 2.2, 1.5)
    v.note(-(c[0].y + 25.25) + 1.0, c[0].z - F.ZT - 0.4, ["2 pions Ø2,2, longueur 7,9", "entraxe 9,5 : micro-rupteur SPS75GCC ou KW12-3"], 26, -30, ctrl=("Entraxe des pions du micro-rupteur", None, "9,5"))
    g = f.vue(Projection(p, "face"), 285, 190, (1, (b[1] + b[3]) / 2), nom=("C", 250))
    v.fleche_vue("C", b[2], F.Z_VIS_FDC, 1, 0, 12)
    g.axe(5, F.Z_VIS_FDC - 3.25, 5, F.Z_VIS_FDC + 3.25, 3)
    g.h(0, 10, 1, "bas", libre=True, va=F.Z_VIS_FDC - 12, vb=F.Z_VIS_FDC - 12, ctrl=("Épaisseur du support",))
    g.note(5 + 1.75, F.Z_VIS_FDC, ["lumière 3,5 × 6,5 pour vis M3", "réglage ± 1,5 mm"], 24, 10)
    f.vue(Projection(p, "iso_g"), 365, 122, ech=0.8)
    f.fermer()


def capteur_boitier(dos):
    k = G.CAPTEUR
    p = piece("Capteur_Solaire_Boitier", dz=k["corps"])
    f = Feuille(dos, "TS-26", "Capteur solaire, boîtier", "2:1", "PETG noir, 100 %", masse("Capteur_Solaire_Boitier"), "1", modele="Capteur_Solaire_Boitier",
                notes=["PETG noir et plein : il doit être opaque. Prévu pour quatre photodiodes BPW34.", "Imprimer croix en haut."])
    x0, y0 = [q for q in G.xy_photodiodes() if q[0] > 0 and q[1] > 0][0]
    a = f.vue(Projection(p, "face", coupe=-y0), 105, 220, (0, 14.5), ech=2, nom=("A-A", 268))
    h0, h1 = k["corps"], k["corps"] + k["plancher"]
    a.v(0, h1 + k["h"], 2, "gauche")
    a.v(h1, h1 + k["h"], 1, "droite", ua=k["mur"] / 2, ctrl=("Hauteur de la croix",))
    a.v(h0, h1, 1, "gauche", ua=-x0 - 2.85, ub=-x0 - 1.1, dehors="g", ctrl=("Plancher au-dessus des photodiodes",))
    a.h(-k["mur"] / 2, k["mur"] / 2, 1, "haut", ctrl=("Épaisseur des murs",))
    a.note(15.2, 2.6, ["2 rainures 1,7 × 1,6, à 45° au-dessus", "glissent dans les rails de l'équerre"], 26, -13)
    h = f.vue(Projection(p, "dessus"), 105, 125, (0, 0), ech=2)
    h.trace_coupe("A", v=y0, sens=1, ext=(9, 22))
    h.h(-16, 16, 1, "bas")
    h.v(-16, 16, 2, "gauche")
    h.note(x0 + 1.1, -y0 + 1.1, ["4 fenêtres 2,2 × 2,2", "contre les murs de la croix"], 34, -10, ctrl=("Fenêtres des photodiodes", None, "2,2 × 2,2"))
    c = f.vue(Projection(p, "dessous"), 270, 222, (0, 0), ech=2, nom=("C", 260))
    a.fleche_vue("C", 10, 0, 0, -1, 12)
    c.note(x0 + 2.85, -y0, ["4 logements 5,7 × 4,6", "photodiode BPW34"], 30, 14, ctrl=("Logement des photodiodes", None, "5,7 × 4,6"))
    c.croix((0, 0), 32, 3)
    f.vue(Projection(p, "iso"), 350, 145, ech=1.2)
    f.fermer()


def capteur_support(dos):
    k = G.CAPTEUR
    dz, dx = k["corps"], G.X_CAPTEUR - G.P["pan_L"] / 2
    p = piece("Capteur_Solaire_Support", dx=dx, dz=dz)
    f = Feuille(dos, "TS-27", "Capteur solaire, équerre", "2:1", "PETG, 40 %", masse("Capteur_Solaire_Support"), "1", modele="Capteur_Solaire_Support",
                notes=["Une seule vis M3 × 12, écrou dans le cadre : le rebord, sous le cadre, l'empêche de tourner.", "Le boîtier (TS-26) glisse dans les deux rails jusqu'à la butée. Imprimer debout, butée en bas."])
    q = Projection(p, "face", coupe=-12)
    b = q.boite
    a = f.vue(q, 110, 215, ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), ech=2, nom=("A-A", 262))
    a.h(b[0], b[2], 1, "bas")
    a.v(b[1], b[3], 1, "droite")
    a.h(-7, 0, 1, "haut", libre=True, va=b[1] + 2, vb=b[1] + 2, y=a.S(0, b[1])[1] + 9, ctrl=("Rebord sous le cadre",))
    a.note(dx + 14.8, 2.8, ["2 rails, jeu 0,15"], 22, 26)
    g = f.vue(Projection(p, "gauche"), 262, 215, (1, (b[1] + b[3]) / 2), ech=2, nom=("C", 252))
    a.fleche_vue("C", b[0], -12, -1, 0, 9)
    zv = k["z_vis"] - k["z"] + dz
    g.croix((0, zv), 3.5, 1)
    g.h(-16, 18, 1, "bas")
    g.v(zv, 0, 1, "droite", ua=0, libre=True, ub=-10, ctrl=("De la vis au dessous du boîtier",))
    g.note(1.75, zv, ["Ø3,5, en goutte"], 34, -10)
    h = f.vue(Projection(p, "dessus"), 110, 118, ((b[0] + b[2]) / 2, -1), ech=2)
    h.trace_coupe("A", v=-12, sens=1, ext=(14, 9))
    h.note(dx + 8, 4, ["passage des fils, large de 16"], 50, 12)
    f.vue(Projection(p, "iso_g"), 345, 145, ech=1.4)
    f.fermer()


def support_plaque(dos):
    B = F.BO
    (x0, x1, _y0, y1, z0, z1), fond = B.PLAQUE, B.REGULATEUR[2] - 0.6
    p = piece("Support_Plaque", dx=-(x0 + x1) / 2, dy=-fond, dz=-(z0 - 2.0))
    f = Feuille(dos, "TS-33", "Support de la plaque électronique", "1:1", "PETG, 40 %", masse("Support_Plaque"), "1", modele="Support_Plaque",
                notes=["Collé sur la face du régulateur (adhésif double face d'extérieur). La plaque glisse par le haut dans les deux rainures, jusqu'à la butée.", "Laisser libres, sans composant ni soudure, les deux rangées de trous du bord de la plaque.",
                       "Imprimer à plat, sans support."])
    a = f.vue(Projection(p, "face"), 110, 190, (0, 47))
    b = a.p.boite
    a.h(b[0], b[2], 1, "bas")
    a.trace_coupe("A", v=40, sens=-1, ext=(20, 12))
    l = (x1 - x0) / 2
    c = f.vue(Projection([s.intersect(G.box_span(-60, 60, -60, 60, 30, 40).val()) for s in p], "dessus"), 110, 88, (0, -8), nom=("A-A", 106))
    c.h(-l - 0.25, l + 0.25, 1, "bas", libre=True, va=-11, vb=-11, dec=2, ctrl=("Largeur entre les fonds des rainures",))
    c.note(-l + 1.0, y1 - B.E_PLAQUE / 2 - fond, [f"rainures de {nombre(B.E_PLAQUE + 0.5)}, pour une plaque de {nombre(B.E_PLAQUE)}"], 52, 26, ctrl=("Largeur des rainures", None, nombre(B.E_PLAQUE + 0.5)))
    g = f.vue(Projection(p, "gauche"), 215, 190, (8, 47), nom=("C", 246))
    a.fleche_vue("C", b[0], 70, -1, 0, 12)
    g.h(g.p.boite[0], g.p.boite[2], 1, "bas")
    g.v(b[1], b[3], 1, "droite")
    f.vue(Projection(p, ((0.8, -1.2, 0.8), (1.2, 0.8, 0))), 335, 180, ech=0.9)
    f.fermer()


def support_essai(dos):
    """Le support du banc d'essai : le haut du bras droit, sur une semelle."""
    x0, zb = F.XD - 10.0, F.Z_BANC
    p, H = [s.translate(cq.Vector(-x0, 0, -zb)) for x in F.support_essai().vals() for s in x.Solids()], F.H_PROF - zb
    trous = [(y, F.ZT + z - zb) for y, z in F.VIS_PALIER] + [(x, F.ZT - F.C + v - zb) for x, v in F.V_M5]
    f = Feuille(dos, "TS-34", "Support du banc d'essai", "1:1", "PETG, 15 %", "41 g (15 %)", "1", modele="Support_Essai",
                notes=["Ne fait pas partie du tracker : il sert à essayer un moteur, sa vis sans fin et le secteur, avant d'imprimer le reste (README du cas terrestre, § 4 bis).",
                       "Mêmes trous que le haut du bras droit (TS-17). Se serre au bord d'une table, le secteur au-dessus du vide.", "Imprimer couché, 3 périmètres, 15 %."])
    a = f.vue(Projection(p, "face"), 110, 200, (37, H / 2))
    a.h(0, 20, 1, "haut", ctrl=("Épaisseur du tenon",))
    a.h(0, 75, 2, "bas")
    a.v(0, H, 2, "gauche")
    a.v(0, 7, 1, "droite")
    for _y, z in trous:
        a.axe(0, z, 20, z, 3)
    g = f.vue(Projection(p, "gauche"), 225, 200, (0, H / 2), nom=("C", 260))
    a.fleche_vue("C", 0, 60, -1, 0, 9)
    for y, z in trous:
        g.croix((-y, z), 5.6, 1.5)
    g.h(-20, 20, 1, "bas")
    for i, (y, z) in enumerate(sorted(trous, key=lambda q: -q[1])):
        g.v(0, z, i + 1, "gauche", ua=-20, ub=-y)
    g.note(-trous[0][0] + 4.1, trous[0][1], ["4 logements d'écrou M5", "8,25 sur plats, profondeur 6", "4 × Ø5,6 traversants"], 22, 8)
    h = f.vue(Projection(p, "dessus"), 110, 105, (37, 0))
    h.croix((42, 0), 5, 2)
    h.croix((65, 0), 5, 2)
    h.dia((65, 0), 5.0, 40, 24, pre="2 × ", plus=["vis à bois, à défaut de serre-joint"])
    f.vue(Projection(p, "iso"), 345, 180, ech=0.8)
    f.fermer()


# ------------------------------------------------------------------------------------------------ ensembles et nomenclature
VISSERIE = ("Vis_CHC", "Vis_H", "Vis_M", "Ecrou_", "Insert_", "Rondelle_", "Tige_")
ENTIERES = VISSERIE + ("Vis_Sans_Fin", "Molette_Vis", "Moteur_", "Arbre_28BYJ", "Photodiode", "Micro_Rupteur")


def ensemble(el, az=0.0, visserie=True):
    """[(nom, solides)] de la tête à cette position, avec des roues sans dents et des vis sans fin lisses (représentation normalisée)."""
    garde = dict(G.PARTS)
    simple = dict(Couronne_Azimut=sans_dents(F.p_couronne), Ferrure_Secteur=sans_dents(F.p_ferrure_secteur),
                  Vis_Sans_Fin=[s for x in F.p_vis_sans_fin(lisse=True).vals() for s in x.Solids()], Molette_Vis=[s for x in F.p_molette(lisse=True).vals() for s in x.Solids()])
    for n, s in simple.items():
        G.PARTS[n] = (cq.Workplane().add(cq.Compound.makeCompound(s)), *garde[n][1:])
    try:
        plat = G.flatten(F.assembler(el, az, visserie=visserie))
    finally:
        G.PARTS.clear()
        G.PARTS.update(garde)
    return [(n.split("/")[-1], [x for x in s.Solids()]) for n, s in plat]


def separer(E, coupees=()):
    """Pièces coupées et pièces laissées entières ; coupees : exceptions (une vis sans fin coupée en travers, par exemple)."""
    a, b = [], []
    for n, s in E:
        (b if n.startswith(ENTIERES) and not n.startswith(tuple(coupees) or "?") else a).extend(s)
    return a, b


def garder(E, *noms):
    return [(n, x) for n, x in E if n.startswith(noms)]


def restreindre(E, x=(-1e3, 1e3), y=(-1e3, 1e3), z=(-1e3, 1e3)):
    """Morceau de l'ensemble dans une boîte : pour montrer une zone à grande échelle."""
    b = G.box_span(*x, *y, *z).val()
    r = []
    for n, S in E:
        q = [k for s in S for k in s.intersect(b).Solids()]
        if q:
            r.append((n, q))
    return r


def effacer_bord(p, u=None, v=None, tol=0.02):
    """Enlève de la vue les traits créés par restreindre() : le bord de la zone n'est pas une arête."""
    def dehors(c):
        k, lim = (0, u) if u is not None else (1, v)
        return any(np.abs(c[0][:, k] - q).max() < tol for q in lim)
    p.vis = [c for c in p.vis if not dehors(c)]


def rupture(v, u0, u1, h):
    """Trait de rupture en zigzag (ISO 128) à l'ordonnée h, de u0 à u1."""
    m = (u0 + u1) / 2
    v.f.trait([v.S(u0 - 3, h), v.S(m - 2, h), v.S(m - 0.8, h + 3), v.S(m + 0.8, h - 3), v.S(m + 2, h), v.S(u1 + 3, h)], 0.18)


BASCULE = ("Cadre", "Lamine", "Cellules", "Boite_Jonction", "Capteur_Solaire", "Photodiode", "Ferrure", "Vis_CHC_M3x12_1", "Vis_CHC_M3x12_-1", "Vis_CHC_M3x12_capteur", "Ecrou_M3_ferrure", "Ecrou_M3_capteur",
           "Vis_H_M8x40", "Vis_H_M8x30", "Bague_Axe", "Ecrou_M8_D", "Ecrou_M8_G")
CONTENU, TRAVERSE = ("Batterie_12V", "Regulateur_Charge", "Plaque_Electronique", "Support_Plaque", "Wattmetres"), ("Presse_Etoupe", "Interrupteur", "Aerateur", "Antenne_LoRa")
VIS_BOITE = ("Vis_M5x25_console", "Ecrou_M5_console", "Joint_EPDM", "Vis_M5x25_boite", "Ecrou_M5_boite")
BOITE = ("Boite_Corps", "Boite_Couvercle", "Console_Boite") + CONTENU + TRAVERSE + VIS_BOITE


def vues_exterieures(dos):
    E = [q for q in ensemble(40.0) if not q[0].startswith("Cellules")]
    tout = [x for _n, S in E for x in S]
    ech, zb = 0.2, F.Z_COLL
    fixe = [x.BoundingBox() for n, S in E if not n.startswith(BASCULE) for x in S]             # la structure, sans ce qui bascule avec le panneau
    y0, y1, zh = min(b.ymin for b in fixe), max(b.ymax for b in fixe), max(b.zmax for b in fixe)
    f = Feuille(dos, "TS-01", "Tête du tracker, vues extérieures", "1:5", "voir nomenclature", "5,9 kg, tout compris", "1", type_doc="Plan d'ensemble", modele="Tete_Rotative_Fourche", tolerances=False,
                notes=["Panneau dessiné à 40° d'élévation, azimut 0°. Repères : voir TS-02 à TS-08.", "Cotes d'encombrement : la structure, sans le panneau ni ce qui bascule avec lui. Limite du cahier des charges : 350 mm sur chaque dimension.",
                       "La boîte de l'électronique est comptée dans cet encombrement (TS-08) ; le trépied, sous la tête, ne l'est pas."])
    D = ((0, 1, 0), (-1, 0, 0))
    v = f.vue(Projection(tout, D), 82, 205, (0, 230), ech=ech)
    v.axe(0, zb, 0, 480, 4)
    v.axe(-181, F.ZT, 170, F.ZT, 5)
    b = v.p.boite
    v.v(zb, zh, 2, "gauche", ctrl=("Hauteur de la structure", "réglet", None, "≤ 350"), dec=0, libre=True, ub=-150)
    v.v(zb, F.ZT, 1, "gauche", dec=0, libre=True, ub=-150)
    v.h(b[0], b[2], 1, "bas", ctrl=("Largeur de la structure", "réglet", None, "≤ 350"), dec=0)
    g = f.vue(Projection(tout, "droite"), 190, 205, (0, 230), ech=ech)
    g.axe(0, zb, 0, 330, 4)
    x, y = g.S(0, F.ZT)
    for a in (-3.0, 92.0):                                           # positions extrêmes du panneau, en trait mixte à deux points
        t = math.radians(a - 90)
        pts = [(p, q) for p, q in ((-178 - F.AX[0], -15 - F.AX[1]), (178 - F.AX[0], -15 - F.AX[1]), (178 - F.AX[0], 15 - F.AX[1]), (-178 - F.AX[0], 15 - F.AX[1]))]
        pts = [g.S(p * math.cos(t) - q * math.sin(t), F.ZT + p * math.sin(t) + q * math.cos(t)) for p, q in pts]
        f.trait(pts + pts[:1], 0.18, "fantome")
    g.h(y0, y1, 1, "bas", ctrl=("Profondeur de la structure", "réglet", None, "≤ 350"), dec=0, libre=True, va=70, vb=70)
    f.texte(x + 5, y + 36, "−3°", 3.2)
    f.texte(x + 38, y + 3.5, "92°", 3.2)
    f.texte(190, 134, "Élévation : de −3° à 92°, butées à −4,5° et 94,5°", 2.8, "c")
    h = f.vue(Projection(tout, ((0, 0, 1), (-1, 0, 0))), 82, 92, (0, 0), ech=ech)
    h.croix((0, 0), 60, 4)
    h.trace_coupe("A", v=0, sens=1, ext=(9, 9))
    f.texte(26, 40, "Azimut : ± 168° autour du milieu de la course,", 2.8)
    f.texte(26, 35.5, "butées à ± 170,6°. Coupe A-A : voir TS-02.", 2.8)
    f.vue(Projection(tout, "iso"), 312, 196, None, ech=0.27)
    f.fermer()


def coupe_ensemble(dos):
    a, b = separer(ensemble(90.0), ("Vis_Sans_Fin_Elevation",))
    f = Feuille(dos, "TS-02", "Coupe A-A par les deux axes", "1:2", "voir nomenclature", "5,9 kg, tout compris", "1", type_doc="Plan d'ensemble", modele="Tete_Rotative_Fourche", tolerances=False,
                notes=["Panneau à plat (élévation 90°), azimut 0°. Repères : nomenclature TS-06.", "Aligner les deux 608 en faisant coulisser les paliers, puis serrer les vis M5.",
                       "Référence A : axe commun des deux 6806 (azimut). À contrôler au montage aussi : les deux 608 coaxiaux à Ø0,2 près."])
    v = f.vue(Projection(a, "face", coupe=0, entieres=b), 142, 150, (0, 185), ech=0.5, nom=("A-A", 250))
    v.trace_coupe("B", u=0, sens=-1, ext=(9, 3))
    v.geo(66, F.ZT, 0, 28, [("perpendicularite", "Ø0,5", "A")], "Axe d'élévation")
    v.axe(-170, F.ZT, 181, F.ZT, 6)
    for n, u, z, x, y in [(1, -14, 1, 40, 62), (17, 14, 1, 206, 62), (2, -29.5, 30, 28, 78), (24, -18, 61, 40, 94), (3, -50, 67, 28, 108), (4, -40, 76.5, 40, 122), (9, -120, 95, 28, 138), (31, -146, F.ZT, 28, 214), (11, -152, 322, 40, 236), (13, -132, 286, 28, 186), (20, -60, 304.8, 100, 236),
                          (5, 14, 23.6, 246, 92), (34, 0, 50, 258, 104), (6, 10, 84.5, 246, 117), (7, 30, 107.5, 258, 130), (8, 140, 96, 246, 144), (10, 131, 232, 258, 160), (22, 144, F.ZT - F.C, 246, 175), (12, 138, 262, 258, 190), (30, 143, F.ZT, 246, 206),
                          (25, 153.5, 307, 258, 221), (32, 170, F.ZT, 246, 236)]:
        v.bulle(u, z, n, x, y)
    f.fermer()


def axe_azimut(dos):
    E = [q for q in ensemble(90.0) if not q[0].startswith(BASCULE + BOITE + ("Bras", "Palier", "Support", "Micro", "Roulement_608", "Vis_M5x40_pied", "Rondelle_M5_pied", "Ecrou_M5_base", "Vis_CHC_M3x12_fdc", "Ecrou_M3_fdc"))
         and "Elevation" not in q[0] and "palier" not in q[0]]                  # sans les bras ni leurs boulons
    a, b = separer(E, ("Vis_Sans_Fin_Azimut",))
    f = Feuille(dos, "TS-03", "Axe d'azimut, coupe B-B", "1:1", "voir nomenclature", "", "1", type_doc="Plan de sous-ensemble", modele="Tete_Rotative_Fourche", tolerances=False,
                notes=["Bras, boîte et panneau non représentés. Repères : nomenclature TS-06.", "Les bagues extérieures des 6806 sont fixes dans le socle, les bagues intérieures tournent avec le moyeu.",
                       "La poussée du vent est reprise par les deux 6806, écartés de 32 mm entre appuis.", "Régler le jeu de la denture en faisant coulisser le berceau sur la potence (0,15 mm de papier)."])
    zb = F.Z_COLL
    v = f.vue(Projection(a, "droite", coupe=0, entieres=b), 150, 190, (-20, 54), nom=("B-B", 262))
    v.axe(0, zb, 0, 111, 9)
    d = 42 + G.AJ["roulement"]
    v.v(F.Z_BAS, 58, 1, "droite", ua=d / 2, ub=d / 2, libre=True, ctrl=("Écart entre les appuis des 6806", None, None, "± 0,3"))
    v.h(-F.C, 0, 1, "haut", va=F.ZA, vb=111, libre=True, ctrl=("Entraxe de la vis sans fin et de la couronne", None, None, "réglé au montage"))
    v.v(zb, 111, 2, "droite", libre=True)
    v.trace_coupe("C", u=-F.C, sens=1, ext=(6, 26))
    for n, u, z, X, Y in [(1, -14, 4, 60, 124), (17, 14, 4, 216, 113), (2, -29.5, 40, 48, 144), (24, -18, 29.5, 60, 160), (4, -10, 45, 48, 176), (3, -45, 67, 36, 192), (22, -F.C, F.ZA, 36, 222), (10, -F.C - 9, 104, 48, 238),
                          (6, -45, 92, 88, 262), (32, 3, 93.5, 266, 214), (33, 9, 89, 266, 230), (7, 17, 107, 266, 246), (34, 0, 60, 266, 160), (5, 14, 23.6, 266, 138)]:
        v.bulle(u, z, n, X, Y)
    f.vue(Projection([x for n, S in E for x in S], "iso"), 345, 165, ech=0.55)
    f.fermer()


def axe_elevation(dos):
    E = [q for q in ensemble(90.0) if not q[0].startswith(("Cellules", "Boite", "Lamine", "Capteur", "Photodiode", "Micro", "Support", "Socle", "Moyeu", "Couronne", "Vis_CHC_M3x12_fdc", "Ecrou_M3_fdc"))]
    f = Feuille(dos, "TS-04", "Axe d'élévation, détail de la coupe A-A", "1:1", "voir nomenclature", "", "1", type_doc="Plan de sous-ensemble", modele="Tete_Rotative_Fourche", tolerances=False,
                notes=["Panneau à plat. Repères : nomenclature TS-06.", "La bague d'axe (repère 29) traverse la lèvre du palier et serre la bague intérieure du 608, rien d'autre : le panneau tourne librement.", "La tête de chaque vis M8 est prise entre la ferrure et le cadre : elle ne peut ni tourner ni sortir."])
    bas = 214.0
    for sg, X, nom in ((-1, 95, "Côté gauche"), (1, 265, "Côté droit (moteur)")):
        x = (100, 185) if sg > 0 else (-175, -100)
        a, b = separer(restreindre(E, x=x, z=(bas, 345)), ("Vis_Sans_Fin_Elevation",))
        p = Projection(a, "face", coupe=0, entieres=b)
        effacer_bord(p, v=(bas,))
        effacer_bord(p, u=x)
        v = f.vue(p, X, 175, ((x[0] + x[1]) / 2, 275), nom=(nom, 258))
        v.axe(sg * 112, F.ZT, sg * (181 if sg > 0 else 170), F.ZT, 6)
        rupture(v, *((150.5, 170.5) if sg > 0 else (-160, -140)), bas)
        if sg > 0:
            v.v(F.ZT - F.C, F.ZT, 1, "droite", ua=144, ub=181, libre=True, ctrl=("Entraxe de la vis sans fin et du secteur", None, None, "réglé au montage"))
            rep = [(20, 118, 306.3, 218, 226), (12, 131, 312, 230, 240), (30, 146, F.ZT, 330, 214), (25, 153.5, 307.5, 330, 228), (11, 168, 325, 318, 242), (29, 160.5, 304, 342, 202), (32, 169, 302, 330, 176), (22, 144, F.ZT - F.C, 218, 130),
                   (8, 160, 240, 330, 130), (10, 173, 235, 342, 144)]
        else:
            v.h(-160, -140, 1, "bas", libre=True, va=bas, vb=bas)
            rep = [(20, -118, 306.3, 135, 226), (13, -131, 311, 122, 240), (31, -146, F.ZT, 34, 214), (25, -141.5, 307.5, 46, 228), (11, -158, 325, 60, 242), (29, -149.5, 304, 34, 200), (32, -158, 302, 34, 184), (9, -150, 240, 34, 130)]
        for n, u, z, X_, Y_ in rep:
            v.bulle(u, z, n, X_, Y_)
    f.fermer()


def bloc_moteur(dos):
    E = [q for q in ensemble(90.0) if "Azimut" in q[0] and not q[0].startswith("Couronne")] + garder(ensemble(90.0), "Potence")
    a, b = separer(E, ("Vis_Sans_Fin", "Molette_Vis"))
    f = Feuille(dos, "TS-05", "Bloc moteur, coupe par la vis sans fin", "1:1", "voir nomenclature", "", "2", type_doc="Plan de sous-ensemble", modele="Tete_Rotative_Fourche", tolerances=False,
                notes=["Dessiné sur la potence (azimut) ; le bloc d'élévation est le même, monté sur le bras droit.", "La vis sans fin se pose dans les deux creux du berceau avec ses deux 6800 ; ses épaulements poussent sur leurs bagues intérieures, les lèvres du berceau retiennent leurs bagues extérieures.",
                       "Une tige en métal de 4 mm raidit la vis imprimée ; la molette, vissée à la main, l'enferme. La vis doit tourner d'une pichenette.", "L'arbre du moteur entre directement dans la vis, avec 0,4 de jeu. Monter le moteur en dernier, après le test à la ficelle.", "Repères : nomenclature TS-06."])
    moteur = [x for n, S in E if n.startswith("Moteur_") for x in S]
    v = f.vue(Projection(a, "face", coupe=F.C, entieres=[x for x in b if x not in moteur], gardees=moteur), 150, 205, (0, F.ZA + 9), nom=("C-C", 262))
    v.axe(F.U_MOT - 22, F.ZA, F.MOLETTE["bout"], F.ZA, 6)
    fond = F.BOUT["d"] / 2 - F.BOUT["creux"]
    for s in (-1, 1):                                                   # filet du bout, sous la molette : son fond en trait fin (ISO 6410)
        f.trait([v.S(F.BOUT["x0"], F.ZA + s * fond), v.S(F.BOUT["x1"], F.ZA + s * fond)])
    v.h(-F.U0, F.U0, 1, "bas", libre=True, va=F.ZA - 6, vb=F.ZA - 6)
    v.h(F.U_MOT, F.MOLETTE["bout"], 2, "bas", libre=True, va=F.ZA, vb=F.ZA)
    v.v(F.ZA, F.ZA + F.W_EXT - 5, 2, "droite", libre=True, ua=F.MOLETTE["bout"], ub=20)
    for n, u, z, X, Y in [(21, -46, 70, 62, 214), (26, -32, 83.5, 84, 256), (22, -12, F.ZA + 3.6, 122, 160), (39, 10, F.ZA, 182, 160), (26, 32, 67.5, 216, 172), (23, 43, 84, 232, 190), (10, 30, 98, 216, 246), (6, 0, 92, 150, 252)]:
        v.bulle(u, z, n, X, Y)
    f.vue(Projection([x for n, S in E if not n.startswith("Potence") for x in S], ((-0.9, 1.0, 0.7), (-1.0, -0.9, 0))), 340, 165, ech=0.95)
    f.fermer()


def base_trepied(dos):
    """La base serrée sur le manchon du trépied : coupe par l'axe du serrage, coupe par les boulons, et le manchon seul avec ses cotes à mesurer."""
    def local(formes):
        return [s.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), -F.A_BASE) for s in formes]
    bas = garder(ensemble(90.0), "Fond_Socle", "Mors_Trepied", "Socle", "Moyeu", "Bague_Moyeu", "Roulement_6806_2", "Vis_H_M8x80", "Rondelle_M8_1", "Vis_CHC_M3x12_fond", "Insert_M3_L_fond", "Vis_M5x40_serrage", "Rondelle_M5_serrage", "Ecrou_M5_serrage")
    bas = [(n, local(S)) for n, S in restreindre(bas, z=(-30, 44))]
    pose = cq.Vector(0, 0, F.Z_COLL - TR.H_COLLERETTE)
    manchon = [s.translate(pose) for s in TR.p_manchon().vals()]
    corps = local([k for x in TR.p_corps().vals() for s in x.Solids() for k in s.translate(pose).intersect(G.box_span(-90, 90, -90, 90, -36, 0).val()).Solids()])
    a, b = separer(bas)
    f = Feuille(dos, "TS-07", "Base serrée sur le trépied", "1:1", "voir nomenclature", "", "1", type_doc="Plan de sous-ensemble", modele="Demo_Trepied", tolerances=False,
                notes=["Manchon du trépied : cotes relevées sur photos (± 0,3 mm), à mesurer au pied à coulisse avant d'imprimer le fond et le mors.",
                       "Poser la base sur la collerette, mors desserré, puis serrer les deux vis M5 en alternance : 0,5 N·m.", "Le mors tire le manchon contre le fond ; la collerette porte le poids. Repères : nomenclature TS-06."])
    manchon = [k for s in manchon for k in s.intersect(G.box_span(-90, 90, -90, 90, -42, 20).val()).Solids()]
    v = f.vue(Projection(a + manchon + corps, "droite", coupe=0, entieres=b), 110, 205, (0, 6), nom=("A-A", 262))
    v.axe(0, -42, 0, 44, 5)
    v.v(F.Z_FOND, F.Z_BAS - F.JEU_6806 - F.EP_BAGUE - 7.3, 1, "gauche", libre=True, ua=-20, ub=-6, ctrl=("Espace libre sous le boulon central", None, None, "≥ 2"))
    v.v(F.Z_COLL, F.Z_FOND, 1, "droite", libre=True, ua=31, ub=31)
    for n, u, z, x, y in [(1, 17, -4, 185, 196), (17, -18, 3, 40, 200), (2, 29.5, 34, 185, 252), (24, 18, 29, 185, 241.5), (5, -14, 23.6, 40, 239), (4, -10, 35, 40, 252), (34, 3, 16.5, 185, 231), (46, 26.2, 14.3, 185, 220), (43, 26.2, 3, 185, 209)]:
        v.bulle(u, z, n, x, y)
    v.note(-10, -2, ["manchon du trépied"], -34, -14)
    v.note(18.6, F.Z_COLL - 0.6, ["collerette"], 40, -9)
    v.note(-38, -23.2, ["corps du trépied"], -16, -11.5)
    h = f.vue(Projection(a + manchon, "dessus", coupe=F.ZM, entieres=b), 262, 215, (0, 0), nom=("B-B", 258))
    h.croix((0, 0), 62)
    h.h(-F.X_SERRE, F.X_SERRE, 1, "bas", libre=True, va=-31, vb=-31)
    for n, u, z, x, y in [(35, F.X_SERRE, 20.3, 318, 246), (37, F.X_SERRE + 3.6, F.Y_TETE + 0.5, 326, 234), (38, F.X_SERRE + 2.5, F.Y_ECROU - 3.5, 326, 200)]:
        h.bulle(u, z, n, x, y)
    m = f.vue(Projection([x.intersect(G.box_span(-30, 30, -30, 30, F.Z_COLL - 10, 20).val()) for x in manchon], "face"), 110, 86, (0, -3), nom=("Manchon du trépied, seul", 124))
    M, z0, z1 = TR.MANCHON, F.Z_COLL, F.Z_COLL + TR.MANCHON["h"]
    m.axe(0, -17, 0, z1, 4)
    m.h(-M["d_haut"] / 2, M["d_haut"] / 2, 1, "haut", pre="Ø", dec=2, libre=True, va=z1 - 0.3, vb=z1 - 0.3, ctrl=("Manchon, en haut", "pied à coulisse", None, "± 0,3"))
    m.v(z0, z1, 1, "droite", ua=19.4, ub=10, ctrl=("Hauteur du manchon", "pied à coulisse", None, "± 0,3"))
    m.h(-M["collerette"] / 2, M["collerette"] / 2, 1, "bas", pre="Ø", libre=True, va=z0 - 1, vb=z0 - 1, ctrl=("Collerette", "pied à coulisse", None, "± 0,5"))
    m.note(-M["d_bas"] / 2, z0 + 0.6, [f"Ø{nombre(M['d_bas'])} en bas"], -22, 8, vers=-1, ctrl=("Manchon, en bas", "pied à coulisse", f"Ø{nombre(M['d_bas'])}", "± 0,3"))
    f.vue(Projection([x for n, S in bas for x in S] + manchon + corps, "iso_b"), 330, 130, ech=0.6)
    f.fermer()


def barre_trepied(dos):
    """Une barre du trépied, sciée au milieu et rallongée : l'ensemble, la rallonge seule, la section, et le trépied vu de dessus."""
    noms = TR.enregistrer()
    l, (b, b2), U, P = TR.entraxe(), TR.VIS_PLAT, TR.BARRE, TR.PLAT
    solides = lambda w: [s for x in w.vals() for s in x.Solids()]
    demi = solides(TR.p_demi_barre())
    barre = demi + [s.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 180).translate(cq.Vector(l, 0, 0)) for s in demi]
    plat, visserie = solides(TR.p_rallonge()), [s.translate(cq.Vector(x, 0, z)) for n, x, z in TR.vis_d_une_barre() for s in solides(G.PARTS[n][0])]
    rivets = [s.translate(cq.Vector(x, 0, 0)) for x in (0, l) for s in solides(TR.p_rivet())]
    f = Feuille(dos, "TS-09", "Barre du trépied, rallongée", "1:1", "aluminium", "", "3", type_doc="Plan de sous-ensemble", modele="Demo_Trepied", tolerances=False,
                notes=["Cotes en mm. Sans indication : ± 1 mm. Les rivets d'origine restent en place. Repères : nomenclature TS-06.", "Mesurer d'abord l'intérieur du U (14 mm d'après les photos) : la largeur du plat s'y ajuste.",
                       "Scier UNE barre, au milieu, et vérifier que la jambe s'ouvre jusqu'à 44° : pied à 500 de l'axe, tube du bas sorti de 150. Ensuite seulement, scier les deux autres.",
                       "Percer la barre et le plat ensemble, en place : barres à plat, bague orange serrée, 866 entre les pieds, trois fois.", "Deux vis M5 par joint, tête dessus, rondelle et écrou dans le creux du U : 0,7 N·m, par l'écrou, douille de 8. Le plat, calé dans le U, ne pivote pas."])
    f.tol_gen = "± 1"
    v = f.vue(Projection(barre + plat, "face", coupe=0, entieres=visserie + rivets), 205, 243, (l / 2, 0), nom=("A-A", 278))
    for x in (0, l):
        v.croix((x, 0), 7.5, 3)
    for x in (b, b2, l - b2, l - b):
        v.axe(x, -9, x, 7, 3)
    v.h(0, l, 2, "haut", libre=True, va=0, vb=0, dec=0, ctrl=("Barre rallongée, d'un rivet à l'autre", "réglet", None, "± 3"))
    v.h(U["long"] / 2 - 0.5, l - U["long"] / 2 + 0.5, 1, "haut", libre=True, va=4, vb=4, dec=0)
    for s in (0, l):
        u = b if s == 0 else l - b
        v.h(min(s, u), max(s, u), 1, "bas", libre=True, va=-9 if s else 0, vb=0 if s else -9, ctrl=("Du rivet à la première vis", "réglet", None, "± 1") if s == 0 else None)
    v.h(b, b2, 1, "bas", libre=True, va=-9, vb=-9, ctrl=("D'une vis à l'autre", "réglet", None, "± 1"))
    v.h(l - b2, l - b, 1, "bas", libre=True, va=-9, vb=-9)
    w = f.vue(Projection(barre + plat + visserie + rivets, "dessus"), 205, 192, (l / 2, 0), nom=None)
    w.axe(-8, 0, l + 8, 0, 4)
    w.trace_coupe("A", v=0, sens=1, ext=(9, 9))
    w.trace_coupe("B", u=b, sens=-1, ext=(6, 7))
    for n, u, z, x, y in [(65, l - b, 1.5, 232, 212), (64, l / 2, -3, 190, 212)]:
        w.bulle(u, z, n, x, y)
    w.note(l - 45, -5, ["barre d'origine, sciée au milieu"], 6, -12)
    # la rallonge seule, comptée depuis son bout
    seul = [s.translate(cq.Vector(-(l - P["long"]) / 2, 0, 0)) for s in plat]
    d0 = (l - P["long"]) / 2
    p = f.vue(Projection(seul, "dessus"), 205, 150, (P["long"] / 2, 0), nom=("Rallonge seule", 163))
    for x in (b, b2, l - b2, l - b):
        p.croix((x - d0, 0), TR.D_VIS, 2.5)
    p.h(0, b - d0, 1, "bas", vb=0, dec=0)
    p.h(b - d0, b2 - d0, 1, "bas", va=0, vb=0, dec=0)
    p.h(0, P["long"], 2, "bas", ctrl=("Longueur du plat", "réglet"))
    p.h(P["long"] - (b - d0), P["long"], 1, "bas", va=0, dec=0)
    p.v(-P["large"] / 2, P["large"] / 2, 1, "droite", texte="12 × 3")
    p.dia((l - b - d0, 0), TR.D_VIS, 60, 8, pre="4 × ")
    # la section, par une vis
    loin = G.box_span(b - 7, b + 9, -20, 20, -20, 20).val()
    k = f.vue(Projection([s.intersect(loin) for s in demi + plat], "droite", coupe=b, entieres=[s for s in visserie if abs(s.Center().x - b) < 1]), 66, 78, (0, -1), ech=3.0, nom=("B-B (3:1)", 112))
    h, e, g = U["haut"] / 2, U["e"], U["large"] / 2
    k.axe(0, -9, 0, 7, 3)
    k.h(-g, g, 2, "bas", va=-h, vb=-h)
    k.h(-g + e, g - e, 1, "bas", va=-h, vb=-h, ctrl=("Intérieur du U, avant d'acheter le plat", "pied à coulisse", "14 (photos)", "à mesurer"))
    k.v(-h, h, 1, "gauche", ua=-g, ub=-g)
    for n, u, z, x, y in [(65, 2.4, 6.0, 100, 106), (64, 4.5, 1.6, 108, 92), (37, 4.4, -0.6, 108, 78), (38, 3.0, -4.0, 108, 64)]:
        k.bulle(u, z, n, x, y)
    # le trépied vu de dessus
    T = [s for n in noms if any(q in n for q in ("Tube", "Embout", "Entretoise", "Rallonge", "Moyeu", "Bague", "Corps", "Verrou")) for s in solides(G.PARTS[n][0])]
    m = f.vue(Projection(T, "dessus"), 172, 63, (0, -110), ech=0.09, nom=("Trépied élargi, vu de dessus (1:11)", 112))
    r_ = TR.R_PIEDS
    m.h(-r_ * math.cos(math.radians(30)), r_ * math.cos(math.radians(30)), 1, "haut", libre=True, va=r_ / 2, vb=r_ / 2, dec=0, ctrl=("Entre deux pieds, trois fois", "mètre", None, "± 5"))
    m.v(-r_, 0, 1, "droite", libre=True, ua=0, ub=0, x=m.S(330, 0)[0])
    f.vue(Projection(barre + plat + visserie + rivets, ((0.35, -1, -0.8), (1, 0.35, 0))), 325, 109, ech=0.42)
    f.fermer()


def boite_consoles(dos):
    """La boîte de l'électronique sur ses consoles : coupe par les vis de droite, et vue de derrière sans le couvercle."""
    E, X, z0, zv, y0 = ensemble(90.0), F.BO.VIS_FOND[0], F.Z_BOITE, F.BO.VIS_FOND[1], F.Y_BOITE
    a = [x for n, S in E if n.startswith(("Console_Boite_Droite", "Boite_Corps", "Boite_Couvercle", "Bras_Droit", "Joint_EPDM")) for x in S if x.BoundingBox().xmax > 0]
    b = [x for n, S in E if n.startswith(CONTENU + TRAVERSE + VIS_BOITE) and not n.startswith("Joint_EPDM") for x in S if x.BoundingBox().xmax > 60 or n.startswith(CONTENU + TRAVERSE)]
    f = Feuille(dos, "TS-08", "Boîte de l'électronique sur ses consoles", "1:1", "voir nomenclature", "3,0 kg", "1", type_doc="Plan de sous-ensemble", modele="Tete_Rotative_Fourche", tolerances=False,
                notes=["Panneau et partie gauche non représentés dans la coupe. Vue de derrière à 1:2, perspective à 1:5. Repères : nomenclature TS-06.",
                       "Mousse de 1 mm sous la boîte. Vis de la boîte : écraser un peu les rondelles en caoutchouc, pas plus.",
                       "Le crochet de chaque console porte le poids ; la vis du bas l'empêche seulement de se décrocher.", "Régulateur collé au fond ; la plaque glisse dans son support, collé sur lui ; batterie calée par de la mousse. L'intérieur de la boîte est supposé : le vérifier avant de percer (TS-30)."])
    v = f.vue(Projection(a, "droite", coupe=X, entieres=b), 122, 160, (-59, 182), nom=("A-A", 279))
    v.v(F.Z_VIS_BRAS, z0 + zv, 1, "droite", ua=-22, ub=-22, libre=True, x=v.S(-4, 0)[0])
    v.h(y0 - F.BO.PROFONDEUR, y0, 2, "bas", libre=True, va=z0 - 80, vb=116)
    v.h(y0, -20, 2, "bas", libre=True, va=116, vb=82)
    for n, u, z, x, y in [(18, -42, 128, 214, 132), (8, 10, 88, 214, 92), (36, -30, F.Z_VIS_BRAS, 214, 76), (38, -13, F.Z_VIS_BRAS + 3, 214, 108), (36, -31, z0 + zv, 172, 202), (54, y0 - 3.2, z0 + zv + 6, 172, 218),
                          (57, y0 - 24, z0 + 50, 28, 246), (58, y0 - 53, z0 + 30, 28, 230), (28, y0 - 40, z0 + 20, 28, 214), (56, y0 - 74, z0 + 8, 28, 194), (55, y0 - 88.8, z0 - 30, 28, 160), (60, y0 - 62, z0 - 90, 28, 84)]:
        v.bulle(u, z, n, x, y)
    dedans = [x for n, S in E if n.startswith(BOITE) and not n.startswith("Boite_Couvercle") for x in S]
    w = f.vue(Projection(dedans, "face"), 312, 202, (0, z0 - 6), ech=0.5, nom=("Vue de derrière, sans le couvercle", 266))
    w.trace_coupe("A", u=X, sens=-1, ext=(3, 4))
    for n, u, z, x, y in [(59, -32, z0 + 56, 240, 256), (60, -122, z0 + 41, 240, 240), (62, -115, z0, 240, 206), (56, -60, z0 - 40, 240, 184), (19, -108, 100, 240, 164), (57, 74, z0 + 66, 384, 256), (61, 121, z0 + 52, 384, 240),
                          (58, 34, z0, 384, 220), (63, 120, z0 - 20, 384, 192), (18, 107.5, 100, 384, 164)]:
        w.bulle(u, z, n, x, y)
    avec_bras = dedans + [x for n, S in E if n.startswith(("Bras_", "Eclisse")) for x in S]
    f.vue(Projection(avec_bras, ((-0.9, -1.2, 0.8), (1.2, -0.9, 0))), 278, 118, ech=0.2)
    f.fermer()


def console(dos):
    """La console droite ; la gauche est son miroir."""
    x0, z0 = F.X_CONSOLE[0], F.ZP[0]
    p = piece("Console_Boite_Droite", dx=-x0, dy=20, dz=-z0)
    zb, yb = F.Z_BOITE + F.BO.VIS_FOND[1] - z0, F.Y_BOITE + 20                           # vis de la boîte ; sa face d'appui
    xs, zs, xb, H = F.X_VIS_BRAS - x0, F.Z_VIS_BRAS - z0, F.BO.VIS_FOND[0] - x0, zb + 12.0
    f = Feuille(dos, "TS-29", "Console de la boîte", "1:1", "PETG, 40 %", masse("Console_Boite_Droite"), "2", modele="Console_Boite_Droite et _Gauche",
                notes=["Console droite dessinée. La gauche est son symétrique : fichier Console_Boite_Gauche.", "Le crochet entre dans l'encoche du bras (TS-17) et porte le poids ; la vis du bas l'empêche de se décrocher.",
                       "Imprimer couchée sur la joue : les couches restent dans le plan des efforts.", "Référence A : face d'appui contre le bras."])
    g = f.vue(Projection(p, "arriere"), 62, 165, (-15.25, H / 2))
    g.croix((-xs, zs), 5.6, 1.5)
    g.croix((-xb, zb), 5.6, 1.5)
    g.trace_coupe("A", u=-(xb + xs) / 2, sens=-1, ext=(24, 14))
    g.h(-30.5, 0, 1, "bas")
    g.v(0, zs, 1, "droite", ub=-xs, ctrl=("Hauteur de la vis du bras",))
    g.v(0, zb, 2, "droite", ub=-xb, ctrl=("Hauteur de la vis de la boîte",))
    g.note(-xb + 2, zb + 2, ["2 × Ø5,6"], 12, 25)
    a = f.vue(Projection(p, "gauche", coupe=-(xb + xs) / 2), 175, 165, (40, H / 2), nom=("A-A", 262))
    a.axe(17, zb, 28, zb, 4)
    a.axe(0, zs, 14, zs, 4)
    a.h(0, 92, 2, "bas")
    a.h(-11, 0, 1, "haut", libre=True, va=F.ZP[1] - z0, vb=29, y=a.S(0, F.ZP[1] - z0)[1] + 12, ctrl=("Longueur du crochet",))
    a.h(0, -yb, 1, "haut", va=29, vb=H, ctrl=("Recul de la face d'appui de la boîte",))
    a.v(0, F.Z_BOITE - F.BO.FOND[1] / 2 - 1.0 - z0, 1, "gauche", ub=-yb, libre=True, ctrl=("Hauteur de la semelle",))
    a.v(0, H, 1, "droite", ua=38, ub=-yb, libre=True)
    a.ref(0, 4, "A", -1, 0, L=3)
    a.geo(-yb, 95, 14, 8, [("parallelisme", "0,3", "A")], "Face d'appui de la boîte")
    a.note(21, zb - 2, ["logement de l'écrou M5,", "8,25 sur plats"], -26, 10, vers=-1)
    a.note(62, 44, ["joue de 4"], 10, 12)
    f.vue(Projection(p, ((-1, -1.1, 0.7), (1.1, -1, 0))), 322, 185, ech=0.85)
    f.fermer()


def boite_percee(dos):
    """Le perçage de la boîte du commerce : fond vu du côté du panneau, dessous et deux côtés."""
    B, c, k = F.BO, piece("Boite_Corps"), piece("Boite_Couvercle")
    ou = {r: (u, p) for r, _pc, _paroi, u, p in B.TRAVERSEES}
    L, H = B.FOND[0] / 2, B.FOND[1] / 2
    f = Feuille(dos, "TS-30", "Boîte de l'électronique, perçage", "1:2", "boîte IP55 du commerce", "", "1", modele="Tete_Rotative_Fourche", tolerances=False,
                notes=["Cotes en mm, à 1 mm près, prises depuis les bords du fond. Gauche et droite : boîte vue de derrière, côté couvercle.", "Fond : marquer les 2 trous à travers les consoles, boîte vide posée dessus. C'est plus juste que de les tracer.",
                       "Côtés : présenter chaque presse-étoupe avec son écrou avant de percer. L'intérieur de la boîte n'a pas été mesuré.",
                       "Aucun trou sur le dessus, ni plus haut que sur ce plan : panneau à plat, son cadre passe tout près.", "Diamètres de S1, de l'aérateur et de l'antenne : selon les articles reçus."])
    m = f.vue(Projection(c, "arriere"), 200, 150, (0, 0), ech=0.5, nom=("Fond, vu du côté du panneau", 90))
    X, Z = B.VIS_FOND
    for x, z in B.TROUS_FOND:
        m.croix((-x, z), B.D_FOND, 2)
    m.h(-X, X, 1, "bas", va=Z, vb=Z, ctrl=("Entraxe des trous du fond", "réglet", None, "± 1"))
    m.v(-H, Z, 1, "droite", ub=X, ctrl=("Trous du fond, depuis le bas", "réglet", None, "± 1"), libre=True)
    m.dia((X, Z), B.D_FOND, 150, 12, pre="2 × ", vers=-1)
    d = f.vue(Projection(c + k, ((0, 0, -1), (-1, 0, 0))), 200, 238, (0, -45), ech=0.5, nom=("Dessous", 267))
    for r in ("M1", "M2", "B1", "S2"):
        d.croix((-ou[r][0], -ou[r][1]), 12.5, 2)
    for i, r in enumerate(("S2", "B1", "M2")):
        d.h(-L, -ou[r][0], i + 1, "bas", libre=True, va=0, vb=-ou[r][1], pre=r + " : ")
    d.v(-ou["M2"][1], 0, 1, "gauche", ua=-ou["S2"][0], ub=-L, libre=True)
    d.note(-ou["M1"][0], -ou["M1"][1] + 6.3, ["M1"], -46, 12)
    g = f.vue(Projection(c + k, "gauche"), 90, 150, (45, 0), ech=0.5, nom=("Côté gauche", 90))
    for r in ("PV", "X6", "Air"):
        g.croix((ou[r][1], ou[r][0]), 12.5, 2)
    g.v(ou["X6"][0], H, 1, "droite", ua=ou["X6"][1], ub=0, libre=True, pre="X6 : ")
    g.v(ou["Air"][0], H, 2, "droite", ua=ou["Air"][1], ub=0, libre=True, pre="Air : ")
    g.note(ou["PV"][1] - 4.5, ou["PV"][0] + 4.5, ["PV"], -28, 26)
    g.h(0, ou["X6"][1], 1, "haut", libre=True, va=H, vb=ou["X6"][0])
    s = f.vue(Projection(c + k, "droite"), 312, 150, (-45, 0), ech=0.5, nom=("Côté droit", 90))
    for r, dd in (("S1", 12.0), ("LoRa", 6.5), ("Air2", 12.0)):
        s.croix((-ou[r][1], ou[r][0]), dd, 2)
    s.v(ou["S1"][0], H, 1, "droite", ua=-ou["S1"][1], ub=0, libre=True, pre="S1 : ", dehors="d")
    s.v(ou["LoRa"][0], H, 2, "droite", ua=-ou["LoRa"][1], ub=0, libre=True, pre="LoRa : ")
    s.v(ou["Air2"][0], H, 3, "droite", ua=-ou["Air2"][1], ub=0, libre=True, pre="Air2 : ")
    s.h(-ou["S1"][1], 0, 1, "haut", libre=True, va=ou["S1"][0], vb=H)
    f.tableau(27, 80, [["Rep.", "Ø", "Ce qui passe"], ["M1", "12,5", "moteur d'élévation, presse-étoupe PG7 dans l'entrée prédécoupée"], ["M2", "12,5", "moteur d'azimut, presse-étoupe PG7"], ["B1", "12,5", "capteur Hall, presse-étoupe PG7"],
                       ["S2", "12,5", "fin de course, presse-étoupe PG7"], ["PV", "12,5", "panneau, presse-étoupe PG7 dans l'entrée prédécoupée du haut"], ["X6", "12,5", "capteur solaire, presse-étoupe PG7"], ["Air, Air2", "12", "deux aérateurs à membrane M12, face à face"],
                       ["S1", "12", "interrupteur étanche"], ["LoRa", "6,5", "traversée SMA de l'antenne, rabattue vers le bas"]], (12, 12, 110), 5.2)
    f.fermer()


# (repère, désignation, matière ou norme, plan, quantité, débuts des noms à compter dans la CAO)
NOMENCLATURE = (
    ("Pièces imprimées", (
        (1, "Fond du socle", "PETG 100 %", "TS-11", 1, "Fond_Socle"), (2, "Socle", "PETG 40 %", "TS-10", 1, "Socle"), (3, "Couronne d'azimut", "PETG 100 %", "TS-14", 1, "Couronne_Azimut"),
        (4, "Moyeu tournant", "PETG 100 %", "TS-12", 1, "Moyeu"), (5, "Bague du moyeu", "PETG 100 %", "TS-13", 1, "Bague_Moyeu"), (6, "Potence", "PETG 100 %", "TS-15", 1, "Potence"),
        (7, "Éclisse", "PETG 100 %", "TS-16", 1, "Eclisse"), (8, "Bras droit", "PETG 40 %", "TS-17", 1, "Bras_Droit"), (9, "Bras gauche", "PETG 40 %", "TS-18", 1, "Bras_Gauche"),
        (10, "Berceau du moteur", "PETG 40 %", "TS-19", 2, "Berceau_"), (22, "Vis sans fin", "PETG 100 %", "TS-23", 2, "Vis_Sans_Fin_"), (23, "Molette de la vis sans fin", "PETG 100 %", "TS-31", 2, "Molette_Vis_"),
        (11, "Palier de l'axe d'élévation", "PETG 100 %", "TS-20", 2, "Palier_Axe"), (29, "Bague de l'axe d'élévation", "PETG 100 %", "TS-32", 2, "Bague_Axe"),
        (12, "Ferrure droite et secteur d'élévation", "PETG 100 %", "TS-21", 1, "Ferrure_Secteur"), (13, "Ferrure gauche", "PETG 100 %", "TS-22", 1, "Ferrure_Gauche"),
        (14, "Support du fin de course", "PETG 40 %", "TS-25", 1, "Support_Fin_Course"), (15, "Capteur solaire, boîtier", "PETG noir 100 %", "TS-26", 1, "Capteur_Solaire_Boitier"),
        (16, "Capteur solaire, équerre", "PETG 40 %", "TS-27", 1, "Capteur_Solaire_Support"), (17, "Mors du trépied", "PETG 100 %", "TS-28", 1, "Mors_Trepied"),
        (18, "Console de la boîte, droite", "PETG 40 %", "TS-29", 1, "Console_Boite_Droite"), (19, "Console de la boîte, gauche", "PETG 40 %", "TS-29", 1, "Console_Boite_Gauche"),
        (28, "Support de la plaque électronique", "PETG 40 %", "TS-33", 1, "Support_Plaque"))),
    ("Moteurs, roulements, panneau", (
        (20, "Panneau solaire SOL10P, 10 W, percé", "Velleman, fourni", "TS-24", 1, "Cadre_Panneau"), (21, "Moteur pas à pas 28BYJ-48, 12 V", "réducteur 63,68 : 1", "", 2, "Moteur_"),
        (24, "Roulement 6806ZZ, 30 × 42 × 7", "ISO 15", "", 2, "Roulement_6806"), (25, "Roulement 608ZZ, 8 × 22 × 7", "ISO 15", "", 2, "Roulement_608"),
        (26, "Roulement 6800ZZ, 10 × 19 × 5", "ISO 15", "", 4, "Roulement_6800"), (39, "Tige Ø4 × 62, cœur des vis sans fin", "acier ou aluminium", "", 2, "Tige_Coeur"))),
    ("Trépied élargi", (
        (64, "Rallonge de barre, plat 12 × 3 × 255", "aluminium", "TS-09", 3, "Trepied_Rallonge"),)),
    ("Vis, écrous, rondelles, inserts", (
        (34, "Vis H M8 × 80, boulon central", "ISO 4014", "", 1, "Vis_H_M8x80"), (30, "Vis H M8 × 40 (ou × 80 sciée)", "ISO 4017", "", 1, "Vis_H_M8x40"), (31, "Vis H M8 × 30 (ou × 80 sciée)", "ISO 4017", "", 1, "Vis_H_M8x30"),
        (35, "Vis à tête ronde M5 × 40", "ISO 7045 ou 7380", "", 6, "Vis_M5x40"), (36, "Vis à tête ronde M5 × 25", "ISO 7045 ou 7380", "", 12, "Vis_M5x25"), (65, "Vis à tête ronde M5 × 12", "ISO 7045 ou 7380", "", 12, "Vis_M5x12"),
        (43, "Vis à tête ronde M3 × 12", "ISO 7045 ou 4762", "", 17, "Vis_CHC_M3x12"),
        (32, "Écrou M8", "ISO 4032", "", 3, "Ecrou_M8"), (38, "Écrou M5", "ISO 4032", "", 30, "Ecrou_M5"), (45, "Écrou M3", "ISO 4032", "", 11, "Ecrou_M3"),
        (33, "Rondelle moyenne M8, 18 mm", "NF E 25-513", "", 2, "Rondelle_M8"), (37, "Rondelle moyenne M5, 12 mm", "NF E 25-513", "", 32, ("Rondelle_M5", "Vis_M5x25")),
        (54, "Rondelle d'étanchéité M5", "caoutchouc EPDM", "", 2, "Joint_EPDM_M5"), (46, "Insert M3 long (5,7 mm)", "laiton, à chaud", "", 6, "Insert_M3_L"))),
    ("Capteurs", (
        (48, "Micro-rupteur à levier", "SPS75GCC ou KW12-3", "", 1, "Micro_Rupteur"), (49, "Aimant Ø5 × 2 et capteur Hall A3144", "origine d'azimut", "", 1, None),
        (50, "Photodiode BPW34", "capteur solaire", "", 4, "Photodiode"))),
    ("Boîte de l'électronique", (
        (55, "Boîte de dérivation 220 × 170 × 90, percée", "IP55", "TS-30", 1, "Boite_Corps"), (56, "Batterie au plomb étanche 12 V, 5 Ah", "100 × 88 × 70, 1,9 kg", "", 1, "Batterie_12V"),
        (57, "Régulateur de charge SOL10UC3", "Velleman", "", 1, "Regulateur_Charge"), (58, "Plaque électronique, avec ses cartes", "schéma électrique", "", 1, "Plaque_Electronique"),
        (59, "Wattmètre INA219", "schéma électrique", "", 2, None), (60, "Presse-étoupe PG7 et son écrou", "étanche", "", 6, "Presse_Etoupe_PG7"),
        (61, "Interrupteur étanche S1, sous capuchon", "12 V, 3 A au moins", "", 1, "Interrupteur_S1"), (62, "Aérateur à membrane M12", "IP67", "", 2, "Aerateur_M12"),
        (63, "Antenne 868 MHz sur traversée SMA", "étanche", "", 1, "Antenne_LoRa"))))


def nomenclature(dos):
    noms = [n.split("/")[-1] for n, _s in G.flatten(F.assembler(40.0, 0.0))] + TR.enregistrer() + [n for _p, _l, n in TR.visserie()]
    f = Feuille(dos, "TS-06", "Nomenclature", "sans", "", "5,9 kg, tout compris", "1", type_doc="Nomenclature", modele="Tete_Rotative_Fourche", tolerances=False,
                notes=["Quantités comptées sur l'assemblage 3D. L'électronique est dans le schéma électrique et la liste des composants.", "Achats : Liste-visserie.pdf et Liste-composants.md. Les repères absents sont ceux de pièces supprimées.",
                       "TS-34 : support du banc d'essai, hors du tracker."])
    W = (10, 10, 76, 40, 14)
    x, y = 27, 279
    for t, L in NOMENCLATURE:
        for r_, des, _m, _p, q, cle in L:
            n = sum(k.startswith(cle) for k in noms) if cle else q
            if n != q:
                sys.exit(f"nomenclature : repère {r_} ({des}), {q} annoncés, {n} dans la CAO")
        if t.startswith("Vis"):
            x, y = 235, 279
        f.texte(x, y - 4, t, 3.6)
        y -= 6.2
        f.c.setFillGray(0.9)
        f.c.rect(x * 2.834645, (y - 5.2) * 2.834645, sum(W) * 2.834645, 5.2 * 2.834645, stroke=0, fill=1)
        f.c.setFillGray(0)
        y = f.tableau(x, y, [["Rep.", "Nb", "Désignation", "Matière, norme", "Plan"]], W, 5.2)
        y = f.tableau(x, y, [[str(a), str(q), d, m, p] for a, d, m, p, q, _c in L], W, 5.2) - 4
    f.fermer()


FEUILLES = dict(vues_exterieures=vues_exterieures, coupe_ensemble=coupe_ensemble, axe_azimut=axe_azimut, axe_elevation=axe_elevation, bloc_moteur=bloc_moteur, nomenclature=nomenclature, base_trepied=base_trepied,
                boite_consoles=boite_consoles, barre_trepied=barre_trepied, socle=socle, fond=fond, mors=mors, moyeu=moyeu, bague=bague, couronne=couronne, potence=potence, eclisse=eclisse, bras_droit=bras_droit,
                bras_gauche=bras_gauche, berceau=berceau, palier=palier, ferrure_secteur=ferrure_secteur, ferrure_gauche=ferrure_gauche,
                vis_sans_fin=vis_sans_fin, cadre=cadre, support=support, capteur_boitier=capteur_boitier, capteur_support=capteur_support, console=console, boite_percee=boite_percee,
                molette=molette, bague_axe=bague_axe, support_plaque=support_plaque, support_essai=support_essai)


def main():
    choix = [FEUILLES[n] for n in sys.argv[1:]] or list(FEUILLES.values())
    F.construire()
    os.makedirs(SORTIE, exist_ok=True)
    sortie = os.path.join(SORTIE, "Plans_et_nomenclature.pdf") if len(sys.argv) < 2 else os.environ.get("ESSAI", "essai_plans.pdf")
    dos = Dossier(sortie, "Plans et nomenclature du tracker terrestre", PROJET, ORGANISME, DATE, len(choix))
    for f in choix:
        f(dos)
    dos.fin()
    if len(sys.argv) < 2:  # les cotes entourées sur les plans deviennent la fiche de contrôle
        with open(os.path.join(SORTIE, "Controle_dimensionnel.csv"), "w", encoding="utf-8-sig", newline="") as fic:
            t = csv.writer(fic, delimiter=";")
            t.writerow(["Plan", "Pièce", "Repère", "Cote à mesurer", "Nominal", "Tolérance", "Moyen", "Mesuré", "Écart", "Conforme (oui/non)"])
            t.writerows([c["plan"], c["piece"], c["n"], c["quoi"], c["nominal"], c["tol"], c["moyen"], "", "", ""] for c in dos.controles)
    for a in dos.alertes:
        print("à revoir :", a)
    print(len(choix), "feuilles ->", sortie)


if __name__ == "__main__":
    main()
