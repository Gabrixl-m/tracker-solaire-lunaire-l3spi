"""Bilan d'énergie du tracker terrestre sur un an, sur un toit de l'Université de La Réunion (campus du Moufia,
Saint-Denis, 20,9° S, 55,48° E) : production du panneau (suivi deux axes, comparé à un panneau fixe) et
consommation de l'électronique, mois par mois, avec les graphiques.

    python scripts/bilan_energie_reunion.py

Écrit Cas Terrestre (démonstration)/Partie Energie/Bilan sur un an/*.png et bilan_mensuel.csv.

MODÈLE (tout est estimé : à confirmer avec les deux wattmètres A4 et A5, voir README du cas terrestre § 6)
* Rayonnement : irradiation globale horizontale (GHI) journalière moyenne de chaque mois, en kWh/m²/jour, relevée
  sur Weather Spark (réanalyse) pour Saint-Denis : à confirmer avec PVGIS (inaccessible depuis l'environnement de calcul).
  La courbe de la journée suit un ciel clair (Haurwitz) mis à l'échelle pour retrouver la moyenne du mois.
* Séparation direct / diffus : corrélation d'Erbs ; panneau suiveur : plan toujours perpendiculaire au Soleil,
  avec la vitesse des moteurs (0,112 °/s sur les deux axes), le seuil de correction et la course d'azimut (±168° autour de
  CENTRE_AZ, à cause des butées de la tête : il reste 24° que le panneau ne peut pas viser, tournés vers le sud) ;
  panneau fixe de comparaison : incliné de 20°, plein nord ; albédo 0,2.
* Panneau Velleman SOL10P : 0,61 A sous 1000 W/m², courant proportionnel au rayonnement, tension de la batterie
  (13 V, régulateur PWM), rendement régulateur et câbles 95 %.
* Consommation : voir CONSO ci-dessous (Heltec dans trois modes de fonctionnement, abaisseur, régulateur, capteurs, moteurs).
"""
import csv
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rangement as RG

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SORTIE = RG.BILAN
LAT, LON = -20.9, 55.48
MOIS = ("janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc.")
JOURS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
JOUR_TYPE = (17, 47, 75, 105, 135, 162, 198, 228, 258, 288, 318, 344)          # jour de l'année du 15 du mois environ
# GHI journalière moyenne, kWh/m²/jour (Weather Spark, Saint-Denis)
GHI_MOIS = (6.9, 6.4, 6.0, 5.2, 4.5, 4.0, 4.1, 4.9, 6.0, 6.9, 7.5, 7.2)

# --- panneau et chaîne de charge -------------------------------------------------------------
I_1000 = 0.61            # A sous 1000 W/m² (Velleman SOL10P)
V_BAT = 13.0             # V : tension de travail imposée par la batterie (régulateur PWM)
RENDEMENT = 0.95         # régulateur PWM et câbles
ALBEDO = 0.2
VIT_AZ = VIT_EL = 2 / 0.012 / (132 * 4075.77 / 360)  # 0,1115 °/s : 2 demi-pas en 12 ms (programme de l'ESP32-C3), roues de 132 dents
CENTRE_AZ, COURSE_AZ = 0.0, 168.0    # ° : azimut visé au milieu de la course (0 = nord : la perte est alors de 0,01 % par an, contre
                                     # 1,1 à 1,8 % avec le milieu à l'est, au sud ou à l'ouest) ; course de chaque côté (programme du C3)
SEUIL = 0.25                         # °, écart qui déclenche une correction (README § 7)

# --- consommation, en W (moyennes), sur 12 V -------------------------------------------------
# Le Heltec V4 est seul à dépendre du programme : trois modes.
HELTEC = {"Heltec éveillé en continu\n(WiFi et écran allumés)": 0.80,
          "Heltec éveillé, WiFi coupé,\nécran éteint": 0.30,
          "Heltec en sommeil léger\nentre les corrections": 0.12}
RENDEMENT_U1 = 0.88      # abaisseur 12 V -> 5 V
FIXE = {"abaisseur U1 (courant propre)": 0.05,
        "régulateur A6 (< 6 mA)": 0.07,
        "capteur Hall A3144 (≈ 4,5 mA sous 5 V)": 0.03,
        "wattmètres, ADS1115, tirages": 0.02}
P_C3 = 0.12              # W : ESP32-C3 (pilote les moteurs), éveillé en continu, WiFi coupé (≈ 24 mA sous 5 V)
P_MOTEUR = 1.35          # W : un 28BYJ-48 de 12 V, 1,875 bobine de 200 Ω alimentée en moyenne (programme de l'ESP32-C3)
BATTERIE_WH = 60.0       # 12 V 5 Ah
BATTERIE_UTILE = 30.0    # on n'en utilise que la moitié


def declinaison(n):
    return 23.45 * math.sin(math.radians(360 * (284 + n) / 365))


def excentricite(n):
    return 1 + 0.033 * math.cos(math.radians(360 * n / 365))


def position_soleil(n, h_solaire):
    """(élévation, azimut depuis le nord, sens horaire), degrés ; h_solaire : heure solaire vraie, h."""
    d = math.radians(declinaison(n))
    phi = math.radians(LAT)
    w = math.radians(15 * (h_solaire - 12))
    sin_el = math.sin(phi) * math.sin(d) + math.cos(phi) * math.cos(d) * math.cos(w)
    el = math.degrees(math.asin(max(-1, min(1, sin_el))))
    cos_el = math.sqrt(max(1e-12, 1 - sin_el ** 2))
    cos_az = (math.sin(d) - sin_el * math.sin(phi)) / (cos_el * math.cos(phi))
    az = math.degrees(math.acos(max(-1, min(1, cos_az))))
    if w > 0:
        az = 360 - az
    return el, az


def ghi_ciel_clair(el):
    c = math.sin(math.radians(el))
    return 1098 * c * math.exp(-0.057 / c) if c > 0.02 else 0.0


def erbs(kt):
    if kt <= 0.22:
        return 1 - 0.09 * kt
    if kt <= 0.8:
        return 0.9511 - 0.1604 * kt + 4.388 * kt ** 2 - 16.638 * kt ** 3 + 12.336 * kt ** 4
    return 0.165


def vecteur(el, az):
    e, a = math.radians(el), math.radians(az)
    return np.array([math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)])      # est, nord, haut


def iam(cos_aoi):
    """Perte de réflexion aux grands angles d'incidence (ASHRAE, b0 = 0,05)."""
    if cos_aoi <= 0.05:
        return 0.0
    return max(0.0, 1 - 0.05 * (1 / cos_aoi - 1))


def poa(ghi, dhi, dni, cos_zen, v_soleil, v_plan, tilt_deg):
    cos_aoi = float(np.dot(v_soleil, v_plan))
    direct = dni * max(0.0, cos_aoi) * iam(cos_aoi)
    b = math.radians(tilt_deg)
    return direct + dhi * (1 + math.cos(b)) / 2 + ALBEDO * ghi * (1 - math.cos(b)) / 2, cos_aoi


def dans_la_course(az, ici):
    """Position d'azimut (° depuis le milieu de la course) qui vise az, la plus proche d'ici ; en butée si aucune ne convient."""
    c = (az - CENTRE_AZ + 180) % 360 - 180
    permis = [x for x in (c - 360, c, c + 360) if abs(x) <= COURSE_AZ]
    if permis:
        return min(permis, key=lambda x: abs(x - ici))
    return min((-COURSE_AZ, COURSE_AZ), key=lambda x: abs((x - c + 180) % 360 - 180) + 1e-3 * abs(x - ici))


def jour(n, ghi_jour, pas_s=60, fin=None):
    """Simule une journée : retourne les tableaux (heure, puissance panneau suiveur W, puissance panneau fixe W,
    écart de pointage °, moteur allumé s) sur le pas de temps demandé. fin : liste où ranger le retour d'azimut du soir (°)."""
    t = np.arange(0, 24 * 3600, pas_s) / 3600.0
    el_s = np.array([position_soleil(n, h)[0] for h in t])
    cs = np.array([ghi_ciel_clair(e) for e in el_s])
    cs_jour = cs.sum() * pas_s / 3600 / 1000.0                                  # kWh/m²
    k = ghi_jour / cs_jour
    ghi = cs * k
    p_suiv, p_fixe, erreur, moteur = np.zeros_like(t), np.zeros_like(t), np.zeros_like(t), np.zeros_like(t)
    plan_el, plan_az = None, None
    ecc = excentricite(n)
    v_fixe = vecteur(90 - 20, 0)                                                  # incliné de 20°, plein nord
    for i, h in enumerate(t):
        el, az = position_soleil(n, h)
        if el <= 0.5:
            continue
        cos_zen = math.sin(math.radians(el))
        i0 = 1367 * ecc * cos_zen
        kt = min(ghi[i] / i0, 1.0) if i0 > 0 else 0.0
        dhi = min(erbs(kt) * ghi[i], ghi[i])
        dni = (ghi[i] - dhi) / cos_zen
        v_s = vecteur(el, az)
        if plan_el is None:                                                       # au lever : le panneau est déjà tourné vers le Soleil
            plan_el, plan_az = max(5.0, el), dans_la_course(az, 0.0)
            matin = plan_az
        # le suiveur : corrige quand l'écart dépasse le seuil, à vitesse limitée, un axe après l'autre
        d_az = dans_la_course(az, plan_az) - plan_az
        d_el = el - plan_el
        reste = pas_s
        for axe, ecart, vit in (("el", d_el, VIT_EL), ("az", d_az, VIT_AZ)):
            if abs(ecart) > SEUIL and reste > 0:
                depl = min(abs(ecart), vit * reste)
                t_m = depl / vit
                moteur[i] += t_m
                reste -= t_m
                if axe == "el":
                    plan_el += math.copysign(depl, ecart)
                else:
                    plan_az += math.copysign(depl, ecart)
        plan_el = min(max(plan_el, 5.0), 92.0)
        vise = CENTRE_AZ + plan_az
        v_p = vecteur(min(plan_el, 90.0) if plan_el <= 90 else 180 - plan_el, vise if plan_el <= 90 else vise + 180)
        tilt = 90 - plan_el if plan_el <= 90 else plan_el - 90
        g_suiv, cos_aoi = poa(ghi[i], dhi, dni, cos_zen, v_s, v_p, tilt)
        erreur[i] = math.degrees(math.acos(max(-1, min(1, cos_aoi))))
        g_fixe, _ = poa(ghi[i], dhi, dni, cos_zen, v_s, v_fixe, 20.0)
        p_suiv[i] = I_1000 * g_suiv / 1000 * V_BAT * RENDEMENT
        p_fixe[i] = I_1000 * g_fixe / 1000 * V_BAT * RENDEMENT
    if fin is not None:
        fin.append(abs(plan_az - matin))
    return t, p_suiv, p_fixe, erreur, moteur, ghi


def conso_mois(duree_moteur_s, heltec_w):
    """Wh/jour pour un mode du Heltec : (détail par poste)."""
    return {"Heltec (+ abaisseur)": heltec_w / RENDEMENT_U1 * 24,
            "ESP32-C3 (+ abaisseur)": P_C3 / RENDEMENT_U1 * 24,
            **{k: v * 24 for k, v in FIXE.items()},
            "moteurs": P_MOTEUR * duree_moteur_s / 3600}


def vitesse_az_max(n):
    """Vitesse maximale de l'azimut du Soleil sur la journée n, en °/min."""
    az = [position_soleil(n, 10 + i / 600)[1] for i in range(0, 4 * 600)]
    d = np.abs((np.diff(az) + 540) % 360 - 180)
    return float(d.max() * 600 / 60)


def calculer():
    res = []
    for m in range(12):
        retour = []
        t, p_suiv, p_fixe, err, mot, ghi = jour(JOUR_TYPE[m], GHI_MOIS[m], fin=retour)
        e_suiv = p_suiv.sum() / 60
        e_fixe = p_fixe.sum() / 60
        # chaque soir : panneau garé à plat, puis retour vers l'azimut du lever ; le matin, il se redresse
        retour_s = retour[0] / VIT_AZ + 2 * 85 / VIT_EL
        res.append(dict(mois=m, e_suiv=e_suiv, e_fixe=e_fixe, mot_s=mot.sum() + retour_s,
                        p_suiv=p_suiv, p_fixe=p_fixe, err=err, t=t, ghi=ghi))
    return res


def graphiques(res):
    os.makedirs(SORTIE, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25})
    mois = np.arange(12)
    e_suiv = np.array([r["e_suiv"] for r in res])
    e_fixe = np.array([r["e_fixe"] for r in res])
    cons = {nom: np.array([sum(conso_mois(r["mot_s"], w).values()) for r in res]) for nom, w in HELTEC.items()}
    noms = list(HELTEC)
    coul_c = ("#b3261e", "#e08a00", "#2e7d32")
    bleu = "#1565c0"

    # 1. consommation par poste, mode économe et mode éveillé
    fig, ax = plt.subplots(figsize=(9, 4.6))
    postes = ["Heltec (+ abaisseur)", "ESP32-C3 (+ abaisseur)"] + list(FIXE) + ["moteurs"]
    coul_p = ("#b3261e", "#e08a00", "#9e9e9e", "#757575", "#bdbdbd", "#e0e0e0", "#1565c0")
    moy_mot = np.mean([r["mot_s"] for r in res])
    bas = np.zeros(3)
    for p, c in zip(postes, coul_p):
        vals = np.array([conso_mois(moy_mot, w)[p] for w in HELTEC.values()])
        ax.bar(range(3), vals, bottom=bas, color=c, edgecolor="white", label=p)
        for i, v in enumerate(vals):
            if v > 0.9:
                ax.text(i, bas[i] + v / 2, f"{v:.1f}", ha="center", va="center", fontsize=8,
                        color="white" if c in ("#b3261e", "#757575", "#1565c0", "#e08a00") else "black")
        bas += vals
    for i, b in enumerate(bas):
        ax.text(i, b + 0.4, f"{b:.1f} Wh/jour", ha="center", fontweight="bold")
    ax.set_xticks(range(3))
    ax.set_xticklabels(noms)
    ax.set_ylabel("Énergie consommée (Wh par jour)")
    ax.set_title("Consommation du tracker par poste, selon le mode du Heltec")
    ax.legend(fontsize=8, loc="upper right")
    ax.set_ylim(0, bas.max() * 1.15)
    fig.tight_layout()
    fig.savefig(os.path.join(SORTIE, "1_consommation_par_poste.png"), dpi=130)
    plt.close(fig)

    # 2. production vs consommation sur l'année
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    ax.bar(mois - 0.2, e_suiv, 0.4, color=bleu, label="Production, panneau suiveur 2 axes")
    ax.bar(mois + 0.2, e_fixe, 0.4, color="#90caf9", label="Production, panneau fixe incliné de 20° (comparaison)")
    for (nom, c), cc in zip(cons.items(), coul_c):
        ax.plot(mois, c, "-o", color=cc, ms=4, label="Consommation : " + nom.replace("\n", " "))
    ax.set_xticks(mois)
    ax.set_xticklabels(MOIS)
    ax.set_ylabel("Énergie (Wh par jour, moyenne du mois)")
    ax.set_title("Production et consommation, Université de La Réunion (Saint-Denis)")
    ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=1, frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(SORTIE, "2_production_et_consommation.png"), dpi=130, bbox_inches="tight")
    plt.close(fig)

    # 3. rapport production / consommation
    fig, ax = plt.subplots(figsize=(9, 4.6))
    meilleur = {}
    for (nom, c), cc in zip(cons.items(), coul_c):
        r = e_suiv / c
        ax.plot(mois, r, "-o", color=cc, label=nom.replace("\n", " "))
        meilleur[nom] = int(np.argmax(r))
        ax.annotate(f"{MOIS[meilleur[nom]]} : ×{r.max():.1f}", (meilleur[nom], r.max()), textcoords="offset points",
                    xytext=(0, 7), ha="center", fontsize=8, color=cc)
    ax.axhline(1, color="black", lw=1)
    ax.text(11.4, 1.03, "production = consommation", ha="right", fontsize=8)
    ax.set_xticks(mois)
    ax.set_xticklabels(MOIS)
    ax.set_ylabel("Production ÷ consommation")
    ax.set_title("Rapport production / consommation par mois (panneau suiveur)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(SORTIE, "3_rapport_production_consommation.png"), dpi=130)
    plt.close(fig)

    # 4. journées types : puissance du panneau et consommation instantanée (solstices)
    solstices = {11: jour(355, GHI_MOIS[11]), 5: jour(172, GHI_MOIS[5])}
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.3), sharey=True)
    for ax, m, titre in zip(axes, (11, 5), ("21 décembre (été austral)", "21 juin (hiver austral)")):
        t_, p_s, p_f, _e, _m, _g = solstices[m]
        ax.fill_between(t_, p_s, color=bleu, alpha=0.5, label="panneau suiveur")
        ax.plot(t_, p_f, color="#1e88e5", lw=1.2, ls="--", label="panneau fixe (20°)")
        for (nom, w), cc in zip(HELTEC.items(), coul_c):
            ax.axhline(sum(FIXE.values()) + w / RENDEMENT_U1, color=cc, lw=1.2, ls=":",
                       label="conso. " + nom.splitlines()[0].replace("Heltec ", "") if m == 11 else None)
        ax.set_title(titre + f" : {p_s.sum() / 60:.0f} Wh")
        ax.set_xlim(5, 19)
        ax.set_xlabel("Heure solaire")
    axes[0].set_ylabel("Puissance (W)")
    axes[0].legend(fontsize=7, loc="upper left")
    fig.suptitle("Journée type de beau temps moyen : panneau 10 W sur régulateur PWM")
    fig.tight_layout()
    fig.savefig(os.path.join(SORTIE, "4_journees_types.png"), dpi=130)
    plt.close(fig)

    # 5. autonomie sans soleil et jours très nuageux consécutifs tenables
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.4))
    for (nom, c), cc in zip(cons.items(), coul_c):
        jours_noirs = BATTERIE_UTILE / c
        a1.plot(mois, np.full(12, jours_noirs), "-o", color=cc, ms=4, label=nom.replace("\n", " "))
        prod_nuage = 0.15 * e_suiv
        deficit = np.maximum(c - prod_nuage, 1e-9)
        a2.plot(mois, np.minimum(BATTERIE_UTILE / deficit, 60), "-o", color=cc, ms=4, label=nom.replace("\n", " "))
    a1.set_title("Autonomie sans aucun soleil\n(30 Wh utiles dans la batterie)")
    a1.set_ylabel("jours")
    a2.set_title("Jours très nuageux consécutifs tenables\n(panneau à 15 % de la moyenne du mois)")
    a2.set_ylabel("jours (plafonné à 60)")
    for ax in (a1, a2):
        ax.set_xticks(mois)
        ax.set_xticklabels(MOIS, rotation=45)
    a1.legend(fontsize=7, loc="center", bbox_to_anchor=(0.62, 0.69))
    fig.tight_layout()
    fig.savefig(os.path.join(SORTIE, "5_autonomie.png"), dpi=130)
    plt.close(fig)

    # 6. gain du suivi par mois, et écart de pointage le 21 décembre (soleil près du zénith, azimut trop lent)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.4))
    gain = (e_suiv / e_fixe - 1) * 100
    a1.bar(mois, gain, color=bleu)
    for i, g in enumerate(gain):
        a1.text(i, g + 1, f"{g:.0f}", ha="center", fontsize=8)
    a1.set_xticks(mois)
    a1.set_xticklabels(MOIS, rotation=45)
    a1.set_ylabel("%")
    a1.set_title("Gain du suivi deux axes\nsur un panneau fixe incliné de 20°")
    t_, _ps, _pf, err_, _m, _g = solstices[11]
    a2.plot(t_, err_, color="#b3261e")
    a2.set_xlim(6, 18)
    a2.set_ylim(0, 1.0)
    a2.set_xlabel("Heure solaire")
    a2.set_ylabel("Écart panneau - Soleil (°)")
    a2.set_title("21 décembre : écart de pointage\n(Soleil à 2,5° du zénith à midi)")
    a2.text(6.2, 0.82, f"azimut à suivre : jusqu'à {vitesse_az_max(355):.1f} °/min\n"
                       f"moteur d'azimut : {VIT_AZ * 60:.1f} °/min", fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(SORTIE, "6_gain_du_suivi_et_ecart.png"), dpi=130)
    plt.close(fig)

    # résumé chiffré
    with open(os.path.join(SORTIE, "bilan_mensuel.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(["mois", "GHI kWh/m2/j", "production suiveur Wh/j", "production fixe Wh/j", "gain suivi %",
                    "moteurs s/j", *[f"conso Wh/j : {n.splitlines()[0]}" for n in noms],
                    *[f"ratio P/C : {n.splitlines()[0]}" for n in noms]])
        for m, r in enumerate(res):
            w.writerow([MOIS[m], GHI_MOIS[m], f"{r['e_suiv']:.1f}", f"{r['e_fixe']:.1f}",
                        f"{(r['e_suiv'] / r['e_fixe'] - 1) * 100:.0f}", f"{r['mot_s']:.0f}",
                        *[f"{cons[n][m]:.1f}" for n in noms], *[f"{r['e_suiv'] / cons[n][m]:.2f}" for n in noms]])
    return e_suiv, e_fixe, cons, meilleur


def main():
    res = calculer()
    e_suiv, e_fixe, cons, meilleur = graphiques(res)
    print("mois   GHI   suiveur  fixe  gain%  moteurs(s)  conso(3 modes)        ratio(3 modes)")
    for m, r in enumerate(res):
        c = [cons[n][m] for n in cons]
        print(f"{MOIS[m]:6s} {GHI_MOIS[m]:4.1f} {r['e_suiv']:8.1f} {r['e_fixe']:6.1f} {(r['e_suiv'] / r['e_fixe'] - 1) * 100:5.0f}"
              f" {r['mot_s']:8.0f}   {c[0]:5.1f} {c[1]:5.1f} {c[2]:5.1f}    {r['e_suiv'] / c[0]:4.2f} {r['e_suiv'] / c[1]:4.2f} {r['e_suiv'] / c[2]:4.2f}")
    j = np.array(JOURS)
    print(f"année : suiveur {(e_suiv * j).sum() / 1000:.1f} kWh, fixe {(e_fixe * j).sum() / 1000:.1f} kWh "
          f"(gain {((e_suiv * j).sum() / (e_fixe * j).sum() - 1) * 100:.0f} %)")
    for n, c in cons.items():
        print(f"{n.splitlines()[0]:28s} conso {(c * j).sum() / 1000:.1f} kWh/an ({c.mean():.1f} Wh/j) ; "
              f"ratio annuel {(e_suiv * j).sum() / (c * j).sum():.2f} ; meilleur mois : {MOIS[meilleur[n]]}")
    print("pire mois (ratio mini) :", MOIS[int(np.argmin(e_suiv / cons[list(cons)[0]]))])

if __name__ == "__main__":
    main()
