#!/usr/bin/env python3
"""Croquis cotés des fiches d'interface (PNG à 300 points par pouce, à leur vraie taille sur la page).

Les pièces de la tête, le moteur, le panneau et les capteurs viennent de la CAO ; la batterie, le régulateur et le boîtier sont des boîtes aux cotes
de la liste des composants. Comme sur les plans, une cote est mesurée entre deux points du dessin : elle ne peut pas être fausse.

    python scripts/dossier_l3/croquis.py [nom ...]      (sortie : dossier_l3/ dans le dossier temporaire du système ; il faut poppler, « pdftoppm »)"""
import math
import os
import subprocess
import sys
from types import SimpleNamespace

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ICI, os.path.dirname(ICI)]
import cadquery as cq
import generate_fourche as F
import generate_tracker as G
import generate_trepied as TR
from generate_tracker import box_span
from mise_en_plan import FIN, MOYEN, Feuille, Projection
from plans import ensemble, garder, piece, restreindre
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from schemas import SORTIE

ALERTES = []


class Croquis(Feuille):
    """Une petite feuille sans cadre ni cartouche, enregistrée en image."""

    def __init__(self, nom, L, H):
        os.makedirs(SORTIE, exist_ok=True)
        self.fic = os.path.join(SORTIE, nom)
        self.L, self.H, self.X0, self.Y0, self.X1, self.Y1 = L, H, 0.0, 0.0, L, H
        self.c = canvas.Canvas(self.fic + ".pdf", pagesize=(L * mm, H * mm))
        self.dos = SimpleNamespace(c=self.c, alertes=ALERTES, controles=[])
        self.numero = self.titre = nom
        self.boites, self.traits, self.vues, self.nctrl, self.tol_gen = [], [], [], 0, ""

    def enregistrer(self):
        self.fermer()
        self.c.save()
        subprocess.run(["pdftoppm", "-r", "300", "-png", "-singlefile", self.fic + ".pdf", self.fic], check=True)
        return self.fic + ".png"

    def etiquette(self, x, y, t, h=2.8, ancre="c"):
        for i, l in enumerate(t.split("\n")):
            self.texte(x, y - 1.35 * h * i, l, h, ancre)


def boite(x, y, z):
    return box_span(0, x, 0, y, 0, z).val()


# ---------------------------------------------------------------------------- Énergie
def batterie():
    f = Croquis("batterie", 165, 70)
    b = boite(88, 70, 100)
    v = f.vue(Projection(b, "face"), 38, 38, ech=0.4)
    v.h(0, 88, 1, "bas")
    v.v(0, 100, 1, "gauche")
    f.etiquette(38, 64, "de face")
    for x, s in ((20, "+"), (68, "–")):
        f.texte(*v.S(x, 84), s, 4, "c")
    w = f.vue(Projection(b, "dessus"), 88, 38, ech=0.4)
    w.h(0, 88, 1, "bas")
    w.v(0, 70, 1, "droite")
    f.etiquette(88, 64, "de dessus")
    f.vue(Projection([boite(100, 70, 88)], "iso"), 139, 38, ech=0.26)
    f.etiquette(139, 64, "couchée dans le boîtier")
    f.etiquette(139, 11, "100 × 88 de face,\n70 en profondeur", 2.5)
    return f.enregistrer()


def regulateur():
    f = Croquis("regulateur", 165, 77)
    v = f.vue(Projection(boite(110, 25, 80), "face"), 48, 46, ech=0.5)
    v.h(0, 110, 1, "bas")
    v.v(0, 80, 1, "gauche")
    f.etiquette(48, 73, "de face")
    for i in range(6):                                                    # bornes à vis, en bas
        f.rond(*v.S(20 + 14 * i, 8), 1.6, FIN)
    f.etiquette(*v.S(55, 46), "6 bornes à vis : panneau,\nbatterie, sortie LOAD", 2.5)
    p = Projection([boite(110, 25, 80), box_span(-20, 130, -3, 0, -8, 88).val()], "droite", coupe=55)
    w = f.vue(p, 118, 46, (12.5, 40), ech=0.5)
    w.h(0, 25, 1, "bas", va=0, vb=0)
    w.h(0, 35, 2, "bas", va=0, vb=6, libre=True)
    a = [w.S(25 + 10 * math.sin(math.radians(t)), 6 - 14 * (1 - math.cos(math.radians(t)))) for t in range(0, 91, 6)]
    f.trait(a, 0.35)
    f.etiquette(118, 73, "sous la porte, en coupe")
    w.note(-1.5, 60, ["porte"], -14, 4)
    f.etiquette(147, 52, "35 mm avec\nla courbure\ndes fils", 2.5)
    return f.enregistrer()


def panneau():
    f = Croquis("panneau", 165, 82)
    zb, L, H, T = G.P["pan_back"], G.P["pan_L"], G.P["pan_H"], G.P["pan_T"]
    cadre_, boite_ = piece("Cadre_Panneau", dz=-zb), piece("Boite_Jonction", dz=-zb)
    v = f.vue(Projection(cadre_ + boite_, "dessous"), 60, 44, (0, 0), ech=0.24)
    v.h(-L / 2, L / 2, 1, "bas")
    v.v(-H / 2, H / 2, 1, "gauche")
    v.axe(0, -H / 2, 0, H / 2, 4)
    f.etiquette(60, 78, "vu de dos")
    f.etiquette(*v.S(8, 60), "axe d'élévation", 2.5, "g")
    f.etiquette(*v.S(38, -62), "boîte de jonction\net sortie du câble", 2.5, "g")
    f.vue(Projection(cadre_, "face"), 139, 60, (0, 15), ech=0.12)
    f.etiquette(139, 66, "grand côté : 4 trous Ø3,4", 2.5)
    d = f.vue(Projection(cadre_, "gauche"), 134, 38, (0, 15), ech=0.12)
    d.v(0, T, 1, "droite", dehors="d")
    f.etiquette(134, 44, "petit côté : 2 trous Ø3,4", 2.5)
    f.etiquette(139, 22, "positions des trous : plan TS-24", 2.5)
    return f.enregistrer()


def convertisseur():
    f = Croquis("convertisseur", 165, 58)
    b = boite(18, 5, 13)
    v = f.vue(Projection(b, "face"), 36, 32, ech=1.8)
    v.h(0, 18, 1, "bas")
    v.v(0, 13, 1, "gauche")
    f.etiquette(36, 52, "U1, de face")
    for u, w in ((1.6, 1.6), (16.4, 1.6), (1.6, 11.4), (16.4, 11.4)):
        f.rond(*v.S(u, w), 1.0, FIN)
    w = f.vue(Projection(b, "droite"), 76, 32, ech=1.8)
    w.h(0, 5, 1, "bas")
    f.etiquette(76, 52, "de côté")
    x = 98
    for t, y in (("12 V de la plaque (X1)", 42), ("U1 : 5,0 V", 30), ("ESP32-C3 et capteur Hall, en direct ;\nHeltec, par la diode D1", 18)):
        f.etiquette(x + 32, y, t, 2.8)
    for y in (40, 28):
        f.trait([(x + 32, y - 0.5), (x + 32, y - 5.4)], MOYEN)
        f.fleche(x + 32, y - 6.4, math.pi / 2, 2.4)
    return f.enregistrer()


def fusibles():
    """Où sont les fusibles et l'interrupteur, et à quelle distance."""
    f = Croquis("fusibles", 165, 62)
    y = 36

    def bloc(x, w, t, h=13):
        f.trait([(x, y - h / 2), (x + w, y - h / 2), (x + w, y + h / 2), (x, y + h / 2), (x, y - h / 2)], 0.35)
        f.etiquette(x + w / 2, y + (1.0 if "\n" in t else -1.2), t, 2.6)
    blocs = [(2, 22, "batterie\n12 V 5 Ah"), (40, 15, "F2, 3 A"), (68, 24, "régulateur\nSOL10UC3"), (102, 15, "F1, 3 A"), (126, 12, "S1"), (147, 16, "A5, puis\nplaque")]
    for b in blocs:
        bloc(*b)
    for (x0, w0, _a), (x1, _w1, _b) in zip(blocs, blocs[1:]):
        f.trait([(x0 + w0, y), (x1, y)], 0.5)
    for a, b, t in ((24, 40, "100 au plus"), (92, 102, "contre la borne LOAD")):
        f.trait([(a, y - 1), (a, y - 15.5)], FIN)
        f.trait([(b, y - 1), (b, y - 15.5)], FIN)
        f.trait([(a, y - 14), (b, y - 14)], FIN)
        f.fleche(a, y - 14, 0)
        f.fleche(b, y - 14, math.pi)
        f.etiquette((a + b) / 2, y - 19, t, 2.6)
    f.etiquette(15, 49, "avant F2, rien ne\nprotège le fil", 2.2)
    f.etiquette(132, 48, "paroi du boîtier", 2.2)
    f.etiquette(80, 48, "sous la porte", 2.2)
    f.etiquette(82, 7, "fil AWG 18 (0,82 mm²) partout ; porte-fusibles en ligne pour fusibles 5 × 20 mm", 2.5)
    return f.enregistrer()


# ---------------------------------------------------------------------------- Information et motorisation
def moteur():
    f = Croquis("moteur", 165, 66)
    m = piece("Moteur_Azimut_28BYJ")
    v = f.vue(Projection(m, "dessus"), 40, 32, (0, -8), ech=1.0)
    v.croix((0, 0), 9)
    v.croix((0, -8), 28)
    v.h(-17.5, 17.5, 1, "haut", va=-8, vb=-8, libre=True)
    v.v(-8, 0, 1, "gauche", ua=0, ub=0, libre=True)
    v.dia((0, -8), 28.0, -40, 6)
    v.dia((0, 0), 9.0, 20, 14, plus=["bossage, 1,5 de haut"])
    f.etiquette(40, 62, "côté arbre")
    w = f.vue(Projection(m, "gauche"), 124, 30, ech=1.0)
    w.v(-19, 0, 1, "gauche")
    w.v(0, 10, 1, "gauche")
    w.note(2.0, 7, ["arbre Ø5", "deux méplats à 3 mm"], 7, 5)
    f.etiquette(124, 62, "de côté")
    return f.enregistrer()


def solaire():
    f = Croquis("capteur_solaire", 165, 84)
    a, b = piece("Capteur_Solaire_Boitier"), piece("Capteur_Solaire_Support")
    haut = f.vue(Projection(a, "dessus"), 36, 42, (0, 0), ech=1.3)
    haut.h(-16, 16, 1, "bas")
    haut.h(-2.5, 2.5, 1, "haut", va=16, vb=16, dehors="d")
    haut.note(4.7, 3.6, ["4 fenêtres", "2,2 × 2,2"], 21, 20)
    f.etiquette(36, 80, "de dessus")
    diodes = [G.PARTS["Photodiode_BPW34"][0].val().translate(cq.Vector(x, -3.55, 0)) for x in (-3.6, 3.6)]
    c = f.vue(Projection(a + b, "face", coupe=3.55, entieres=diodes), 128, 42, (-2, -3), ech=1.3)
    c.v(1, 21, 1, "gauche", libre=True)
    c.v(-27, 21, 1, "droite")
    c.h(-20, 16, 1, "bas")
    f.etiquette(128, 80, "coupe par deux photodiodes, sur l'équerre")
    return f.enregistrer()


def positions():
    f = Croquis("positions", 165, 88)
    e = [x for _n, q in garder(ensemble(-2.0, 0.0), "Support_Fin_Course", "Micro_Rupteur", "Ferrure_Secteur", "Palier_Axe_D") for x in q]
    f.vue(Projection(e, "gauche"), 33, 42, ech=0.5)
    f.etiquette(33, 84, "élévation : micro-rupteur S2")
    f.etiquette(33, 6, "il bascule à –2° ; deux trous à 9,5 mm", 2.5)
    A = restreindre(garder(ensemble(90.0, 0.0), "Couronne_Azimut", "Potence", "Moyeu"), y=(-97, 6))
    w = f.vue(Projection([x for _n, q in A for x in q], "droite", coupe=0), 124, 46, (-45, 84), ech=0.72)
    w.axe(0, 70, 0, 108, 4)
    w.h(-F.R_AIMANT, 0, 1, "haut", va=79, vb=106, libre=True)
    w.v(80.5, F.ZP[0], 1, "gauche", ua=-63.7, ub=-95, libre=True, dehors="d")
    w.note(-F.R_AIMANT, 79, ["aimant Ø5 × 2"], -10, -14)
    w.note(-F.R_AIMANT + 2, 83, ["capteur Hall", "A3144, face en bas"], -14, 18)
    f.etiquette(124, 84, "azimut : coupe par l'axe et l'aimant")
    return f.enregistrer()


def boitier():
    """Le boîtier vu de face, porte ouverte : la plaque, la batterie, et la place du régulateur sous la porte."""
    f = Croquis("boitier", 165, 92)
    fond = box_span(0, 226, 0, 120, 0, 0.5).val()
    plaque = box_span(12, 109, 36, 107, 6, 8).val()
    bat = box_span(119.5, 219.5, 18, 106, 0, 70).val()
    v = f.vue(Projection([fond, plaque, bat], "dessus"), 64.5, 46, (113, 60), ech=0.43)
    v.h(0, 226, 2, "bas")
    v.v(0, 120, 1, "gauche")
    v.h(12, 109, 1, "haut", va=107, vb=107)
    v.h(119.5, 219.5, 1, "haut", va=106, vb=106)
    v.v(36, 107, 1, "droite", ua=109, ub=109)
    v.v(18, 106, 2, "droite", ua=219.5, ub=219.5)
    f.etiquette(*v.S(60.5, 74), "plaque : Heltec,\nESP32-C3, ADS1115", 2.4)
    f.etiquette(*v.S(169.5, 66), "batterie\ncouchée", 2.6)
    f.etiquette(*v.S(60.5, 22), "wattmètres A4 et A5", 2.4)
    w = f.vue(Projection([box_span(0, 80, 0, 0.5, 0, 120).val(), box_span(0, 70, -10, 0, 18, 106).val()], "face"), 149, 46, (40, 60), ech=0.3)
    w.h(0, 80, 2, "bas")
    w.h(0, 70, 1, "bas", va=18, vb=18)
    f.etiquette(149, 70, "profondeur", 2.6)
    return f.enregistrer()


def cables():
    """Le chemin des câbles à travers l'axe d'azimut."""
    f = Croquis("cables", 165, 98)
    E = garder(ensemble(90.0, 0.0), "Couronne_Azimut", "Potence", "Moyeu", "Socle", "Fond_Socle", "Mors_Trepied", "Roulement_6806", "Bague_Moyeu", "Eclisse", "Vis_CHC_M4")
    tour = 90 - G.P["phi_box"]                                       # coupe par la sortie des câbles du socle
    a, b = ([x.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), tour) for n, q in E for x in q if n.startswith("Vis_") == vis] for vis in (False, True))
    v = f.vue(Projection(a, "droite", coupe=0, entieres=b), 52, 48, (0, 52), ech=0.66)
    v.axe(0, F.Z_COLL, 0, 111, 6)
    zf = F.Z_FOND + 3.6
    q = [(0, 116), (0, 26), (2, zf + 3), (7, zf), (24, zf), (35, zf), (40.5, zf - 3), (42, zf - 8), (42, -16)]
    f.c.setLineCap(1)
    f.trait([v.S(*t) for t in q], 1.6, couleur=0.45)
    f.fleche(*v.S(42, -20), math.pi / 2, 4)
    v.note(7.3, 42, ["Ø14,6 dans le moyeu"], 34, 8)
    v.note(29.5, F.Z_BAS - 7.6, ["sortie du socle : 32 × 8,", "ouverte par-dessous"], 19, 5)
    v.note(-22, F.Z_FOND, ["fond plat"], -7, -9, vers=-1)
    f.etiquette(128, 66, "6 câbles : moteurs M1 et M2,\nmicro-rupteur, capteur Hall,\ncapteur solaire, panneau", 2.5)
    f.etiquette(118, 89, "vers la fourche : boucle de 15 à 20 cm\nprès de l'axe d'élévation", 2.5)
    f.etiquette(122, 12, "le long d'une jambe du trépied,\npuis vers le boîtier", 2.5)
    return f.enregistrer()


def trepied():
    """Le manchon du trépied, seul puis serré dans la base."""
    f = Croquis("trepied", 165, 84)
    pose = cq.Vector(0, 0, F.Z_COLL - TR.H_COLLERETTE)
    man = [k for s in TR.p_manchon().vals() for k in s.translate(pose).intersect(box_span(-60, 60, -60, 60, -34, 20).val()).Solids()]
    corps = [k for x in TR.p_corps().vals() for s in x.Solids() for k in s.translate(pose).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), -F.A_BASE).intersect(box_span(-33, 33, -33, 33, -34, 0).val()).Solids()]
    M, z0, z1 = TR.MANCHON, F.Z_COLL, F.Z_COLL + TR.MANCHON["h"]
    haut = [k for s in man for k in s.intersect(box_span(-60, 60, -60, 60, z0 - 9, 20).val()).Solids()]
    v = f.vue(Projection(haut, "face"), 40, 44, (0, z0 + 3), ech=1.1)
    v.axe(0, z0 - 9, 0, z1, 4)
    v.h(-M["d_haut"] / 2, M["d_haut"] / 2, 1, "haut", pre="Ø", dec=2, libre=True, va=z1 - 0.3, vb=z1 - 0.3)
    v.v(z0, z1, 1, "gauche", libre=True, ua=-19.4, ub=-10)
    v.h(-M["collerette"] / 2, M["collerette"] / 2, 1, "bas", pre="Ø", libre=True, va=z0 - 1, vb=z0 - 1)
    f.etiquette(38, 79, "le manchon, relevé sur photos")
    E = garder(ensemble(90.0, 0.0), "Socle", "Fond_Socle", "Mors_Trepied", "Vis_CHC_M5x40_serrage_0", "Rondelle_M5_serrage_0", "Ecrou_M5_serrage_0")
    E = [(n, [x.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), -F.A_BASE) for x in S]) for n, S in restreindre(E, z=(-30, 26))]
    a = [x for n, S in E if n in ("Socle", "Fond_Socle", "Mors_Trepied") for x in S]
    w = f.vue(Projection(a + man + corps, "droite", coupe=0), 95, 42, (0, -2), ech=0.72)
    w.axe(0, -34, 0, 26, 3)
    w.v(F.Z_COLL, F.Z_FOND, 1, "gauche", libre=True, ua=-31, ub=-31)
    f.etiquette(95, 79, "la tête posée et serrée")
    w.note(17, 4, ["fond"], 3, 26)
    w.note(-17, 4, ["mors"], -5, 26, vers=-1)
    b = [x for n, S in E if n not in ("Socle", "Fond_Socle", "Mors_Trepied") for x in S]
    b += [x.mirror("YZ") for x in b]
    u = f.vue(Projection([x for x in a if x.BoundingBox().zmin < 9] + man, "dessus", coupe=F.ZM, entieres=b), 142, 42, (0, 0), ech=0.68)
    u.h(-F.X_SERRE, F.X_SERRE, 1, "bas", libre=True, va=-30, vb=-30)
    f.etiquette(143, 79, "les deux vis")
    return f.enregistrer()


def eprouvette():
    """L'éprouvette d'ajustements, vue de dessus, avec ce que chaque empreinte permet d'essayer."""
    f = Croquis("eprouvette", 165, 86)
    v = f.vue(Projection(F.eprouvette().vals(), "dessus"), 88, 48, ech=1.0)
    b = v.p.boite
    v.h(b[0], b[2], 1, "bas")
    for i, t in enumerate(("6800\n– 0,1", "6800\nprévu", "6800\n+ 0,1")):
        f.etiquette(*v.S(-23 + 23 * i, -11), t, 2.0)
    v.note(-15, 9.3, ["15 dents : la tige"], -24, -4)
    v.note(-20 - 10.5, -38, ["608"], -14, -3)
    v.note(3 + 3, -36 + 3.5, ["Ø10,2 : la tige"], 38, 5)
    v.note(22 + 3.6, -36 - 1, ["écrou M5"], 18, -4)
    return f.enregistrer()


TOUS = dict(batterie=batterie, regulateur=regulateur, convertisseur=convertisseur, fusibles=fusibles, panneau=panneau, moteur=moteur, solaire=solaire, positions=positions,
            boitier=boitier, cables=cables, trepied=trepied, eprouvette=eprouvette)

if __name__ == "__main__":
    F.construire()
    for n in sys.argv[1:] or TOUS:
        print(TOUS[n]())
    for a in ALERTES:
        print("à revoir :", a)
