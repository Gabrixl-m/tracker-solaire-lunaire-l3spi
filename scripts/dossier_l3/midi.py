#!/usr/bin/env python3
"""Le passage de midi en été, à La Réunion : pourquoi le panneau quitte le Soleil pendant trois quarts d'heure, et ce qui l'éviterait.

De fin novembre à mi-janvier, le Soleil passe à midi au sud du zénith, là où l'azimut s'arrête (à ± 168° du nord). La tête doit alors changer
de côté par le nord : 270° environ, à 0,112°/s. La V1 garde ce comportement. Deux pistes pour la V2, à combiner : donner à l'azimut un peu plus d'un
tour, pour suivre le Soleil par le sud, et commencer à tourner avant midi. Simulation indépendante du programme du Heltec, avec sa règle : un moteur
à la fois, une correction dès 0,25° d'écart sur le ciel.

    python scripts/dossier_l3/midi.py      pire écart et durée sur l'année, pour la V1 et pour les pistes de la V2"""
import math

LATITUDE = math.radians(-20.9)
VITESSE, SEUIL = 2 / 0.012 / (132 * 4075.77 / 360), 0.25  # °/s (0,112 : programme de l'ESP32-C3) ; °
V1, V2 = (-168.0, 168.0), (-115.0, 270.0)                # course d'azimut, en degrés depuis le nord, vers l'est : 336°, et 385° pour la V2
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


def vise(j, h, course=V1):
    """Azimut à donner à la tête pour viser le Soleil. Avec plus d'un tour, les après-midi d'été se suivent par le sud (de 180 à 270°)."""
    a = soleil(j, h)[1]
    if course[1] > 180 and a < 0 and abs(soleil(j, 12)[1]) > 90:
        a += 360
    return max(course[0], min(course[1], a))


def demi_tour(j, course=V1):
    """(début, fin) d'un changement de côté centré sur midi, ou None les jours où le Soleil ne tourne jamais plus vite que la tête."""
    a = [vise(j, 11 + i / 60, course) for i in range(121)]
    if max(abs(q - p) for p, q in zip(a, a[1:])) < VITESSE * 60:
        return None
    for k in range(1, 120):
        d = k / 120
        if abs(vise(j, 12 - d, course) - vise(j, 12 + d, course)) <= VITESSE * 3600 * 2 * d:
            break
    return 12 - d * 1.06, 12 + d * 1.06


def journee(j, avance=False, dt=5.0, course=V1):
    """[(heure, hauteur et azimut du Soleil, hauteur et azimut de la tête, écart)] tant que le Soleil est levé."""
    tour, h, trace = demi_tour(j, course) if avance else None, 5.0, []
    el, az = 15.0, vise(j, 7.0, course)
    while h < 19:
        es, as_ = soleil(j, h)
        if es > 0:
            en_tour = False
            if tour and tour[0] <= h <= tour[1] + 0.25:
                va = vise(j, max(h, tour[1]), course)
                en_tour = abs(va - az) > 3
            else:
                va = vise(j, h, course)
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


def bilan(avance=False, dt=20.0, course=V1):
    """[(jour, pire écart entre 7 h 30 et 17 h, minutes à plus de 5°)] sur l'année."""
    r = []
    for j in range(1, 366):
        t = [x[5] for x in journee(j, avance, dt, course) if 7.5 < x[0] < 17]
        r.append((j, max(t), sum(x > 5 for x in t) * dt / 60))
    return r


if __name__ == "__main__":
    for nom, avance, course in (("V1, programme actuel", False, V1), ("V1, demi-tour commencé avant midi", True, V1),
                                ("V2, course de 385°", False, V2), ("V2, course de 385° et départ avant midi", True, V2)):
        r = bilan(avance, course=course)
        pire, dehors, reste = max(r, key=lambda x: x[1]), [x for x in r if x[2]], sorted(x[1] for x in r if not x[2])
        print(f"{nom} : pire écart {pire[1]:.1f}° le {date(pire[0])} ; {len(dehors)} jours à plus de 5°" +
              (f", du {date(min(x[0] for x in dehors if x[0] > 180))} au {date(max(x[0] for x in dehors if x[0] < 180))}, {max(x[2] for x in dehors):.0f} minutes par jour au plus" if dehors else "") +
              f" ; les autres jours, {reste[-1]:.1f}° au pire, {reste[len(reste) // 2]:.1f}° le plus souvent")
