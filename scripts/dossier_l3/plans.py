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
DATE = "27/12/2026"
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
    return f"{g:.0f} g ({'100' if nom.startswith(PLEINES) else '40'} %)"


PLEINES = ("Couronne", "Ferrure", "Berceau", "Palier", "Fond", "Mors", "Capteur_Solaire_Boitier")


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
                notes=[LOGEMENT, "Inserts M3 posés à chaud (220 à 250 °C), à fleur. Imprimer debout, ouverture en bas."])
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
    couronne_ = [polaire(27.0, 60 * k + 30 - sortie) for k in range(6)]
    h.croix((0, 0), 62)
    h.cercle_axe((0, 0), 54)
    for q in couronne_:
        h.croix(q, 4, 1)
    h.trace_coupe("A", v=0, sens=1)
    h.dia(couronne_[1], 4.0, 40, 16, pre="6 × ", plus=["profondeur 3,8, insert M3 court", "également répartis sur Ø54"])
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
                notes=["Alésage : comme celui du fond (TS-11), à ajuster au manchon mesuré.", "Imprimer les logements d'écrou vers le haut, sans support. Rondelles et écrous freins M5 s'y glissent par-dessous."])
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
    a.h(F.Y_ECROU, -1.2, 1, "haut", ctrl=("Appui des rondelles, depuis le joint",))
    a.h(F.Y_ECROU - 1.2, F.Y_ECROU, 1, "bas", dehors="d")
    a.h(F.Y_ECROU - 6.2, F.Y_ECROU, 2, "bas")
    a.v(0, zv + 4.9, 1, "gauche", ub=F.Y_ECROU - 6.2)
    f.vue(Projection(p, "iso_b"), 350, 150, ech=1.4)
    f.fermer()


def moyeu(dos):
    p, H = piece("Moyeu", dz=-F.Z_BAS), F.ZP[0] - F.Z_BAS
    d = 30 + G.AJ["moyeu"]
    f = Feuille(dos, "TS-12", "Moyeu tournant", "1:1", "PETG, 40 %", masse("Moyeu"), "1", modele="Moyeu",
                notes=["Tube : les deux bagues intérieures des 6806 s'y enfilent en forçant légèrement ; à ajuster d'après l'éprouvette.",
                       "Imprimer tube vers le haut. Les 4 vis M4 × 60 serrent le tube et gardent ses couches comprimées."])
    a = f.vue(Projection(p, "face", coupe=0), 118, 222, (0, H / 2), nom=("A-A", 268))
    a.axe(0, 0, 0, H, 5)
    for u in (-F.R_M4, F.R_M4):
        a.axe(u, 0, u, H, 2)
    a.h(-d / 2, d / 2, 1, "bas", pre="Ø", ctrl=("Tube, portée des 6806", None, None, EPROUVETTE), dec=2, ref="A")
    a.h(-F.R_BRIDE, F.R_BRIDE, 1, "haut", pre="Ø")
    a.v(0, H, 2, "gauche", ua=-d / 2)
    a.v(H - 11, H, 2, "droite", dehors="g")
    a.v(0, 39, 1, "gauche", ua=-d / 2, ub=-d / 2, ctrl=("Du bout du tube à l'épaulement Ø33",))
    a.v(H - 4.2, H, 1, "droite", ua=F.R_M4 + 3, dehors="d", ctrl=("Profondeur du logement des écrous M4",))
    a.geo(-36, H, -12, 16, [("perpendicularite", "0,2", "A")], "Dessus de la bride")
    h = f.vue(Projection(p, "dessus"), 118, 92, (0, 0))
    h.croix((0, 0), 95)
    h.trace_coupe("A", v=0, sens=1, ext=(27, 9))
    for x, y in F.TROUS_COEUR + F.TROUS_PIED:
        h.croix((x, y), 5.6, 1)
    h.h(-13, 13, 1, "bas", va=-13, vb=-13)
    h.h(-32, 32, 2, "bas", va=-11, vb=-11, ctrl=("Entraxe des trous des bras",))
    h.v(-13, 13, 2, "gauche", ua=-13, ub=-13)
    h.v(-11, 11, 1, "gauche", ua=-32, ub=-32)
    h.dia((32, 11), 5.6, 25, 20, pre="8 × ")
    h.dia((0, 0), F.D_CABLES, 62, 46)
    h.note(0, 53.2, "ergot de butée, largeur 8", 30, 2)
    c = f.vue(Projection(p, "dessous"), 268, 210, (0, 0), nom=("C", 264))
    a.fleche_vue("C", 30, H - 11, 0, -1, 14)
    c.croix((0, 0), 95)
    c.note(32, -11 + 8.25 / 2, ["8 logements d'écrou M5", "8,25 sur plats, profondeur 5,6"], 28, 22, ctrl=("Logement des écrous M5, sur plats", None, "8,25"))
    c.dia((F.R_M4, 0), 4.4, 70, 52, pre="4 × ", plus=["à 90° sur Ø22,3"])
    f.vue(Projection(p, "iso_b"), 365, 128, ech=0.62)
    f.fermer()


def bague(dos):
    p = piece("Bague_Moyeu", dz=-(F.Z_BAS - F.EP_BAGUE))
    f = Feuille(dos, "TS-13", "Bague du moyeu", "2:1", "PETG, 40 %", masse("Bague_Moyeu"), "1", modele="Bague_Moyeu")
    a = f.vue(Projection(p, "face", coupe=0), 120, 215, (0, 2.25), ech=2, nom="A-A")
    a.axe(0, 0, 0, 4.5, 5)
    a.v(0, F.EP_BAGUE, 1, "droite", ctrl=("Épaisseur de la bague",))
    h = f.vue(Projection(p, "dessus"), 120, 130, (0, 0), ech=2)
    h.croix((0, 0), 33)
    h.cercle_axe((0, 0), 2 * F.R_M4)
    h.trace_coupe("A", v=0, sens=1)
    h.dia((0, 0), G.ROULEMENTS["6806"]["bi"], 320, 14)
    h.dia((0, 0), F.D_CABLES, 200, 48)
    h.dia((0, F.R_M4), 4.4, 40, 36, pre="4 × ", plus=["à 90° sur Ø22,3"])
    f.vue(Projection(p, "iso"), 300, 200, ech=2)
    f.fermer()


DENTURE = lambda angle: [["Nombre de dents (au tour)", "132"], ["Pas, mesuré sur le primitif", "3 mm"], ["Diamètre primitif", f"{nombre(2 * F.RP)} mm"], ["Vis sans fin", "tige Tr10 × 3, 1 filet, à droite"],
                         ["Rapport de réduction", "132 : 1"], ["Entraxe avec la tige", f"{nombre(F.C)} mm, réglable"], ["Inclinaison des dents", f"{nombre(math.degrees(F.GAMMA), 1)}°, hélice à droite"], ["Forme des dents", "roue creuse"],
                         ["Angle de flanc", "15°"], ["Jeu entre dents et filet", "0,30 mm"], ["Dents taillées", angle]]


def dents(roue, z, a0=0.0):
    """Quelques vraies dents autour de l'angle a0, dans la moitié z' <= z de la roue : pour le détail."""
    b = cq.Workplane("XY").box(9.0, 11, 40).translate((F.RT - 3.2, 0, z)).rotate((0, 0, 0), (0, 0, 1), a0)
    return [s for x in roue for s in x.intersect(b.val()).Solids()]


def couronne(dos):
    zs, zh = F.Z_SOCLE, F.ZA + F.E_SECT / 2
    p = [s.translate(cq.Vector(0, 0, -zs)) for s in sans_dents(F.p_couronne)]
    e, d = zh - zs, 42 + G.AJ["roulement"]
    f = Feuille(dos, "TS-14", "Couronne d'azimut", "1:1", "PETG, 100 %", masse("Couronne_Azimut"), "1", modele="Couronne_Azimut",
                notes=["Denture représentée selon l'ISO 2203 ; forme exacte dans le modèle 3D (enveloppe du filet de la tige).", "Essayer d'abord la tige sur le morceau de couronne de l'éprouvette. Imprimer dents dans le plan du plateau, 100 %."])
    a = f.vue(Projection(p, "droite", coupe=0), 105, 240, (0, e / 2), nom="A-A")
    a.axe(0, 0, 0, e, 5)
    for s in (-1, 1):
        a.axe(s * F.RP, 0, s * F.RP, e, 3)
        a.axe(s * 27, 0, s * 27, F.Z_VOILE - zs, 3)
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
    h.dia(F.TROUS_COURONNE[0], 3.5, 30, 62, pre="6 × ", plus=["fraisés pour vis M3 à tête fraisée", "également répartis sur Ø54"])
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
    p, yb = piece("Potence", dz=-F.ZP[0]), F.Y_POT
    f = Feuille(dos, "TS-15", "Potence", "1:1", "PETG, 40 %", masse("Potence"), "1", modele="Potence",
                notes=["Le tenon 40 × 20 reçoit le berceau d'azimut, qui coulisse dessus pour régler le jeu de la denture.", "Imprimer à plat, posée sur la face A."])
    a = f.vue(Projection(p, "droite", coupe=0), 118, 192, ((yb + 20) / 2, 12), nom=("A-A", 211))
    a.axe(0, 0, 0, 24, 5)
    a.v(0, 24, 2, "droite")
    a.v(0, 20, 1, "gauche", ctrl=("Épaisseur du tenon",))
    a.v(14, 24, 1, "droite", dehors="g")
    a.h(-F.D_CABLES / 2, F.D_CABLES / 2, 1, "bas", pre="Ø")
    a.ref(-50, 0, "A", 0, -1, L=2)
    a.geo(-82, 20, 8, 9, [("parallelisme", "0,2", "A")], "Dessus du tenon")
    h = f.vue(Projection(p, LONG), 118, 118, ((yb + 20) / 2, 0))
    h.trace_coupe("A", v=0, sens=1, ext=(31, 26))
    h.croix((0, 0), F.D_CABLES)
    ym = [-F.C + v for v in F.V_M5]
    for x in (-10, 10):
        for y in ym:
            h.croix((y, x), 5.6, 1.5)
    for x, y in F.TROUS_COEUR:
        h.croix((y, x), 5.6, 1.5)
    h.h(yb, 20, 3, "bas")
    h.h(-24, 20, 1, "bas", decal=-11)
    h.h(ym[0], 0, 2, "bas", vb=0, decal=-12)
    h.h(ym[0], ym[1], 1, "haut", va=10, vb=10, ctrl=("Entraxe des vis du berceau",))
    h.h(-13, 13, 1, "haut", va=13, vb=13)
    h.v(-20, 20, 1, "gauche", ctrl=("Largeur du tenon",))
    h.v(-10, 10, 2, "gauche", ua=ym[0], ub=ym[0])
    h.v(-13, 13, 1, "droite", ua=13, ub=13)
    h.v(-6, 6, 2, "droite", ua=20, ub=20)
    h.dia((ym[1], 10), 5.6, 50, 20, pre="8 × ")
    c = f.vue(Projection(p, LONG_B), 118, 247, ((yb + 20) / 2, 0), nom=("C", 270))
    a.fleche_vue("C", -80, 0, 0, -1, 12)
    c.note(ym[1], 10 + 8.25 / 2, ["4 logements d'écrou M5", "8,25 sur plats, profondeur 6"], 92, 12, ctrl=("Logement des écrous M5, sur plats", None, "8,25"))
    c.note(-30, -2.4, ["rainure du capteur Hall", "largeur 4,8, profondeur 2,2"], 62, -10)
    f.vue(Projection(p, "iso"), 320, 150)
    f.fermer()


def eclisse(dos):
    p = piece("Eclisse", dz=-F.ZP[1])
    f = Feuille(dos, "TS-16", "Éclisse", "1:1", "PETG, 40 %", masse("Eclisse"), "1", modele="Eclisse")
    a = f.vue(Projection(p, "face", coupe=11), 125, 235, (0, 2.5), nom="A-A")
    a.v(0, 5, 1, "droite", ctrl=("Épaisseur",))
    for x in (-62, -32, 32, 62):
        a.axe(x, 0, x, 5, 3)
    h = f.vue(Projection(p, "dessus"), 125, 165, (0, 0))
    h.trace_coupe("A", v=-11, sens=1, ext=(22, 18))
    h.croix((0, 0), 40)
    for x, y in F.TROUS_COEUR + F.TROUS_PIED + F.TROUS_BOUT:
        h.croix((x, y), 11, 1)
    h.h(-13, 13, 1, "bas", va=-13, vb=-13)
    h.h(-32, 32, 2, "bas", va=-11, vb=-11)
    h.h(-62, 62, 3, "bas", va=-11, vb=-11, ctrl=("Entraxe des trous de bout",))
    h.h(-75, 75, 4, "bas")
    h.v(-20, 20, 2, "gauche")
    h.v(-11, 11, 1, "gauche", ua=-62, ub=-62)
    h.v(-13, 13, 1, "droite", ua=13, ub=13)
    h.dia((32, 11), 5.6, 60, 24, pre="12 × ", plus=["fraisés Ø11 à 90° pour vis M5 à tête fraisée"])
    h.rayon((70, 15), 5, 45, 8, pre="4 × ")
    f.vue(Projection(p, "iso"), 330, 170, ech=0.8)
    f.fermer()


def _bras(dos, sg):
    nom, x0 = ("Bras_Droit", 20.3) if sg > 0 else ("Bras_Gauche", -20.3)
    p, zb = piece(nom, dx=-x0, dz=-F.ZP[0]), F.ZP[0]
    xe, xc = (F.XD + 10 - x0) if sg > 0 else (F.XG - 10 - x0), 0
    xc = xe - sg * 20
    zm = [F.ZT + z - zb for z in F.Z_M5] + ([F.ZT - F.C + v - zb for v in F.V_M5] if sg > 0 else [])
    f = Feuille(dos, "TS-17" if sg > 0 else "TS-18", "Bras droit" if sg > 0 else "Bras gauche", "1:2", "PETG, 40 %", masse(nom), "1", modele=nom,
                notes=["Imprimer couché sur le grand côté : les couches restent dans le plan des efforts."] + (["Les 4 trous du bas portent le berceau d'élévation, ceux du haut le palier."] if sg > 0 else ["Le bras gauche ne porte que le palier."]))
    a = f.vue(Projection(p, "face"), 118, 190, (xe / 2, 100), ech=0.5)
    base = "gauche" if sg < 0 else "droite"
    autre = "droite" if sg < 0 else "gauche"
    a.v(0, 200, 4.6, base)
    a.v(0, 24, 1, autre)
    a.h(0, xe, 2, "bas")
    a.h(xc, xe, 1, "haut", ctrl=("Épaisseur du tenon",))
    a.h(0, sg * 11.7, 1, "bas", libre=True, va=0, vb=0, dehors="g" if sg > 0 else "d")
    a.h(sg * 11.7, sg * 41.7, 1, "bas", libre=True, va=0, vb=0)
    for x in (11.7, 41.7):
        a.axe(sg * x, 0, sg * x, 29, 3)
    for z in zm:
        a.axe(xc, z, xe, z, 3)
    a.v(0, 29, 2, autre, ub=sg * 60)
    a.ref(sg * 104, 0, "A", 0, -1)
    a.geo(xe, 60, sg * 5, -10, [("perpendicularite", "0,3", "A")], "Face extérieure du bras")
    g = f.vue(Projection(p, "gauche" if sg > 0 else "droite"), 248, 190, (0, 100), ech=0.5, nom=("C", 262))
    a.fleche_vue("C", xc, 150, -sg, 0, 14)
    g.axe(0, 0, 0, 200, 5)
    for z in zm:
        for y in (-10, 10):
            g.croix((y, z), 5.6, 1.5)
    g.h(-20, 20, 1, "bas", ctrl=("Largeur du bras",))
    g.h(-10, 10, 1, "haut", va=zm[0], vb=zm[0])
    for i, z in enumerate(sorted(zm, reverse=True)):
        g.v(0, z, i + 1, "gauche", ua=-20, ub=-10, ctrl=("Hauteur des vis " + ("du palier" if i < 2 else "du berceau"),) if i in (0, 2) else None)
    g.note(10, zm[1] - 8.25 / 2 / math.cos(math.radians(30)) + 0.2, [f"{2 * len(zm)} logements d'écrou M5", "8,25 sur plats, profondeur 6", f"{2 * len(zm)} × Ø5,6 traversants"], 14, -10)
    b = f.vue(Projection(p, "dessous"), 118, 265, (xe / 2, 0), ech=0.5, nom=("D", 277.5))
    a.fleche_vue("D", sg * 130, 0, 0, -1, 9)
    for x in (11.7, 41.7):
        for y in (-11, 11):
            b.croix((sg * x, y), 5.6, 1.5)
    b.v(-11, 11, 1, autre, ua=sg * 11.7, ub=sg * 11.7, ctrl=("Entraxe des trous du pied",))
    b.note(sg * 41.7, 11, ["2 logements d'écrou M5", "8,25 sur plats, profondeur 9,6"], 62 if sg > 0 else -58, 1)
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
                notes=[LOGEMENT, "Imprimer sur la face extérieure, logement du 608 vers le haut, 100 % de remplissage."])
    x0, x1 = -10.5, 15.1
    v = f.vue(Projection(p, "droite"), 100, 190, (0, 0))
    v.croix((0, 0), 25)
    for y in (-10, 10):
        for z in F.Z_M5:
            v.croix((y, z), 5.6, 1.5)
    v.trace_coupe("A", u=0, sens=1, ext=(28, 9))
    v.trace_coupe("B", v=-33, sens=1, ext=(26, 19))
    v.h(-10, 10, 1, "bas", geo=None)
    v.h(-25.2, 25.2, 2, "bas")
    v.v(-25, -40, 1, "gauche", ua=-10, ub=-10)
    v.v(0, -25, 2, "gauche", ub=-10)
    v.v(0, -F.Z_JUPE, 1, "droite", decal=-4)
    v.v(0, F.R_DOIGT + 5, 1, "droite", decal=7)
    v.dia((10, -25), 5.6, 12, 30, pre="4 × ")
    v.dia((0, 0), 25.0, 25, 34, ctrl=("Lamage de la rondelle M8",))
    a = f.vue(Projection(p, "face", coupe=0), 230, 190, (0, 0), nom="A-A")
    a.axe(x0 - 10, 0, x1, 0)
    a.v(-F.D608 / 2, F.D608 / 2, 2, "gauche", pre="Ø", ctrl=("Logement du 608", None, None, EPROUVETTE), dec=2, geo=[("perpendicularite", "Ø0,2", "A")])
    a.h(x0, x0 + 7.1, 1, "bas")
    a.h(x0, x1, 2, "bas")
    a.ref(10.1, -40, "A", -1, 0, L=2)
    b = f.vue(Projection(p, "dessus", coupe=-33), 340, 215, (0, 0), nom="B-B")
    b.v(-20.15, 20.15, 1, "gauche", ctrl=("Largeur de la glissière",))
    b.v(-25.2, 25.2, 2, "gauche")
    f.vue(Projection(p, "iso"), 370, 120, ech=0.6)
    f.fermer()


def berceau(dos):
    p, xm = piece("Berceau"), F.U_MOT
    f = Feuille(dos, "TS-19", "Berceau du moteur", "1:1", "PETG, 100 %", masse("Berceau"), "2", modele="Berceau_x2",
                notes=[LOGEMENT, "Le même berceau sert aux deux axes. Imprimer couché sur la face extérieure, 100 % de remplissage.", "Trous horizontaux à l'impression : en goutte, pointe vers le haut du plateau."])
    a = f.vue(Projection(p, "face", coupe=0), 118, 228, (-14.2, 9), nom=("A-A", 268))
    a.axe(xm, 0, F.U1, 0, 5)
    for s in (-1, 1):
        a.v(-F.D6800 / 2, F.D6800 / 2, 1 if s > 0 else 2, "droite" if s > 0 else "gauche", ua=s * F.U0, ub=s * F.U0, pre="Ø", dec=2,
            ctrl=("Logement du 6800 côté " + ("libre" if s > 0 else "moteur"), None, None, EPROUVETTE), geo=[("coaxialite", "Ø0,2", "A")] if s > 0 else None, ref="A" if s < 0 else None, libre=True, dehors="g" if s > 0 else None)
    a.h(-F.U0, F.U0, 1, "bas", va=-9.5, vb=-9.5, ctrl=("Écart entre les fonds de joue",), libre=True)
    a.h(xm, F.U1, 2, "bas")
    a.v(0, F.W_EXT - 5, 2, "droite", ub=20.15, ctrl=("De l'axe de la tige à la face d'appui",), libre=True)
    a.h(-20.15, 20.15, 1, "haut", va=20, vb=20, dec=2, ctrl=("Largeur de la glissière",))
    a.geo(-14, F.W_EXT - 5, 4, -11, [("parallelisme", "0,2", "A")], "Face d'appui du berceau")
    h = f.vue(Projection(p, "dessus"), 118, 120, (-14.2, 0))
    h.trace_coupe("A", v=0, sens=1, ext=(24, 27))
    for x in (-10, 10):
        h.axe(x, F.V_M5[0], x, F.V_M5[1], 6)
        for y in F.V_M5:
            h.axe(x, y, x, y, 5)
    h.h(-10, 10, 1, "haut", va=7, vb=7, libre=True)
    h.v(F.V_M5[0], F.V_M5[1], 2, "droite", ua=10, ub=10, libre=True, ctrl=("Entraxe des vis M5",))
    h.v(-25, 22.5, 1, "gauche", ub=xm, libre=True)
    h.v(-25, 15.5, 1, "droite")
    h.note(10 + 2.8, 7, ["4 lumières Ø5,6", "réglage ± 1 mm vers la roue"], 14, 26)
    g = f.vue(Projection(p, "gauche"), 268, 228, (0, 9), nom=("C", 268))
    a.fleche_vue("C", xm, 20, -1, 0, 12)
    m = G.MOT_28
    g.axe(0, F.W_INT, 0, F.W_EXT, 4)
    for s in (-1, 1):
        g.croix((s * m["entraxe"] / 2, m["decal"]), 3.5, 2)
    g.h(-m["entraxe"] / 2, m["entraxe"] / 2, 1, "bas", va=m["decal"], vb=m["decal"], ctrl=("Entraxe des vis du moteur",))
    g.v(0, m["decal"], 1, "droite", ua=0, ub=-m["entraxe"] / 2, dehors="d", libre=True)
    g.dia((0, 0), m["boss_d"] + 0.6, 215, 26, geo=[("coaxialite", "Ø0,3", "A")], plus=["en goutte"], vers=-1, ctrl=("Trou du bossage du moteur",))
    g.dia((m["entraxe"] / 2, m["decal"]), 3.5, 35, 14, pre="2 × ")
    f.vue(Projection(p, ((-1, -1, -0.9), (1, -1, 0))), 345, 140, ech=0.7)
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
    trous = [(y0 + y, z0 + z) for y in F.Y_FERR for z in F.Z_FERR]
    for q in trous:
        v.croix(q, 6.3, 1)
    v.trace_coupe("A", u=0, sens=-1, ext=(9, 29))
    v.note(F.RT * math.cos(math.radians(-45)), F.RT * math.sin(math.radians(-45)), ["R" + nombre(F.RT, 1)], 9, -9, ctrl=("Rayon de tête du secteur",))
    v.h(trous[0][0], trous[2][0], 1, "haut", va=trous[1][1], vb=trous[3][1], ctrl=("Entraxe des vis du cadre (long)",))
    v.v(trous[0][1], trous[1][1], 1, "gauche", ua=trous[0][0], ub=trous[1][0], ctrl=("Entraxe des vis du cadre (court)",))
    v.h(0, trous[2][0], 2, "haut", va=0, vb=trous[3][1], dehors="d")
    v.v(0, trous[0][1], 2, "gauche", ua=0, ub=trous[0][0])
    v.dia(trous[0], 6.3, 218, 48, pre="4 × ", plus=["trous Ø3,5 pour vis M3"])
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
    trous = [(-(y0 + y), z0 + z) for y in reversed(F.Y_FERR) for z in F.Z_FERR]
    for q in trous:
        v.croix(q, 6.3, 1)
    v.trace_coupe("A", u=0, sens=1, ext=(20, 24))
    v.h(trous[0][0], trous[2][0], 1, "haut", va=trous[1][1], vb=trous[3][1], ctrl=("Entraxe des vis du cadre (long)",))
    v.v(trous[2][1], trous[3][1], 1, "droite", ua=trous[2][0], ub=trous[3][0], ctrl=("Entraxe des vis du cadre (court)",))
    v.h(trous[0][0], 0, 1, "bas", va=trous[0][1], vb=0)
    v.v(0, trous[2][1], 2, "droite", ua=0, ub=trous[2][0])
    v.v(z0 - 14.5, z0 + 14.5, 1, "gauche", libre=True)
    v.h(-(y0 + 22), -(y0 - 22), 2, "bas", libre=True, decal=-9)
    v.dia(trous[3], 6.3, 62, 36, pre="4 × ", plus=["trous Ø3,5 pour vis M3"])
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


def tige(dos):
    L = F.BOUTS_TIGE[1] - F.BOUTS_TIGE[0]
    t = cq.Workplane("YZ").circle(5).extrude(L).faces("<X or >X").chamfer(1.0)
    f = Feuille(dos, "TS-23", "Tige filetée", "1:1", "Acier, tige trapézoïdale", "55 g environ", "2", modele="article du commerce", tolerances=False,
                notes=["Cotes en mm. Sans indication : ± 0,3 mm.", "Tige Tr10 × 3 à UN SEUL filet (pas 3, avance 3), filet à droite : avec deux filets, le panneau ne tiendrait plus moteur coupé.",
                       "Couper les deux morceaux dans une tige de 250 mm. Casser les angles à la lime : le 6800 et l'accouplement s'enfilent sans forcer.", "Dégraisser, puis graisse PTFE au montage."])
    f.tol_gen = "± 0,3"
    v = f.vue(Projection(t, "face"), 140, 205, (L / 2, 0))
    v.axe(0, 0, L, 0, 6)
    for s in (-1, 1):                                                # filetage : trait fin au fond du filet (ISO 6410)
        f.trait([v.S(0.6, s * F.RF_V), v.S(L - 0.6, s * F.RF_V)], 0.18)
    v.h(0, L, 1, "bas", tol="± 0,5", ctrl=("Longueur de la tige",))
    v.note(30, 5, ["Tr10 × 3", "1 filet, à droite"], 14, 16)
    v.v(-5, 5, 1, "gauche", pre="Ø", ua=1, ub=1, libre=True, ctrl=("Diamètre extérieur du filet",))
    v.note(L - 0.5, 4.5, ["2 chanfreins 1 × 45°"], 10, 12)
    g = f.vue(Projection(t, "gauche"), 235, 205, (0, 0))
    g.croix((0, 0), 10)
    x, y = g.S(0, 0)
    n = 60
    f.trait([(x + F.RF_V * math.cos(math.radians(a)), y + F.RF_V * math.sin(math.radians(a))) for a in [270 * i / n + 80 for i in range(n + 1)]], 0.18)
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
    for x in F.Y_FERR:
        for z in F.Z_FERR:
            v.croix((x, zc + z), 3.4, 1.5)
    v.axe(0, 0, 0, T, 5)
    v.h(-15, 15, 1, "haut", va=zc + 3, vb=zc + 3, ctrl=("Entraxe long des trous de ferrure",))
    v.h(-L / 2, L / 2, 2, "haut")
    v.v(0, zc - 7, 1, "droite", ub=15, ctrl=("Trou du bas, depuis le dos du cadre",), dehors="g")
    v.v(0, zc + 3, 2, "droite", ub=15)
    v.v(0, T, 3, "droite")
    v.dia((15, zc + 3), 3.4, 30, 26, pre="4 × ", plus=["sur chaque grand côté (8 en tout)"])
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
    yv, zv = G.CAPTEUR["vis_y"], G.CAPTEUR["z_vis"] - zb
    for y in (-yv, yv):
        g.croix((y, zv), 3.4, 1.5)
    g.h(-yv, yv, 1, "bas", va=zv, vb=zv, ctrl=("Entraxe des trous de l'équerre",))
    g.v(0, zv, 1, "gauche", ub=-yv)
    g.dia((yv, zv), 3.4, 35, 22, pre="2 × ")
    f.vue(Projection(p, "iso_b"), 335, 150, ech=0.25)
    f.fermer()


def support(dos):
    p = piece("Support_Fin_Course", dx=-(F.XD - 10), dy=25.3, dz=-F.ZT)
    f = Feuille(dos, "TS-25", "Support du fin de course", "1:1", "PETG, 40 %", masse("Support_Fin_Course"), "1", modele="Support_Fin_Course",
                notes=["Les deux lumières règlent le micro-rupteur : il doit basculer quand le panneau descend à −2°."])
    q = Projection(p, "gauche")
    b = q.boite
    v = f.vue(q, 125, 190, ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2))
    v.h(b[0], b[2], 1, "haut")
    v.v(b[1], b[3], 1, "gauche")
    pl, s = F.plan_fdc(), F.signe_fdc()
    c = [pl.toWorldCoords((x, s * (0.9 + F.SW[2] - 2.9))) for x in (-4.75, 4.75)]
    v.note(-(c[0].y + 25.3), c[0].z - F.ZT, ["2 lumières Ø2,3, réglage ± 1,5 mm", "entraxe 9,5 : micro-rupteur SPS75GCC ou KW12-3"], 26, -30, ctrl=("Entraxe des lumières du micro-rupteur", None, "9,5"))
    g = f.vue(Projection(p, "face"), 285, 190, (12, (b[1] + b[3]) / 2), nom=("C", 250))
    v.fleche_vue("C", 18, -32, 1, 0, 12)
    for z in (-21, -33):
        g.croix((16, z), 3.5, 2)
    g.v(-21, -33, 1, "droite", ua=16, ub=16, ctrl=("Entraxe des vis M3",))
    g.h(0, 24, 1, "bas")
    g.h(0, 5, 1, "haut", dehors="d")
    g.dia((16, -21), 3.5, 35, 20, pre="2 × ")
    f.vue(Projection(p, "iso_g"), 365, 150, ech=0.8)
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
    h = f.vue(Projection(p, "dessus"), 105, 125, (0, 0), ech=2)
    h.trace_coupe("A", v=y0, sens=1, ext=(9, 22))
    h.h(-16, 16, 1, "bas")
    h.v(-16, 16, 1, "gauche")
    h.note(x0 + 1.1, -y0 + 1.1, ["4 fenêtres 2,2 × 2,2", "contre les murs de la croix"], 34, -10, ctrl=("Fenêtres des photodiodes", None, "2,2 × 2,2"))
    c = f.vue(Projection(p, "dessous"), 270, 222, (0, 0), ech=2, nom=("C", 260))
    a.fleche_vue("C", 10, 0, 0, -1, 12)
    c.note(x0 + 2.85, -y0, ["4 logements 5,7 × 4,6", "photodiode BPW34"], 30, 14, ctrl=("Logement des photodiodes", None, "5,7 × 4,6"))
    c.croix((0, 0), 32, 3)
    for x in (-k["vis_x"], k["vis_x"]):
        c.croix((x, 0), 4, 1)
    c.h(-k["vis_x"], k["vis_x"], 1, "bas", va=0, vb=0, ctrl=("Entraxe des inserts",))
    c.dia((k["vis_x"], 0), 4, 330, 30, pre="2 × ", plus=["profondeur 6,5, insert M3 long"])
    f.vue(Projection(p, "iso"), 350, 145, ech=1.2)
    f.fermer()


def capteur_support(dos):
    k = G.CAPTEUR
    dz, dx = k["corps"], G.X_CAPTEUR - G.P["pan_L"] / 2
    p = piece("Capteur_Solaire_Support", dx=dx, dz=dz)
    q = Projection(p, "face", coupe=0)
    b = q.boite
    f = Feuille(dos, "TS-27", "Capteur solaire, équerre", "2:1", "PETG, 40 %", masse("Capteur_Solaire_Support"), "1", modele="Capteur_Solaire_Support",
                notes=["Se visse sur le petit côté haut du cadre (2 vis M3 × 10, écrous dans le cadre)."])
    a = f.vue(q, 105, 225, ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), ech=2, nom=("A-A", 262))
    a.h(b[0], b[2], 2, "bas")
    a.v(b[1], b[3], 2, "gauche")
    a.h(b[0], b[0] + 4, 1, "bas", dehors="g")
    a.v(0, -4, 1, "droite", dehors="d")
    h = f.vue(Projection(p, "dessus"), 105, 135, ((b[0] + b[2]) / 2, 0), ech=2)
    h.trace_coupe("A", v=0, sens=1, ext=(24, 9))
    for x in (-k["vis_x"], k["vis_x"]):
        h.croix((dx + x, 0), 3.5, 1)
    h.h(dx - k["vis_x"], dx + k["vis_x"], 1, "bas", va=0, vb=0, ctrl=("Entraxe des vis du boîtier",))
    h.v(-16, 16, 1, "gauche")
    h.dia((dx + k["vis_x"], 0), 3.5, 40, 26, pre="2 × ")
    h.note(dx + 8, -6, ["passage des fils 16 × 16"], 34, -12)
    g = f.vue(Projection(p, "gauche"), 265, 225, (0, (b[1] + b[3]) / 2), ech=2, nom=("C", 262))
    a.fleche_vue("C", b[0], -12, -1, 0, 9)
    zv = k["z_vis"] - k["z"] + dz
    for y in (-k["vis_y"], k["vis_y"]):
        g.croix((y, zv), 3.5, 1)
    g.h(-k["vis_y"], k["vis_y"], 1, "bas", va=zv, vb=zv, ctrl=("Entraxe des vis du cadre",))
    g.v(zv, 0, 1, "droite", ua=k["vis_y"])
    g.dia((k["vis_y"], zv), 3.5, 320, 24, pre="2 × ", plus=["en goutte"])
    f.vue(Projection(p, "iso_b"), 345, 145, ech=1.4)
    f.fermer()


# ------------------------------------------------------------------------------------------------ ensembles et nomenclature
VISSERIE = ("Vis_", "Ecrou_", "Insert_", "Rondelle_", "Cale_", "Goupille")
ENTIERES = VISSERIE + ("Tige_Tr10", "Accouplement", "Bague_Arret", "Moteur_", "Photodiode", "Micro_Rupteur")


def ensemble(el, az=0.0, visserie=True):
    """[(nom, solides)] de la tête à cette position, avec des roues sans dents et des tiges lisses (représentation normalisée)."""
    garde = dict(G.PARTS)
    simple = dict(Couronne_Azimut=sans_dents(F.p_couronne), Ferrure_Secteur=sans_dents(F.p_ferrure_secteur),
                  Tige_Tr10=[cq.Workplane("YZ").workplane(offset=F.BOUTS_TIGE[0]).circle(5).extrude(F.BOUTS_TIGE[1] - F.BOUTS_TIGE[0]).val()])
    for n, s in simple.items():
        G.PARTS[n] = (cq.Workplane().add(cq.Compound.makeCompound(s)), *garde[n][1:])
    try:
        plat = G.flatten(F.assembler(el, az, visserie=visserie))
    finally:
        G.PARTS.clear()
        G.PARTS.update(garde)
    return [(n.split("/")[-1], [x for x in s.Solids()]) for n, s in plat]


def separer(E, coupees=()):
    """Pièces coupées et pièces laissées entières ; coupees : exceptions (une tige coupée en travers, par exemple)."""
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


BASCULE = ("Cadre", "Lamine", "Cellules", "Boite_Jonction", "Capteur_Solaire", "Photodiode", "Ferrure", "Vis_CHC_M3x12", "Ecrou_M3_ferrure", "Ecrou_M3_Capteur", "Vis_CHC_M3x10_capteur", "Insert_M3_L_capteur",
           "Vis_H_M8", "Cale_8x14", "Rondelle_Large", "Ecrou_Frein")


def vues_exterieures(dos):
    E = [q for q in ensemble(40.0) if not q[0].startswith("Cellules")]
    tout = [x for _n, S in E for x in S]
    ech, zb = 0.2, F.Z_COLL
    fixe = [x.BoundingBox() for n, S in E if not n.startswith(BASCULE) for x in S]             # la structure, sans ce qui bascule avec le panneau
    y0, y1, zh = min(b.ymin for b in fixe), max(b.ymax for b in fixe), max(b.zmax for b in fixe)
    f = Feuille(dos, "TS-01", "Tête du tracker, vues extérieures", "1:5", "voir nomenclature", "3,1 kg avec le panneau", "1", type_doc="Plan d'ensemble", modele="Tete_Rotative_Fourche", tolerances=False,
                notes=["Panneau dessiné à 40° d'élévation, azimut 0°. Repères : voir TS-02 à TS-06.", "Cotes d'encombrement : la structure, sans le panneau ni ce qui bascule avec lui. Limite du cahier des charges : 350 mm sur chaque dimension.",
                       "Le trépied, sous la tête, n'est pas compté dans cet encombrement."])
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
    a, b = separer(ensemble(90.0), ("Tige_Tr10_Elevation",))
    f = Feuille(dos, "TS-02", "Coupe A-A par les deux axes", "1:2", "voir nomenclature", "3,1 kg avec le panneau", "1", type_doc="Plan d'ensemble", modele="Tete_Rotative_Fourche", tolerances=False,
                notes=["Panneau à plat (élévation 90°), azimut 0°. Repères : nomenclature TS-06.", "Aligner les deux 608 en faisant coulisser les paliers, puis serrer les vis M5.",
                       "Référence A : axe commun des deux 6806 (azimut). À contrôler au montage aussi : les deux 608 coaxiaux à Ø0,2 près."])
    v = f.vue(Projection(a, "face", coupe=0, entieres=b), 142, 150, (0, 185), ech=0.5, nom=("A-A", 250))
    v.trace_coupe("B", u=0, sens=-1, ext=(9, 3))
    v.geo(66, F.ZT, 0, 28, [("perpendicularite", "Ø0,5", "A")], "Axe d'élévation")
    v.axe(-170, F.ZT, 181, F.ZT, 6)
    for n, u, z, x, y in [(1, -14, 1, 40, 62), (17, 14, 1, 206, 62), (2, -29.5, 30, 28, 78), (24, -18, 61, 40, 94), (3, -50, 67, 28, 108), (4, -40, 76.5, 40, 122), (9, -120, 95, 28, 138), (31, -146, F.ZT, 28, 214), (11, -152, 322, 40, 236), (13, -132, 286, 28, 186), (20, -60, 304.8, 100, 236),
                          (5, 14, 23, 246, 92), (39, 11.15, 50, 258, 104), (6, 15, 95, 246, 117), (7, 30, 108.5, 258, 130), (8, 140, 96, 246, 144), (10, 131, 232, 258, 160), (22, 144, F.ZT - F.C, 246, 175), (12, 138, 262, 258, 190), (30, 143, F.ZT, 246, 206),
                          (25, 153.5, 307, 258, 221), (32, 170, F.ZT, 246, 236)]:
        v.bulle(u, z, n, x, y)
    f.fermer()


def axe_azimut(dos):
    pieds = tuple(f"Vis_FHC_M5x40_{i}" for i in range(4, 8)) + tuple(f"Ecrou_M5_base_{i}" for i in range(4, 8))              # boulons des bras, absents ici
    E = [q for q in ensemble(90.0) if not q[0].startswith(BASCULE + pieds + ("Bras", "Palier", "Support", "Micro", "Roulement_608", "Vis_FHC_M5x25", "Ecrou_M5_bout", "Vis_CHC_M3x8", "Insert_M3_C_fdc"))
         and "Elevation" not in q[0] and "palier" not in q[0]]
    a, b = separer(E, ("Tige_Tr10_Azimut", "Bague_Arret"))
    f = Feuille(dos, "TS-03", "Axe d'azimut, coupe B-B", "1:1", "voir nomenclature", "", "1", type_doc="Plan de sous-ensemble", modele="Tete_Rotative_Fourche", tolerances=False,
                notes=["Bras et panneau non représentés. Repères : nomenclature TS-06.", "Les bagues extérieures des 6806 sont fixes dans le socle, les bagues intérieures tournent avec le moyeu.",
                       "La poussée du vent est reprise par les deux 6806, écartés de 32 mm entre appuis.", "Régler le jeu de la denture en faisant coulisser le berceau sur la potence (0,15 mm de papier)."])
    zb = F.Z_COLL
    v = f.vue(Projection(a, "droite", coupe=0, entieres=b), 150, 190, (-20, 54), nom=("B-B", 262))
    v.axe(0, zb, 0, 111, 9)
    d = 42 + G.AJ["roulement"]
    v.v(F.Z_BAS, 58, 1, "droite", ua=d / 2, ub=d / 2, libre=True, ctrl=("Écart entre les appuis des 6806", None, None, "± 0,3"))
    v.h(-F.C, 0, 1, "haut", va=F.ZA, vb=111, libre=True, ctrl=("Entraxe de la tige et de la couronne", None, None, "réglé au montage"))
    v.v(zb, 111, 2, "droite", libre=True)
    v.trace_coupe("C", u=-F.C, sens=1, ext=(6, 26))
    for n, u, z, X, Y in [(1, -14, 4, 60, 124), (17, 14, 4, 216, 113), (2, -29.5, 40, 48, 144), (24, -18, 29.5, 60, 160), (39, -11.15, 45, 48, 176), (3, -45, 67, 36, 192), (44, -27, 66, 48, 206), (22, -F.C, F.ZA, 36, 222), (10, -F.C - 5, 105, 48, 238), (36, -84.4, 109, 36, 253),
                          (6, -45, 92, 88, 262), (4, 44, 77, 266, 222), (7, 17, 108.5, 266, 246), (5, 14, 23, 266, 138)]:
        v.bulle(u, z, n, X, Y)
    f.vue(Projection([x for n, S in E for x in S], "iso"), 345, 165, ech=0.55)
    f.fermer()


def axe_elevation(dos):
    E = [q for q in ensemble(90.0) if not q[0].startswith(("Cellules", "Boite", "Lamine", "Capteur", "Photodiode", "Micro", "Support", "Socle", "Moyeu", "Couronne"))]
    f = Feuille(dos, "TS-04", "Axe d'élévation, détail de la coupe A-A", "1:1", "voir nomenclature", "", "1", type_doc="Plan de sous-ensemble", modele="Tete_Rotative_Fourche", tolerances=False,
                notes=["Panneau à plat. Repères : nomenclature TS-06.", "Seule la bague intérieure du 608 est serrée : le panneau tourne librement.", "La tête de chaque vis M8 est prise entre la ferrure et le cadre : elle ne peut ni tourner ni sortir."])
    bas = 214.0
    for sg, X, nom in ((-1, 95, "Côté gauche"), (1, 265, "Côté droit (moteur)")):
        x = (100, 185) if sg > 0 else (-175, -100)
        a, b = separer(restreindre(E, x=x, z=(bas, 345)), ("Tige_Tr10_Elevation",))
        p = Projection(a, "face", coupe=0, entieres=b)
        effacer_bord(p, v=(bas,))
        effacer_bord(p, u=x)
        v = f.vue(p, X, 175, ((x[0] + x[1]) / 2, 275), nom=(nom, 258))
        v.axe(sg * 112, F.ZT, sg * (181 if sg > 0 else 170), F.ZT, 6)
        rupture(v, *((150.5, 170.5) if sg > 0 else (-160, -140)), bas)
        if sg > 0:
            v.v(F.ZT - F.C, F.ZT, 1, "droite", ua=144, ub=181, libre=True, ctrl=("Entraxe de la tige et du secteur", None, None, "réglé au montage"))
            rep = [(20, 118, 306.3, 218, 226), (12, 131, 312, 230, 240), (30, 146, F.ZT, 330, 214), (25, 153.5, 307.5, 330, 228), (11, 168, 325, 318, 242), (29, 158.5, 304, 342, 202), (33, 161.5, 309, 342, 188), (32, 168, 302, 330, 176), (22, 144, F.ZT - F.C, 218, 130),
                   (8, 160, 240, 330, 130), (36, 178, 274, 330, 158), (10, 173, 235, 342, 144), (43, 122.0, 294.0, 206, 190), (45, 124, 284.4, 206, 176)]
        else:
            v.h(-160, -140, 1, "bas", libre=True, va=bas, vb=bas)
            rep = [(20, -118, 306.3, 135, 226), (13, -131, 311, 122, 240), (31, -146, F.ZT, 34, 214), (25, -146.5, 307.5, 46, 228), (11, -158, 325, 60, 242), (29, -148.5, 304, 34, 200), (32, -160, 302, 34, 184), (9, -150, 240, 34, 130), (36, -167, 274, 34, 160)]
        for n, u, z, X_, Y_ in rep:
            v.bulle(u, z, n, X_, Y_)
    f.fermer()


def bloc_moteur(dos):
    E = [q for q in ensemble(90.0) if "Azimut" in q[0] and not q[0].startswith("Couronne")] + garder(ensemble(90.0), "Potence")
    a, b = separer(E)
    f = Feuille(dos, "TS-05", "Bloc moteur, coupe par la tige", "1:1", "voir nomenclature", "", "2", type_doc="Plan de sous-ensemble", modele="Tete_Rotative_Fourche", tolerances=False,
                notes=["Dessiné sur la potence (azimut) ; le bloc d'élévation est le même, monté sur le bras droit.", "Les deux bagues d'arrêt retiennent la tige en long : les pousser contre leur 6800 sans serrer les roulements l'un contre l'autre.",
                       "La tige doit tourner d'une pichenette. Vis des bagues et de l'accouplement au frein-filet moyen.", "Repères : nomenclature TS-06."])
    v = f.vue(Projection(a, "face", coupe=F.C, entieres=b), 170, 205, (-20, F.ZA + 5), nom=("C-C", 268))
    v.axe(F.U_MOT - 25, F.ZA, F.U1, F.ZA, 6)
    v.h(F.BOUTS_TIGE[0], F.BOUTS_TIGE[1], 2, "bas", libre=True, va=F.ZA, vb=F.ZA)
    v.h(-F.U0, F.U0, 1, "bas", libre=True, va=F.ZA - 9.5, vb=F.ZA - 9.5)
    v.h(F.U_MOT, F.U_ACC, 3, "bas", libre=True, va=F.ZA, vb=F.ZA)
    v.v(F.ZA, F.ZA + F.W_EXT - 5, 2, "droite", libre=True, ua=F.U1, ub=20)
    for n, u, z, X, Y in [(21, -88, 88, 52, 236), (42, -72, 83.5, 66, 250), (23, -60, 82, 108, 256), (26, -42, 83.3, 130, 262), (27, -34, 82, 150, 250), (22, 5, 77, 262, 168), (10, 0, 104.6, 215, 250), (6, 10, 92, 236, 240), (28, 39.2, 82, 258, 246), (26, 42, 67.5, 262, 184)]:
        v.bulle(u, z, n, X, Y)
    f.vue(Projection([x for n, S in E if not n.startswith("Potence") for x in S], ((-1, -1, -0.9), (1, -1, 0))), 345, 150, ech=0.8)
    f.fermer()


def base_trepied(dos):
    """La base serrée sur le manchon du trépied : coupe par l'axe du serrage, coupe par les boulons, et le manchon seul avec ses cotes à mesurer."""
    def local(formes):
        return [s.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), -F.A_BASE) for s in formes]
    bas = garder(ensemble(90.0), "Fond_Socle", "Mors_Trepied", "Socle", "Moyeu", "Bague_Moyeu", "Roulement_6806_2", "Vis_CHC_M4", "Vis_CHC_M3x12_fond", "Insert_M3_L_fond", "Vis_CHC_M5x40", "Rondelle_M5", "Ecrou_M5_serrage")
    bas = [(n, local(S)) for n, S in restreindre(bas, z=(-30, 44))]
    pose = cq.Vector(0, 0, F.Z_COLL - TR.H_COLLERETTE)
    manchon = [s.translate(pose) for s in TR.p_manchon().vals()]
    corps = local([k for x in TR.p_corps().vals() for s in x.Solids() for k in s.translate(pose).intersect(G.box_span(-90, 90, -90, 90, -36, 0).val()).Solids()])
    a, b = separer(bas)
    f = Feuille(dos, "TS-07", "Base serrée sur le trépied", "1:1", "voir nomenclature", "", "1", type_doc="Plan de sous-ensemble", modele="Demo_Trepied", tolerances=False,
                notes=["Manchon du trépied : cotes relevées sur photos (± 0,3 mm), à mesurer au pied à coulisse avant d'imprimer le fond et le mors.",
                       "Poser la base sur la collerette, mors desserré, puis serrer les deux vis M5 en alternance : 0,8 N·m, clé de 4.", "Le mors tire le manchon contre le fond ; la collerette porte le poids. Repères : nomenclature TS-06."])
    manchon = [k for s in manchon for k in s.intersect(G.box_span(-90, 90, -90, 90, -42, 20).val()).Solids()]
    v = f.vue(Projection(a + manchon + corps, "droite", coupe=0, entieres=b), 110, 205, (0, 6), nom=("A-A", 262))
    v.axe(0, -42, 0, 44, 5)
    v.v(F.Z_FOND, F.Z_BAS - F.EP_BAGUE - 4.0, 1, "gauche", libre=True, ua=-20, ub=-8, ctrl=("Passage des fils sous les vis M4", None, None, "≥ 6"))
    v.v(F.Z_COLL, F.Z_FOND, 1, "droite", libre=True, ua=31, ub=31)
    for n, u, z, x, y in [(1, 17, -4, 185, 196), (17, -18, 3, 40, 200), (2, 29.5, 34, 185, 252), (24, 18, 29, 185, 241.5), (5, -14, 23.5, 40, 239), (4, -10, 35, 40, 252), (39, 5.7, 19.5, 185, 231), (46, 26.2, 14.3, 185, 220), (43, 26.2, 3, 185, 209)]:
        v.bulle(u, z, n, x, y)
    v.note(-10, -2, ["manchon du trépied"], -34, -14)
    v.note(18.6, F.Z_COLL - 0.6, ["collerette"], 40, -9)
    v.note(-38, -23.2, ["corps du trépied"], -16, -11.5)
    h = f.vue(Projection(a + manchon, "dessus", coupe=F.ZM, entieres=b), 262, 215, (0, 0), nom=("B-B", 258))
    h.croix((0, 0), 62)
    h.h(-F.X_SERRE, F.X_SERRE, 1, "bas", libre=True, va=-31, vb=-31)
    for n, u, z, x, y in [(51, F.X_SERRE, 21.5, 318, 246), (52, F.X_SERRE + 3.6, F.Y_TETE + 0.5, 326, 234), (38, F.X_SERRE + 2.5, F.Y_ECROU - 3.5, 326, 200)]:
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


# (repère, désignation, matière ou norme, plan, quantité, débuts des noms à compter dans la CAO)
NOMENCLATURE = (
    ("Pièces imprimées", (
        (1, "Fond du socle", "PETG 100 %", "TS-11", 1, "Fond_Socle"), (2, "Socle", "PETG 40 %", "TS-10", 1, "Socle"), (3, "Couronne d'azimut", "PETG 100 %", "TS-14", 1, "Couronne_Azimut"),
        (4, "Moyeu tournant", "PETG 40 %", "TS-12", 1, "Moyeu"), (5, "Bague du moyeu", "PETG 40 %", "TS-13", 1, "Bague_Moyeu"), (6, "Potence", "PETG 40 %", "TS-15", 1, "Potence"),
        (7, "Éclisse", "PETG 40 %", "TS-16", 1, "Eclisse"), (8, "Bras droit", "PETG 40 %", "TS-17", 1, "Bras_Droit"), (9, "Bras gauche", "PETG 40 %", "TS-18", 1, "Bras_Gauche"),
        (10, "Berceau du moteur", "PETG 100 %", "TS-19", 2, "Berceau_"), (11, "Palier de l'axe d'élévation", "PETG 100 %", "TS-20", 2, "Palier_Axe"),
        (12, "Ferrure droite et secteur d'élévation", "PETG 100 %", "TS-21", 1, "Ferrure_Secteur"), (13, "Ferrure gauche", "PETG 100 %", "TS-22", 1, "Ferrure_Gauche"),
        (14, "Support du fin de course", "PETG 40 %", "TS-25", 1, "Support_Fin_Course"), (15, "Capteur solaire, boîtier", "PETG noir 100 %", "TS-26", 1, "Capteur_Solaire_Boitier"),
        (16, "Capteur solaire, équerre", "PETG 40 %", "TS-27", 1, "Capteur_Solaire_Support"), (17, "Mors du trépied", "PETG 100 %", "TS-28", 1, "Mors_Trepied"))),
    ("Moteurs, transmission, roulements", (
        (20, "Panneau solaire SOL10P, 10 W, percé", "Velleman, fourni", "TS-24", 1, "Cadre_Panneau"), (21, "Moteur pas à pas 28BYJ-48, 12 V", "réducteur 63,68 : 1", "", 2, "Moteur_"),
        (22, "Tige Tr10 × 3, 1 filet, longueur 105", "acier", "TS-23", 2, "Tige_Tr10"), (23, "Accouplement flexible 5 × 10, Ø20 × 25", "aluminium", "", 2, "Accouplement"),
        (24, "Roulement 6806ZZ, 30 × 42 × 7", "ISO 15", "", 2, "Roulement_6806"), (25, "Roulement 608ZZ, 8 × 22 × 7", "ISO 15", "", 2, "Roulement_608"),
        (26, "Roulement 6800ZZ, 10 × 19 × 5", "ISO 15", "", 4, "Roulement_6800"), (27, "Bague d'arrêt Ø10", "DIN 705 A", "", 4, "Bague_Arret"))),
    ("Rondelles et cales", (
        (28, "Rondelle de calage 10 × 16 × 0,5", "DIN 988", "", 4, "Cale_10x16"), (29, "Rondelle de calage 8 × 14 × 1", "DIN 988", "", 8, "Cale_8x14"),
        (33, "Rondelle large M8", "DIN 9021", "", 2, "Rondelle_Large_M8"), (37, "Rondelle large M5", "DIN 9021", "", 16, "Vis_M5x25"),
        (52, "Rondelle M5, 10 × 1", "ISO 7089", "", 4, "Rondelle_M5"))),
    ("Vis, écrous, inserts", (
        (30, "Vis H M8 × 40", "ISO 4017", "", 1, "Vis_H_M8x40"), (31, "Vis H M8 × 30", "ISO 4017", "", 1, "Vis_H_M8x30"), (32, "Écrou frein M8", "DIN 985", "", 2, "Ecrou_Frein_M8"),
        (34, "Vis fraisée M5 × 40", "ISO 10642", "", 8, "Vis_FHC_M5x40"), (35, "Vis fraisée M5 × 25", "ISO 10642", "", 4, "Vis_FHC_M5x25"), (36, "Vis à tête bombée M5 × 25", "ISO 7380", "", 16, "Vis_M5x25"),
        (38, "Écrou frein M5", "DIN 985", "", 30, "Ecrou_M5"), (39, "Vis CHC M4 × 60", "ISO 4762", "", 4, "Vis_CHC_M4x60"), (40, "Écrou M4", "ISO 4032", "", 4, "Ecrou_M4"),
        (41, "Vis CHC M3 × 8", "ISO 4762", "", 2, "Vis_CHC_M3x8"), (42, "Vis CHC M3 × 10", "ISO 4762", "", 8, "Vis_CHC_M3x10"), (43, "Vis CHC M3 × 12", "ISO 4762", "", 11, "Vis_CHC_M3x12"),
        (44, "Vis fraisée M3 × 10", "ISO 10642", "", 6, "Vis_FHC_M3x10"), (45, "Écrou M3", "ISO 4032", "", 14, "Ecrou_M3"), (46, "Insert M3 long (5,7 mm)", "laiton, à chaud", "", 5, "Insert_M3_L"),
        (47, "Insert M3 court (3 mm)", "laiton, à chaud", "", 8, "Insert_M3_C"), (51, "Vis CHC M5 × 40", "ISO 4762", "", 2, "Vis_CHC_M5x40"))),
    ("Capteurs", (
        (48, "Micro-rupteur à levier, 2 vis M2 × 12 et écrous", "SPS75GCC ou KW12-3", "", 1, "Micro_Rupteur"), (49, "Aimant Ø5 × 2 et capteur Hall A3144", "origine d'azimut", "", 1, None),
        (50, "Photodiode BPW34", "capteur solaire", "", 4, "Photodiode"))))


def nomenclature(dos):
    noms = [n.split("/")[-1] for n, _s in G.flatten(F.assembler(40.0, 0.0))]
    f = Feuille(dos, "TS-06", "Nomenclature", "sans", "", "3,1 kg avec le panneau", "1", type_doc="Nomenclature", modele="Tete_Rotative_Fourche", tolerances=False,
                notes=["Quantités comptées sur l'assemblage 3D. L'électronique est dans le schéma électrique et la liste des composants.", "Achats : Liste-visserie.pdf et Liste-composants.md."])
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


FEUILLES = dict(vues_exterieures=vues_exterieures, coupe_ensemble=coupe_ensemble, axe_azimut=axe_azimut, axe_elevation=axe_elevation, bloc_moteur=bloc_moteur, nomenclature=nomenclature, base_trepied=base_trepied, socle=socle, fond=fond, mors=mors, moyeu=moyeu, bague=bague, couronne=couronne, potence=potence, eclisse=eclisse, bras_droit=bras_droit,
                bras_gauche=bras_gauche, berceau=berceau, palier=palier, ferrure_secteur=ferrure_secteur, ferrure_gauche=ferrure_gauche,
                tige=tige, cadre=cadre, support=support, capteur_boitier=capteur_boitier, capteur_support=capteur_support)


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
