#!/usr/bin/env python3
"""
Liste-visserie.pdf : la feuille à cocher pour commander les roulements et la visserie du cas terrestre.

Les quantités sont comparées à celles de l'assemblage de generate_fourche.py, trépied compris : une différence arrête le script.
Besoin en plus : pip install reportlab.      Utilisation : python scripts/generate_liste_visserie.py [--sans-controle]
"""
import collections
import os
import sys

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SORTIE = os.path.join(RACINE, "Liste-visserie.pdf")
POLICES = "/usr/share/fonts/truetype/dejavu/"

# (désignation, quantité, pièces de la CAO à compter ; () : dans la boîte de l'électronique, ou absent de la CAO)
LISTE = (
    ("Roulements, tiges et barres", (
        ("<b>Roulement 6800ZZ</b> (61800-2Z), 10 × 19 × 5 mm : vis sans fin", 4, ("Roulement_6800",)),
        ("<b>Roulement 6806ZZ</b> (61806-2Z), 30 × 42 × 7 mm : azimut", 2, ("Roulement_6806",)),
        ("<b>Roulement 608ZZ</b>, 8 × 22 × 7 mm : axe d'élévation", 2, ("Roulement_608",)),
        ("<b>Tige en métal de 4 mm</b>, sciée à 62 mm (de 55 à 64) : rond lisse de préférence, ou tige filetée M4 ordinaire (en 1 m). Au cœur des deux vis sans fin", 2, ("Tige_Coeur",)),
        ("<b>Plat en aluminium 12 × 3 mm</b>, 1 m (à couper en 3 × 255 mm) : barres du trépied. <b>Mesurer d'abord l'intérieur du U</b>", 1, ()))),
    ("Vis", (
        ("<b>Tête hexagonale M8 × 80</b> (ISO 4014 ou 4017), clé 13 : boulon central", 1, ("Vis_H_M8x80",)),
        ("<b>Tête hexagonale M8 × 40</b> (ISO 4017) : axe d'élévation, côté du secteur denté", 1, ("Vis_H_M8x40",)),
        ("<b>Tête hexagonale M8 × 30</b> (ISO 4017) : axe d'élévation, l'autre côté", 1, ("Vis_H_M8x30",)),
        ("<b>Tête bombée M5 × 40</b> (ISO 7380), clé 3 : pieds des bras (4), serrage sur le trépied (2)", 6, ("Vis_M5x40",)),
        ("<b>Tête bombée M5 × 25</b> (ISO 7380), clé 3 : berceaux (4), paliers (4), consoles (2), boîte (2)", 12, ("Vis_M5x25",)),
        ("<b>Tête bombée M5 × 12</b> (ISO 7380), clé 3 : barres du trépied", 6, ("Vis_M5x12",)),
        ("<b>CHC M3 × 12</b> (ISO 4762 / DIN 912), clé 2,5 : moteurs (4), ferrures (4), couronne (3), fond (3), capteur, fin de course", 16, ("Vis_CHC_M3x12",)))),
    ("Écrous", (
        ("<b>Écrou frein M8</b> (DIN 985, Nylstop)", 3, ("Ecrou_Frein_M8",)),
        ("<b>Écrou frein M5</b> (DIN 985, Nylstop), 8 mm sur plats", 24, ("Ecrou_M5",)),
        ("<b>Écrou hexagonal M3</b> (ISO 4032 / DIN 934), 5,5 mm sur plats", 10, ("Ecrou_M3",)))),
    ("Rondelles", (
        ("<b>Rondelle large M8</b> (DIN 9021), 8,4 × 24 × 2 mm : boulon central", 2, ("Rondelle_Large_M8",)),
        ("<b>Rondelle large M5</b> (DIN 9021), 5,3 × 15 × 1,2 mm : sous les M5 × 25 et sous les M5 × 40 des bras", 16, ("Vis_M5x25", "Rondelle_Large_M5")),
        ("<b>Rondelle M5</b> (ISO 7089 / DIN 125), 5,3 × 10 × 1 mm : serrage sur le trépied (4), barres (6)", 10, ("Rondelle_M5",)),
        ("<b>Rondelle d'étanchéité M5</b> en caoutchouc (EPDM), 5,3 × 15 mm environ : fond de la boîte", 2, ("Joint_EPDM_M5",)))),
    ("Inserts à chaud", (
        ("<b>Insert M3 × 5,7 mm</b>, laiton moleté, Ø ext. ≈ 4,6 mm : couronne (3), fond (3)", 6, ("Insert_M3_L",)),)),
)
# pièces du commerce de la CAO qui ne sont pas de la visserie : listées dans Liste-composants.md
AILLEURS = {"Arbre_28BYJ", "Cadre_Panneau", "Lamine_PV", "Cellules_PV", "Boite_Jonction", "Photodiode_BPW34", "Micro_Rupteur", "Moteur_Azimut_28BYJ", "Moteur_Elevation_28BYJ",
            "Boite_Corps", "Boite_Couvercle", "Batterie_12V", "Regulateur_Charge", "Plaque_Electronique", "Wattmetres", "Presse_Etoupe_PG7", "Interrupteur_S1", "Aerateur_M12", "Antenne_LoRa"}


def controler():
    """Compare la liste à l'assemblage de la CAO, dans les deux sens."""
    sys.path.insert(0, os.path.join(RACINE, "scripts"))
    import generate_fourche as F
    import generate_tracker as G
    F.construire()
    D, noms = F.sur_trepied()
    cao = collections.Counter(k for k in (G.part_key(n) for n, _s in G.flatten(D.assemblage(0.0, 40.0, noms))) if not k.startswith("Trepied_"))
    articles = [(q, cles) for _t, l in LISTE for _d, q, cles in l if cles]
    liste = {k for _q, cles in articles for k in cles}
    ecarts = [f"{' et '.join(cles)} : {q} dans la liste, {sum(cao[k] for k in cles)} dans la CAO" for q, cles in articles if sum(cao[k] for k in cles) != q]
    ecarts += [f"{k} : absent de la liste ({q} dans la CAO)" for k, q in cao.items() if k not in liste and k not in F.IMPRIMEES and k not in AILLEURS]
    if ecarts:
        sys.exit("liste différente de la CAO :\n  " + "\n  ".join(ecarts))
    vis, ecrous, rondelles, inserts = (sum(q for _d, q, _c in l) for t, l in LISTE[1:])
    print(f"{len(articles)} articles comptés dans la CAO : la liste est exacte ; {vis} vis, {ecrous} écrous, {rondelles} rondelles, {inserts} inserts, soit {vis + ecrous + rondelles + inserts} petites pièces")


def ecrire():
    pdfmetrics.registerFont(TTFont("DV", POLICES + "DejaVuSans.ttf"))
    pdfmetrics.registerFont(TTFont("DVB", POLICES + "DejaVuSans-Bold.ttf"))
    pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")
    st = lambda t, i, **k: ParagraphStyle("x", fontName="DV", fontSize=t, leading=i, **k)
    titre, petit, texte = ParagraphStyle("t", fontName="DVB", fontSize=15, leading=19), st(6.8, 8.6, textColor=colors.HexColor("#444444")), st(7.9, 9.6)
    lignes, style = [["☐", Paragraph("<b>Désignation (norme)</b>", texte), Paragraph("<b>Qté</b>", texte)]], [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#c6d5e8")), ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#7f95b2")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("FONT", (0, 0), (0, -1), "DV", 8), ("TOPPADDING", (0, 0), (-1, -1), 1.9), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6)]
    for categorie, articles in LISTE:
        style += [("SPAN", (0, len(lignes)), (-1, len(lignes))), ("BACKGROUND", (0, len(lignes)), (-1, len(lignes)), colors.HexColor("#e8eef7"))]
        lignes.append([Paragraph(f"<b>{categorie}</b>", texte), "", ""])
        lignes += [["☐", Paragraph(d, texte), Paragraph(str(q), texte)] for d, q, _c in articles]
    doc = SimpleDocTemplate(SORTIE, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=11 * mm, bottomMargin=9 * mm,
                            title="Mécanique et visserie à commander - tracker solaire, cas terrestre")
    doc.build([
        Paragraph("Mécanique et visserie : références à commander", titre), Spacer(1, 2 * mm),
        Paragraph("Tracker solaire, cas terrestre (tête à fourche imprimée en PETG, 2 × 28BYJ-48). Visserie de préférence en <b>inox A2</b> (A2-70). Les normes "
                  "(ISO / DIN) servent à comparer les références. Quantités : celles de la CAO, sans rechange (prendre quelques pièces de plus de chaque).", petit),
        Spacer(1, 2 * mm), Table(lignes, colWidths=[9 * mm, 146 * mm, 17 * mm], style=TableStyle(style), repeatRows=1), Spacer(1, 2 * mm),
        Paragraph("Inserts : vérifier que leur diamètre extérieur est ≈ 4,6 mm (trou imprimé Ø4,0). Les vis sans fin s'impriment. Emplacement de chaque pièce, noms à "
                  "chercher et électronique : Liste-composants.md.", petit)])
    print("écrit :", SORTIE)


if __name__ == "__main__":
    if "--sans-controle" not in sys.argv:
        controler()
    ecrire()
