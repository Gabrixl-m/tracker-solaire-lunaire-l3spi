"""Chemins communs aux scripts de la carte des questions.

Tout ce qui est calculé va dans sortie/, que git ignore. La variable CARTE_SORTIE permet de choisir un autre dossier.
Partout, « lun » désigne le cas lunaire et « ter » le cas terrestre."""

import os

ICI = os.path.dirname(os.path.abspath(__file__))
DEPOT = os.path.dirname(os.path.dirname(ICI))
SCRIPTS = os.path.join(DEPOT, "scripts")
SORTIE = os.path.abspath(os.environ.get("CARTE_SORTIE", os.path.join(ICI, "sortie")))
NOMS = {"lun": "lunaire", "ter": "terrestre"}


def dossier(*morceaux):
    """Dossier de sortie, créé s'il n'existe pas."""
    d = os.path.join(SORTIE, *morceaux)
    os.makedirs(d, exist_ok=True)
    return d


def maillages(*f):
    return os.path.join(dossier("maillages"), *f)


def scene(k, *f):
    return os.path.join(dossier("scene_" + k), *f)


def images(k, *f):
    return os.path.join(dossier("images_" + k), *f)


def cuisson(*f):
    return os.path.join(dossier("cuisson"), *f)


def paquet(k, *f):
    return os.path.join(dossier("paquet_" + k), *f)


def site(*f):
    """La page prête à publier : carte_des_questions.html, img/ et nav/."""
    p = os.path.join(dossier("site"), *f)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def scenes_json(ecrire=False):
    """Horizon de chaque image et pièce visée par chaque thème. Un essai (CARTE_SORTIE) garde sa propre copie : page/ ne bouge pas."""
    essai = os.path.join(SORTIE, "scenes.json")
    if "CARTE_SORTIE" in os.environ and (ecrire or os.path.exists(essai)):
        return essai
    return os.path.join(ICI, "page", "scenes.json")
