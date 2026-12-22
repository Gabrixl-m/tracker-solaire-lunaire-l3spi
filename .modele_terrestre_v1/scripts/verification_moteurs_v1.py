#!/usr/bin/env python3
"""
ARCHIVE, première tête à fourche : les deux 28BYJ-48 de 12 V peuvent-ils lever, faire tourner et tenir ce qu'ils portent ?

Calcul indépendant de celui de generate_fourche_v1.py (qui prend un moteur de 25 mN·m et un frottement de 0,15) :
  1. masses et centre de gravité recalculés sur les volumes de la CAO, avec les masses volumiques écrites ici ;
  2. couple de poids à chaque élévation, de 5° à 92° ;
  3. couple du moteur selon la batterie, la chute dans l'ULN2003, l'échauffement et la dispersion des moteurs ;
  4. rendement de la vis sans fin selon le frottement, avec l'angle de pression du filet ;
  5. marges : cas défavorable, puis tirage aléatoire de toutes les incertitudes à la fois ;
  6. engrènement vis / roue sur un pas complet : jeu, points durs, tolérance d'impression ;
  7. tenue de chaque maillon entre le moteur et le panneau ;
  8. tenue moteurs coupés, et masses à accrocher pour l'essai réel.

Tout est calculé : rien n'a été mesuré sur une vraie maquette. Le § 9 du README du cas terrestre dit quoi mesurer.

Écrit « .modele_terrestre_v1/verification_moteurs/ » : poids.png, vent.png et marges.csv.
Utilisation : python .modele_terrestre_v1/scripts/verification_moteurs_v1.py [--rien-ecrire]      (environ 1 minute)
"""
import csv
import math
import os
import sys

import numpy as np

RACINE_DEPOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, os.path.join(RACINE_DEPOT, "scripts"))

SORTIE = os.path.join(RACINE_DEPOT, ".modele_terrestre_v1", "verification_moteurs")
PESANTEUR = 9.81

# --- la transmission (cotes de generate_fourche_v1.py) ---------------------------------------------------------------
MODULE, FILETS = 0.8, 1
R_VIS = 6.0                                  # mm, rayon primitif de la vis sans fin
PAS_RAD = MODULE * FILETS / 2                # mm d'avance par radian de la vis (pas de 2,51 mm par tour)
PRESSION = math.radians(20.0)
DENTS = {"élévation": 100, "azimut": 120}
AMINCI, TETE, ENTRAXE_PLUS = 0.30, 0.85, 0.15       # dents amincies (mm), tête du filet (modules), entraxe augmenté (mm)
DEMI_PAS_TOUR = 4075.77                      # demi-pas par tour de l'arbre de sortie du moteur
FREQUENCE = 120.0                            # demi-pas par seconde

# --- le moteur (fiche du 28BYJ-48 de 12 V) ------------------------------------------------------------------------
COUPLE_FICHE = 34.3                          # mN·m, minimum garanti à 120 Hz sous 12 V : démarre et tourne sous cette charge
COUPLE_REFERENCE = 25.0                      # mN·m, valeur « prudente » du README
MAINTIEN_COUPE = 450 * 0.0981                # mN·m, auto-maintien moteur coupé (≥ 450 gf·cm)
FROTTEMENT_INTERNE = 0.45                    # part du courant nominal perdue dans le réducteur (hypothèse, 0,35 à 0,60)

# --- le vent : couple à la roue pour 10 m/s, au niveau du panneau, rafales comprises (varie comme le carré) --------
VENT_10 = {"élévation": 0.35, "azimut": 0.50}

# --- masses volumiques (g/cm³), indépendantes de generate_tracker.py -----------------------------------------------
RHO = {"PETG": 1.27, "Acier": 7.85, "Inox": 7.80, "Alu": 2.70, "Laiton": 8.5, "Autre": 1.5}
PANNEAU_G = 1160.0                           # panneau Velleman SOL10P, pesé
MOTEUR_G = 30.0
PANNEAU = ("Cadre_Panneau", "Lamine_PV", "Cellules_PV", "Boite_Jonction")

# --- incertitudes du tirage aléatoire ------------------------------------------------------------------------------
TIRAGES = 200000
FROTTEMENT = (0.10, 0.18, 0.33)              # PETG graissé (mini, le plus probable, maxi) : 0,57 à 0,80 à sec dans les
FROTTEMENT_SEC = 0.60                        # essais publiés sur du PETG imprimé, divisé par 2,4 à 5 par la graisse


# ---------------------------------------------------------------------------
# 1 et 2. CE QU'IL FAUT PORTER

def matiere(nom, mat):
    if nom.startswith(("Vis_", "Ecrou", "Rondelle", "Roulement", "Tige")) or "Acier" in mat or "inox" in mat:
        return "Acier"
    if mat.startswith("Al "):
        return "Alu"
    return mat if mat in RHO else "Autre"


def masses(flat, part_key, parts):
    """[(chemin, masse en g, x, y, z)] : volume de la CAO x masse volumique ; panneau ramené à sa masse pesée."""
    r = []
    for chemin, forme in flat:
        k = part_key(chemin)
        c = type(forme).centerOfMass(forme)
        m = MOTEUR_G if k.startswith("Moteur_") else forme.Volume() / 1000 * RHO[matiere(k, parts[k][1])]
        r.append([chemin, k, m, c.x, c.y, c.z])
    # verre (3,2 mm) + EVA + face arrière : on lui donne ce qui manque pour retrouver la masse pesée du panneau
    autres = sum(x[2] for x in r if x[1] in PANNEAU and x[1] != "Lamine_PV")
    for x in r:
        if x[1] == "Lamine_PV":
            x[2] = PANNEAU_G - autres
    return r


def bilan(lignes):
    m = sum(x[2] for x in lignes)
    return m / 1000, [sum(x[2] * x[i] for x in lignes) / m for i in (3, 4, 5)]


def lire_cao():
    """Partie qui bascule (repère panneau, origine sur l'axe) et partie qui tourne en azimut, à plat (élévation 90°)."""
    import generate_fourche_v1 as F
    import generate_tracker as G
    zb, zv, _xr = F.construire()
    flat = G.flatten(F.assembler(zv, zb, 90.0, 0.0, True, True, {}))
    tout = masses(flat, G.part_key, G.PARTS)
    bascule = [x for x in tout if "/SA_Panneau/" in x[0]]
    tourne = [x for x in tout if "/SA_Tete_Orientable/" in x[0]]
    mb, cb = bilan(bascule)
    mt, ct = bilan(tourne)
    ma, _ca = bilan(tout)
    return dict(m_bascule=mb, y=cb[1], z=cb[2] - F.ZT, m_tourne=mt, excentre=math.hypot(ct[0], ct[1]), m_tete=ma,
                verre=next(x[2] for x in tout if x[1] == "Lamine_PV"))


def couple_poids(m, y, z, el):
    """Couple du poids autour de l'axe d'élévation (N·m), signé. y, z : centre de gravité dans le repère du panneau (mm)."""
    a = np.radians(el)
    return m * PESANTEUR * (y * np.sin(a) + z * np.cos(a)) / 1000


# ---------------------------------------------------------------------------
# 3 et 4. CE QUE LE MOTEUR PEUT DONNER

def rendement(mu):
    """Vis qui entraîne la roue : couple utile / couple fourni, avec la normale au flanc (angle de pression 20°)."""
    n = 1 / math.sqrt(1 + math.tan(PRESSION) ** 2 + (PAS_RAD / R_VIS) ** 2)
    s = math.hypot(R_VIS, PAS_RAD)
    return PAS_RAD * (n - mu * PAS_RAD / s) / (PAS_RAD * n + mu * R_VIS ** 2 / s)


def couple_moteur(batterie, chute=0.9, d_resistance=0.0, echauffement=15.0, fiche=COUPLE_FICHE, interne=FROTTEMENT_INTERNE):
    """mN·m à l'arbre. Le couple du rotor suit le courant ; une part fixe est perdue dans le réducteur."""
    v = (batterie - chute) / 12.0 / ((1 + d_resistance) * (1 + 0.00393 * echauffement))
    return np.maximum(0.0, fiche * (v - interne) / (1 - interne))


def disponible(axe, moteur, mu, perte_vis=1.0):
    """N·m à la roue ; perte_vis : frottement des 685ZZ et de l'accouplement, en mN·m sur l'arbre de la vis."""
    return np.maximum(0.0, moteur - perte_vis) / 1000 * DENTS[axe] * rendement(mu)


# ---------------------------------------------------------------------------
# 5. TIRAGE ALÉATOIRE

def tirer(cao, axe, vent, gain=1.0, frottement=FROTTEMENT, n=TIRAGES, graine=1):
    """(disponible, nécessaire) en N·m pour n cas tirés au hasard. gain : 1,3 pour les pas entiers."""
    h = np.random.default_rng(graine)
    u, t = (lambda a, b: h.uniform(a, b, n)), (lambda a, b, c: h.triangular(a, b, c, n))
    moteur = gain * couple_moteur(u(11.5, 13.8), u(0.75, 1.1), u(-0.07, 0.07), u(5, 45), t(25, 33, 45), u(0.35, 0.60))
    mu = t(*frottement) if isinstance(frottement, tuple) else np.full(n, frottement)
    dispo = disponible(axe, moteur, mu, u(0.2, 2.0))
    souffle = VENT_10[axe] * (vent / 10) ** 2
    if axe == "élévation":
        m = cao["m_bascule"] * h.normal(1, 0.03, n)
        y, z = cao["y"] + h.normal(0, 1.5, n), cao["z"] + h.normal(0, 2.0, n)
        el = np.linspace(5, 92, 24)
        poids = np.abs(couple_poids(m[:, None], y[:, None], z[:, None], el[None, :])).max(axis=1)     # pire élévation
        besoin = poids + u(0, 0.05) + u(0.001, 0.004) + souffle * u(0.7, 1.3)          # + câbles, 608ZZ, vent
    else:
        pente = np.sin(np.radians(u(0, 5)))                                            # trépied de travers, jusqu'à 5°
        besoin = (u(0.01, 0.04) + cao["m_tourne"] * PESANTEUR * pente * u(0.005, 0.025) + u(0, 0.08)
                  + souffle * u(0.5, 1.1))                                             # 6806ZZ, dévers, câbles, vent
    return dispo, besoin


# ---------------------------------------------------------------------------
# 6. ENGRÈNEMENT

def jeu_denture(z, d_entraxe=0.0, epaisseur=0.0, phases=24):
    """Jeu entre la vis et la roue (mm au primitif) sur un pas complet : (mini, maxi, ondulation du contact).
    epaisseur : surépaisseur d'impression de chaque dent et du filet (mm)."""
    rp, pas = MODULE * z / 2, math.pi * MODULE
    rb, ra, rf = rp * math.cos(PRESSION), rp + MODULE, rp - 1.25 * MODULE
    c = rp + R_VIS + ENTRAXE_PLUS + d_entraxe
    x, h = np.meshgrid(np.linspace(-4, 4, 121), np.linspace(c - ra - 0.02, R_VIS + TETE * MODULE, 61), indexing="ij")
    r, th = np.hypot(x, h), np.arctan2(x, h)                    # autour de l'axe de la vis ; x : largeur de la roue
    dedans = (r <= R_VIS + TETE * MODULE) & (r >= R_VIS - 1.25 * MODULE)
    demi_filet = (pas / 2 + epaisseur) / 2 - math.tan(PRESSION) * (r - R_VIS)

    def inv(a):
        return np.tan(a) - a
    psi = math.pi / (2 * z) - (AMINCI - epaisseur) / (2 * rp)
    droite, gauche = [], []
    for phi in np.linspace(0, 2 * math.pi / z, phases, endpoint=False):
        g = {1: np.inf, -1: np.inf}
        for n in range(-2, 3):
            for s in (1, -1):
                a = n * pas + rp * phi + PAS_RAD * th + s * demi_filet
                rho, ang = np.hypot(c - h, a), np.arctan2(a, c - h)
                ok = dedans & (rho <= ra) & (rho >= rf) & (np.abs(a) <= 4.5)
                if not ok.any():
                    continue
                demi_dent = psi + inv(PRESSION) - inv(np.arccos(np.minimum(1, rb / np.maximum(rho, rb))))
                creux = 2 * math.pi * n / z + phi
                e = s * (creux + s * math.pi / z - ang) - demi_dent
                g[s] = min(g[s], float(e[ok].min()))
        droite.append(g[1] * rp)
        gauche.append(g[-1] * rp)
    somme = np.array(droite) + np.array(gauche)
    return somme.min(), somme.max(), max(np.ptp(droite), np.ptp(gauche))


# ---------------------------------------------------------------------------
# 7. LES MAILLONS

def maillons(couple):
    """[(maillon, sollicitation, résistance, unité)] pour un couple donné à la roue d'élévation (N·m)."""
    effort = couple / 0.040                                     # N, tangentiel à la roue Ø80
    # dent de la roue : effort en tête d'une seule dent, réparti sur 4 mm (contact ponctuel), épaisseur au pied calculée
    z, rp = 100, 40.0
    rf, rb = rp - 1.25 * MODULE, rp * math.cos(PRESSION)
    a = math.acos(rb / rf)
    pied = 2 * rf * (math.pi / (2 * z) - AMINCI / (2 * rp) + math.tan(PRESSION) - PRESSION - math.tan(a) + a)
    dent = 6 * effort * 1.8 / (4.0 * pied ** 2)
    filet = 6 * effort * 1.0 / (5.0 * 1.98 ** 2)                # filet de la vis, imprimé debout (entre couches)
    # vis de pression M3 sur le méplat de la tige Ø8 : bout plat Ø2 à 3,5 mm de l'axe, frottement au dos de la tige
    serrage = 0.25 / (0.20 * 0.003)                             # N, pour 0,25 N·m sur une M3
    tenue = min(serrage, 300.0) * (1.0 + 0.15 * 3.5 + 0.25 * 4.0) / 1000
    tige = 32 * effort * 14.5 / (math.pi * 8 ** 3)              # porte-à-faux de la roue au-delà du 608
    return [("Dent de la roue (PETG)", dent, 50.0, "MPa"), ("Filet de la vis sans fin (PETG, entre couches)", filet, 25.0, "MPa"),
            ("Vis de pression M3 sur le méplat, serrée à 0,25 N·m", couple, tenue, "N·m"),
            ("Tige Ø8 en flexion (acier doux)", tige, 235.0, "MPa"),
            ("Poussée de la vis sur un 685", effort, 280.0, "N"),
            ("4 vis M3 de la ferrure dans le cadre", couple / (4 * 0.0158), 200.0, "N par vis")]


def masse_essai(pire, a_plat, vent):
    """Grammes à 100 mm de l'axe, panneau à plat, pour demander au moteur autant que le pire poids plus le vent."""
    return (pire - a_plat + VENT_10["élévation"] * (vent / 10) ** 2) / (PESANTEUR * 0.1) * 1000


# ---------------------------------------------------------------------------
# GRAPHIQUES

ENCRE, ENCRE2, GRILLE, BLEU, ORANGE = "#191919", "#666666", "#e4e4e4", "#257de0", "#f47230"


def fr(v, n=2):
    return f"{v:.{n}f}".replace(".", ",")


def axe_propre(ax, titre, x, y):
    ax.set_title(titre, loc="left", fontsize=11, color=ENCRE, fontweight="bold", pad=10)
    ax.set_xlabel(x, color=ENCRE2)
    ax.set_ylabel(y, color=ENCRE2)
    ax.grid(axis="y", color=GRILLE, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=ENCRE2, length=0)
    for c in ("top", "right", "left"):
        ax.spines[c].set_visible(False)
    ax.spines["bottom"].set_color("#bdbdbd")


def graphiques(cao):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    os.makedirs(SORTIE, exist_ok=True)
    virgule = FuncFormatter(lambda v, _p: f"{v:g}".replace(".", ","))

    # 1. le poids seul, selon l'élévation
    el = np.linspace(5, 92, 175)
    poids = np.abs(couple_poids(cao["m_bascule"], cao["y"], cao["z"], el))
    d, _b = tirer(cao, "élévation", 0)
    bas, milieu, haut = np.percentile(d, [1, 50, 99])
    fig, ax = plt.subplots(figsize=(9, 4.4))
    ax.fill_between(el, bas, min(haut, 1.2), color=BLEU, alpha=0.12, lw=0)
    ax.plot(el, np.full_like(el, milieu), color=BLEU, lw=2, solid_capstyle="round", label="Ce que le moteur peut donner à la roue")
    ax.fill_between(el, 0, poids, color=ORANGE, alpha=0.12, lw=0)
    ax.plot(el, poids, color=ORANGE, lw=2, solid_capstyle="round", label="Ce que demande le poids du panneau")
    ax.annotate(f"cas courant (médiane) : {fr(milieu)} N·m", (6, milieu), xytext=(0, 6), textcoords="offset points", color=ENCRE)
    ax.annotate(f"cas le plus faible sur 100 : {fr(bas)} N·m", (6, bas), xytext=(0, 6), textcoords="offset points", color=ENCRE2)
    ax.annotate(f"poids : {fr(poids.max())} N·m au plus", (6, poids[0]), xytext=(0, 8), textcoords="offset points", color=ENCRE)
    axe_propre(ax, "Élévation, sans vent : le poids du panneau et le moteur", "élévation du panneau (0° = vertical, 90° = à plat)",
               "couple à la roue (N·m)")
    ax.set_xlim(5, 92)
    ax.set_ylim(0, 1.2)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v:g}°"))
    ax.yaxis.set_major_formatter(virgule)
    ax.legend(loc="upper right", frameon=False, labelcolor=ENCRE, fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(SORTIE, "poids.png"), dpi=150)
    plt.close(fig)

    # 2. avec le vent, les deux axes
    vents = np.linspace(0, 12, 25)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.8), sharey=True)
    for ax, axe in zip(axes, ("élévation", "azimut")):
        q = np.array([[np.percentile(v, [1, 50, 99]) for v in tirer(cao, axe, w, n=40000)] for w in vents])
        for i, (coul, nom) in enumerate(((BLEU, "Disponible (moteur)"), (ORANGE, "Nécessaire (poids, câbles, vent)"))):
            ax.fill_between(vents, q[:, i, 0], np.minimum(q[:, i, 2], 1.4), color=coul, alpha=0.14, lw=0)
            ax.plot(vents, q[:, i, 1], color=coul, lw=2, solid_capstyle="round", label=nom)
        for v, t in ((5, "5 m/s : cahier des charges"), (8, "8 m/s : limite, après essai")):
            ax.axvline(v, color=ENCRE2, lw=1.2, ls=(0, (6, 4)))
            ax.annotate(t, (v, 1.37), xytext=(4, 0), textcoords="offset points", rotation=90, va="top", color=ENCRE2, fontsize=8.5)
        axe_propre(ax, axe.capitalize(), "vent au niveau du panneau, rafales comprises (m/s)", "couple à la roue (N·m)" if axe == "élévation" else "")
        ax.set_xlim(0, 12)
        ax.set_ylim(0, 1.4)
        ax.yaxis.set_major_formatter(virgule)
    h_, l_ = axes[0].get_legend_handles_labels()
    fig.legend(h_, l_, loc="lower center", ncol=2, frameon=False, labelcolor=ENCRE)
    fig.text(0.995, 0.012, "bandes : 98 cas sur 100", ha="right", color=ENCRE2, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(os.path.join(SORTIE, "vent.png"), dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------------------
# RAPPORT

def main():
    cao = lire_cao()
    m, y, z = cao["m_bascule"], cao["y"], cao["z"]
    el = np.arange(5, 92.5, 0.5)
    w = couple_poids(m, y, z, el)
    pire = np.abs(w).max()
    print("1. CE QU'IL FAUT PORTER (volumes de la CAO)")
    print(f"   élévation : {m:.2f} kg basculent, centre de gravité à {z:+.1f} mm devant l'axe et {y:+.1f} mm vers le capteur, "
          f"soit {math.hypot(y, z):.1f} mm")
    print(f"   verre du panneau : {cao['verre']:.0f} g pour retrouver les {PANNEAU_G:.0f} g pesés "
          f"(3,2 mm de verre + EVA + face arrière : environ 815 g)")
    print(f"   azimut : {cao['m_tourne']:.2f} kg tournent, portés par les deux 6806 ; tête complète {cao['m_tete']:.2f} kg")
    print("2. COUPLE DU POIDS À L'AXE D'ÉLÉVATION")
    print("   " + ", ".join(f"{e:.0f}° : {abs(float(couple_poids(m, y, z, e))):.3f}" for e in (5, 15, 30, 45, 60, 75, 90, 92)) + " N·m")
    print(f"   maximum {pire:.3f} N·m ; nul vers {el[np.argmin(np.abs(w))]:.0f}° (le jeu de denture change alors de côté)")

    print("3. LE MOTEUR (mN·m à l'arbre, fiche : > 34,3 à 120 Hz)")
    cas = (("batterie 12,6 V, bobine à 40 °C", (12.6,)), ("batterie 12,0 V, bobine à 45 °C", (12.0, 0.9, 0, 20)),
           ("batterie 11,5 V, 50 °C, bobine à +7 %", (11.5, 1.0, 0.07, 25)), ("batterie 11,0 V, 65 °C, bobine à +7 %", (11.0, 1.0, 0.07, 40)))
    for nom, p in cas:
        print(f"   {nom:40s} {float(couple_moteur(*p)):5.1f}")
    print(f"   vitesse : {FREQUENCE / DEMI_PAS_TOUR * 60:.2f} tr/min ; 90° en {90 / 360 * 100 * DEMI_PAS_TOUR / FREQUENCE / 60:.0f} min (élévation), "
          f"{90 / 360 * 120 * DEMI_PAS_TOUR / FREQUENCE / 60:.0f} min (azimut)")
    inertie = (m * 0.356 ** 2 / 12) / 100 ** 2 + 2.7e-7        # panneau vu par le moteur, + vis, arbre et accouplement
    print(f"   inertie ramenée au rotor : {inertie / 63.68 ** 2 * 1e10:.0f}e-10 kg·m² (moins de 2 % de celle d'un petit rotor) : "
          "le démarrage direct à 120 Hz de la fiche s'applique")
    print("4. RENDEMENT DE LA VIS SANS FIN")
    print("   " + ", ".join(f"µ {fr(k)} : {float(rendement(k)):.2f}" for k in (0.10, 0.15, 0.20, 0.25, 0.33, FROTTEMENT_SEC)))

    print("5. MARGES (couple disponible / couple nécessaire)")
    vents = (0, 5, 6, 8, 10)
    lignes = []
    for axe in ("élévation", "azimut"):
        need = (pire + 0.025 + 0.003) if axe == "élévation" else 0.075
        ref = float(disponible(axe, COUPLE_REFERENCE, 0.15))
        print(f"   {axe}, calcul simple (moteur 25 mN·m, µ 0,15) : {ref:.2f} N·m ; " + ", ".join(
            f"{v} m/s ×{ref / (need + VENT_10[axe] * (v / 10) ** 2):.1f}" for v in vents))
        for nom, gain, mu in (("tirage, demi-pas", 1.0, FROTTEMENT), ("tirage, pas entiers (+30 %)", 1.3, FROTTEMENT),
                              ("tirage, SANS graisse", 1.0, FROTTEMENT_SEC)):
            for v in vents:
                d, b = tirer(cao, axe, v, gain, mu)
                k = d / b
                lignes.append(dict(axe=axe, cas=nom, vent_m_s=v, disponible_median=round(float(np.median(d)), 3),
                                   necessaire_median=round(float(np.median(b)), 3), marge_mediane=round(float(np.median(k)), 2),
                                   marge_1_sur_100=round(float(np.percentile(k, 1)), 2),
                                   echecs_pour_cent=round(100 * float(np.mean(k < 1)), 2)))
            print(f"   {axe}, {nom} : " + ", ".join(
                f"{x['vent_m_s']} m/s ×{x['marge_mediane']:.1f} (×{x['marge_1_sur_100']:.1f} ; {x['echecs_pour_cent']:.1f} %)"
                for x in lignes[-len(vents):]))
    print("   entre parenthèses : le cas le plus faible sur 100, et la part des cas où le moteur décrocherait")

    print("6. ENGRÈNEMENT VIS / ROUE, SUR UN PAS COMPLET")
    for axe, n in DENTS.items():
        a, b, o = jeu_denture(n)
        print(f"   {axe} ({n} dents) : jeu de {a:.2f} à {b:.2f} mm ({math.degrees(a / (0.4 * n)):.2f}° au panneau), contact régulier à {o * 1000:.0f} µm près")
    print("   jeu restant si l'entraxe est trop court et les dents trop épaisses (mm) :")
    for de in (0.0, -0.10, -0.15, -0.20):
        print(f"     entraxe {de:+.2f} : " + ", ".join(f"épaisseur +{e:.2f} → {jeu_denture(100, de, e, 6)[0]:+.2f}" for e in (0.0, 0.05, 0.10, 0.15)))

    print("7. TENUE DE CHAQUE MAILLON (élévation)")
    colonnes = (("poids seul", pire + 0.028), ("5 m/s", pire + 0.028 + 0.0875), ("10 m/s", pire + 0.028 + 0.35))
    table = [maillons(c) for _n, c in colonnes]
    for i, (nom, _s, r, u) in enumerate(table[0]):
        print(f"   {nom:52s} " + " ; ".join(f"{colonnes[j][0]} {table[j][i][1]:.2f} (×{r / table[j][i][1]:.0f})" if r / table[j][i][1] >= 10
              else f"{colonnes[j][0]} {table[j][i][1]:.2f} (×{r / table[j][i][1]:.1f})" for j in range(3)) + f"   [admis {r:.3g} {u}]")

    print("8. MOTEURS COUPÉS, ET ESSAI RÉEL")
    plein = pire + 0.028 + 0.35
    print(f"   à 10 m/s la roue pousse {plein:.2f} N·m : au plus {plein / 100 * 1000:.1f} mN·m sur l'arbre du moteur, même avec une vis sans "
          f"aucun frottement ; il en retient au moins {MAINTIEN_COUPE:.0f} (×{MAINTIEN_COUPE / (plein * 10):.0f})")
    debout, a_plat = float(couple_poids(m, y, z, 0)), abs(float(couple_poids(m, y, z, 90)))
    print(f"   équilibre du panneau, roue dégagée : {debout / (PESANTEUR * 0.1) * 1000:.0f} g à 100 mm derrière l'axe le tiennent debout, "
          f"{a_plat / (PESANTEUR * 0.1) * 1000:.0f} g à 100 mm du côté opposé au capteur le tiennent à plat")
    print("   essai de l'axe monté, de 90° à 75°, masse accrochée au cadre à 100 mm de l'axe côté capteur (même effort que le pire "
          "cas) : " + ", ".join(f"{v} m/s → {masse_essai(pire, a_plat, v):.0f} g" for v in (0, 5, 6, 8, 10)))
    if "--rien-ecrire" not in sys.argv:
        graphiques(cao)
        with open(os.path.join(SORTIE, "marges.csv"), "w", newline="", encoding="utf-8") as f:
            e = csv.DictWriter(f, fieldnames=list(lignes[0]))
            e.writeheader()
            e.writerows(lignes)
        print(f"écrit : {SORTIE}")


if __name__ == "__main__":
    main()
