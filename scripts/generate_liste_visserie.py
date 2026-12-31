#!/usr/bin/env python3
"""
Liste-visserie.pdf : la feuille à cocher pour commander les roulements et la visserie du cas terrestre, avec la forme de la tête de chaque vis
et les références de Leroy Merlin.

Les quantités sont comparées à celles de l'assemblage de generate_fourche.py, trépied compris : une différence arrête le script.
Besoin en plus : pip install reportlab.      Utilisation : python scripts/generate_liste_visserie.py [--sans-controle]
"""
import collections
import math
import os
import re
import sys

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SORTIE = os.path.join(RACINE, "Liste-visserie.pdf")
POLICES = "/usr/share/fonts/truetype/dejavu/"

# rangé par taille ; (désignation, quantité, pièces de la CAO à compter ; () : dans la boîte de l'électronique, ou absent de la CAO)
LISTE = (
    ("Roulements, tiges et barres", (
        ("<b>Roulement 6800ZZ</b> (61800-2Z), 10 × 19 × 5 mm : vis sans fin", 4, ("Roulement_6800",)),
        ("<b>Roulement 6806ZZ</b> (61806-2Z), 30 × 42 × 7 mm : azimut", 2, ("Roulement_6806",)),
        ("<b>Roulement 608ZZ</b>, 8 × 22 × 7 mm : axe d'élévation", 2, ("Roulement_608",)),
        ("<b>Tige en métal de 4 mm</b>, sciée à 62 mm (de 55 à 64) : rond lisse de préférence, ou tige filetée M4 ordinaire (en 1 m). Au cœur des deux vis sans fin", 2, ("Tige_Coeur",)),
        ("<b>Plat en aluminium 12 × 3 mm</b>, 1 m (à couper en 3 × 255 mm) : barres du trépied. <b>Mesurer d'abord l'intérieur du U</b>", 1, ()))),
    ("M8", (
        ("<b>Vis M8 × 80</b> (ISO 4014 ou 4017) : boulon central", 1, ("Vis_H_M8x80",)),
        ("<b>Vis M8 × 40</b> (ISO 4017) : axe d'élévation, côté du secteur denté", 1, ("Vis_H_M8x40",)),
        ("<b>Vis M8 × 30</b> (ISO 4017) : axe d'élévation, l'autre côté", 1, ("Vis_H_M8x30",)),
        ("<b>Écrou frein M8</b> (DIN 985, Nylstop), 13 mm sur plats", 3, ("Ecrou_Frein_M8",)),
        ("<b>Rondelle large M8</b> (DIN 9021), 8,4 × 24 × 2 mm : boulon central", 2, ("Rondelle_Large_M8",)))),
    ("M5", (
        ("<b>Vis M5 × 40</b> (ISO 7380) : pieds des bras (4), serrage sur le trépied (2)", 6, ("Vis_M5x40",)),
        ("<b>Vis M5 × 25</b> (ISO 7380) : berceaux (4), paliers (4), consoles (2), boîte (2)", 12, ("Vis_M5x25",)),
        ("<b>Vis M5 × 12</b> (ISO 7380) : barres du trépied", 6, ("Vis_M5x12",)),
        ("<b>Écrou frein M5</b> (DIN 985, Nylstop), 8 mm sur plats", 24, ("Ecrou_M5",)),
        ("<b>Rondelle large M5</b> (DIN 9021), 5,3 × 15 × 1,2 mm : sous les M5 × 25 et sous les M5 × 40 des bras", 16, ("Vis_M5x25", "Rondelle_Large_M5")),
        ("<b>Rondelle ordinaire M5</b> (ISO 7089 / DIN 125), 5,3 × 10 × 1 mm : serrage sur le trépied (4), barres (6)", 10, ("Rondelle_M5",)),
        ("<b>Rondelle d'étanchéité M5</b> en caoutchouc (EPDM), 5,3 × 15 mm environ : fond de la boîte", 2, ("Joint_EPDM_M5",)))),
    ("M3", (
        ("<b>Vis M3 × 12</b> (ISO 4762 / DIN 912) : moteurs (4), ferrures (4), couronne (3), fond (3), capteur, fin de course", 16, ("Vis_CHC_M3x12",)),
        ("<b>Écrou hexagonal M3</b> (ISO 4032 / DIN 934), 5,5 mm sur plats", 10, ("Ecrou_M3",)),
        ("<b>Insert à chaud M3 × 5,7 mm</b>, laiton moleté, Ø ext. ≈ 4,6 mm : couronne (3), fond (3)", 6, ("Insert_M3_L",)))),
)
# forme de la tête d'après le nom de la vis dans la CAO : (début du nom, forme, ce qu'on écrit)
TETES = (
    ("Vis_H_M8", "hexagonale", "<b>HEXAGONALE</b><br/>clé de 13"),
    ("Vis_M5", "bombée", "<b>BOMBÉE</b> (arrondie)<br/>clé Allen de 3"),
    ("Vis_CHC_M3", "cylindrique", "<b>CYLINDRIQUE</b> (CHC)<br/>clé Allen de 2,5"),
)
# chez Leroy Merlin : (référence, ou None ; page ; article, ou nom exact à taper entre « » ; pièces par lot, lots à prendre, prix ou remarque). Relevé par un moteur de
# recherche en décembre 2026, sans accès au site. Marque Standers, celle des magasins, sauf EXTERNE : vendu par un autre vendeur, jamais en magasin.
PAGE, VISSERIE = "https://www.leroymerlin.fr/produits/", "quincaillerie/cheville-vis-clou-et-boulon/"
EXTERNE = "vendeur externe : livraison seulement"
LEROY = {
    "Roulement 6800ZZ": (None, None, "pas trouvé. Pas le « F6800ZZ » : il a une collerette", 0, 0, ""),
    "Roulement 6806ZZ": (None, None, "pas trouvé", 0, 0, ""),
    "Roulement 608ZZ": ("76841850", "20-pieces-608-zz-roulement-a-billes-608zz-metal-double-blindage-miniature-a-gorge-profonde-pour-skateboard-imprimante-3d-8-22-7-mm-76841850.html",
                        "20 roulements", 20, 1, EXTERNE),
    "Tige en métal de 4 mm": (None, "quincaillerie/quincaillerie-de-fenetre-et-du-volet/accessoires-de-volet-et-portail-battant/barre-acier-rond-p.html",
                              "« Tube rond plein gris mat STANDERS, ⌀4 mm, L.1 m »", 2, 1, "2,99 € : un mètre suffit pour les deux"),
    "Plat en aluminium 12 × 3 mm": (None, None, "pas trouvé en 12 × 3", 0, 0, ""),
    "Vis M8 × 80": ("68537735", VISSERIE + "boulon/boulon-inox/lot-de-2-boulons-tete-6-pans-inox-l-80-0-x-diam-8-mm-standers-68537735.html", "2 boulons inox", 2, 1, "3,90 €"),
    "Vis M8 × 40": ("68537700", "4-boulons-inox-tete-6-pans-hexagonal-standers-8-x-l-40-mm-68537700.html", "4 boulons inox", 4, 1, "4,90 €"),
    "Vis M8 × 30": ("68537693", "4-boulons-inox-tete-6-pans-hexagonal-standers-8-x-l-30-mm-68537693.html", "4 boulons inox", 4, 1, "4,90 €"),
    "Écrou frein M8": ("68534550", "8-ecrous-indesserrable-inox-8-mm-standers-68534550.html", "8 écrous inox", 8, 1, "4,99 €"),
    "Rondelle large M8": ("68539331", VISSERIE + "rondelle/lot-de-10-rondelles-acier-zingue-diam-8-mm-standers-68539331.html", "10 rondelles zinguées", 10, 1, "pas vendu en ligne"),
    "Vis M5 × 40": (None, VISSERIE + "vis/vis-metrique/boulon-vis-5mm-p.html", "« 8 vis tête ronde phillips STANDERS ø5 x L.40 mm »", 8, 1, "4,59 € (inox : 5,99 €)"),
    "Vis M5 × 25": (None, VISSERIE + "vis/vis-metrique/boulon-vis-5mm-p.html", "« 12 vis tête ronde phillips STANDERS ø5 x L.25 mm »", 12, 2, "dont 1 de rechange, 4,59 € le lot"),
    "Vis M5 × 12": (None, VISSERIE + "vis/vis-metrique/boulon-de-12-p.html", "« 20 vis tête demi-ronde phillips STANDERS ø5 x L.12 mm »", 20, 1, "4,59 €"),
    "Écrou frein M5": (None, VISSERIE + "ecrou/ecrou-frein/ecrou-indesserrable-5-mm-p.html", "« 20 écrous indesserrables inox STANDERS ø5 mm »", 20, 2, "4,99 € le lot"),
    "Rondelle large M5": ("68539303", VISSERIE + "rondelle/lot-de-35-rondelles-acier-zingue-diam-5-mm-standers-68539303.html", "35 rondelles zinguées", 35, 1, "4,00 €"),
    "Rondelle ordinaire M5": ("68534592", "40-rondelles-acier-inoxydable-standers-5-mm-68534592.html", "40 rondelles inox", 40, 1, "4,99 €"),
    "Rondelle d'étanchéité M5": (None, None, "pas trouvé à l'unité", 0, 0, ""),
    "Vis M3 × 12": (None, VISSERIE + "vis/vis-metrique/boulon-tete-ronde-3-mm-p.html", "« 30 vis tête demi-ronde phillips STANDERS ø3 x L.12 mm »", 30, 1, "4,59 €"),
    "Écrou hexagonal M3": ("68539856", VISSERIE + "ecrou/lot-de-150-ecrous-6-pans-acier-diam-3-mm-standers-68539856.html", "150 écrous zingués", 150, 1, "pas vendu en ligne"),
    "Insert à chaud M3 × 5,7 mm": ("72172112", "insert-filete-m3-en-laiton-m3x5-7x4-6-mm-80-pieces-pour-impression-3d-et-pieces-en-plastique-72172112.html", "80 inserts", 80, 1, EXTERNE),
}
# pièces du commerce de la CAO qui ne sont pas de la visserie : listées dans Liste-composants.md
AILLEURS = {"Arbre_28BYJ", "Cadre_Panneau", "Lamine_PV", "Cellules_PV", "Boite_Jonction", "Photodiode_BPW34", "Micro_Rupteur", "Moteur_Azimut_28BYJ", "Moteur_Elevation_28BYJ",
            "Boite_Corps", "Boite_Couvercle", "Batterie_12V", "Regulateur_Charge", "Plaque_Electronique", "Wattmetres", "Presse_Etoupe_PG7", "Interrupteur_S1", "Aerateur_M12", "Antenne_LoRa"}


def compte(articles):
    """Nombre de vis, d'écrous, de rondelles et d'inserts, d'après le premier mot de chaque désignation."""
    return [sum(q for d, q, _c in articles if d.startswith("<b>" + mot)) for mot in ("Vis", "Écrou", "Rondelle", "Insert")]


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
    vis, ecrous, rondelles, inserts = compte([a for _t, l in LISTE[1:] for a in l])
    print(f"{len(articles)} articles comptés dans la CAO : la liste est exacte ; {vis} vis, {ecrous} écrous, {rondelles} rondelles, {inserts} inserts, soit {vis + ecrous + rondelles + inserts} petites pièces")


class Tete(Flowable):
    """Petit dessin d'une tête de vis, sans échelle : vue de côté, puis vue de dessus."""
    LARGEUR, HAUTEUR = 19 * mm, 9 * mm

    def __init__(self, forme):
        super().__init__()
        self.forme, self.width, self.height = forme, self.LARGEUR, self.HAUTEUR

    def draw(self):
        c = self.canv
        c.setStrokeColor(colors.HexColor("#26364d")), c.setLineWidth(0.7), c.setLineJoin(1)
        clair, creux = colors.HexColor("#d9e1ec"), colors.HexColor("#5b6f8c")

        def hexagone(x, y, r, fond):                                       # r : rayon jusqu'aux pointes
            p = c.beginPath()
            for i in range(6):
                (p.lineTo if i else p.moveTo)(x + r * math.cos(math.radians(60 * i)), y + r * math.sin(math.radians(60 * i)))
            p.close(), c.setFillColor(fond), c.drawPath(p, fill=1)

        x, bas, (large, haut) = 4.6 * mm, 4.3 * mm, {"hexagonale": (8.4, 3.2), "bombée": (8.0, 2.9), "cylindrique": (6.2, 4.0)}[self.forme]
        large, haut, d = large * mm, haut * mm, 4.2 * mm
        c.setFillColor(clair)                                              # de côté : le corps et son filet, puis la tête
        c.rect(x - d / 2, 0.2 * mm, d, bas - 0.2 * mm, fill=1)
        c.setLineWidth(0.4)
        for i in range(4):
            y = (0.7 + 0.95 * i) * mm
            c.line(x - d / 2, y, x + d / 2, y + 0.45 * mm)
        c.setLineWidth(0.7)
        if self.forme == "bombée":
            p = c.beginPath()
            p.moveTo(x - large / 2, bas), p.lineTo(x + large / 2, bas)
            p.curveTo(x + large / 2 - 0.2 * mm, bas + 0.72 * haut, x + large / 4, bas + haut, x + large / 5, bas + haut)
            p.lineTo(x - large / 5, bas + haut)
            p.curveTo(x - large / 4, bas + haut, x - large / 2 + 0.2 * mm, bas + 0.72 * haut, x - large / 2, bas)
            p.close(), c.drawPath(p, fill=1)
        else:
            c.rect(x - large / 2, bas, large, haut, fill=1)
        if self.forme == "hexagonale":
            for s in (-1, 1):
                c.line(x + s * large / 4, bas, x + s * large / 4, bas + haut)
        else:                                                              # le trou à six pans, caché
            c.setDash(1.2, 1.0), c.setLineWidth(0.5)
            c.rect(x - 1.5 * mm, bas + 0.35 * haut, 3.0 * mm, 0.65 * haut), c.setDash()
            c.setLineWidth(0.7)
        x, y = 14.2 * mm, self.HAUTEUR / 2                                 # de dessus
        if self.forme == "hexagonale":
            hexagone(x, y, 4.3 * mm, clair)
            c.circle(x, y, 3.3 * mm, fill=0)
        else:
            c.setFillColor(clair), c.circle(x, y, (4.0 if self.forme == "bombée" else 3.2) * mm, fill=1)
            if self.forme == "bombée":
                c.setLineWidth(0.4), c.circle(x, y, 2.5 * mm, fill=0), c.setLineWidth(0.7)
            hexagone(x, y, 1.75 * mm, creux)


def nom(designation):
    return re.match(r"<b>(.*?)</b>", designation)[1]


def leroy(designation, quantite):
    """Texte de la colonne Leroy Merlin ; arrête le script si les lots à prendre ne suffisent pas."""
    ref, page, article, par_lot, lots, note = LEROY[nom(designation)]
    if not lots:
        return f'<font color="#555555">{article}</font>'
    assert par_lot * lots >= quantite, f"{nom(designation)} : {lots} lots de {par_lot} pour {quantite} pièces"
    lien = lambda x: f'<link href="{PAGE}{page}" color="#1a4f9c">{x}</link>'
    return (f"<b>{lien(ref)}</b> : {article}" if ref else lien(article)) + f'<br/><font size=6.4 color="#444444">{lots} lot{"s" if lots > 1 else ""}, {note}</font>'


def ecrire():
    assert set(LEROY) == {nom(d) for _t, l in LISTE for d, _q, _c in l}, "la colonne Leroy Merlin ne suit plus la liste"
    pdfmetrics.registerFont(TTFont("DV", POLICES + "DejaVuSans.ttf"))
    pdfmetrics.registerFont(TTFont("DVB", POLICES + "DejaVuSans-Bold.ttf"))
    pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")
    st = lambda t, i, **k: ParagraphStyle("x", fontName="DV", fontSize=t, leading=i, **k)
    titre, petit, texte = ParagraphStyle("t", fontName="DVB", fontSize=15, leading=19), st(6.8, 8.6, textColor=colors.HexColor("#444444")), st(7.9, 9.6)
    serre, section, colle = st(7.0, 8.8), st(11, 13), TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")] + [(f"{k}PADDING", (0, 0), (-1, -1), 0) for k in ("LEFT", "RIGHT", "TOP", "BOTTOM")])
    tetes = lambda cles: next((Table([[Tete(f), Paragraph(e, serre)]], colWidths=[20 * mm, 29 * mm], style=colle) for d, f, e in TETES if cles[0].startswith(d)), "")
    lignes, style = [["☐", Paragraph("<b>Désignation (norme)</b>", texte), "", Paragraph("<b>Qté</b>", texte), Paragraph("<b>Leroy Merlin</b> : référence, ou « nom à chercher »", serre)]], [
        ("SPAN", (1, 0), (2, 0)), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#c6d5e8")), ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#7f95b2")),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("FONT", (0, 0), (0, -1), "DV", 8), ("TOPPADDING", (0, 0), (-1, -1), 1.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.3)]
    for categorie, articles in LISTE:
        n, tailles = len(lignes), categorie.startswith("M")
        style += [("BACKGROUND", (0, n), (-1, n), colors.HexColor("#dbe5f2")), ("SPAN", (0, n), (1 if tailles else -1, n)), ("BOTTOMPADDING", (0, n), (-1, n), 4.0)]
        detail = ", ".join(f"{k} {mot}" for k, mot in zip(compte(articles), ("vis", "écrous", "rondelles", "inserts")) if k) if tailles else ""
        lignes.append([Paragraph(f"<b>{categorie}</b>&nbsp;&nbsp;&nbsp;<font size=7.9>{detail}</font>", section), "", Paragraph("<b>Forme de la tête</b>", texte) if tailles else "", "", ""])
        for d, q, cles in articles:
            vis = d.startswith("<b>Vis")
            if not vis:
                style.append(("SPAN", (1, len(lignes)), (2, len(lignes))))
            lignes.append(["☐", Paragraph(d, texte), tetes(cles) if vis else "", Paragraph(str(q), texte), Paragraph(leroy(d, q), serre)])
    doc = SimpleDocTemplate(SORTIE, pagesize=A4, leftMargin=11 * mm, rightMargin=11 * mm, topMargin=9 * mm, bottomMargin=8 * mm,
                            title="Mécanique et visserie à commander - tracker solaire, cas terrestre")
    doc.build([
        Paragraph("Mécanique et visserie : références à commander", titre), Spacer(1, 1.5 * mm),
        Paragraph("Tracker solaire, cas terrestre (tête à fourche imprimée en PETG, 2 × 28BYJ-48). Visserie de préférence en <b>inox A2</b> (A2-70). Les normes "
                  "(ISO / DIN) servent à comparer les références. Quantités : celles de la CAO, sans rechange (prendre quelques pièces de plus de chaque).", petit),
        Spacer(1, 1.5 * mm), Table(lignes, colWidths=[7 * mm, 60 * mm, 52 * mm, 10 * mm, 59 * mm], style=TableStyle(style), repeatRows=1), Spacer(1, 1.5 * mm),
        Paragraph("<b>Forme de la tête :</b> celle du dessin (sans échelle), ou la tête ronde cruciforme (« phillips ») des lots Leroy Merlin : contrôlée dans la CAO, elle convient partout ; "
                  "décaler alors la batterie de 1 mm dans sa mousse. Filetage sur toute la longueur ou seulement au bout : les deux conviennent. La longueur se mesure sous la tête.", petit),
        Paragraph("<b>M5 × 25 : jamais plus longues.</b> Avec 30 mm, le bout toucherait les roues dentées et bloquerait la tête.", petit),
        Paragraph("<b>Leroy Merlin :</b> lots de sa marque Standers, sauf « vendeur externe » (jamais en magasin). Les boulons M8 ont un écrou ordinaire : prendre quand même les écrous frein. Références, noms et prix relevés par un moteur de recherche en décembre 2026, sans "
                  "accès au site : vérifier la fiche, le prix et le stock du magasin. Les liens bleus sont cliquables.", petit),
        Paragraph("<b>Inserts :</b> vérifier que leur diamètre extérieur est ≈ 4,6 mm (trou imprimé Ø4,0). Les vis sans fin s'impriment. Emplacement de chaque pièce, noms à "
                  "chercher et électronique : Liste-composants.md.", petit)])
    print("écrit :", SORTIE)


if __name__ == "__main__":
    if "--sans-controle" not in sys.argv:
        controler()
    ecrire()
