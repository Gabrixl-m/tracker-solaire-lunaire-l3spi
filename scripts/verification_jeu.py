#!/usr/bin/env python3
"""
Cas terrestre : comment régler le jeu des dents pour qu'elles ne se coincent jamais, même en plein soleil ?

Une roue imprimée n'est pas parfaitement ronde, ni parfaitement centrée, la vis sans fin non plus, et le plastique gonfle au soleil. Le jeu n'est donc pas le même
partout : c'est l'endroit le plus serré de la course qui décide. On tire au hasard 200 000 têtes par axe, avec de gros défauts, et on compare deux réglages :
  - à un seul endroit, au hasard, avec une bande de papier de 0,15 mm, puis toute la course à la molette : un point dur se sent, un jeu presque nul ne se sent pas ;
  - en repassant le papier à six endroits de la course et en gardant le réglage du plus serré, avec deux feuilles ordinaires (0,2 mm).
Puis la roue chauffe plus que son support, et on regarde ce qu'il reste. La part des têtes bloquées selon le jeu vient de simulation_moteurs.py (simulation.csv).

Défauts supposés, pris grands exprès (rien n'est mesuré) :
  - couronne décentrée de 0,1 mm au plus sur son roulement ; secteur, de 0,25 mm au plus sur sa vis M8 (trou de 8,1 à 8,3 mm une fois imprimé) ;
  - roue ovale de 0,15 mm au plus, vis sans fin qui tourne avec 0,18 mm de faux-rond au plus ; dents plus ou moins épaisses (0,03 mm) ;
  - le berceau bouge de 0,04 mm quand on le serre ; la roue est jusqu'à 25 °C plus chaude que son support.

Écrit « Cas Terrestre (démonstration)/Partie Matière/Calculs/ » : jeu.csv et jeu.png.      Utilisation : python scripts/verification_jeu.py [--rien-ecrire]   (quelques secondes)
"""
import csv
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verification_moteurs as VM

TETES = 200000
PENTE = 0.94                                   # mm de jeu perdu par mm d'entraxe en moins : verification_moteurs.py, jeu_denture()
DILATATION = 65e-6                             # par °C : PETG
CHALEUR = (-5.0, 25.0)                         # °C : la roue par rapport au berceau et à son support
SENTI = -0.02                                  # mm : en dessous, la molette durcit et on s'en aperçoit
AXES = {"azimut": np.linspace(0, 2 * math.pi, 73)[:-1], "élévation": np.linspace(0, math.radians(99), 40)}          # endroits de la course
REGLAGES = {"à un seul endroit, papier de 0,15 mm": (0.15, 1), "au plus serré de six endroits, papier de 0,15 mm": (0.15, 6), "au plus serré de six endroits, deux feuilles (0,2 mm)": (0.20, 6)}


def tirer(axe, papier, endroits, graine=7, n=TETES):
    """Jeu (mm, au primitif) à l'endroit le plus serré de la course, une fois la roue chaude, pour n têtes. endroits : nombre d'endroits, régulièrement espacés, où le papier passe."""
    h = np.random.default_rng(graine)
    if axe == "azimut":
        decentre = h.uniform(0, 1, n) * np.clip((42.15 + h.normal(-0.08, 0.10, n) - 42) / 2, 0, None)
    else:
        decentre = h.uniform(0.5, 1, n) * (h.uniform(8.1, 8.3, n) - h.uniform(7.80, 7.97, n)) / 2
    a, b, ovale, voile = h.uniform(0, 2 * math.pi, n), h.uniform(0, 2 * math.pi, n), h.uniform(0, 0.15, n), h.uniform(0.02, 0.18, n)
    mini, regle = np.full(n, -np.inf), np.full(n, -np.inf)                            # de combien la roue s'approche le plus de la vis : partout, et là où l'on règle
    pas = len(AXES[axe]) // endroits
    premier = h.integers(0, pas, n)
    for i, t in enumerate(AXES[axe]):
        d = decentre * np.cos(t + a) + ovale * np.cos(2 * t + b)
        mini, regle = np.maximum(mini, d), np.where((i - premier) % pas == 0, np.maximum(regle, d), regle)
    dents = np.abs(h.normal(0, 0.03, (n, 8))).max(axis=1)                             # la plus épaisse
    serre = PENTE * h.normal(0, 0.04, n)
    depart = 2 * papier / math.cos(VM.FLANC) + h.normal(0, 0.03, n)                   # le papier est pincé sur les deux flancs
    ou = regle + voile * np.cos(h.uniform(0, 2 * math.pi, (n, endroits))).max(axis=1)          # la vis, elle, est arrêtée n'importe comment à chaque endroit
    jeu = depart - PENTE * (mini + voile - ou) - dents + serre
    for _ in range(8):                                                                # un point dur se sent à la molette : on recule le berceau de 0,1 mm
        jeu = np.where(jeu < SENTI, jeu + PENTE * 0.1, jeu)
    return jeu - PENTE * VM.R_ROUE * DILATATION * h.uniform(*CHALEUR, n)


def bloquees(jeu):
    """Part des têtes qui ne bougent pas, d'après la simulation dans le temps (azimut, vent de 5 m/s)."""
    x, y = [], []
    with open(os.path.join(VM.SORTIE, "simulation.csv"), encoding="utf-8") as f:
        for l in csv.DictReader(f, delimiter=";"):
            if l["cas"].startswith("jeu des dents") and l["axe"] == "azimut":
                x.append(float(l["cas"].split()[3].replace(",", ".").replace("−", "-")))
                y.append(float(l["ne_bougent_pas_%"].replace(",", ".")))
    o = np.argsort(x)
    return float(np.interp(jeu, np.array(x)[o], np.array(y)[o]).mean())


def graphique(tirages):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    fig, ax = plt.subplots(figsize=(10, 4.6))
    bords = np.arange(-0.24, 0.66, 0.02)
    for (nom, jeu, part), couleur, (x, y) in zip(tirages, (VM.ORANGE, VM.BLEU), ((-0.23, 10.6), (0.40, 10.6))):
        p = np.histogram(jeu, bords)[0] / len(jeu) * 100
        ax.stairs(p, bords, color=couleur, fill=True, alpha=0.16)
        ax.stairs(p, bords, color=couleur, lw=2)
        ax.plot([x, x + 0.03], [y + 1.5] * 2, color=couleur, lw=3, solid_capstyle="round")
        ax.annotate("réglé " + nom.replace(", ", ",\n") + " :\n" + (f"{VM.fr(part, 1)} % des têtes bloquées" if part >= 0.05 else "aucune tête bloquée"), (x, y + 1.1), va="top", color=VM.ENCRE)
    ax.axvspan(bords[0], 0, color=VM.ENCRE2, alpha=0.10, lw=0)
    ax.axvline(0, color=VM.ENCRE2, lw=1.2)
    ax.annotate("sans jeu :\nles dents forcent", (-0.232, 0.3), ha="left", va="bottom", color=VM.ENCRE2, fontsize=9)
    VM.axe_propre(ax, "Ce qu'il reste de jeu, au soleil, à l'endroit le plus serré de la course", "jeu des dents (mm)", "part des têtes (%)")
    ax.set_xlim(bords[0], bords[-1])
    ax.set_ylim(0, 13)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v:.1f}".replace(".", ",").replace("-", "−")))
    fig.tight_layout()
    fig.savefig(os.path.join(VM.SORTIE, "jeu.png"), dpi=150)
    plt.close(fig)


def main():
    lignes, tirages = [], {}
    for nom, (papier, endroits) in REGLAGES.items():
        for axe in AXES:
            j = tirer(axe, papier, endroits)
            tirages[nom, axe] = j
            p1, p50, p99 = np.percentile(j, (1, 50, 99))
            lignes.append((nom, axe, round(p1, 2), round(p50, 2), round(p99, 2), round(100 * float((j < 0).mean()), 2), round(bloquees(j), 2)))
            print(f"{nom:53s} {axe:10s} jeu restant {p1:+.2f} (1 sur 100), {p50:+.2f} (la moitié), {p99:+.2f} mm ; sans jeu {lignes[-1][5]:.2f} % ; bloquées {lignes[-1][6]:.2f} %")
    pire = lambda nom: max(l[6] for l in lignes if l[0] == nom)
    premier, _milieu, dernier = REGLAGES
    assert pire(dernier) < 0.1 < pire(premier), "le réglage conseillé ne protège plus : à revoir"
    if "--rien-ecrire" not in sys.argv:
        with open(os.path.join(VM.SORTIE, "jeu.csv"), "w", newline="", encoding="utf-8") as f:
            e = csv.writer(f)
            e.writerow(["reglage", "axe", "jeu_restant_1_sur_100_mm", "jeu_restant_moitie_mm", "jeu_restant_99_sur_100_mm", "sans_jeu_%", "bloquees_%"])
            e.writerows(lignes)
        graphique([(n, np.concatenate([tirages[n, a] for a in AXES]), np.mean([l[6] for l in lignes if l[0] == n])) for n in (premier, dernier)])
        print(f"écrit : {VM.SORTIE}")


if __name__ == "__main__":
    main()
