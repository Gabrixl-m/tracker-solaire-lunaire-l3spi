#!/usr/bin/env python3
"""Les documents écrits du dossier L3 (« Dossier L3/ ») : un fichier Word à compléter et son PDF pour chacun.

    python scripts/dossier_l3/documents.py                        tous
    python scripts/dossier_l3/documents.py conception calcul      seulement ceux-là (conception, calcul, dfam, interface, controle)

Les chiffres viennent des tableaux déjà calculés (« Cas Terrestre (démonstration)/Partie Matière/Calculs/ », « Dossier L3/Controle_dimensionnel.csv ») et des cotes
de generate_fourche.py. À lancer après plans.py. Il faut python-docx, matplotlib, LibreOffice et poppler (« pdftoppm »)."""
import csv
import math
import os
import sys
from decimal import ROUND_HALF_UP, Decimal
from types import SimpleNamespace

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ICI, os.path.dirname(ICI)]
import generate_fourche as F
import generate_tracker as G
import rangement as RG
import schemas as S
import verification_moteurs as VM
from mise_en_page import Document

RACINE = G.RACINE
SORTIE = RG.DOSSIER_L3
INDICE = "Cas terrestre, moteurs 28BYJ-48 · partie Matière · indice A du 31/12/2026 · UFR Sciences et Technologies, Université de La Réunion"
g = VM.PESANTEUR


def fr(x, n=2):
    """Nombre à la française, arrondi comme à la main (0,185 -> 0,19)."""
    return str(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-n), ROUND_HALF_UP)).replace(".", ",")


def marge(x):
    """Même arrondi que dans le README du cas terrestre."""
    return "×" + f"{x:.1f}".replace(".", ",")


def img(*chemin):
    return os.path.join(RG.MATIERE, *chemin)


# ---------------------------------------------------------------------------
# CHIFFRES

def lire(fichier):
    with open(img("Calculs", fichier), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def chiffres():
    """Tout ce que les documents citent, calculé ici ou lu dans les tableaux."""
    c = SimpleNamespace()
    # vent
    c.rho, c.cx, c.s = 1.2, 1.2, 0.356 * 0.253
    c.vent = lambda v: 0.5 * c.rho * c.cx * c.s * v * v
    # couples : lignes du tableau des marges, tête actuelle, denture graissée
    c.marge = {(m["axe"], int(m["vent_m_s"])): {k: float(m[k]) for k in m if k not in ("axe", "cas")} for m in lire("marges.csv") if m["cas"] == "graissée"}
    # contraintes
    c.pv = {(l["calcul"], l["piece"]): {k: float(l[k]) for k in l if k not in ("calcul", "piece")} for l in lire("poids_et_vent.csv")}
    c.sous_le_poids = c.pv["structure, 0 m/s", "moyeu"]["deplacement_mm"]             # mm : ce dont l'axe d'élévation bouge sans vent, à cause de la boîte
    c.casse = [l for l in lire("casse.csv")]
    c.boite = [l for l in lire("boite.csv")]                                     # la boîte et ses consoles (verification_casse.py)
    c.base = [l for l in lire("base_trepied.csv") if l["von_mises_MPa"]]              # la base serrée sur le trépied (verification_base.py)
    c.debout = {(l["base"], l["calcul_du_vent"]): l for l in lire("stabilite_positions.csv")}      # toutes les positions (verification_positions.py)
    c.trepied = {l["charge"]: l for l in lire("trepied.csv")}                     # le trépied élargi (verification_trepied.py)
    c.joint = {l["5_kg_pousses_en_haut_du_bras_droit"]: l for l in lire("joint.csv")}          # le centre de la tête, avec glissement (verification_joint.py)
    c.coef5 = min(c.pv[k, "moyeu"]["securite_en_travers"] for k in ("structure, 5 m/s", "moyeu seul, 5 m/s"))          # la pièce la plus chargée, à 5 m/s
    # le tube du moyeu, à la main
    w, x, y = 52.8, 8.2, 51.9                                               # N et mm : poids porté par le moyeu et son excentrage (poids_et_vent.py)
    i = math.pi / 64 * (29.95 ** 4 - F.D_M8 ** 4)
    a = math.pi / 4 * (29.95 ** 2 - F.D_M8 ** 2)
    c.tube, c.roulement = {}, {}
    for v in (5, 20):
        f, ft = c.vent(v), 0.5 * c.rho * v * v * 0.0132
        m = math.hypot(f * (F.ZT - 71) + ft * 85 + w * y, w * x)
        c.tube[v] = (m / 1000, m * 29.95 / 2 / i - w / a)
        c.roulement[v] = math.hypot(f * (F.ZT - 61.5) + ft * 95 + w * y, w * x) / 32 + f + ft
    c.poids_moyeu, c.i_tube = w, i
    return c


# ---------------------------------------------------------------------------
# 1. DOSSIER DE CONCEPTION

ECARTS = [
    ("Embase lestée, avec la batterie dedans", "Trépied du commerce, celui du groupe, élargi : pieds à 50 cm de l'axe, sans lest ; batterie sur la tête, dans la boîte de l'électronique", "Trépied disponible, démontable ; aucun câble ne traverse l'axe d'azimut",
     "Si seul le lest est demandé : 2 kg sur chaque pied suffisent. Sinon, dessiner une embase basse, avec la batterie dedans. Plus rien ne passe par le moyeu : ses deux fils feraient une boucle souple à l'extérieur, et il manque environ 5 mm sous la tête (74 mm utiles, 69,7 disponibles)"),
    ("Structure dans 350 × 350 × 350 mm", "La tête, boîte de l'électronique comprise : 348 × 202 × 349 mm. Avec le trépied : 889 mm de haut", "Le panneau vertical descend à 178 mm sous l'axe : la tête occupe déjà toute la hauteur",
     "Demander si l'enveloppe s'entend sans le support ; sinon, revoir toute l'architecture"),
    ("Logements batterie, régulateur, convertisseur et fusibles", "Un seul logement pour tout : une boîte étanche du commerce (IP55), portée par deux consoles imprimées, derrière le panneau", "Étanche, à l'ombre du panneau, moins chère et plus sûre qu'une boîte imprimée", "Les prévoir dans l'embase, avec un couvercle"),
    ("Aimant et capteur AS5600 au bout de chaque axe", "Une origine par axe, puis comptage des demi-pas (§ 5.2)", "Un moteur pas à pas sait compter ; les origines sont revérifiées chaque soir ; moins de pièces à régler",
     "Élévation : aimant au bout de la vis M8 gauche, capteur sur le palier. Azimut : aimant sous la tête du boulon central, capteur sur le fond ; il manque environ 4 mm entre les deux, à prendre sur la hauteur du socle"),
    ("4 LDR avec cloisons d'ombre", "4 photodiodes BPW34, avec les mêmes cloisons", "Réponse proportionnelle à la lumière, la même d'un exemplaire à l'autre", "Élargir les quatre logements du capteur pour des LDR de 5 mm"),
    ("Butées et fins de course", "Butées des deux côtés sur les deux axes ; un seul capteur d'origine par axe", "Vérifié avec le vrai programme : même avec une position fausse de 8 à 10°, la tête s'arrête sur la butée sans rien casser (note de calcul, § 6.3)",
     "Ajouter un micro-rupteur en haut de l'élévation et deux en azimut"),
    ("Roulement 6202 recommandé en azimut", "Deux 6806 (30 × 42 × 7), écartés de 32 mm", "La boîte, à 9 cm de l'axe, tire toujours la tête en arrière : un 6202 seul tiendrait mal ce basculement", "Un 6202 et un second roulement plus haut"),
    ("28BYJ-48 en 5 V (0,03 N·m)", "28BYJ-48 en 12 V (0,034 N·m)", "Même couple, alimenté directement par la batterie, sans passer par le convertisseur", "Rien à changer en mécanique : même arbre, mêmes fixations. Prendre un convertisseur plus puissant"),
    ("Panneau SOL10P fourni", "6 trous Ø3,4 à percer dans son cadre", "Fixation par vis, démontable ; les parois du cadre font 1,5 mm", "Des pinces sur le cadre, sans perçage"),
    ("Parois de 1,6 mm, ou 1,2 mm ailleurs", "Plancher du capteur (1,0 mm), toit du fond (1,2 mm), sommet des dents (0,8 mm), filet des vis sans fin (0,6 mm)", "Les deux premiers ne portent rien. Les dents et les vis sont calculées : elles tiennent un moteur bloqué (justification DFAM, § 4)", "Épaissir le capteur et le fond ; reprendre une vis sans fin en acier"),
    ("Pas de collage irréversible", "L'aimant, le capteur Hall et les photodiodes sont collés ; dans la boîte, le régulateur, le support de la plaque et les wattmètres tiennent par de l'adhésif double face", "Ils ne portent rien, et la boîte n'a pas un trou de plus", "Colle chaude, qui se décolle, au lieu de l'époxy ; des vis à travers la boîte pour le régulateur"),
    ("Erreur de pointage de 5° au plus", "0,3° le plus souvent ; jusqu'à 11° autour de midi, 29 minutes au plus, du 26 novembre au 16 janvier", "Le Soleil passe au sud du zénith, derrière les butées (note de calcul, § 8). Accepté pour la V1, à résoudre dans la V2 (§ 7)", "Commencer le demi-tour avant midi, par le programme seul : 3,4° au pire sur l'année"),
    ("Composants pris dans le kit du FabLab", "Roulements 6800 et 6806, visserie en sachets de magasin, tige de 4 mm et boîte étanche", "Pièces courantes, sans rien de spécial : la vis sans fin est imprimée, il n'y a plus ni tige trapézoïdale ni accouplement", "Vérifier ce que contient le kit"),
    ("Conception, pièces et simulation dans SolidWorks", "CAO paramétrée écrite en Python (CadQuery), puis pièces et assemblage construits dans SolidWorks ; étude statique du moyeu faite avec CalculiX, un logiciel libre d'éléments finis", "Une cote changée refait d'un coup les pièces, les contrôles et les plans. La licence étudiante gratuite de SolidWorks ne comprend pas le module Simulation", "Refaire l'étude du moyeu sur un PC qui a SolidWorks Simulation : tous les réglages sont donnés (note de calcul, § 6.2)"),
    ("Résister à l'humidité et à la pluie", "PETG et boîte étanche, mais les deux moteurs et les roulements sont à l'air libre ; vis en acier zingué", "Démonstration par temps sec ; un capot garderait la chaleur des moteurs", "Imprimer un capot par moteur ; prendre des vis en inox"),
    ("Régulateur accessible", "Dans la boîte, derrière la plaque électronique, qui glisse sans outil ; ses voyants sont cachés", "Tout tient dans une seule boîte ; ses mesures arrivent par radio", "Prendre une boîte plus large, ou coller le régulateur sous le couvercle"),
]


def conception(c):
    d = Document(SORTIE, "Dossier_de_conception", "Dossier de conception", INDICE)
    d.champs("Groupe", "Date", "Équipe M", "Équipe E", "Équipe I", "Enseignant")
    d.encadre("**Où en est le projet.** Tout ce qui suit est dessiné en 3D et calculé. Rien n'est encore imprimé ni mesuré : les états « tenu » veulent dire « tenu par le calcul ». "
              "Seize points s'écartent du cahier des charges ; ils sont listés au § 6, à faire valider.")
    d.h1("1. Le besoin")
    d.image(S.bete_a_cornes(), 128, "Bête à cornes : à qui sert le tracker, sur quoi il agit, dans quel but.")
    d.p("**Cadre d'utilisation.** La Réunion, 20,9° sud. Démonstration dehors, par un vent de 5 m/s au plus ; soutenance en mai 2027. Le tracker est monté, transporté, démonté et entretenu par des étudiants, "
        "avec l'outillage du FabLab.")
    d.h1("2. Analyse fonctionnelle")
    d.image(S.pieuvre(), 116, "Diagramme des interacteurs. FP1 est la fonction principale, FC1 à FC8 les contraintes du cahier des charges.")
    e5, a5 = c.marge["élévation", 5], c.marge["azimut", 5]
    moyeu = c.pv["structure, 5 m/s", "moyeu"]
    d.tableau(["Réf.", "Fonction", "Niveau demandé", "Ce que donne la conception", "État"], [
        ("FP1", "Orienter le panneau face au Soleil sur 2 axes", "Azimut ≥ 180° ; élévation 15° à 90° ; écart ≤ 5°", "Azimut ± 168° ; élévation –3° à 92° ; écart de 0,3° le plus souvent", "Tenu, sauf autour de midi du 26 nov. au 16 janv. (écart 12)"),
        ("FC1", "Porter le panneau et résister au vent", "5 m/s ; coefficient de sécurité ≥ 2", f"Coefficient de {fr(c.coef5, 0)} au point le plus faible ; l'axe bouge de {fr(moyeu['deplacement_mm'], 1)} mm", "Tenu ; étude SolidWorks à faire"),
        ("FC2", "Être entraîné par les moteurs 28BYJ-48", "Marge ≥ 2 ; maintien moteur coupé justifié", f"Marge de {marge(e5['marge_mediane'])} en élévation et {marge(a5['marge_mediane'])} en azimut à 5 m/s ; la vis et le réducteur retiennent le panneau", "Tenu en cas courant ; en azimut, 8 têtes sur 100 sous 2 : essais 1, 4 et 5"),
        ("FC3", "Résister à l'environnement extérieur", "ASA ou PETG, pas de PLA", "PETG clair partout, visserie en acier zingué ; moteurs et capteurs non étanches", "Tenu pour la matière ; à abriter de la pluie (écart 15)"),
        ("FC4", "S'interfacer avec Énergie et Information", "Logements, LDR, AS5600, fins de course, câbles", "Une boîte étanche sur la tête pour toute l'électronique, 4 photodiodes, une origine par axe ; aucun câble ne traverse l'axe d'azimut", "Écarts 1, 3, 4, 5, 6 et 16"),
        ("FC5", "Être fabricable en FDM", "200 mm au plus ; parois ; jeux par coupons", "200 mm au plus, sans support ; jeux à valider sur l'éprouvette", "Tenu, sauf quelques zones minces (écart 10)"),
        ("FC6", "Rester stable", "Pas de basculement ; lest justifié", "Aucun lest : les pieds du trépied sont écartés à 50 cm de l'axe. À 5 m/s, dans toutes les positions et avec un vent de tous les côtés : coefficient de 4,5 au moins (1,6 avec les pieds d'origine, à 23 cm)", "Tenu ; à confirmer par les essais 8 et 10"),
        ("FC7", "Être démontable et transportable", "Vis, inserts ; pas de collage irréversible", "50 vis de 7 sortes, toutes dans des écrous ordinaires ; la tête se retire du trépied en desserrant deux vis ; la boîte part avec ses consoles, par deux vis", "Tenu, sauf les collages (écart 11)"),
        ("FC8", "Respecter les normes de dessin", "ISO 128 et ISO 1101", "34 feuilles, nomenclature comprise", "Tenu"),
    ], [11, 33, 37, 56, 33], centre=(0,))
    d.image(S.fast(), 146, "Diagramme FAST de la fonction principale : de la fonction à la solution.")
    d.h1("3. Architecture")
    d.p("Le tracker suit la chaîne du cahier des charges : base, pivot d'azimut, fourche, pivot d'élévation, cadre du panneau. Le panneau pivote entre les deux bras d'une fourche, sur un axe qui passe par le centre "
        "de gravité de tout ce qui bascule : le moteur n'a presque pas de poids à porter.")
    d.image(img("Images", "fourche_iso.png"), 92, "La tête, panneau à 40° d'élévation (modèle 3D).")
    d.image(S.cinematique(), 150, "Schéma cinématique, vu de face. Deux mobilités, une par moteur.")
    d.image(os.path.join(RG.SOLIDWORKS, "Tracker_Complet_SolidWorks_2026.jpg"), 96, "L'assemblage SolidWorks et ses deux mobilités. Azimut et élévation : 0° et 40°, 60° et 20°, −120° et 80°.")
    d.tableau(["Ensemble", "Pièces", "Plans"], [
        ("Base (fixe)", "Fond, mors, socle, couronne d'azimut, deux roulements 6806 ; serrée sur le manchon du trépied par deux vis M5", "TS-03, 07, 10, 11, 14, 28"),
        ("Fourche (tourne en azimut)", "Moyeu, bague, potence, deux bras, éclisse, deux paliers ; un boulon central M8 × 80", "TS-02, 12, 13, 15 à 18, 20"),
        ("Bloc moteur (deux fois le même)", "Berceau, vis sans fin imprimée et sa tige de 4 mm, molette, deux 6800, moteur 28BYJ-48", "TS-05, 19, 23, 31"),
        ("Panneau (bascule)", "Cadre du SOL10P, deux ferrures, secteur denté, deux bagues d'axe, capteur solaire", "TS-04, 21, 22, 24, 26, 27, 32"),
        ("Boîte de l'électronique (tourne en azimut)", "Deux consoles ; boîte étanche : batterie, régulateur, fusibles, convertisseur, cartes de commande sur leur support imprimé", "TS-08, 29, 30, 33 ; schéma électrique"),
        ("Trépied", "Celui du groupe ; ses trois barres sont rallongées par un plat en aluminium, pour écarter les pieds à 50 cm de l'axe", "TS-09"),
    ], [44, 88, 38])
    d.p("**Comment les efforts passent.** Chaque 608 ne retient le panneau que vers l'extérieur : à deux, ils le tiennent des deux côtés sans se contrarier. En azimut, le 6806 du haut porte le poids, celui du bas "
        "empêche la tête de se soulever ; leur écart de 32 mm reprend la poussée du vent, et le poids de la boîte, qui tire toujours la tête en arrière (2,8 N·m).")
    d.image(S.chaines(), 140, "Chaîne d'information (en bleu) et chaîne d'énergie (en orange).")
    d.h1("4. Les sous-ensembles en images")
    d.image(img("Images", "fourche_structure_eclatee.png"), 98, "La fourche éclatée. Des crêtes en V s'emboîtent dans des rainures : les pièces ne glissent pas, et les boulons les gardent emboîtées.")
    d.image(img("Images", "fourche_berceau_eclate.png"), 104, "Un bloc moteur éclaté. L'arbre du moteur entre directement dans la vis sans fin. Le même bloc sert aux deux axes et coulisse pour régler le jeu de la denture.")
    d.image(img("Images", "fourche_trepied_coupe.png"), 94, "La base serrée sur le trépied, en coupe. Le fond est posé sur la collerette ; deux vis M5 tirent le mors, qui serre le manchon contre le fond.")
    d.image(img("Images", "fourche_trepied_elargi.png"), 94, "Le trépied élargi, sans lest. Ses trois barres sont rallongées (plan TS-09) : les pieds passent de 23 à 50 cm de l'axe, à la même hauteur.")
    d.image(img("Images", "fourche_boite_eclatee.png"), 94, "La boîte de l'électronique et ses deux consoles, accrochées aux pieds des bras. Elle est derrière le panneau, toujours à l'ombre.")
    d.image(img("Images", "fourche_boite_ouverte.png"), 94, "La même, sans son couvercle : batterie debout à gauche, régulateur au fond et plaque devant lui, dans son support, à droite.")
    d.h1("5. Les choix et leurs raisons")
    d.h2("5.1. Mécanique")
    d.tableau(["Question", "Solutions comparées", "Choix", "Pourquoi"], [
        ("Porter le panneau", "Mât central ; fourche", "Fourche", "Première étude, sur un mât : centre de gravité à 56 mm de l'axe, 0,93 N·m rien que pour le poids, et un 28BYJ-48 n'en donnait que 0,50. Avec la fourche, il est à 0,2 mm"),
        ("Réduire", "Engrenages ; courroie ; vis sans fin", "Vis sans fin, 132 : 1", "Tout le rapport en un étage, et la vis bloque la roue même sans courant. Des engrenages iraient aussi, en deux étages (52 : 1) : même couple, 2,5 fois plus vite. Mais seul le petit réducteur du moteur retiendrait alors le panneau, et il faudrait plus de pièces"),
        ("La vis", "Tige d'acier ; imprimée", "Imprimée, avec une tige en métal de 4 mm en son cœur", "Une tige d'acier, ses bagues et ses accouplements coûtent bien plus cher. En échange, elle frotte un peu plus : 15 % de marge en moins. La tige, un rond en acier ordinaire, l'empêche de plier, et l'arbre du moteur entre directement dans son bout"),
        ("La roue", "Dents droites ; hélicoïdales ; creusées autour de la vis", "132 dents hélicoïdales au pas de 3 mm", "Inclinées comme le filet, elles sont touchées deux fois plus que des dents droites. Des dents creusées demanderaient une roue en face de la vis à 0,2 mm près ; celles-ci acceptent 2 mm"),
        ("Pivot d'azimut", "Un 6202 ; deux 6806", "Deux 6806", "32 mm d'écart contre le basculement : la boîte tire toujours du même côté, et le vent s'y ajoute"),
        ("L'électronique", "Boîte au pied du trépied ; boîte derrière le panneau", "Derrière le panneau", "Aucun câble ne traverse l'axe d'azimut, l'électronique est à l'ombre, tout se transporte d'un bloc. En échange, 2,8 kg de plus en hauteur : un trépied plus large, et un tracker à rentrer au-dessus de 40 km/h de vent"),
        ("Tenir debout", "8 kg de sable sous la colonne ; planche sous les pieds ; barres rallongées", "Barres rallongées, sans lest", "Le trépied tient le même vent qu'avec 8 kg de sable, et rien n'est à porter en plus. Il faut un mètre de plat en aluminium et douze vis M5 ; les rivets restent en place, et il se replie toujours"),
        ("Pivot d'élévation", "Un ou deux 608", "Deux 608, symétriques", "Recommandé par le cahier des charges ; le même palier des deux côtés"),
        ("Assemblage", "Beaucoup de boulons qui pincent ; des formes qui s'emboîtent", "Crêtes en V, crochets et rails, tenus par peu de boulons", "La forme bloque, les boulons gardent emboîté : 50 vis au lieu de 95, sans perdre en rigidité (note de calcul, § 6.7). Aucun insert : que des écrous ordinaires"),
        ("Tenir sur le trépied", "Vis dans le trou central ; serrage autour du manchon", "Serrage, deux vis M5", "Le manchon du trépied est relevé sur photos : ce serrage accepte quelques dixièmes d'écart et ne dépend d'aucun filetage. La tête est posée sur la collerette, sans rotule entre les deux"),
        ("Matière", "PLA ; PETG ; ASA", "PETG clair", "Autorisé dehors, et s'imprime sans caisson chauffé, même pour des pièces de 200 mm (justification DFAM, § 1)"),
        ("Moteurs", "5 V ; 12 V", "12 V", "Même couple, moins de courant, branchés directement sur la batterie"),
    ], [25, 36, 30, 79])
    d.h2("5.2. Savoir où est le panneau")
    d.p("Un moteur pas à pas tourne par petits pas toujours égaux. Si on connaît le point de départ, il suffit de compter les pas pour savoir où est l'axe. C'est ce que fait l'ESP32-C3 ; il manque seulement "
        "le point de départ, donné par un capteur sur chaque axe.")
    d.image(S.position(), 160, "Les deux façons de connaître la position d'un axe.")
    d.tableau(["", "Comptage et origines (retenu)", "AS5600 (demandé)"], [
        ("Finesse", "0,0007° par demi-pas", "0,09° par position"),
        ("Après une coupure", "La dernière position est en mémoire ; les origines sont recherchées à la mise sous tension", "Position lue tout de suite"),
        ("Si le moteur perd des pas", "L'écart se voit le soir, au passage sur l'origine ; au-delà de 0,5°, le programme prévient, et s'arrête si cela recommence", "Position toujours juste"),
        ("Montage", "Un micro-rupteur, un aimant et un capteur Hall, réglés à la main", "Un aimant et une carte en face, au bout de chaque axe, à 0,5 mm près"),
        ("Réglage", "Aucun ; le programme apprend aussi comment la base est posée", "Zéro à régler sur chaque axe"),
    ], [32, 73, 65])
    d.h1("6. Écarts au cahier des charges, à faire valider")
    d.p("L'architecture et les achats se décident avec l'enseignant. Chaque ligne demande une réponse. Les trois premières vont ensemble : elles dépendent du choix de l'embase.")
    d.tableau(["Nº", "Demandé", "Dans la conception actuelle", "Raison", "Si c'est refusé", "Accepté ?"], [(str(i + 1), *e, "oui  ☐\nnon  ☐") for i, e in enumerate(ECARTS)], [7, 29, 38, 40, 39, 17], taille=7.8, centre=(0, 5))
    d.signatures("Pour le groupe", "L'enseignant", hauteur=16, titre="Visa du § 6")
    d.h1("7. Amélioration prévue pour la V2 : viser aussi le sud")
    d.p("La tête décrite ici est la **V1**. Son azimut s'arrête à ± 168° du nord : il ne peut pas viser **24° autour du sud**. De fin novembre à mi-janvier, le Soleil de midi passe là, et la tête doit faire le tour par le nord. "
        "On l'accepte pour la V1 : la production n'en souffre pas (0,01 % sur l'année), et la soutenance de mai n'est pas concernée.",
        "**La V2 devra résoudre ce point**, avec deux changements : donner à l'azimut un peu plus d'un tour (385° au lieu de 336°), et partir un peu avant midi quand le Soleil frôle le zénith. "
        "C'est devenu simple : plus aucun câble ne traverse l'axe, il suffit d'enlever l'ergot de la couronne et de changer les limites du programme. En simulation, le pire écart de l'année passe de 10,7° à 1,3° (note de calcul, § 8).")
    d.h1("8. Livrables")
    d.tableau(["Livrable demandé", "Où il est", "Ce qu'il reste à faire"], [
        ("Dossier de conception", "Ce document", "Noms du groupe, décisions du § 6"),
        ("Note de calcul", "Note_de_calcul", "La reprendre avec les moteurs mesurés (essai 1)"),
        ("Simulation SolidWorks", "Remplacée par une étude CalculiX : note de calcul, § 6.2", "La faire accepter : écart 14 du § 6"),
        ("Justification DFAM", "Justification_DFAM", "Imprimer l'éprouvette et remplir la fiche des coupons"),
        ("Fichiers SolidWorks", "Pièces paramétrées, et assemblage avec ses deux rotations (Tracker_Complet.SLDASM), dans « Cas Terrestre (démonstration)/Fichiers SolidWorks (macro)/Pieces SolidWorks »", "Rendre ce dossier entier, sans séparer les fichiers"),
        ("Plans et nomenclature", "Plans_et_nomenclature.pdf (34 feuilles A3)", "Noms et visas dans les cartouches"),
        ("Fiches d'interface", "Fiches_interface", "Mesurer les articles reçus, puis signer à trois équipes"),
        ("Contrôle dimensionnel", "Controle_et_essais, § 2", "Imprimer, mesurer, remplir"),
        ("Maquette et essais", "Controle_et_essais, § 3", "Fabriquer, essayer, remplir"),
        ("Rapport de synthèse, soutenance", "—", "À rédiger une fois les essais faits"),
    ], [42, 70, 58])
    return d.fermer()


# ---------------------------------------------------------------------------
# 2. NOTE DE CALCUL

def calcul(c):
    d = Document(SORTIE, "Note_de_calcul", "Note de calcul", INDICE)
    m = c.marge
    e, a = (lambda v: m["élévation", v]), (lambda v: m["azimut", v])
    pv5, pv20 = c.pv["structure, 5 m/s", "moyeu"], c.pv["structure, 20 m/s", "moyeu"]
    mp5, mp20 = c.pv["moyeu seul, 5 m/s", "moyeu"], c.pv["moyeu seul, 20 m/s", "moyeu"]
    d.h1("1. Résultats")
    d.tableau(["Critère du cahier des charges", "Demandé", "Calculé", "Tenu ?"], [
        ("Marge des moteurs à 5 m/s", "≥ 2", f"{marge(e(5)['marge_mediane'])} en élévation, {marge(a(5)['marge_mediane'])} en azimut ; {marge(a(5)['marge_1_sur_100'])} dans le cas le plus faible sur 100", "oui, en cas courant"),
        ("Maintien moteur coupé", "à justifier", "Le réducteur retient 34 mN·m ; à 20 m/s, il n'en reçoit que 12 en élévation et 21 en azimut", "oui"),
        ("Résistance, poids et vent de 5 m/s", "coefficient ≥ 2", f"{fr(c.coef5, 0)} au point le plus faible (moyeu)", "oui"),
        ("Déformation visible", "aucune", f"L'axe d'élévation bouge de {fr(pv5['deplacement_mm'], 1)} mm, dont {fr(c.sous_le_poids, 1)} dû au poids de la boîte, en permanence", "oui"),
        ("Basculement à 5 m/s, dans toutes les positions", "aucun", "Coefficient de 4,5 au moins, sans lest, pieds à 50 cm de l'axe", "oui"),
        ("Tenue de la tête sur le trépied", "—", "Coefficient de 2,3 à 5 m/s, plastique tassé ; la base ne tourne qu'à partir de 4,2 N·m", "oui"),
        ("Écart de pointage", "≤ 5°", "0,3° le plus souvent ; 11° au pire autour de midi, 51 jours par an", "non, ces midis-là"),
    ], [48, 26, 74, 22], centre=(1, 3))
    d.encadre("Tout est calculé, rien n'est encore mesuré. Les deux données les moins sûres sont le frottement de la vis sans fin sur la roue, toutes deux en PETG, et le couple réel de chaque moteur : les essais 1 et 4 les mesurent, avant d'imprimer le reste de la tête.")
    d.h1("2. Données et hypothèses")
    d.tableau(["Donnée", "Valeur", "Origine"], [
        ("Couple du 28BYJ-48 de 12 V, à 120 demi-pas par seconde", "34,3 mN·m au moins", "Fiche technique ; à vérifier sur chaque moteur"),
        ("Réducteur du moteur", "63,68 : 1, soit 4076 demi-pas par tour", "Fiche technique"),
        ("Couple que le moteur retient, coupé", "34 mN·m au moins (350 gf·cm)", "Fiche technique"),
        ("Panneau SOL10P", "1,16 kg ; 356 × 253 × 30 mm", "Pesé ; fiche du fabricant"),
        ("Boîte de l'électronique garnie", "2,8 kg, dont 1,9 pour la batterie", "Fiche de la batterie ; le reste est estimé : à peser"),
        ("Masses et centres de gravité", "§ 3.2", "Volumes de la CAO, pièces imprimées à leur masse tranchée"),
        ("Frottement PETG sur PETG, graissé", "0,12 à 0,40 ; le plus probable 0,22", "Essais publiés sur des matières proches : hypothèse"),
        ("Résistance du PETG imprimé", "45 MPa dans les couches ; 16 MPa en travers", "Fiches de fabricants, éprouvettes imprimées"),
        ("Raideur du PETG imprimé", "1900 MPa ; coefficient de Poisson 0,38", "Valeurs courantes : hypothèse"),
        ("Air", "1,2 kg/m³ ; coefficient de force 1,2 pour une plaque de face, jusqu'à 1,7 de biais", "Valeurs usuelles"),
    ], [60, 56, 54])
    d.h1("3. Efforts à vaincre")
    d.h2("3.1. Le vent")
    d.p("Un vent de vitesse v pousse le panneau, face à lui, avec une force :")
    d.formule(f"F = ½ · ρ · Cx · S · v² = 0,5 × 1,2 × 1,2 × {fr(c.s, 4)} × v²")
    d.tableau(["Vent", "5 m/s (cahier des charges)", "8 m/s (limite de suivi)", "10 m/s", "20 m/s (tracker rentré)"],
              [("Force sur le panneau", *(f"{fr(c.vent(v), 1 if v > 5 else 2)} N" for v in (5, 8, 10, 20))),
               ("Couple à l'axe d'élévation", *(f"{fr(VM.VENT_10['élévation'] * (v / 10) ** 2)} N·m" for v in (5, 8, 10, 20))),
               ("Couple à l'axe d'azimut", *(f"{fr(VM.VENT_10['azimut'] * (v / 10) ** 2)} N·m" for v in (5, 8, 10, 20)))], [38, 36, 32, 26, 38], centre=(1, 2, 3, 4))
    d.p(f"Le cahier des charges annonçait 1,7 N environ : on retrouve {fr(c.vent(5))} N. Cette force ne passe pas toujours par le centre. En vent oblique, le point où elle s'applique se décale de 5 à 8 cm : c'est ce qui fait tourner "
        "les axes. À 10 m/s, cela donne 0,35 N·m en élévation (plus 0,03 parce que l'axe est à 8 mm du plan du panneau) et 0,65 N·m en azimut, dont 0,15 pour la boîte de l'électronique, qui prend le vent à 9 cm de l'axe. Ces couples varient comme v².")
    d.h2("3.2. Le balourd")
    d.tableau(["Ensemble", "Masse", "Centre de gravité"], [
        ("Ce qui bascule : panneau, ferrures, secteur, capteur", "1,35 kg", "à 0,2 mm de l'axe d'élévation"),
        ("Boîte de l'électronique, ses consoles et leurs vis", "2,98 kg", "à 9 cm derrière l'axe d'azimut"),
        ("Structure : bras, potence, éclisse, moyeu, paliers, visserie", "0,94 kg", ""),
        ("Deux blocs moteurs", "2 × 0,12 kg", ""),
        ("Base fixe : fond, mors, socle, couronne, 6806", "0,34 kg", ""),
        ("**Tête complète**", "**5,86 kg**", "à 48 mm de l'axe d'azimut, du côté de la boîte"),
    ], [92, 26, 52], centre=(1,))
    d.p("Le balourd est le couple du poids quand le centre de gravité n'est pas sur l'axe :")
    d.formule("C = m · g · d = 1,35 × 9,81 × 0,0002 = 0,003 N·m   (et 0,04 N·m si l'impression le décale de 3 mm)")
    d.p("**La boîte ne charge pas le moteur d'élévation** : elle n'est pas sur ce qui bascule. En azimut, l'axe est vertical : son poids ne demande un couple que si le trépied penche (§ 3.3). Il passe par les deux 6806, puis par la base.")
    d.h2("3.3. Les frottements et les câbles")
    d.p("Roulements 608 : 0,001 à 0,004 N·m. Roulements 6806, avec tout ce poids : 0,02 à 0,08 N·m. Câbles souples qui se plient : 0 à 0,05 N·m en élévation ; 0 à 0,08 en azimut, gardés par prudence, car plus aucun câble ne traverse cet axe.",
        "**Le trépied doit être de niveau.** S'il penche, le moteur d'azimut doit remonter la boîte :")
    d.formule("C = 6,0 × 9,81 × 0,048 × sin θ = 0,07 N·m à 1,5°,   0,15 N·m à 3°, la limite retenue")
    d.p("(6,0 kg : ce qui tourne, pièces imprimées comptées pleines, par prudence.)")
    d.h2("3.4. Couple nécessaire sur chaque axe")
    ligne = lambda t, x, y: (t, x, y)
    d.tableau(["À 5 m/s, cas courant (N·m)", "Élévation", "Azimut"], [
        ligne("Balourd (centre de gravité à 2 mm) ; trépied penché de 1,5°", "0,028", "0,074"), ligne("Câbles", "0,025", "0,040"), ligne("Roulements", "0,002", "0,047"), ligne("Vent", "0,095", "0,130"),
        ligne("**Total**", f"**{fr(e(5)['necessaire_median'], 3)}**", f"**{fr(a(5)['necessaire_median'], 3)}**")], [90, 40, 40], centre=(1, 2), pale=(4,))
    d.h1("4. Réduction et couple disponible")
    d.p("La vis avance d'un filet par tour et fait tourner la roue d'une dent : avec 132 dents, le rapport est de **132 : 1**. Les dents sont hélicoïdales, inclinées de 6,4° à droite comme le filet. La pente du filet et le rendement s'en déduisent :")
    d.formule("tan γ = pas / (2π · r) = 3 / (2π × 4,25) = 0,112   soit   γ = 6,4°")
    d.formule("η = tan γ · (cos α – μ · tan γ) / (μ + cos α · tan γ) = 0,31   pour μ = 0,22 et α = 25°")
    d.p("Les flancs du filet sont inclinés de 25°, et non de 15° comme sur une tige trapézoïdale en acier : imprimée debout, la vis ne laisse ainsi aucun cordon dans le vide.")
    d.p("**Moteur.** La fiche garantit 34,3 mN·m à 12 V. En service, la batterie donne 12,6 V, la puce ULN2003A en perd 0,9 V et la bobine chauffe : il reste 27 mN·m, dont 1,7 perdu dans les roulements de la vis. À la roue, avec le frottement moyen des tirages, 0,25 (η = 0,28) :")
    d.formule("C = (27,1 – 1,7) × 10⁻³ × 132 × 0,283 = 0,95 N·m")
    d.p("**Vitesse.** À 167 demi-pas par seconde, le panneau tourne à 167 / 4076 / 132 × 360 = **0,112°/s** : 90° en 13 minutes. Un demi-pas fait 0,0007°. C'est lent, mais le Soleil ne fait que 0,004°/s.")
    d.h2("Marges")
    d.tableau(["Vent", "Élévation : nécessaire", "marge", "1 cas sur 100", "Azimut : nécessaire", "marge", "1 cas sur 100"],
              [(("sans vent" if v == 0 else f"{v} m/s"), f"{fr(e(v)['necessaire_median'])} N·m", marge(e(v)["marge_mediane"]), marge(e(v)["marge_1_sur_100"]), f"{fr(a(v)['necessaire_median'])} N·m", marge(a(v)["marge_mediane"]),
                marge(a(v)["marge_1_sur_100"])) for v in (0, 5, 8, 10)], [22, 30, 18, 24, 30, 18, 24], centre=(1, 2, 3, 4, 5, 6), pale=(1,))
    d.p("Ces marges viennent de 200 000 tirages au hasard de toutes les incertitudes à la fois : batterie de 11,5 à 13,8 V, moteur de 25 à 45 mN·m, frottement, câbles, centre de gravité décalé, trépied penché jusqu'à 3°, vent plus ou moins fort. « 1 cas sur 100 » est le "
        "plus défavorable sur cent. **Sans graisse, la marge de l'azimut tombe à ×1,3**, et il décroche dans 24 cas sur 100 : graisser les vis sans fin est obligatoire. "
        "À 8 m/s, l'azimut décroche encore dans 3 cas sur 100 : la tête perd des pas, le programme le voit et refait ses origines.",
        "**Vérification en mouvement.** Une simulation dans le temps (« simulation_moteurs.py » : vrai programme, bobines, rotor, jeu, frottement, inertie, rafales), réglée sur des essais publiés du 28BYJ-48, retrouve ces marges à 5 m/s : ×7,0 (×2,6) en élévation, ×3,5 (×1,5) en azimut. "
        "Sur 10 000 têtes tirées au hasard par axe, avec 5 m/s de vent contre, **aucune n'est restée bloquée**. Le moteur ne force sans rien faire tourner que si les dents sont montées sans jeu ou la vis pincée : l'essai 4, à la ficelle et sans moteur, le détecte.")
    d.image(img("Calculs", "vent.png"), 136, "Couple disponible et couple nécessaire selon le vent. Les bandes couvrent 98 cas sur 100.")
    d.h1("5. Maintien moteur coupé")
    d.p("Le programme coupe les moteurs entre deux corrections. Deux choses retiennent alors le panneau :")
    d.puces("**La vis.** Elle ne peut pas être entraînée par la roue dès que μ > tan γ · cos α = 0,10. Avec une graisse ordinaire (0,22), elle bloque.",
            "**Le moteur.** Même si le frottement était nul, le couple qui remonte jusqu'à lui serait divisé par 132. À 20 m/s, la roue pousse 1,56 N·m en élévation, soit 12 mN·m à l'arbre, et 2,8 en azimut, soit 21 ; le moteur coupé en retient au moins 34. Coefficients : **2,9** et **1,6**.")
    d.h1("6. Résistance des pièces")
    d.p("Le PETG imprimé tient 45 MPa quand on tire dans le plan des couches, mais 16 MPa seulement quand on les écarte. Les deux sont vérifiés partout. Une pièce remplie à 40 % est calculée comme elle est imprimée : une paroi pleine de 1,8 mm et un cœur "
        "cinq fois plus souple.")
    d.h2("6.1. Poids et vent de 5 m/s : toute la structure")
    d.p("Le poids de la boîte s'exerce sur les pieds des bras, là où ses consoles sont accrochées. Le vent pousse le panneau vers l'arrière, du même côté : c'est le cas le plus dur.")
    noms = ["moyeu", "bras droit", "éclisse", "bras gauche", "potence", "berceau d'élévation", "palier droit"]
    d.tableau(["Pièce", "Contrainte à 5 m/s", "en travers des couches", "Coefficient", "Contrainte à 20 m/s", "en travers des couches", "Coefficient"],
              [(n[0].upper() + n[1:], *(x for v in (5, 20) for q in [c.pv[f"structure, {v} m/s", n]] for x in (f"{fr(q['von_mises_MPa'])} MPa", f"{fr(q['en_travers_des_couches_MPa'])} MPa",
                                                                                              fr(min(q["securite"], q["securite_en_travers"]), 0 if v == 5 else 1)))) for n in noms],
              [34, 25, 24, 19, 25, 24, 19], centre=(1, 2, 3, 4, 5, 6), pale=(0,))
    d.p(f"À 5 m/s, la pièce la plus chargée travaille **{fr(c.coef5, 0)} fois** en dessous de sa limite. À 20 m/s (72 km/h), le coefficient reste de {fr(pv20['securite_en_travers'], 1)}, mais le trépied aurait basculé bien avant (§ 7). "
        f"Le poids de la boîte compte plus que le vent. L'axe d'élévation bouge de {fr(pv5['deplacement_mm'], 1)} mm à 5 m/s, dont {fr(c.sous_le_poids, 1)} en permanence ; on règle les origines avec la boîte en place.")
    d.p(f"**Vérification à la main.** Au ras de la bride, le tube du moyeu (Ø29,95, percé d'un trou de Ø8,4) a un moment quadratique de {fr(c.i_tube / 1000, 1)} × 10³ mm⁴ et reçoit {fr(c.tube[5][0], 2)} N·m à 5 m/s : {fr(c.tube[5][1], 1)} MPa de traction. "
        f"Les éléments finis trouvent {fr(mp5['en_travers_des_couches_MPa'], 1)} MPa au coin, où la contrainte se concentre : les deux calculs vont ensemble.")
    d.image(img("Calculs", "poids_et_vent.png"), 134, "Contraintes sous le poids et un vent de 5 m/s (éléments finis, CalculiX). La pièce la plus chargée est le moyeu, là où le tube rejoint la bride.")
    d.h2("6.2. L'étude statique de la pièce critique : le moyeu")
    d.p("Le cahier des charges demande une étude statique SolidWorks (poids et vent) d'une pièce critique. Le moyeu convient : c'est la plus chargée, et tout le poids et tout le vent passent par son tube. "
        "L'étude est faite avec **CalculiX**, un logiciel libre d'éléments finis, car la licence étudiante gratuite de SolidWorks ne comprend pas le module Simulation (écart 14 du dossier de conception). Voici ses réglages et ses résultats.")
    d.tableau(["Étape", "Réglage"], [
        ("Pièce", "« a_imprimer/Moyeu.step », plan TS-12 ; « Moyeu.SLDPRT », construite dans SolidWorks, est la même. L'ergot de butée sert de repère"),
        ("Matériau", "PETG imprimé, élastique linéaire isotrope : module 1900 MPa, Poisson 0,38. Deux limites : 45 MPa dans le plan des couches, et 16 MPa pour la traction le long du tube, car les couches y sont en travers"),
        ("Appuis", "Deux bandes du tube bloquées, larges de 7 mm, à la place des roulements 6806 : la première au bout du tube, la seconde de 32 à 39 mm du bout"),
        ("Poids", f"Charge distante sur la face plate de la bride (Ø95) : {fr(c.poids_moyeu, 1)} N, vers le tube, appliquée à 51,9 mm de l'axe du côté opposé à l'ergot, et à 8,2 mm sur le côté. C'est la boîte qui le décale ainsi"),
        ("Vent", "Charge distante sur la même face : 1,82 N à 5 m/s (29,1 N à 20 m/s), parallèle à la face, dirigée à l'opposé de l'ergot, à 217 mm au-dessus d'elle"),
        ("Maillage", "Tétraèdres à 10 nœuds, de 3 mm au plus"),
        ("Résultat à 5 m/s", f"von Mises maximal {fr(mp5['von_mises_MPa'], 1)} MPa ; traction le long du tube {fr(mp5['en_travers_des_couches_MPa'], 1)} MPa ; déplacement de la bride {fr(mp5['deplacement_mm'], 3)} mm. Coefficients : {fr(mp5['securite'], 1)} et {fr(mp5['securite_en_travers'], 1)}"),
        ("Résultat à 20 m/s", f"{fr(mp20['von_mises_MPa'], 1)} MPa ; {fr(mp20['en_travers_des_couches_MPa'], 1)} MPa ; {fr(mp20['deplacement_mm'], 3)} mm. Coefficients : {fr(mp20['securite'], 1)} et {fr(mp20['securite_en_travers'], 1)}"),
        ("Hypothèses FDM", "Pièce calculée pleine : le moyeu est imprimé à 100 %. Le boulon central M8 × 80, qui comprime les couches du tube, n'est pas compté : c'est prudent"),
    ], [40, 130])
    d.p(f"**Le coefficient demandé est de 2.** Le plus faible vaut {fr(mp5['securite_en_travers'], 1)} à 5 m/s, et encore {fr(mp20['securite_en_travers'], 1)} à 20 m/s. Avec des éléments de 2 mm, les contraintes maximales baissent de 4 à 10 % : ceux de 3 mm sont prudents.",
        "Ces réglages suffisent pour refaire l'étude dans SolidWorks. Un écart de 15 % entre les deux logiciels serait normal ; au-delà, revoir les appuis.")
    d.h2("6.3. Moteur bloqué, et arrivée sur une butée")
    d.p("Un moteur qui cale pousse bien plus que le vent. Chaque pièce a donc aussi été calculée avec un moteur bloqué à fond : un moteur courant (2,4 N·m à la roue ; jusqu'à 3,3 avec ses deux bobines alimentées, entre les deux colonnes), puis le plus fort imaginable (5,7 N·m : 45 mN·m, batterie à 14,4 V, deux bobines alimentées, graisse parfaite).")
    def bloque(l):
        """Contraintes et coefficients d'une pièce, moteur bloqué : le plus petit des deux, 45 MPa dans les couches et 16 en travers."""
        n, f, q = (float(l[k] or 0) for k in ("moteur_courant_bloque_MPa", "moteur_le_plus_fort_bloque_MPa", "en_travers_des_couches_MPa"))
        k = 1 / max(f / 45, q / 16)
        return l["piece"], f"{fr(n, 1)} MPa", fr(k * f / n, 1), f"{fr(f, 1)} MPa", f"{fr(q, 1)} MPa" if q else "—", fr(k, 1)
    d.tableau(["Pièce", "Moteur courant", "Coefficient", "Le plus fort imaginable", "en travers des couches", "Coefficient"], [bloque(l) for l in c.casse], [54, 25, 21, 27, 23, 20], centre=(1, 2, 3, 4, 5))
    d.p("Le coefficient est le plus petit des deux : 45 MPa dans les couches, 16 en travers.")
    d.p("**Un seul capteur d'origine par axe suffit-il ?** Oui. Le vrai programme a été essayé dans un simulateur avec une position volontairement fausse : 8° vers le haut en élévation, 10° de chaque côté en azimut. Chaque fois, la tête arrive sur la butée imprimée "
        "(94,5° et ± 170,6°), le moteur cale 15 à 33 secondes puis se coupe, et l'erreur est vue le soir même au passage sur l'origine. Le coefficient le plus faible est alors celui de la vis sans fin : 1,7 avec un moteur courant, 1,5 avec le plus fort imaginable.",
        "**La vis sans fin imprimée** est le maillon qu'on aurait pu craindre. Le calcul est prudent : ses deux bouts pivotent librement dans leurs roulements, et la tige en métal de 4 mm glissée en son cœur ne la soutient qu'une fois son jeu rattrapé. Moteur bloqué, elle travaille à 10 MPa, 11 dans le cas extrême, pour 16 admis en travers des couches, et plie de 0,5 mm. Sans la tige, elle monterait à 29 MPa et casserait : la tige est indispensable.")
    d.h2("6.4. La base serrée sur le trépied")
    d.p("Le fond est posé sur la collerette du trépied. Deux vis M5 tirent le mors et serrent le manchon entre les deux pièces, avec 500 N chacune (0,5 N·m). "
        "Les deux pièces sont imprimées pleines. Le calcul ne compte pas l'aide de la collerette : c'est prudent.")
    noms_cas = {"serrage": "Serrage seul", "rafale, dans l'axe des boulons, serrage compris": "Rafale de 13,5 m/s, dans l'axe des vis", "rafale, en travers, serrage compris": "Rafale de 13,5 m/s, en travers",
                "moteur courant bloqué, serrage compris": "Moteur courant bloqué", "moteur le plus fort bloqué, serrage compris": "Moteur le plus fort bloqué"}
    val = {(l["calcul"], l["piece"]): l for l in c.base}
    d.tableau(["Cas (serrage compris)", "Fond", "en travers des couches", "Mors", "en travers des couches", "Coefficient le plus faible"],
              [(t, *(f"{fr(float(val[k, q][x]), 1)} MPa" for q in ("fond", "mors") for x in ("von_mises_MPa", "en_travers_des_couches_MPa")),
                fr(min(float(val[k, q][x]) for q in ("fond", "mors") for x in ("securite", "securite_en_travers")), 1)) for k, t in noms_cas.items()], [50, 22, 28, 22, 28, 20], centre=(1, 2, 3, 4, 5))
    d.p("**Glissement.** Une bande de papier de verre fin est collée dans le fond et dans le mors (frottement de 0,4). Le plastique se tasse : on ne compte que la moitié du serrage, 250 N par vis. La base tourne alors à partir de 0,4 × 1000 × 0,0104 = **4,2 N·m**. "
        "Le vent de 5 m/s en demande 0,2 ; un moteur courant bloqué, 2,4 à 3,3 : elle ne bouge pas. Avec le moteur le plus fort imaginable (5,7 N·m), elle glisserait avant de casser. Sans papier de verre, elle tournerait dès 2,1 N·m : il n'est pas facultatif.",
        "**Basculement de la tête sur le trépied.** Pour la décoller de la collerette, il faut 9,0 N·m. Le poids de la boîte en donne 2,8 à lui seul (coefficient de 3,2). Avec le vent sévère du § 7, dans toutes les positions, on arrive à 3,9 à 5 m/s (coefficient de 2,3) et 5,6 à 8 m/s (1,6). "
        "Il faut 43 km/h pour la décoller : le trépied bascule avant, à 38.",
        "**Ce qui reste à vérifier.** Le plastique du manchon n'est pas connu ; il travaille à 17 MPa environ, 22 dans la rafale. Ne pas serrer plus que prévu, resserrer après une journée puis chaque semaine (la boîte tire toujours dessus), et faire l'essai 8 avant de monter la tête.")
    d.h2("6.5. Roulements")
    d.tableau(["Roulement", "Effort à 5 m/s", "Pire cas", "Charge statique admise"], [
        ("6806, azimut", f"{fr(c.roulement[5], 0)} N", f"{fr(c.roulement[20], 0)} N (vent de 20 m/s)", "2 900 N"),
        ("608, élévation", "7 N", "45 N (moteur bloqué, poids compris)", "1 370 N"),
        ("6800, poussée de la vis", "2 à 5 N", "38 N (moteur bloqué), 90 N avec le plus fort", "585 N, dont la moitié en poussée"),
    ], [44, 32, 56, 38], centre=(1, 2, 3))
    d.p("Charges admises : valeurs courantes des catalogues pour ces dimensions. Les roulements sont choisis pour leur taille, pas pour leur force : à 5 m/s, ils travaillent à moins d'un vingtième de ce qu'ils tiennent, même les 6806, qui portent la boîte.")
    d.h2("6.6. La boîte et ses consoles")
    d.p("Les deux consoles sont accrochées aux pieds des bras, retenues par une vis M5 chacune, et portent la boîte par dessous et par derrière. La boîte du commerce est comptée comme un plastique mou (1000 MPa).")
    quoi = {"son poids": "Son poids", "5 kg poussés en haut, vers le panneau": "5 kg poussés sur le haut, vers le panneau", "5 kg tirés en haut, vers l'arrière": "5 kg tirés sur le haut, vers l'arrière",
            "5 kg poussés en haut, de côté": "5 kg poussés sur le haut, de côté", "10 kg posés dessus": "10 kg posés dessus"}
    d.tableau(["Effort", "Consoles", "en travers des couches", "Coefficient", "Le haut de la boîte bouge de"],
              [(quoi[l["effort"]], f"{fr(l['consoles_MPa'], 1)} MPa", f"{fr(l['consoles_en_travers_des_couches_MPa'], 1)} MPa", fr(min(45 / float(l["consoles_MPa"]), 16 / float(l["consoles_en_travers_des_couches_MPa"])), 1), f"{fr(l['haut_de_la_boite_mm'], 1)} mm") for l in c.boite],
              [62, 24, 32, 22, 30], centre=(1, 2, 3, 4))
    d.p("Même avec 10 kg posés dessus par erreur, rien ne casse : la structure monte à 7,3 MPa en travers des couches, pièce la plus chargée : moyeu (coefficient de 2,2).")
    d.h2("6.7. Moitié moins de vis : la tête est-elle aussi rigide ?")
    d.p("La version précédente avait 95 vis et des vis sans fin en acier ; celle-ci en a 50. Les deux ont été calculées de la même façon, avec les mêmes efforts :")
    centre = lambda k: " et ".join(dict.fromkeys(fr(float(l[k]), 1) for l in c.joint.values())) + " mm"          # deux sens de poussée ; une seule valeur si elles sont égales
    d.tableau(["", "95 vis", "50 vis"], [
        ("5 kg poussés sur le haut d'un bras : il plie de", "7,0 mm", "7,1 mm"),
        ("Le centre seul, en laissant les pièces glisser et s'écarter, serrage à moitié perdu", centre("version_precedente_mm"), centre("joint_seul_mm")),
        ("Vent de 20 m/s : l'axe bouge de", "4,0 mm", "3,5 mm"),
        ("10 kg posés sur la boîte : le haut de la boîte bouge de", "8,7 mm", f"{fr(float(c.boite[-1]['haut_de_la_boite_mm']), 1)} mm"),
        ("La pièce la plus chargée entre ses couches (limite 16 MPa)", "11,7 MPa", "7,3 MPa"),
        ("Moteur courant bloqué, la dent la plus chargée (limite 45 MPa)", "19 MPa", f"{fr(float(c.casse[0]['moteur_courant_bloque_MPa']), 0)} MPa")], [104, 33, 33], centre=(1, 2))
    d.p("Ce n'est pas le nombre de vis qui fait la rigidité, c'est ce qu'elles serrent. Des crêtes en V empêchent les pièces de glisser, l'éclisse et le moyeu sont pleins et plus épais, et un seul boulon M8 traverse le centre. "
        "Chaque groupe de vis de la tête tient au moins 2,8 fois l'effort le plus dur qu'il puisse recevoir, en ne comptant que la moitié du serrage (verification_visserie.py).")
    d.h1("7. Stabilité au basculement")
    d.image(S.basculement(), 112, "Équilibre du trépied élargi, sans lest, dans la position la plus défavorable, avec le vent courant.")
    d.p("**Toutes les positions sont calculées** : 11 591, sur toute la course des deux axes, avec un vent venant de 72 directions. Le vent « courant » est celui d'une plaque plane en plein air : coefficient de force de 1,2 de face, jusqu'à 1,7 de biais. "
        "Le vent « sévère » suit la norme NF EN 1991-1-4 (§ 7.4.3, panneaux de signalisation) : coefficient de 1,8, force décalée d'un quart du panneau ; il est aussi incliné de 10°, avec 30 % de traînée en plus sur la tête et les jambes. "
        "Le tableau donne la pire de toutes les positions, sans aucun lest. Le coefficient est ce qui retient divisé par ce qui renverse.")
    x = lambda l, k, n=0: fr(float(c.debout[l, "courant"][k]), n) + " / " + fr(float(c.debout[l, "sévère"][k]), n)
    d.tableau(["Pieds à", "Pente de basculement", "À 5 m/s, coefficient courant / sévère", "Le même, sol penché de 3°", "Vent qui renverse, courant / sévère", "Panneau à plat, courant / sévère"],
              [(q, fr(float(c.debout[l, "courant"]["pente_limite_sans_vent_deg"]), 1) + "°", x(l, "coefficient_5_m_s", 1), x(l, "coefficient_5_m_s_pente_3_deg", 1), x(l, "vent_de_basculement_km_h") + " km/h", x(l, "vent_de_basculement_panneau_a_plat_km_h") + " km/h")
               for l, q in (("trépied d'origine", "23 cm (d'origine)"), ("trépied élargi", "**50 cm (élargi)**"))], [32, 25, 30, 25, 29, 29], centre=(1, 2, 3, 4, 5))
    d.image(img("Calculs", "stabilite_positions.png"), 126, "À gauche, le coefficient dans chaque position, à 5 m/s. À droite, le vent qui renverse, au pire azimut. Vent sévère.")
    d.p("**Avec les pieds d'origine, ce n'était pas sûr** : coefficient sous 1 dès que le sol penche de 3°. **À 50 cm, aucun lest n'est nécessaire** : 4,5 au moins à 5 m/s, et 1,7 à 8 m/s, la limite de suivi. Si toutes les estimations étaient fausses dans le mauvais sens "
        "(trépied de 0,6 kg, 6 cm plus haut, pieds à 47 cm), sur un sol penché de 3°, il resterait 2,9. Au-delà de 8 m/s, le panneau se met à plat, jusqu'à 40 km/h (coefficient de 1,5) ; plus haut, on rentre le tracker. "
        "Une main le renverse encore, en poussant 1,4 kg sur le haut du panneau. Poser 2 kg sur chaque pied double presque la marge.",
        "**Comment les pieds sont écartés.** Chacune des trois barres du trépied, une tôle en U renversé, est sciée au milieu et rallongée par un plat en aluminium calé dedans, tenu par quatre vis M5, deux de chaque côté (plan TS-09). Le dernier tube des jambes sort de 15 cm : la tête reste à la même hauteur.")
    k = lambda q, v, n=0: fr(float(c.trepied[q][v]), n)
    d.tableau(["Ce que le trépied porte", "Une barre tire", "Un verrou retient", "Tube le plus chargé", "Coefficient (110 MPa)"],
              [(n, k(q, "barre_tire_N") + " N", k(q, "un_clip_N") + " N", fr(max(float(c.trepied[q][m]) for m in ("tube_du_haut_MPa", "tube_du_bas_MPa")), 0) + " MPa", k(q, "securite", 1))
               for q, n in (("poids du tracker", "Le tracker, 5,9 kg"), ("vent de 5 m/s", "Avec le vent de 5 m/s"), ("vent de 40 km/h", "Avec un vent de 40 km/h"), ("10 kg posés sur la tête", "10 kg de plus sur la tête"))], [50, 28, 30, 32, 30], centre=(1, 2, 3, 4))
    d.p("Tubes comptés à 1 mm d'épaisseur. **Trois choses ne se calculent pas** : l'ouverture des articulations du haut (44° au lieu de 22°), leur solidité et celle des verrous. On scie donc une seule barre d'abord, "
        "puis on pose 12 kg sur la colonne pendant une nuit, tubes sortis (essai 8). La hauteur de la collerette (540 mm) et la masse du trépied (1,0 kg) sont estimées : à mesurer.")
    d.h1("8. Précision de pointage")
    d.tableau(["Source d'écart", "Valeur"], [
        ("Calcul de la position du Soleil, de 2026 à 2050", "0,02° au pire, comparé à l'algorithme de référence du NREL"),
        ("Une correction n'est faite qu'à partir de", "0,25°"), ("Jeu de la denture (0,30 mm) et jeu en long de la vis (0,4 mm)", "0,65° au panneau en tout ; les photodiodes voient où il est vraiment"), ("Un demi-pas du moteur", "0,0007°"),
        ("Poids de la boîte, qui fait pencher la tête", "0,5° environ, en permanence : l'origine d'élévation se règle avec la boîte en place, le programme apprend le reste"),
        ("Trépied mal orienté ou pas de niveau", "Appris par le programme dès le premier rayon de soleil ; ensuite, le calcul seul reste juste à 3° près quand un nuage passe"),
        ("**Écart total, en simulation**", "**0,3° le plus souvent ; 4,7° au pire les jours où le Soleil frôle le zénith, hors midi d'été (11°, ci-dessous)**"),
    ], [70, 100])
    d.h2("L'exception : midi, en été")
    d.image(S.midi(), 128, "Le 21 décembre. À gauche, le ciel vu de dessus, zénith au centre. À droite, l'écart de pointage : programme actuel, et demi-tour commencé en avance.")
    d.p("**Pourquoi.** De fin novembre à mi-janvier, le Soleil de midi passe au sud du zénith (à 2,5° le 21 décembre). Or l'azimut ne fait pas un tour complet : ses butées l'arrêtent 12° avant le sud, de chaque côté. "
        "Le Soleil traverse cette zone en quelques minutes ; la tête, elle, doit repasser par le nord, 270° environ. À 0,112°/s, cela prend 40 minutes. Pendant ce temps, l'écart monte jusqu'à 11° ; il dépasse 5° pendant 29 minutes au plus.",
        "**Conséquence.** 51 jours par an sont touchés, du 26 novembre au 16 janvier à un jour près. L'énergie perdue est négligeable (0,1 % ces jours-là), mais la limite de 5° est dépassée. La soutenance de mai n'est pas concernée : le Soleil passe alors au nord, à 50° de hauteur.",
        "**Décision.** La V1 garde ce comportement. La V2 devra viser aussi le sud, avec deux changements : une course de **385°** au lieu de 336° (il suffit d'enlever l'ergot de la couronne : plus aucun câble ne traverse l'axe), "
        "et un départ un peu avant midi, car près du zénith le Soleil change de côté plus vite que la tête.")
    d.tableau(["Sur un an, en simulation", "Pire écart", "Jours à plus de 5°"], [
        ("V1", "10,7°", "51"), ("Course de 385° seule", "4,4°", "0"), ("Départ avant midi seul, sans toucher à la mécanique", "3,4°", "0"), ("**Les deux ensemble (V2)**", "**1,3°**", "**0**")], [100, 35, 35], centre=(1, 2))
    d.h1("9. D'où viennent les calculs (dossier « scripts »)")
    d.tableau(["Calcul", "Programme", "Calcul", "Programme"], [
        ("Couples, marges, balourd ; moteurs en mouvement", "verification_moteurs.py ; simulation_moteurs.py", "**Moteur bloqué, butées, boîte**", "verification_casse.py"),
        ("Poids et vent, moyeu seul", "dossier_l3/poids_et_vent.py", "**Basculement**", "verification_positions.py"),
        ("Base serrée sur le trépied", "verification_base.py", "**Soleil, arrivée sur les butées**", "essai_programme_heltec.py"),
        ("Passage de midi", "dossier_l3/midi.py", "**Trépied élargi**", "verification_trepied.py"),
        ("Visserie, groupe par groupe", "verification_visserie.py", "**Centre de la tête, pièces qui glissent**", "verification_joint.py")], [40, 43, 46, 41])
    return d.fermer()


# ---------------------------------------------------------------------------
# 3. JUSTIFICATION DFAM

PIECES = [  # nom, dimensions du fichier STL (mm), remplissage, temps, masse (g, pour toutes), face posée, raison
    ("Bras droit", "150 × 200 × 40", "40 %", "16 h 35", 209, "Couché, sur le grand côté", "Le vent et le poids plient le bras dans le plan des couches"),
    ("Bras gauche", "140 × 200 × 40", "40 %", "15 h 10", 192, "Couché, sur le grand côté", "Le même que le droit, sans les trous du berceau"),
    ("Potence", "111 × 40 × 23", "100 %", "5 h 30", 103, "Sur le côté", "Le poids et le moteur la plient dans le plan des couches ; trous couchés en goutte"),
    ("Éclisse", "96 × 40 × 9", "100 %", "2 h 15", 39, "À plat, rainures dessous, bordure de 4 mm", "Plaque : elle est tirée dans le plan des couches"),
    ("Console de la boîte (2)", "126 × 103 × 30,5", "40 %", "2 × 5 h 05", 131, "Couchée sur la joue", "En miroir l'une de l'autre. Le poids de la boîte la plie dans le plan des couches"),
    ("Moyeu", "95 × 100 × 56", "100 %", "7 h 10", 133, "Bride en bas, tube vers le haut", "Les couches sont en travers du tube : le boulon central M8 les garde comprimées"),
    ("Bague du moyeu", "33 × 33 × 4,5", "100 %", "0 h 15", 5, "À plat", "Rondelle comprimée"),
    ("Socle", "62 × 62 × 53,5", "40 %", "5 h 50", 74, "Debout, ouverture en bas", "Logements de roulement bien ronds ; cône à 45° au lieu d'un support"),
    ("Fond du socle", "62 × 62 × 18", "100 %", "2 h 30", 36, "À l'envers, le toit sur le plateau", "Le serrage tire dans le plan des couches ; le logement du mors s'ouvre vers le haut"),
    ("Mors du trépied", "42 × 24 × 16", "100 %", "0 h 55", 14, "À l'envers, logements d'écrou vers le haut", "Le même effort que le fond, dans le plan des couches"),
    ("Couronne d'azimut", "128 × 128 × 16,5", "100 %", "7 h 15", 121, "À plat, dents dans le plan des couches", "Une dent travaille en flexion : ses couches ne doivent pas s'ouvrir"),
    ("Ferrure et secteur", "93 × 93 × 22,5", "100 %", "4 h 50", 81, "À plat, dents dans le plan des couches", "Porte le couple du moteur d'élévation"),
    ("Ferrure gauche", "39 × 44 × 12", "100 %", "1 h 15", 21, "À plat", "Porte la moitié du poids du panneau"),
    ("Vis sans fin (2)", "12 × 12 × 77", "100 %, couches de 0,12", "2 × 1 h 10", 12, "Debout, côté moteur en bas", "Filet lisse et rond, sans support ; une tige en métal plie à la place de ses couches"),
    ("Molette (2)", "23 × 23 × 11,5", "100 %", "2 × 0 h 20", 7, "Sur sa face extérieure", "Son filet intérieur monte droit, sans support ; elle se visse au bout de la vis"),
    ("Berceau (2)", "74 × 45 × 37,5", "40 %", "2 × 3 h 50", 93, "Les deux creux vers le haut", "Creux des roulements bien ronds, sans support"),
    ("Palier (2)", "78 × 52 × 36", "100 %", "2 × 3 h 20", 103, "Sur la face extérieure, logement vers le haut", "Le doigt de butée est poussé dans le plan des couches"),
    ("Bague d'axe (2)", "23 × 23 × 7,6", "100 %", "2 × 0 h 10", 3, "Sur la collerette", "Pièce comprimée"),
    ("Support du fin de course", "85 × 45 × 18", "40 %", "0 h 50", 10, "Sur la semelle, pions vers le haut", "Ne porte que le micro-rupteur"),
    ("Support de la plaque", "75 × 96 × 16", "40 %", "1 h 30", 21, "À plat", "Ne porte que la plaque électronique"),
    ("Capteur solaire, boîtier", "32 × 32 × 29", "100 %, noir", "1 h 20", 18, "Croix vers le haut", "Il doit être opaque : plein, en PETG noir"),
    ("Capteur solaire, équerre", "46 × 31 × 34", "40 %", "1 h 00", 12, "Rails vers le haut", "Ne porte que le capteur"),
]


def dfam(c):
    import croquis as K
    d = Document(SORTIE, "Justification_DFAM", "Justification DFAM", INDICE)
    d.p("Pourquoi chaque pièce est imprimée ainsi : matière, orientation, remplissage, parois et jeux. Les coupons d'essai (§ 6) restent à imprimer.")
    d.h1("1. Matière : PETG de couleur claire")
    d.tableau(["", "PLA", "PETG (retenu)", "ASA (recommandé)"], [
        ("Autorisé par le cahier des charges", "non, pour les pièces structurelles", "oui", "oui"),
        ("Se déforme sous charge vers", "55 °C", "70 °C", "95 °C"),
        ("Soleil et UV", "mauvais", "moyen : vieillit et jaunit", "bon"),
        ("Impression", "facile", "facile, à l'air libre", "caisson fermé et chaud, sinon les grandes pièces se décollent"),
        ("Résistance entre les couches", "moyenne", "bonne", "moyenne"),
    ], [48, 34, 42, 46], centre=(1, 2, 3))
    d.p("**Le PETG suffit ici.** La tête est un démonstrateur, sorti quelques jours, et ses contraintes sont faibles (note de calcul, § 6). Les bras font 200 mm : en ASA, sans caisson chauffé, ils se décolleraient du plateau. "
        "La teinte claire limite l'échauffement : au soleil, une surface sombre peut dépasser 60 °C. Seul le boîtier du capteur solaire est noir, et il ne porte rien.",
        "**Si le tracker devait rester dehors toute l'année**, les mêmes fichiers s'imprimeraient en ASA, après une nouvelle éprouvette : ce plastique se rétracte plus, les jeux changent.")
    d.p("Les températures sont celles des fiches de fabricants, sous faible charge. Elles changent d'une marque à l'autre.")
    d.h1("2. Réglages communs")
    d.tableau(["Réglage", "Valeur", "Pourquoi"], [
        ("Buse, couche", "0,4 mm ; 0,2 mm, et 0,12 mm pour les vis sans fin", "Le réglage le plus courant : facile à refaire au FabLab. Les couches fines donnent un filet plus lisse"),
        ("Périmètres", "4, soit 1,8 mm de peau pleine", "Une pièce pliée travaille surtout en surface ; et 1,6 mm au moins est demandé"),
        ("Couches pleines", "5 dessus, 4 dessous", "1,0 et 0,8 mm : assez pour poser une tête de vis"),
        ("Remplissage", "100 % ou 40 % en gyroïde", "Plein pour ce que les moteurs forcent et ce qui porte toute la tête. Ailleurs, un cœur à 40 % suffit et économise deux cinquièmes de la matière : un berceau à 40 % ne dépasse pas 11 MPa, moteur bloqué, pour 45 admis"),
        ("Supports", "aucun", "Ponts de 6 mm au plus, pentes à 45°, trous horizontaux en goutte"),
        ("Autres", "compensation de la patte d'éléphant 0,2 mm ; bordure sous les bras et les vis sans fin", "La première couche s'écrase et bouche les trous ; les longues pièces se soulèvent aux coins, les pièces hautes et fines se décollent"),
    ], [32, 52, 86])
    d.h1("3. Pièce par pièce")
    d.p("Une pièce imprimée résiste trois fois moins quand on écarte ses couches que quand on tire dedans (16 MPa contre 45). L'orientation est donc choisie pour que l'effort principal reste dans le plan des couches.")
    d.tableau(["Pièce", "Dimensions (mm)", "Remplissage", "Temps", "Masse", "Posée", "Pourquoi"], [(n, dim, r, t, f"{m} g", p, q) for n, dim, r, t, m, p, q in PIECES], [26, 26, 22, 17, 12, 27, 44], taille=7.8, centre=(1, 2, 3, 4))
    d.p("**Total : 28 pièces, 102 heures, 1,4 kg.** La plus grande fait 200 mm : elle tient dans la limite du cahier des charges et sur un plateau de 210 × 210 mm. Temps et masses : PrusaSlicer, imprimante courante.")
    d.image(img("Images", "fourche_pieces_a_imprimer.png"), 150, "Les pièces dans leur sens d'impression.")
    d.h1("4. Parois")
    d.p("Règle : 1,6 mm sur les pièces structurelles, 1,2 mm ailleurs. Elle est tenue partout, sauf dans ces zones, mesurées sur les fichiers :")
    d.tableau(["Où", "Épaisseur", "Règle", "Pourquoi c'est suffisant"], [
        ("Sommet des dents, couronne et secteur", "0,8 mm", "1,6 mm", f"Forme imposée par le filet de la vis. Le trancheur le remplit de deux cordons côte à côte. Il force, donc il est calculé : {fr(float(c.casse[0]['moteur_courant_bloque_MPa']), 0)} MPa moteur bloqué, coefficient de {fr(45 / float(c.casse[0]['moteur_courant_bloque_MPa']), 0)}"),
        ("Vis sans fin : sommet du filet ; matière entre le filet et la tige", "0,6 mm ; 1,1 mm", "1,6 mm", "La tige en acier soutient la vis : le plastique travaille à 10 MPa moteur bloqué, 11 au pire, pour 16 admis entre les couches"),
        ("Plancher du capteur solaire ; cloisons entre les photodiodes", "1,0 mm ; 1,2 mm", "1,2 mm", "Ne portent rien. Plus épais, le plancher ferait de l'ombre aux photodiodes. Le trancheur y pose 5 couches pleines"),
        ("Toit du fond, au-dessus du manchon du trépied", "1,2 mm", "1,6 mm", "Ne porte rien : la tête s'appuie sur la collerette"),
    ], [52, 24, 18, 76], centre=(1, 2))
    d.p("Partout ailleurs, il y a au moins 1,6 mm. Ces quatre zones sont à montrer à l'enseignant (dossier de conception, écart 10).")
    d.h1("5. Jeux et ajustements")
    d.p("Aucun axe ne tourne plastique contre plastique : tout tourne sur des roulements. Les jeux ne concernent que la denture, les pièces qui coulissent au réglage et les logements de roulement. Pas de tolérance ISO de type H7 : les cotes se règlent sur l'éprouvette.")
    d.tableau(["Ajustement", "Cote imprimée", "Jeu", "Pourquoi"], [
        ("Denture et vis sans fin", "0,15 mm de matière en moins par flanc ; entraxe + 0,1 mm", "0,30 mm", "Il en reste même si tous les défauts d'impression s'ajoutent"),
        ("Arbre du moteur dans le bout de la vis", "Ø5,4 et 3,4 entre plats, pour un arbre de 5 et 3", "0,4 mm", "Large exprès : un moteur fixé un peu de travers ne force pas"),
        ("Vis sans fin dans les 6800", "Ø9,95 pour 10", "serré léger", "Un arbre imprimé sort plus gros"),
        ("Tige de 4 mm au cœur de la vis sans fin", "Ø4,2", "0,2 mm", "Elle glisse à la main ; la molette l'enferme, rien à coller"),
        ("Molette sur le filet du bout de la vis", "Ø9,5 et Ø9,9, pas de 2 mm, flancs à 45°", "0,4 mm", "Elle se visse à la main, comme un bouchon"),
        ("Crêtes en V dans leurs rainures", "aucun jeu sur les flancs, 0,3 mm au sommet", "aucun", "En serrant, les pièces se placent toutes seules et ne glissent plus"),
        ("Berceaux et paliers sur les bras", "40,3 mm pour un bras de 40", "0,15 mm par côté", "Ils coulissent à la main au réglage, puis deux boulons les serrent"),
        ("Logements 608, 6800 et 6806", "diamètre du roulement + 0,15 mm", "serré", "Un trou imprimé sort plus petit que dessiné"),
        ("Tube du moyeu dans les 6806", "Ø29,95 pour 30", "serré léger", "Un arbre imprimé sort plus gros"),
        ("Logements d'écrou M5", "8,25 mm sur plats pour 8", "0,25 mm", "L'écrou entre à la main et ne tourne pas"),
        ("Boîte sur ses consoles", "1 mm sous la boîte, 2 mm au moins de chaque côté", "mousse de 1 mm", "La boîte n'est connue qu'à 2 mm près ; la mousse de 1 mm la cale et l'empêche de vibrer"),
        ("Trous de passage", "M3 : 3,5 ; M5 : 5,6 ; M8 : 8,3 et 8,4", "0,3 à 0,6 mm", "Pas de perçage après impression"),
        ("Fond et mors sur le manchon du trépied", "diamètre du manchon + 0,3 mm (Ø21,3 en bas, Ø20,95 en haut)", "0,3 mm, puis serré", "Le manchon est relevé sur photos : le mesurer avant d'imprimer. Le serrage rattrape 1 mm"),
        ("Fentes des écrous M3 du socle", "5,7 mm de large, 2,6 de haut", "0,2 mm", "L'écrou y glisse par le côté et ne peut pas tourner"),
    ], [44, 56, 26, 44])
    d.h1("6. Coupons d'essai, à remplir", page=True)
    d.p("L'éprouvette (« Eprouvette_Ajustements.stl », 2 h 10, 26 g), les vis sans fin (trois à la fois, 3 h 30) et une molette (20 min) s'impriment **avant toute autre pièce**, sur la même machine, avec le même filament et les mêmes réglages.")
    d.image(K.eprouvette(), 128, "L'éprouvette vue de dessus : un morceau de denture, cinq logements de roulement, un logement d'écrou, un bout de vis sans fin et un bout du tube du moyeu.")
    d.champs("Imprimante", "Filament, marque", "Température", "Date, visa")
    d.tableau(["Coupon", "Cote prévue", "Cote mesurée", "Essai", "Trop serré", "Bon", "Trop libre"], [
        ("6800, cote réduite", "Ø19,05", "", "Un 6800 entre en forçant à la main", "☐", "☐", "☐"), ("6800, cote des pièces", "Ø19,15", "", "idem", "☐", "☐", "☐"), ("6800, cote augmentée", "Ø19,25", "", "idem", "☐", "☐", "☐"),
        ("608", "Ø22,15", "", "Un 608 entre en forçant à la main", "☐", "☐", "☐"), ("6806", "Ø42,15", "", "Un 6806 entre en forçant à la main", "☐", "☐", "☐"), ("Bout du tube du moyeu", "Ø29,95", "", "Le même 6806 s'y enfile en forçant légèrement", "☐", "☐", "☐"), ("Écrou M5", "8,25 sur plats", "", "L'écrou entre et ne tourne pas", "☐", "☐", "☐"), ("Bout de vis, dehors", "Ø9,95", "", "Un 6800 s'y enfile en forçant légèrement", "☐", "☐", "☐"),
        ("Bout de vis, dedans", "Ø5,4 ; 3,4 entre plats", "", "L'arbre du moteur y entre librement", "☐", "☐", "☐"),
        ("Denture, 15 dents", "jeu 0,30", "", "La vis sans fin roule dessus, à fond, sans forcer", "☐", "☐", "☐"),
        ("Molette sur la vis sans fin", "jeu 0,4 au filet", "", "Se visse à la main jusqu'au bout ; la tige de 4 mm y glisse", "☐", "☐", "☐")], [34, 23, 23, 46, 15, 13, 16], centre=(1, 2, 4, 5, 6), hauteur=8.5)
    d.p("**Ensuite.** Si le 6800 va mieux dans un autre logement que celui du milieu, reporter l'écart dans « AJUSTEMENTS » (generate_tracker.py), D608 et D6800 (generate_fourche.py), puis régénérer les pièces ; pour le bout de vis, D_PORTEE et JEU_ARBRE. Pour le tube du moyeu : « moyeu », au même endroit. "
        "Si la vis coince dans la denture, baisser le débit de 2 à 3 % et recommencer : ne pas imprimer la couronne (7 h) avant que ce soit bon.")
    d.p("**Puis le banc d'essai** (contrôle et essais, essai 4) : sept pièces, 16 heures d'impression et un moteur montrent que la transmission marche, avant d'imprimer les 88 heures qui restent.")
    d.champs("Correction retenue", "Visa du groupe", hauteur=10)
    return d.fermer()


# ---------------------------------------------------------------------------
# 4. FICHES D'INTERFACE

def fiches():
    import croquis as K
    """(numéro, titre, équipes, croquis et sa largeur, tableau, à mesurer, à décider)"""
    return [
        ("Batterie", "E fournit · M loge et tient", K.batterie, [
            ("Encombrement, masse", "88 × 70 × 100 mm, 1,9 kg environ. Plomb étanche 12 V, 5 Ah"),
            ("Place actuelle", "Debout dans la boîte de l'électronique, derrière le panneau, bornes en haut ; à gauche quand on regarde de derrière"),
            ("Fixation", "Calée par de la mousse, retenue par une sangle, bornes couvertes, et par une plaque de mousse de 10 mm sous le couvercle"),
            ("Raccordement", "Deux cosses, fil AWG 18 ; fusible F2 à moins de 10 cm du +"),
            ("Contraintes", "Étanche (AGM), car la tête tourne et se transporte avec elle ; jamais tête en bas ; à l'ombre ; deux aérateurs face à face, pour les gaz de fin de charge"),
        ], ["Longueur × largeur × hauteur, bornes comprises", "Masse", "Type et largeur des cosses"],
         "Le cahier des charges demande la batterie **dans l'embase**. Elle est ici sur la tête, dans la boîte étanche. Si une embase est exigée, il manque environ 5 mm de hauteur sous la tête, et deux fils AWG 18 feraient une boucle souple à l'extérieur : un boulon occupe maintenant le centre du moyeu."),
        ("Régulateur de charge", "E fournit · M fixe", K.regulateur, [
            ("Encombrement, masse", "Velleman SOL10UC3, 10 A : 110 × 80 × 25 mm d'après le revendeur, 120,3 × 67 × 21,8 d'après le fabricant. **À mesurer avant d'imprimer le support de la plaque**"),
            ("Place", "Contre le fond de la boîte, à droite, tourné d'un quart de tour ; la plaque électronique est devant lui, glissée dans un support imprimé collé sur sa face (TS-33)"),
            ("Fixation", "Adhésif double face d'extérieur (type VHB), sur tout le dos : la boîte n'a pas un trou de plus"),
            ("Raccordement", "6 fils, à brancher **avant** de poser la plaque. Brancher la batterie en premier, puis le panneau, puis la sortie LOAD"),
            ("Contraintes", "55 °C au plus : boîte claire, à l'ombre du panneau. Voyants cachés : les mesures des deux wattmètres arrivent par LoRa"),
        ], ["Longueur × largeur × épaisseur", "Position et taille des bornes", "Masse"], None),
        ("Convertisseur 12 V vers 5 V", "E fournit · I câble · M rien à imprimer", K.convertisseur, [
            ("Encombrement, masse", "18 × 13 × 5 mm environ, quelques grammes"),
            ("Place, fixation", "Soudé à plat sur la plaque électronique, par ses quatre pastilles"),
            ("Caractéristiques", "Entrée 5 à 30 V ; sortie fixe 5,0 V ; 0,7 A au moins (Heltec, ESP32-C3, capteur Hall)"),
            ("Raccordement", "Entrée sur le 12 V de la plaque, après le fusible F1. Les moteurs ne passent pas par lui : ils sont en 12 V"),
            ("Contraintes", "Mesurer sa sortie, de 4,9 à 5,2 V, **avant** de brancher le Heltec"),
        ], ["Tension de sortie à vide", "Tension de sortie à 0,5 A", "Encombrement du module reçu"], None),
        ("Fusibles et interrupteur", "E fournit · M perce la boîte", K.fusibles, [
            ("Composants", "F1 et F2 : fusibles 5 × 20 mm rapides de 3 A, en porte-fusibles sur le fil. S1 : interrupteur étanche, 12 V continu, 3 A au moins"),
            ("Place", "F2 à moins de 10 cm du + de la batterie ; F1 contre la borne LOAD ; S1 sur le côté droit de la boîte, à 27 mm du haut (plan TS-30)"),
            ("Pourquoi là", "Un fusible ne protège que le fil qui le suit. Une batterie au plomb en court-circuit débite des centaines d'ampères"),
            ("Accès", "Couvercle enlevé, quatre vis ; un fusible de rechange de chaque"),
            ("Raccordement", "Fil AWG 18 serti ; embouts dans les borniers"),
        ], ["Diamètre de perçage de S1, et sa profondeur derrière la paroi (30 mm au plus)", "Longueur du porte-fusible", "Longueur de fil entre le + de la batterie et F2"], None),
        ("Capteur solaire", "I fournit les photodiodes · M imprime le boîtier et l'équerre", K.solaire, [
            ("Encombrement, masse", "Boîtier 32 × 32 × 29 mm sur une équerre ; 30 g en tout. Croix de 20 mm de haut, murs de 5 mm"),
            ("Place", "Petit côté haut du cadre, face au Soleil comme le panneau"),
            ("Fixation", "Boîtier : glissé dans les deux rails de l'équerre. Équerre : 1 vis M3 × 12, écrou dans le cadre ; son rebord l'empêche de tourner. Photodiodes : poussées contre l'angle de la croix, point de colle"),
            ("Raccordement", "Câble blindé, 5 fils utiles (3,3 V et 4 signaux), 0,8 m ; bornier X6. Une résistance de 1 kΩ et un condensateur de 100 nF par voie, sur la plaque"),
            ("Contraintes", "PETG noir et plein : un plastique clair laisse passer la lumière. Capteur parallèle au panneau"),
        ], ["Logements des photodiodes (5,7 × 4,6 mm)", "Hauteur de la croix (20 mm)", "Écart d'angle entre le capteur et le panneau"],
         "Le cahier des charges demande **4 LDR**. Le capteur est dessiné pour 4 photodiodes BPW34, dont la réponse est proportionnelle à la lumière. Avec des LDR de 5 mm, les quatre logements sont à élargir."),
        ("Position des axes", "I fournit les capteurs · M loge et règle", K.positions, [
            ("Élévation", "Micro-rupteur S2 à levier (SPS75GCC ou KW12-3), 19,8 × 6,4 × 10,2 mm, enfilé sur les deux pions du support TS-25, écrasés au fer à souder. Il bascule à –2°, réglable de ± 1,5 mm"),
            ("Azimut", "Aimant Ø5 × 2 mm dans la couronne, à 57,7 mm de l'axe ; capteur Hall A3144 à plat dans la rainure de la potence. Entrefer de 1,5 à 2,8 mm"),
            ("Raccordement", "S2 : 2 fils, contact fermé au repos (NC), bornier X4. Hall : 3 fils (5 V, 0 V, signal), bornier X5"),
            ("Butées", "Élévation : –4,5° et 94,5°. Azimut : ± 170,6°. Limites du programme : –3° à 92°, et ± 168°"),
            ("Contraintes", "Aimant orienté au sud à la pose. Vérifier au multimètre que le capteur bascule au passage de l'aimant ; sinon, retourner l'aimant"),
        ], ["Angle où S2 bascule", "Largeur de la zone où le capteur Hall voit l'aimant", "Entrefer réel"],
         "Le cahier des charges demande un **aimant et un AS5600 au bout de chaque axe**. Ici, une origine par axe et le comptage des pas (dossier de conception, § 5.2)."),
        ("Moteurs 28BYJ-48", "E et I fournissent et câblent · M fixe et entraîne la vis", K.moteur, [
            ("Encombrement, masse", "Ø28 × 19 mm, 30 g ; arbre décentré de 8 mm. Deux moteurs, et un de rechange"),
            ("Fixation", "2 vis M3 × 12 et écrous dans les oreilles, sur le berceau (TS-19). Le bossage se loge dans l'ouverture de Ø16 et ne touche rien"),
            ("Entraînement", "Pas d'accouplement : l'arbre entre de 8 mm dans le bout de la vis sans fin (TS-23), méplats dans méplats, avec 0,4 mm de jeu"),
            ("Raccordement", "12 V, 5 fils (rouge : commun), 60 mA par bobine. Câble d'origine de 25 cm à prolonger jusqu'à 0,5 m, en 5 × AWG 24. Borniers X2 (élévation) et X3 (azimut)"),
            ("Contraintes", "Bobines coupées à l'arrêt : 1,4 W en continu ramolliraient le berceau. Un seul moteur à la fois"),
        ], ["Résistance entre le fil rouge et chaque autre fil (130 à 260 Ω ; moins de 60 : moteur de 5 V, ne pas le brancher)", "Masse levée à la ficelle, sur la molette de Ø20 (250 g au moins)", "Cotes de l'arbre et entraxe des oreilles"], None),
        ("Boîte de l'électronique", "I fournit les cartes · E l'énergie · M la fixe et la perce", K.boitier, [
            ("Encombrement", "220 × 170 × 90 mm, étanche (IP55), couvercle à quatre vis. 200 × 150 × 85 mm au moins à l'intérieur ; 2,8 kg garnie, batterie comprise"),
            ("Contenu", "Batterie ; régulateur ; plaque de 97 × 71 mm (Heltec V4, ESP32-C3, ADS1115, 2 ULN2003A) ; deux wattmètres A4 et A5 ; fusibles"),
            ("Fixation", "2 vis M5 × 25 par l'intérieur, rondelle de 12 mm et cordon de silicone, sur deux consoles imprimées (plans TS-08 et TS-29). Mousse de 1 mm entre les deux"),
            ("Perçages", "Fond : 2 trous Ø5,5, à 176 mm l'un de l'autre. Dessous : 4 presse-étoupes PG7. À gauche : 2 presse-étoupes et un aérateur M12. À droite : S1, l'antenne et le second aérateur. Rien sur le dessus (plan TS-30)"),
            ("Accès", "Couvercle enlevé : USB-C du Heltec par un câble coudé (14 mm libres). Sinon, mise à jour par le WiFi"),
        ], ["Dimensions intérieures, couvercle fermé", "Place prise par les vis du couvercle et les nervures", "Masse de la boîte garnie", "Diamètre des perçages (PG7, S1, SMA, aérateur)"],
         "Le cahier des charges demande des **logements** pour ces composants dans la structure. Ils sont ici dans une boîte du commerce, portée par la structure."),
        ("Passage des câbles", "E et I fournissent · M prévoit le chemin", K.cables, [
            ("Chemin", "De chaque pièce à la boîte, sans quitter la tête. **Rien ne passe par le moyeu ni par le trépied**"),
            ("Câbles", "M1 et M2 : 5 × AWG 24, 0,5 m · S2 : 2 × AWG 26, 0,5 m · Hall : 3 × AWG 26, 0,5 m · capteur solaire : 6 × AWG 26 blindé, 0,8 m · panneau : 2 × AWG 20, 0,8 m"),
            ("Entrées", "Un presse-étoupe PG7 par câble. Moteurs, micro-rupteur et capteur Hall par le dessous, à droite ; panneau et capteur solaire en haut à gauche"),
            ("Eau", "Chaque câble fait une boucle plus basse que son trou : l'eau goutte avant d'entrer"),
            ("Ce qui plie", "Seulement les câbles du panneau et du capteur solaire, à l'axe d'élévation : une boucle souple de 15 à 20 cm. Un câble raide pèse plus qu'un mauvais équilibre"),
            ("En réserve", "Si la batterie devait rester en bas : deux fils AWG 18 en boucle souple, à l'extérieur du socle, assez longue pour ± 168°. Le boulon central occupe le moyeu"),
        ], ["Diamètre de chaque câble (3 à 6,5 mm pour un PG7)", "Longueur de chaque câble, boucle comprise", "Panneau de –3° à 92° : aucun câble ne tire"], None),
        ("Panneau SOL10P", "E fournit · M perce et fixe", K.panneau, [
            ("Encombrement, masse", "356 × 253 × 30 mm, 1,16 kg"),
            ("Fixation", "Deux ferrures imprimées, 3 vis M3 × 12 du côté du secteur et 2 de l'autre, écrous dans le cadre. Le panneau se démonte par ces 5 vis"),
            ("Perçage", "5 trous Ø3,4 dans les grands côtés et 1 dans un petit côté. Parois du cadre de 1,5 mm. Foret bloqué à 5 mm : les cellules sont juste derrière"),
            ("Raccordement", "10 W ; 17,6 V et 0,61 A ; 21,8 V à vide. Câble souple 2 × AWG 20 soudé sur les cosses. Le – du panneau va au régulateur, jamais au 0 V du tracker"),
            ("Contraintes", "L'axe d'élévation passe à 8 mm du plan médian du cadre, au centre de gravité : ne rien ajouter sur le panneau sans refaire l'équilibrage"),
        ], ["Masse du panneau", "Longueur × largeur × épaisseur", "Tension à vide au soleil"],
         "Le panneau est **fourni par l'université** : demander l'accord de l'enseignant avant de percer les 6 trous."),
        ("Trépied", "M mesure, imprime et serre · E et I : masse de la boîte", K.trepied, [
            ("Ce qu'il offre", "Un manchon lisse et une collerette, en haut de la colonne. La rotule d'origine est enlevée"),
            ("Fixation", "Fond posé sur la collerette ; mors tiré par 2 vis M5 × 40 à tête ronde, papier de verre fin dans les deux, 0,5 N·m, à vérifier à chaque montage (plan TS-07). Le haut du trépied n'est ni percé ni collé"),
            ("Orientation", "Une jambe au sud, sous l'aimant de la couronne ; quand on regarde le nord, la jambe qui est entre la manivelle et la molette orange est à droite"),
            ("Écartement", "Trois barres rallongées (plan TS-09), dernier tube des jambes sorti de 15 cm : pieds à **500 mm de l'axe, 866 mm entre deux pieds**. Aucun lest"),
            ("Réglage", "Mettre de niveau avec la bulle du trépied, à 3° près, barres à plat, bague orange serrée et colonne descendue ; bloquer la colonne"),
            ("Charge", "Tête, panneau et boîte : **5,9 kg**"),
        ], ["Une jambe, barre sciée : elle s'ouvre jusqu'à 500 mm de l'axe", "Intérieur du U des barres (pied à coulisse)", "Charge admise (notice), et essai : 12 kg sur la colonne pendant une nuit, tubes sortis", "Diamètre du manchon, en haut et en bas (pied à coulisse)",
            "Hauteur de la collerette au-dessus du sol, et masse du trépied"],
         "Les cotes du croquis viennent de **photos**, à 0,3 mm près. Mesurer le manchon **avant** d'imprimer le fond et le mors : si le diamètre change, corriger MANCHON dans « generate_trepied.py » et régénérer les deux pièces."),
    ]


def interface(c):
    d = Document(SORTIE, "Fiches_interface", "Fiches d'interface M, E, I", INDICE)
    L = fiches()
    d.p("Le cahier des charges demande, pour chaque interface, une fiche **signée par les trois équipes** : croquis coté, encombrement, fixation. Ces fiches sont remplies avec ce que prévoit la conception actuelle. Il reste à mesurer les articles reçus, à trancher les points encadrés, puis à signer.")
    d.tableau(["Fiche", "Interface", "Équipes", "À trancher"], [(f"IF-{i + 1:02d}", f[0], f[1], "oui" if f[5] else "—") for i, f in enumerate(L)], [16, 48, 86, 20], centre=(0, 3))
    d.encadre("**M** : Matière. **E** : Énergie. **I** : Information. Les cotes des croquis sont en millimètres. Une case « mesuré » différente du croquis : prévenir les autres équipes avant de signer.")
    d.champs("Groupe", "Date de la revue", "Équipe M", "Équipe E", "Équipe I", "Enseignant")
    for i, (titre, equipes, dessin, lignes, mesures, decision) in enumerate(L):
        d.h1(f"IF-{i + 1:02d}. {titre}", page=True)
        d._par(equipes, 9.5, "595959", apres=4)
        f = dessin()
        d.image(f, 165)
        d.tableau(None, lignes, [36, 134], taille=8.8)
        if decision:
            d.encadre("**À trancher.** " + decision)
        d.tableau(["À mesurer sur l'article reçu", "Mesuré", "Accord des équipes"], [(x, "", "☐ oui     ☐ non") for x in mesures], [88, 44, 38], centre=(2,), gras=(), hauteur=7.5)
        d.signatures("Équipe M", "Équipe E", "Équipe I", hauteur=13)
    return d.fermer()


# ---------------------------------------------------------------------------
# 5. CONTRÔLE ET ESSAIS

ESSAIS = [
    ("Chaque moteur, avant montage", "Le moteur donne au moins le couple de sa fiche", "12 V, ESP32-C3 et ULN2003, molette (gorge de Ø20) sur l'arbre, ficelle, masses, multimètre",
     "Arbre horizontal, au bord d'une table. Enrouler la ficelle dans la gorge de la molette, y pendre la masse, commande « M » : elle monte de 7 cm. Mesurer la résistance entre le fil rouge et les autres. Compter les demi-pas d'un tour", "250 g levés au moins (350 g pour un bon exemplaire) ; 130 à 260 Ω ; 4076 demi-pas par tour environ"),
    ("La vis sans fin sur l'éprouvette", "La vis et la denture imprimées engrènent", "Éprouvette, une vis sans fin imprimée, un 6800, un moteur", "Poser la vis sur les 15 dents et la faire rouler. Enfiler le 6800 sur le bout de vis, et y entrer l'arbre du moteur", "La vis s'engage à fond, sans forcer, avec un tout petit jeu ; le 6800 force légèrement, l'arbre entre librement"),
    ("L'électronique sur l'établi", "Les deux cartes, les capteurs et les moteurs marchent ensemble", "Cartes programmées, moteurs posés sur la table, aimant, lampe", "Commande « M » (sens et courant des moteurs), puis « O » : basculer S2 et passer l'aimant à la main. Commande « L » devant une lampe",
     "Bon sens de rotation, origines trouvées, trame LoRa reçue, moteurs qui suivent la lampe"),
    ("Le banc d'essai : l'axe d'élévation seul", "Un vrai moteur fait tourner la vraie transmission, avant d'imprimer le reste de la tête", "Berceau, vis sans fin, molette, palier, bague d'axe et secteur, sur le support TS-34 serré au bord d'une table ; un moteur ; ficelle, 125 g, bouteille d'eau de 1 litre, feutre",
     "D'abord sans moteur : passer deux feuilles de papier (0,2 mm) entre la vis et les dents à six endroits de la course, graisser, puis pendre 125 g à une ficelle enroulée dans la gorge de la molette, aux mêmes endroits. Puis monter le moteur, pendre la bouteille pleine au trou du secteur et lancer « essai_moteur.ino » : quatre allers-retours, une demi-heure. Un trait de feutre sur la molette, un autre en face sur le berceau",
     "Le papier passe partout ; la vis tourne toute seule avec 125 g ; le moteur lève 1 litre et, à chaque retour, les deux traits sont face à face. Essayer trois moteurs, garder les deux plus forts"),
    ("Le couple en vrai", "La marge calculée existe", "Tête montée, sur batterie ; masses de 50, 150, 300 et 440 g", "Panneau à plat, masse accrochée au cadre à 100 mm de l'axe, côté capteur. Le moteur ramène le panneau de 90° à 75° : il la soulève", "150 g au moins (vent de 5 m/s), 300 g pour suivre jusqu'à 8 m/s ; pas de pas perdu au trait de crayon"),
    ("Le maintien, moteurs coupés", "Le panneau reste en place sans courant", "Masse de 500 g, au même endroit", "Couper l'alimentation, attendre 10 minutes", "Le panneau n'a pas bougé"),
    ("Le blocage", "Un moteur qui force ne casse rien", "Peson", "Retenir le panneau pendant que le moteur pousse, une fois sur chaque axe", "Le moteur cale ; aucune trace sur les dents ni les butées"),
    ("Le trépied, puis la base", "Le trépied élargi porte la tête et sa boîte ; la base ne glisse pas, et le manchon ne casse pas", "Trépied élargi, 12 kg (douze bouteilles d'eau d'un litre), fond et mors imprimés, 2 vis M5 × 40, tournevis, barre de 200 mm et peson",
     "Pieds à 866 mm l'un de l'autre, tubes sortis : poser 12 kg sur la colonne pendant une nuit. Puis serrer le fond et le mors, avec leur papier de verre, sur le manchon, à 0,5 N·m, attendre deux jours, visser la barre dans les trous du fond et tirer au bout avec le peson, à 200 mm de l'axe : de côté, puis vers le bas pendant dix minutes",
     "Aucun tube ne rentre, aucune barre ne plie. De côté, jusqu'à 17 N (3,3 N·m), rien ne tourne ; vers le bas, avec 20 N (4 N·m, le poids de la boîte et un vent de 5 m/s), le fond reste collé à la collerette ; ni fissure, ni marque"),
    ("L'azimut, boîte en place", "Le moteur fait tourner la tête et sa boîte garnie", "Tête complète sur le trépied, boîte garnie, tous câbles branchés ; cale de 40 mm ; deux feuilles de papier, ficelle et 125 g", "Avant de monter le moteur : le papier et les 125 g à la ficelle, comme à l'essai 4. Puis aller de –168° à + 168° et revenir, trépied de niveau. Recommencer avec la cale sous un pied : le trépied penche de 3°", "Ni point dur, ni câble tendu, ni pas perdu, dans les deux cas"),
    ("Le vent de 5 m/s", "FC1 et FC6 : ni déformation visible, ni basculement", "Banc ventilateur, anémomètre", "Ventilateur placé du côté d'une jambe (il pousse vers le creux opposé, le pire cas). Panneau vertical, face au vent puis de dos ; suivre une lampe pendant l'essai", "Le suivi continue ; rien ne bouge à l'œil ; les trois pieds restent posés"),
    ("Le pointage dehors", "FP1 : écart de 5° au plus", "Soleil, tige fine perpendiculaire au panneau (son ombre donne l'écart), montre", "Relever la longueur de l'ombre toutes les heures : écart = arctan (ombre / hauteur de la tige)", "5° au plus à chaque relevé"),
    ("Une journée complète", "Le tracker marche seul, du lever au coucher", "Tracker dehors, surveillé", "Le laisser suivre une journée ; relever l'énergie produite et consommée ; resserrer les M5 le soir", "Origines retrouvées le soir à moins de 0,5° ; plus d'énergie produite que consommée"),
]


def controle(c):
    d = Document(SORTIE, "Controle_et_essais", "Contrôle dimensionnel et essais", INDICE)
    d.p("Les cases vides se remplissent pendant la fabrication. Rien n'a encore été mesuré.")
    d.champs("Groupe", "Imprimante, filament", "Mesuré par", "Vérifié par")
    d.h1("1. Comment mesurer")
    d.puces("Attendre que la pièce soit froide, et ébavurer. Mesurer trois fois, à trois endroits ; noter la moyenne.",
            "**Pied à coulisse** (0,02 mm) pour les cotes. Un trou imprimé n'est pas rond : mesurer deux diamètres à angle droit. **Réglet** pour les dimensions de la tête.",
            "**Logements de roulement** : la cote compte moins que l'essai. Le roulement entre en forçant à la main et ne ressort pas tout seul.",
            "**Coaxialité** : monter les deux roulements et une tige droite, la faire tourner, lire la variation totale au comparateur. Elle doit rester sous la tolérance.",
            "**Perpendicularité et parallélisme** : poser la surface de référence A sur un marbre, promener le comparateur (ou une équerre et des cales) sur l'autre surface.",
            "**Repère** : le numéro cerclé sur le plan. Le même tableau existe en fichier de calcul : « Controle_dimensionnel.csv ».")
    d.h1("2. Contrôle dimensionnel")
    with open(os.path.join(SORTIE, "Controle_dimensionnel.csv"), encoding="utf-8-sig") as f:
        L = list(csv.DictReader(f, delimiter=";"))
    lignes, pales, plan = [], [], None
    for l in L:
        if l["Plan"] != plan:
            plan = l["Plan"]
            pales.append(len(lignes))
            lignes.append((plan, f"**{l['Pièce']}**", "", "", "", "", ""))
        lignes.append((l["Repère"], l["Cote à mesurer"], l["Nominal"] or "—", l["Tolérance"], l["Moyen"], "", ""))
    d.tableau(["Rep.", "Cote", "Nominal", "Tolérance", "Moyen", "Mesuré", "Conforme"], lignes, [11, 58, 17, 28, 22, 17, 17], taille=7.8, centre=(0, 2, 3, 5, 6), pale=tuple(pales))
    d.p(f"{len(L)} cotes, dont {sum(l['Moyen'] == 'comparateur' for l in L)} tolérances géométriques ISO 1101. Les pièces à contrôler en premier : socle, moyeu, palier et berceau, qui portent les roulements.")
    d.tableau(["Pièce refusée", "Écart constaté", "Décision : reprendre, réimprimer ou accepter", "Visa"], [("", "", "", "")] * 4, [38, 42, 66, 24], hauteur=9)
    d.h1("3. Fiches d'essais")
    d.p("Dans cet ordre : chaque essai demande que les précédents soient bons.")
    for i, (nom, but, materiel, methode, critere) in enumerate(ESSAIS):
        d.h2(f"Essai {i + 1}. {nom}")
        d.tableau(None, [("But", but), ("Matériel", materiel), ("Méthode", methode), ("Réussi si", critere), ("Résultat", ""), ("Date, visa", "")], [24, 146], taille=8.5)
    d.h1("4. Bilan")
    d.tableau(["Fonction du cahier des charges", "Essais", "Tenue ?", "Remarque"], [
        ("FP1 : orienter le panneau", "9, 11, 12", "☐ oui   ☐ non", ""), ("FC1 : porter, résister au vent", "8, 10", "☐ oui   ☐ non", ""), ("FC2 : être entraîné par les 28BYJ-48", "1, 4, 5, 6, 7", "☐ oui   ☐ non", ""),
        ("FC4 : s'interfacer", "3, 8, 9", "☐ oui   ☐ non", ""), ("FC5 : être fabricable", "2 et contrôle dimensionnel", "☐ oui   ☐ non", ""), ("FC6 : rester stable", "8, 10", "☐ oui   ☐ non", "")], [56, 36, 32, 46], centre=(1, 2), hauteur=9)
    return d.fermer()


DOCUMENTS = dict(conception=conception, calcul=calcul, dfam=dfam, interface=interface, controle=controle)

if __name__ == "__main__":
    choix = sys.argv[1:] or list(DOCUMENTS)
    os.makedirs(SORTIE, exist_ok=True)
    if {"interface", "dfam"} & set(choix):
        F.construire()                                  # les croquis sont tirés de la CAO
    c = chiffres()
    for n in choix:
        print(DOCUMENTS[n](c), flush=True)
    for a in getattr(sys.modules.get("croquis"), "ALERTES", []):
        print("à revoir :", a)
