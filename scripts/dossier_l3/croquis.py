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
    f = Croquis("cables", 165, 96)
    E = garder(ensemble(90.0, 0.0), "Couronne_Azimut", "Potence", "Moyeu", "Socle", "Fond_Socle", "Roulement_6806", "Bague_Moyeu", "Eclisse")
    tourne = [x.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 90 - G.P["phi_box"]) for _n, q in E for x in q]      # coupe par la sortie des câbles du socle
    p = Projection(tourne, "droite", coupe=0)
    v = f.vue(p, 52, 46, (0, 55), ech=0.66)
    v.axe(0, G.z_fond_1_4(), 0, 111, 6)
    q = [(0, 116), (0, 24), (3, 16), (12, 12.6), (24, 13.1), (44, 13.1), (54, 8)]
    f.c.setLineCap(1)
    f.trait([v.S(*t) for t in q], 1.6, couleur=0.45)
    f.fleche(*v.S(58, 5.6), math.atan2(2.4, -4) , 4)
    v.note(7.3, 42, ["Ø14,6 dans le moyeu"], 32, 6)
    v.note(30.5, 18, ["Ø13 dans le socle"], 17, 5)
    f.etiquette(126, 63, "6 câbles : moteurs M1 et M2,\nmicro-rupteur, capteur Hall,\ncapteur solaire, panneau", 2.5)
    f.etiquette(118, 86, "vers la fourche : boucle de 15 à 20 cm\nprès de l'axe d'élévation", 2.5)
    f.etiquette(118, 12, "vers le boîtier, au pied du trépied", 2.5)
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
            boitier=boitier, cables=cables, eprouvette=eprouvette)

if __name__ == "__main__":
    F.construire()
    for n in sys.argv[1:] or TOUS:
        print(TOUS[n]())
    for a in ALERTES:
        print("à revoir :", a)
