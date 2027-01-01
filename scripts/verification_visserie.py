#!/usr/bin/env python3
"""
Cas terrestre : chaque vis de la tête fait-elle un travail utile, et sa dimension suffit-elle ?

Pour chaque groupe de vis, l'effort le plus dur qu'il puisse recevoir est comparé à ce que tiennent la vis, le plastique sous sa tête et son écrou, ou le
frottement des pièces serrées. Le plus petit des rapports est donné : au-dessus de 1, ça tient.
Cas les plus durs : le moteur le plus fort imaginable, bloqué ; 10 kg posés sur la boîte de l'électronique ; 5 kg poussés sur le haut d'un bras ou de la boîte ; le
tracker entier, trépied compris, soulevé par son panneau ; quelqu'un de 20 kg appuyé sur la tête (trépied).

Tout est calculé, rien n'est mesuré. Le PETG se tasse : on ne compte que la moitié du serrage.
Visserie des sachets de magasin : acier zingué courant, écrous ordinaires, rondelles moyennes (12 mm pour M5, 18 mm pour M8).
Écrit « Cas Terrestre (démonstration)/Partie Matière/Calculs/ » : visserie.csv et visserie.png.      Utilisation : python scripts/verification_visserie.py   (quelques secondes)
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
RM = 420.0                                                      # MPa : acier 4.8, le plus faible des sachets de vis, rupture ; cisaillement : 60 %
PETG, PETG_COUCHES, ALU = 45.0, 16.0, 110.0                     # MPa : dans les couches, en travers ; aluminium du cadre et des barres
GLISSE, TASSE = 0.2, 0.5                                        # frottement de deux pièces serrées ; part du serrage qui reste une fois le plastique tassé
serre = lambda d, couple: couple / (0.2 * d) * 1000             # N : serrage donné par un couple (N·m) sur une vis de diamètre d (mm)
COUPLE, MORS, AXE = {3: 0.3, 5: 0.7, 8: 4.0}, 0.5, 1.0          # N·m, avec des écrous ordinaires (un écrou frein en prendrait 0,3 de plus en M5, 1 en M8) ; mors du trépied ; M8 de l'axe d'élévation
anneau = lambda dehors, dedans: math.pi / 4 * (dehors ** 2 - dedans ** 2)
RONDELLE_5, RONDELLE_8 = anneau(F.RONDELLE_5[0], 5.6), anneau(F.RONDELLE_8[0], 8.4)             # mm² de plastique sous une rondelle
ecrou = lambda plats, trou: math.sqrt(3) / 2 * plats ** 2 - math.pi / 4 * trou ** 2            # mm² de plastique sous un écrou
ECROU_CHANFREINE, TETE_3 = anneau(7.6, 5.6), anneau(5.6, 3.5)   # mm² : écrou M5 dont les coins sont arrondis ; tête ronde M3
ECROU_3 = 19.05 * 3.2 * PETG_COUCHES                             # N : un écrou M3 du socle, qui traverserait les 3,2 mm de plastique devant lui (tour de l'écrou x épaisseur, entre les couches)

FORT = VM.CALE_FORT / 1000 * F.ZR * float(VM.rendement(VM.FROTTEMENT[0]))                       # N·m à la roue : moteur le plus fort, très bien graissé
POUSSE, ECARTE = FORT / F.RP * 1000, FORT / F.RP * 1000 * math.tan(F.ALPHA)                    # N : le long de la vis sans fin ; en travers
TETE, TREPIED = 5.8, 1.0                                        # kg, estimés, avec le panneau et la boîte
KG5, KG10 = 5 * g, 10 * g


def tirage(d, force):
    return SECTION[d] * RM / force


def cisaillement(d, force):
    return 0.6 * SECTION[d] * RM / force


def par_ferrure(trous):
    """N : effort sur la vis la plus chargée de la ferrure du secteur, qui transmet le couple du moteur le plus fort, bloqué."""
    y, z = (sum(t[i] for t in trous) / len(trous) for i in (0, 1))
    r = [math.hypot(a - y, b - z) for a, b in trous]
    return FORT * 1000 * max(r) / sum(q * q for q in r)


def vis():
    """[(groupe, référence, nombre, ce qu'elle fait, cas le plus dur, effort par vis en N, {ce qui pourrait céder : rapport})]"""
    # pied d'un bras : 5 kg poussés de côté tout en haut ; l'éclisse tire en haut, le moyeu en bas (ou l'inverse). Les crêtes, à 45°, cherchent à sortir de leurs
    # rainures : ce sont les deux vis du pied qui les y gardent
    levier = (F.ZP[1] - F.ECLISSE["ep"] / 2) - (F.ZP[0] - 5.5)
    bras = KG5 * (F.ZT - sum(F.ZP) / 2) / levier * (1 - GLISSE) / (1 + GLISSE) / 2
    # potence : ses deux crêtes l'empêchent de tourner, tant que le boulon central les garde dans leurs rainures
    potence = FORT * 1000 / 12.0 * (1 - GLISSE) / (1 + GLISSE)      # N : à 12 mm de l'axe en moyenne
    # fond : 10 kg posés derrière la boîte, plus la boîte ; la base pivote sur son bord, du côté de la boîte. La boîte tourne avec la tête : on prend le pire azimut
    couple, fond = (KG10 * 110 + BO.MASSE * g * 90), 0.0
    for azimut in range(0, 360, 5):
        bras_ = [31 - F.R_VIS_FOND * math.cos(math.radians(a - azimut)) for a in F.A_VIS_FOND]
        fond = max(fond, couple * max(bras_) / sum(b * b for b in bras_))
    # boîte : 5 kg tirés en arrière, tout en haut ; elle pivote sur le bas de son fond
    haut, bas = BO.COUVERCLE[1] / 2 - BO.VIS_FOND[1], BO.VIS_FOND[1] + BO.FOND[1] / 2
    boite = KG5 * (haut + bas) / bas / 2
    lever = (TETE + TREPIED) * g / 2
    moteur = VM.CALE_FORT / G.MOT_28["entraxe"]
    couronne = FORT * 1000 / math.hypot(*F.TROUS_COURONNE[0]) / len(F.TROUS_COURONNE)
    ferrure, ferrure_2 = par_ferrure(F.VIS_FERR[1]), max(par_ferrure([v for v in F.VIS_FERR[1] if v != perdue]) for perdue in F.VIS_FERR[1])
    barre = 160.0 / len(TR.VIS_PLAT)                            # N : verification_trepied.py, quelqu'un de 20 kg appuyé sur la tête
    f5, f8, mors = serre(5, COUPLE[5]) * TASSE, serre(8, COUPLE[8]) * TASSE, serre(5, MORS)
    return [
        ("Pieds des bras", "M5 × 40", 4, "serrent l'éclisse, les deux bras et le moyeu : une seule poutre", "5 kg poussés sur le haut d'un bras", bras,
         {"vis": tirage(5, bras), "plastique sous l'écrou": PETG * ecrou(8, 5.6) / bras, "les pièces s'écartent": f5 / bras}),
        ("Boulon central", "M8 × 80", 1, "serre la potence, le moyeu et sa bague ; garde les couches du tube comprimées", "moteur d'azimut le plus fort, bloqué", potence,
         {"vis": tirage(8, f8), "plastique sous la rondelle": PETG * RONDELLE_8 / (f8 / TASSE), "la potence tourne": f8 / potence}),
        ("Berceaux", "M5 × 25", 4, "bloquent chaque berceau une fois le jeu des dents réglé", "moteur le plus fort, bloqué", ECARTE / 2,
         {"le berceau glisse": 2 * f5 * GLISSE / ECARTE, "vis": tirage(5, f5), "plastique sous la rondelle": PETG * RONDELLE_5 / (f5 / TASSE)}),
        ("Paliers de l'axe", "M5 × 25", 4, "tiennent le panneau en haut des bras", "le tracker entier soulevé par son panneau", lever / 2,
         {"le palier glisse": 2 * f5 * GLISSE / lever, "vis": cisaillement(5, lever / 2)}),
        ("Consoles de la boîte", "M5 × 25", 2, "gardent le crochet de chaque console dans son encoche", "5 kg tirés vers le haut", KG5 / 2,
         {"vis": cisaillement(5, KG5 / 2), "plastique": PETG * 5 * 6 / (KG5 / 2)}),
        ("Fond de la boîte", "M5 × 25", 2, "plaquent la boîte contre ses consoles, qui portent son poids", "5 kg tirés en arrière, en haut de la boîte", boite,
         {"vis": tirage(5, boite), "plastique sous l'écrou": PETG * ecrou(8, 5.6) / boite, "fond de la boîte sous la rondelle": 15.0 * math.pi * F.RONDELLE_5[0] * BO.PAROI / boite}),
        ("Mors du trépied", "M5 × 40", 2, "serrent toute la tête sur le manchon", "verification_base.py", mors, {"vis": tirage(5, mors), "plastique sous les rondelles": PETG * RONDELLE_5 / mors}),
        ("Rallonges du trépied", "M5 × 12", 12, "tiennent les plats dans les barres ; deux par bout, pour que la jambe ne s'ouvre pas si l'une lâche", "20 kg appuyés sur la tête", barre,
         {"vis": cisaillement(5, barre), "barre en aluminium de 1 mm": ALU * 5 * TR.BARRE["e"] / barre}),
        ("Axe d'élévation", "M8 × 40 et × 30", 2, "sont l'axe : le panneau tourne dessus", "le tracker entier soulevé par son panneau", lever, {"vis": cisaillement(8, lever)}),
        ("Moteurs", "M3 × 12", 4, "empêchent chaque moteur de tourner sur lui-même", "moteur le plus fort, bloqué", moteur,
         {"vis": cisaillement(3, moteur), "plastique": PETG * 3 * 6 / moteur}),
        ("Ferrures du panneau", "M3 × 12", 5, f"trois à droite transmettent au cadre l'effort du moteur d'élévation (si l'une se desserre, les deux autres tiennent ×{ALU * 3 * 1.5 / ferrure_2:.1f}) ; deux à gauche",
         "moteur le plus fort, bloqué", ferrure, {"vis": cisaillement(3, ferrure), "plastique": PETG * 3 * 7 / ferrure, "cadre en aluminium de 1,5 mm": ALU * 3 * 1.5 / ferrure}),
        ("Couronne", "M3 × 12", 3, "empêchent la grande roue d'azimut de tourner", "moteur le plus fort, bloqué", couronne,
         {"vis": cisaillement(3, couronne), "plastique": PETG * 3 * (F.Z_VOILE - F.TETE_M3 - F.Z_SOCLE) / couronne}),
        ("Fond du socle", "M3 × 12", 3, "tiennent toute la tête sur le fond serré au trépied", "10 kg posés derrière la boîte", fond,
         {"vis": tirage(3, fond), "plastique devant l'écrou": ECROU_3 / fond}),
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


# ce que la tête précédente avait, et pourquoi il n'y en a plus autant : (groupe, vis avant, vis maintenant, raison)
RETIREES = (
    ("Éclisse et cœur de la potence", 8, 1, "un boulon central M8 tient la potence ; l'éclisse reste, prise sous les 4 boulons des pieds et calée par des crêtes"),
    ("Tube du moyeu", 4, 0, "le même boulon central le traverse et le garde comprimé"),
    ("Berceaux et paliers", 16, 8, "chaque pièce entoure ou coiffe déjà un tenon : deux boulons en diagonale suffisent"),
    ("Consoles et boîte", 8, 4, "un crochet porte le poids de la boîte, un boulon l'empêche de se décrocher"),
    ("Ferrures", 8, 5, "trois vis du côté du moteur, deux de l'autre"),
    ("Couronne", 6, 3, "trois points font un plan ; chacune ne porte que 70 N"),
    ("Rallonges du trépied", 12, 12, "une seule par bout tiendrait 3,4 fois la plus forte traction, mais si elle lâchait, la jambe s'ouvrirait"),
    ("Capteur solaire", 4, 1, "le boîtier glisse dans des rails, un rebord empêche l'équerre de tourner"),
    ("Fin de course", 4, 1, "le micro-rupteur s'enfile sur deux pions imprimés"),
    ("Plaque électronique et wattmètres", 10, 0, "la plaque glisse dans un support imprimé ; les wattmètres se collent"),
)

# toutes les petites pièces (vis, écrous, rondelles, inserts, entretoises), endroit par endroit : avant, maintenant
ENDROITS = (("Bras, potence, moyeu", 32, 16), ("Berceaux, moteurs, vis sans fin", 36, 20), ("Paliers et axe d'élévation", 38, 16), ("Boîte de l'électronique et consoles", 28, 12),
            ("Ferrures du panneau", 16, 10), ("Socle, couronne, serrage du trépied", 26, 20), ("Barres du trépied", 36, 36), ("Capteur solaire, fin de course", 16, 4),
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
    VM.axe_propre(ax, f"Vis, écrous et rondelles : {avant} petites pièces avant, {apres} maintenant", "nombre de pièces", "")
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
    n5, n3, axe = serre(5, COUPLE[5]), serre(3, COUPLE[3]), serre(8, AXE)
    print(f"serrages : M5 {COUPLE[5]:g} N·m = {n5:.0f} N, {n5 / ecrou(8, 5.6):.0f} MPa sous l'écrou ({n5 / ECROU_CHANFREINE:.0f} si ses coins sont arrondis) ; M3 {COUPLE[3]:g} N·m = {n3:.0f} N, "
          f"{n3 / TETE_3:.0f} MPa sous une tête ronde, et l'écrou du socle traverserait le plastique vers {ECROU_3:.0f} N ; M8 du centre {serre(8, COUPLE[8]):.0f} N, {serre(8, COUPLE[8]) / RONDELLE_8:.0f} MPa ; M8 de l'axe {axe:.0f} N, "
          f"{axe / anneau(12.0, 8.3):.0f} MPa sur la bague ; pour {PETG:.0f} MPa admis")
    assert max(n5 / ECROU_CHANFREINE, n3 / TETE_3, axe / anneau(12.0, 8.3)) < PETG and ECROU_3 / n3 > 1.5, "un serrage écrase le plastique ou le fait traverser par un écrou"
    force, couches, devisse = molette()
    print(f"molette vissée au bout de la vis sans fin, serrée à fond à la main (1 N·m) : {force:.0f} N, {couches:.0f} MPa entre les couches du bout, pour {PETG_COUCHES:.0f} admis ; "
          f"serrée normalement et tassée, il faut encore {devisse:.0f} N·mm pour la dévisser, et l'essai à la ficelle n'en met que 25")
    assert couches < PETG_COUCHES and devisse > 50, "molette : filet imprimé à revoir"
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
