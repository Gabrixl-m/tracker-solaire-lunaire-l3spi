#!/usr/bin/env python3
"""
Relit les vrais fichiers SolidWorks, sans SolidWorks, et les compare à la CAO Python.

  - Tracker_Complet.SLDASM : la place de chaque composant, et les contraintes des deux rotations ;
  - les pièces achetées : chaque coin et chaque cercle du modèle Python doit se trouver dans la forme que SolidWorks a enregistrée.
Les 25 pièces imprimées, elles, sont comparées par comparer.py. Aucun des deux ne se sert des mesures de la macro.

Un fichier SolidWorks est fait de blocs compressés. L'arbre des composants y est écrit en XML, avec leurs places ; la forme des pièces, au format Parasolid (le moteur 3D de SolidWorks).

Utilisation : python scripts/solidworks/relire.py ["dossier Pieces SolidWorks"]        (une demi-minute)
"""
import os
import struct
import sys
import time
import xml.etree.ElementTree as ET
import zlib

import cadquery as cq
import numpy as np
from OCP.BRep import BRep_Tool
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_VERTEX
from OCP.TopExp import TopExp
from OCP.TopTools import TopTools_IndexedDataMapOfShapeListOfShape
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assemblage as AS

TOL = 1e-5                                    # mm
PENCHES = {"Boite_Corps": 0.06}               # mm : la boîte du commerce a des parois penchées de 1,3° ; ses trous sont horizontaux dans SolidWorks, perpendiculaires à la paroi en Python
CONTRAINTES = [f"Pivot {a} {b}" for a in ("azimut", "elevation", "vis azimut", "vis elevation") for b in ("axe", "plan")] + ["Engrenage azimut", "Engrenage elevation", "Butees elevation"]
XML = "{http://www.solidworks.com/sw2003/schema}"


# ---------------------------------------------------------------------------
# LIRE

def blocs(chemin):
    """{nom : contenu} d'un fichier SolidWorks. Chaque bloc : une marque, sa taille, son nom (les deux moitiés de chaque octet échangées), puis le contenu compressé."""
    b, marque, out = open(chemin, "rb").read(), b"\x14\x00\x06\x00\x08\x00", {}
    i = b.find(marque)
    while i >= 0:
        if i + 26 <= len(b):
            serre, entier, lettres = struct.unpack_from("<III", b, i + 14)
            debut = i + 26 + lettres
            if 0 < lettres < 400 and debut + serre <= len(b):
                try:
                    x = zlib.decompressobj(-15).decompress(b[debut:debut + serre])
                except zlib.error:
                    x = b""
                if len(x) == entier:
                    out[bytes((c << 4 | c >> 4) & 255 for c in b[i + 26:debut]).decode("latin-1")] = x
        i = b.find(marque, i + 6)
    return out


def parasolid(chemin):
    """La forme enregistrée dans une pièce : des morceaux compressés, mis bout à bout."""
    x, out, i = blocs(chemin)["Contents/Config-0-Partition"], b"", 0
    while (i := x.find(b"\x78\x01", i)) >= 0:
        o = zlib.decompressobj()
        try:
            out += o.decompress(x[i:])
            i = len(x) - len(o.unused_data) if o.eof else i + 2
        except zlib.error:
            i += 2
    return out


def suites(y, n):
    """Toutes les suites de n nombres (réels grands-boutistes) du fichier, à toutes les positions."""
    for k in range(8):
        t = np.frombuffer(y, ">f8", (len(y) - k) // 8, k)
        w = np.lib.stride_tricks.sliding_window_view(t, n)
        with np.errstate(all="ignore"):
            yield w[np.isfinite(w).all(1) & (np.abs(w) <= 1 + 1e-9).all(1)].astype(float)           # en mètres : rien ici ne dépasse 1 m


def ronds(y):
    """(centre, rayon) de chaque cercle ou ellipse : centre, axe, axe x (deux vecteurs unitaires perpendiculaires), puis rayon."""
    w = np.concatenate(list(suites(y, 10)))
    a, b = w[:, 3:6], w[:, 6:9]
    bon = (np.abs((a * a).sum(1) - 1) < 1e-9) & (np.abs((b * b).sum(1) - 1) < 1e-9) & (np.abs((a * b).sum(1)) < 1e-9) & (w[:, 9] > 1e-6)
    return np.column_stack([w[bon, :3], w[bon, 9]])


# ---------------------------------------------------------------------------
# COMPARER

def assemblage(dossier):
    """(nombre de composants retrouvés, attendus, en trop, plus grand écart de place en mm, contraintes absentes)."""
    b = blocs(os.path.join(dossier, AS.COMPLET + ".SLDASM"))
    modeles = {m.get("id"): m for m in ET.fromstring(b["swXmlContents/COMPINSTANCETREE"]).iter(XML + "swModel")}
    enfants = lambda m: [e for e in m if e.tag == XML + "swReference" and e.get("swSuppressed") == "NO" and e.get("swHidden") == "NO"]
    lire = lambda e: np.array([float(v) for v in e.get("swTransform").split()]).reshape(4, 4).T      # en mètres, l'image de chaque axe sur une ligne
    en_metres = lambda m: np.block([[m[:3, :3], m[:3, 3:] / 1000], [np.zeros((1, 3)), np.ones((1, 1))]])
    tete = next(m for m in modeles.values() if {e.get("swName") for e in enfants(m)} >= set(AS.GROUPES))
    groupes = {e.get("swName"): (lire(e), enfants(modeles[e.get("swModelRef")])) for e in enfants(tete)}
    reels = [(g, f.get("swName"), groupes[g][0] @ lire(f)) for g in AS.GROUPES for f in groupes[g][1]]
    sw, voulu = AS.repere_solidworks(), [en_metres(AS.matrice(p)) for p in AS.places(*AS.DEPART)]
    repere = groupes[AS.GROUPES[0]][0] @ np.linalg.inv(voulu[0])                                     # SolidWorks met l'axe vertical en Y
    attendus = [(g, sw[k][0], m @ sw[k][1]) for g, k, _nom, m in AS.composants(*AS.DEPART)] + [(0, "Trepied", np.eye(4))]
    pris, pire = set(), 0.0
    for g, nom, m in attendus:
        ecarts = []
        for j, (h, autre, r) in enumerate(reels):
            if j not in pris and h == AS.GROUPES[g] and autre == nom:
                d = np.abs(r - repere @ voulu[g] @ en_metres(m))
                ecarts.append((max(d[:3, 3].max() * 1000, d[:3, :3].max() * 100), j))                # une rotation compte comme vue à 100 mm
        if ecarts:
            d, j = min(ecarts)
            pris.add(j)
            pire = max(pire, d)
    noms = b["Contents/Config-0-MatesList"]
    return len(pris), len(attendus), len(reels) - len(pris), pire, [c for c in CONTRAINTES if c.encode("utf-16-le") not in noms]


def piece(dossier, cle, p):
    """(coins retrouvés, coins, cercles retrouvés, cercles, plus grand écart en mm, nombre de bords de trous penchés)."""
    forme = AS.G.PARTS[cle][0]
    forme = forme if isinstance(forme, cq.Shape) else forme.val() if forme.size() == 1 else cq.Compound.makeCompound(forme.vals())
    m = np.array(AS.matrice(p.vers))
    point = lambda w: (m @ [w.x, w.y, w.z, 1.0])[:3] / 1000
    carte = {}
    for a, b in ((TopAbs_VERTEX, TopAbs_EDGE), (TopAbs_EDGE, TopAbs_FACE)):
        carte[a] = TopTools_IndexedDataMapOfShapeListOfShape()
        TopExp.MapShapesAndAncestors_s(forme.wrapped, a, b, carte[a])
    # OpenCascade fend chaque surface ronde par une couture : les sommets qu'elle crée ne sont pas de vrais coins, SolidWorks n'en a pas
    couture = lambda e: any(BRep_Tool.IsClosed_s(cq.Edge(e).wrapped, cq.Face(f).wrapped) for f in carte[TopAbs_EDGE].FindFromKey(e))
    coins = np.array([point(v.Center()) for v in forme.Vertices() if not any(couture(e) for e in carte[TopAbs_VERTEX].FindFromKey(v.wrapped))]).reshape(-1, 3)
    cercles = np.array([[*point(e.arcCenter()), e.radius() / 1000] for e in forme.Edges() if e.IsClosed() and e.geomType() == "CIRCLE"]).reshape(-1, 4)
    y = parasolid(os.path.join(dossier, p.nom + ".SLDPRT"))
    vus, limite = ronds(y), PENCHES.get(p.nom, TOL)
    dc = cKDTree(np.concatenate(list(suites(y, 3)))).query(coins)[0] * 1000 if len(coins) else np.zeros(0)
    dr = cKDTree(vus).query(cercles)[0] * 1000 if len(cercles) and len(vus) else np.full(len(cercles), 1e9)
    return int((dc < TOL).sum()), len(dc), int((dr < limite).sum()), len(dr), max([0.0, *dc, *dr]), int(((dr > TOL) & (dr < limite)).sum())


def main():
    dossier, t0 = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AS.DOSSIER, "Pieces SolidWorks"), time.time()
    if not os.path.exists(os.path.join(dossier, AS.COMPLET + ".SLDASM")):
        print(__doc__)
        return 2
    AS.F.construire()
    pris, attendus, trop, pire, absentes = assemblage(dossier)
    tout = pris == attendus and not trop and pire < TOL and not absentes
    print(f"{'identique' if tout else 'DIFFÉRENT':10s} {AS.COMPLET} : {pris} composants sur {attendus}, {trop} en trop, écart de place maxi {pire:.6f} mm ; "
          + (f"contraintes absentes : {', '.join(absentes)}" if absentes else f"{len(CONTRAINTES)} contraintes sur {len(CONTRAINTES)}"))
    faites = {}
    for cle, recette in AS.A.ACHATS.items():
        p = recette()
        if p.nom in faites:
            continue
        a, na, r, nr, pire, penches = piece(dossier, cle, p)
        faites[p.nom] = ok = a == na and r == nr and na + nr > 0
        print(f"{'identique' if ok else 'DIFFÉRENT':10s} {p.nom:22s} {a} coins sur {na}, {r} cercles sur {nr}, écart maxi {pire:.6f} mm"
              + (f" ; {penches} bords de trous dans une paroi penchée" if penches else ""))
    print(f"=== {sum(faites.values())} pièce(s) achetée(s) identique(s) sur {len(faites)}, {time.time() - t0:.0f} s ===")
    return 0 if tout and all(faites.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
