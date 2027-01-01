#!/usr/bin/env python3
"""
Essai de la macro SolidWorks sans SolidWorks : LibreOffice exécute le vrai code VBA de Construire_pieces.swb, face à un faux SolidWorks (faux_solidworks.py) qui
contrôle chaque commande et construit vraiment les pièces. Chaque pièce obtenue est ensuite comparée au fichier STEP du dépôt, celui qu'on imprime.

Seules trois choses sont remplacées dans le code : Application.SldWorks (le faux), les fenêtres InputBox et MsgBox, et la barre des chemins Windows.

Utilisation : python scripts/solidworks/essai_macro.py [documentee|contraire] [pièces : 1-25, 3, TOUT] [dossier de sortie]
LibreOffice et son module Python « uno » (python3-uno) doivent être installés : le code passe par pont_uno.py. Ce que cet essai ne prouve pas : le comportement du vrai SolidWorks.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from multiprocessing.connection import Listener

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import cadquery as cq

import faux_solidworks as FS
import verifier as W

MACRO = os.path.join(W.F.RG.SOLIDWORKS, "Construire_pieces.swb")


def adapter(code, saisie=True):
    """Le code de la macro, avec le faux SolidWorks à la place du vrai : {module: code}. LibreOffice n'accepte pas un module aussi long : les sous-programmes des
    pièces sont répartis dans d'autres modules, et « Private » devient « Public » pour qu'ils se voient."""
    entree = re.findall(r"(?m)^(?:Private |Public )?(?:Sub|Function) (\w+)\(\)", code)
    assert entree == ["main"], f"SolidWorks lancerait {entree[-1]}, le dernier sous-programme sans argument"
    for m in re.findall(r"\.(?:CreatePoint|CreateTransform|AddRelation|AddComponents3)[ (].*", code):
        assert re.search(r"\(\(\w+\)", m), f"un tableau doit être envoyé entre doubles parenthèses, sinon SolidWorks lit des zéros : {m}"

    def remplace(a, b, n=None):
        nonlocal code
        assert code.count(a) and (n is None or code.count(a) == n), (a, code.count(a))
        code = code.replace(a, b)
    remplace("Application.SldWorks", "FauxSW", 1)
    remplace("Sub main()", "Sub Principal()", 1)
    if saisie:
        remplace("InputBox(", "Saisie(", 1)
    remplace("MsgBox ", "Annonce ")
    remplace("\\", "/")
    code = code.replace("(combi / 4)", "(combi \\ 4)")                     # la division entière, elle, reste
    # LibreOffice ne sait pas recevoir un objet « Nothing » : il arrive vide, et cette fonction le remet en forme
    code = re.sub(r"(?m)\bSet ([\w().]+) = (?!Nothing\b)([^':\r\n]+?)(?=$| Else | *'|:)", r"Set \1 = ObjetOuRien(\2)", code)
    ajout = """
Public Function ObjetOuRien(ByVal v As Variant) As Object
    If IsEmpty(v) Or IsNull(v) Then
        Set ObjetOuRien = Nothing
    Else
        Set ObjetOuRien = v
    End If
End Function
Function Lancer(ByVal o As Object, ByVal r As String) As String
    Set FauxSW = o
    Reponse = r
    Messages = ""
    Call Principal()
    Lancer = Messages
End Function
Private Function Saisie(ByVal t As String, ByVal titre As String, ByVal d As String) As String
    If Len(t) > 1000 Then Messages = Messages & "MENU TROP LONG " & Len(t) & "|"
    Saisie = Reponse
End Function
Private Sub Annonce(ByVal t As String)
    Messages = Messages & t & "|"
End Sub
"""
    code = re.sub(r"(?m)^Private (Sub|Function)", r"Public \1", code[code.index("Option Explicit"):])
    motif = r"(?ms)^Public Sub P\d\d_.*?^End Sub\n"
    moteur, pieces = re.sub(motif, "", code), re.findall(motif, code)
    tete = "Option VBASupport 1\nOption Explicit\n"
    modules = {"Macro": moteur.replace("Option Explicit", tete + "Dim FauxSW As Object, Reponse As String, Messages As String", 1) + ajout}
    for p in pieces:
        nom = f"Pieces{len(modules)}"
        dernier = f"Pieces{len(modules) - 1}"
        if dernier in modules and len(modules[dernier]) + len(p) < 30000:
            modules[dernier] += p
        else:
            modules[nom] = tete + p
    return modules


def jouer(code, pieces, app):
    """Lance LibreOffice (pont_uno.py) et répond à la macro. Rend (erreur ou None, messages affichés)."""
    objets = [app]
    nums = {id(app): 0}

    def partir(v):
        if isinstance(v, FS.Faux):
            if id(v) not in nums:
                nums[id(v)] = len(objets)
                objets.append(v)
            return ("O", nums[id(v)], type(v).__name__)
        if v is None:
            return ("N",)
        if isinstance(v, (tuple, list)):
            return ("T", [partir(x) for x in v])
        return v

    def venir(v):
        if isinstance(v, tuple):
            return objets[v[1]] if v[0] == "O" else tuple(venir(x) for x in v[1])
        return v
    adresse = os.path.join(tempfile.mkdtemp(prefix="essai_"), "pont")
    with Listener(adresse, authkey=b"essai") as ecoute:
        proc = subprocess.Popen(["/usr/bin/python3", os.path.join(ICI, "pont_uno.py"), adresse, str(20000 + os.getpid() % 20000)])
        with ecoute.accept() as lien:
            lien.send((code, pieces, partir(app)))
            while True:
                q = lien.recv()
                if q[0] == "fini":
                    break
                if q[0] == "erreur":
                    raise RuntimeError(q[1])
                o = objets[q[1]]
                try:
                    if q[0] == "genre":
                        r = o.genre(q[2])
                    elif q[0] == "appel":
                        r = partir(o.appeler(q[2], [venir(x) for x in q[3]]))
                    elif q[0] == "lire":
                        r = partir(o.lire(q[2]))
                    else:
                        r = o.ecrire(q[2], venir(q[3]))
                    lien.send(("bon", r))
                except Exception as e:
                    if isinstance(e, FS.Absente):
                        lien.send(("erreur", str(e)))
                        continue
                    print(f"!!! {type(o).__name__}.{q[2]} : {type(e).__name__} {e}", flush=True)
                    if not isinstance(e, (FS.Refus, AssertionError)):
                        traceback.print_exc()
                    PROBLEMES.append(f"{type(o).__name__}.{q[2]}")
                    lien.send(("erreur", f"{type(e).__name__} {e}"))
        proc.wait(20)
    return q[1]


PROBLEMES = []


def main():
    humeur = sys.argv[1] if len(sys.argv) > 1 else "documentee"
    pieces = sys.argv[2] if len(sys.argv) > 2 else "TOUT"
    sortie = sys.argv[3] if len(sys.argv) > 3 else tempfile.mkdtemp(prefix="essai_macro_")
    os.makedirs(sortie, exist_ok=True)
    shutil.rmtree(os.path.join(sortie, "Pieces SolidWorks"), ignore_errors=True)
    t0 = time.time()
    app = FS.Application(humeur, os.path.join(sortie, "Construire_pieces.swb"))
    erreur, messages = jouer(adapter(open(MACRO, encoding="ascii").read().replace("\r\n", "\n")), pieces, app)
    erreurs = len(PROBLEMES) + bool(erreur)
    if erreur:
        print("ERREUR DANS LA MACRO :", erreur)
    print("message final :", messages)
    print(f"macro : {time.time() - t0:.0f} s")
    erreurs += bool(app.docs) + (not app.nb) + (not all(app.prefs.values())) + ("MENU TROP LONG" in (messages or "")) + ("impossible" in (messages or ""))
    dossier = os.path.join(sortie, "Pieces SolidWorks")
    rapport = open(os.path.join(dossier, "Rapport.txt"), encoding="latin-1").read() if os.path.exists(os.path.join(dossier, "Rapport.txt")) else "(pas de rapport)"
    print(rapport)
    erreurs += rapport.count("ECART") + rapport.count("non posees") + rapport.count("non mesures") + rapport.count("retirees")
    erreurs += len(re.findall(r"(?m)^        (?!examen,|reglages :)", rapport)) + len(re.findall(r"(?m)^        examen.*erreur \d", rapport))      # aucune alerte
    for k in re.findall(r"(\d+) esquisses totalement contraintes sur (\d+)", rapport):
        erreurs += k[0] != k[1]
    # ce que la macro a vraiment construit, contre les fichiers du dépôt
    recettes = {r().nom: r for r, _n in W.R.PIECES}
    for f in sorted(glob.glob(os.path.join(dossier, "*.SLDPRT"))):
        nom = os.path.splitext(os.path.basename(f))[0]
        s = cq.Shape.importBrep(f)
        ref = cq.importers.importStep(W.fichier_step(nom))
        ref = W.centrer(ref.val() if ref.size() == 1 else cq.Compound.makeCompound(ref.vals()))
        t = W.coucher(s, recettes[nom]())
        e = max(W.ecart_points(t, ref, 250), W.ecart_points(ref, t, 250))
        ok = e < W.TOL_POINTS and os.path.exists(os.path.join(dossier, "STEP", nom + ".STEP"))
        erreurs += not ok
        print(f"{'identique' if ok else 'DIFFÉRENTE'} au fichier imprimé : {nom}, écart entre les surfaces {e:.6f} mm")
    print(f"{sum(FS.Faux.appels.values())} commandes de l'API, {len(FS.Faux.appels)} différentes ; {erreurs} problème(s) ; {time.time() - t0:.0f} s")
    return min(erreurs, 99)


if __name__ == "__main__":
    sys.exit(main())
