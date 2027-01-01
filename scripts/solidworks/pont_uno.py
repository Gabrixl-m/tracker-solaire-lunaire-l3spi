#!/usr/bin/env python3
"""
Pont entre LibreOffice et le faux SolidWorks (lancé par essai_macro.py, avec le Python du système, qui a le module « uno »).

LibreOffice exécute le code de la macro. Chaque fois qu'elle parle à un objet de SolidWorks, l'appel passe par ce pont jusqu'au faux SolidWorks, qui tourne dans un
autre processus : les bibliothèques de LibreOffice et celles d'OpenCascade ne supportent pas d'être chargées ensemble.
"""
import shutil
import subprocess
import sys
import tempfile
import time
from multiprocessing.connection import Client

import uno
import unohelper
from com.sun.star.beans import PropertyValue, XIntrospectionAccess
from com.sun.star.reflection.ParamMode import IN
from com.sun.star.script import InvocationInfo, XInvocation2
from com.sun.star.script.MemberType import METHOD, PROPERTY

TOUT = uno.getTypeByName("any")
objets, genres = {}, {}


def demander(*question):
    lien.send(question)
    etat, r = lien.recv()
    if etat == "erreur":
        raise RuntimeError(r)
    return r


def venir(v):
    """Valeur reçue du faux SolidWorks -> valeur pour Basic."""
    if isinstance(v, tuple):
        if v[0] == "O":
            return objets.setdefault(v[1], None) or objets.__setitem__(v[1], Objet(v[1], v[2])) or objets[v[1]]
        if v[0] == "N":
            return None                                                         # Nothing
        return tuple(venir(x) for x in v[1])
    return v


def partir(v):
    if isinstance(v, Objet):
        return ("O", v.num)
    if isinstance(v, tuple):
        return ("T", [partir(x) for x in v])
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    return ("O", v.Numero_)                                                 # un de nos objets, revenu de LibreOffice dans un emballage


class Rien(unohelper.Base, XIntrospectionAccess):
    """LibreOffice demande une introspection en fin d'appel, et supporte mal qu'on n'en rende pas."""
    def queryAdapter(self, _t):
        return None

    def getSuppliedMethodConcepts(self):
        return 0

    getSuppliedPropertyConcepts = getSuppliedMethodConcepts


class Objet(unohelper.Base, XInvocation2):
    def __init__(self, num, genre):
        self.num, self.genre = num, genre

    def _genre(self, nom):
        """« m » méthode, « p » propriété, ou rien ; et le nombre d'arguments."""
        if nom == "Numero_":
            return "p", 0
        k = (self.genre, nom)
        if k not in genres:
            genres[k] = demander("genre", self.num, nom)
        return genres[k]

    def getIntrospection(self):
        return Rien()

    def hasMethod(self, nom):
        return self._genre(nom)[0] == "m"

    def hasProperty(self, nom):
        return self._genre(nom)[0] == "p"

    def invoke(self, nom, params, _i, _o):
        return venir(demander("appel", self.num, nom, [partir(p) for p in params])), (), ()

    def getValue(self, nom):
        return self.num if nom == "Numero_" else venir(demander("lire", self.num, nom))

    def setValue(self, nom, v):
        demander("ecrire", self.num, nom, partir(v))

    def getMemberNames(self):
        return ()

    def getInfo(self):
        return ()

    def getInfoForName(self, nom, _exact):
        i, (g, n) = InvocationInfo(), self._genre(nom)
        i.aName, i.aType, i.eMemberType = nom, TOUT, METHOD if g == "m" else PROPERTY
        i.aParamTypes, i.aParamModes = (TOUT,) * n, (IN,) * n
        return i


def propriete(nom, valeur):
    p = PropertyValue()
    p.Name, p.Value = nom, valeur
    return p


def main():
    global lien
    adresse, port = sys.argv[1], int(sys.argv[2])
    lien = Client(adresse, authkey=b"essai")
    modules, pieces, app = lien.recv()
    profil = tempfile.mkdtemp(prefix="profil_lo_")
    lo = subprocess.Popen(["soffice", "--headless", "--norestore", "--nologo", f"-env:UserInstallation=file://{profil}", f"--accept=socket,host=localhost,port={port};urp;"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    fin = ("erreur", "LibreOffice ne répond pas")
    bureau = None
    try:
        local = uno.getComponentContext()
        res, ctx = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local), None
        for _ in range(80):
            try:
                ctx = res.resolve(f"uno:socket,host=localhost,port={port};urp;StarOffice.ComponentContext")
                break
            except Exception:
                time.sleep(0.25)
        bureau = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
        doc = bureau.loadComponentFromURL("private:factory/scalc", "_blank", 0, (propriete("Hidden", True), propriete("MacroExecutionMode", 4)))
        biblio = doc.BasicLibraries
        if not biblio.hasByName("Standard"):
            biblio.createLibrary("Standard")
        for nom, texte in modules.items():
            biblio.getByName("Standard").insertByName(nom, texte)
        script = lambda f: doc.getScriptProvider().getScript(f"vnd.sun.star.script:Standard.Macro.{f}?language=Basic&location=document")
        erreur, messages = None, ""
        try:
            messages = script("Lancer").invoke((venir(app), pieces), (), ())[0]
        except Exception as e:
            erreur = str(e)[:1500]
        fin = ("fini", (erreur, messages))
    except Exception as e:
        import traceback
        fin = ("erreur", traceback.format_exc()[-1500:])
    finally:
        try:
            bureau.terminate()
        except Exception:
            pass
        time.sleep(0.3)
        lo.kill()
        shutil.rmtree(profil, ignore_errors=True)
        lien.send(fin)


if __name__ == "__main__":
    main()
