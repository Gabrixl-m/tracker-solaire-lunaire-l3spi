#!/usr/bin/env python3
"""
Écrit la macro SolidWorks « Construire_pieces.swb » : le moteur (moteur.vba), puis un sous-programme par pièce, tiré de recettes.py.

Chaque sous-programme se lit comme l'arbre de création de la pièce : une esquisse, son contour, ses relations, ses cotes, puis la fonction. Les valeurs « Attendu »
et « Bilan » sont celles de la pièce d'origine, calculées par verifier.py (à lancer d'abord) : la macro s'y compare après chaque fonction.

Le fichier est en ASCII, avec des fins de ligne Windows. Le tableau des pièces du mode d'emploi (README.md, à côté de la macro) est refait en même temps.

Utilisation : python scripts/solidworks/macro.py
"""
import json
import math
import os
import re
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import recettes as R
from esquisses import Contour, PLANS, coter, echange, polygone

SORTIE = os.path.join(R.F.RG.SOLIDWORKS, "Construire_pieces.swb")
LONG = 880                                    # longueur d'une chaîne par ligne (VBA : 1023 caractères au plus)


def n(x, d=9):
    t = f"{x:.{d}f}"
    t = t.rstrip("0").rstrip(".") if "." in t else t
    return "0" if t in ("-0", "") else t


def q(s):
    assert s.isascii(), s
    return '"' + s.replace('"', '""') + '"'


def chemin(contours):
    """Le contour en texte : M, L, A, C (voir Contour dans moteur.vba). L'ordre des traits est celui de coter()."""
    out = []
    for c in contours:
        ici = None
        for t in c.traits:
            if t[0] == "C":
                out.append(f"C {n(t[1][0])} {n(t[1][1])} {n(t[2])}")
                continue
            if ici is None or math.dist(ici, t[1]) > 1e-9:
                out.append(f"M {n(t[1][0])} {n(t[1][1])}")
            if t[0] == "L":
                out.append(f"L {n(t[2][0])} {n(t[2][1])}")
            else:
                out.append(f"A {n(t[3][0])} {n(t[3][1])} {n(t[2][0])} {n(t[2][1])} {t[4]}")
            ici = t[2]
    return out


def morceaux(mots, sep):
    """Regroupe des mots en chaînes de LONG caractères au plus."""
    out, ligne = [], ""
    for m in mots:
        if ligne and len(ligne) + len(m) + len(sep) > LONG:
            out.append(ligne)
            ligne = ""
        ligne += (sep if ligne else "") + m
    return out + ([ligne] if ligne else [])


class Ecrivain:
    def __init__(self, p, ref, numero, combien):
        self.p, self.ref, self.combien = p, ref, combien
        self.L, self.eq, self.vars = [], [], {}
        self.sub = f"P{numero:02d}_{p.nom}"

    def dit(self, s=""):
        self.L.append("    " + s if s else "")

    def appel(self, mot, mots, sep):
        """Un appel par chaîne ; un contour trop long est d'abord rassemblé dans une variable."""
        m = morceaux(mots, sep)
        if len(m) == 1 or mot != "Contour":
            for x in m:
                self.dit(f"{mot} {q(x)}")
            return
        self.dit(f"c = {q(m[0])}")
        for x in m[1:]:
            self.dit(f"c = c & {q(sep + x)}")
        self.dit(f"{mot} c")

    def variable(self, x):
        nom = getattr(x, "nom", None)
        if nom:
            assert abs(self.vars.get(nom, float(x)) - float(x)) < 1e-12, (self.p.nom, nom)
            self.vars[nom] = float(x)

    def dessin(self, nom, contours, lettres, tour=None):
        """Contour, relations et cotes de l'esquisse ouverte."""
        self.appel("Contour", chemin(contours), " ")
        if tour:
            self.dit(f"AxeDeRevolution {q(tour)}")
        for c in contours:
            for k in c.cotes:
                self.variable(k[3])
        rel, cotes, libre = coter(contours, lettres)
        assert libre == 0, (self.p.nom, nom)
        self.appel("Relations", [f"{g}:{','.join(r)}" for g, r in rel], " ")
        self.appel("Cotes", [f"{m}|{g}|{a}|{b}|{n(v)}" for m, g, a, b, v, _e in cotes], ";")
        for m, _g, _a, _b, _v, e in cotes:
            if e:
                self.eq.append((f"{m}@Esq {nom}", e.replace("{", "").replace("}", f"@Esq {nom}")))

    def attendu(self, i):
        _nom, v, x, y, z, _a = self.ref["etapes"][i]
        self.dit(f"Attendu {n(v, 6)}, {n(x, 8)}, {n(y, 8)}, {n(z, 8)}")

    def points(self, pts):
        self.appel("Points", [" ".join(n(c, 6) for c in x) for x in pts], ", ")

    def fonction(self, i, f):
        self.dit()
        if f.genre == "extrusion":
            self.dit(f"Esquisse {q(f.nom)}, {q(f.axe)}")
            self.dessin(f.nom, f.contours, ["XYZ"[k] for k in PLANS[f.axe]])
            self.attendu(i)
            if f.evase:
                self.dit(f"Evaser {'False' if f.signe > 0 else 'True'}, {n(f.a)}, {n(f.b)}, {n(f.evase)}")
            else:
                self.dit(f"{'Ajouter' if f.signe > 0 else 'Enlever'} {n(f.a)}, {n(f.b)}")
            if f.ep is not None:
                assert abs(float(f.ep) - (f.b - f.a)) < 1e-9, (self.p.nom, f.nom)
                self.variable(f.ep)
                self.eq.append((f"Longueur@{f.nom}", f'"{f.ep.nom}"'))
        elif f.genre == "revolution":
            x = f.axe == "X"                                      # axe X : esquisse dans le plan (x, y), y = rayon ; axe Z : dans le plan (x, z), x = rayon
            self.dit(f"Esquisse {q(f.nom)}, {q('Z' if x else 'Y')}")
            profils = [prof if isinstance(prof, Contour) else polygone(prof) for prof in f.profils]
            self.dessin(f.nom, profils if x else [echange(c) for c in profils], ["X", "R"] if x else ["R", "Z"], "u" if x else "v")
            self.attendu(i)
            self.dit(f"Tourner {'False' if f.signe > 0 else 'True'}")
        elif f.genre == "filet":
            self.dit(f"EsquisseDecalee {q('Depart ' + f.nom)}, \"X\", {n(f.depart)}")
            self.dessin("Depart " + f.nom, [R.cercle(0, 0, 2 * f.r)], ["Y", "Z"])
            self.dit(f"DepartHelice {n(f.hauteur)}, {n(f.pas)}")
            self.dit(f"Esquisse {q(f.nom)}, \"Y\"")
            self.dessin(f.nom, [polygone([(x, -r) for x, r in f.profil])], ["X", "R"])
            self.attendu(i)
            self.points(self.sur_le_filet(f))
            self.dit(f"Balayer {'False' if f.signe > 0 else 'True'}")
        elif f.genre == "lisse":
            for k, (h, pts) in enumerate(f.sections, 1):
                self.dit(f"EsquisseDecalee {q(f'{f.nom} section {k}')}, {q(f.axe)}, {n(h)}")
                self.appel("Contour", chemin([polygone(pts)]), " ")
                self.dit(f"Section {k}")
            self.attendu(i)
            self.dit(f"Lisser {q(f.nom)}")
        else:
            self.attendu(i)
            self.dit(f"Repeter {q(f.nom)}, {q(f.axe)}, {f.n}, {n(f.angle, 12)}, {q('|'.join(f.noms))}")

    @staticmethod
    def sur_le_filet(f):
        """Neuf points du filet à droite : sur la crête et au milieu des deux flancs, dans trois directions."""
        (x0, _r0), (x1, r1), (x2, r2), (x3, r3) = f.profil
        ame = f.r
        m = (ame + r1) / 2                                        # mi-hauteur de ce qui dépasse de l'âme
        flanc = lambda a, ra, b, rb: a + (b - a) * (m - ra) / (rb - ra)
        k, out = int(f.hauteur / f.pas / 2), []
        for t in (90, 200, 310):
            s = f.pas * (t / 360 + k)
            for x, r in (((x1 + x2) / 2, r1), (flanc(x0, _r0, x1, r1), m), (flanc(x3, r3, x2, r2), m)):
                out.append((x + s, r * math.sin(math.radians(t)), -r * math.cos(math.radians(t))))
        return out

    def texte(self):
        for i, f in enumerate(self.p.fonctions):
            assert self.ref["etapes"][i][0] == f.nom, "références périmées : relancer verifier.py"
            self.fonction(i, f)
        _nom, v, x, y, z, a = self.ref["etapes"][-1]
        self.dit()
        self.dit(f"Bilan {n(v, 6)}, {n(x, 8)}, {n(y, 8)}, {n(z, 8)}, {n(a, 6)}")
        self.points(self.ref["points"])
        for nom, val in self.vars.items():
            self.dit(f"Variable {q(nom)}, {n(val)}")
        for c, e in self.eq:
            self.dit(f"Lier {q(c)}, {q(e)}")
        self.dit(f"Fin {len(self.p.fonctions)}")
        tete = ["' " + "-" * 91, f"' {sans_accent(self.p.titre)}", "' " + "-" * 91, f"Private Sub {self.sub}(ByVal numero As Long)"]
        if any(x.strip().startswith("c = ") for x in self.L):
            tete.append("    Dim c As String")
        return "\n".join(tete + [f"    Debut numero, {q(self.p.nom)}, {q(sans_accent(self.p.titre))}, {self.combien}"] + self.L + ["End Sub", ""])


def sans_accent(s):
    import unicodedata
    return unicodedata.normalize("NFD", s.replace("œ", "oe")).encode("ascii", "ignore").decode()


def tableau(pieces):
    """Les pièces, pour le mode d'emploi : numéro à taper, quantité, contenu, variables globales."""
    L = ["| N° | Pièce | À imprimer | Fonctions | Cotes | Variables globales (mm) |", "|---|---|---|---|---|---|"]
    for k, (e, cotes) in enumerate(pieces, 1):
        v = " · ".join(f"`{nom}` {f'{val:g}'.replace('.', ',')}" for nom, val in e.vars.items()) or "aucune"
        L.append(f"| {k} | **`{e.p.nom}`**<br>{e.p.titre} | {e.combien} | {len(e.p.fonctions)} | {cotes} | {v} |")
    return "\n".join(L)


def main():
    refs = json.load(open(os.path.join(ICI, "references.json"), encoding="utf-8"))
    pieces, subs, nb = [], [], [0, 0, 0]
    for k, (recette, combien) in enumerate(R.PIECES, 1):
        p = recette()
        e = Ecrivain(p, refs[p.nom], k, combien)
        subs.append(e.texte())
        pieces.append((e, sum(x.count("|") // 4 for x in e.L if x.strip().startswith("Cotes "))))
        nb[0] += len(p.fonctions)
        nb[1] += pieces[-1][1]
        nb[2] += len(e.eq) + len(e.vars)
    moteur = open(os.path.join(ICI, "moteur.vba"), encoding="ascii").read()
    assert moteur.count("Const NB_PIECES = 0 ") == 1
    moteur = moteur.replace("Const NB_PIECES = 0               ' ecrit par macro.py", f"Const NB_PIECES = {len(pieces)}")
    index = ["' " + "=" * 91, "'  LES PIECES", "' " + "=" * 91, "Private Function NomDePiece(ByVal i As Long) As String", "    Select Case i"]
    index += [f"        Case {k}: NomDePiece = {q(e.p.nom)}" for k, (e, _c) in enumerate(pieces, 1)] + ["    End Select", "End Function", ""]
    index += ["Private Sub AppelerPiece(ByVal i As Long)", "    Select Case i"] + [f"        Case {k}: {e.sub} i" for k, (e, _c) in enumerate(pieces, 1)] + ["    End Select", "End Sub", ""]
    avant, principal = moteur.split("'@PIECES@\n")
    texte = avant + "\n".join(index) + "\n" + "\n".join(subs) + "\n" + principal
    assert texte.isascii() and max(len(x) for x in texte.split("\n")) < 1000
    procs = re.findall(r"(?m)^(?:Private )?(?:Sub|Function) (\w+)\((.*)\)", texte)                # SolidWorks lance le dernier sous-programme sans argument
    assert procs[-1] == ("main", "") and all(a for _n, a in procs[:-1]), [n for n, a in procs if not a]
    os.makedirs(os.path.dirname(SORTIE), exist_ok=True)
    with open(SORTIE, "w", encoding="ascii", newline="\r\n") as f:
        f.write(texte)
    lisez = os.path.join(R.F.RG.SOLIDWORKS, "README.md")
    if os.path.exists(lisez):
        avant, reste = open(lisez, encoding="utf-8").read().split("<!-- pieces -->")
        with open(lisez, "w", encoding="utf-8") as f:
            f.write(avant + "<!-- pieces -->\n" + tableau(pieces) + "\n<!-- fin -->" + reste.split("<!-- fin -->")[1])
    print(f"{SORTIE} : {texte.count(chr(10))} lignes, {len(texte) // 1024} ko ; {len(pieces)} pièces, {nb[0]} fonctions, {nb[1]} cotes, {nb[2]} équations")


if __name__ == "__main__":
    main()
