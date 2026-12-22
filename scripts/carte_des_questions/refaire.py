"""Refait la carte des questions, du modèle 3D à la page web. Tout va dans sortie/ ; la page à publier est sortie/site/.

    python refaire.py page               la page seule (textes, questions, code) : une seconde
    python refaire.py 3d lun|ter         la 3D d'un cas (bouton « Naviguer ») : environ 45 minutes
    python refaire.py images lun|ter     les images d'un cas (accueil, mouvement de caméra, image finale) : 20 minutes à 2 heures
    python refaire.py tout               tout, pour les deux cas

    --rapide      essai en basse qualité, dans sortie_rapide/ : quelques minutes par cas, les vrais fichiers ne sont pas touchés
    --reprendre   après une interruption : saute les étapes que ce calcul avait déjà finies
    --dire        montre les commandes sans les lancer

Si CadQuery et Blender sont installés dans deux Python différents : PYTHON_CAO=... PYTHON_BLENDER=... python refaire.py ..."""

import argparse
import os
import shlex
import subprocess
import sys
import time

ICI = os.path.dirname(os.path.abspath(__file__))
CAO = os.environ.get("PYTHON_CAO", sys.executable)  # cadquery, numpy, scipy, pillow, triangle
BLENDER = os.environ.get("PYTHON_BLENDER", sys.executable)  # bpy, numpy

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("quoi", choices=["page", "3d", "images", "tout"])
p.add_argument("cas", nargs="?", choices=["lun", "ter"], help="lun : cas lunaire ; ter : cas terrestre ; rien : les deux")
p.add_argument("--rapide", action="store_true")
p.add_argument("--reprendre", action="store_true")
p.add_argument("--dire", action="store_true")
A = p.parse_args()
SORTIE = os.path.abspath(os.environ.get("CARTE_SORTIE", os.path.join(ICI, "sortie_rapide" if A.rapide else "sortie")))
ENV = dict(os.environ, CARTE_SORTIE=SORTIE) if A.rapide or "CARTE_SORTIE" in os.environ else dict(os.environ)
JOURNAL = os.path.join(SORTIE, "etapes_finies.txt")  # commandes finies par le calcul en cours ; un nouveau calcul repart de zéro
finies = set(open(JOURNAL, encoding="utf-8").read().splitlines()) if A.reprendre and os.path.exists(JOURNAL) else set()
vues = set()


def etape(titre, programme, arguments, resultat, ou=ICI):
    """Lance une commande, une seule fois, et vérifie qu'elle a bien écrit son fichier."""
    commande = [programme, *(arguments.split() if isinstance(arguments, str) else arguments)]
    cle = shlex.join(commande)
    if cle in vues:
        return
    vues.add(cle)
    resultat = os.path.join(SORTIE, resultat)
    if cle in finies and os.path.exists(resultat):
        return print("déjà fait :", titre)
    print(f"\n=== {titre}\n{cle}", flush=True)
    if A.dire:
        return
    t = time.time()
    os.makedirs(os.path.dirname(resultat), exist_ok=True)
    if subprocess.run(commande, cwd=ou, env=ENV).returncode or not os.path.exists(resultat):
        sys.exit(f"Arrêt : « {titre} » a échoué. Corriger, puis relancer avec --reprendre.")
    if A.quoi != "page":
        open(JOURNAL, "a", encoding="utf-8").write(cle + "\n")
    print(f"--- {time.time() - t:.0f} s", flush=True)


# Réglages des fichiers publiés ; en mode rapide, sol plus grossier et images plus petites
SOL_RAPIDE = "nrn=300 ntn=600 nrf=600 ntf=300 ntuft=30000 nrock=8000 ncrat=800"
IMAGES = {"lun": "", "ter": "spp=96 fspp=64"}
IMAGES_RAPIDE = SOL_RAPIDE + " w=500 h=450 spp=8 sw=480 sh=270 nf=5 sspp=8 fw=960 fh=540 fspp=12"
SOLS = {
    "lun": {"solA": "cote=4 px=4096 spp=10", "solB": "cote=14 px=4096 spp=10"},
    "ter": {"solA": "cote=4 px=2048 spp=16", "solB": "cote=14 px=2048 spp=12", "solH": "cote=14 px=512 spp=32 herbe=1"},
}
SOLS_RAPIDE = {
    "lun": {"solA": "cote=4 px=512 spp=4", "solB": "cote=14 px=512 spp=4"},
    "ter": {"solA": "cote=4 px=512 spp=4", "solB": "cote=14 px=512 spp=4", "solH": "cote=14 px=512 spp=4 herbe=1"},
}
PANO = {"lun": "w=12288 h=1024 spp=14", "ter": "w=12288 h=1024 spp=24"}
CUISSON = "0.10 32 1 0.004" if A.rapide else "0.035 256 4 0.0012"
NOMS = {"lun": "lunaire", "ter": "terrestre"}


def images(k):
    etape(f"{k} : pièces de la CAO, pour Blender", CAO, f"maillages.py images {k}", f"maillages/{NOMS[k]}.obj")
    etape(
        f"{k} : images de la page",
        BLENDER,
        f"scene.py images {k} {IMAGES_RAPIDE if A.rapide else IMAGES[k]}",
        f"images_{k}/fin.png",
    )
    etape(f"{k} : images en WebP", CAO, f"images.py {k}", f"site/img/{k}_fin.webp")


def trois_d(k):
    etape(f"{k} : pièces de la CAO, pour Blender", CAO, f"maillages.py images {k}", f"maillages/{NOMS[k]}.obj")
    etape(f"{k} : pièces de la CAO, pour la 3D", CAO, f"maillages.py 3d {k}", f"maillages/{k}_3d.npz")
    etape(f"{k} : scène à 360 degrés", BLENDER, f"scene.py 360 {k} {SOL_RAPIDE if A.rapide else ''}", f"scene_{k}/scene.blend")
    rendu = f"rendus_3d.py {k} "
    etape("table de couleurs de Blender", BLENDER, rendu + "lut", "cuisson/lut.png")
    etape(f"{k} : ciel", BLENDER, rendu + "env", f"scene_{k}/env.npy")
    etape(f"{k} : cellules solaires", BLENDER, rendu + "cellules" + (" px=512" if A.rapide else ""), f"scene_{k}/cellules.png")
    for nom, reglages in (SOLS_RAPIDE if A.rapide else SOLS)[k].items():
        etape(f"{k} : sol vu de dessus ({nom})", BLENDER, rendu + f"sol exr=1 nom={nom} {reglages}", f"scene_{k}/{nom}.npy")
    etape(
        f"{k} : panorama",
        BLENDER,
        rendu + "pano nom=pano bas=-16 haut=14 h0=1.5 r3=9 " + ("w=3072 h=256 spp=4" if A.rapide else PANO[k]),
        f"scene_{k}/pano.png",
    )
    for f in ("cuire", "cuire_herbe"):
        etape(
            f"compilation de {f}",
            "g++",
            ["-O3", "-march=native", "-std=c++17", f"cuisson/{f}.cpp", "-o", f"{SORTIE}/cuisson/{f}", "-lembree4", "-ltbb"],
            f"cuisson/{f}",
        )
    etape(f"{k} : grain du sol", CAO, f"grain.py {k}", f"cuisson/grain_{k}.png")
    etape(f"{k} : préparation de la lumière", CAO, f"preparer_cuisson.py {k}", f"cuisson/{k}_in.bin")
    c = f"{SORTIE}/cuisson"
    etape(
        f"{k} : lumière sur chaque pièce",
        f"{c}/cuire",
        [f"{c}/{k}_in.bin", f"{c}/{k}_out.bin", *CUISSON.split()],
        f"cuisson/{k}_out.bin",
    )
    etape(f"{k} : rangement du tracker", CAO, f"emballer.py {k}", f"paquet_{k}/dist.bin")
    etape(f"{k} : herbe, cailloux, ciel", CAO, f"nature.py {k}", f"paquet_{k}/cielr.bin")
    etape(f"{k} : textures", CAO, f"textures.py {k}", f"site/nav/{k}_pano_2.webp")
    outils = os.path.join(ICI, "visionneuse")
    if not os.path.isdir(os.path.join(outils, "node_modules")):
        etape("outils JavaScript", "npm", "ci", os.path.join(outils, "node_modules"), outils)
    etape(f"{k} : compression", "node", f"emballer.mjs {k}", f"site/nav/{k}.json", outils)
    etape(
        "programme de la 3D",
        "npm",
        ["run", "--silent", "construire", "--", f"--outfile={SORTIE}/site/nav/nav.js"],
        "site/nav/nav.js",
        outils,
    )


if __name__ == "__main__":
    if not (A.reprendre or A.dire or A.quoi == "page"):
        os.makedirs(SORTIE, exist_ok=True)
        open(JOURNAL, "w").close()
    for k in [A.cas] if A.cas else ["lun", "ter"]:
        if A.quoi in ("images", "tout"):
            images(k)
        if A.quoi in ("3d", "tout"):
            trois_d(k)
    finies.clear()  # la page se refait toujours : c'est immédiat
    etape("page", CAO, "page.py", "site/carte_des_questions.html")
