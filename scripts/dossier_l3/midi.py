#!/usr/bin/env python3
"""Le passage de midi en été, à La Réunion : pourquoi le panneau quitte le Soleil trois quarts d'heure, et ce qu'y gagnerait un demi-tour commencé en avance.

Du 26 novembre au 17 janvier, le Soleil passe à midi au sud du zénith, là où l'azimut s'arrête (butées à ± 168° du nord). La tête doit alors changer
de côté par le nord : 270° environ, à 0,080°/s. Simulation indépendante du programme du Heltec, avec sa règle : un moteur à la fois, une correction
dès 0,25° d'écart sur le ciel.

    python scripts/dossier_l3/midi.py      pire écart et durée, jour par jour, avec la règle actuelle et avec le demi-tour en avance"""
import math

LATITUDE = math.radians(-20.9)
VITESSE, COURSE, SEUIL = 0.080, 168.0, 0.25              # °/s ; ° de part et d'autre du nord ; °
R, D = math.radians, math.degrees
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
JOURS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def date(j):
    for nom, n in zip(MOIS, JOURS):
        if j <= n:
            return f"{j} {nom}"
        j -= n


def soleil(j, h):
    """(hauteur, azimut depuis le nord, positif vers l'est) en degrés, le jour j de l'année à l'heure solaire h."""
    g = 2 * math.pi / 365 * (j - 1 + (h - 12) / 24)
    d = 0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g)
    w, s, c = R(15 * (h - 12)), math.sin(LATITUDE), math.cos(LATITUDE)
    est, nord, haut = -math.cos(d) * math.sin(w), math.sin(d) * c - math.cos(d) * s * math.cos(w), math.sin(d) * s + math.cos(d) * c * math.cos(w)
    return D(math.asin(max(-1, min(1, haut)))), D(math.atan2(est, nord))


def ecart(e1, a1, e2, a2):
    """Angle entre deux directions du ciel."""
    e1, a1, e2, a2 = map(R, (e1, a1, e2, a2))
    return D(math.acos(max(-1, min(1, math.sin(e1) * math.sin(e2) + math.cos(e1) * math.cos(e2) * math.cos(a1 - a2)))))


def demi_tour(j):
    """(début, fin) du demi-tour centré sur midi, ou None si le Soleil ne passe pas derrière les butées ce jour-là."""
    if not any(abs(soleil(j, 9 + i / 360)[1]) > COURSE for i in range(2160)):
        return None
    for k in range(1, 120):
        d = k / 120
        if soleil(j, 12 - d)[1] - soleil(j, 12 + d)[1] <= VITESSE * 3600 * 2 * d:
            break
    return 12 - d * 1.06, 12 + d * 1.06


def journee(j, avance=False, dt=5.0):
    """[(heure, hauteur et azimut du Soleil, hauteur et azimut de la tête, écart)] tant que le Soleil est levé."""
    tour, h, trace = demi_tour(j) if avance else None, 5.0, []
    el, az = 15.0, max(-COURSE, min(COURSE, soleil(j, 7.0)[1]))
    while h < 19:
        es, as_ = soleil(j, h)
        if es > 0:
            en_tour = False
            if tour and tour[0] <= h <= tour[1] + 0.25:
                va = max(-COURSE, min(COURSE, soleil(j, max(h, tour[1]))[1]))
                en_tour = abs(va - az) > 3
            else:
                va = max(-COURSE, min(COURSE, as_))
            ve = D(math.atan2(math.sin(R(es)), math.cos(R(es)) * math.cos(R(as_ - az)))) if avance and es > 70 else es     # la hauteur la plus juste pour l'azimut où est la tête
            ve, reste = max(-2, min(92, ve)), dt
            for axe in "EA":
                d, k = (ve - el, 1) if axe == "E" else (va - az, max(math.cos(R(el)), 0.1))
                if abs(d) * k > SEUIL or (axe == "A" and en_tour):
                    m = min(abs(d), VITESSE * reste)
                    reste -= m / VITESSE
                    if axe == "E":
                        el += math.copysign(m, d)
                    else:
                        az += math.copysign(m, d)
            trace.append((h, es, as_, el, az, ecart(el, az, es, as_)))
        h += dt / 3600
    return trace


def bilan(avance=False, dt=20.0):
    """[(jour, pire écart entre 7 h 30 et 17 h, minutes à plus de 5°)] sur l'année."""
    r = []
    for j in range(1, 366):
        t = [x[5] for x in journee(j, avance, dt) if 7.5 < x[0] < 17]
        r.append((j, max(t), sum(x > 5 for x in t) * dt / 60))
    return r


if __name__ == "__main__":
    for avance, nom in ((False, "règle actuelle"), (True, "demi-tour en avance")):
        r = bilan(avance)
        pire, dehors = max(r, key=lambda x: x[1]), [x for x in r if x[2]]
        print(f"{nom} : pire écart {pire[1]:.1f}° le {date(pire[0])} ; {len(dehors)} jours à plus de 5°" +
              (f", du {date(min(x[0] for x in dehors if x[0] > 180))} au {date(max(x[0] for x in dehors if x[0] < 180))}, {max(x[2] for x in dehors):.0f} minutes par jour au plus ; "
               f"les autres jours, {max(x[1] for x in r if not x[2]):.1f}° au pire, {sorted(x[1] for x in r if not x[2])[len(r) // 2 - 27]:.1f}° le plus souvent" if dehors else ""))
