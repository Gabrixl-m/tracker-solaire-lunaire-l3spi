#!/usr/bin/env python3
"""
Écrit la macro SolidWorks « Etude_Moyeu.swb » : l'étude statique « poids et vent » du moyeu, dans SolidWorks Simulation (note de calcul, § 6.2).

La macro ouvre une copie de Moyeu.SLDPRT, pose les appuis, le poids et le vent, maille, calcule, et compare ce que trouve SolidWorks à un calcul fait ici avec
CalculiX. Ce calcul de référence est la même étude que dans scripts/dossier_l3/poids_et_vent.py (mêmes charges, même matière), avec deux différences pour que les
deux logiciels fassent exactement la même chose :
  - le tube est tenu par deux vraies bandes, aux bords nets, comme la ligne de séparation de SolidWorks ;
  - le poids et le vent sont posés comme une « charge distante à couplage distribué » : même somme, mêmes moments, tous les nœuds du dessus libres de bouger.
Il est refait avec une liaison rigide (le dessus reste plat), l'autre réglage de SolidWorks : la macro reconnaît ainsi laquelle des deux il a faite.

Utilisation : python scripts/solidworks/etude_moyeu.py [--texte]        (deux à trois minutes ; gmsh et CalculiX)
  --texte : réécrit seulement la macro, avec le calcul déjà fait (reference_moyeu.json)
"""
import json
import math
import os
import subprocess
import sys
import tempfile

import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ICI, os.path.join(os.path.dirname(ICI), "dossier_l3"), os.path.dirname(ICI)]
from rangement import SOLIDWORKS

SORTIE, REFERENCE = os.path.join(SOLIDWORKS, "Etude_Moyeu.swb"), os.path.join(ICI, "reference_moyeu.json")
VERSION = 1
VENTS = (5, 20)                               # m/s : cahier des charges, et tempête
MAILLE = 3.0                                  # mm
MODULE, POISSON, MASSE_VOLUMIQUE = 1900.0, 0.38, 1270.0      # MPa, -, kg/m3 : PETG imprimé, comme verification_casse.py
LIMITE, LIMITE_COUCHES = 45.0, 16.0           # MPa : dans les couches, et en travers
BANDES = (33.0, 58.0)                         # mm : où finit l'appui du 6806 du bas, et où commence celui du haut (7 mm chacun)


def charges():
    """Le poids de tout ce que le moyeu porte, le vent, et les cotes utiles (N, mm), tirés de la CAO."""
    import poids_et_vent as P
    F, G = P.F, P.G
    F.construire()
    m = P.peser()
    tourne = [m[k] for k in ("bascule", "bloc azimut", "bloc élévation", "boîte", "structure")]
    masse = sum(t[0] for t in tourne) - F.MASSE_IMPRIMEE["Moyeu"] / 1000
    x, y = (sum(t[0] * t[i] for t in tourne) / masse for i in (1, 2))
    return dict(poids=masse * P.g, x=x, y=y, dessus=F.ZP[0], vents={str(v): sum(P.vent(v)) for v in VENTS}, hauteur_vent=F.ZT, rayon=(30 + G.AJ["moyeu"]) / 2, bas=F.Z_BAS - F.JEU_6806)


def moyeu():
    import generate_fourche as F
    import generate_tracker as G
    if "Moyeu" not in G.PARTS:
        F.construire()
    return G.PARTS["Moyeu"][0].val()


def couper(forme, rayon, z):
    """La ligne de séparation : coupe la face du tube à la hauteur z, sans rien changer à la forme."""
    import cadquery as cq
    from OCP.BRepFeat import BRepFeat_SplitShape
    face = next(f for f in forme.Faces() if f.geomType() == "CYLINDER" and abs(f.Center().z - z) < 40 and f.BoundingBox().zmin < z - 0.01 and f.BoundingBox().zmax > z + 0.01
                and abs(f.BoundingBox().xmax - rayon) < 0.01)
    s = BRepFeat_SplitShape(forme.wrapped)
    s.Add(cq.Wire.makeCircle(rayon, cq.Vector(0, 0, z), cq.Vector(0, 0, 1)).wrapped, face.wrapped)
    s.Build()
    return cq.Shape.cast(s.Shape())


class Elements:
    """Le moyeu en éléments finis (gmsh, CalculiX) : sa réponse à six charges unitaires sur le dessus, ramenées en son milieu. Le reste s'en déduit par addition.
    reponses : {False : couplage distribué, True : liaison rigide} -> (déplacements, contraintes)."""

    def __init__(self, forme, c, maille):
        import gmsh
        self.c, self.maille = c, maille
        for z in BANDES:
            forme = couper(forme, c["rayon"], z)
        fic = os.path.join(tempfile.mkdtemp(prefix="moyeu_"), "moyeu")
        forme.exportBrep(fic + ".brep")
        gmsh.initialize()
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.occ.importShapes(fic + ".brep")
        gmsh.model.occ.synchronize()
        for k, v in {"MeshSizeMax": maille, "MeshSizeMin": maille / 3, "MeshSizeFromCurvature": 12, "ElementOrder": 2, "SecondOrderLinear": 1, "Optimize": 1, "OptimizeNetgen": 1}.items():
            gmsh.option.setNumber("Mesh." + k, v)
        gmsh.model.mesh.generate(3)
        n, xyz, _ = gmsh.model.mesh.getNodes()
        self.X = np.zeros((int(n.max()) + 1, 3))
        self.X[n.astype(int)] = xyz.reshape(-1, 3)
        genre, _t, q = gmsh.model.mesh.getElements(3)
        assert list(genre) == [11], "tétraèdres à 10 nœuds attendus"
        self.q = q[0].reshape(-1, 10).astype(int)[:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]
        peau = [x.reshape(-1, 6).astype(int) for g, _t, x in zip(*gmsh.model.mesh.getElements(2)) for x in [x] if g == 9]
        gmsh.finalize()
        x, y, z = self.X.T
        tube = np.abs(np.hypot(x, y) - c["rayon"]) < 0.01
        util = np.zeros(len(self.X), bool)
        util[self.q.ravel()] = True
        self.tenus = util & tube & ((z < BANDES[0] + 0.001) | ((z > BANDES[1] - 0.001) & (z < 65.001)))
        self.dessus = util & (np.abs(z - c["dessus"]) < 0.001)
        self.surface = np.zeros(len(self.X), bool)
        self.surface[np.concatenate(peau).ravel()] = True
        self.noeuds = np.flatnonzero(util)
        calculs = {k: self._lancer(fic + ("_rigide" if k else ""), k) for k in (False, True)}
        self.reponses = {k: self._lire(*c) for k, c in calculs.items()}

    def _lancer(self, fic, rigide):
        """Six calculs : un effort de 1 N, puis un moment de 1 N.mm, sur chaque axe. Couplage distribué : chaque nœud du dessus en prend sa part, f = F/n + (J⁻¹ M) x r."""
        d = np.flatnonzero(self.dessus)
        self.centre = self.X[d].mean(0)
        r = self.X[d] - self.centre
        J = (np.einsum("ij,ij->", r, r) * np.eye(3) - r.T @ r)
        parts = [np.tile(e / len(d), (len(d), 1)) for e in np.eye(3)] + [np.cross(np.linalg.solve(J, e), r) for e in np.eye(3)]
        pilotes = len(self.X) + 1, len(self.X) + 2                 # liaison rigide : un nœud pour les efforts, un pour les moments
        with open(fic + ".inp", "w") as h:
            h.write("*NODE,NSET=NALL\n" + "".join(f"{i},{self.X[i, 0]:.6f},{self.X[i, 1]:.6f},{self.X[i, 2]:.6f}\n" for i in self.noeuds))
            if rigide:
                h.write("*NODE\n" + "".join(f"{i}," + ",".join(f"{v:.6f}" for v in self.centre) + "\n" for i in pilotes) + "*NSET,NSET=HAUT\n" + "".join(f"{i},\n" for i in d)
                        + "*RIGID BODY,NSET=HAUT,REF NODE={},ROT NODE={}\n".format(*pilotes))
            h.write("*ELEMENT,TYPE=C3D10,ELSET=E\n" + "".join(f"{k + 1}," + ",".join(map(str, l)) + "\n" for k, l in enumerate(self.q)))
            h.write(f"*MATERIAL,NAME=M\n*ELASTIC\n{MODULE},{POISSON}\n*SOLID SECTION,ELSET=E,MATERIAL=M\n*BOUNDARY\n" + "".join(f"{i},1,3\n" for i in np.flatnonzero(self.tenus)))
            for n, p in enumerate(parts):
                efforts = f"{pilotes[n // 3]},{n % 3 + 1},1.0\n" if rigide else "".join(f"{i},{k + 1},{f[k]:.9e}\n" for i, f in zip(d, p) for k in range(3))
                h.write("*STEP\n*STATIC\n*CLOAD,OP=NEW\n" + efforts + "*NODE FILE\nU\n*EL FILE\nS\n*END STEP\n")
        return fic, subprocess.Popen(["ccx", "-i", fic], cwd=os.path.dirname(fic), stdout=open(fic + ".log", "w"), stderr=subprocess.STDOUT, env=dict(os.environ, OMP_NUM_THREADS="2"))

    def _lire(self, fic, calcul):
        calcul.wait()
        assert "*ERROR" not in open(fic + ".log").read(), open(fic + ".log").read()[-1500:]
        blocs, cours, taille = [], None, len(self.X)
        for l in open(fic + ".frd"):
            if l.startswith(" -1") and cours is not None:
                if int(l[3:13]) < taille:
                    cours[int(l[3:13])] = [float(l[13 + 12 * i:25 + 12 * i]) for i in range((len(l.rstrip("\n")) - 13) // 12)][:cours.shape[1]]
            elif l.startswith(" -4"):
                nom = l.split()[1]
                cours = np.zeros((taille, 3 if nom == "DISP" else 6)) if nom in ("DISP", "STRESS") else None
                blocs += [(nom, cours)] if cours is not None else []
            elif l.startswith(" -3"):
                cours = None
        U, S = (np.array([b for n, b in blocs if n == k]) for k in ("DISP", "STRESS"))
        assert len(U) == len(S) == 6
        return U, S

    def repondre(self, efforts, rigide=False):
        """efforts : [(point d'application, force)], en mm et en N. Rend (déplacements en mm, contraintes en MPa : xx, yy, zz, xy, yz, zx) de chaque nœud."""
        t = np.zeros(6)
        for p, f in efforts:
            t += np.concatenate([f, np.cross(np.array(p) - self.centre, f)])
        return tuple(np.tensordot(t, x, 1) for x in self.reponses[rigide])


def von_mises(s):
    return np.sqrt(0.5 * ((s[:, 0] - s[:, 1]) ** 2 + (s[:, 1] - s[:, 2]) ** 2 + (s[:, 2] - s[:, 0]) ** 2) + 3 * (s[:, 3:6] ** 2).sum(1))


def sommet(v):
    """Maximum, en écartant le millième le plus haut (pointes du maillage) : la même règle que la macro et que verification_casse.py."""
    v = np.sort(v)[::-1]
    return float(v[max(3, len(v) // 1000)])


def resume(e, c, v, rigide=False):
    """Ce que la macro lira dans SolidWorks, pour un vent de v m/s."""
    U, S = e.repondre([((c["x"], c["y"], c["dessus"]), (0, 0, -c["poids"])), ((0, 0, c["hauteur_vent"]), (0, -c["vents"][str(v)], 0))], rigide)
    libres = e.surface & ~e.tenus & ~e.dessus                     # comme dans la note de calcul : sans les nœuds tenus ou chargés
    return dict(von_mises=sommet(von_mises(S[libres])), couches=sommet(S[libres][:, 2]), deplacement=float(np.linalg.norm(U[e.noeuds], axis=1).max()),
                von_mises_partout=float(von_mises(S[e.noeuds]).max()), dessus=float(np.linalg.norm(U[e.dessus].mean(0))))


# ---------------------------------------------------------------------------
# LA MACRO

def nombre(x, d=6):
    """Nombre écrit pour VBA : jamais de virgule, jamais d'exposant."""
    t = f"{x:.{d}f}".rstrip("0").rstrip(".")
    return "0" if t in ("-0", "") else t


def macro(d):
    c, r, g = d["charges"], d["reference"], d["rigide"]
    lignes = [f"Const VERSION = {VERSION}", f"Const MAILLE = {nombre(MAILLE)}                       ' taille des elements (mm) ; 2 est plus fin, et plus long", "",
              "' Ce que le moyeu porte, calcule par scripts/solidworks/etude_moyeu.py d'apres le modele Python (N et mm)",
              f"Const POIDS = {nombre(c['poids'], 3)}, POIDS_X = {nombre(c['x'], 3)}, POIDS_Y = {nombre(c['y'], 3)}, DESSUS = {nombre(c['dessus'])}",
              f"Const VENT_Z = {nombre(c['hauteur_vent'])}, RAYON = {nombre(c['rayon'])}, BAS = {nombre(c['bas'])}, BANDE1 = {nombre(BANDES[0])}, BANDE2 = {nombre(BANDES[1])}, EPAULEMENT = 65",
              "' PETG imprime (MPa, kg/m3), et ses limites : dans les couches, et en travers",
              f"Const MODULE_E = {nombre(MODULE)}, POISSON = {nombre(POISSON)}, MASSE_VOL = {nombre(MASSE_VOLUMIQUE)}, LIMITE = {nombre(LIMITE)}, LIMITE_COUCHES = {nombre(LIMITE_COUCHES)}"]
    cas = ["Private Sub Cas(ByVal k As Long)", "    Select Case k"]
    for k, v in enumerate(VENTS, 1):
        x, y = r[str(v)], g[str(v)]
        cas.append(f"    Case {k}: NomEtude = \"Poids et vent de {v} m par s\": Vitesse = {v}: Vent = {nombre(c['vents'][str(v)], 4)}: RefVM = {nombre(x['von_mises'], 3)}: RefCouches = {nombre(x['couches'], 3)}"
                   f": RefDepl = {nombre(x['deplacement'], 5)}")
        cas.append(f"        RigideVM = {nombre(y['von_mises'], 3)}: RigideCouches = {nombre(y['couches'], 3)}: RigideDepl = {nombre(y['deplacement'], 5)}")
    cas += ["    End Select", "End Sub"]
    t = open(os.path.join(ICI, "moteur_etude.vba"), encoding="ascii").read()
    for marque, texte in (("'@REGLAGES@", "\n".join(lignes)), ("'@CAS@", "\n".join(cas)), ("@NB_CAS@", str(len(VENTS)))):
        assert t.count(marque) == 1, marque
        t = t.replace(marque, texte)
    assert t.isascii() and "'@" not in t
    with open(SORTIE, "w", encoding="ascii", newline="\r\n") as f:
        f.write(t)
    print(f"{SORTIE} : {t.count(chr(10))} lignes")


def main():
    if "--texte" not in sys.argv:
        c = charges()
        e = Elements(moyeu(), c, MAILLE)
        d = dict(charges=c, maille=MAILLE, noeuds=len(e.noeuds), elements=len(e.q), **{k: {str(v): resume(e, c, v, k == "rigide") for v in VENTS} for k in ("reference", "rigide")})
        arrondi = lambda x: {k: arrondi(v) for k, v in x.items()} if isinstance(x, dict) else float(f"{x:.6g}") if isinstance(x, float) else x
        with open(REFERENCE, "w", encoding="utf-8") as f:
            json.dump(arrondi(d), f, indent=1, ensure_ascii=False)
            f.write("\n")
        for v, k in ((v, k) for v in VENTS for k in ("reference", "rigide")):
            x = d[k][str(v)]
            print(f"{v:2d} m/s, {'couplage distribué' if k == 'reference' else 'liaison rigide    '} : von Mises {x['von_mises']:.2f} MPa ({x['von_mises_partout']:.2f} en comptant les appuis), en travers des couches {x['couches']:.2f} MPa, "
                  f"déplacement maximal {x['deplacement']:.4f} mm, du dessus en moyenne {x['dessus']:.4f} mm ; coefficients {LIMITE / x['von_mises']:.1f} et {LIMITE_COUCHES / x['couches']:.1f}")
        print(f"{len(e.noeuds)} nœuds, {len(e.q)} éléments")
    if os.path.exists(os.path.join(ICI, "moteur_etude.vba")):
        macro(json.load(open(REFERENCE, encoding="utf-8")))


if __name__ == "__main__":
    main()
