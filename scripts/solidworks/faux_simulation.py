"""
Un faux SolidWorks Simulation, pour essayer la macro de l'étude du moyeu sans SolidWorks (voir essai_etude.py).

Il complète faux_solidworks.py : ouvrir la copie du moyeu, couper une face par une ligne de séparation, puis tout le module Simulation. Le calcul est un vrai calcul :
les charges que la macro pose, dans les unités qu'elle choisit et là où elle les met, sont appliquées au moyeu en éléments finis (CalculiX, etude_moyeu.py), avec un
autre maillage que celui de la référence. Une charge mal posée donne donc un mauvais résultat, comme dans le vrai.

Les commandes de Simulation n'ont pas de définition officielle téléchargeable : leurs noms, leurs arguments et leurs numéros viennent des pages et des exemples de
l'aide en ligne de SolidWorks (2022 à 2026). Ce qu'elle ne dit pas clairement se règle par HUMEURS : la macro doit réussir avec toutes.
"""
import os
import pickle
import tempfile

import cadquery as cq
import numpy as np

import etude_moyeu as EM
import faux_solidworks as FS
from faux_solidworks import Faux, Refus

HUMEURS = {
    # noms : celui par lequel le module se trouve ; charge : déjà coché, ou à charger ; force, lieu, mpa : le facteur de chaque numéro d'unité (vers N, mm, MPa) ;
    # distribue : numéro du couplage distribué (l'autre raidit la bride) ; pas : numéro du pas de calcul ; maille : mailleurs acceptés ; marque : celle de l'esquisse ;
    # texte : les nombres arrivent en texte ; absentes : commandes que cette version n'a pas
    "documentee": dict(nom="SldWorks.Simulation", charge=True, force=(1.0, 4.44822, 9.80665), lieu=(1.0, 10.0, 1000.0, 25.4, 304.8), mpa=(1e-6, 1.0, 0.00689476, 0.0980665),
                       distribue=1, pas=1, maille=(0, 1), marque=4, traces=True, texte=False, absentes=()),
    "contraire": dict(nom="SldWorks.Simulation.19", charge=False, force=(4.44822, 9.80665, 1.0), lieu=(1000.0, 1.0, 10.0, 25.4, 304.8), mpa=(0.00689476, 1.0, 0.0980665, 1e-6),
                      distribue=0, pas=0, maille=(0,), marque=0, traces=False, texte=True, absentes=()),
    # le couplage distribué est accepté, mais le calcul reste rigide, quel que soit le numéro
    "rigide": dict(nom="SldWorks.Simulation", charge=True, force=(1.0, 4.44822, 9.80665), lieu=(1.0, 10.0, 1000.0, 25.4, 304.8), mpa=(1e-6, 1.0, 0.00689476, 0.0980665),
                   distribue=-1, pas=1, maille=(0, 1), marque=4, traces=True, texte=False, absentes=()),
    # une version d'avant 2022 : sans couplage distribué, et avec les anciens noms
    "ancienne": dict(nom="CosmosWorks.CosmosWorks", charge=True, force=(1.0, 4.44822, 9.80665), lieu=(1.0, 10.0, 1000.0, 25.4, 304.8), mpa=(1e-6, 1.0, 0.00689476, 0.0980665),
                     distribue=None, pas=0, maille=(0, 1), marque=4, traces=True, texte=False,
                     absentes=("AllowDistributedCoupling2", "AllowDistributedCoupling", "SetForceOrTranslationValues2", "SetForceOrTranslationValuesEx2", "SetForceOrTranslationValuesEx",
                               "ConnectionType", "WeightingFactor", "ForceUnit", "TranslationUnit", "GetReactionForcesAndMomentsWithSelections")),
}


def moyeu(memoire):
    """La pièce telle que la première macro l'aurait laissée, gardée d'un essai à l'autre."""
    f = os.path.join(memoire, "Moyeu.SLDPRT")
    if not os.path.exists(f):
        EM.moyeu().exportBrep(f)
    return f


def elements(maille, memoire):
    """Le moyeu en éléments finis, gardé d'un essai à l'autre."""
    f = os.path.join(memoire, f"moyeu_{maille}.pickle")
    if not os.path.exists(f):
        c = EM.json.load(open(EM.REFERENCE, encoding="utf-8"))["charges"]
        e = EM.Elements(cq.Shape.importBrep(moyeu(memoire)), c, maille)
        with open(f, "wb") as h:
            pickle.dump(e, h)
    with open(f, "rb") as h:
        return pickle.load(h)


class Sim(Faux):
    """Objet de Simulation : METHODES {nom: nombre d'arguments}, LIRE et ECRIRE : les propriétés."""
    METHODES, LIRE, ECRIRE = {}, (), ()

    def __init__(self, app):
        self.app, self.v = app, {}

    def genre(self, nom):
        if nom in self.app.s["absentes"]:
            raise FS.Absente(f"{type(self).__name__}.{nom} n'existe pas dans cette version")
        if nom in self.LIRE or nom in self.ECRIRE:
            return "p", 0
        if nom in self.METHODES:
            return "m", self.METHODES[nom]
        raise Refus(f"{type(self).__name__} n'a pas « {nom} »")

    def appeler(self, nom, params):
        self.genre(nom)
        if len(params) != self.METHODES.get(nom, -1):
            raise Refus(f"{type(self).__name__}.{nom} attend {self.METHODES.get(nom)} arguments, pas {len(params)}")
        Faux.appels[f"{type(self).__name__}.{nom}"] = Faux.appels.get(f"{type(self).__name__}.{nom}", 0) + 1
        return getattr(self, nom)(*params)

    def lire(self, nom):
        self.genre(nom)
        return getattr(self, "lire_" + nom)() if hasattr(self, "lire_" + nom) else self.v.get(nom, 0)

    def ecrire(self, nom, v):
        self.genre(nom)
        if nom not in self.ECRIRE:
            raise Refus(f"{type(self).__name__}.{nom} ne s'écrit pas")
        Faux.appels[f"{type(self).__name__}.{nom}"] = Faux.appels.get(f"{type(self).__name__}.{nom}", 0) + 1
        self.v[nom] = v


# ---------------------------------------------------------------------------
# LE MODULE, L'ÉTUDE

class Module(Sim):
    LIRE = ("CosmosWorks",)

    def lire_CosmosWorks(self):
        return Racine(self.app)


class Racine(Sim):
    LIRE = ("ActiveDoc",)

    def lire_ActiveDoc(self):
        assert self.app.actif is not None, "aucune pièce active"
        return ModeleSim(self.app)


class ModeleSim(Sim):
    LIRE = ("StudyManager",)

    def lire_StudyManager(self):
        return Etudes(self.app)


class Etudes(Sim):
    METHODES = {"CreateNewStudy3": 4}

    def CreateNewStudy3(self, nom, analyse, maillage, _e):
        assert (analyse, maillage) == (0, 0) and nom not in self.app.etudes and not set(nom) & set('/\\:*?"<>|'), "étude : type, maillage ou nom refusé"
        if self.app.sans_licence:
            return None
        self.app.etudes[nom] = Etude(self.app, nom)
        return self.app.etudes[nom]


class Etude(Sim):
    METHODES = {"CreateMesh": 3, "RunAnalysis": 0}
    LIRE = ("SolidManager", "LoadsAndRestraintsManager", "Mesh", "Results")

    def __init__(self, app, nom):
        super().__init__(app)
        self.nom, self.matiere, self.appuis, self.charges, self.maille, self.reponse = nom, None, None, [], None, None
        self.reglages, self.resultats = Maillage(app, self), Resultats(app, self)

    def lire_SolidManager(self):
        return Solides(self.app, self)

    def lire_LoadsAndRestraintsManager(self):
        return Chargement(self.app, self)

    def lire_Mesh(self):
        return self.reglages

    def lire_Results(self):
        return self.resultats if self.reponse else None

    def CreateMesh(self, unite, taille, mini):
        assert unite == 0 and 1 <= taille <= 6 and 0 < mini <= taille, "taille de maille"
        if self.reglages.v.get("MesherType", 0) not in self.app.s["maille"]:
            return 23
        assert self.reglages.v.get("Quality") == 1, "maillage grossier"
        self.maille = taille
        return 0

    def RunAnalysis(self):
        if not (self.matiere and self.appuis and self.charges and self.maille):
            return 17
        s, efforts, raides = self.app.s, [], []
        for c in self.charges:
            assert c.fini, "charge encore en cours de réglage"
            efforts.append((np.array(c.lieu) * s["lieu"][int(c.v.get("LocationUnit", 0))], np.array(c.force) * s["force"][c.unite]))
            raides.append(c.raide)
        assert len(set(raides)) == 1, "les deux charges n'ont pas la même liaison"
        U, S = self.app.ef.repondre(efforts, raides[0])
        self.reponse = (U * EM.MODULE / self.matiere["EX"] * 1e6, S, -sum(f for _p, f in efforts))
        self.app.calculs += 1
        return 0


class Maillage(Sim):
    LIRE = ("NodeCount", "ElementCount")
    ECRIRE = ("Quality", "MesherType", "MinElementsInCircle", "GrowthRatio")

    def __init__(self, app, etude):
        super().__init__(app)
        self.etude = etude

    def lire_NodeCount(self):
        return len(self.app.ef.noeuds) if self.etude.maille else 0

    def lire_ElementCount(self):
        return len(self.app.ef.q) if self.etude.maille else 0


class Solides(Sim):
    METHODES = {"GetComponentAt": 2, "GetSolidBodyAt": 2, "GetDefaultMaterial": 0, "SetSolidBodyMaterial": 1}

    def __init__(self, app, etude):
        super().__init__(app)
        self.etude = etude

    def GetComponentAt(self, i, _e):
        return self if i == 0 else None

    GetSolidBodyAt = GetComponentAt

    def GetDefaultMaterial(self):
        return Matiere(self.app)

    def SetSolidBodyMaterial(self, m):
        if m.v.get("MaterialUnits", 1) != 0 or not {"EX", "NUXY", "DENS", "SIGXT"} <= set(m.valeurs):
            return 3
        assert abs(m.valeurs["EX"] - EM.MODULE * 1e6) < 1 and m.valeurs["NUXY"] == EM.POISSON, "matière mal réglée"
        self.etude.matiere = dict(m.valeurs)
        return 0


class Matiere(Sim):
    METHODES = {"SetPropertyByName": 3}
    ECRIRE = ("MaterialUnits", "MaterialName")

    def __init__(self, app):
        super().__init__(app)
        self.valeurs = {}

    def SetPropertyByName(self, nom, valeur, courbe):
        assert courbe == 0 and nom in ("EX", "NUXY", "GXY", "DENS", "SIGXT", "SIGYLD", "SIGXC", "ALPX", "KX", "C"), nom
        self.valeurs[nom] = float(valeur)
        return 0


class Chargement(Sim):
    METHODES = {"AddRestraint": 4, "AddRemoteLoad": 7}

    def __init__(self, app, etude):
        super().__init__(app)
        self.etude = etude

    def AddRestraint(self, genre, faces, repere, _e):
        assert genre == 0 and repere is None and self.app.groupe(faces) == "tenus" and len(faces) == 2, "appuis : pas les deux bandes du tube"
        self.etude.appuis = faces
        return Appui(self.app)

    def AddRemoteLoad(self, genre, faces, repere, x, y, z, _e):
        assert genre == 0 and repere == 0 and self.app.groupe(faces) == "dessus" and len(faces) == 5, "charge distante : pas tout le dessus de la bride"
        c = ChargeDistante(self.app, (x, y, z))
        self.etude.charges.append(c)
        return c


class Appui(Sim):
    pass


class ChargeDistante(Sim):
    METHODES = {"RemoteLoadBeginEdit": 0, "RemoteLoadEndEdit": 0, "SetLocationValues": 3, "AllowDistributedCoupling2": 0, "AllowDistributedCoupling": 0,
                "SetForceOrTranslationValuesEx2": 7, "SetForceOrTranslationValuesEx": 7, "SetForceOrTranslationValues2": 7, "SetForceOrTranslationValues": 7}
    ECRIRE = ("LocationUnit", "ConnectionType", "WeightingFactor", "ForceUnit", "TranslationUnit", "ForceOrTranslationUnit")

    def __init__(self, app, lieu):
        super().__init__(app)
        self.lieu, self.force, self.unite, self.raide, self.fini, self.ouvert = lieu, None, 0, False, False, False

    def RemoteLoadBeginEdit(self):
        self.ouvert, self.fini, self.force = True, False, None

    def SetLocationValues(self, x, y, z):
        assert self.ouvert
        self.lieu = (x, y, z)

    def AllowDistributedCoupling2(self):
        return -1 if self.app.s["distribue"] is not None else 0

    def AllowDistributedCoupling(self):
        return self.app.s["distribue"] is not None

    def SetForceOrTranslationValuesEx2(self, oui, cx, x, cy, y, cz, z):
        assert self.ouvert and oui == -1 and {cx, cy, cz} <= {0, 1} and {"ConnectionType", "WeightingFactor", "ForceUnit"} <= set(self.v), "force sur charge distante"
        self.force, self.unite = [c * f for c, f in ((cx, x), (cy, y), (cz, z))], int(self.v["ForceUnit"])
        self.raide = int(self.v["ConnectionType"]) != self.app.s["distribue"]

    def SetForceOrTranslationValues2(self, oui, bx, x, by, y, bz, z):
        assert self.ouvert and oui == -1 and {bx, by, bz} <= {0, -1}, "force sur charge distante"
        self.SetForceOrTranslationValues(True, bool(bx), x, bool(by), y, bool(bz), z)

    def SetForceOrTranslationValues(self, oui, bx, x, by, y, bz, z):
        assert self.ouvert and oui is True and all(isinstance(b, bool) for b in (bx, by, bz)), "force sur charge distante"
        self.force, self.unite, self.raide = [b * f for b, f in ((bx, x), (by, y), (bz, z))], int(self.v.get("ForceOrTranslationUnit", 0)), False

    def RemoteLoadEndEdit(self):
        assert self.ouvert
        self.ouvert, self.fini = False, self.force is not None
        return 0 if self.fini else 5


# ---------------------------------------------------------------------------
# LES RÉSULTATS

def en_texte(app, v):
    """Certaines versions rendent leurs nombres en texte : « 1.234560e+006 »."""
    return tuple(f"{x:.6e}".replace("e+0", "e+00").replace("e-0", "e-00") for x in v) if app.s["texte"] and v else v


class Resultats(Sim):
    METHODES = {"GetMinMaxStress": 6, "GetMinMaxDisplacement": 5, "GetReactionForcesAndMomentsWithSelections": 4, "GetStressForEntities3": 10, "GetPlotNames": 0, "GetPlot": 2, "CreatePlot": 5}

    def __init__(self, app, etude):
        super().__init__(app)
        self.etude = etude

    def _contrainte(self, composante):
        S = self.etude.reponse[1]
        return EM.von_mises(S) if composante == 9 else S[:, int(composante)]

    def _bornes(self, v, unite, facteurs, pas):
        if pas != self.app.s["pas"] or not 0 <= unite < len(facteurs):
            return None
        n = self.app.ef.noeuds
        i, j = n[v[n].argmin()], n[v[n].argmax()]
        return en_texte(self.app, (float(i), float(v[i] / facteurs[unite]), float(j), float(v[j] / facteurs[unite])))

    def GetMinMaxStress(self, composante, element, pas, plan, unite, _e):
        assert element == 0 and plan is None
        return self._bornes(self._contrainte(composante), int(unite), self.app.s["mpa"], pas)

    def GetMinMaxDisplacement(self, composante, pas, plan, unite, _e):
        assert composante == 3 and plan is None
        return self._bornes(np.linalg.norm(self.etude.reponse[0], axis=1), int(unite), self.app.s["lieu"], pas)

    def GetReactionForcesAndMomentsWithSelections(self, pas, plan, unite, faces):
        """Dans le vrai, ces nombres arrivent par un argument ; LibreOffice ne sait pas le faire, et essai_etude.py change cet appel en fonction."""
        assert plan is None and self.app.groupe(faces) == "tenus"
        if pas != self.app.s["pas"]:
            return None
        f = [float(x) for x in self.etude.reponse[2]]                        # en N : la première unité est toujours celle du système international
        t = tuple(f) + (float(np.linalg.norm(f)),)
        return en_texte(self.app, t + t + (0.0,) * 8)

    def GetStressForEntities3(self, par_noeud, composante, pas, plan, faces, unite, _face, _pli, _dans, _e):
        assert par_noeud is True and plan is None and pas == self.app.s["pas"] and self.app.s["mpa"][int(unite)] == 1e-6, "contraintes par face : pas dans la bonne unité"
        if self.app.sans_faces:
            return None
        e, g = self.app.ef, self.app.groupe(faces)
        z = e.X[:, 2]
        bord = np.minimum.reduce([np.abs(z - h) for h in (e.c["bas"], *EM.BANDES, 65.0)]) < 0.001
        n = np.flatnonzero({"tenus": e.tenus, "dessus": e.dessus, "libres": e.surface & ~(e.tenus & ~bord)}[g])     # une arête appartient à ses deux faces
        v = self._contrainte(composante) * 1e6
        n = np.concatenate([n, n[::7]])                                      # et un nœud peut donc revenir
        return tuple(float(x) for x in np.column_stack([n, v[n]]).ravel())

    def GetPlotNames(self):
        return ("Contraintes1 (-von Mises-)", "D\u00e9placements1 (-D\u00e9pl r\u00e9s-)", "D\u00e9formations1 (-Equivalente-)") if self.app.s["traces"] else None

    def GetPlot(self, nom, _e):
        return Trace(self.app, nom) if nom in self.GetPlotNames() else None

    def CreatePlot(self, genre, composante, unite, par_element, _e):
        return Trace(self.app, "contraintes") if (genre, composante) == (1, 9) else None


class Trace(Sim):
    METHODES = {"ActivatePlot": 0}

    def __init__(self, app, nom):
        super().__init__(app)
        self.nom = nom

    def ActivatePlot(self):
        self.app.trace = self.nom
        return 0


# ---------------------------------------------------------------------------
# LA PIÈCE

class Face(FS.FaceCorps):
    INTERFACES = ("IFace2", "IEntity")

    def __init__(self, f, doc):
        super().__init__(f)
        self.doc = doc

    def GetArea(self):
        return float(self.f.Area() * 1e-6)

    def Select4(self, ajoute, donnees):
        self.doc.choisir(self, ajoute, donnees.marque if donnees else 0)
        return True


class CorpsEtude(FS.Corps):
    def __init__(self, s, doc):
        super().__init__(s)
        self.doc = doc

    def GetFaces(self):
        if not hasattr(self, "f"):
            self.f = tuple(Face(x, self.doc) for x in self.s.Faces())
        return self.f


class ExtensionEtude(FS.Extension):
    def SaveAs(self, chemin, version, options, _donnees, _e, _w):
        assert chemin.endswith(".jpg") and version == 0 and options == 1 and not set(os.path.basename(chemin)) & set('\\:*?"<>|'), chemin
        open(chemin, "w").write(self.doc.app.trace or "")
        self.doc.app.images.append(os.path.basename(chemin))
        return True


class Matrice(Faux):
    INTERFACES = ("IMathTransform",)

    def __init__(self, a):
        self.a = a

    def lire_ArrayData(self):
        return self.a


class PlanEtude(FS.Plan):
    def lire_Transform(self):
        return Matrice(tuple(float(x) for x in np.concatenate([self.M.ravel(), self.o])) + (1.0, 0.0, 0.0, 0.0))


class Piece(FS.Document):
    def __init__(self, app, chemin):
        super().__init__(app, os.path.basename(chemin))
        self.chemin, self.ext, self.enregistre = chemin, ExtensionEtude(self), 0
        self.corps = [cq.Shape.importBrep(chemin)]
        assert self.corps[0].isValid() and len(self.corps[0].Solids()) == 1
        for f in self.arbre:
            if f.sorte == "RefPlane":
                f.objet = PlanEtude(f.objet.axe)

    def GetBodies2(self, genre, _visibles):
        assert genre == 0
        if self.cache is None:
            self.cache = tuple(CorpsEtude(s, self) for s in self.corps)
        return self.cache

    def GetPathName(self):
        return self.chemin

    def InsertSplitLineProject(self, un_seul_sens, inverse):
        """Coupe les faces choisies (marque 1) par l'esquisse choisie, projetée des deux côtés."""
        assert un_seul_sens is False and inverse is False
        esq = [o for o in self.choisis(self.app.s["marque"]) if isinstance(o, FS.Fonction) and o.sorte == "ProfileFeature"]
        faces = [o for o in self.choisis(1) if isinstance(o, Face)]
        self.selection = []
        if self.app.sans_separation or len(esq) != 1 or len(faces) != 1:
            return                                                           # comme le vrai : rien ne se passe, et rien n'est dit
        e = esq[0].objet
        (t,) = e.traits
        a, b = (e.plan.monde(p.x, p.y) * 1000 for p in (t.a, t.b))
        r = EM.json.load(open(EM.REFERENCE, encoding="utf-8"))["charges"]["rayon"]
        assert abs(a[2] - b[2]) < 1e-6 and min(np.linalg.norm(a[:2]), np.linalg.norm(b[:2])) > r + 1 and np.linalg.norm((a + b)[:2]) < 1e-6, "le trait ne traverse pas tout le tube"
        assert faces[0].lo[2] < a[2] < faces[0].hi[2], "la face choisie n'est pas à cette hauteur"
        self.corps, self.cache = [EM.couper(self.corps[0], r, float(a[2]))], None
        FS.Fonction(self, "PLine", f"Ligne de s\u00e9paration{sum(f.sorte == 'PLine' for f in self.arbre) + 1}")

    def Save3(self, options, _e, _w):
        assert options == 1
        self.enregistre += 1
        return True


class ApplicationEtude(FS.Application):
    def __init__(self, humeur, chemin, installation, ef):
        super().__init__("contraire" if humeur == "contraire" else "documentee", chemin)
        self.s, self.ef, self.installation = dict(HUMEURS[humeur]), ef, installation
        self.etudes, self.actif, self.trace, self.images, self.calculs = {}, None, None, [], 0
        self.sans_licence = self.sans_faces = self.sans_separation = self.sans_module = False

    def RevisionNumber(self):
        return "34.3.2"

    def GetExecutablePath(self):
        return self.installation

    def GetAddInObject(self, nom):
        return Module(self) if self.s["charge"] and not self.sans_module and nom == self.s["nom"] else None

    def LoadAddIn(self, chemin):
        assert os.path.exists(chemin)
        self.s["charge"] = True
        return 0

    def GetOpenDocumentByName(self, chemin):
        return next((d for d in self.docs.values() if d.chemin == chemin), None)

    def OpenDoc6(self, chemin, genre, options, config, _e, _w):
        assert genre == 1 and options == 1 and config == "" and os.path.exists(chemin), chemin
        self.actif = self.docs[os.path.basename(chemin)] = Piece(self, chemin)
        return self.actif

    def ActivateDoc3(self, nom, _pref, option, _e):
        assert option == 1
        self.actif = self.docs[nom]
        return self.actif

    def groupe(self, faces):
        """De quelles faces s'agit-il ? « tenus » : les deux bandes ; « dessus » : le dessus de la bride ; « libres » : toutes les autres."""
        assert faces and all(isinstance(f, Face) for f in faces), "une liste de faces est attendue"
        c = self.ef.c
        if all(f.lo[2] > c["dessus"] - 0.01 for f in faces):
            return "dessus"
        rond = lambda f: f.f.geomType() == "CYLINDER" and abs(f.hi[0] - c["rayon"]) < 0.01
        bande = lambda f: rond(f) and any(abs(f.lo[2] - a) < 0.01 and abs(f.hi[2] - b) < 0.01 for a, b in ((c["bas"], EM.BANDES[0]), (EM.BANDES[1], 65.0)))
        if all(bande(f) for f in faces):
            return "tenus"
        assert not any(bande(f) or f.lo[2] > c["dessus"] - 0.01 for f in faces), "faces mélangées"
        assert len(faces) == len(self.actif.corps[0].Faces()) - 7, "il manque des faces libres"
        return "libres"
