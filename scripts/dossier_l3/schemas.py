#!/usr/bin/env python3
"""Schémas des documents du dossier L3 : bête à cornes, pieuvre, FAST, schéma cinématique, chaînes d'énergie et d'information, position des axes,
midi en été, basculement. Chaque fonction rend le chemin d'une image PNG à 300 points par pouce, à sa vraie taille sur la page.

    python scripts/dossier_l3/schemas.py [dossier de sortie]"""
import math
import os
import sys
import tempfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Arc, Circle, Ellipse, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle

MARINE, GRIS, PALE, BLEU, ORANGE, TRAIT = "#1f3a5f", "#595959", "#e8eef6", "#2f6db3", "#c8611a", "#8a97a8"
SORTIE = os.path.join(tempfile.gettempdir(), "dossier_l3")
_polices = {f.name for f in matplotlib.font_manager.fontManager.ttflist}
plt.rcParams.update({"font.family": [p for p in ("Liberation Sans", "Arial", "DejaVu Sans") if p in _polices], "font.size": 9})


class Dessin:
    """Une page de L x H millimètres ; tout se place en millimètres."""

    def __init__(self, nom, L, H):
        self.nom, self.L, self.H = nom, L, H
        self.fig = plt.figure(figsize=(L / 25.4, H / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, L)
        self.ax.set_ylim(0, H)
        self.ax.axis("off")

    def texte(self, x, y, t, taille=9, coul="black", gras=False, ha="center", va="center", **k):
        return self.ax.text(x, y, t.replace("'", "’"), fontsize=taille, color=coul, fontweight="bold" if gras else "normal", ha=ha, va=va, linespacing=1.25, **k)

    def boite(self, x, y, w, h, t="", fond=PALE, bord=MARINE, coul="black", taille=9, gras=False, ep=0.9, r=1.5, tirets=False):
        """Boîte de centre (x, y)."""
        self.ax.add_patch(FancyBboxPatch((x - w / 2 + r, y - h / 2 + r), w - 2 * r, h - 2 * r, boxstyle=f"round,pad={r},rounding_size={r}", fc=fond, ec=bord, lw=ep, ls="--" if tirets else "-", zorder=3))
        if t:
            self.texte(x, y, t, taille, coul, gras, zorder=4)

    def ellipse(self, x, y, w, h, t="", fond="white", bord=MARINE, coul="black", taille=9, gras=False, ep=1.0):
        self.ax.add_patch(Ellipse((x, y), w, h, fc=fond, ec=bord, lw=ep, zorder=3))
        if t:
            self.texte(x, y, t, taille, coul, gras, zorder=4)

    def ligne(self, pts, coul=MARINE, ep=1.0, style="-", z=2, **k):
        p = np.array(pts, float)
        self.ax.plot(p[:, 0], p[:, 1], color=coul, lw=ep, ls=style, zorder=z, solid_capstyle="round", solid_joinstyle="round", **k)

    def fleche(self, a, b, coul=MARINE, ep=1.0, courbe=0.0, deux=False, z=2, style="-", taille=9):
        self.ax.add_patch(FancyArrowPatch(a, b, arrowstyle="<|-|>" if deux else "-|>", mutation_scale=taille, color=coul, lw=ep, ls=style, connectionstyle=f"arc3,rad={courbe}", shrinkA=0, shrinkB=0, zorder=z))

    def fermer(self):
        os.makedirs(SORTIE, exist_ok=True)
        f = os.path.join(SORTIE, self.nom + ".png")
        self.fig.savefig(f, dpi=300, facecolor="white")
        plt.close(self.fig)
        return f


# ---------------------------------------------------------------------------
# ANALYSE FONCTIONNELLE

def bete_a_cornes():
    d = Dessin("bete_a_cornes", 165, 78)
    d.texte(38, 74, "À qui rend-il service ?", 8.5, GRIS)
    d.boite(38, 62, 66, 15, "Au groupe de projet et à l'université :\nmontrer et mesurer le suivi du Soleil", "white")
    d.texte(127, 74, "Sur quoi agit-il ?", 8.5, GRIS)
    d.boite(127, 62, 66, 15, "Sur le panneau solaire SOL10P\n(10 W, 356 × 253 × 30 mm)", "white")
    d.ellipse(82.5, 38, 62, 17, "Tracker solaire 2 axes", MARINE, MARINE, "white", 11, True)
    d.ax.add_patch(FancyArrowPatch((38, 54.5), (127, 54.5), connectionstyle="arc3,rad=0.42", arrowstyle="-", color=MARINE, lw=1.4, zorder=1))
    d.fleche((82.5, 29.5), (82.5, 17.5), ep=1.4, taille=13)
    d.texte(85, 23.5, "Dans quel but ?", 8.5, GRIS, ha="left")
    d.boite(82.5, 9.5, 118, 15, "Garder le panneau face au Soleil, à 5° près, du lever au coucher,\npour qu'il produise plus qu'un panneau fixe", PALE)
    return d.fermer()


FONCTIONS = [("FP1", "Orienter le panneau face au Soleil sur 2 axes"), ("FC1", "Porter le panneau et résister au vent"), ("FC2", "Être entraîné par les moteurs 28BYJ-48"),
             ("FC3", "Résister à l'environnement extérieur"), ("FC4", "S'interfacer avec Énergie et Information"), ("FC5", "Être fabricable en FDM"), ("FC6", "Rester stable"),
             ("FC7", "Être démontable et transportable"), ("FC8", "Respecter les normes de dessin")]


def pieuvre():
    d = Dessin("pieuvre", 165, 108)
    cx, cy = 82.5, 55
    autour = [("Soleil", 47, 97, None), ("Panneau SOL10P", 118, 97, None), ("Vent", 146, 76, "FC1"), ("Moteurs\n28BYJ-48", 148, 52, "FC2"), ("Pluie, UV,\nchaleur", 143, 27, "FC3"),
              ("Équipes Énergie\net Information", 106, 10, "FC4"), ("Imprimante\nFDM", 62, 10, "FC5"), ("Sol", 23, 27, "FC6"), ("Utilisateurs", 18, 52, "FC7"), ("Normes\nde dessin", 17, 76, "FC8")]
    # FP1 relie le Soleil au panneau à travers le produit
    t = np.linspace(0, 1, 60)[:, None]
    p = (1 - t) ** 3 * np.array([50.0, 91.0]) + 3 * (1 - t) ** 2 * t * np.array([62.0, 45.0]) + 3 * (1 - t) * t ** 2 * np.array([103.0, 45.0]) + t ** 3 * np.array([115.0, 91.0])
    d.ligne(p, ORANGE, 2.2, z=5)
    d.fleche(p[-3], (115.4, 92.4), ORANGE, 2.2, z=5, taille=12)
    d.fleche(p[2], (49.6, 92.4), ORANGE, 2.2, z=5, taille=12)
    d.texte(82.5, 68.4, "FP1", 10, ORANGE, True, zorder=6)
    d.ellipse(cx, cy, 58, 21, "", MARINE, MARINE)
    d.texte(cx, cy - 4.2, "Tracker solaire 2 axes", 10, "white", True, zorder=6)
    for nom, x, y, f in autour:
        w, h = (34, 11) if "\n" not in nom else (31, 13)
        if f:
            b = (cx + 29 * math.cos(math.atan2((y - cy) / 10.5, (x - cx) / 29)), cy + 10.5 * math.sin(math.atan2((y - cy) / 10.5, (x - cx) / 29)))
            e = math.atan2((y - cy) / (h / 2), (x - cx) / (w / 2))
            c = (x - w / 2 * math.cos(e), y - h / 2 * math.sin(e))
            d.fleche(b, c, MARINE, 1.2, deux=True, taille=8)
            m = ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2)
            d.ax.add_patch(Rectangle((m[0] - 5, m[1] - 2.6), 10, 5.2, fc="white", ec="none", zorder=3))
            d.texte(*m, f, 9.5, MARINE, True)
        d.ellipse(x, y, w, h, nom, PALE if f else "#fbeee3", MARINE if f else ORANGE, taille=9)
    return d.fermer()


def fast():
    lignes = [("Savoir où est le Soleil", "Calcul avec la date, l'heure et le lieu (Heltec), corrigé\npar 4 photodiodes derrière une croix d'ombre"),
              ("Savoir où est le panneau", "Une origine par axe (micro-rupteur, capteur Hall),\npuis comptage des demi-pas"),
              ("Commander les moteurs", "ESP32-C3 et 2 ULN2003A, un moteur à la fois"),
              ("Créer le mouvement", "2 moteurs 28BYJ-48 de 12 V (34,3 mN·m)"),
              ("Réduire la vitesse,\nmultiplier le couple", "Vis sans fin et roue de 132 dents, imprimées,\nles mêmes sur les deux axes (132 : 1)"),
              ("Guider l'azimut", "2 roulements 6806 écartés de 32 mm"),
              ("Guider l'élévation", "2 roulements 608, un par bras, sur vis M8"),
              ("Tenir le panneau", "Fourche boulonnée, 2 ferrures vissées au cadre,\naxe au centre de gravité"),
              ("Rester en place sans courant", "Filet à faible pente, et réducteur du moteur"),
              ("Limiter la course", "Butées imprimées sur les deux axes,\nlimites écrites dans l'ESP32-C3")]
    pas, H = 13.2, 13.2 * len(lignes) + 9
    d = Dessin("fast", 165, H)
    y = [H - 8 - pas / 2 - pas * i for i in range(len(lignes))]
    for x, t in ((16, "Fonction"), (67, "Fonctions techniques"), (128, "Solutions retenues")):
        d.texte(x, H - 3.6, t, 8.5, GRIS)
    d.boite(16, H / 2 - 3, 29, 26, "FP1\nOrienter le\npanneau face\nau Soleil", MARINE, MARINE, "white", 9, True)
    d.ligne([(36, y[0]), (36, y[-1])], ep=1.2)
    d.ligne([(30.5, H / 2 - 3), (36, H / 2 - 3)], ep=1.2)
    for yi, (f, s) in zip(y, lignes):
        d.ligne([(36, yi), (42, yi)], ep=1.2)
        d.boite(67, yi, 50, 10.4, f, "white")
        d.fleche((92, yi), (97.5, yi), taille=8)
        d.boite(131, yi, 67, 10.4, s, PALE, taille=7.6)
    return d.fermer()


# ---------------------------------------------------------------------------
# ARCHITECTURE

def cinematique():
    """Schéma cinématique : symboles de l'ISO 3952, vue de face, panneau à plat."""
    d = Dessin("cinematique", 165, 112)
    B0, B1, B2 = "black", BLEU, ORANGE
    e = 2.2

    def pivot(x, y, horizontal, coul, w=9, h=5.5):
        """Palier vu de côté : rectangle traversé par l'arbre, arrêts de part et d'autre."""
        a, b = (w, h) if horizontal else (h, w)
        d.ax.add_patch(Rectangle((x - a / 2, y - b / 2), a, b, fc="white", ec=coul, lw=e, zorder=4))
        for s in (-1, 1):
            t = [(x + s * (a / 2 + 1.1), y - 2.1), (x + s * (a / 2 + 1.1), y + 2.1)] if horizontal else [(x - 2.1, y + s * (b / 2 + 1.1)), (x + 2.1, y + s * (b / 2 + 1.1))]
            d.ligne(t, B1 if not horizontal else B2, e, z=5)

    ax_x, ze = 62, 88
    # axes
    d.ligne([(ax_x, 9), (ax_x, 60)], GRIS, 0.6, (0, (9, 2, 1.5, 2)), 1)
    d.ligne([(8, ze), (116, ze)], GRIS, 0.6, (0, (9, 2, 1.5, 2)), 1)
    # 0 : base
    d.ligne([(ax_x - 16, 8), (ax_x + 16, 8)], B0, e)
    for i in range(9):
        d.ligne([(ax_x - 15 + 4 * i, 8), (ax_x - 18 + 4 * i, 5)], B0, 0.8)
    d.ligne([(ax_x - 9, 8), (ax_x - 9, 30)], B0, e)
    for y in (17, 30):
        d.ligne([(ax_x - 9, y), (ax_x - 2.7, y)], B0, e)
        pivot(ax_x, y, False, B0, 8, 5.5)
    # couronne fixe (0) : segment vu de côté, dents aux bouts
    d.ligne([(ax_x - 9, 30), (ax_x - 9, 39), (ax_x - 3.5, 39)], B0, e)
    d.ligne([(ax_x + 3.5, 39), (ax_x + 25, 39)], B0, e)
    d.ligne([(ax_x - 9, 39), (ax_x - 25, 39)], B0, e)
    d.ligne([(ax_x + 25, 36.2), (ax_x + 25, 41.8)], B0, e)
    d.ligne([(ax_x - 25, 36.2), (ax_x - 25, 41.8)], B0, e)
    # 1 : fourche
    d.ligne([(ax_x, 11), (ax_x, 47)], B1, e, z=5)
    d.ligne([(14, ze - 6), (14, 47), (110, 47), (110, ze - 6)], B1, e, z=3)
    for x in (14, 110):
        d.ligne([(x, ze - 6), (x, ze - 2.75)], B1, e, z=3)
        pivot(x, ze, True, B1)
    # vis d'azimut (portée par 1), vue en bout
    d.ax.add_patch(Circle((ax_x + 29.3, 39), 3.6, fc="white", ec=B1, lw=e, zorder=5))
    d.ligne([(ax_x + 29.3, 42.6), (ax_x + 29.3, 47)], B1, e, z=3)
    d.ax.add_patch(Circle((ax_x + 29.3, 39), 0.7, fc=B1, ec=B1, zorder=6))
    # 2 : panneau et ses ferrures ; secteur denté
    d.ligne([(6.5, ze), (117.5, ze)], B2, e, z=5)
    d.ligne([(26, ze + 3.5), (98, ze + 3.5)], B2, 4.5, z=5)
    d.ligne([(26, ze), (26, ze + 3.5)], B2, e, z=5)
    d.ligne([(98, ze), (98, ze + 3.5)], B2, e, z=5)
    d.ligne([(99, ze), (99, 66)], B2, e, z=5)
    d.ligne([(96.2, 66), (101.8, 66)], B2, e, z=5)
    d.ax.add_patch(Circle((99, 61.7), 3.6, fc="white", ec=B1, lw=e, zorder=6))
    d.ax.add_patch(Circle((99, 61.7), 0.7, fc=B1, ec=B1, zorder=7))
    d.ligne([(102.6, 61.7), (110, 61.7)], B1, e, z=3)
    # repères
    d.texte(ax_x - 20, 12, "0", 13, B0, True)
    d.texte(18.5, 58, "1", 13, B1, True)
    d.texte(ax_x, ze + 8.5, "2", 13, B2, True)
    for (x, y), t, (tx, ty), ha in [((ax_x + 3.4, 21), "Pivot d'azimut\n2 × 6806", (80, 18), "left"), ((ax_x + 30.5, 35.5), "Vis M2 / couronne\n132 : 1", (93, 27.5), "left"),
                                    ((14, ze + 3.2), "Pivot d'élévation\n2 × 608", (14, 102), "center"), ((101.2, 59), "Vis M1 / secteur\n132 : 1", (84, 56), "right")]:
        d.ligne([(x, y), (tx + (-1 if ha == "left" else 1 if ha == "right" else 0), ty + (0 if ha != "center" else -4))], GRIS, 0.6, z=1)
        d.texte(tx, ty, t, 8, ha=ha)
    d.ligne([(120.5, 6), (120.5, 108)], TRAIT, 0.6)
    # légende et détail du bloc moteur
    d.texte(124, 104, "Classes", 9, MARINE, True, "left")
    for y, n, c, t in ((97, "0", B0, "base : trépied, socle,\ncouronne d'azimut"), (86, "1", B1, "fourche : moyeu, potence,\nbras, moteurs, boîte"), (75, "2", B2, "panneau : cadre, ferrures,\nsecteur, capteur solaire")):
        d.texte(126, y, n, 11, c, True)
        d.texte(130, y, t, 7.8, ha="left")
    d.texte(124, 63, "Un bloc moteur (× 2)", 9, MARINE, True, "left")
    y = 47
    d.ligne([(124, y), (162, y)], GRIS, 0.6, (0, (9, 2, 1.5, 2)), 1)
    d.boite(128, y, 8, 11, "M", "white", "black", ep=1.6, r=0.6, gras=True)
    d.ligne([(132, y), (160.5, y)], "black", 2.0, z=3)
    d.ax.add_patch(Rectangle((134.0, y - 2.0), 4.2, 4.0, fc="white", ec="black", lw=1.6, zorder=4))          # bout creux de la vis : l'arbre du moteur y entre
    d.ligne([(132, y), (136.6, y)], "black", 2.0, z=5)
    d.ligne([(161.6, y - 3.4), (161.6, y + 3.4)], "black", 2.6, z=4)
    for x in (141, 158):
        d.ax.add_patch(Rectangle((x - 2, y - 2.6), 4, 5.2, fc="white", ec=B1, lw=1.8, zorder=4))
        d.ligne([(x, y - 2.6), (x, y - 9)], B1, 1.8)
    d.ligne([(128, y - 5.5), (128, y - 9), (158, y - 9)], B1, 1.8)
    d.ax.add_patch(Rectangle((145, y - 3), 9, 6, fc="white", ec="black", lw=1.6, zorder=4))
    for x in (146.2, 148.4, 150.6):
        d.ligne([(x, y - 2.8), (x + 2, y + 2.8)], "black", 1.0, z=5)
    d.texte(135.6, y + 8.6, "arbre emboîté", 7.2)
    d.texte(159.4, y + 6.0, "molette", 7.2)
    d.ligne([(136, y + 7), (136, y + 2.6)], GRIS, 0.6)
    d.texte(149, y + 12.2, "vis sans fin imprimée", 7.2)
    d.ligne([(150, y + 10.6), (150, y + 3.4)], GRIS, 0.6)
    d.texte(147, y - 12.5, "2 × 6800 dans le berceau", 7.2)
    d.texte(124, 24, "Mobilités : 2", 9, MARINE, True, "left")
    d.texte(124, 14.5, "azimut : ± 168°\nélévation : – 3° à 92°\nchacune par son moteur", 7.8, ha="left")
    return d.fermer()


def chaines():
    """Chaînes d'énergie et d'information."""
    d = Dessin("chaines", 165, 84)

    def suite(y, blocs, coul, fond):
        x0 = None
        for x, w, t in blocs:
            d.boite(x, y, w, 13.5, t, fond, coul, taille=7.8)
            if x0 is not None:
                d.fleche((x0, y), (x - w / 2, y), coul, 1.3, taille=9)
            x0 = x + w / 2
    d.texte(2, 81, "Chaîne d'information", 9.5, BLEU, True, "left")
    d.boite(18, 70, 32, 13.5, "Heure et lieu\n(GNSS, WiFi, main)", "white", BLEU, taille=7.8)
    d.boite(18, 53, 32, 13.5, "4 photodiodes,\nADS1115", "white", BLEU, taille=7.8)
    d.boite(18, 36, 32, 13.5, "Origines : S2 et\ncapteur Hall", "white", BLEU, taille=7.8)
    d.boite(66, 53, 34, 17, "Heltec V4\ncalcule et décide", PALE, BLEU, taille=8.4, gras=True)
    d.boite(111, 53, 32, 17, "ESP32-C3\ncompte les pas", PALE, BLEU, taille=8.4, gras=True)
    for y, y1 in ((70, 57), (53, 53), (36, 49)):
        d.fleche((34, y), (49, y1), BLEU, 1.3)
    d.fleche((83, 53), (95, 53), BLEU, 1.3)
    d.boite(149, 70, 28, 13.5, "Radio LoRa,\nécran, USB", "white", BLEU, taille=7.8)
    d.ligne([(66, 61.5), (66, 70)], BLEU, 1.3)
    d.fleche((66, 70), (135, 70), BLEU, 1.3)
    d.texte(2, 25.5, "Chaîne d'énergie", 9.5, ORANGE, True, "left")
    suite(12, [(15, 26, "Panneau\n10 W"), (46, 24, "Régulateur,\nbatterie 12 V"), (76, 24, "Fusible,\ninterrupteur"), (107, 26, "2 ULN2003A"), (137, 22, "2 moteurs\n28BYJ-48")], ORANGE, "#fbf3ec")
    d.boite(155.5, 34, 17, 13.5, "Vis et\nroues", "#fbf3ec", ORANGE, taille=7.8)
    d.ligne([(148, 12), (155.5, 12)], ORANGE, 1.3)
    d.fleche((155.5, 12), (155.5, 27.2), ORANGE, 1.3)
    d.fleche((155.5, 40.8), (155.5, 50.5), ORANGE, 1.3)
    d.texte(155.5, 53, "panneau\norienté", 8, ORANGE, True, va="bottom")
    d.fleche((111, 44.5), (107, 18.8), BLEU, 1.3)
    d.texte(113, 31, "8 sorties", 7.8, BLEU, ha="left")
    return d.fermer()


def position():
    """Comment la position est connue : comptage des pas, et AS5600."""
    d = Dessin("position", 165, 74)
    for x0, titre in ((2, "Notre tracker : une origine, puis on compte"), (86, "Le cahier des charges : AS5600 au bout de l'axe")):
        d.texte(x0 + 38.5, 70, titre, 9.2, MARINE, True)
    d.ligne([(83, 3), (83, 72)], TRAIT, 0.6)
    # comptage : la roue, l'origine, l'aiguille
    cx, cy, r = 24, 38, 19
    d.ax.add_patch(Circle((cx, cy), r, fc="white", ec=MARINE, lw=1.4))
    for i in range(60):
        a = 2 * math.pi * i / 60
        d.ligne([(cx + r * math.cos(a), cy + r * math.sin(a)), (cx + (r - 1.6) * math.cos(a), cy + (r - 1.6) * math.sin(a))], MARINE, 0.6)
    a0, a1 = math.radians(205), math.radians(75)                  # l'origine, et où en est l'axe
    d.ax.add_patch(Arc((cx, cy), 2 * r - 11, 2 * r - 11, theta1=75, theta2=205, color=ORANGE, lw=2.4))
    d.fleche((cx + (r - 5.5) * math.cos(a1 + 0.06), cy + (r - 5.5) * math.sin(a1 + 0.06)), (cx + (r - 5.5) * math.cos(a1 - 0.10), cy + (r - 5.5) * math.sin(a1 - 0.10)), ORANGE, 2.0, taille=11)
    d.ligne([(cx, cy), (cx + (r - 2) * math.cos(a0), cy + (r - 2) * math.sin(a0))], GRIS, 1.2, "--")
    d.ligne([(cx, cy), (cx + (r - 2) * math.cos(a1), cy + (r - 2) * math.sin(a1))], MARINE, 2.0)
    d.ax.add_patch(Circle((cx, cy), 1.2, fc=MARINE, ec=MARINE, zorder=5))
    d.boite(cx + (r + 3.2) * math.cos(a0), cy + (r + 3.2) * math.sin(a0) - 1, 5, 5, "0", ORANGE, ORANGE, "white", 8.5, True, r=0.8)
    d.texte(47, 60.5, "1. L'origine", 8, MARINE, True, "left")
    d.texte(47, 51.5, "Un capteur dit « c'est zéro » :\nmicro-rupteur en élévation,\naimant et capteur Hall\nen azimut.", 7.4, ha="left")
    d.texte(47, 38.5, "2. Le comptage", 8, MARINE, True, "left")
    d.texte(47, 31, "Un demi-pas du moteur\ntourne l'axe de 0,00067° :\n1494 demi-pas = 1°.", 7.4, ha="left")
    d.texte(40.5, 8.5, "Si le moteur cale, des pas sont perdus et l'angle devient faux :\nil faut revérifier l'origine. C'est fait chaque soir.", 7.6, GRIS)
    # AS5600
    x = 104
    d.ax.add_patch(Rectangle((x - 5, 41), 10, 22, fc=PALE, ec=MARINE, lw=1.2))
    d.texte(x, 53, "axe", 7.6)
    d.ax.add_patch(Rectangle((x - 5, 36.5), 5, 4.5, fc=ORANGE, ec="black", lw=0.8))
    d.ax.add_patch(Rectangle((x, 36.5), 5, 4.5, fc="#bfc7d1", ec="black", lw=0.8))
    d.texte(x - 2.5, 38.7, "N", 7, "white", True)
    d.texte(x + 2.5, 38.7, "S", 7, "black", True)
    d.boite(x, 30, 7, 4, "", "#333333", "#333333", r=0.5)
    d.ax.add_patch(Rectangle((x - 9, 26.2), 18, 1.8, fc="#2e7d4f", ec="none"))
    d.fleche((x - 8.5, 47), (x + 8.5, 47), GRIS, 1.1, courbe=0.5, z=5, taille=8)
    d.texte(120, 60.5, "L'aimant", 8, MARINE, True, "left")
    d.texte(120, 54.5, "Fixé au bout de l'axe, il tourne\navec lui.", 7.4, ha="left")
    d.texte(120, 45.5, "La puce AS5600", 8, MARINE, True, "left")
    d.texte(120, 35, "Fixe, en face, elle lit l'angle vrai\nà tout moment, même après une\ncoupure ou des pas perdus.\n4096 positions par tour : 0,09°.", 7.4, ha="left")
    d.texte(124, 8.5, "Il faut une puce et ses fils en face de chaque axe, à 0,5 mm près.\nEn azimut, un boulon passe au centre : il faudrait plus de hauteur.", 7.6, GRIS)
    return d.fermer()


# ---------------------------------------------------------------------------
# CALCULS

def midi(j=355):
    """Le 21 décembre : la tête vue du ciel, et l'écart de pointage autour de midi."""
    import midi as M
    t, t2 = M.journee(j), M.journee(j, avance=True)
    d = Dessin("midi", 165, 84)
    d.texte(41, 80.5, "Vu du ciel, le 21 décembre", 9.5, MARINE, True)
    cx, cy, k = 41, 43, 1.72                                         # centre : le zénith ; k mm par degré
    P = lambda haut, az: (cx + k * (90 - haut) * math.sin(math.radians(az)), cy + k * (90 - haut) * math.cos(math.radians(az)))
    B = 18.0
    d.ax.add_patch(Circle((cx, cy), k * B, fc="white", ec=TRAIT, lw=1.0, zorder=1))
    d.ax.add_patch(Polygon([(cx, cy)] + [P(90 - B, a) for a in np.linspace(168, 192, 25)], closed=True, fc="#f3d9c9", ec=ORANGE, lw=0.8, zorder=1.5))
    for q in (5, 10, 15):
        d.ax.add_patch(Circle((cx, cy), k * q, fc="none", ec="#d5dce6", lw=0.6, zorder=1.6))
        d.texte(cx + k * q * math.cos(math.radians(52)), cy + k * q * math.sin(math.radians(52)), f"{q}°", 6.5, GRIS, bbox=dict(fc="white", ec="none", pad=0.4), zorder=1.7)
    for t_, a in (("N", 0), ("E", 90), ("S", 180), ("O", 270)):
        d.texte(*P(90 - B - 2.0, a), t_, 9, GRIS, True)
    visible = lambda q: 90 - q < B - 0.4
    d.ligne([P(x[1], x[2]) for x in t[::24] if visible(x[1])], "#d19a00", 2.6, z=4)             # un point toutes les deux minutes
    d.ligne([P(x[3], x[4]) for x in t[::24] if visible(x[3])], BLEU, 2.0, z=5)
    for h0, coul, (i, a), dec in ((11.55, "#d19a00", (1, 2), 0), (12.02, BLEU, (3, 4), 0), (12.35, BLEU, (3, 4), 0)):
        n = min(range(len(t)), key=lambda q: abs(t[q][0] - h0))
        p, q = P(t[n - 24][i], t[n - 24][a]), P(t[n + 24][i], t[n + 24][a])
        d.fleche(p, q, coul, 1.6, z=6, taille=11)
    d.texte(cx - 19, cy - 8.4, "Soleil", 8, "#9a7200", True, zorder=7)
    d.texte(cx, cy + 24, "panneau : il fait\nle tour par le nord", 8, BLEU, True, zorder=7, bbox=dict(fc="white", ec="none", pad=0.6))
    d.texte(cx, 3.2, "24° au sud que l'azimut n'atteint pas (butées)", 7.4, ORANGE)
    # écart de pointage
    ax = d.fig.add_axes([97 / d.L, 17 / d.H, 64 / d.L, 56 / d.H])
    f = lambda tr: ([x[0] for x in tr if 11.2 < x[0] < 13], [x[5] for x in tr if 11.2 < x[0] < 13])
    ax.plot(*f(t), color=BLEU, lw=2.0)
    ax.plot(*f(t2), color=ORANGE, lw=1.6, ls=(0, (4, 2)))
    ax.axhline(5, color=GRIS, lw=0.9)
    ax.text(11.22, 5.25, "limite : 5°", fontsize=7.5, color=GRIS)
    pire = max(t, key=lambda x: x[5] if 11 < x[0] < 13 else 0)
    ax.text(pire[0], pire[5] + 0.75, f"{pire[5]:.0f}°", fontsize=9, fontweight="bold", color=BLEU, ha="center", va="center")
    ax.text(12.14, 9.4, "programme actuel", ha="right", fontsize=8, color=BLEU, fontweight="bold")
    ax.text(11.64, 1.35, "demi-tour\nen avance", ha="right", fontsize=8, color=ORANGE, fontweight="bold", linespacing=1.0)
    ax.set_xlim(11.2, 13)
    ax.set_ylim(0, 16)
    ax.set_xticks([11.5, 12, 12.5, 13], ["11 h 30", "midi", "12 h 30", "13 h"], fontsize=7.5)
    ax.set_yticks([0, 5, 10, 15], ["0°", "5°", "10°", "15°"], fontsize=7.5)
    for c in ("top", "right"):
        ax.spines[c].set_visible(False)
    for c in ("left", "bottom"):
        ax.spines[c].set_color(TRAIT)
    ax.tick_params(colors=GRIS, length=2)
    d.texte(129, 80.5, "Écart entre le panneau et le Soleil", 9.5, MARINE, True)
    d.texte(129, 6.5, "heure solaire", 7.5, GRIS)
    return d.fermer()


def basculement():
    """Le trépied élargi vu de côté : ce qui le renverse, ce qui le retient."""
    d = Dessin("basculement", 165, 92)
    k, x0, y0 = 0.068, 55, 9                                        # mm sur la page par mm réel ; pied de l'axe
    P = lambda x, y: (x0 + k * x, y0 + k * y)
    d.ligne([P(-560, 0), P(640, 0)], "black", 1.4)
    for i in range(30):
        a = P(-550 + 40 * i, 0)
        d.ligne([a, (a[0] - 1.6, a[1] - 1.8)], "black", 0.6)
    d.ligne([P(0, 540), P(0, 94)], GRIS, 4)
    d.ligne([P(-34, 490), P(-250, 0)], GRIS, 3)
    d.ligne([P(34, 490), P(500, 0)], GRIS, 3)
    d.ligne([P(-155, 215), P(296, 215)], GRIS, 1.6)                                                             # les barres rallongées, à plat
    d.ax.add_patch(Rectangle(P(-17, 200), k * 34, k * 48, fc=ORANGE, ec="black", lw=0.6, zorder=3))              # moyeu et sa bague
    d.ax.add_patch(Rectangle(P(-46, 465), k * 92, k * 64, fc="#3a3a3c", ec="black", lw=0.8, zorder=3))           # corps du trépied
    d.ax.add_patch(Rectangle(P(-40, 540), k * 80, k * 330, fc=PALE, ec=MARINE, lw=1.2, zorder=3))
    d.ax.add_patch(Rectangle(P(-15, 668), k * 30, k * 356, fc=BLEU, ec=MARINE, lw=1.0, zorder=4))
    d.ax.add_patch(Rectangle(P(-138, 658), k * 90, k * 170, fc="#dfe3e8", ec=MARINE, lw=1.0, zorder=4))          # la boîte, derrière le panneau
    d.texte(*P(-93, 743), "boîte", 6.0, MARINE, zorder=5)
    xp = -250 + 210                                                 # où passe le poids (verification_positions.py)
    for y in (430, 610, 790, 970):
        d.fleche(P(600, y), P(455, y), "#7fa3cc", 1.2, taille=8)
    d.texte(*P(530, 1050), "vent", 8.5, GRIS)
    d.fleche(P(320, 846), P(24, 846), ORANGE, 2.2, z=6, taille=13)
    d.texte(*P(255, 912), "F : poussée du vent", 8.5, ORANGE, True)
    d.fleche(P(xp, 440), P(xp, 260), MARINE, 2.2, z=6, taille=13)
    d.texte(*P(-190, 380), "P : poids", 8.5, MARINE, True, "right")
    d.ax.add_patch(Circle(P(-250, 0), 1.3, fc=ORANGE, ec="black", lw=0.8, zorder=8))
    d.texte(*P(-250, -78), "arête d'appui", 8, ORANGE)
    # cotes
    def cote(a, b, t, dec, vertical=False):
        d.fleche(a, b, "black", 0.7, deux=True, taille=6, z=7)
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        d.texte(m[0] + dec[0], m[1] + dec[1], t, 8, rotation=90 if vertical else 0, bbox=dict(fc="white", ec="none", pad=0.5), zorder=8)
    d.ligne([P(-500, 846), P(-20, 846)], GRIS, 0.5, "--")
    cote(P(-480, 0), P(-480, 846), "846", (0, 0), True)
    d.ligne([P(xp, 260), P(xp, -30)], GRIS, 0.5, "--")
    cote(P(-250, 105), P(xp, 105), "b", (0, 2.6))
    d.texte(107, 80, "Ce qui renverse", 9, ORANGE, True, "left")
    d.texte(107, 72, "le vent sur le panneau, à 846 mm du sol,\net un peu sur la boîte et les jambes :\n0,082 × v²  (N·m, v en m/s)", 8, ha="left")
    d.texte(107, 57, "Ce qui retient", 9, MARINE, True, "left")
    d.texte(107, 49, "le poids de l'ensemble, 67 N, que la boîte\ntire en arrière. Au pire, il passe à\nb = 209 mm de l'arête : 14,0 N·m", 8, ha="left")
    d.texte(107, 34, "À la limite, les deux sont égaux", 9, MARINE, True, "left")
    d.texte(107, 26, "0,082 × v² = 14,0   d'où   v = 13,1 m/s\nÀ 5 m/s : 2,1 N·m contre 14,0,\nun coefficient de 6,8 sans aucun lest.", 8, ha="left")
    d.texte(107, 11, "Dimensions en mm. Triangle des pieds :\n500 du centre aux pointes, donc 250 aux côtés.", 7.2, GRIS, ha="left")
    return d.fermer()


TOUS = (bete_a_cornes, pieuvre, fast, cinematique, chaines, position, midi, basculement)

if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    if len(sys.argv) > 1:
        SORTIE = sys.argv[1]
    for f in TOUS:
        print(f())
