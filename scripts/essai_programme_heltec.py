#!/usr/bin/env python3
"""
Essai sur PC des deux programmes ensemble, sans carte : celui du Heltec (Cas Terrestre (démonstration)/Partie Information/Programmes/tracker_heltec) et celui de l'ESP32-C3
(Cas Terrestre (démonstration)/Partie Information/Programmes/moteurs_esp32c3).

Les deux programmes sont compilés tels quels avec g++, en 32 bits comme sur l'ESP32, et reliés par une liaison série simulée. Autour,
un monde simulé (scripts/essai_heltec/monde.cpp) : le Soleil de La Réunion (formules plus précises que celles du programme), les
nuages, deux rotors, leurs vis sans fin, le jeu des dents, les butées, le fin de course S2, l'aimant, les quatre photodiodes, les
wattmètres, la batterie, la radio, le GNSS. La base est posée un peu tournée et un peu penchée, le capteur est monté un peu de
travers, et des parasites arrivent sur les fils. Puis le temps passe, des heures ou des jours, et on regarde où vise le panneau.

    python scripts/essai_programme_heltec.py                 tous les essais (il faut g++ ; environ une minute)
    python scripts/essai_programme_heltec.py --detail        avec toutes les vérifications
    python scripts/essai_programme_heltec.py s2_coupe -v     un seul essai, avec tout ce que le Heltec écrit sur l'USB
    python scripts/essai_programme_heltec.py --long          plus de tirages au hasard
    python scripts/essai_programme_heltec.py --graphique     refait Cas Terrestre (démonstration)/Partie Information/Images/journees_simulees.png

Cela ne remplace pas l'essai sur la vraie carte : ni le couple des moteurs, ni l'électronique, ni la portée de la radio, ni les
bibliothèques (RadioLib, U8g2, WiFi) ne sont testés ici.
"""
import argparse
import csv
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
import rangement as RG

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICI = os.path.join(RACINE, "scripts", "essai_heltec")
HELTEC = os.path.join(RG.PROGRAMMES, "tracker_heltec")
MOTEURS = os.path.join(RG.PROGRAMMES, "moteurs_esp32c3", "moteurs_esp32c3.ino")
IMAGE = os.path.join(RG.IMAGES_INFORMATION, "journees_simulees.png")

# nom de l'essai (:graine pour le tirage au hasard) et ce qu'il montre
ESSAIS = [
    ("Une journée, de 4 h du matin au lendemain 9 h", [
        ("juin", "21 juin"), ("mars", "21 mars"), ("novembre", "26 novembre : le Soleil passe au zénith"),
        ("decembre", "21 décembre : il passe au sud, le panneau fait demi-tour par le nord"), ("nuages", "nuages au hasard"),
        ("couvert:1", "grand soleil le matin, couvert à partir de 11 h"), ("couvert:2", "le même, base posée autrement"),
        ("boussole:1", "base tournée de 25° par erreur, en juillet"), ("boussole:2", "la même erreur, en décembre"),
        ("nord:1", "réglé pour l'hémisphère nord, en juin"), ("nord:2", "réglé pour l'hémisphère nord, en janvier"),
        ("dix_jours:1", "dix jours sans personne"), ("compteurs", "49,7 jours sans coupure : les compteurs de temps repassent par zéro")]
        + [(f"annee:{2 * i}", "le 7 " + m) for i, m in enumerate(
            ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"))]),
    ("Mise sous tension", [
        ("mise_en_route", "carte neuve : commandes M, puis O")]
        + [(f"depart:{g}", "tête n'importe où, " + ("position en mémoire", "rien en mémoire", "mémoire fausse")[g % 3]) for g in range(1, 13)]
        + [("coupures", "trois coupures pendant la recherche des origines"), ("recherche_interrompue", "recherche interrompue par S, puis reprise")]),
    ("Pannes et coupures", [
        ("moteur_debranche", "moteur d'élévation débranché"), ("azimut_debranche", "moteur d'azimut débranché, réparé dans la nuit"),
        ("court_circuit", "deux fils d'un moteur se touchent"), ("bobine_coupee", "un fil de moteur coupé"),
        ("panneau_bloque", "panneau bloqué par une branche"), ("reprise", "panneau débloqué, puis reprise par le bouton"), ("vis_lachee", "moteur qui n'entraîne plus sa vis"), ("pas_perdus", "des pas perdus, deux jours de suite"),
        ("s2_coupe", "fil du fin de course coupé"), ("s2_mort", "fin de course qui ne bascule plus"), ("aimant_absent", "aimant décollé"),
        ("capteur_envers", "capteur solaire monté à l'envers"), ("sans_capteur", "capteur solaire absent"), ("sans_wattmetres", "wattmètres absents"),
        ("liaison_coupee", "liaison coupée entre les deux cartes"), ("c3_redemarre", "l'ESP32-C3 redémarre"),
        ("heltec_redemarre", "le Heltec redémarre en plein mouvement"), ("heltec_bloque", "le Heltec se bloque en plein mouvement"),
        ("coupure", "coupure du 12 V en plein mouvement"), ("batterie", "batterie faible"),
        ("chaos:1", "une trentaine d'incidents au hasard en 40 heures"), ("chaos:2", "les mêmes, tirés autrement")]),
    ("Autres modes et commandes", [
        ("sans_heure:1", "ni GNSS ni WiFi, en septembre : photodiodes seules"), ("sans_heure:2", "ni GNSS ni WiFi, en décembre"),
        ("wifi", "l'heure par le WiFi"), ("heure_fausse", "horloge réglée avec 6 minutes de retard"), ("lampe", "suivre une lampe (L)"),
        ("essai_moteurs", "essai des moteurs et du capteur (M)"), ("etalonnage", "étalonnage au papier calque (C)"), ("commandes", "E, A, S, R, G, V, bouton PRG"),
        ("garage", "garé pour le vent, puis coupure du 12 V"), ("manuel_la_nuit", "commandé à la main en pleine nuit")]),
]
EN_PLUS = [(f"annee:{g}", "le 7 ou le 22 d'un mois") for g in range(1, 48) if g > 23 or g % 2] + [(f"depart:{g}", "tête n'importe où") for g in range(13, 100)] \
    + [(f"dix_jours:{g}", "dix jours") for g in range(2, 13)] + [(f"chaos:{g}", "chaos") for g in range(3, 31)] + [("couvert:3", "couvert")]


def construire(dossier):
    """Compile les deux programmes en bibliothèques (le Heltec en trois réglages), et le monde simulé."""
    commun = ["-std=c++17", "-O2", "-Wall", "-Wextra", "-fPIC", "-I", os.path.join(ICI, "carte")]
    vide = os.path.join(dossier, "vide.cpp")
    with open(vide, "w") as f:
        f.write("int main() { return 0; }\n")
    if subprocess.run(["g++", "-m32", vide, "-o", vide + ".32"], stderr=subprocess.DEVNULL).returncode == 0:
        commun += ["-m32", "-msse2", "-mfpmath=sse"]
    else:
        print("note : pas de compilateur 32 bits sur ce PC (paquet g++-multilib) ; essai en 64 bits, un peu moins fidèle à l'ESP32\n")

    def programme(source, sortie, carte):
        return ["g++", *commun, "-shared", "-Wl,-Bsymbolic", f"-DCARTE={carte}", "-x", "c++", "-include", "Arduino.h", source, "-o", os.path.join(dossier, sortie)]

    nord, wifi = os.path.join(dossier, "nord"), os.path.join(dossier, "wifi")
    for copie in (nord, wifi):
        shutil.copytree(HELTEC, copie, ignore=shutil.ignore_patterns("wifi_prive.h"))
    with open(os.path.join(nord, "reglages.h"), encoding="utf-8") as f:                       # une ville de l'hémisphère nord
        reglages = f.read()
    for motif, valeur in ((r"(double latitude\s*=\s*)[-\d.]+", "43.60"), (r"(double longitude\s*=\s*)[-\d.]+", "1.44"),
                          (r"(int FUSEAU_H\s*=\s*)\d+", "1"), (r"(float CENTRE_AZ\s*=\s*)\d+", "180")):
        reglages, n = re.subn(motif, r"\g<1>" + valeur, reglages)
        if n != 1:
            sys.exit(f"réglage introuvable dans reglages.h : {motif}")
    with open(os.path.join(nord, "reglages.h"), "w", encoding="utf-8") as f:
        f.write(reglages)
    with open(os.path.join(wifi, "wifi_prive.h"), "w", encoding="utf-8") as f:                 # un réseau WiFi
        f.write('#define WIFI_NOM "maison"\n#define WIFI_CLE "secret"\n#define OTA_CLE "secret"\n')
    taches = [programme(MOTEURS, "c3.so", 1), programme(os.path.join(HELTEC, "tracker_heltec.ino"), "heltec.so", 0),
              programme(os.path.join(nord, "tracker_heltec.ino"), "heltec_nord.so", 0), programme(os.path.join(wifi, "tracker_heltec.ino"), "heltec_wifi.so", 0),
              ["g++", *commun, "-DCARTE=9", "-rdynamic", os.path.join(ICI, "scenarios.cpp"), "-o", os.path.join(dossier, "essai"), "-ldl"]]
    en_cours = [subprocess.Popen(t) for t in taches]
    if any([p.wait() for p in en_cours]):
        sys.exit("la compilation a échoué")


def lancer(dossier, essai, releve="", bavard=False):
    nom, _, graine = essai.partition(":")
    env = dict(os.environ, BAVARD="1") if bavard else os.environ
    return subprocess.run([os.path.join(dossier, "essai"), nom, graine or "1", *([releve] if releve else [])], capture_output=True, text=True, env=env, cwd=dossier)


def graphique(dossier):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25})
    soleil, panneau, gris = "#e08a00", "#1565c0", "#9e9e9e"
    fig, axes = plt.subplots(3, 2, figsize=(13, 9), sharex=True, sharey="row", constrained_layout=True)
    for col, (essai, titre) in enumerate((("nuages", "10 septembre, avec des nuages"), ("decembre", "21 décembre : à midi, le Soleil passe au sud du zénith"))):
        releve = os.path.join(dossier, essai + ".csv")
        r = lancer(dossier, essai, releve)
        if r.returncode:
            sys.exit(r.stdout)
        with open(releve) as f:
            lignes = [[float(x) for x in ligne] for ligne in csv.reader(f)]
        debut = (int(lignes[0][0] + 4 * 3600) // 86400) * 86400 - 4 * 3600
        lignes = [x for x in lignes if x[0] - debut < 24 * 3600]
        h = [(x[0] - debut) / 3600 for x in lignes]
        jour = [x[2] > 0 for x in lignes]
        az = lambda a: (a + 180) % 360 - 180                                               # 0 = nord, + vers l'est
        s_az = [az(x[1]) if j else float("nan") for x, j in zip(lignes, jour)]
        p_az = [az(x[3]) for x in lignes]
        s_az, p_az = ([float("nan") if i and abs(a - v[i - 1]) > 90 else a for i, a in enumerate(v)] for v in (s_az, p_az))     # pas de trait au passage du sud
        a1, a2, a3 = axes[:, col]
        a1.set_title(titre, fontsize=11, loc="left", fontweight="bold")
        for ax in (a1, a2, a3):
            ax.fill_between(h, 0, 1, where=[x[8] > 0.4 and j for x, j in zip(lignes, jour)], color="#e0e0e0", lw=0, transform=ax.get_xaxis_transform(), zorder=0)
        a1.plot(h, s_az, color=soleil, lw=5, alpha=0.6, solid_capstyle="round", label="Soleil")
        a1.plot(h, p_az, color=panneau, lw=1.6, label="panneau")
        a2.plot(h, [x[2] if j else float("nan") for x, j in zip(lignes, jour)], color=soleil, lw=5, alpha=0.6, solid_capstyle="round")
        a2.plot(h, [x[4] for x in lignes], color=panneau, lw=1.6)
        ecart = [x[5] if x[2] > 5 else float("nan") for x in lignes]
        a3.plot(h, ecart, color=panneau, lw=1.6)
        vus = sorted(e for e in ecart if e == e)
        pire = max(range(len(ecart)), key=lambda i: ecart[i] if ecart[i] == ecart[i] else -1)
        a3.annotate(f"{vus[len(vus) // 2]:.1f}° la moitié du temps,\n{vus[int(0.9 * len(vus))]:.1f}° au plus\npendant 90 % du jour".replace(".", ","), (6.2, 2), fontsize=9)
        a3.annotate(f"{ecart[pire]:.1f}° au pire".replace(".", ","), (h[pire], ecart[pire]), xytext=(8, 0) if ecart[pire] > 3 else (-10, 9), textcoords="offset points", fontsize=9)
        a3.set_xlabel("heure de La Réunion")
        a1.set_yticks([-180, -90, 0, 90, 180], ["sud", "ouest", "nord", "est", "sud"])
        a2.set_yticks([0, 30, 60, 90], ["0°\n(vertical)", "30°", "60°", "90°\n(à plat)"])
        a3.set_xlim(4, 24)
        a3.set_xticks(range(4, 25, 2), [f"{x} h" for x in range(4, 25, 2)])
        a3.set_ylim(0, 18)
    a1, b1 = axes[0]
    a1.annotate("il cherche\nses origines", (4.3, -25), fontsize=8.5, color="#555555", va="top")
    a1.annotate("le soir : origines\nrevérifiées, puis\nretour vers l'est", (19.3, -20), fontsize=8.5, color="#555555", va="top")
    b1.annotate("demi-tour par le nord :\nle sud est derrière les butées", (13.1, 40), fontsize=8.5, color="#555555", va="center")
    axes[0, 0].set_ylabel("azimut")
    axes[1, 0].set_ylabel("hauteur")
    axes[2, 0].set_ylabel("écart entre le panneau\net le Soleil (°)")
    m = plt.Rectangle((0, 0), 1, 1, color="#e0e0e0")
    poignees, noms = axes[0, 0].get_legend_handles_labels()
    axes[0, 0].legend([*poignees, m], [*noms, "nuage"], loc="upper right", frameon=False)
    fig.suptitle("Les deux programmes, simulés ensemble pendant une journée", fontsize=13, x=0.01, ha="left")
    fig.text(0.01, -0.035, "Simulation (scripts/essai_programme_heltec.py --graphique), mise sous tension à 4 h. La base est posée de travers et le capteur solaire est monté un "
             "peu de côté :\nle programme apprend la première erreur, mais ne peut pas voir la seconde. Elle fait l'essentiel de l'écart restant.", fontsize=8.5, color="#555555")
    os.makedirs(os.path.dirname(IMAGE), exist_ok=True)
    fig.savefig(IMAGE, dpi=130, bbox_inches="tight", facecolor="white")
    print("écrit :", os.path.relpath(IMAGE, RACINE))


def main():
    p = argparse.ArgumentParser(description="Essai sur PC des deux programmes du tracker, dans un monde simulé.")
    p.add_argument("essais", nargs="*", help="noms des essais à lancer (nom ou nom:graine) ; tous par défaut")
    p.add_argument("--detail", action="store_true", help="montrer toutes les vérifications")
    p.add_argument("-v", "--bavard", action="store_true", help="montrer aussi ce que le Heltec écrit sur l'USB")
    p.add_argument("--long", action="store_true", help="beaucoup plus de tirages au hasard (quelques minutes)")
    p.add_argument("--graphique", action="store_true", help="refaire l'image des journées simulées")
    o = p.parse_args()
    groupes = ESSAIS + ([("Tirages au hasard en plus", EN_PLUS)] if o.long else [])
    if o.essais:
        groupes = [("Essais demandés", [(e, "") for e in o.essais])]
    with tempfile.TemporaryDirectory() as d:
        construire(d)
        if o.graphique:
            graphique(d)
            return
        rates = total = 0
        with ThreadPoolExecutor(os.cpu_count() or 2) as pool:
            attente = [(titre, [(e, texte, pool.submit(lancer, d, e, "", o.bavard)) for e, texte in liste]) for titre, liste in groupes]
            for titre, liste in attente:
                print(titre)
                for e, texte, futur in liste:
                    r = futur.result()
                    total += 1
                    rates += r.returncode != 0
                    print(f"  {'bon  ' if r.returncode == 0 else 'FAUX '} {texte or e}  [{e}]")
                    if o.detail or o.bavard or r.returncode:
                        print("".join("      " + ligne + "\n" for ligne in (r.stdout + r.stderr).splitlines()), end="")
                    sys.stdout.flush()
    print(f"\n{total} essais : " + ("tout est bon" if not rates else f"{rates} EN ÉCHEC"))
    sys.exit(rates != 0)


if __name__ == "__main__":
    main()
