#!/usr/bin/env python3
"""
Cas terrestre : les deux 28BYJ-48 font-ils vraiment tourner la tête ? Simulation dans le temps, avec le vrai programme de l'ESP32-C3.

verification_moteurs.py compare des couples. Ici, tout bouge, point par point, toutes les 50 µs (scripts/simulation_moteurs/) :
  - le programme de l'ESP32-C3, compilé tel quel, qui allume et éteint les bobines ;
  - le moteur : courants, aimant, rotor qui rebondit à chaque pas, jeu et souplesse du réducteur ;
  - la tige Tr10 x 3, les deux faces de ses dents, leur frottement (plus fort au départ qu'en route), les roulements ;
  - la tête, avec son inertie, le dévers du trépied, les câbles et un vent en rafales.
Une tête simulée est une tête parmi d'autres : moteur plus ou moins fort, batterie plus ou moins chargée, graisse plus ou moins bonne, etc., tirés au
hasard. Le vent, le dévers et les câbles poussent toujours contre le moteur. On compte celles qui perdent des pas et celles qui ne bougent pas.

  1. le moteur simulé, comparé aux essais publiés sur de vrais 28BYJ-48 et à la fiche technique ;
  2. une correction de 0,5° par des milliers de têtes, selon le vent, avec ce programme et avec un demi-pas régulier ;
  3. de combien on peut multiplier l'effort avant de perdre un pas ;
  4. ce qui peut bloquer la tête : on change une chose à la fois ;
  5. le test à la ficelle : la tige tourne-t-elle avec un petit poids, sans moteur ;
  6. des journées entières.

Rien n'est mesuré sur une vraie tête. Ce qui est supposé est écrit dans le § 9 du README du cas terrestre.

Écrit « docs (extra)/verification_moteurs/ » : simulation.png et simulation.csv.
Utilisation : python scripts/simulation_moteurs.py [--long] [--rien-ecrire]      (il faut g++ ; 2 minutes sur 4 cœurs, 12 avec --long)
"""
import csv
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from essai_programme_moteurs import CARTE, PROGRAMME, regler      # noqa: E402

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICI = os.path.join(RACINE, "scripts", "simulation_moteurs")
SORTIE = os.path.join(RACINE, "docs (extra)", "verification_moteurs")
COEURS = max(1, min(8, os.cpu_count() or 1))

TRI = 24.5                                   # mN·m : essai 1 du README, 250 g pendus à l'accouplement de Ø20 (ou 25 g au bout de 100 mm)
FICELLE = 125                                # g : test à la ficelle, tête montée, sans moteur (un pot de yaourt)
SEC = dict(mu0=0.45, mu1=0.60, mu2=0.80)     # frottement sans graisse, comme dans verification_moteurs.py
AXES = {"A": "azimut", "E": "élévation"}
VENTS = {0: "sans vent", 5: "5 m/s (18 km/h)", 8: "8 m/s (29 km/h)", 10: "10 m/s (36 km/h)"}

# Essais publiés sur de vrais moteurs : ce que la simulation doit retrouver (gf·cm ; demi-pas par seconde pour la vitesse)
REEL = [("5 V, bras de 1 cm, demi-pas", 100, "300", "jangeox.be, 2013"),
        ("5 V, bras de 1 cm, pas entiers", 333, "380", "jangeox.be, 2013"),
        ("5 V, bras de 1 cm, pas entiers", 500, "décroche", "jangeox.be, 2013"),
        ("5 V, à vide, demi-pas : vitesse maximale de démarrage", None, "800 par seconde", "jangeox.be, 2013"),
        ("moteur coupé : couple pour tourner l'arbre", None, "630 à 650", "forum Arduino, sujet 575338 ; fiche : 450 au moins"),
        ("12 V, poids sur ficelle, demi-pas", 120, "350 au moins", "fiche technique du 28BYJ-48 de 12 V")]


# ---------------------------------------------------------------------------
# LANCER LA SIMULATION

def compiler(dossier, nom, source):
    d = os.path.join(dossier, nom)
    os.makedirs(d)
    for fichier, texte in (("Arduino.h", CARTE), ("programme.cpp", source)):
        with open(os.path.join(d, fichier), "w", encoding="utf-8") as f:
            f.write(texte)
    subprocess.run(["g++", "-std=c++17", "-O3", "-march=native", "-ffast-math", "-Wall", "-Wextra", "-I", d, "-I", ICI, os.path.join(ICI, "simulation.cpp"), "-o", os.path.join(d, "sim")], check=True)
    return os.path.join(d, "sim")


class Lanceur:
    """Coupe chaque série en paquets et les répartit sur les cœurs de l'ordinateur."""

    def __init__(self):
        self.file = ThreadPoolExecutor(COEURS)

    def __call__(self, exe, quoi, n, **options):
        m = -(-n // COEURS)
        commande = [exe, quoi, f"n={m}"] + [f"{a}={b}" for a, b in options.items()]
        paquets = [self.file.submit(subprocess.run, commande + [f"graine={1 + i * m}"], capture_output=True, text=True, check=True) for i in range(COEURS)]
        return lambda: [[float(x) for x in ligne.split(";")] for p in paquets for ligne in p.result().stdout.splitlines()[1:]]


def bilan(L):
    """(têtes, part qui perd des pas, part qui ne bouge pas), en %."""
    rien = sum(l[2] < 0.1 * l[3] for l in L)
    rate = sum(abs(l[1]) > 4 for l in L) - rien          # 4 demi-pas sur 747 : le rotor a sauté au moins un tour électrique
    return len(L), 100 * rate / len(L), 100 * rien / len(L)


def quantile(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(p * len(v)))]


def fr(v, n=1):
    return f"{v:.{n}f}".replace(".", ",")


def part(v):
    return "0 %" if v == 0 else fr(v, 2 if v < 1 else 1) + " %"


# ---------------------------------------------------------------------------
# GRAPHIQUE

def graphique(marges, jeux):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from verification_moteurs import BLEU, ENCRE, ENCRE2, ORANGE, axe_propre
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    fig, (g, d) = plt.subplots(1, 2, figsize=(11, 4.8), gridspec_kw=dict(width_ratios=(1.15, 1)))

    axe_propre(g, "Marge de chaque tête simulée", "effort que le moteur peut donner, divisé par l'effort demandé", "")
    g.grid(axis="y", visible=False)
    hasard = np.random.default_rng(3)
    lignes = [("A", 5), ("A", 8), ("E", 5), ("E", 8)]
    for i, cle in enumerate(lignes):
        m = np.maximum(np.array(marges[cle]), 0.55)
        y = len(lignes) - 1 - i
        g.scatter(m, y + hasard.uniform(-0.28, 0.28, len(m)), s=7, color=BLEU, alpha=0.45, lw=0)
        milieu = quantile(marges[cle], 0.5)
        g.plot([milieu] * 2, [y - 0.36, y + 0.36], color=ENCRE, lw=2)
        g.annotate("×" + fr(milieu), (milieu, y + 0.37), ha="center", va="bottom", fontsize=9, color=ENCRE)
    g.axvspan(0.5, 1, color=ORANGE, alpha=0.16, lw=0)
    g.text(0.71, 3.62, "le moteur\nne suit plus", ha="center", va="top", fontsize=8.5, color=ENCRE2)
    g.set_xscale("log")
    g.set_xlim(0.5, 40)
    g.set_ylim(-0.6, 3.75)
    g.set_xticks([1, 2, 5, 10, 20])
    g.set_xticklabels(["×1", "×2", "×5", "×10", "×20"])
    g.minorticks_off()
    g.set_yticks(range(4))
    g.set_yticklabels([f"{AXES[a].capitalize()}\n{fr(v * 3.6, 0)} km/h" for a, v in reversed(lignes)])
    g.text(1, -0.235, "un point : une tête ; trait noir : la moitié des têtes font mieux", transform=g.transAxes, ha="right", fontsize=8.5, color=ENCRE2)

    axe_propre(d, "Le vrai danger : des dents montées sans jeu", "jeu des dents, au point le plus serré de la roue (mm)", "têtes en échec, sur 100")
    x = [j for j, _, _ in jeux]
    rien, tout = [r for _, _, r in jeux], [p + r for _, p, r in jeux]
    d.fill_between(x, 0, rien, color=ORANGE, lw=0)
    d.fill_between(x, rien, tout, color=ORANGE, alpha=0.35, lw=0)
    d.plot(x, rien, color=ORANGE, lw=2)
    d.set_xlim(0.43, -0.20)
    d.set_ylim(0, 100)
    d.set_xticks([0.4, 0.3, 0.2, 0.1, 0, -0.1, -0.2])
    d.set_xticklabels(["0,4", "0,3", "0,2", "0,1", "0", "−0,1", "−0,2"])
    d.tick_params(axis="x", pad=7)
    d.text(-0.10, -0.235, "sous 0 : elles forcent l'une contre l'autre", transform=d.get_xaxis_transform(), ha="center", fontsize=8.5, color=ENCRE2)
    d.axvline(0.3, color=ENCRE2, lw=1.2, ls=(0, (5, 3)))
    d.text(0.29, 97, "réglage demandé\nau montage", fontsize=8.5, color=ENCRE2, va="top")
    d.annotate("le moteur force,\nrien ne bouge", (-0.10, 40), xytext=(0.17, 52), fontsize=9.5, color=ENCRE, va="center", arrowprops=dict(arrowstyle="-", color=ENCRE2, lw=1))
    d.annotate("il perd des pas", (-0.058, 33), xytext=(0.17, 28), fontsize=9.5, color=ENCRE, va="center", arrowprops=dict(arrowstyle="-", color=ENCRE2, lw=1))
    fig.tight_layout(w_pad=3)
    fig.savefig(os.path.join(SORTIE, "simulation.png"), dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------------------

def main():
    long_, ecrire = "--long" in sys.argv, "--rien-ecrire" not in sys.argv
    fois = 5 if long_ else 1
    lance, table = Lanceur(), [("serie", "cas", "axe", "vent_m_s", "tetes", "perdent_des_pas_%", "ne_bougent_pas_%", "marge_mediane", "marge_1_sur_100")]
    with tempfile.TemporaryDirectory() as dossier:
        source = open(PROGRAMME, encoding="utf-8").read()
        sim = compiler(dossier, "programme", source)
        regulier = compiler(dossier, "regulier", regler(source, 8333, 8333))

        print("1. Le moteur simulé et les vrais")
        banc = [l.split(";") for l in subprocess.run([sim, "banc"], capture_output=True, text=True, check=True).stdout.splitlines()[1:]]
        for essai, vitesse, reel, origine in REEL:
            l = next(b for b in banc if b[0] == essai and (vitesse is None or float(b[1]) == vitesse))
            simule = l[1] + " par seconde" if "vitesse" in essai else l[3] if float(l[3]) else "décroche"
            print(f"   {essai + (f', {vitesse} par seconde' if vitesse else ''):58s} simulé {simule:16s} vrai {reel:16s} ({origine})")
            table.append(("moteur seul (gf·cm)", essai + (f", {vitesse} par seconde" if vitesse else ""), "", "", "", f"simulé : {simule}", f"vrai : {reel}", "", ""))

        print(f"\n2. Une correction de 0,5°, moteurs triés ({fr(TRI)} mN·m au moins), têtes bien montées")
        series = [(nom, exe, a, v, lance(exe, "cas", n, axe=a, vent=v, tri_mNm=TRI)) for nom, exe, n in (("ce programme", sim, 10000 if long_ else 1000), ("demi-pas régulier", regulier, 400 * fois)) for a in AXES for v in VENTS]
        for nom, _, a, v, attendre in series:
            L = attendre()
            k, rate, rien = bilan(L)
            retard = max([l[3] - l[2] for l in L if abs(l[1]) > 4 and l[2] >= 0.1 * l[3]], default=0)
            print(f"   {nom:18s} {AXES[a]:10s} {VENTS[v]:17s} {k} têtes : perdent des pas {part(rate):>7s}{f' (retard de {fr(retard, 2)}° au pire)' if retard else ''}, ne bougent pas {part(rien):>7s}", flush=True)
            table.append((nom, "", AXES[a], v, k, fr(rate, 2), fr(rien, 2), "", ""))

        print("\n3. De combien peut-on multiplier l'effort avant de perdre un pas ?")
        marges = {}
        series = [(nom, a, v, lance(exe, "marge", 100 * fois, axe=a, vent=v, tri_mNm=TRI)) for nom, exe, vents in (("ce programme", sim, (0, 5, 8)), ("demi-pas régulier", regulier, (5, 8))) for a in AXES for v in vents]
        for nom, a, v, attendre in series:
            m = [l[1] for l in attendre()]
            if nom == "ce programme":
                marges[a, v] = m
            print(f"   {nom:18s} {AXES[a]:10s} {VENTS[v]:17s} la moitié au-dessus de ×{fr(quantile(m, .5))} ; une sur 100 sous ×{fr(quantile(m, .01))}", flush=True)
            table.append((nom, "", AXES[a], v, len(m), "", "", fr(quantile(m, .5)), fr(quantile(m, .01))))

        print("\n4. Ce qui peut bloquer la tête : une seule chose change à la fois, à 5 m/s")
        n = 200 * fois
        jeux = (0.40, 0.30, 0.20, 0.10, 0.05, 0, -0.02, -0.04, -0.06, -0.08, -0.10, -0.15, -0.20)
        pires = [(f"jeu des dents {fr(j, 2)} mm", dict(jeu=j)) for j in jeux] + [("sans graisse", SEC), ("sans graisse, 8 m/s", dict(SEC, vent=8))]
        pires += [(f"roulements de la tige pincés : {x} mN·m", dict(tige_mNm=x)) for x in (5, 10, 15, 20, 30)] + [(f"câble ou branche : {fr(x)} N·m à la roue", dict(dur=x)) for x in (0.2, 0.4, 0.8, 1.2)]
        pires += [(f"trépied penché, jusqu'à {x}°", dict(pente=x)) for x in (6, 10)] + [(f"batterie à {fr(x)} V", dict(V=x)) for x in (11, 10, 9)]
        pires += [(f"moteurs à {round(100 * x)} % de leur force", dict(force=x)) for x in (0.8, 0.6)] + [("moteurs pas triés", dict(tri_mNm=0)), ("3 moteurs testés, les 2 plus forts montés, 8 m/s", dict(tri_mNm=0, achat=3, vent=8))]
        pires += [("moteur mal connu : fourchettes deux fois plus larges", dict(large=1))]
        series = [(nom, a, o, lance(sim, "cas", n, axe=a, **{"vent": 5, "tri_mNm": TRI, **o})) for nom, o in pires for a in AXES]
        courbe = []
        for nom, a, o, attendre in series:
            k, rate, rien = bilan(attendre())
            print(f"   {nom:52s} {AXES[a]:10s} perdent des pas {part(rate):>7s}, ne bougent pas {part(rien):>7s}", flush=True)
            table.append(("une seule chose change", nom, AXES[a], o.get("vent", 5), k, fr(rate, 2), fr(rien, 2), "", ""))
            if "jeu" in o and a == "A":
                courbe.append((o["jeu"], rate, rien))

        print("\n5. Le test à la ficelle : la plus petite masse, pendue à l'accouplement de Ø20, qui fait tourner la tige sans moteur")
        bien = {a: lance(sim, "ficelle", 500 * fois, axe=a, vent=5, tri_mNm=TRI) for a in AXES}
        mal = {a: lance(sim, "ficelle", 1000 * fois, axe=a, vent=5, tri_mNm=TRI, montage=1) for a in AXES}
        for a in AXES:
            g = [l[1] for l in bien[a]()]
            L = mal[a]()
            passe, recale = [l for l in L if l[1] <= FICELLE], [l for l in L if l[1] > FICELLE]
            compte = lambda M: f"{100 * sum(l[3] < 0.1 for l in M) / len(M):.1f} % ne bougent pas, {100 * sum(abs(l[2]) > 4 and l[3] >= 0.1 for l in M) / len(M):.1f} % perdent des pas".replace(".", ",")      # noqa: E731
            print(f"   {AXES[a]:10s} bien montée : {quantile(g, .5):.0f} g pour la moitié des têtes, {quantile(g, .99):.0f} g au plus pour 99 sur 100")
            print(f"   {'':10s} montée n'importe comment, puis avec le moteur à 5 m/s : {len(passe)} têtes tournent avec {FICELLE} g ou moins ({compte(passe)}) ; {len(recale)} demandent plus ({compte(recale)})", flush=True)
            table.append(("ficelle, têtes bien montées", f"{quantile(g, .5):.0f} g (la moitié), {quantile(g, .99):.0f} g (99 sur 100)", AXES[a], "", len(g), "", "", "", ""))
            for nom, M in ((f"{FICELLE} g suffisent", passe), (f"{FICELLE} g ne suffisent pas", recale)):
                table.append(("ficelle, têtes montées n'importe comment", nom, AXES[a], 5, len(M), fr(100 * sum(abs(l[2]) > 4 and l[3] >= 0.1 for l in M) / len(M), 2), fr(100 * sum(l[3] < 0.1 for l in M) / len(M), 2), "", ""))

        print("\n6. Une journée entière, vent de 5 m/s toujours contre : toutes les corrections, puis le retour du soir")
        jours = {a: lance(sim, "jour", 4 * (10 if long_ else 1), axe=a, vent=5, tri_mNm=TRI) for a in AXES}
        for a in AXES:
            L = jours[a]()
            print(f"   {AXES[a]:10s} {len(L)} têtes, {sum(l[1] for l in L):.0f} mouvements, {sum(l[2] for l in L):.0f}° parcourus : {sum(l[3] > 0 for l in L)} tête a perdu des pas ({max(l[3] for l in L):.0f} demi-pas au pire)")
            table.append(("journée entière", f"{sum(l[1] for l in L):.0f} mouvements", AXES[a], 5, len(L), fr(100 * sum(l[3] > 0 for l in L) / len(L), 2), "", "", ""))
    if ecrire:
        os.makedirs(SORTIE, exist_ok=True)
        with open(os.path.join(SORTIE, "simulation.csv"), "w", newline="", encoding="utf-8") as f:
            csv.writer(f, delimiter=";").writerows(table)
        graphique(marges, courbe)
        print("\nécrit : simulation.csv et simulation.png")


if __name__ == "__main__":
    main()
