#!/usr/bin/env python3
"""
Cas terrestre : les deux 28BYJ-48 de 12 V peuvent-ils lever, faire tourner et tenir ce qu'ils portent, et avec quel effort ?

  1. masses et centre de gravité recalculés sur les volumes de la CAO, avec les masses volumiques écrites ici ;
  2. couple de poids à chaque élévation, de 5° à 92° ;
  3. couple du moteur selon la batterie, la chute dans l'ULN2003, l'échauffement et la dispersion des moteurs ;
  4. rendement de la vis sans fin imprimée sur la roue, PETG sur PETG, selon le frottement ;
  5. marges : tirage aléatoire de toutes les incertitudes à la fois ;
  6. effort demandé à l'arbre du moteur, en part de son couple garanti ; comparaison avec la première tête (.modele_terrestre_v1/) ;
  7. engrènement vis / roue : jeu, défauts d'impression et de montage ;
  8. moteur bloqué, moteur coupé, et masses à accrocher pour l'essai réel ;
  9. usure de la vis imprimée, en un an ;
 10. ce que prouve le banc d'essai : un moteur, sa vis et le secteur lèvent une bouteille d'eau avant qu'on imprime le reste.
La tenue des pièces en PETG quand un moteur force est calculée par scripts/verification_casse.py.

Tout est calculé : rien n'a été mesuré sur une vraie maquette. Le § 9 du README du cas terrestre dit ce qui vient de fiches
techniques, ce qui est une hypothèse, et quoi mesurer.

Écrit « docs (extra)/verification_moteurs/ » : effort.png, vent.png et marges.csv.
Utilisation : python scripts/verification_moteurs.py [--rien-ecrire]      (environ 2 minutes, dont la construction de la CAO)
"""
import csv
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SORTIE = os.path.join(RACINE, "docs (extra)", "verification_moteurs")
PESANTEUR = 9.81

# --- la transmission (cotes de generate_fourche.py) ---------------------------------------------------------------
PAS, R_VIS = 3.0, 4.25                       # mm : pas de la vis sans fin et son rayon primitif
FLANC = math.radians(25.0)                   # flanc du filet
DENTS = 132                                  # les deux axes
R_ROUE = PAS * DENTS / (2 * math.pi)         # 63,03 mm
DEMI_PAS_TOUR = 4075.77                      # demi-pas par tour de l'arbre de sortie du moteur
CADENCE = 2 / 0.012                          # demi-pas par seconde, en moyenne (programme de l'ESP32-C3)

# --- le moteur (fiche du 28BYJ-48 de 12 V) ------------------------------------------------------------------------
COUPLE_FICHE = 34.3                          # mN·m, minimum garanti à 120 Hz sous 12 V : démarre et tourne sous cette charge
MAINTIEN_COUPE = 34.3                        # mN·m, auto-maintien moteur coupé : le minimum des fiches (certaines donnent 450 gf·cm, soit 44 : on prend le plus petit)
FROTTEMENT_INTERNE = 0.45                    # part du courant nominal perdue dans le réducteur (hypothèse, 0,35 à 0,60)
CALE_COURANT, CALE_FORT = 58.7, 95.0         # mN·m, moteur bloqué : courant (598 gf·cm mesurés sur un 28BYJ-48) ; le plus fort imaginable
                                             # (45 mN·m à 12 V, batterie en charge à 14,4 V, deux bobines, froid : hypothèse)

# --- le vent : couple à la roue pour 10 m/s, au niveau du panneau, rafales comprises (varie comme le carré) --------
VENT_10 = {"élévation": 0.38, "azimut": 0.65}        # élévation : 0,35 du projet + 0,03, l'axe étant à 8 mm du plan médian du panneau ; azimut : 0,50 du projet
                                             # + 0,15, la prise au vent de la boîte de l'électronique, à 9 cm de l'axe (verification_positions.py : 0,17 au plus)
PENTE_MAX = 3.0                              # degrés : trépied mis de niveau avec sa bulle. La boîte décentrée fait forcer le moteur d'azimut s'il penche

# --- masses volumiques (g/cm³), indépendantes de generate_tracker.py -----------------------------------------------
RHO = {"PETG": 1.27, "Acier": 7.85, "Inox": 7.80, "Alu": 2.70, "Laiton": 8.5, "Autre": 1.5}
PANNEAU_G = 1160.0                           # panneau Velleman SOL10P
MOTEUR_G = 30.0
PANNEAU = ("Cadre_Panneau", "Lamine_PV", "Cellules_PV", "Boite_Jonction")

# --- incertitudes du tirage aléatoire ------------------------------------------------------------------------------
TIRAGES = 200000
FROTTEMENT = (0.12, 0.22, 0.40)              # PETG sur PETG, graissé (mini, le plus probable, maxi). Aucun essai publié sur ce couple : 0,18 à 0,23 pour du PETG huilé sur
FROTTEMENT_SEC = (0.54, 0.72, 0.96)          # de l'acier, 0,55 à 0,80 à sec ; majorés de 20 %, parce que deux plastiques identiques accrochent davantage
PERTE_VIS = (0.4, 3.0)                       # mN·m : roulements de la vis
VENTS = (0, 5, 8, 10)

# --- l'usure ---------------------------------------------------------------------------------------------------------
USURE = {"graissée": 1e-4, "à sec": 5e-4}     # mm³ par N et par m : PETG imprimé, essai pion sur disque mouillé et à sec (Jagadeesha et Pradeep Kumar, Manipal)
BANC, BRAS_BANC = (0.5, 0.75, 1.0), 0.056      # kg pendus au bout du secteur, et leur distance à l'axe (m) : generate_fourche.py, FICELLE
COURSE_AN = {"azimut": 122000, "élévation": 108000}      # degrés par an, à La Réunion : suivi du soleil au-dessus de 5°, retour, et panneau à plat la nuit

# --- la première tête, pour comparer : vis sans fin imprimées module 0,8, roues de 100 et 120 dents, centre de gravité à 9 mm de l'axe
ANCIENNE = dict(dents={"élévation": 100, "azimut": 120}, vent={"élévation": 0.35, "azimut": 0.50}, perte=(0.2, 2.0),
                cao=dict(m_bascule=1.315, y=-4.67, z=8.03, m_tourne=2.453))


# ---------------------------------------------------------------------------
# 1 et 2. CE QU'IL FAUT PORTER

def matiere(nom, mat):
    if (nom.startswith(("Vis_", "Ecrou", "Rondelle", "Roulement")) and mat != "PETG") or "Acier" in mat or "inox" in mat:
        return "Acier"
    if mat.startswith("Al "):
        return "Alu"
    return mat if mat in RHO else "Autre"


def masses(flat, part_key, parts):
    """[(chemin, pièce, masse en g, x, y, z)] : volume de la CAO x masse volumique ; panneau ramené à sa masse ; la boîte et son contenu, d'après leurs fiches."""
    from generate_boite import MASSES, MASSES_TRAVERSEES
    r, BOITE = [], {**MASSES, **MASSES_TRAVERSEES}
    for chemin, forme in flat:
        k = part_key(chemin)
        c = type(forme).centerOfMass(forme)
        m = MOTEUR_G if k.startswith("Moteur_") else 1000 * BOITE[k] if k in BOITE else forme.Volume() / 1000 * RHO[matiere(k, parts[k][1])]
        r.append([chemin, k, m, c.x, c.y, c.z])
    autres = sum(x[2] for x in r if x[1] in PANNEAU and x[1] != "Lamine_PV")
    for x in r:                                                     # le verre reçoit ce qui manque pour retrouver la masse du panneau
        if x[1] == "Lamine_PV":
            x[2] = PANNEAU_G - autres
    return r


def bilan(lignes):
    m = sum(x[2] for x in lignes)
    return m / 1000, [sum(x[2] * x[i] for x in lignes) / m for i in (3, 4, 5)]


def lire_cao():
    """Partie qui bascule (repère panneau, origine sur l'axe) et partie qui tourne en azimut, à plat (élévation 90°)."""
    import generate_fourche as F
    import generate_tracker as G
    F.construire()
    assert (F.PAS, F.RP_V, F.ZR) == (PAS, R_VIS, DENTS), "cotes de la transmission différentes de generate_fourche.py"
    tout = masses(G.flatten(F.assembler(90.0, 0.0)), G.part_key, G.PARTS)
    mb, cb = bilan([x for x in tout if "/SA_Panneau/" in x[0]])
    mt, ct = bilan([x for x in tout if "/SA_Tete_Orientable/" in x[0]])
    ma, _ca = bilan(tout)
    return dict(m_bascule=mb, y=cb[1], z=cb[2] - F.ZT, m_tourne=mt, excentre=math.hypot(ct[0], ct[1]), m_tete=ma)


def couple_poids(m, y, z, el):
    """Couple du poids autour de l'axe d'élévation (N·m), signé. y, z : centre de gravité dans le repère du panneau (mm)."""
    a = np.radians(el)
    return m * PESANTEUR * (y * np.sin(a) + z * np.cos(a)) / 1000


# ---------------------------------------------------------------------------
# 3 et 4. CE QUE LE MOTEUR PEUT DONNER

def rendement(mu, avance=PAS / (2 * math.pi), r=R_VIS, flanc=FLANC):
    """Vis qui entraîne la roue : couple utile / couple fourni, avec la normale au flanc."""
    n = 1 / math.sqrt(1 + math.tan(flanc) ** 2 + (avance / r) ** 2)
    s = math.hypot(r, avance)
    return avance * (n - mu * avance / s) / (avance * n + mu * r ** 2 / s)


def rendement_ancien(mu):
    return rendement(mu, avance=0.4, r=6.0, flanc=math.radians(20.0))


def couple_moteur(batterie, chute=0.9, d_resistance=0.0, echauffement=15.0, fiche=COUPLE_FICHE, interne=FROTTEMENT_INTERNE):
    """mN·m à l'arbre. Le couple du rotor suit le courant ; une part fixe est perdue dans le réducteur."""
    v = (batterie - chute) / 12.0 / ((1 + d_resistance) * (1 + 0.00393 * echauffement))
    return np.maximum(0.0, fiche * (v - interne) / (1 - interne))


# ---------------------------------------------------------------------------
# 5 et 6. TIRAGE ALÉATOIRE

def modeles(cao):
    return {"nouvelle": dict(dents={a: DENTS for a in VENT_10}, vent=VENT_10, perte=PERTE_VIS, cao=cao, rendement=rendement),
            "première": dict(ANCIENNE, rendement=rendement_ancien)}


def besoin_roue(m, axe, vent, h, n):
    """Couple nécessaire à la roue (N·m), pour n têtes tirées au hasard."""
    u, c, souffle = (lambda a, b: h.uniform(a, b, n)), m["cao"], m["vent"][axe] * (vent / 10) ** 2
    if axe == "élévation":
        ms = c["m_bascule"] * h.normal(1, 0.03, n)
        y, zz = c["y"] + h.normal(0, 1.5, n), c["z"] + h.normal(0, 2.0, n)
        el = np.linspace(5, 92, 24)
        poids = np.abs(couple_poids(ms[:, None], y[:, None], zz[:, None], el[None, :])).max(axis=1)     # pire élévation
        return poids + u(0, 0.05) + u(0.001, 0.004) + souffle * u(0.7, 1.3)            # + câbles, 608ZZ, vent
    pente = np.sin(np.radians(u(0, PENTE_MAX if "excentre" in c else 5)))              # trépied de travers
    bras = c["excentre"] / 1000 * u(0.85, 1.15) if "excentre" in c else u(0.005, 0.025)
    return (u(0.01, 0.04) * max(1.0, c["m_tourne"] / 3.2) + c["m_tourne"] * PESANTEUR * pente * bras + u(0, 0.08)
            + souffle * u(0.5, 1.1))                                                   # 6806ZZ, dévers, câbles, vent


def tirer(m, axe, vent, frottement=FROTTEMENT, n=TIRAGES, graine=1):
    """(disponible à la roue, nécessaire à la roue) en N·m, et effort demandé à l'arbre du moteur en mN·m, pour n cas tirés au hasard."""
    h = np.random.default_rng(graine)
    u, t = (lambda a, b: h.uniform(a, b, n)), (lambda a, b, c: h.triangular(a, b, c, n))
    moteur = couple_moteur(u(11.5, 13.8), u(0.75, 1.1), u(-0.07, 0.07), u(5, 45), t(25, 33, 45), u(0.35, 0.60))
    rend, perte, z = m["rendement"](t(*frottement)), u(*m["perte"]), m["dents"][axe]
    besoin = besoin_roue(m, axe, vent, h, n)
    return np.maximum(0.0, moteur - perte) / 1000 * z * rend, besoin, 1000 * besoin / (z * rend) + perte


def banc(m, axe, vent, mal_connu=False, n=1000000, graine=4):
    """[(kg, part des moteurs qui les lèvent au banc, part de ceux-là qui font ensuite tourner la tête avec ce vent)] ; première ligne : sans essai.
    mal_connu : couple du moteur et frottement presque inconnus, fourchettes deux fois plus larges."""
    h = np.random.default_rng(graine)
    u, t = (lambda a, b: h.uniform(a, b, n)), (lambda a, b, c: h.triangular(a, b, c, n))
    fiche, interne = (t(16, 33, 57), u(0.25, 0.70)) if mal_connu else (t(25, 33, 45), u(0.35, 0.60))
    mu, perte = (t(0.08, 0.25, 0.75), u(0.4, 8.0)) if mal_connu else (t(*FROTTEMENT), u(*PERTE_VIS))
    bobine, chaud = u(-0.07, 0.07), u(5, 45)
    couple = lambda batterie, chute, mu_, perte_: np.maximum(0.0, couple_moteur(batterie, chute, bobine, chaud, fiche, interne) - perte_) / 1000 * DENTS * rendement(mu_)
    au_banc = couple(12.0, 0.9, mu, perte)                                             # puis, sur la tête : la batterie, et un graissage un peu différent
    tete = couple(u(11.5, 13.8), u(0.75, 1.1), mu * h.normal(1, 0.10, n).clip(0.7, 1.4), np.maximum(0.2, perte + u(-0.5, 1.5)))
    marche, r = tete > besoin_roue(m, axe, vent, h, n), []
    for kg in (0.0, *BANC):
        leve = au_banc > kg * PESANTEUR * BRAS_BANC + (0.02 if kg else -1.0)           # + le secteur, qui n'est pas équilibré
        r.append((kg, float(leve.mean()), float(marche[leve].mean())))
    return r


# ---------------------------------------------------------------------------
# 7. ENGRÈNEMENT

_creux = {}


def jeu_denture(d_entraxe=0.0, decalage=0.0, equerrage=0.0, epaisseur=0.0, phases=16, detail=False):
    """Jeu total entre la vis et la roue (mm au primitif), minimum sur un pas complet. decalage : roue déplacée le long de son axe (mm) ;
    equerrage : vis pas perpendiculaire à l'axe de la roue (degrés) ; epaisseur : surépaisseur des dents imprimées (mm).
    Avec detail=True : (mini, maxi, [écarts de chaque dent au contact pour chaque position])."""
    import generate_fourche as F
    if not _creux:                                                   # bord d'un creux dans le plan de la vis ; ailleurs, il tourne avec la vrille
        _creux["rho"], _creux["bord"], _ = F.bords_creux(0.0, 60)
    r, th = np.meshgrid(np.linspace(F.RF_V, F.RC_V, 26), np.linspace(-1.05, 1.05, 121), indexing="ij")
    x, h = r * np.sin(th), r * np.cos(th)
    demi_filet = PAS / 4 - math.tan(FLANC) * (r - R_VIS)
    jeux, ecarts = [], []
    for phi in np.linspace(0, 2 * math.pi / DENTS, phases, endpoint=False):
        e = {-1: [], 1: []}
        for n in range(-6, 7):
            for s in (-1, 1):
                a = n * PAS + R_ROUE * phi + PAS / (2 * math.pi) * th + s * demi_filet
                w = x + decalage + a * math.tan(math.radians(equerrage))
                rho, ang = np.hypot(F.C + d_entraxe - h, a), np.arctan2(a, F.C + d_entraxe - h) - phi - n * 2 * math.pi / DENTS
                dans = rho < F.RT
                if not dans.any():
                    continue
                g = (np.interp(rho, _creux["rho"], _creux["bord"]) + s * (F.VRILLE * w - ang)) * R_ROUE - epaisseur / 2
                g = np.where(rho < F.FOND, np.minimum(g, rho - F.FOND), g)            # crête de la vis au fond du creux
                e[s].append(float(np.where(dans, g, np.inf).min()))
        jeux.append(min(e[-1]) + min(e[1]))
        ecarts.append(np.sort(np.array(e[1]) - min(e[1])))
    return (min(jeux), max(jeux), ecarts) if detail else min(jeux)


def usure(m, axe, vent=5):
    """(glissement en km par an, {cas : mm perdus par an sur le flanc du filet}). Prudent : du vent toute l'année, et une seule dent qui porte."""
    import generate_fourche as F
    force = float(np.median(tirer(m, axe, vent, n=40000)[1])) / R_ROUE * 1000 / math.cos(FLANC)                     # N, perpendiculaire au flanc
    tour = math.hypot(2 * math.pi * R_VIS, PAS)                                                                 # mm de filet par tour
    course = COURSE_AN[axe] / 360 * DENTS * tour / 1000                                                         # m par an
    surface = tour * (F.RC_V - (F.C - F.RT)) / math.cos(FLANC)                                                  # mm² : le flanc, sur un tour de filet
    return course / 1000, {k: v * force * course / surface for k, v in USURE.items()}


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


def graphiques(mod):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    os.makedirs(SORTIE, exist_ok=True)
    virgule = FuncFormatter(lambda v, _p: f"{v:g}".replace(".", ","))
    vents = np.linspace(0, 10, 21)

    # 1. effort demandé au moteur, les deux têtes
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.8), sharey=True)
    for ax, axe in zip(axes, ("élévation", "azimut")):
        fins = {}
        for nom, coul in (("première", ORANGE), ("nouvelle", BLEU)):
            q = np.array([np.percentile(tirer(mod[nom], axe, w, n=40000)[2], [50, 99]) for w in vents]) / COUPLE_FICHE * 100
            ax.plot(vents, q[:, 0], color=coul, lw=2, solid_capstyle="round", label=f"{nom} tête, cas courant")
            ax.plot(vents, q[:, 1], color=coul, lw=1.4, ls=(0, (4, 3)), label=f"{nom} tête, le pire cas sur 100")
            fins[nom] = q[-1, 0]
        serre = 6 * (abs(fins["première"] - fins["nouvelle"]) < 7)                   # deux courbes qui finissent ensemble : on écarte leurs étiquettes
        for v in fins.values():
            ax.annotate(f"{v:.0f} %", (10, v), xytext=(5, -4 + (serre if v == max(fins.values()) else -serre)), textcoords="offset points", color=ENCRE)
        ax.axhline(100, color=ENCRE2, lw=1.2)
        ax.annotate("couple garanti par la fiche du moteur (34,3 mN·m)", (0.1, 100), xytext=(0, 5), textcoords="offset points",
                    color=ENCRE2, fontsize=8.5)
        axe_propre(ax, axe.capitalize(), "vent au niveau du panneau, rafales comprises (m/s)",
                   "effort demandé à l'arbre du moteur (%)" if axe == "élévation" else "")
        ax.set_xlim(0, 10.9)
        ax.set_xticks(range(0, 11, 2))
        ax.set_ylim(0, 118)
    h_, l_ = axes[0].get_legend_handles_labels()
    fig.legend(h_, l_, loc="lower center", ncol=2, frameon=False, labelcolor=ENCRE, fontsize=9)
    fig.tight_layout(rect=(0, 0.11, 1, 1))
    fig.savefig(os.path.join(SORTIE, "effort.png"), dpi=150)
    plt.close(fig)

    # 2. couple nécessaire et disponible à la roue, selon le vent
    vents = np.linspace(0, 15, 31)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.8), sharey=True)
    for ax, axe in zip(axes, ("élévation", "azimut")):
        q = np.array([[np.percentile(v, [1, 50, 99]) for v in tirer(mod["nouvelle"], axe, w, n=40000)[:2]] for w in vents])
        for i, (coul, nom) in enumerate(((BLEU, "Disponible (moteur)"), (ORANGE, "Nécessaire (poids, câbles, vent)"))):
            ax.fill_between(vents, q[:, i, 0], np.minimum(q[:, i, 2], 2.0), color=coul, alpha=0.14, lw=0)
            ax.plot(vents, q[:, i, 1], color=coul, lw=2, solid_capstyle="round", label=nom)
        for v, t in ((5, "5 m/s : cahier des charges"), (8, "8 m/s : limite de suivi")):
            ax.axvline(v, color=ENCRE2, lw=1.2, ls=(0, (6, 4)))
            ax.annotate(t, (v, 1.96), xytext=(4, 0), textcoords="offset points", rotation=90, va="top", color=ENCRE2, fontsize=8.5)
        axe_propre(ax, axe.capitalize(), "vent au niveau du panneau, rafales comprises (m/s)", "couple à la roue (N·m)" if axe == "élévation" else "")
        ax.set_xlim(0, 15)
        ax.set_ylim(0, 2.0)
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
    mod = modeles(cao)
    m, y, z = cao["m_bascule"], cao["y"], cao["z"]
    el = np.arange(5, 92.5, 0.5)
    pire = np.abs(couple_poids(m, y, z, el)).max()
    print("1. CE QU'IL FAUT PORTER (volumes de la CAO, pièces imprimées supposées pleines)")
    print(f"   élévation : {m:.2f} kg basculent, centre de gravité à {math.hypot(y, z):.1f} mm de l'axe (première tête : 9,3 mm)")
    print(f"   azimut : {cao['m_tourne']:.2f} kg tournent avec la boîte, portés par les deux 6806, centre de gravité à {cao['excentre']:.0f} mm de l'axe ; tête complète {cao['m_tete']:.2f} kg")
    print("2. COUPLE DU POIDS À L'AXE D'ÉLÉVATION")
    print(f"   {pire:.3f} N·m au plus sur la CAO ; {m * PESANTEUR * 3 / 1000:.3f} N·m si le centre de gravité réel est à 3 mm de l'axe "
          f"(première tête : 0,098 N·m)")

    print("3. LE MOTEUR (mN·m à l'arbre, fiche : > 34,3 à 120 Hz)")
    cas = (("batterie 12,6 V, bobine à 40 °C", (12.6,)), ("batterie 12,0 V, bobine à 45 °C", (12.0, 0.9, 0, 20)),
           ("batterie 11,5 V, 50 °C, bobine à +7 %", (11.5, 1.0, 0.07, 25)), ("batterie 11,0 V, 65 °C, bobine à +7 %", (11.0, 1.0, 0.07, 40)))
    for nom, p in cas:
        print(f"   {nom:40s} {float(couple_moteur(*p)):5.1f}")
    degre = DENTS * DEMI_PAS_TOUR / 360
    print(f"   vitesse : {CADENCE / DEMI_PAS_TOUR * 60:.2f} tr/min à l'arbre, {CADENCE / degre:.4f}°/s au panneau ; {degre:.2f} demi-pas par degré ; "
          f"90° en {90 * degre / CADENCE / 60:.0f} min, 180° en {180 * degre / CADENCE / 60:.0f} min")
    inertie = (m * 0.356 ** 2 / 12) / DENTS ** 2 + 6.5e-7          # panneau, vis
    print(f"   inertie ramenée au rotor : {inertie / 63.68 ** 2 * 1e10:.1f}e-10 kg·m² (moins de 5 % de celle d'un petit rotor) : "
          "le moteur démarre sans rampe (essayé dans simulation_moteurs.py)")
    print("4. RENDEMENT DE LA VIS SUR LA ROUE (entre parenthèses, celle de la première tête)")
    print("   " + ", ".join(f"µ {fr(k)} : {fr(float(rendement(k)))} ({fr(float(rendement_ancien(k)))})" for k in (0.12, 0.22, 0.40, 0.72)))

    print("5. MARGES (couple disponible / couple nécessaire) : cas courant (cas le plus faible sur 100 ; part des cas où le moteur décrocherait)")
    lignes = []
    for tete in ("nouvelle", "première"):
        for axe in ("élévation", "azimut"):
            for nom, mu in (("graissée", FROTTEMENT), ("SANS graisse", FROTTEMENT_SEC)):
                for v in VENTS:
                    d, b, e = tirer(mod[tete], axe, v, mu)
                    k = d / b
                    lignes.append(dict(tete=tete, axe=axe, cas=nom, vent_m_s=v, disponible_median=round(float(np.median(d)), 3),
                                       necessaire_median=round(float(np.median(b)), 3), marge_mediane=round(float(np.median(k)), 2),
                                       marge_1_sur_100=round(float(np.percentile(k, 1)), 2), decrochage_pour_cent=round(100 * float(np.mean(k < 1)), 2),
                                       effort_moteur_median_mNm=round(float(np.median(e)), 1), effort_moteur_99_mNm=round(float(np.percentile(e, 99)), 1)))
                print(f"   {tete} tête, {axe}, {nom} : " + ", ".join(
                    f"{x['vent_m_s']} m/s ×{x['marge_mediane']:.1f} (×{x['marge_1_sur_100']:.1f} ; {x['decrochage_pour_cent']:.1f} %)" for x in lignes[-len(VENTS):]))

    print("6. EFFORT DEMANDÉ AU MOTEUR, graissé (mN·m à l'arbre, et part des 34,3 mN·m garantis) : cas courant ; le pire cas sur 100")
    for axe in ("élévation", "azimut"):
        for tete in ("première", "nouvelle"):
            q = [x for x in lignes if (x["tete"], x["axe"], x["cas"]) == (tete, axe, "graissée")]
            print(f"   {axe}, {tete} tête : " + ", ".join(
                f"{x['vent_m_s']} m/s {x['effort_moteur_median_mNm']:.1f} ({100 * x['effort_moteur_median_mNm'] / COUPLE_FICHE:.0f} % ; {100 * x['effort_moteur_99_mNm'] / COUPLE_FICHE:.0f} %)" for x in q))

    print("7. ENGRÈNEMENT VIS / ROUE, SUR UN PAS COMPLET")
    a, b, ecarts = jeu_denture(detail=True)
    n = min(int((q < 0.03).sum()) for q in ecarts)
    print(f"   montage parfait : jeu de {a:.2f} à {b:.2f} mm au primitif ({math.degrees(a / R_ROUE):.2f}° au panneau) ; {n} dents au moins portent ensemble")
    print("   jeu restant (mm) : " + ", ".join(f"{nom} {jeu_denture(phases=6, **k):+.2f}" for nom, k in (
        ("entraxe 0,2 mm trop court", dict(d_entraxe=-0.2)), ("dents 0,1 mm trop épaisses", dict(epaisseur=0.1)), ("roue décalée de 2 mm", dict(decalage=2.0)),
        ("vis de travers de 1°", dict(equerrage=1.0)))))
    print(f"   tout à la fois (entraxe -0,1, dents +0,1, décalage 1,5, 0,5° de travers) : "
          f"{min(jeu_denture(-0.1, d, q, 0.1, 6) for d in (-1.5, 1.5) for q in (-0.5, 0.5)):+.2f} mm")

    print("8. MOTEUR BLOQUÉ, MOTEUR COUPÉ, ESSAI RÉEL")
    for nom, c, mu in (("moteur courant, graisse ordinaire", CALE_COURANT, 0.22), ("le plus fort imaginable, très bien graissé", CALE_FORT, 0.12)):
        t = c / 1000 * DENTS * float(rendement(mu))
        print(f"   bloqué, {nom} : {t:.2f} N·m à la roue, soit {t / R_ROUE * 1000:.0f} N sur la denture")
    plein = 0.04 + VENT_10["élévation"] * 4
    print(f"   coupé, vent de 20 m/s : la roue pousse {plein:.2f} N·m ; même sans aucun frottement, le moteur ne recevrait que "
          f"{1000 * plein / DENTS:.0f} mN·m, il en retient au moins {MAINTIEN_COUPE:.0f}")
    pente, limite = math.degrees(math.atan(PAS / (2 * math.pi * R_VIS))), math.tan(math.atan(PAS / (2 * math.pi * R_VIS))) * math.cos(FLANC)
    print(f"   pente du filet {pente:.1f}° : la roue ne peut pas faire tourner la vis dès que le frottement dépasse {limite:.2f}")
    besoin = lambda v: 0.05 + VENT_10["élévation"] * (v / 10) ** 2
    print("   essai de l'axe d'élévation, de 90° à 75°, masse accrochée au cadre à 100 mm de l'axe, côté capteur : "
          + ", ".join(f"{v} m/s → {besoin(v) / (PESANTEUR * 0.1) * 1000:.0f} g" for v in VENTS))
    print("9. USURE DE LA VIS IMPRIMÉE EN UN AN (vent de 5 m/s tous les jours, une seule dent qui porte ; coefficients d'essais publiés, pas de cette vis)")
    for axe in COURSE_AN:
        km, perdu = usure(mod["nouvelle"], axe)
        print(f"   {axe} : {km:.1f} km de glissement ; " + ", ".join(f"{k} {v:.3f} mm" for k, v in perdu.items()))
    print("10. LE BANC D'ESSAI : part des têtes qui tournent, sans essai, puis quand le moteur a levé le poids au banc (entre parenthèses, ceux qui y arrivent)")
    for flou in (False, True):
        for axe in ("azimut", "élévation"):
            for v in (5, 8):
                l = banc(mod["nouvelle"], axe, v, flou)
                print(f"   {'moteur et frottement presque inconnus' if flou else 'fourchettes ci-dessus'}, {axe}, {v} m/s : sans essai {100 * l[0][2]:.2f} %, " + ", ".join(
                    f"{kg:g} kg {100 * p:.3f} % ({100 * a:.0f} %)" for kg, a, p in l[1:]))
    if "--rien-ecrire" not in sys.argv:
        graphiques(mod)
        with open(os.path.join(SORTIE, "marges.csv"), "w", newline="", encoding="utf-8") as f:
            e = csv.DictWriter(f, fieldnames=list(lignes[0]))
            e.writeheader()
            e.writerows(lignes)
        print(f"écrit : {SORTIE}")


if __name__ == "__main__":
    main()
