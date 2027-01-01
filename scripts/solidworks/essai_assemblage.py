#!/usr/bin/env python3
"""
Essai de la macro d'assemblage sans SolidWorks, comme essai_macro.py : LibreOffice exécute le vrai code de Construire_assemblage.swb, face à un faux SolidWorks
(faux_solidworks.py et faux_assemblage.py) qui dessine vraiment les pièces achetées et calcule vraiment les contraintes.

À la fin, la place de chacun des composants de l'assemblage est comparée à celle du modèle Python (places.json), sans se servir de ce que dit la macro.

Utilisation : python scripts/solidworks/essai_assemblage.py [documentee|reelle|contraire] [dossier de sortie]
Le dossier de sortie garde les pièces achetées d'une fois sur l'autre. Ce que cet essai ne prouve pas : le comportement du vrai SolidWorks.
"""
import glob
import json
import multiprocessing
import os
import re
import shutil
import sys
import tempfile
import time

import cadquery as cq
import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import achats as A
import assemblage as ASM
import essai_macro as E
import faux_assemblage as FA
import faux_solidworks as FS


def imprimee(t):
    """Une pièce imprimée, telle que la première macro l'aurait laissée."""
    i, dossier = t
    p = A.W.R.PIECES[i][0]()
    chemin = os.path.join(dossier, p.nom + ".SLDPRT")
    if not os.path.exists(chemin):
        p.construire().exportBrep(chemin)


def preparer(sortie):
    """Le dossier tel qu'il est chez l'utilisateur : les pièces imprimées, et le trépied à côté de la macro."""
    dossier = os.path.join(sortie, "Pieces SolidWorks")
    os.makedirs(dossier, exist_ok=True)
    with multiprocessing.get_context("spawn").Pool(4) as pool:
        pool.map(imprimee, [(i, dossier) for i in range(len(A.W.R.PIECES))], 1)
    for f in glob.glob(os.path.join(dossier, "*.SLDASM")) + [os.path.join(dossier, "Rapport_Assemblage.txt")]:
        if os.path.exists(f):
            os.remove(f)
    shutil.copy(ASM.TREPIED, sortie)
    return dossier


Y_HAUT = np.array([[-1.0, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1]])               # Z vers le haut (Python) -> Y vers le haut, panneau vers l'avant (SolidWorks)


def controler(app, dossier):
    """Chaque composant de l'assemblage complet est-il à la place du modèle Python ? Rend (nombre de composants, plus grand écart en mm, défauts)."""
    d = json.load(open(ASM.PLACES, encoding="utf-8"))
    sw = ASM.repere_solidworks()
    places = [ASM.matrice(p) for p in ASM.places(*ASM.DEPART)]
    attendus = [(ASM.GROUPES[g], sw[k][0] + ".SLDPRT", Y_HAUT @ places[g] @ np.array(m).reshape(4, 4) @ sw[k][1]) for g, k, _nom, m in d["composants"]]
    attendus.append((ASM.GROUPES[0], "Trepied.SLDPRT", Y_HAUT))

    def pose(c):
        return np.block([[c.R, c.t.reshape(3, 1) * 1000], [np.zeros((1, 3)), 1]])
    tout = app.fichiers.get(os.path.join(dossier, ASM.COMPLET + ".SLDASM"))
    if tout is None:
        return 0, 9999.0, ["pas d'assemblage complet"]
    trouves = [(c.nom.rsplit("-", 1)[0], os.path.basename(q.chemin), pose(c) @ pose(q)) for c in tout.composants for q in app.fichiers[c.chemin].composants]
    defauts, pire = [], 0.0
    for g, f, m in attendus:
        d = [np.abs((m - x) * np.array([[100.0] * 3 + [1]] * 4)).max() for h, e, x in trouves if (h, e) == (g, f)]
        if not d or min(d) > 0.02:
            defauts.append(f"{f} de {g} : {min(d) if d else 'absent'}")
        else:
            pire = max(pire, min(d))
            trouves.pop(next(i for i, (h, e, x) in enumerate(trouves) if (h, e) == (g, f) and np.abs((m - x) * np.array([[100.0] * 3 + [1]] * 4)).max() == min(d)))
    return len(attendus), pire, defauts + [f"{f} de {g} : en trop" for g, f, _m in trouves]


def main():
    humeur = sys.argv[1] if len(sys.argv) > 1 else "documentee"
    sortie = sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp(prefix="essai_assemblage_")
    t0 = time.time()
    dossier = preparer(sortie)
    print(f"dossier prêt en {time.time() - t0:.0f} s", flush=True)
    app = FA.ApplicationAsm(humeur, os.path.join(sortie, "Construire_assemblage.swb"))
    for a in sys.argv[3:]:                                       # une humeur changée à la main : cle=valeur
        k, v = a.split("=")
        app.h[k] = json.loads(v)
    code = open(ASM.SORTIE, encoding="ascii").read().replace("\r\n", "\n")
    erreur, messages = E.jouer(E.adapter(code, False), "", app)
    print("ERREUR DANS LA MACRO :" if erreur else "message final :", erreur or messages)
    rapport = os.path.join(dossier, "Rapport_Assemblage.txt")
    rapport = open(rapport, encoding="latin-1").read() if os.path.exists(rapport) else "(pas de rapport)"
    print(rapport)
    nb, pire, defauts = controler(app, dossier)
    print(f"{nb} composants comparés au modèle Python : plus grand écart {pire:.6f} mm ; {len(defauts)} défaut(s) {defauts[:5]}")
    erreurs = len(E.PROBLEMES) + bool(erreur) + len(defauts) + rapport.count("ECART") + (list(app.docs) != [ASM.COMPLET + app.h["titre"]]) + (not all(app.prefs.values())) + any(app.entiers.values())
    print(f"{sum(FS.Faux.appels.values())} commandes de l'API, {len(FS.Faux.appels)} différentes ; {erreurs} problème(s) ; {time.time() - t0:.0f} s")
    return min(erreurs, 99)


if __name__ == "__main__":
    sys.exit(main())
