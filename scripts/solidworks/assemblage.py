#!/usr/bin/env python3
"""
Écrit la macro SolidWorks « Construire_assemblage.swb » : les pièces achetées, puis l'assemblage complet du tracker, avec ses deux rotations.

Elle se lance après Construire_pieces.swb. Elle est faite de quatre morceaux : le moteur de la première macro (moteur.vba), les pièces achetées (achats.py), le moteur
d'assemblage (moteur_assemblage.vba), et la place de chaque composant, calculée ici.

Les places viennent de assembler(), dans generate_fourche.py : rien n'est recopié à la main. Les composants sont rangés en cinq sous-ensembles qui ne bougent pas entre
eux : la base, la tête qui tourne, le panneau qui s'incline, et les deux vis sans fin. Le script vérifie que c'est vrai : d'une position de la tête à l'autre, aucun
composant ne bouge dans son sous-ensemble.

Utilisation : python scripts/solidworks/assemblage.py [--trepied | --texte]        (une minute)
  --trepied : refait aussi Trepied.step ; --texte : réécrit seulement la macro, avec les places déjà calculées (places.json)
"""
import json
import math
import os
import re
import sys

import cadquery as cq
import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import achats as A
from macro import Ecrivain, n, q, sans_accent
from recettes import F, G, PIECES, TR

DOSSIER = F.RG.SOLIDWORKS
SORTIE, TREPIED = os.path.join(DOSSIER, "Construire_assemblage.swb"), os.path.join(DOSSIER, "Trepied.step")
PLACES = os.path.join(ICI, "places.json")     # ce que calcule calculer() : les places, les couleurs, les masses volumiques, le volume du trépied
VERSION = 2
DEPART = (0.0, 40.0)                          # azimut et élévation de l'assemblage, comme Tete_Rotative_Fourche.step
BUTEES = (-4.4, 94.4)                         # élévation : les deux butées de la tête, contrôlées dans generate_fourche.py
GROUPES = ["Sous_ensemble_Base", "Sous_ensemble_Tete", "Sous_ensemble_Panneau", "Sous_ensemble_Vis_Azimut", "Sous_ensemble_Vis_Elevation"]
COMPLET = "Tracker_Complet"
TOURNE = ("Vis_Sans_Fin", "Molette_Vis", "Tige_Coeur", "Arbre_28BYJ")                       # ce qui tourne avec chaque vis sans fin
RZ = lambda a: cq.Location(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), a)
RX = lambda a: cq.Location(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), a)


def matrice(loc):
    """Une position de CadQuery, en matrice 4 x 4."""
    t = loc.wrapped.Transformation()
    return np.array([[t.Value(i, j) for j in range(1, 5)] for i in range(1, 4)] + [[0, 0, 0, 1]])


PIVOTS = [cq.Location(), cq.Location(), cq.Location(cq.Vector(0, 0, F.ZT)), cq.Location(F.PLAN_AZ), cq.Location(F.PLAN_EL)]     # place de chaque sous-ensemble dans la tête


def places(az, el):
    """La place des cinq sous-ensembles, pour un azimut et une élévation (degrés) : la même formule que Viseur, dans moteur_assemblage.vba."""
    tours = [0, 0, el - 90, 90 + F.ZR * az, 90 - F.ZR * el]
    return [(RZ(az) if k else cq.Location()) * p * RX(a) for k, (p, a) in enumerate(zip(PIVOTS, tours))]


def composants(az, el):
    """[(groupe, pièce, nom de l'exemplaire, matrice dans le groupe)] : tous les composants de la tête."""
    inv = [np.linalg.inv(matrice(p)) for p in places(az, el)]
    cle = {id(v[0]): k for k, v in G.PARTS.items()}
    out = []

    def suivre(a, loc, chemin):
        loc, chemin = loc * a.loc, chemin + "/" + a.name
        if a.obj is not None:
            k = cle[id(a.obj)]
            g = 0 if "/SA_Tete_Fixe/" in chemin else 2 if "/SA_Panneau/" in chemin else (3 if "/SA_Bloc_Azimut/" in chemin else 4) if k in TOURNE else 1
            out.append((g, k, a.name, inv[g] @ matrice(loc)))
        for c in a.children:
            suivre(c, loc, chemin)
    suivre(F.assembler(el, az), cq.Location(), "")
    return out


def controler_groupes(ref):
    """Aucun composant ne bouge dans son sous-ensemble, quelle que soit la position de la tête. Rend le plus grand écart (mm ; une rotation compte comme vue à 100 mm)."""
    pire = 0.0
    for az, el in ((37.0, 11.0), (-151.0, 88.0)):
        for (g, k, nom, m), (g2, k2, nom2, m2) in zip(ref, composants(az, el), strict=True):
            assert (g, k, nom) == (g2, k2, nom2)
            d = np.abs(m - m2)
            d[:3, :3] *= 100
            pire = max(pire, d.max())
    return pire


def repere_solidworks():
    """{pièce : (fichier, matrice du repère de SolidWorks vers celui de generate_fourche.py, recette)}"""
    r = {}
    for recette, _n in PIECES:
        p = recette()
        r[p.nom] = (p.nom, np.linalg.inv(matrice(p.vers)), p)
    for cle, recette in A.ACHATS.items():
        p = recette()
        r[cle] = (p.nom, np.linalg.inv(matrice(p.vers)), p)
    return r


def place(m):
    """Une matrice, en texte pour la macro : x y z, puis les images des trois axes si la pièce est tournée."""
    t = [n(v, 9) for v in m[:3, 3]]
    if np.abs(m[:3, :3] - np.eye(3)).max() > 1e-12:
        t += [n(v, 13) for v in m[:3, :3].T.ravel()]
    return " ".join(t)


def trepied():
    """Le trépied et la visserie de ses rallonges, dans le repère de la tête : (formes, volume)."""
    noms = TR.enregistrer()
    bas = cq.Vector(0, 0, F.Z_COLL - TR.H_COLLERETTE)
    s = [x.moved(cq.Location(bas)) for k in noms for x in G.PARTS[k][0].solids().vals()]
    s += [x.moved(cq.Location(bas) * loc) for k, loc, _nom in TR.visserie() for x in G.PARTS[k][0].solids().vals()]
    return s, sum(x.Volume() for x in s)


def ecrire_en_un_bloc(forme, chemin):
    """STEP d'une seule pièce à plusieurs corps : écrit comme un assemblage, SolidWorks en ferait des dizaines de fichiers."""
    from OCP.Interface import Interface_Static
    from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
    w = STEPControl_Writer()
    Interface_Static.SetIVal_s("write.step.assembly", 0)
    Interface_Static.SetIVal_s("write.surfacecurve.mode", 0)
    w.Transfer(forme.wrapped, STEPControl_AsIs)
    w.Write(chemin)
    t = open(chemin, encoding="latin-1").read()
    assert len(re.findall(r"=\s*PRODUCT\(", t)) == 1 and len(re.findall(r"MANIFOLD_SOLID_BREP\(", t)) == len(forme.Solids())


class EcrivainAchat(Ecrivain):
    """Une pièce achetée : comme une pièce imprimée, avec sa matière, sa masse volumique et sa couleur."""
    def texte(self):
        t, p = super().texte(), self.p
        ligne = f"    Debut numero, {q(p.nom)}, {q(sans_accent(p.titre))}, {self.combien}"
        assert t.count(ligne) == 1
        suite = f"\n    Apparence {q(sans_accent(p.matiere))}, {n(p.densite, 1)}, {q(' '.join(n(c, 3) for c in p.couleur))}"
        return t.replace(ligne, ligne + suite + (f"\n    Souplesse {n(p.mesure[0])}, {n(p.mesure[1])}" if any(p.mesure) else ""))


def densite(cle):
    """Masse volumique (kg/m3) qui donne à la pièce la masse prise dans les calculs."""
    w, mat = G.PARTS[cle][:2]
    v = sum(x.Volume() for x in w.solids().vals())
    return G.MASS_TARGET[cle] / v * 1e9 if cle in G.MASS_TARGET else G.MAT[mat]


def procedure(nom, variable, cas):
    """Un sous-programme qui choisit selon un numéro : {numéro : lignes}."""
    return "\n".join([f"Private Sub {nom}(ByVal {variable} As Long)", f"    Select Case {variable}"] + [x for k, l in cas.items() for x in [f"        Case {k}"] + ["            " + y for y in l]]
                     + ["    End Select", "End Sub", ""])


def choix(nom, liste):
    return "\n".join([f"Private Function {nom}(ByVal i As Long) As String", "    Select Case i"] + [f"        Case {k}: {nom} = {q(x)}" for k, x in enumerate(liste, 1)] + ["    End Select", "End Function", ""])


def donnees(d, comp):
    """Les pièces achetées, les repères et les composants de chaque sous-ensemble."""
    sw, refs = repere_solidworks(), json.load(open(A.REFERENCES, encoding="utf-8"))
    combien = {}
    for _g, k, _nom, _m in comp:
        combien[sw[k][0]] = combien.get(sw[k][0], 0) + 1
    subs, noms, nb, vus = [], [], [0, 0], set()
    for cle, recette in A.ACHATS.items():
        p = recette()
        if p.nom in vus:
            continue
        vus.add(p.nom)
        p.densite = d["densites"][cle]
        e = EcrivainAchat(p, refs[p.nom], len(noms) + 1, combien[p.nom])
        subs.append(e.texte())
        noms.append((p.nom, e.sub))
        nb[0] += len(p.fonctions)
        nb[1] += sum(x.count("|") // 4 for x in e.L if x.strip().startswith("Cotes "))
    L = ["' " + "=" * 91, "'  LES PIECES ACHETEES", "' " + "=" * 91, choix("NomDePiece", [a for a, _b in noms]), procedure("AppelerPiece", "i", {k: [f"{s} i"] for k, (_a, s) in enumerate(noms, 1)})] + subs
    L += ["' " + "=" * 91, "'  LES SOUS-ENSEMBLES : reperes et places, calculees par scripts/solidworks/assemblage.py d'apres le modele Python", "' " + "=" * 91, choix("NomDeGroupe", GROUPES + [COMPLET])]
    axe = lambda nom, d, h1=0.0, h2=0.0: f"AxeDe {q(nom)}, {d}, {n(h1)}, {n(h2)}"
    L.append(procedure("Reperes", "g", {
        1: [axe("Axe azimut", 2)],
        2: [axe("Axe azimut", 2), axe("Axe vis azimut", 0, -F.C, F.ZA), axe("Axe vis elevation", 1, F.ZT - F.C, F.XS), axe("Axe elevation", 0, 0, F.ZT), 'SensButees = PlanIncline("Plan des butees")'],
        3: [axe("Axe elevation", 0)], 4: [axe("Axe vis", 0)], 5: [axe("Axe vis", 0)]}))
    L += ["' Place de chaque sous-ensemble dans la tete, angles a zero : images des axes X, Y et Z, puis origine (mm).", "Private Sub Pivots(ByVal nb As Long)", "    Dim t As Variant, c As Variant, k As Long, j As Long",
          "    t = Split(" + q(";".join(" ".join(n(v) for v in (*m[:3, :3].T.ravel(), *m[:3, 3])) for m in map(matrice, PIVOTS))) + ', ";")', "    For k = 0 To nb - 1", '        c = Split(t(k), " ")', "        For j = 0 To 11",
          "            Pivot(k, j) = Val(c(j))", "        Next", "    Next", "End Sub", ""]
    teinte = {k: "" if k in A.ACHATS else " ".join(n(c, 3) for c in v) for k, v in d["couleurs"].items()}           # une pièce achetée a déjà sa couleur
    cas = {g + 1: [f"Poser {q(sw[k][0] + '.SLDPRT')}, {q(teinte[k])}, {q(place(m @ sw[k][1]))}" for h, k, _nom, m in comp if h == g] for g in range(5)}
    cas[1].append('If Dir(Dossier & "\\Trepied.SLDPRT") <> "" Then Poser "Trepied.SLDPRT", "", "0 0 0"')
    L.append(procedure("Composants", "g", cas))
    return "\n".join(L), len(noms), nb


DECLARATIONS = """
' --- Pieces achetees --------------------------------------------------------------------------
Dim MatierePiece As String, JeuEtape As Double, JeuFinal As Double

' --- Assemblage -------------------------------------------------------------------------------
Dim NomAsm As String              ' l'assemblage en cours
Dim NbComp As Long, CompFichier() As String, CompTeinte() As String, CompPose() As Double, CompObj() As Object
Dim Pivot(4, 11) As Double        ' place de chaque sous-ensemble dans la tete
Dim Voulue(4, 11) As Double       ' place voulue de chaque sous-ensemble dans l'assemblage complet
Dim Lue(11) As Double             ' derniere place lue dans SolidWorks
Dim Azimut As Double, Elevation As Double, Derive As Double
Dim Posee As Object               ' la derniere contrainte creee
Dim SensButees As Long, MemoPlacer As Long, MemoViser As Long, NoteDeplacer As String
Dim MemoIncliner As Long, NoteIncliner As String, AngleVis As Double
Dim PrefsAsm(3) As Boolean, PrefImport As Long
"""
ENTETE = """' ===========================================================================================
'  CONSTRUIRE_ASSEMBLAGE : assemble dans SolidWorks le tracker solaire complet, avec ses deux
'  rotations (azimut et elevation).
'
'  A lancer apres Construire_pieces (reponse : TOUT), et a mettre dans le meme dossier que
'  lui. Pour la lancer : Outils > Macro > Executer, choisir ce fichier.
'
'  Elle dessine les pieces achetees (vis, roulements, moteurs, panneau, boite electronique),
'  importe le trepied (Trepied.step, a cote de ce fichier), pose chaque piece a sa place
'  exacte dans cinq sous-ensembles, puis les relie par des pivots et des engrenages.
'  A la fin, elle fait tourner les deux axes et verifie les positions. Tout est ecrit dans
'  Rapport_Assemblage.txt, dans le dossier "Pieces SolidWorks".
'
'  Ce fichier est ecrit par scripts/solidworks/assemblage.py : ne pas le modifier a la main,
'  sauf les reglages ci-dessous. Il n'y a aucun accent, pour que SolidWorks le lise partout.
'
'  SolidWorks lance le dernier sous-programme sans argument : ce doit etre main, a la fin du
'  fichier. Tous les autres ont donc au moins un argument.
' ===========================================================================================
"""


def macro(d):
    comp = [(g, k, nom, np.array(m).reshape(4, 4)) for g, k, nom, m in d["composants"]]
    moteur = open(os.path.join(ICI, "moteur.vba"), encoding="ascii").read()
    suite = open(os.path.join(ICI, "moteur_assemblage.vba"), encoding="ascii").read()
    lignes, nb_pieces, nb = donnees(d, comp)

    def remplace(a, b, combien=1):
        nonlocal moteur
        assert moteur.count(a) == combien, (a, moteur.count(a))
        moteur = moteur.replace(a, b)
    moteur = ENTETE + moteur[moteur.index("Option Explicit"):moteur.index("'@PIECES@")]
    imprimees = sorted({k for _g, k, _nom, _m in comp if k in F.IMPRIMEES})
    remplace("Const EXPORTER_STEP = True        ' ecrit aussi chaque piece en STEP, pour la comparer ailleurs\n", "Const EXPORTER_STEP = False\nConst REFAIRE_ACHATS = False      ' True : redessine les pieces achetees, meme si leurs fichiers sont deja la\nConst A_REFAIRE = \" Boite_Corps \"      ' redessinee chaque fois : la version 1 l'avait laissee sans cotes\n")
    remplace("Const NB_PIECES = 0               ' ecrit par macro.py\nConst VERSION = 3\n", f"""Const NB_PIECES = {nb_pieces}
Const VERSION = {VERSION}

' --- Mecanisme --------------------------------------------------------------------------------
Const RAPPORT = {F.ZR}                 ' une roue de {F.ZR} dents, une vis a un filet
Const AZ_DEPART = {n(DEPART[0])}, EL_DEPART = {n(DEPART[1])}
Const BUTEE_BASSE = {n(BUTEES[0])}, BUTEE_HAUTE = {n(BUTEES[1])}      ' elevation, en degres
Const DEGRE = 1.74532925199433E-02
Const VOLUME_TREPIED = {n(d['volume_trepied'], 1)}  ' mm3
Const IMPRIMEES = {q(" ".join(imprimees))}
""")
    remplace("Dim Prefs(5) As Boolean\n", "Dim Prefs(5) As Boolean\n" + DECLARATIONS)
    remplace("Rapport.txt", "Rapport_Assemblage.txt", 2)
    remplace('"Matiere", 30, "PETG", 1', '"Matiere", 30, MatierePiece, 1')
    remplace("    If e <= tol Then Exit Sub\n    NbEcarts", "    If e <= tol + JeuEtape Then Exit Sub\n    NbEcarts")
    remplace("    TolFine = 0.01 + 0.000002 * v\n", "    TolFine = 0.01 + 0.000002 * v + JeuEtape\n")
    remplace("    tol = 0.05 + 0.0001 * BV\n", "    tol = 0.05 + (0.0001 + JeuFinal) * BV\n")
    for mot in ("Diametre", "Rayon"):                              # un nom que les cotes de l'esquisse n'ont pas déjà pris
        remplace(f'"{mot}_" & n', f'"{mot}_du_trait_" & n')
    avant, principal = suite.split("'@DONNEES@\n")
    for a, b in ((r"Private Function Menu\(.*?^End Function\n+", ""), (r"' Une fois par lancement : ce que repondent.*?^End Sub\n+", "Private Sub Examiner(ByVal piece As Object)\n    Examen = True\nEnd Sub\n\n")):
        moteur, k = re.subn("(?ms)^" + a, b, moteur)
        assert k == 1, a
    texte = moteur + avant + lignes + principal
    assert texte.isascii() and max(len(x) for x in texte.split("\n")) < 1000, max(len(x) for x in texte.split("\n"))
    procs = re.findall(r"(?m)^(?:Private )?(?:Sub|Function) (\w+)\((.*)\)", texte)
    assert procs[-1] == ("main", "") and all(a for _n, a in procs[:-1]), [x for x, a in procs if not a]
    assert len({x.lower() for x, _a in procs}) == len(procs), sorted(x for x, _a in procs)
    with open(SORTIE, "w", encoding="ascii", newline="\r\n") as f:
        f.write(texte)
    print(f"{SORTIE} : {texte.count(chr(10))} lignes, {len(texte) // 1024} ko ; {nb_pieces} pièces achetées, {nb[0]} fonctions, {nb[1]} cotes ; {len(comp)} composants")
    for g, nom in enumerate(GROUPES):
        print(f"  {nom:28s} {sum(1 for c in comp if c[0] == g):3d} composants")


def calculer(refaire_trepied):
    """Construit la tête et le trépied, et range dans places.json tout ce que la macro doit savoir."""
    F.construire()
    comp = composants(*DEPART)
    ecart = controler_groupes(comp)
    assert ecart < 1e-6, ecart
    print(f"d'une position de la tête à l'autre, les composants bougent dans leur sous-ensemble de {ecart:.9f} mm au plus")
    cles = sorted({k for _g, k, _nom, _m in comp})
    d = dict(couleurs={k: [round(c, 3) for c in G.PARTS[k][2].toTuple()[:3]] for k in cles}, densites={k: round(densite(k), 1) for k in A.ACHATS})
    s, d["volume_trepied"] = trepied()
    d["composants"] = [(g, k, nom, [round(float(v), 13) for v in m.ravel()]) for g, k, nom, m in comp]
    with open(PLACES, "w", encoding="utf-8") as f:
        f.write("{" + ", ".join(f'"{k}": {json.dumps(d[k])}' for k in ("volume_trepied", "couleurs", "densites")) + ',\n"composants": [\n' + ",\n".join(json.dumps(c) for c in d["composants"]) + "\n]}\n")
    if refaire_trepied or not os.path.exists(TREPIED):
        ecrire_en_un_bloc(cq.Compound.makeCompound(s), TREPIED)
        print(f"{TREPIED} : {len(s)} solides, {os.path.getsize(TREPIED) / 1e6:.1f} Mo, volume {d['volume_trepied']:.1f} mm3")


def main():
    if "--texte" not in sys.argv:
        calculer("--trepied" in sys.argv)
    macro(json.load(open(PLACES, encoding="utf-8")))


if __name__ == "__main__":
    main()
