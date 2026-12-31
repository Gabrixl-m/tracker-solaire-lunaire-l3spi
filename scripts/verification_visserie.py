#!/usr/bin/env python3
"""
Cas terrestre : chaque vis de la tête fait-elle un travail utile, et sa dimension suffit-elle ?

Pour chaque groupe de vis, l'effort le plus dur qu'il puisse recevoir est comparé à ce que tiennent la vis, le plastique sous sa tête et son écrou, l'insert, ou le
frottement des pièces serrées. Le plus petit des rapports est donné : au-dessus de 1, ça tient.
Cas les plus durs : le moteur le plus fort imaginable, bloqué ; 10 kg posés sur la boîte de l'électronique ; 5 kg poussés sur le haut d'un bras ou de la boîte ; le
tracker entier, trépied compris, soulevé par son panneau ; quelqu'un de 20 kg appuyé sur la tête (trépied).

Tout est calculé, rien n'est mesuré. Le PETG se tasse : on ne compte que la moitié du serrage.
Écrit « docs (extra)/verification_moteurs/ » : visserie.csv et visserie.png.      Utilisation : python scripts/verification_visserie.py   (quelques secondes)
"""
import csv
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_boite as BO
import generate_fourche as F
import generate_tracker as G
import generate_trepied as TR
import verification_moteurs as VM

g = VM.PESANTEUR
SECTION = {3: 5.03, 4: 8.78, 5: 14.2, 8: 36.6}                  # mm² : section résistante du filet
RM = 700.0                                                      # MPa : inox A2-70, rupture ; cisaillement : 60 %
PETG, PETG_COUCHES, ALU = 45.0, 16.0, 110.0                     # MPa : dans les couches, en travers ; aluminium du cadre et des barres
GLISSE, TASSE = 0.2, 0.5                                        # frottement de deux pièces serrées ; part du serrage qui reste une fois le plastique tassé
serre = lambda d, couple: couple / (0.2 * d) * 1000             # N : serrage donné par un couple (N·m) sur une vis de diamètre d (mm), sans le frottement de l'écrou frein
COUPLE = {5: 1.0, 8: 6.0}                                       # N·m utiles ; à la clé, l'écrou frein en prend environ 0,3 (M5) et 1 (M8) de plus
anneau = lambda dehors, dedans: math.pi / 4 * (dehors ** 2 - dedans ** 2)
RONDELLE_5, RONDELLE_8, TETE_3 = anneau(15, 5.6), anneau(24, 8.4), anneau(5.5, 3.5)            # mm² de plastique sous une rondelle large, sous une tête M3
ecrou = lambda plats, trou: math.sqrt(3) / 2 * plats ** 2 - math.pi / 4 * trou ** 2            # mm² de plastique sous un écrou
INSERT = math.pi * 4.6 * 5.7 * 0.6 * PETG_COUCHES               # N : le plastique qui entoure un insert, cisaillé entre ses couches

FORT = VM.CALE_FORT / 1000 * F.ZR * float(VM.rendement(VM.FROTTEMENT[0]))                       # N·m à la roue : moteur le plus fort, très bien graissé
POUSSE, ECARTE = FORT / F.RP * 1000, FORT / F.RP * 1000 * math.tan(F.ALPHA)                    # N : le long de la vis sans fin ; en travers
TETE, TREPIED = 5.8, 1.0                                        # kg, estimés, avec le panneau et la boîte
KG5, KG10 = 5 * g, 10 * g


def tirage(d, force):
    return SECTION[d] * RM / force


def cisaillement(d, force):
    return 0.6 * SECTION[d] * RM / force


def vis():
    """[(groupe, référence, nombre, ce qu'elle fait, cas le plus dur, effort par vis en N, {ce qui pourrait céder : rapport})]"""
    # pied d'un bras : 5 kg poussés de côté tout en haut ; l'éclisse tire en haut, le moyeu en bas (ou l'inverse). Les crêtes, à 45°, cherchent à sortir de leurs
    # rainures : ce sont les deux vis du pied qui les y gardent
    levier = (F.ZP[1] - F.ECLISSE["ep"] / 2) - (F.ZP[0] - 5.5)
    bras = KG5 * (F.ZT - sum(F.ZP) / 2) / levier * (1 - GLISSE) / (1 + GLISSE) / 2
    # potence : ses deux crêtes l'empêchent de tourner, tant que le boulon central les garde dans leurs rainures
    potence = FORT * 1000 / 12.0 * (1 - GLISSE) / (1 + GLISSE)      # N : à 12 mm de l'axe en moyenne
    # fond : 10 kg posés derrière la boîte, plus la boîte ; une vis tire, les deux autres sont près du bord qui appuie
    couple = (KG10 * 110 + BO.MASSE * g * 90)
    loin, pres = F.R_VIS_FOND + 31, 31 - F.R_VIS_FOND / 2
    fond = couple * loin / (loin ** 2 + 2 * pres ** 2)
    # boîte : 5 kg tirés en arrière, tout en haut ; elle pivote sur le bas de son fond
    haut, bas = BO.COUVERCLE[1] / 2 - BO.VIS_FOND[1], BO.VIS_FOND[1] + BO.FOND[1] / 2
    boite = KG5 * (haut + bas) / bas / 2
    lever = (TETE + TREPIED) * g / 2
    moteur = VM.CALE_FORT / G.MOT_28["entraxe"]
    couronne = FORT * 1000 / math.hypot(*F.TROUS_COURONNE[0]) / len(F.TROUS_COURONNE)
    ferrure = FORT * 1000 / (F.Y_FERR[1] - F.Y_FERR[0])
    barre = 160.0                                               # N : verification_trepied.py, quelqu'un de 20 kg appuyé sur la tête
    f5, f8 = serre(5, COUPLE[5]) * TASSE, serre(8, COUPLE[8]) * TASSE
    return [
        ("Pieds des bras", "M5 × 40", 4, "serrent l'éclisse, les deux bras et le moyeu : une seule poutre", "5 kg poussés sur le haut d'un bras", bras,
         {"vis": tirage(5, bras), "plastique sous l'écrou": PETG * ecrou(8, 5.6) / bras, "les pièces s'écartent": f5 / bras}),
        ("Boulon central", "M8 × 80", 1, "serre la potence, le moyeu et sa bague ; garde les couches du tube comprimées", "moteur d'azimut le plus fort, bloqué", potence,
         {"vis": tirage(8, f8), "plastique sous la rondelle": PETG * RONDELLE_8 / (f8 / TASSE), "la potence tourne": f8 / potence}),
        ("Berceaux", "M5 × 25", 4, "bloquent chaque berceau une fois le jeu des dents réglé", "moteur le plus fort, bloqué", ECARTE / 2,
         {"le berceau glisse": 2 * f5 * GLISSE / ECARTE, "vis": tirage(5, f5)}),
        ("Paliers de l'axe", "M5 × 25", 4, "tiennent le panneau en haut des bras", "le tracker entier soulevé par son panneau", lever / 2,
         {"le palier glisse": 2 * f5 * GLISSE / lever, "vis": cisaillement(5, lever / 2)}),
        ("Consoles de la boîte", "M5 × 25", 2, "gardent le crochet de chaque console dans son encoche", "5 kg tirés vers le haut", KG5 / 2,
         {"vis": cisaillement(5, KG5 / 2), "plastique": PETG * 5 * 6 / (KG5 / 2)}),
        ("Fond de la boîte", "M5 × 25", 2, "plaquent la boîte contre ses consoles, qui portent son poids", "5 kg tirés en arrière, en haut de la boîte", boite,
         {"vis": tirage(5, boite), "plastique sous l'écrou": PETG * ecrou(8, 5.6) / boite, "fond de la boîte sous la rondelle": 15.0 * math.pi * 15 * BO.PAROI / boite}),
        ("Mors du trépied", "M5 × 40", 2, "serrent toute la tête sur le manchon", "verification_base.py", 800.0, {"vis": tirage(5, 800.0)}),
        ("Rallonges du trépied", "M5 × 12", 6, "tiennent les plats dans les barres", "20 kg appuyés sur la tête", barre,
         {"vis": cisaillement(5, barre), "barre en aluminium de 1 mm": ALU * 5 * TR.BARRE["e"] / barre}),
        ("Axe d'élévation", "M8 × 40 et × 30", 2, "sont l'axe : le panneau tourne dessus", "le tracker entier soulevé par son panneau", lever, {"vis": cisaillement(8, lever)}),
        ("Moteurs", "M3 × 12", 4, "empêchent chaque moteur de tourner sur lui-même", "moteur le plus fort, bloqué", moteur,
         {"vis": cisaillement(3, moteur), "plastique": PETG * 3 * 6 / moteur}),
        ("Ferrures du panneau", "M3 × 12", 4, "transmettent au cadre l'effort du moteur d'élévation", "moteur le plus fort, bloqué", ferrure,
         {"vis": cisaillement(3, ferrure), "plastique": PETG * 3 * 7 / ferrure, "cadre en aluminium de 1,5 mm": ALU * 3 * 1.5 / ferrure}),
        ("Couronne", "M3 × 12", 3, "empêchent la grande roue d'azimut de tourner", "moteur le plus fort, bloqué", couronne,
         {"vis": cisaillement(3, couronne), "plastique": PETG * 3 * (F.Z_VOILE - F.TETE_M3 - F.Z_SOCLE) / couronne}),
        ("Fond du socle", "M3 × 12", 3, "tiennent toute la tête sur le fond serré au trépied", "10 kg posés derrière la boîte", fond,
         {"vis": tirage(3, fond), "insert": INSERT / fond}),
        ("Capteur solaire", "M3 × 12", 1, "tient l'équerre sur le cadre ; un rebord l'empêche de tourner", "rafale de 20 m/s", 2.0, {"vis": tirage(3, 2.0)}),
        ("Fin de course", "M3 × 12", 1, "tient son support sur le palier", "le secteur pousse le levier", 2.0, {"vis": tirage(3, 2.0)}),
    ]


def molette():
    """La molette se visse à la main sur un filet imprimé, au bout de la vis sans fin : (serrage en N pour une main très forte, contrainte entre les couches du bout en MPa,
    couple qui la dévisserait une fois le plastique tassé en N·mm). Main : 1 N·m ; plastique sur plastique, frottement 0,25 ; sur la bague du roulement, 0,2."""
    b, main = F.BOUT, 1000.0
    creux, moyen, pas = b["d"] - 2 * b["creux"], b["d"] - b["creux"] - b["jeu"] / 4, b["pas"] / (2 * math.pi)
    filet, face = 0.25 * moyen / 2 / math.cos(math.pi / 4), 0.2 * 5.45
    force = main / (pas + filet + face)
    tire = force / anneau(creux, F.COEUR["trou"])
    tord = force * (pas + filet) * creux / 2 / (math.pi / 32 * (creux ** 4 - F.COEUR["trou"] ** 4))
    return force, tire / 2 + math.hypot(tire / 2, tord), 0.4 * TASSE * force * (filet + face - pas)          # 0,4 : une main normale serre à 0,4 N·m


def sachets():
    """Avec les vis vendues en sachet dans les magasins de bricolage : acier zingué courant (4.8, le plus faible), et rondelles moyennes (12 mm pour M5, 18 mm pour M8) au lieu des
    larges. Le boulon central se serre alors à 5 N·m (4 utiles), pas à 7. {ce qui pourrait céder : rapport}"""
    f5, f8 = serre(5, COUPLE[5]), serre(8, 4.0)
    potence = next(v[5] for v in vis() if v[0] == "Boulon central")
    return {"plastique sous une rondelle M5 de 12 mm": PETG * anneau(12, 5.6) / f5, "plastique sous une rondelle M8 de 18 mm, à 5 N·m": PETG * anneau(18, 8.4) / f8,
            "la potence tourne, à 5 N·m": f8 * TASSE / potence, "plastique sous l'écrou du mors, posé sans rondelle (elle n'entre pas)": PETG * ecrou(8, 5.6) / 500.0,
            "vis en acier 4.8": min(v[6][k] for v in vis() for k in v[6] if k == "vis") * 420.0 / RM}


# ce que la tête précédente avait, et pourquoi il n'y en a plus autant : (groupe, vis avant, vis maintenant, raison)
RETIREES = (
    ("Éclisse et cœur de la potence", 8, 1, "un boulon central M8 tient la potence ; l'éclisse reste, prise sous les 4 boulons des pieds et calée par des crêtes"),
    ("Tube du moyeu", 4, 0, "le même boulon central le traverse et le garde comprimé"),
    ("Berceaux et paliers", 16, 8, "chaque pièce entoure ou coiffe déjà un tenon : deux boulons en diagonale suffisent"),
    ("Consoles et boîte", 8, 4, "un crochet porte le poids de la boîte, un boulon l'empêche de se décrocher"),
    ("Ferrures", 8, 4, "deux vis à 30 mm l'une de l'autre tiennent encore 2,6 fois le pire effort"),
    ("Couronne", 6, 3, "trois points font un plan ; chacune ne porte que 70 N"),
    ("Rallonges du trépied", 12, 6, "le plat est calé dans le U : une M5 tient 3,4 fois la plus forte traction"),
    ("Capteur solaire", 4, 1, "le boîtier glisse dans des rails, un rebord empêche l'équerre de tourner"),
    ("Fin de course", 4, 1, "le micro-rupteur s'enfile sur deux pions imprimés"),
    ("Plaque électronique et wattmètres", 10, 0, "la plaque glisse dans un support imprimé ; les wattmètres se collent"),
)

# toutes les petites pièces (vis, écrous, rondelles, inserts, entretoises), endroit par endroit : avant, maintenant
ENDROITS = (("Bras, potence, moyeu", 32, 16), ("Berceaux, moteurs, vis sans fin", 36, 20), ("Paliers et axe d'élévation", 38, 16), ("Boîte de l'électronique et consoles", 28, 14),
            ("Ferrures du panneau", 16, 8), ("Socle, couronne, serrage du trépied", 26, 20), ("Barres du trépied", 36, 18), ("Capteur solaire, fin de course", 16, 4),
            ("Dans la boîte : plaque, wattmètres", 20, 0))


def graphique():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    fig, ax = plt.subplots(figsize=(10, 5.4))
    avant, apres = (sum(e[i] for e in ENDROITS) for i in (1, 2))
    for i, (_nom, a, b) in enumerate(reversed(ENDROITS)):
        for dy, v, couleur in ((0.2, a, "#b9b9b9"), (-0.2, b, VM.BLEU)):
            ax.barh(i + dy, v, height=0.36, color=couleur, label=("avant" if v is a else "maintenant") if i == 0 else None)
            ax.annotate(str(v), (v, i + dy), xytext=(4, 0), textcoords="offset points", va="center", color=VM.ENCRE, fontsize=9)
    VM.axe_propre(ax, f"Vis, écrous, rondelles et inserts : {avant} petites pièces avant, {apres} maintenant", "nombre de pièces", "")
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=VM.GRILLE, lw=0.8)
    ax.set_yticks(range(len(ENDROITS)), [e[0] for e in reversed(ENDROITS)])
    ax.tick_params(axis="y", colors=VM.ENCRE)
    ax.set_xlim(0, 42)
    ax.legend(["avant", "maintenant"], loc="lower right", frameon=False, labelcolor=VM.ENCRE)
    fig.tight_layout()
    fig.savefig(os.path.join(VM.SORTIE, "visserie.png"), dpi=150)
    plt.close(fig)


def main():
    F.regler()
    lignes, total = [], 0
    print(f"moteur le plus fort, bloqué : {FORT:.1f} N·m à la roue, {POUSSE:.0f} N le long de la vis sans fin, {ECARTE:.0f} N en travers")
    for nom, ref, n, role, cas, effort, tient in vis():
        quoi, k = min(tient.items(), key=lambda t: t[1])
        total += n
        lignes.append([nom, ref, n, role, cas, round(effort), quoi, round(k, 1)])
        print(f"  {nom:24s} {n} × {ref:16s} {effort:5.0f} N ({cas}) ; le plus faible : {quoi}, ×{k:.1f}")
    avant, enleve = 95, sum(a - m for _n, a, m, _r in RETIREES)
    print(f"en tout {total} vis ; {avant} avant")
    for nom, a, m, raison in RETIREES:
        print(f"  {nom:34s} {a:2d} -> {m} : {raison}")
    assert avant - enleve == total, f"le compte n'y est pas : {avant} - {enleve} != {total}"
    assert all(l[-1] >= 2 for l in lignes), "une vis tient moins de deux fois l'effort le plus dur"
    force, couches, devisse = molette()
    print(f"molette vissée au bout de la vis sans fin, serrée à fond à la main (1 N·m) : {force:.0f} N, {couches:.0f} MPa entre les couches du bout, pour {PETG_COUCHES:.0f} admis ; "
          f"serrée normalement et tassée, il faut encore {devisse:.0f} N·mm pour la dévisser, et l'essai à la ficelle n'en met que 25")
    assert couches < PETG_COUCHES and devisse > 50, "molette : filet imprimé à revoir"
    print("avec les vis et les rondelles des sachets de magasin : " + " ; ".join(f"{quoi} ×{k:.1f}" for quoi, k in sachets().items()))
    assert min(sachets().values()) >= 2, "les sachets de magasin ne conviennent pas"
    from generate_liste_visserie import LISTE
    assert sum(e[2] for e in ENDROITS) == sum(q for _t, l in LISTE[1:] for _d, q, _c in l), "compte différent de Liste-visserie.pdf"
    print("petites pièces, avant et maintenant : " + " et ".join(str(sum(e[i] for e in ENDROITS)) for i in (1, 2)))
    if "--rien-ecrire" not in sys.argv:
        graphique()
        with open(os.path.join(VM.SORTIE, "visserie.csv"), "w", newline="", encoding="utf-8") as f:
            e = csv.writer(f)
            e.writerow(["vis", "reference", "nombre", "ce_qu_elle_fait", "cas_le_plus_dur", "effort_par_vis_N", "ce_qui_cederait_en_premier", "securite"])
            e.writerows(lignes)
        print(f"écrit : {VM.SORTIE}")


if __name__ == "__main__":
    main()
