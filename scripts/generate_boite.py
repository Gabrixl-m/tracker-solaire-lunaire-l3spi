#!/usr/bin/env python3
"""
La boîte de l'électronique (cas terrestre), debout derrière le panneau, sur deux consoles accrochées aux bras de la fourche.

C'est une boîte de dérivation étanche IP55 du commerce, 220 x 170 x 90 mm. D'où viennent les cotes :
  - le couvercle et la profondeur totale : l'étiquette de la boîte ;
  - le corps, plus étroit que le couvercle, et les entrées de câble : quatre photos prises avec un réglet en acier dans le champ, à 2 mm près ;
  - l'épaisseur des parois : estimée (2,5 mm). Le dedans n'a pas été vu : nervures et piliers des vis du couvercle ne sont pas dessinés, on leur laisse
    8 mm dans les coins.
Le contenu est simplifié : une batterie au plomb de 12 V 5 Ah, le régulateur de charge, la plaque électronique et les deux wattmètres, avec leurs cotes et leurs masses.

Repère de la boîte : dessous du fond en y = 0, couvercle vers -y, longueur le long de x, z vers le haut, centrée en x et en z.
Vue de derrière, couvercle enlevé (-x est à gauche) : batterie debout à gauche ; au milieu, le régulateur contre le fond et la plaque devant lui, toutes leurs bornes vers
le couloir de câblage, le long de la paroi droite ; wattmètres et fusibles au-dessus de la batterie. Les câbles de la tête entrent par le dessous, à droite ; ceux du panneau
et du capteur solaire, en haut à gauche.

Utilisation : python scripts/generate_boite.py        contrôle que tout tient dedans, et affiche les masses (les fichiers 3D sont écrits par generate_fourche.py)
              python scripts/generate_boite.py plan   dessine aussi le plan de perçage : docs (extra)/explications/boite_percage.png
"""
import math
import os
import sys

import cadquery as cq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_tracker as G
from generate_tracker import box_span, cyl_y, cyl_z

# --- la boîte (mm) ---------------------------------------------------------------------------------------------------------
COUVERCLE = (220.0, 170.0, 16.0)              # étiquette ; épaisseur de sa jupe : photos
PROFONDEUR = 90.0                             # étiquette, couvercle compris
FOND = (206.0, 158.0)                         # photos : 204 à 206,6 et 157
DEPOUILLE = 1.3                               # degrés : le corps s'élargit vers le couvercle, 209,4 x 161,4 au rebord (photos : 209,5)
PAROI = 2.5                                   # estimée
P_CORPS = PROFONDEUR - COUVERCLE[2]
ENTREES = dict(prof=33.0, d=32.0, long=(-59.0, 0.0, 59.0), court=(-43.5, 0.0, 43.5))     # trois par côté, à découper de 10 à 32 mm ; prof : depuis le fond
VIS_COUVERCLE = (99.0, 74.0)                  # une dans chaque coin
VIS_FOND, D_FOND = (88.0, 0.0), 5.5           # deux trous à percer dans le fond, à mi-hauteur, au niveau du centre de gravité : à 88 mm du milieu (à 15 mm des bords)
JOINT = 0.0                                   # un cordon de silicone sous la rondelle de chaque vis, dans la boîte : sans épaisseur une fois serré

TROUS_FOND = [(sx * VIS_FOND[0], VIS_FOND[1]) for sx in (1, -1)]

# --- le contenu : (x0, x1, y0, y1, z0, z1) dans le repère de la boîte, et masses en kg ---------------------------------------
BATTERIE = (-92.0, -4.0, -78.0, -8.0, -75.0, 25.0)             # 88 x 70 x 100, debout, bornes en haut ; 5,5 mm derrière elle pour les têtes de vis
BORNES = 7.0                                                   # hauteur des bornes et de leurs cosses coudées
REGULATEUR = (0.0, 80.0, -33.5, -8.5, -43.0, 67.0)             # 80 x 25 x 110, ses six bornes à droite
PLAQUE = (-0.5, 70.5, -61.0, -45.0, -37.0, 60.0)               # 71 x 97, modules compris (16 mm), glissée dans son support devant le régulateur, sans cacher ses bornes ;
                                                               # borniers à droite, prise USB-C du Heltec en haut, à 16 mm de la paroi
E_PLAQUE, BORD_PLAQUE = 1.6, 4.0                               # épaisseur de la plaque ; bord sans composant (deux trous de marge)
WATTMETRES = ((-76.0, -50.4, -14.0, -8.5, 46.0, 66.4), (-46.0, -16.0, -14.0, -8.5, 45.0, 67.0))      # A4 (panneau) et A5 (12 V), collés sur deux épaisseurs d'adhésif double face
MASSES = {"Boite_Corps": 0.27, "Boite_Couvercle": 0.15, "Batterie_12V": 1.90, "Regulateur_Charge": 0.17, "Plaque_Electronique": 0.22, "Wattmetres": 0.02}
# batterie : fiche ; le reste est estimé. La plaque compte aussi les fusibles et les fils.

# --- ce qui traverse les parois : (repère, pièce, paroi, position, profondeur depuis le fond) ; position en x dessous, en z à droite et à gauche. Rien plus haut
# que z = 61 : panneau couché au-delà de 90°, son cadre descend jusqu'à 72 ------------------------------------------------------------------------------
P_ENTREE, P_BANDE = ENTREES["prof"], 62.0                      # au milieu d'une entrée de la boîte ; dans la bande lisse entre les entrées et le couvercle
TRAVERSEES = (("M2", "Presse_Etoupe_PG7", "dessous", 8.0, P_BANDE), ("B1", "Presse_Etoupe_PG7", "dessous", 30.0, P_BANDE), ("S2", "Presse_Etoupe_PG7", "dessous", 52.0, P_BANDE),
              ("M1", "Presse_Etoupe_PG7", "dessous", 59.0, P_ENTREE), ("PV", "Presse_Etoupe_PG7", "gauche", 43.5, P_ENTREE), ("X6", "Presse_Etoupe_PG7", "gauche", 41.0, P_BANDE),
              ("Air", "Aerateur_M12", "gauche", 0.0, P_BANDE), ("S1", "Interrupteur_S1", "droite", 52.0, P_BANDE), ("LoRa", "Antenne_LoRa", "droite", 30.0, P_BANDE),
              ("Air2", "Aerateur_M12", "droite", 0.0, P_BANDE))        # deux aérateurs face à face : l'hydrogène d'une batterie en fin de charge doit pouvoir sortir
PERCAGES = {"Presse_Etoupe_PG7": 12.5, "Interrupteur_S1": 12.0, "Aerateur_M12": 12.0, "Antenne_LoRa": 6.5}                 # diamètres à percer ; l'interrupteur : selon le modèle
MASSES_TRAVERSEES = {"Presse_Etoupe_PG7": 0.006, "Interrupteur_S1": 0.012, "Aerateur_M12": 0.004, "Antenne_LoRa": 0.016}
MASSE = sum(MASSES.values()) + sum(MASSES_TRAVERSEES[t[1]] for t in TRAVERSEES)                 # 2,8 kg

GRIS, ANTHRACITE = cq.Color(0.86, 0.87, 0.88), cq.Color(0.20, 0.20, 0.22)
PLASTIQUE, CAOUTCHOUC = "Plastique (boîte)", "Caoutchouc EPDM"
G.MAT.setdefault(PLASTIQUE, 950.0)
G.MAT.setdefault(CAOUTCHOUC, 1150.0)


def rectangle(l, h, r, y0, prof, depouille=0.0):
    """Pavé à coins arrondis, de y0 à y0 - prof, qui s'élargit de depouille degrés."""
    s = cq.Workplane("XZ", origin=(0, y0, 0)).placeSketch(cq.Sketch().rect(l, h).vertices().fillet(r))
    return s.extrude(prof, taper=-depouille) if depouille else s.extrude(prof)


def dedans(jeu=0.0):
    """Le volume libre à l'intérieur, couvercle fermé, réduit de jeu mm tout autour."""
    e = PAROI + jeu
    corps = rectangle(FOND[0] - 2 * e, FOND[1] - 2 * e, 5, -e, P_CORPS - e + 0.01, DEPOUILLE)
    return corps.union(rectangle(FOND[0] - 2 * e, FOND[1] - 2 * e, 5, -P_CORPS, COUVERCLE[2] - e))


def pose(paroi, u, prof):
    """Repère posé sur la face extérieure d'une paroi, z vers l'extérieur ; x vers le haut à droite et à gauche, vers la droite dessous."""
    a = math.radians(DEPOUILLE)
    e = prof * math.tan(a)
    if paroi == "dessous":
        return cq.Location(cq.Plane(origin=(u, -prof, -FOND[1] / 2 - e), xDir=(1, 0, 0), normal=(0, math.sin(a), -math.cos(a))))
    sg = 1 if paroi == "droite" else -1
    return cq.Location(cq.Plane(origin=(sg * (FOND[0] / 2 + e), -prof, u), xDir=(0, 0, 1), normal=(sg * math.cos(a), math.sin(a), 0)))


def traversees():
    """[(nom de l'instance, pièce, position)] dans le repère de la boîte."""
    return [(f"{piece}_{repere}", piece, pose(paroi, u, prof)) for repere, piece, paroi, u, prof in TRAVERSEES]


def corps():
    c = rectangle(*FOND, 7, 0, P_CORPS, DEPOUILLE).cut(rectangle(FOND[0] - 2 * PAROI, FOND[1] - 2 * PAROI, 5, -PAROI, P_CORPS, DEPOUILLE))
    t = math.tan(math.radians(DEPOUILLE)) * ENTREES["prof"]
    for x, z in TROUS_FOND:
        c = c.cut(cyl_y(D_FOND, PAROI + 2, x, -PAROI - 1, z))
    for _n, piece, loc in traversees():
        c = c.cut(cyl_z(PERCAGES[piece], 3 * PAROI, z=-2 * PAROI).val().moved(loc))
    for sg in (-1, 1):                                             # entrées de câble : deux cercles en creux, comme sur la boîte
        for d in (ENTREES["d"], 14.0):
            for x in ENTREES["long"]:
                c = c.cut(G.ring_z(d, d - 2.4, 0.8, 0).translate((x, -ENTREES["prof"], sg * (FOND[1] / 2 + t) - 0.4 - sg * 0.2)))
            for z in ENTREES["court"]:
                c = c.cut(G.ring_z(d, d - 2.4, 0.8, 0).rotate((0, 0, 0), (0, 1, 0), 90).translate((sg * (FOND[0] / 2 + t) - 0.4 - sg * 0.2, -ENTREES["prof"], z)))
    return c


def couvercle():
    l, h, e = COUVERCLE
    c = rectangle(l, h, 11, -P_CORPS, e).cut(rectangle(l - 2 * PAROI, h - 2 * PAROI, 9, -P_CORPS + 0.01, e - PAROI + 0.01))
    r = 2 * math.tan(math.radians(DEPOUILLE)) * P_CORPS
    c = c.union(rectangle(l - 1, h - 1, 10.5, -P_CORPS, 2.0).cut(rectangle(FOND[0] + r - 2 * PAROI, FOND[1] + r - 2 * PAROI, 5, -P_CORPS + 1, 4.0)))     # rebord où il s'appuie
    for x in (-VIS_COUVERCLE[0], VIS_COUVERCLE[0]):
        for z in (-VIS_COUVERCLE[1], VIS_COUVERCLE[1]):
            c = c.cut(cyl_y(8.0, 1.5, x, -PROFONDEUR, z))          # tête de vis en creux
    return c


def bloc(cotes):
    return box_span(*cotes)


def batterie():
    b = bloc(BATTERIE).edges().chamfer(1.5)
    for x in (-80.0, -16.0):                                       # bornes, en haut
        b = b.union(box_span(x - 3, x + 3, -32, -24, BATTERIE[5] - 0.5, BATTERIE[5] + BORNES))
    return b


def plaque():
    x0, x1, y0, y1, z0, z1 = PLAQUE
    b = BORD_PLAQUE
    return box_span(x0, x1, y1 - E_PLAQUE, y1, z0, z1).union(box_span(x0 + b, x1 - b, y0, y1 - E_PLAQUE + 0.1, z0 + 1.5, z1 - 1.5))


def support_plaque():
    """Support imprimé de la plaque, collé sur la face du régulateur (adhésif double face) : elle glisse par le haut dans deux rainures, jusqu'à une butée.
    S'imprime à plat, contre le régulateur en bas, sans support."""
    x0, x1, _y0, y1, z0, z1 = PLAQUE
    fond, e, j = REGULATEUR[2] - 0.6, 2.0, 0.25                    # 0,6 mm d'adhésif écrasé
    s = None
    for sg, x in ((-1, x0), (1, x1)):                              # profil d'un rail (x, y) : aile sous la plaque, rainure, lèvre à 45°
        d = lambda u, y: (x + sg * u, y)
        p = [d(j + e, fond), d(-4.0, fond), d(-4.0, fond - 2.4), d(-1.0, fond - 5.4), d(-2.5, y1 + 1.5), d(-2.5, y1 + j), d(j, y1 + j), d(j, y1 - E_PLAQUE - j), d(-2.0, y1 - E_PLAQUE - 2.0 - 2 * j),
             d(-2.0, y1 - E_PLAQUE - 3.2 - 2 * j), d(j + e, y1 - E_PLAQUE - 3.2 - 2 * j)]
        r = cq.Workplane("XY").polyline(p).close().extrude(z1 - z0 - 3.0).translate((0, 0, z0 - 2.0))
        s = r if s is None else s.union(r)
    for z in (z0 - 2.0, z1 - 19.0):                                # deux traverses, contre le régulateur
        s = s.union(box_span(x0 - j - e, x1 + j + e, fond - 2.4, fond, z, z + 14.0))
    return s.union(box_span(x0 + 8, x1 - 8, y1 - E_PLAQUE - 1.5, fond, z0 - 2.0 - 1.6, z0 - 0.2).cut(box_span(x0 + 14, x1 - 14, -99, fond - 2.4, -99, 99)))       # butée du bas


def wattmetres():
    return bloc(WATTMETRES[0]).union(bloc(WATTMETRES[1]))


# --- les accessoires : z = 0 sur la face extérieure de la paroi, z vers l'extérieur ---------------------------------------------------------
def presse_etoupe(cable=True):
    """PG7 : collerette et écrou de serrage dehors, filetage et contre-écrou dedans, avec l'amorce du câble."""
    s = cyl_z(19, 5).union(cyl_z(16, 14, z=5).faces(">Z").edges().fillet(4)).union(cyl_z(12.3, 8, z=-8)).union(cyl_z(20, 5, z=-PAROI - 5.1))
    return s.union(cyl_z(5.5, 48, z=-10)) if cable else s


def interrupteur():
    """Petit interrupteur à levier, sous son capuchon de silicone."""
    s = cyl_z(17, 3).union(cyl_z(12, 14, z=3).faces(">Z").edges().fillet(4)).union(cyl_z(11.8, 9, z=-9)).union(cyl_z(17, 3, z=-PAROI - 3.1))
    return s.union(box_span(-6.5, 6.5, -6.5, 6.5, -23, -9))


def aerateur():
    return cyl_z(17, 9).faces(">Z").edges().fillet(2).union(cyl_z(11.8, 10, z=-10)).union(cyl_z(17, 4, z=-PAROI - 4.1))


def antenne():
    """Antenne 868 MHz articulée sur sa traversée SMA, rabattue vers le bas (-x)."""
    s = cyl_z(9, 3).union(cyl_z(6.3, 26, z=-12)).union(cyl_z(11, 2.5, z=-PAROI - 2.6)).union(cq.Workplane("XY").sphere(5.5).translate((0, 0, 16)))
    return s.union(G.cyl_dir(9.5, 105, (0, 0, 16), (-1, 0, 0)))


def cables():
    """Place pour plier les fils derrière chaque traversée, au bout du filetage : 25 mm (10 et 12 derrière l'interrupteur et l'antenne, rien derrière l'aérateur)."""
    fin = {"Presse_Etoupe_PG7": (-33, 25), "Interrupteur_S1": (-33, 10), "Antenne_LoRa": (-24, 12)}
    return {n: cyl_z(10, fin[p][1], z=fin[p][0]).val().moved(loc) for n, p, loc in traversees() if p in fin}


def enregistrer():
    """La boîte et son contenu dans G.PARTS, et leurs masses."""
    G.reg("Boite_Corps", corps(), PLASTIQUE, GRIS, "Boîte de dérivation étanche IP55, 220 x 170 x 90 : corps")
    G.reg("Boite_Couvercle", couvercle(), PLASTIQUE, GRIS, "Boîte de dérivation étanche IP55, 220 x 170 x 90 : couvercle, vers l'arrière")
    G.reg("Batterie_12V", batterie(), PLASTIQUE, ANTHRACITE, "Batterie au plomb étanche 12 V 5 Ah, debout")
    G.reg("Regulateur_Charge", bloc(REGULATEUR).edges("|Y").fillet(4), PLASTIQUE, cq.Color(0.10, 0.42, 0.80), "Régulateur de charge 110 x 80 x 25")
    G.reg("Plaque_Electronique", plaque(), PLASTIQUE, cq.Color(0.80, 0.66, 0.38), "Plaque à pastilles 7 x 10 cm et ses modules")
    G.reg("Support_Plaque", support_plaque(), "PETG", G.COL["chape"], "Support imprimé de la plaque électronique")
    G.reg("Wattmetres", wattmetres(), PLASTIQUE, cq.Color(0.10, 0.45, 0.30), "Wattmètres INA219 : A4 (panneau) et A5 (12 V)")
    G.reg("Presse_Etoupe_PG7", presse_etoupe(), PLASTIQUE, ANTHRACITE, "Presse-étoupe PG7 et l'amorce de son câble")
    G.reg("Interrupteur_S1", interrupteur(), PLASTIQUE, cq.Color(0.75, 0.10, 0.10), "Interrupteur étanche S1, sous capuchon")
    G.reg("Aerateur_M12", aerateur(), PLASTIQUE, ANTHRACITE, "Aérateur à membrane M12")
    G.reg("Antenne_LoRa", antenne(), PLASTIQUE, ANTHRACITE, "Antenne LoRa 868 MHz articulée, sur sa traversée SMA")
    G.MASS_TARGET.update(MASSES)
    G.MASS_TARGET.update(MASSES_TRAVERSEES)
    return list(MASSES)


def controler():
    """Tout tient dans la boîte fermée, rien ne se touche, et il reste la place de plier les fils derrière chaque traversée."""
    l = {"batterie": batterie(), "régulateur": bloc(REGULATEUR), "plaque": plaque(), "support": support_plaque(), "wattmètres": wattmetres()}
    d, l = dedans().val(), {n: w.val() for n, w in l.items()}
    for n, s in l.items():
        assert s.cut(d).Volume() < 1e-3, f"{n} : ne tient pas dans la boîte"
    tetes = {f"vis {x:+.0f}, {z:+.0f}": cyl_y(16, 5.5, x, -PAROI - 5.5, z).val() for x, z in TROUS_FOND}
    acces = {f"clé de la vis {x:+.0f}, {z:+.0f}": cyl_y(5, 70, x, -84, z).val() for x, z in TROUS_FOND if x > 0}      # à droite, sans rien démonter
    forme = {"Presse_Etoupe_PG7": presse_etoupe(), "Interrupteur_S1": interrupteur(), "Aerateur_M12": aerateur(), "Antenne_LoRa": antenne()}
    passe = {n: forme[p].val().moved(loc) for n, p, loc in traversees()}
    tout = {**l, **tetes, **passe, **{f"fils {n}": c for n, c in cables().items()}}
    noms = list(tout)
    for i, a in enumerate(noms):
        for b in noms[i + 1:]:
            if a not in b:
                assert tout[a].intersect(tout[b]).Volume() < 1e-3, f"{a} et {b} se touchent"
    for n, c in acces.items():
        for a in list(l) + list(passe):
            assert c.intersect(tout[a]).Volume() < 1e-3, f"{n} : {a} gêne"
    b = d.BoundingBox()
    print(f"dedans : {FOND[0] - 2 * PAROI:.0f} x {FOND[1] - 2 * PAROI:.0f} mm au fond, {b.ylen:.0f} mm de profondeur ; contenu : tout tient, "
          f"{BATTERIE[2] - b.ymin:.0f} mm entre la batterie et le couvercle, {REGULATEUR[0] - BATTERIE[1]:.0f} entre la batterie et le régulateur, "
          f"{b.xmax - math.tan(math.radians(DEPOUILLE)) * 71 - REGULATEUR[1]:.0f} de couloir de câblage à droite, {REGULATEUR[4] + FOND[1] / 2 - PAROI:.0f} sous le régulateur")
    print(f"{len(TRAVERSEES)} traversées : place pour les écrous et les fils derrière chacune")
    print("masses (kg) : " + ", ".join(f"{k} {v:.2f}" for k, v in MASSES.items()) + f" ; en tout {MASSE:.2f}")


# --- le plan de perçage --------------------------------------------------------------------------------------------------------------
QUOI = {"M1": "moteur d'élévation", "M2": "moteur d'azimut", "S2": "fin de course", "B1": "capteur Hall", "PV": "panneau", "X6": "capteur solaire", "Air": "aérateur", "Air2": "aérateur", "S1": "interrupteur S1",
        "LoRa": "antenne LoRa"}


def plan(chemin):
    """La boîte vue de derrière, couvercle enlevé, ses côtés rabattus autour du fond : tous les trous à percer, cotés en mm."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, FancyBboxPatch, Rectangle
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13})
    (L, H), P, ecart = FOND, P_CORPS, 10.0
    encre, pale, rouge, bleu = "#1f2a36", "#eef1f4", "#c5003e", "#1f5fa8"
    fig = plt.figure(figsize=(17.6, 11.9))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(-222, 222)
    ax.set_ylim(-203, 97)
    ax.set_aspect("equal")
    ax.axis("off")
    faces = {"droite": (L / 2 + ecart, -H / 2, P, H), "gauche": (-L / 2 - ecart - P, -H / 2, P, H), "dessous": (-L / 2, -H / 2 - ecart - P, L, P), "fond": (-L / 2, -H / 2, L, H)}
    for x, y, l, h in faces.values():
        ax.add_patch(FancyBboxPatch((x + 5, y + 5), l - 10, h - 10, boxstyle="round,pad=5", fc=pale, ec=encre, lw=2))

    def place(paroi, u, prof):
        return (u, -H / 2 - ecart - prof) if paroi == "dessous" else ((1 if paroi == "droite" else -1) * (L / 2 + ecart + prof), u)

    def cote(a, b, texte, dx=0.0, dy=0.0, rot=0, couleur=encre):
        ax.annotate("", a, b, arrowprops=dict(arrowstyle="<->", color=couleur, lw=1.4, shrinkA=0, shrinkB=0))
        ax.text((a[0] + b[0]) / 2 + dx, (a[1] + b[1]) / 2 + dy, texte, ha="center", va="center", rotation=rot, color=couleur, fontsize=13, bbox=dict(fc="white", ec="none", pad=1.2))
    for (x0, x1, _y0, _y1, z0, z1), nom in ((BATTERIE, "batterie,\ndebout"), (REGULATEUR, "régulateur,\nplaque devant"), (WATTMETRES[0], ""), (WATTMETRES[1], "")):
        ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fc="#dfe5ea", ec="#9aa7b3", lw=1, ls="--"))
        ax.text((x0 + x1) / 2, (z0 + z1) / 2 - (22 if x0 == REGULATEUR[0] else 4), nom, ha="center", va="center", color="#6b7885", fontsize=13)
    ax.text((WATTMETRES[0][0] + WATTMETRES[1][1]) / 2, WATTMETRES[1][5] + 5, "wattmètres", ha="center", va="center", color="#6b7885", fontsize=13)
    for paroi, us in (("dessous", ENTREES["long"]), ("droite", ENTREES["court"]), ("gauche", ENTREES["court"])):
        for u in us:
            for d in (ENTREES["d"], 23.0, 14.0):
                ax.add_patch(Circle(place(paroi, u, P_ENTREE), d / 2, fc="none", ec="#b9c3cc", lw=1))
    for x, z in TROUS_FOND:
        ax.add_patch(Circle((x, z), D_FOND / 2 + 0.4, fc="white", ec=rouge, lw=3))
    for repere, piece, paroi, u, prof in TRAVERSEES:
        x, y = place(paroi, u, prof)
        ax.add_patch(Circle((x, y), PERCAGES[piece] / 2, fc="white", ec=bleu, lw=3))
        if paroi == "dessous":
            ax.text(x, y - 0.3, repere, ha="center", va="center", color=bleu, fontsize=13, weight="bold")
        elif repere == "X6":
            ax.text(x, y - 15, QUOI[repere].replace(" ", "\n"), ha="center", va="center", color=bleu, fontsize=13)
        else:
            sg = 1 if paroi == "droite" else -1
            ax.text(x - sg * (PERCAGES[piece] / 2 + 3), y, QUOI[repere], ha="right" if sg > 0 else "left", va="center", color=bleu, fontsize=13, bbox=dict(fc=pale, ec="none", pad=1.5))
    # cotes du fond
    (xv, zv), g, b = VIS_FOND, -L / 2, -H / 2
    cote((-xv, zv + 10), (xv, zv + 10), f"{2 * xv:.0f}", couleur=rouge, dx=62)
    cote((g, zv), (-xv, zv), f"{L / 2 - xv:.0f}", couleur=rouge, dy=6)
    cote((-xv, b), (-xv, zv), f"{H / 2 + zv:.0f}", rot=90, couleur=rouge, dx=6)
    # cotes des côtés
    for paroi, sg in (("droite", 1), ("gauche", -1)):
        x = sg * (L / 2 + ecart)
        cote((x, H / 2 + 6), (x + sg * P_BANDE, H / 2 + 6), f"{P_BANDE:.0f} du fond", dy=6)
        for i, (_r, _p, _q, u, prof) in enumerate(t for t in TRAVERSEES if t[2] == paroi and t[4] == P_BANDE):
            xc = x + sg * (P + 7 + 9 * i)
            ax.plot([x + sg * (prof + 7), xc], [u, u], color="#9aa7b3", lw=0.8)
            cote((xc, H / 2), (xc, u), f"{H / 2 - u:.0f}", rot=90)
    y = -H / 2 - ecart
    cote((L / 2 + 8, y), (L / 2 + 8, y - P_BANDE), f"{P_BANDE:.0f} du fond", rot=90, dx=7)
    for i, (_r, _p, _q, u, prof) in enumerate(sorted((t for t in TRAVERSEES if t[2] == "dessous" and t[4] == P_BANDE), key=lambda t: -t[3])):
        yc = y - P - 7 - 9 * i
        ax.plot([u, u], [y - prof - 7, yc], color="#9aa7b3", lw=0.8)
        cote((L / 2, yc), (u, yc), f"{L / 2 - u:.0f}", dx=0)
    for nom, (x, y0, l, h) in faces.items():
        if nom == "fond":
            ax.text(47, -62, "FOND\n(contre les consoles)", ha="center", va="center", fontsize=15, weight="bold", color=encre)
        else:
            t, dx, dy = {"droite": ("CÔTÉ DROIT", l / 2, 8), "gauche": ("CÔTÉ GAUCHE", l / 2, 8), "dessous": ("DESSOUS", 26, 12)}[nom]
            ax.text(x + dx, y0 + dy, t, ha="center", va="center", fontsize=15, weight="bold", color=encre)
    noir = [("Boîte vue de derrière, couvercle", encre, "normal"), ("enlevé, côtés rabattus. Cotes en mm.", encre, "normal"), ("", encre, "normal"), (f"Rouge : {len(TROUS_FOND)} trous de {D_FOND:g}".replace(".", ","), rouge, "bold"), ("Bleu : 6 presse-étoupes, trous de 12,5 ;", bleu, "bold"),
            ("2 aérateurs, trous de 12 ; antenne 6,5 ;", bleu, "bold"), ("interrupteur selon son modèle", bleu, "bold"), ("Sans cote : au centre du rond en relief", bleu, "normal")] + [(f"{k} : {QUOI[k]}", bleu, "normal") for k in ("M1", "M2", "S2", "B1")]
    for i, (t, c, w) in enumerate(noir):
        ax.text(-218, -97 - 7.6 * i, t, ha="left", va="center", fontsize=13.5, color=c, weight=w)
    fig.savefig(chemin, dpi=110, facecolor="white")
    plt.close(fig)
    print("écrit :", os.path.relpath(chemin, G.REPO if hasattr(G, "REPO") else os.getcwd()))


if __name__ == "__main__":
    controler()
    if "plan" in sys.argv[1:]:
        plan(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs (extra)", "explications", "boite_percage.png"))
