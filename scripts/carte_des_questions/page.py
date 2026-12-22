"""Assemble la page : en-tête (page/tete.html), questions (page/donnees.js) et code (page/code.js).

    python page.py        -> sortie/site/carte_des_questions.html (à publier) et test.html (à ouvrir avec un petit serveur local)

page/scenes.json donne, pour chaque cas, la hauteur de l'horizon dans chaque image et la pièce visée par chaque thème ;
images.py le met à jour quand les images sont refaites. Un thème ajouté dans donnees.js a besoin d'une ancre au même rang."""

import json
import os
import shutil

import chemins

PAGE = os.path.join(chemins.ICI, "page")


def lire(f):
    return open(os.path.join(PAGE, f), encoding="utf-8").read()


def assembler():
    scenes = json.dumps(json.load(open(chemins.scenes_json())), separators=(",", ":"))
    return lire("tete.html") + lire("donnees.js") + lire("code.js").replace("/*SCN*/null", scenes) + "</script>\n"


if __name__ == "__main__":
    page = assembler()
    open(chemins.site("carte_des_questions.html"), "w", encoding="utf-8").write(page)
    entete = '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head><body>\n'
    open(chemins.site("test.html"), "w", encoding="utf-8").write(entete + page + "</body></html>")
    for f in os.listdir(os.path.join(PAGE, "img")):
        shutil.copy(os.path.join(PAGE, "img", f), chemins.site("img", f))
    print("page", len(page), "caractères ->", chemins.site("carte_des_questions.html"))
