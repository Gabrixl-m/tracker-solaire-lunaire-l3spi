#!/usr/bin/env python3
"""
Essai de la macro de l'étude du moyeu sans SolidWorks, comme essai_macro.py : LibreOffice exécute le vrai code d'Etude_Moyeu.swb, face à un faux SolidWorks Simulation
(faux_simulation.py) qui calcule vraiment, avec CalculiX et un autre maillage, ce que la macro lui demande.

À la fin, les charges et les appuis que la macro a laissés dans les études sont relus et comparés à ceux qu'il fallait, sans se servir de ce qu'elle dit.

Utilisation : python scripts/solidworks/essai_etude.py [documentee|contraire|rigide|ancienne] [panne]        (une minute ; la première fois, le calcul en plus)
  pannes : sans_module, sans_licence, sans_separation, ouvert, sans_piece ; la macro doit alors le dire, et s'arrêter proprement ; sans_faces : elle doit s'en passer
Ce que cet essai ne prouve pas : le comportement du vrai SolidWorks.
"""
import os
import re
import shutil
import sys
import tempfile
import time

import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import essai_macro as E
import etude_moyeu as EM
import faux_simulation as FA
import faux_solidworks as FS

MAILLE = 4.0                                  # mm : pas celle de la référence, pour que les deux calculs diffèrent un peu, comme deux logiciels


def main():
    humeur, panne = (sys.argv[1:] + ["documentee", ""][len(sys.argv) - 1:])[:2]
    t0, memoire = time.time(), os.environ.get("MEMOIRE_ETUDE", tempfile.gettempdir())
    ef = FA.elements(MAILLE, memoire)
    sortie = tempfile.mkdtemp(prefix="essai_etude_")
    pieces, logiciel = os.path.join(sortie, "Pieces SolidWorks"), os.path.join(sortie, "SOLIDWORKS")
    os.makedirs(pieces)
    for f in ("Simulation/cosworks.dll", "api/redist/SolidWorks.Interop.cosworks.dll"):
        os.makedirs(os.path.dirname(os.path.join(logiciel, f)))
        if panne != "sans_module" or "api" in f:
            open(os.path.join(logiciel, f), "w").write("faux")
    source = os.path.join(pieces, "Moyeu.SLDPRT")
    if panne != "sans_piece":
        shutil.copy(FA.moyeu(memoire), source)
        avant = open(source, "rb").read()
    app = FA.ApplicationEtude(humeur, os.path.join(sortie, "Etude_Moyeu.swb"), logiciel + "/sldworks.exe", ef)
    if panne.startswith("sans_") and panne != "sans_piece":
        setattr(app, panne, True)
    if panne == "ouvert":
        app.OpenDoc6(source, 1, 1, "", 0, 0)
    code = open(EM.SORTIE, encoding="ascii").read().replace("\r\n", "\n")
    code = code.replace('InStr("\\/:*?<>|"', 'InStr("/:*?<>|"')                                     # la barre Windows : adapter() la change partout
    pesee = "Res.GetReactionForcesAndMomentsWithSelections Pas, Nothing, 0, (FacesTenues), a, b, e"           # LibreOffice ne reçoit pas un tableau par un argument
    assert code.count(pesee) == 1
    code = code.replace(pesee, "a = Res.GetReactionForcesAndMomentsWithSelections(Pas, Nothing, 0, (FacesTenues))")
    erreur, messages = E.jouer(E.adapter(code, False), "", app)
    print("ERREUR DANS LA MACRO :" if erreur else "message final :", erreur or messages)
    dossier = os.path.join(sortie, "Etude du moyeu")
    rapport = os.path.join(dossier, "Rapport_Etude.txt")
    rapport = open(rapport, encoding="latin-1").read() if os.path.exists(rapport) else "(pas de rapport)"
    print(rapport)
    defauts = []
    if panne != "sans_piece":
        defauts += ["la pièce d'origine a changé"] if open(source, "rb").read() != avant else []
    if not panne:
        c = ef.c
        for v in EM.VENTS:
            x = app.etudes.get(f"Poids et vent de {v} m par s")
            if x is None or not x.reponse:
                defauts.append(f"pas de calcul à {v} m/s")
                continue
            voulu = {((c["x"], c["y"], c["dessus"]), (0, 0, -c["poids"])), ((0, 0, c["hauteur_vent"]), (0, -c["vents"][str(v)], 0))}
            pose = [(np.array(q.lieu) * app.s["lieu"][int(q.v["LocationUnit"])], np.array(q.force) * app.s["force"][q.unite], q.raide) for q in x.charges]
            for p, f in voulu:
                if not any(np.abs(a - p).max() < 0.01 and np.abs(b - f).max() < 0.01 and raide == (humeur == "rigide") for a, b, raide in pose):
                    defauts.append(f"charge absente ou fausse à {v} m/s : {f}")
            if len(pose) != 2:
                defauts.append(f"{len(pose)} charges à {v} m/s")
        defauts += [f"{len(app.images)} images"] if len(app.images) < (6 if app.s["traces"] else 2) else []
        defauts += ["pièce non enregistrée"] if not app.actif.enregistre else []
        defauts += ["le rapport ne dit pas que l'étude est réussie"] if "=== etude reussie" not in rapport or "ECART" in rapport else []
        defauts += ["définitions jointes pour rien"] if os.path.exists(os.path.join(dossier, "SolidWorks.Interop.cosworks.dll")) else []
    else:
        attendu = {"sans_faces": "L'etude du moyeu est faite", "sans_module": "module Simulation n'est pas charge", "sans_piece": "Moyeu.SLDPRT est introuvable", "ouvert": "Ferme d'abord le moyeu"}.get(panne, "L'etude est a revoir")
        defauts += [f"message attendu : {attendu}"] if attendu not in (messages or "") else []
        if "a revoir" in attendu:
            defauts += ["définitions non jointes"] if not os.path.exists(os.path.join(dossier, "SolidWorks.Interop.cosworks.dll")) else []
    problemes = len(E.PROBLEMES) + bool(erreur) + len(defauts)
    print("défauts :", defauts or "aucun", "; images :", app.images)
    print(f"{sum(FS.Faux.appels.values())} commandes, {len(FS.Faux.appels)} différentes, {app.calculs} calculs ; {problemes} problème(s) ; {time.time() - t0:.0f} s")
    shutil.rmtree(sortie)
    return min(problemes, 99)


if __name__ == "__main__":
    sys.exit(main())
