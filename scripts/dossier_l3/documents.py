#!/usr/bin/env python3
"""Les documents écrits du dossier L3 (« Dossier L3/ ») : un fichier Word à compléter et son PDF pour chacun.

    python scripts/dossier_l3/documents.py                        tous
    python scripts/dossier_l3/documents.py conception calcul      seulement ceux-là (conception, calcul, dfam, interface, controle)

Les chiffres viennent des tableaux déjà calculés (« docs (extra)/verification_moteurs/ », « Dossier L3/Controle_dimensionnel.csv ») et des cotes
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
import schemas as S
import verification_moteurs as VM
from mise_en_page import Document

RACINE = G.RACINE
SORTIE = os.path.join(RACINE, "Dossier L3")
EXTRA = os.path.join(RACINE, "docs (extra)")
INDICE = "Cas terrestre, moteurs 28BYJ-48 · partie Matière · indice A du 28/12/2026 · UFR Sciences et Technologies, Université de La Réunion"
g = VM.PESANTEUR


def fr(x, n=2):
    """Nombre à la française, arrondi comme à la main (0,185 -> 0,19)."""
    return str(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-n), ROUND_HALF_UP)).replace(".", ",")


def marge(x):
    """Même arrondi que dans le README du cas terrestre."""
    return "×" + f"{x:.1f}".replace(".", ",")


def img(*chemin):
    return os.path.join(EXTRA, *chemin)


# ---------------------------------------------------------------------------
# CHIFFRES

def lire(fichier):
    with open(img("verification_moteurs", fichier), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def chiffres():
    """Tout ce que les documents citent, calculé ici ou lu dans les tableaux."""
    c = SimpleNamespace()
    # vent
    c.rho, c.cx, c.s = 1.2, 1.2, 0.356 * 0.253
    c.vent = lambda v: 0.5 * c.rho * c.cx * c.s * v * v
    # couples : lignes du tableau des marges, tête actuelle, denture graissée
    c.marge = {(m["axe"], int(m["vent_m_s"])): {k: float(m[k]) for k in m if k not in ("tete", "axe", "cas")} for m in lire("marges.csv") if m["tete"] == "nouvelle" and m["cas"] == "graissée"}
    # contraintes
    c.pv = {(l["calcul"], l["piece"]): {k: float(l[k]) for k in l if k not in ("calcul", "piece")} for l in lire("poids_et_vent.csv")}
    c.casse = [l for l in lire("casse.csv")]
    c.base = [l for l in lire("base_trepied.csv") if l["von_mises_MPa"]]              # la base serrée sur le trépied (verification_base.py)
    c.debout = {(l["lest"], l["calcul_du_vent"]): l for l in lire("stabilite_positions.csv")}      # toutes les positions (verification_positions.py)
    # le tube du moyeu, à la main
    w, x, y = 26.33, 17.3, 9.9                                              # N et mm : poids porté par le moyeu et son excentrage (poids_et_vent.py)
    i = math.pi / 64 * (29.95 ** 4 - 14.6 ** 4) - 2 * (math.pi * 4.4 ** 2 / 4) * F.R_M4 ** 2 - 4 * math.pi / 64 * 4.4 ** 4
    a = math.pi / 4 * (29.95 ** 2 - 14.6 ** 2 - 4 * 4.4 ** 2)
    c.tube = {}
    for v in (5, 20):
        f, ft = c.vent(v), 0.5 * c.rho * v * v * 0.0132
        m = math.hypot(f * (F.ZT - 71) + ft * 85 + w * y, w * x)
        c.tube[v] = (m / 1000, m * 29.95 / 2 / i - w / a)
        c.roulement = math.hypot(f * (F.ZT - 61.5) + ft * 95 + w * y, w * x) / 32 + f + ft
    c.poids_moyeu, c.i_tube = w, i
    return c


# ---------------------------------------------------------------------------
# 1. DOSSIER DE CONCEPTION

ECARTS = [
    ("Embase lestée, avec la batterie dedans", "Trépied du commerce, celui du groupe ; batterie dans un boîtier étanche posé dessous, qui sert de lest", "Trépied disponible, démontable ; la tête reste légère à transporter",
     "Dessiner une embase basse. Il manque environ 5 mm sous la tête pour y glisser la batterie (74 mm utiles, 69,7 disponibles) : rehausser le socle d'autant"),
    ("Structure dans 350 × 350 × 350 mm", "La tête seule : 348 × 160 × 349 mm. Avec le trépied : 889 mm de haut", "Le panneau vertical descend à 178 mm sous l'axe : la tête occupe déjà toute la hauteur",
     "Demander si l'enveloppe s'entend sans le support ; sinon, revoir toute l'architecture"),
    ("Logements batterie, régulateur, convertisseur et fusibles", "Aucun dans les pièces imprimées : tout est dans un boîtier étanche du commerce (IP65)", "Étanchéité, accès par une porte, électronique à l'ombre", "Les prévoir dans l'embase, avec un couvercle"),
    ("Aimant et capteur AS5600 au bout de chaque axe", "Une origine par axe, puis comptage des demi-pas (§ 5.2)", "Le centre de l'azimut est pris par les câbles ; un moteur pas à pas sait compter ; les origines sont revérifiées chaque soir",
     "Élévation : aimant au bout de la vis M8 gauche, capteur sur le palier. Azimut : faire passer les câbles ailleurs"),
    ("4 LDR avec cloisons d'ombre", "4 photodiodes BPW34, avec les mêmes cloisons", "Réponse proportionnelle à la lumière, la même d'un exemplaire à l'autre", "Élargir les quatre logements du capteur pour des LDR de 5 mm"),
    ("Butées et fins de course", "Butées des deux côtés sur les deux axes ; un seul capteur d'origine par axe", "Vérifié avec le vrai programme : même avec une position fausse de 8 à 10°, la tête s'arrête sur la butée sans rien casser (note de calcul, § 6.3)",
     "Ajouter un micro-rupteur en haut de l'élévation et deux en azimut"),
    ("Roulement 6202 recommandé en azimut", "Deux 6806 (30 × 42 × 7), écartés de 32 mm", "Un 6202 n'a que 15 mm d'alésage : pas de place pour les câbles ; et seul, il tient mal le basculement", "Un 6202 et un second roulement plus haut, avec les câbles passés à l'extérieur"),
    ("28BYJ-48 en 5 V (0,03 N·m)", "28BYJ-48 en 12 V (0,034 N·m)", "Même couple, alimenté directement par la batterie, sans passer par le convertisseur", "Rien à changer en mécanique : même arbre, mêmes fixations. Prendre un convertisseur plus puissant"),
    ("Panneau SOL10P fourni", "10 trous Ø3,4 à percer dans son cadre", "Fixation par vis, démontable ; les parois du cadre font 1,5 mm", "Des pinces sur le cadre, sans perçage"),
    ("Parois de 1,6 mm, ou 1,2 mm ailleurs", "Trois zones plus minces : 1,25, 1,0 et 0,8 mm", "Aucune ne porte d'effort, sauf le sommet des dents, calculé (justification DFAM, § 4)", "Épaissir le palier et le capteur"),
    ("Pas de collage irréversible", "L'aimant, le capteur Hall et les photodiodes sont collés", "Ils ne portent rien", "Colle chaude, qui se décolle, au lieu de l'époxy"),
    ("Erreur de pointage de 5° au plus", "0,3° le plus souvent ; jusqu'à 14° autour de midi, 44 minutes au plus, du 26 novembre au 17 janvier", "Le Soleil passe au sud du zénith, derrière les butées (note de calcul, § 8). Accepté pour la V1, à résoudre dans la V2 (§ 7)", "Commencer le demi-tour avant midi, par le programme seul : 3,8° au pire sur l'année"),
    ("Composants pris dans le kit du FabLab", "Tige Tr10 × 3, 6800, 6806, bagues d'arrêt et accouplements 5 × 10", "Pièces courantes, 30 à 60 € en tout", "Vérifier ce que contient le kit"),
]


def conception(c):
    d = Document(SORTIE, "Dossier_de_conception", "Dossier de conception", INDICE)
    d.champs("Groupe", "Date", "Équipe M", "Équipe E", "Équipe I", "Enseignant")
    d.encadre("**Où en est le projet.** Tout ce qui suit est dessiné en 3D et calculé. Rien n'est encore imprimé ni mesuré : les états « tenu » veulent dire « tenu par le calcul ». "
              "Treize points s'écartent du cahier des charges ; ils sont listés au § 6, à faire valider.")
    d.h1("1. Le besoin")
    d.image(S.bete_a_cornes(), 128, "Bête à cornes : à qui sert le tracker, sur quoi il agit, dans quel but.")
    d.p("**Cadre d'utilisation.** La Réunion, 20,9° sud. Démonstration dehors, par un vent de 5 m/s au plus ; soutenance en mai 2027. Le tracker est monté, transporté, démonté et entretenu par des étudiants, "
        "avec l'outillage du FabLab.")
    d.h1("2. Analyse fonctionnelle")
    d.image(S.pieuvre(), 116, "Diagramme des interacteurs. FP1 est la fonction principale, FC1 à FC8 les contraintes du cahier des charges.")
    e5, a5 = c.marge["élévation", 5], c.marge["azimut", 5]
    moyeu = c.pv["structure, 5 m/s", "moyeu"]
    d.tableau(["Réf.", "Fonction", "Niveau demandé", "Ce que donne la conception", "État"], [
        ("FP1", "Orienter le panneau face au Soleil sur 2 axes", "Azimut ≥ 180° ; élévation 15° à 90° ; écart ≤ 5°", "Azimut ± 168° ; élévation –3° à 92° ; écart de 0,3° le plus souvent", "Tenu, sauf autour de midi du 26 nov. au 17 janv. (écart 12)"),
        ("FC1", "Porter le panneau et résister au vent", "5 m/s ; coefficient de sécurité ≥ 2", f"Coefficient de {fr(moyeu['securite_en_travers'], 0)} au point le plus faible ; l'axe bouge de {fr(moyeu['deplacement_mm'], 1)} mm", "Tenu ; étude SolidWorks à faire"),
        ("FC2", "Être entraîné par les moteurs 28BYJ-48", "Marge ≥ 2 ; maintien moteur coupé justifié", f"Marge de {marge(e5['marge_mediane'])} en élévation et {marge(a5['marge_mediane'])} en azimut à 5 m/s ; la vis et le réducteur retiennent le panneau", "Tenu ; à confirmer par les essais 1 et 5"),
        ("FC3", "Résister à l'environnement extérieur", "ASA ou PETG, pas de PLA", "PETG clair partout, visserie inox ; moteurs et capteurs non étanches", "Tenu pour la matière ; à abriter de la pluie"),
        ("FC4", "S'interfacer avec Énergie et Information", "Logements, LDR, AS5600, fins de course, câbles", "Boîtier étanche séparé, 4 photodiodes, une origine par axe, passage des câbles au centre", "Écarts 1, 3, 4, 5 et 6"),
        ("FC5", "Être fabricable en FDM", "200 mm au plus ; parois ; jeux par coupons", "200 mm au plus, sans support ; jeux à valider sur l'éprouvette", "Tenu, sauf trois zones minces (écart 10)"),
        ("FC6", "Rester stable", "Pas de basculement ; lest justifié", "À 5 m/s, dans toutes les positions et avec un vent de tous les côtés : coefficient de 2,3 au moins avec le boîtier sanglé (3 kg), de 5,0 avec 11 kg. Sans lest : 1,3 seulement", "Tenu, boîtier sanglé"),
        ("FC7", "Être démontable et transportable", "Vis, inserts ; pas de collage irréversible", "Boulons, vis et 13 inserts ; la tête se retire du trépied en desserrant deux vis", "Tenu, sauf l'aimant (écart 11)"),
        ("FC8", "Respecter les normes de dessin", "ISO 128 et ISO 1101", "26 feuilles, nomenclature comprise", "Tenu"),
    ], [11, 33, 37, 56, 33], centre=(0,))
    d.image(S.fast(), 158, "Diagramme FAST de la fonction principale : de la fonction à la solution.")
    d.h1("3. Architecture")
    d.p("Le tracker suit la chaîne du cahier des charges : base, pivot d'azimut, fourche, pivot d'élévation, cadre du panneau. Le panneau pivote entre les deux bras d'une fourche, sur un axe qui passe par le centre "
        "de gravité de tout ce qui bascule : le moteur n'a presque pas de poids à porter.")
    d.image(img("fourche_iso.png"), 92, "La tête, panneau à 40° d'élévation (modèle 3D).")
    d.image(S.cinematique(), 150, "Schéma cinématique, vu de face. Deux mobilités, une par moteur.")
    d.tableau(["Ensemble", "Pièces", "Plans"], [
        ("Base (fixe)", "Fond, mors, socle, couronne d'azimut, deux roulements 6806 ; serrée sur le manchon du trépied par deux vis M5", "TS-03, 07, 10, 11, 14, 28"),
        ("Fourche (tourne en azimut)", "Moyeu, bague, potence, deux bras, éclisse, deux paliers", "TS-02, 12, 13, 15 à 18, 20"),
        ("Bloc moteur (deux fois le même)", "Berceau, tige Tr10 × 3, deux 6800, deux bagues d'arrêt, accouplement, moteur 28BYJ-48", "TS-05, 19, 23"),
        ("Panneau (bascule)", "Cadre du SOL10P, deux ferrures, secteur denté, capteur solaire", "TS-04, 21, 22, 24, 26, 27"),
        ("Au pied du trépied", "Boîtier étanche : batterie, régulateur, fusibles, convertisseur, cartes de commande", "Schéma électrique, fiches d'interface"),
    ], [44, 88, 38])
    d.p("**Comment les efforts passent.** Chaque 608 ne retient le panneau que vers l'extérieur : à deux, ils le tiennent des deux côtés sans se contrarier. En azimut, le 6806 du haut porte le poids, celui du bas "
        "empêche la tête de se soulever ; leur écart de 32 mm reprend la poussée du vent.")
    d.image(S.chaines(), 140, "Chaîne d'information (en bleu) et chaîne d'énergie (en orange).")
    d.h1("4. Les sous-ensembles en images")
    d.image(img("explications", "fourche_structure_eclatee.png"), 98, "La fourche éclatée : tout passe par des boulons M5 qui traversent les pièces.")
    d.image(img("explications", "fourche_berceau_eclate.png"), 104, "Un bloc moteur éclaté. Le même sert aux deux axes et coulisse pour régler le jeu de la denture.")
    d.image(img("explications", "fourche_trepied_coupe.png"), 112, "La base serrée sur le trépied, en coupe. Le fond est posé sur la collerette ; deux vis M5 tirent le mors, qui serre le manchon contre le fond.")
    d.h1("5. Les choix et leurs raisons")
    d.h2("5.1. Mécanique")
    d.tableau(["Question", "Solutions comparées", "Choix", "Pourquoi"], [
        ("Porter le panneau", "Mât central ; fourche", "Fourche", "Première étude, sur un mât : centre de gravité à 56 mm de l'axe, 0,93 N·m rien que pour le poids, et un 28BYJ-48 n'en donnait que 0,50. Avec la fourche, il est à 0,2 mm"),
        ("Réduire", "Engrenages ; courroie ; vis sans fin", "Vis sans fin, 132 : 1", "Tout le rapport en un étage, et la vis bloque la roue même sans courant. Des engrenages iraient aussi, en deux étages (52 : 1) : même couple, 2,5 fois plus vite. Mais seul le petit réducteur du moteur retiendrait alors le panneau, et il faudrait plus de pièces"),
        ("La vis", "Imprimée ; tige d'acier", "Tige Tr10 × 3 à un filet", "Rendement de 0,37 au lieu de 0,25, pas d'usure, rien à usiner à part deux coupes à 105 mm"),
        ("La roue", "Dents droites ; hélicoïdales ; creusées autour de la tige", "132 dents hélicoïdales au pas de 3 mm", "Inclinées comme le filet, elles sont touchées deux fois plus que des dents droites. Des dents creusées demanderaient une roue en face de la tige à 0,2 mm près ; celles-ci acceptent 2 mm"),
        ("Pivot d'azimut", "Un 6202 ; deux 6806", "Deux 6806", "Passage de 14,6 mm au centre pour les câbles, et 32 mm d'écart contre le basculement"),
        ("Pivot d'élévation", "Un ou deux 608", "Deux 608, symétriques", "Recommandé par le cahier des charges ; le même palier des deux côtés"),
        ("Assemblage", "Vis dans des inserts ; boulons traversants", "Boulons M5", "Ils serrent le plastique entre une tête et un écrou, sans l'arracher. Les 13 inserts M3 ne tiennent que de petites pièces"),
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
        ("Montage", "Un micro-rupteur, un aimant et un capteur Hall ; le centre de l'azimut reste libre pour les câbles", "Un aimant et une carte en face, au bout de chaque axe, à 0,5 mm près"),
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
        "En simulation, le pire écart de l'année passe de 14,1° à 1,8° (note de calcul, § 8).")
    d.h1("8. Livrables")
    d.tableau(["Livrable demandé", "Où il est", "Ce qu'il reste à faire"], [
        ("Dossier de conception", "Ce document", "Noms du groupe, décisions du § 6"),
        ("Note de calcul", "Note_de_calcul", "La reprendre avec les moteurs mesurés (essai 1)"),
        ("Simulation SolidWorks", "Note de calcul, § 6.2 : toutes les données et les résultats attendus", "Faire l'étude du moyeu dans SolidWorks et comparer"),
        ("Justification DFAM", "Justification_DFAM", "Imprimer l'éprouvette et remplir la fiche des coupons"),
        ("Fichiers SolidWorks", "Pièces et assemblage en STEP, dans « Fichiers 3D (CAO)/Cas Terrestre (démonstration) »", "Refaire les pièces paramétrées et l'assemblage avec ses mobilités"),
        ("Plans et nomenclature", "Plans_et_nomenclature.pdf (26 feuilles A3)", "Noms et visas dans les cartouches"),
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
    mp5, mp20 = c.pv["moyeu seul, plein, 5 m/s", "moyeu"], c.pv["moyeu seul, plein, 20 m/s", "moyeu"]
    mi5 = c.pv["moyeu seul, comme imprimé, 5 m/s", "moyeu"]
    d.h1("1. Résultats")
    d.tableau(["Critère du cahier des charges", "Demandé", "Calculé", "Tenu ?"], [
        ("Marge des moteurs à 5 m/s", "≥ 2", f"{marge(e(5)['marge_mediane'])} en élévation, {marge(a(5)['marge_mediane'])} en azimut ; {marge(a(5)['marge_1_sur_100'])} dans le cas le plus faible sur 100", "oui"),
        ("Maintien moteur coupé", "à justifier", "Le réducteur retient 44 mN·m ; il n'en reçoit que 12, même à 20 m/s", "oui"),
        ("Résistance, poids et vent de 5 m/s", "coefficient ≥ 2", f"{fr(pv5['securite_en_travers'], 0)} au point le plus faible (moyeu)", "oui"),
        ("Déformation visible", "aucune", f"L'axe d'élévation bouge de {fr(pv5['deplacement_mm'], 1)} mm", "oui"),
        ("Basculement à 5 m/s, dans toutes les positions", "aucun", "Coefficient de 2,3 au moins avec le boîtier sanglé (3 kg), 5,0 avec 11 kg ; 1,3 sans lest", "oui, boîtier sanglé"),
        ("Tenue de la tête sur le trépied", "—", "Coefficient de 7,6 à 5 m/s ; la base ne glisse qu'à partir de 4,2 N·m", "oui"),
        ("Écart de pointage", "≤ 5°", "0,3° le plus souvent ; 14° au pire autour de midi, 53 jours par an", "non, ces midis-là"),
    ], [48, 26, 74, 22], centre=(1, 3))
    d.encadre("Tout est calculé, rien n'est encore mesuré. Les deux données les moins sûres sont le frottement de la tige sur le PETG et le couple réel de chaque moteur : les essais 1 et 5 les mesurent.")
    d.h1("2. Données et hypothèses")
    d.tableau(["Donnée", "Valeur", "Origine"], [
        ("Couple du 28BYJ-48 de 12 V, à 120 demi-pas par seconde", "34,3 mN·m au moins", "Fiche technique ; à vérifier sur chaque moteur"),
        ("Réducteur du moteur", "63,68 : 1, soit 4076 demi-pas par tour", "Fiche technique"),
        ("Couple que le moteur retient, coupé", "44 mN·m au moins (450 gf·cm)", "Fiche technique"),
        ("Panneau SOL10P", "1,16 kg ; 356 × 253 × 30 mm", "Pesé ; fiche du fabricant"),
        ("Masses et centres de gravité", "§ 3.2", "Volumes de la CAO, pièces imprimées à leur masse tranchée"),
        ("Frottement tige d'acier et PETG graissé", "0,10 à 0,33 ; le plus probable 0,18", "Essais publiés sur des matières proches : hypothèse"),
        ("Résistance du PETG imprimé", "45 MPa dans les couches ; 16 MPa en travers", "Fiches de fabricants, éprouvettes imprimées"),
        ("Raideur du PETG imprimé", "1900 MPa ; coefficient de Poisson 0,38", "Valeurs courantes : hypothèse"),
        ("Air", "1,2 kg/m³ ; coefficient de force 1,2 pour une plaque", "Valeurs usuelles"),
    ], [60, 56, 54])
    d.h1("3. Efforts à vaincre")
    d.h2("3.1. Le vent")
    d.p("Un vent de vitesse v pousse le panneau, face à lui, avec une force :")
    d.formule(f"F = ½ · ρ · Cx · S · v² = 0,5 × 1,2 × 1,2 × {fr(c.s, 4)} × v²")
    d.tableau(["Vent", "5 m/s (cahier des charges)", "8 m/s (limite de suivi)", "10 m/s", "20 m/s (panneau à plat conseillé)"],
              [("Force sur le panneau", *(f"{fr(c.vent(v), 1 if v > 5 else 2)} N" for v in (5, 8, 10, 20))),
               ("Couple à l'axe d'élévation", *(f"{fr(VM.VENT_10['élévation'] * (v / 10) ** 2)} N·m" for v in (5, 8, 10, 20))),
               ("Couple à l'axe d'azimut", *(f"{fr(VM.VENT_10['azimut'] * (v / 10) ** 2)} N·m" for v in (5, 8, 10, 20)))], [38, 36, 32, 26, 38], centre=(1, 2, 3, 4))
    d.p(f"Le cahier des charges annonçait 1,7 N environ : on retrouve {fr(c.vent(5))} N. Cette force ne passe pas toujours par le centre. En vent oblique, le point où elle s'applique se décale de 5 à 8 cm : c'est ce qui fait tourner "
        "les axes. À 10 m/s, cela donne 0,35 N·m en élévation (plus 0,03 parce que l'axe est à 8 mm du plan du panneau) et 0,50 N·m en azimut ; ces couples varient comme v².")
    d.h2("3.2. Le balourd")
    d.tableau(["Ensemble", "Masse", "Centre de gravité"], [
        ("Ce qui bascule : panneau, ferrures, secteur, capteur", "1,37 kg", "à 0,2 mm de l'axe d'élévation"),
        ("Structure : bras, potence, éclisse, moyeu, paliers, visserie", "0,88 kg", ""),
        ("Deux blocs moteurs", "2 × 0,25 kg", ""),
        ("Base fixe : socle, fond, couronne, 6806", "0,31 kg", ""),
        ("**Tête complète**", "**3,07 kg**", "à 18 mm au plus de l'axe d'azimut"),
    ], [96, 28, 46], centre=(1,))
    d.p("Le balourd est le couple du poids quand le centre de gravité n'est pas sur l'axe :")
    d.formule("C = m · g · d = 1,37 × 9,81 × 0,0002 = 0,003 N·m   (et 0,04 N·m si l'impression le décale de 3 mm)")
    d.h2("3.3. Les frottements et les câbles")
    d.p("Roulements 608 : 0,001 à 0,004 N·m. Roulements 6806 : 0,01 à 0,04 N·m. Câbles souples qui se plient : 0 à 0,05 N·m en élévation, 0 à 0,08 en azimut. Si le trépied est penché, le poids de la tête pousse aussi l'azimut : "
        "0,02 N·m pour 2,5°.")
    d.h2("3.4. Couple nécessaire sur chaque axe")
    ligne = lambda t, x, y: (t, x, y)
    d.tableau(["À 5 m/s, cas courant (N·m)", "Élévation", "Azimut"], [
        ligne("Balourd (centre de gravité à 2 mm) ; dévers du trépied", "0,028", "0,020"), ligne("Câbles", "0,025", "0,040"), ligne("Roulements", "0,002", "0,025"), ligne("Vent", "0,095", "0,100"),
        ligne("**Total**", f"**{fr(e(5)['necessaire_median'], 3)}**", f"**{fr(a(5)['necessaire_median'], 3)}**")], [90, 40, 40], centre=(1, 2), pale=(4,))
    d.h1("4. Réduction et couple disponible")
    d.p("La tige avance d'un filet par tour et fait tourner la roue d'une dent : avec 132 dents, le rapport est de **132 : 1**. Les dents sont hélicoïdales, inclinées de 6,4° à droite comme le filet. La pente du filet et le rendement s'en déduisent :")
    d.formule("tan γ = pas / (2π · r) = 3 / (2π × 4,25) = 0,112   soit   γ = 6,4°")
    d.formule("η = tan γ · (cos α – μ · tan γ) / (μ + cos α · tan γ) = 0,37   pour μ = 0,18 et α = 15°")
    d.p("**Moteur.** La fiche garantit 34,3 mN·m à 12 V. En service, la batterie donne 12,6 V, la puce ULN2003A en perd 0,9 V et la bobine chauffe : il reste 27 mN·m, dont 1,7 perdu dans les roulements de la tige et l'accouplement. À la roue, avec un frottement moyen de 0,20 (η = 0,34) :")
    d.formule("C = (27,1 – 1,7) × 10⁻³ × 132 × 0,34 = 1,14 N·m")
    d.p("**Vitesse.** À 120 demi-pas par seconde, le panneau tourne à 120 / 4076 / 132 × 360 = **0,080°/s** : 90° en 19 minutes. Un demi-pas fait 0,0007°. C'est lent, mais le Soleil ne fait que 0,004°/s.")
    d.h2("Marges")
    d.tableau(["Vent", "Élévation : nécessaire", "marge", "1 cas sur 100", "Azimut : nécessaire", "marge", "1 cas sur 100"],
              [(("sans vent" if v == 0 else f"{v} m/s"), f"{fr(e(v)['necessaire_median'])} N·m", marge(e(v)["marge_mediane"]), marge(e(v)["marge_1_sur_100"]), f"{fr(a(v)['necessaire_median'])} N·m", marge(a(v)["marge_mediane"]),
                marge(a(v)["marge_1_sur_100"])) for v in (0, 5, 8, 10)], [22, 30, 18, 24, 30, 18, 24], centre=(1, 2, 3, 4, 5, 6), pale=(1,))
    d.p("Ces marges viennent de 200 000 tirages au hasard de toutes les incertitudes à la fois : batterie de 11,5 à 13,8 V, moteur de 25 à 45 mN·m, frottement, câbles, centre de gravité décalé, vent plus ou moins fort. « 1 cas sur 100 » est le "
        "plus défavorable sur cent. **Sans graisse, la marge tombe à ×2,5** : graisser les tiges est obligatoire.")
    d.image(img("verification_moteurs", "vent.png"), 136, "Couple disponible et couple nécessaire selon le vent. Les bandes couvrent 98 cas sur 100.")
    d.h1("5. Maintien moteur coupé")
    d.p("Le programme coupe les moteurs entre deux corrections. Deux choses retiennent alors le panneau :")
    d.puces("**La vis.** Elle ne peut pas être entraînée par la roue dès que μ > tan γ · cos α = 0,11. Avec une graisse ordinaire (0,18), elle bloque.",
            "**Le moteur.** Même si le frottement était nul, le couple qui remonte jusqu'à lui serait divisé par 132. À 20 m/s, la roue pousse 1,56 N·m, soit 12 mN·m à l'arbre ; le moteur coupé en retient au moins 44. Coefficient : **3,7**.")
    d.h1("6. Résistance des pièces")
    d.p("Le PETG imprimé tient 45 MPa quand on tire dans le plan des couches, mais 16 MPa seulement quand on les écarte. Les deux sont vérifiés partout. Une pièce remplie à 40 % est calculée comme elle est imprimée : une paroi pleine de 1,8 mm et un cœur "
        "cinq fois plus souple.")
    d.h2("6.1. Poids et vent de 5 m/s : toute la structure")
    noms = ["moyeu", "bras droit", "éclisse", "bras gauche", "potence", "berceau d'élévation", "palier droit"]
    d.tableau(["Pièce", "Contrainte à 5 m/s", "en travers des couches", "Coefficient", "Contrainte à 20 m/s", "en travers des couches", "Coefficient"],
              [(n[0].upper() + n[1:], *(x for v in (5, 20) for q in [c.pv[f"structure, {v} m/s", n]] for x in (f"{fr(q['von_mises_MPa'])} MPa", f"{fr(q['en_travers_des_couches_MPa'])} MPa",
                                                                                              fr(min(q["securite"], q["securite_en_travers"]), 0 if v == 5 else 1)))) for n in noms],
              [34, 25, 24, 19, 25, 24, 19], centre=(1, 2, 3, 4, 5, 6), pale=(0,))
    d.p(f"À 5 m/s, la pièce la plus chargée travaille **{fr(pv5['securite_en_travers'], 0)} fois** en dessous de sa limite. À 20 m/s (72 km/h), le coefficient reste de {fr(pv20['securite_en_travers'], 1)}, mais le trépied aurait basculé bien avant (§ 7).")
    d.p(f"**Vérification à la main.** Au ras de la bride, le tube du moyeu (Ø29,95 et Ø14,6, percé de 4 trous Ø4,4) a un moment quadratique de {fr(c.i_tube / 1000, 1)} × 10³ mm⁴ et reçoit {fr(c.tube[5][0], 2)} N·m à 5 m/s : {fr(c.tube[5][1], 1)} MPa de traction. "
        f"Les éléments finis trouvent {fr(mp5['en_travers_des_couches_MPa'], 1)} MPa au coin, où la contrainte se concentre : les deux calculs vont ensemble.")
    d.image(img("verification_moteurs", "poids_et_vent.png"), 134, "Contraintes sous le poids et un vent de 5 m/s (éléments finis, CalculiX). La pièce la plus chargée est le moyeu, là où le tube rejoint la bride.")
    d.h2("6.2. L'étude à refaire dans SolidWorks : le moyeu")
    d.p("Le cahier des charges demande une étude statique SolidWorks (poids et vent) d'une pièce critique. Le moyeu convient : c'est la plus chargée, et tout le poids et tout le vent passent par son tube. Voici de quoi la faire, et ce qu'elle doit donner.")
    d.tableau(["Étape", "Réglage"], [
        ("Pièce", "« a_imprimer/Moyeu.step » (plan TS-12), ouverte dans SolidWorks. L'ergot de butée sert de repère"),
        ("Matériau", "Personnalisé, élastique linéaire isotrope : module 1900 MPa, Poisson 0,38, masse volumique 1270 kg/m³, limite de traction 45 MPa. Comparer aussi la contrainte le long du tube à 16 MPa, car les couches sont en travers"),
        ("Fixations", "Géométrie fixe sur deux bandes du tube, larges de 7 mm, à la place des roulements 6806 : la première au bout du tube, la seconde de 32 à 39 mm du bout (outil « Ligne de séparation »)"),
        ("Poids", f"Charge distante sur la face plate de la bride (Ø95) : {fr(c.poids_moyeu, 1)} N, vers le tube, appliquée à 9,9 mm de l'axe du côté opposé à l'ergot, et à 17,3 mm sur le côté"),
        ("Vent", "Charge distante sur la même face : 1,82 N à 5 m/s (29,1 N à 20 m/s), parallèle à la face, dirigée à l'opposé de l'ergot, à 217 mm au-dessus d'elle"),
        ("Maillage", "Éléments de 3 mm, basés sur la courbure"),
        ("Résultat attendu à 5 m/s", f"von Mises maximal {fr(mp5['von_mises_MPa'], 1)} MPa ; traction le long du tube {fr(mp5['en_travers_des_couches_MPa'], 1)} MPa ; déplacement de la bride {fr(mp5['deplacement_mm'], 3)} mm. Coefficients : {fr(mp5['securite'], 0)} et {fr(mp5['securite_en_travers'], 0)}"),
        ("Résultat attendu à 20 m/s", f"{fr(mp20['von_mises_MPa'], 1)} MPa ; {fr(mp20['en_travers_des_couches_MPa'], 1)} MPa ; {fr(mp20['deplacement_mm'], 3)} mm. Coefficients : {fr(mp20['securite'], 1)} et {fr(mp20['securite_en_travers'], 1)}"),
        ("Hypothèse FDM à écrire", f"SolidWorks calcule une pièce pleine. Rempli à 40 %, le moyeu travaille 1,2 à 1,35 fois plus ({fr(mi5['von_mises_MPa'], 1)} MPa au lieu de {fr(mp5['von_mises_MPa'], 1)}) : multiplier les contraintes par 1,35. Les vis M4 × 60 qui compriment le tube ne sont pas comptées : c'est prudent"),
    ], [40, 130])
    d.p("Le maximum est dans un angle vif : il monte un peu quand on affine le maillage. Un écart de 15 % entre les deux logiciels est normal ; au-delà, revoir les fixations.")
    d.h2("6.3. Moteur bloqué, et arrivée sur une butée")
    d.p("Un moteur qui cale pousse bien plus que le vent. Chaque pièce a donc aussi été calculée avec un moteur bloqué à fond : un moteur courant (2,9 N·m à la roue), puis le plus fort imaginable (6,5 N·m : 45 mN·m, batterie à 14,4 V, deux bobines alimentées, graisse parfaite).")
    d.tableau(["Pièce", "Moteur courant", "Coefficient", "Le plus fort imaginable", "Coefficient"],
              [(l["piece"], f"{fr(float(l['moteur_courant_bloque_MPa']), 1)} MPa", fr(45 / float(l["moteur_courant_bloque_MPa"]), 1), f"{fr(float(l['moteur_le_plus_fort_bloque_MPa']), 1)} MPa", fr(45 / float(l["moteur_le_plus_fort_bloque_MPa"]), 1)) for l in c.casse],
              [66, 27, 22, 33, 22], centre=(1, 2, 3, 4))
    d.p("**Un seul capteur d'origine par axe suffit-il ?** Oui. Le vrai programme a été essayé dans un simulateur avec une position volontairement fausse : 8° vers le haut en élévation, 10° de chaque côté en azimut. Chaque fois, la tête arrive sur la butée imprimée "
        "(94,5° et ± 170,6°), le moteur cale 15 à 33 secondes puis se coupe, et l'erreur est vue le soir même au passage sur l'origine. Contre la butée, le coefficient reste d'au moins 2,4 avec un moteur courant, et de 1,4 (sur une dent) avec le plus fort imaginable.")
    d.h2("6.4. La base serrée sur le trépied")
    d.p("Le fond est posé sur la collerette du trépied. Deux vis M5 tirent le mors et serrent le manchon entre les deux pièces, avec 500 N chacune (0,8 N·m à la clé, dont environ 0,3 pour l'écrou frein). "
        "Les deux pièces sont imprimées pleines. Le calcul ne compte pas l'aide de la collerette : c'est prudent.")
    noms_cas = {"serrage": "Serrage seul", "rafale, dans l'axe des boulons, serrage compris": "Rafale de 14,8 m/s, dans l'axe des vis", "rafale, en travers, serrage compris": "Rafale de 14,8 m/s, en travers",
                "moteur courant bloqué, serrage compris": "Moteur courant bloqué", "moteur le plus fort bloqué, serrage compris": "Moteur le plus fort bloqué"}
    val = {(l["calcul"], l["piece"]): l for l in c.base}
    d.tableau(["Cas (serrage compris)", "Fond", "en travers des couches", "Mors", "en travers des couches", "Coefficient le plus faible"],
              [(t, *(f"{fr(float(val[k, q][x]), 1)} MPa" for q in ("fond", "mors") for x in ("von_mises_MPa", "en_travers_des_couches_MPa")),
                fr(min(float(val[k, q][x]) for q in ("fond", "mors") for x in ("securite", "securite_en_travers")), 1)) for k, t in noms_cas.items()], [50, 22, 28, 22, 28, 20], centre=(1, 2, 3, 4, 5))
    d.p("**Glissement.** Chaque côté pousse le manchon avec 1000 N. Avec un frottement de 0,2, la base tourne à partir de 0,2 × 2000 × 0,0104 = **4,2 N·m**. Le vent de 5 m/s en demande 0,13 et un moteur courant bloqué 2,9 : elle ne bouge pas. "
        "Avec le moteur le plus fort imaginable (6,5 N·m), elle glisserait avant de casser : il faudrait seulement refaire l'orientation.",
        "**Basculement de la tête sur le trépied.** Pour la décoller de la collerette, il faut 8,5 N·m. Le vent de 5 m/s et le balourd en donnent 1,1 (coefficient de 7,6), et une rafale de 14,8 m/s 5,6 (coefficient de 1,5) : le trépied, même lesté de 11 kg, bascule avant que la base ne bouge. Avec le vent sévère du § 7, dans toutes les positions, la base reçoit au plus 1,5 N·m à 5 m/s et 3,2 à 8 m/s.",
        "**Ce qui reste à vérifier.** Le plastique du manchon n'est pas connu ; il travaille à 20 MPa environ. Ne pas serrer plus que prévu, et faire l'essai 8 avant de monter la tête.")
    d.h2("6.5. Roulements")
    d.tableau(["Roulement", "Effort à 5 m/s", "Pire cas", "Charge statique admise"], [
        ("6806, azimut", "27 N", f"{fr(c.roulement, 0)} N (vent de 20 m/s)", "2 900 N"),
        ("608, élévation", "7 N", "45 N (moteur bloqué)", "1 370 N"),
        ("6800, poussée de la tige", "2,4 N", "45 N (moteur bloqué), 102 N avec le plus fort", "585 N, dont la moitié en poussée"),
    ], [44, 32, 56, 38], centre=(1, 2, 3))
    d.p("Charges admises : valeurs courantes des catalogues pour ces dimensions. Les roulements sont choisis pour leur taille, pas pour leur force : à 5 m/s, ils travaillent à moins d'un centième de ce qu'ils tiennent.")
    d.h1("7. Stabilité au basculement")
    d.image(S.basculement(), 112, "Équilibre du trépied sans lest, dans la position la plus défavorable, avec le vent courant.")
    d.p("**Toutes les positions sont calculées** : 11 591, sur toute la course des deux axes, avec un vent venant de 72 directions. Le vent « courant » pousse au centre du panneau, avec un coefficient de force de 1,2. "
        "Le vent « sévère » suit la norme NF EN 1991-1-4 (§ 7.4.3, panneaux de signalisation) : coefficient de 1,8, force décalée d'un quart du panneau ; il est aussi incliné de 10°, avec 30 % de traînée en plus sur la tête et les jambes. "
        "Le tableau donne la pire de toutes les positions. Le coefficient est ce qui retient divisé par ce qui renverse.")
    x = lambda l, k, n=0: fr(float(c.debout[l, "courant"][k]), n) + " / " + fr(float(c.debout[l, "sévère"][k]), n)
    d.tableau(["Lest sous le trépied", "Pente de basculement", "À 5 m/s, coefficient courant / sévère", "Vent qui renverse, courant / sévère", "Panneau à plat, courant / sévère"],
              [(t, fr(float(c.debout[l, "courant"]["pente_limite_sans_vent_deg"]), 1) + "°", x(l, "coefficient_5_m_s", 1), x(l, "vent_de_basculement_km_h") + " km/h", x(l, "vent_de_basculement_panneau_a_plat_km_h") + " km/h")
               for l, t in (("sans lest", "Aucun"), ("boîtier électronique, 3 kg", "Boîtier électronique, 3 kg"), ("boîtier et deux sacs, 11 kg", "Boîtier et deux sacs de sable, 11 kg"))], [44, 28, 34, 34, 30], centre=(1, 2, 3, 4))
    d.image(img("verification_moteurs", "stabilite_positions.png"), 142, "À gauche, le coefficient dans chaque position, à 5 m/s, avec 3 kg de lest. À droite, le vent qui renverse, au pire azimut. Vent sévère.")
    d.p("**Le lest de 3 kg, le boîtier lui-même, suffit pour la démonstration, à condition de le sangler** : coefficient de 2,3 au moins. Si toutes les estimations étaient fausses dans le mauvais sens (trépied de 0,6 kg, 6 cm plus haut, pieds à 22 cm), "
        "sur un sol penché de 3°, il resterait 1,6. Sans lest, le coefficient tombe à 1,3, et sous 1 sur ce sol penché : à éviter dehors. Le lest de 11 kg est conseillé dès que la tête reste dehors ; il permet de suivre jusqu'à 8 m/s (coefficient de 2,0). "
        "Au-delà, le panneau se met à plat, jusqu'à 50 km/h (coefficient de 1,6) ; plus haut, on rentre le tracker.",
        "Le trépied n'est pas une embase dessinée par le groupe : si l'enseignant demande une embase, ce paragraphe est à refaire avec ses cotes.",
        "**Cotes du trépied.** Le haut est relevé sur photos. L'écart des pieds (230 mm de l'axe) a été mesuré ; la hauteur de la collerette (540 mm) et la masse (0,8 kg) sont estimées. "
        "Les mesurer sur le vrai trépied, jambes ouvertes et colonne descendue : plus lourd ou plus large, il tiendrait mieux.")
    d.h1("8. Précision de pointage")
    d.tableau(["Source d'écart", "Valeur"], [
        ("Calcul de la position du Soleil, de 2026 à 2050", "0,02° au pire, comparé à l'algorithme de référence du NREL"),
        ("Une correction n'est faite qu'à partir de", "0,25°"), ("Jeu de la denture (0,30 mm)", "0,27° au panneau"), ("Un demi-pas du moteur", "0,0007°"),
        ("Trépied mal orienté ou pas de niveau", "Appris par le programme dès le premier rayon de soleil ; ensuite, le calcul seul reste juste à 3° près quand un nuage passe"),
        ("**Écart total, en simulation**", "**0,3° le plus souvent ; 4,7° au pire les jours où le Soleil frôle le zénith**"),
    ], [70, 100])
    d.h2("L'exception : midi, en été")
    d.image(S.midi(), 128, "Le 21 décembre. À gauche, le ciel vu de dessus, zénith au centre. À droite, l'écart de pointage : programme actuel, et demi-tour commencé en avance.")
    d.p("**Pourquoi.** De fin novembre à mi-janvier, le Soleil de midi passe au sud du zénith (à 2,5° le 21 décembre). Or l'azimut ne fait pas un tour complet : à cause des câbles et des butées, il s'arrête 12° avant le sud, de chaque côté. "
        "Le Soleil traverse cette zone en quelques minutes ; la tête, elle, doit repasser par le nord, 270° environ. À 0,080°/s, cela prend près d'une heure. Pendant ce temps, l'écart monte jusqu'à 14° ; il dépasse 5° pendant 44 minutes au plus.",
        "**Conséquence.** 53 jours par an sont touchés, du 26 novembre au 17 janvier à un jour près. L'énergie perdue est négligeable (0,2 % ces jours-là), mais la limite de 5° est dépassée. La soutenance de mai n'est pas concernée : le Soleil passe alors au nord, à 50° de hauteur.",
        "**Décision.** La V1 garde ce comportement. La V2 devra viser aussi le sud, avec deux changements : une course de **385°** au lieu de 336° (butée flottante, boucle de câbles plus longue), "
        "et un départ un peu avant midi, car près du zénith le Soleil change de côté plus vite que la tête.")
    d.tableau(["Sur un an, en simulation", "Pire écart", "Jours à plus de 5°"], [
        ("V1", "14,1°", "53"), ("Course de 385° seule", "6,3°", "3"), ("Départ avant midi seul, sans toucher à la mécanique", "3,8°", "0"), ("**Les deux ensemble (V2)**", "**1,8°**", "**0**")], [100, 35, 35], centre=(1, 2))
    d.h1("9. D'où viennent les calculs (dossier « scripts »)")
    d.tableau(["Calcul", "Programme", "Calcul", "Programme"], [
        ("Couples, marges, balourd", "verification_moteurs.py", "**Moteur bloqué, butées, dents**", "verification_casse.py"),
        ("Poids et vent, moyeu seul", "dossier_l3/poids_et_vent.py", "**Basculement**", "verification_positions.py"),
        ("Base serrée sur le trépied", "verification_base.py", "**Soleil, arrivée sur les butées**", "essai_programme_heltec.py"),
        ("Passage de midi", "dossier_l3/midi.py", "", "")], [40, 43, 46, 41])
    return d.fermer()


# ---------------------------------------------------------------------------
# 3. JUSTIFICATION DFAM

PIECES = [  # nom, fichier, dimensions du fichier STL (mm), remplissage, temps, masse, face posée, raison
    ("Bras droit", "150 × 200 × 40", "40 %", "16 h 40", 210, "Couché, sur le grand côté", "Le vent et le poids plient le bras dans le plan des couches"),
    ("Bras gauche", "140 × 200 × 40", "40 %", "15 h 10", 193, "Couché, sur le grand côté", "Le même que le droit, sans les trous du berceau"),
    ("Potence", "40 × 116 × 24", "40 %", "5 h 40", 66, "À plat", "Bloc serré par les boulons : ses couches sont comprimées"),
    ("Éclisse", "150 × 40 × 5", "40 %", "2 h 00", 25, "À plat", "Plaque : elle est tirée dans le plan des couches"),
    ("Moyeu", "95 × 101 × 56", "40 %", "7 h 00", 81, "Bride en bas, tube vers le haut", "Les couches sont en travers du tube : quatre vis M4 × 60 les gardent comprimées"),
    ("Bague du moyeu", "33 × 33 × 4,5", "40 %", "0 h 15", 3, "À plat", "Rondelle comprimée"),
    ("Socle", "62 × 62 × 53,5", "40 %", "5 h 50", 74, "Debout, ouverture en bas", "Logements de roulement bien ronds ; cône à 45° au lieu d'un support"),
    ("Fond du socle", "62 × 62 × 18", "100 %", "2 h 30", 36, "À l'envers, le toit sur le plateau", "Le serrage tire dans le plan des couches ; le logement du mors s'ouvre vers le haut"),
    ("Mors du trépied", "42 × 24 × 16", "100 %", "0 h 55", 14, "À l'envers, logements d'écrou vers le haut", "Le même effort que le fond, dans le plan des couches"),
    ("Couronne d'azimut", "128 × 128 × 16,5", "100 %", "7 h 20", 126, "À plat, dents dans le plan des couches", "Une dent travaille en flexion : ses couches ne doivent pas s'ouvrir"),
    ("Ferrure et secteur", "93 × 93 × 22,5", "100 %", "5 h 00", 80, "À plat, dents dans le plan des couches", "Porte le couple du moteur d'élévation"),
    ("Ferrure gauche", "39 × 44 × 12", "100 %", "1 h 20", 20, "À plat", "Porte la moitié du poids du panneau"),
    ("Berceau (2)", "122 × 48 × 45", "100 %", "2 × 5 h 40", 154, "Sur la face extérieure", "La poussée de la tige reste dans le plan des couches ; trous horizontaux en goutte"),
    ("Palier (2)", "78 × 50 × 36", "100 %", "2 × 3 h 20", 97, "Sur la face extérieure, logement vers le haut", "Le doigt de butée est poussé dans le plan des couches"),
    ("Support du fin de course", "83 × 49 × 24", "40 %", "0 h 55", 11, "Sur la semelle", "Ne porte que le micro-rupteur"),
    ("Capteur solaire, boîtier", "32 × 32 × 29", "100 %, noir", "1 h 20", 18, "Croix vers le haut", "Il doit être opaque : plein, en PETG noir"),
    ("Capteur solaire, équerre", "36 × 32 × 19", "40 %", "0 h 40", 8, "Plaque sur le plateau", "Ne porte que le capteur"),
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
        ("Buse, couche", "0,4 mm ; 0,2 mm", "Le réglage le plus courant : facile à refaire au FabLab"),
        ("Périmètres", "4, soit 1,8 mm de peau pleine", "Une pièce pliée travaille surtout en surface ; et 1,6 mm au moins est demandé"),
        ("Couches pleines", "5 dessus, 4 dessous", "1,0 et 0,8 mm : assez pour poser une tête de vis"),
        ("Remplissage", "100 % ou 40 % en gyroïde", "Plein pour ce que le moteur force ; à 40 %, un berceau monterait de 8 à 13 MPa. Ailleurs, un cœur à 40 % suffit et économise deux cinquièmes de la matière"),
        ("Supports", "aucun", "Ponts de 6 mm au plus, pentes à 45°, trous horizontaux en goutte"),
        ("Autres", "compensation de la patte d'éléphant 0,2 mm ; bordure sous les bras", "La première couche s'écrase et bouche les trous ; les longues pièces se soulèvent aux coins"),
    ], [32, 52, 86])
    d.h1("3. Pièce par pièce")
    d.p("Une pièce imprimée résiste trois fois moins quand on écarte ses couches que quand on tire dedans (16 MPa contre 45). L'orientation est donc choisie pour que l'effort principal reste dans le plan des couches.")
    d.tableau(["Pièce", "Dimensions (mm)", "Remplissage", "Temps", "Masse", "Posée", "Pourquoi"], [(n, dim, r, t, f"{m} g", p, q) for n, dim, r, t, m, p, q in PIECES], [26, 26, 22, 17, 12, 27, 44], taille=7.8, centre=(1, 2, 3, 4))
    d.p("**Total : 19 pièces, 91 heures, 1,2 kg.** La plus grande fait 200 mm : elle tient dans la limite du cahier des charges et sur un plateau de 210 × 210 mm. Temps et masses : PrusaSlicer, imprimante courante.")
    d.image(img("fourche_pieces_a_imprimer.png"), 150, "Les pièces dans leur sens d'impression.")
    d.h1("4. Parois")
    d.p("Règle : 1,6 mm sur les pièces structurelles, 1,2 mm ailleurs. Elle est tenue partout, sauf dans trois zones, mesurées sur les fichiers STL :")
    d.tableau(["Où", "Épaisseur", "Règle", "Pourquoi c'est suffisant"], [
        ("Sommet des dents, couronne et secteur", "0,8 mm", "1,6 mm", "Forme imposée par le filet de la tige. Le trancheur le remplit de deux cordons côte à côte. C'est la seule zone mince qui force : 19 MPa moteur bloqué, coefficient de 2,4"),
        ("Plancher du capteur solaire, au-dessus des photodiodes", "1,0 mm", "1,2 mm", "Ne porte rien. Plus épais, il ferait de l'ombre aux photodiodes. Le trancheur y pose 5 couches pleines"),
        ("Fond de 2 trous d'insert du palier", "1,25 mm", "1,6 mm", "Ces vis M3 ne tiennent que le micro-rupteur. Le trancheur remplit la zone à 96 %"),
    ], [52, 24, 18, 76], centre=(1, 2))
    d.p("Le toit du fond, qui sépare les fils du manchon, fait 1,2 mm : il ne porte rien. Les trois zones du tableau sont à montrer à l'enseignant (dossier de conception, écart 10).")
    d.h1("5. Jeux et ajustements")
    d.p("Aucun axe ne tourne plastique contre plastique : tout tourne sur des roulements. Les jeux ne concernent que la denture, les pièces qui coulissent au réglage et les logements de roulement. Pas de tolérance ISO de type H7 : les cotes se règlent sur l'éprouvette.")
    d.tableau(["Ajustement", "Cote imprimée", "Jeu", "Pourquoi"], [
        ("Denture et tige", "0,15 mm de matière en moins par flanc ; entraxe + 0,1 mm", "0,30 mm", "Il en reste même si tous les défauts d'impression s'ajoutent"),
        ("Berceaux et paliers sur les bras", "40,3 mm pour un bras de 40", "0,15 mm par côté", "Ils coulissent à la main au réglage, puis quatre boulons les serrent"),
        ("Logements 608, 6800 et 6806", "diamètre du roulement + 0,15 mm", "serré", "Un trou imprimé sort plus petit que dessiné"),
        ("Tube du moyeu dans les 6806", "Ø29,95 pour 30", "serré léger", "Un arbre imprimé sort plus gros"),
        ("Logements d'écrou M5", "8,25 mm sur plats pour 8", "0,25 mm", "L'écrou entre à la main et ne tourne pas"),
        ("Trous de passage", "M3 : 3,5 ; M4 : 4,4 ; M5 : 5,6 ; M8 : 8,3", "0,3 à 0,6 mm", "Pas de perçage après impression"),
        ("Fond et mors sur le manchon du trépied", "diamètre du manchon + 0,3 mm (Ø21,3 en bas, Ø20,95 en haut)", "0,3 mm, puis serré", "Le manchon est relevé sur photos : le mesurer avant d'imprimer. Le serrage rattrape 1 mm"),
        ("Trous d'insert M3", "Ø4,0 × 6,5 ou 3,8 mm", "0,6 mm de serrage", "Le plastique fond autour du laiton"),
    ], [44, 56, 26, 44])
    d.h1("6. Coupons d'essai, à remplir", page=True)
    d.p("L'éprouvette (« Eprouvette_Ajustements.stl », 1 h 30, 19 g) s'imprime **avant toute autre pièce**, sur la même machine, avec le même filament et les mêmes réglages.")
    d.image(K.eprouvette(), 150, "L'éprouvette vue de dessus : un morceau de denture, quatre logements de roulement, un logement d'écrou et un trou.")
    d.champs("Imprimante", "Filament, marque", "Température", "Date, visa")
    d.tableau(["Coupon", "Cote prévue", "Cote mesurée", "Essai", "Trop serré", "Bon", "Trop libre"], [
        ("6800, cote réduite", "Ø19,05", "", "Un 6800 entre en forçant à la main", "☐", "☐", "☐"), ("6800, cote des pièces", "Ø19,15", "", "idem", "☐", "☐", "☐"), ("6800, cote augmentée", "Ø19,25", "", "idem", "☐", "☐", "☐"),
        ("608", "Ø22,15", "", "Un 608 entre en forçant à la main", "☐", "☐", "☐"), ("Écrou M5", "8,25 sur plats", "", "L'écrou entre et ne tourne pas", "☐", "☐", "☐"), ("Trou de la tige", "Ø10,2", "", "La tige passe sans jeu sensible", "☐", "☐", "☐"),
        ("Denture, 15 dents", "jeu 0,30", "", "La tige roule dessus, à fond, sans forcer", "☐", "☐", "☐")], [34, 23, 23, 46, 15, 13, 16], centre=(1, 2, 4, 5, 6), hauteur=8.5)
    d.p("**Ensuite.** Si le 6800 va mieux dans un autre logement que celui du milieu, reporter l'écart dans « AJUSTEMENTS » (generate_tracker.py), D608 et D6800 (generate_fourche.py), puis régénérer les pièces. Le 6806 n'est pas sur l'éprouvette : lui appliquer la même correction. "
        "Si la tige coince dans la denture, baisser le débit de 2 à 3 % et recommencer : ne pas imprimer la couronne (7 h) avant que ce soit bon.")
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
            ("Place actuelle", "Couchée au fond du boîtier étanche, au pied du trépied : elle sert de lest (3 kg avec le boîtier)"),
            ("Fixation", "Sangle à boucle de 25 mm, ou deux équerres vissées au fond"),
            ("Raccordement", "Deux cosses, fil AWG 18 ; fusible F2 à moins de 10 cm du +"),
            ("Contraintes", "Étanche, jamais tête en bas ; à l'ombre ; aérateur dans le boîtier pour les gaz de fin de charge"),
        ], ["Longueur × largeur × hauteur, bornes comprises", "Masse", "Type et largeur des cosses"],
         "Le cahier des charges demande la batterie **dans l'embase**. Avec le trépied, elle est dans le boîtier. Si une embase est exigée, il manque environ 5 mm de hauteur sous la tête."),
        ("Régulateur de charge", "E fournit · M fixe", K.regulateur, [
            ("Encombrement, masse", "110 × 80 × 25 mm (Velleman SOL10UC3, 10 A) ; masse à peser"),
            ("Place", "Vissé sous la porte du boîtier ; jamais devant la batterie (70 + 35 mm dépassent les 80 mm de profondeur)"),
            ("Fixation", "4 vis inox M3 ou M4, rondelle d'étanchéité sous la tête, écrou frein ; ou adhésif double face d'extérieur"),
            ("Raccordement", "6 fils souples par la charnière, dans une gaine spirale, avec une boucle de 20 cm. Brancher la batterie en premier, puis le panneau, puis la sortie LOAD"),
            ("Contraintes", "55 °C au plus : boîtier clair, à l'ombre. Accès et voyants : porte ouverte"),
        ], ["Entraxes et diamètre des trous de fixation", "Position et taille des bornes", "Masse"], None),
        ("Convertisseur 12 V vers 5 V", "E fournit · I câble · M rien à imprimer", K.convertisseur, [
            ("Encombrement, masse", "18 × 13 × 5 mm environ, quelques grammes"),
            ("Place, fixation", "Soudé à plat sur la plaque électronique, par ses quatre pastilles"),
            ("Caractéristiques", "Entrée 5 à 30 V ; sortie fixe 5,0 V ; 0,7 A au moins (Heltec, ESP32-C3, capteur Hall)"),
            ("Raccordement", "Entrée sur le 12 V de la plaque, après le fusible F1. Les moteurs ne passent pas par lui : ils sont en 12 V"),
            ("Contraintes", "Mesurer sa sortie, de 4,9 à 5,2 V, **avant** de brancher le Heltec"),
        ], ["Tension de sortie à vide", "Tension de sortie à 0,5 A", "Encombrement du module reçu"], None),
        ("Fusibles et interrupteur", "E fournit · M perce le boîtier", K.fusibles, [
            ("Composants", "F1 et F2 : fusibles 5 × 20 mm rapides de 3 A, en porte-fusibles sur le fil. S1 : interrupteur étanche, 12 V continu, 3 A au moins"),
            ("Place", "F2 à moins de 10 cm du + de la batterie ; F1 contre la borne LOAD, sur la porte ; S1 sur la paroi des presse-étoupes"),
            ("Pourquoi là", "Un fusible ne protège que le fil qui le suit. Une batterie au plomb en court-circuit débite des centaines d'ampères"),
            ("Accès", "Porte ouverte, sans outil ; un fusible de rechange de chaque"),
            ("Raccordement", "Fil AWG 18 serti ; embouts dans les borniers"),
        ], ["Diamètre de perçage de S1", "Longueur du porte-fusible", "Longueur de fil entre le + de la batterie et F2"], None),
        ("Capteur solaire", "I fournit les photodiodes · M imprime le boîtier et l'équerre", K.solaire, [
            ("Encombrement, masse", "Boîtier 32 × 32 × 29 mm sur une équerre ; 26 g en tout. Croix de 20 mm de haut, murs de 5 mm"),
            ("Place", "Petit côté haut du cadre, face au Soleil comme le panneau"),
            ("Fixation", "Boîtier : 2 vis M3 × 10 dans des inserts. Équerre : 2 vis M3 × 10 et écrous dans le cadre. Photodiodes : poussées contre l'angle de la croix, point de colle"),
            ("Raccordement", "Câble blindé, 5 fils utiles (3,3 V et 4 signaux), 1,5 m ; bornier X6. Une résistance de 1 kΩ et un condensateur de 100 nF par voie, sur la plaque"),
            ("Contraintes", "PETG noir et plein : un plastique clair laisse passer la lumière. Capteur parallèle au panneau"),
        ], ["Logements des photodiodes (5,7 × 4,6 mm)", "Hauteur de la croix (20 mm)", "Écart d'angle entre le capteur et le panneau"],
         "Le cahier des charges demande **4 LDR**. Le capteur est dessiné pour 4 photodiodes BPW34, dont la réponse est proportionnelle à la lumière. Avec des LDR de 5 mm, les quatre logements sont à élargir."),
        ("Position des axes", "I fournit les capteurs · M loge et règle", K.positions, [
            ("Élévation", "Micro-rupteur S2 à levier (SPS75GCC ou KW12-3), 19,8 × 6,4 × 10,2 mm, deux vis M2 × 12 sur le support TS-25. Il bascule à –2°, réglable de ± 1,5 mm"),
            ("Azimut", "Aimant Ø5 × 2 mm dans la couronne, à 57,7 mm de l'axe ; capteur Hall A3144 à plat dans la rainure de la potence. Entrefer de 1,5 à 2,8 mm"),
            ("Raccordement", "S2 : 2 fils, contact fermé au repos (NC), bornier X4. Hall : 3 fils (5 V, 0 V, signal), bornier X5"),
            ("Butées", "Élévation : –4,5° et 94,5°. Azimut : ± 170,6°. Limites du programme : –3° à 92°, et ± 168°"),
            ("Contraintes", "Aimant orienté au sud à la pose. Vérifier au multimètre que le capteur bascule au passage de l'aimant ; sinon, retourner l'aimant"),
        ], ["Angle où S2 bascule", "Largeur de la zone où le capteur Hall voit l'aimant", "Entrefer réel"],
         "Le cahier des charges demande un **aimant et un AS5600 au bout de chaque axe**. Ici, une origine par axe et le comptage des pas (dossier de conception, § 5.2)."),
        ("Moteurs 28BYJ-48", "E et I fournissent et câblent · M fixe et accouple", K.moteur, [
            ("Encombrement, masse", "Ø28 × 19 mm, 30 g ; arbre décentré de 8 mm. Deux moteurs, et un de rechange"),
            ("Fixation", "2 vis M3 × 10 et écrous dans les oreilles, sur le berceau (TS-19). Le bossage entre dans le trou de Ø9,6"),
            ("Accouplement", "Flexible 5 × 10 mm, Ø20 × 25, serré sur un méplat ; 8,1 mm d'arbre engagés"),
            ("Raccordement", "12 V, 5 fils (rouge : commun), 60 mA par bobine. Câble d'origine de 25 cm à prolonger en 5 × AWG 24. Borniers X2 (élévation) et X3 (azimut)"),
            ("Contraintes", "Bobines coupées à l'arrêt : 1,4 W en continu ramolliraient le berceau. Un seul moteur à la fois"),
        ], ["Résistance entre le fil rouge et chaque autre fil (200 Ω)", "Masse levée à 100 mm de l'arbre (25 g au moins)", "Cotes de l'arbre et entraxe des oreilles"], None),
        ("Boîtier de commande", "I fournit les cartes · E l'énergie · M choisit et perce", K.boitier, [
            ("Encombrement", "Intérieur de 226 × 120 × 80 mm au moins ; 3 kg avec la batterie. IP65, porte opaque sur charnières, couleur claire"),
            ("Contenu", "Plaque de 97 × 71 mm (Heltec V4, ESP32-C3, ADS1115, 2 ULN2003A), deux wattmètres, batterie, fusibles ; régulateur sous la porte"),
            ("Fixation", "Plaque sur 4 entretoises M3 de 6 mm ; boîtier posé à plat sous le trépied, sanglé à la colonne"),
            ("Perçages", "6 presse-étoupes PG7 sur la même paroi, interrupteur S1, traversée d'antenne SMA, aérateur M12"),
            ("Accès", "Porte ouverte : USB-C du Heltec par un câble coudé (14 mm libres). Sinon, mise à jour par le WiFi"),
        ], ["Dimensions intérieures, porte fermée", "Place libre entre les vis et les charnières", "Diamètre des perçages (PG7, S1, SMA, aérateur)"],
         "Le cahier des charges demande des **logements** pour ces composants dans la structure. Ils sont ici dans un boîtier du commerce, séparé de la tête."),
        ("Passage des câbles", "E et I fournissent · M prévoit le chemin", K.cables, [
            ("Chemin", "Fourche, trou de la potence, moyeu (Ø14,6), sortie du socle, une jambe du trépied, puis boîtier"),
            ("Câbles", "M1 et M2 : 5 × AWG 24 · S2 et Hall : 4 × AWG 26 · capteur solaire : 6 × AWG 26 blindé · panneau : 2 × AWG 20"),
            ("Torsion", "± 168° en service, limitée à ± 170,6° par les butées : une boucle libre dans le socle suffit. Les fils glissent sur un fond plat, 7 mm sous les vis qui tournent"),
            ("Sortie", "Encoche de 32 × 8 mm, ouverte par-dessous : on y pose les câbles avant de visser le fond. Une fente de chaque côté reçoit un collier"),
            ("Élévation", "Boucle souple de 15 à 20 cm près de l'axe. Un câble raide pèse plus qu'un mauvais équilibre"),
            ("Connecteurs", "À monter après le passage : ils n'entrent pas dans le trou"),
        ], ["Diamètre de chaque câble", "Diamètre du faisceau complet", "Longueur de chaque câble, de la tête au boîtier"],
         "**Enlever la gaine extérieure des câbles, de la fourche jusqu'à la sortie du socle.** Avec leur gaine (5,8 · 5 · 5 · 4,8 · 3,8 · 3,8 mm), les six câbles demandent Ø13,9 : ils rempliraient le trou du moyeu (Ø14,6) et ne pourraient plus se tordre. "
         "Sans elle, les 22 fils, réunis dans une gaine tressée, n'occupent qu'un quart du trou. La sortie du socle, elle, laisse passer les six gaines."),
        ("Panneau SOL10P", "E fournit · M perce et fixe", K.panneau, [
            ("Encombrement, masse", "356 × 253 × 30 mm, 1,16 kg"),
            ("Fixation", "Deux ferrures imprimées, 4 vis M3 × 12 chacune, écrous dans le cadre. Le panneau se démonte par ces 8 vis"),
            ("Perçage", "8 trous Ø3,4 dans les grands côtés et 2 dans un petit côté. Parois du cadre de 1,5 mm. Foret bloqué à 5 mm : les cellules sont juste derrière"),
            ("Raccordement", "10 W ; 17,6 V et 0,61 A ; 21,8 V à vide. Câble souple 2 × AWG 20 soudé sur les cosses. Le – du panneau va au régulateur, jamais au 0 V du tracker"),
            ("Contraintes", "L'axe d'élévation passe à 8 mm du plan médian du cadre, au centre de gravité : ne rien ajouter sur le panneau sans refaire l'équilibrage"),
        ], ["Masse du panneau", "Longueur × largeur × épaisseur", "Tension à vide au soleil"],
         "Le panneau est **fourni par l'université** : demander l'accord de l'enseignant avant de percer les 10 trous."),
        ("Trépied", "M mesure, imprime et serre · E et I y posent le boîtier", K.trepied, [
            ("Ce qu'il offre", "Un manchon lisse et une collerette, en haut de la colonne. La rotule d'origine est enlevée"),
            ("Fixation", "Fond posé sur la collerette ; mors tiré par 2 vis CHC M5 × 40 et écrous freins, 0,8 N·m, clé de 4 (plan TS-07). Rien n'est percé ni collé"),
            ("Orientation", "Une jambe au sud, sous l'aimant de la couronne ; la sortie des câbles au-dessus d'une autre jambe, entre la manivelle et la molette orange"),
            ("Réglage", "Mettre de niveau avec la bulle du trépied, jambes ouvertes et colonne descendue ; bloquer la colonne"),
            ("Charge", "Tête et panneau : 3,1 kg. Lest conseillé dehors : 11 kg, sanglés à la colonne"),
        ], ["Diamètre du manchon, en haut et en bas (pied à coulisse)", "Hauteur de la collerette au-dessus du sol", "Distance de l'axe au bout des pieds, et masse du trépied"],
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
    ("Chaque moteur, avant montage", "Le moteur donne au moins le couple de sa fiche", "12 V, ESP32-C3 et ULN2003, bras de 100 mm sur l'arbre, petites masses, multimètre",
     "Arbre horizontal. À 120 demi-pas par seconde, faire monter la masse au bout du bras. Mesurer la résistance entre le fil rouge et les autres. Compter les demi-pas d'un tour", "25 g levés au moins (35 g pour un bon exemplaire) ; 200 Ω ± 7 % ; 4076 demi-pas par tour environ"),
    ("La tige sur l'éprouvette", "La denture imprimée engrène", "Éprouvette, morceau de tige Tr10 × 3", "Poser la tige sur les 15 dents et la faire rouler", "Elle s'engage à fond, sans forcer, avec un tout petit jeu"),
    ("L'électronique sur l'établi", "Les deux cartes, les capteurs et les moteurs marchent ensemble", "Cartes programmées, moteurs posés sur la table, aimant, lampe", "Commande « M » (sens et courant des moteurs), puis « O » : basculer S2 et passer l'aimant à la main. Commande « L » devant une lampe",
     "Bon sens de rotation, origines trouvées, trame LoRa reçue, moteurs qui suivent la lampe"),
    ("L'axe d'élévation seul", "Le bloc moteur entraîne le secteur sans point dur", "Bras droit dans un étau, palier, berceau, secteur, moteur", "Faire toute la course au moteur, dans les deux sens", "Ni point dur, ni bruit de pas perdus"),
    ("Le couple en vrai", "La marge calculée existe", "Tête montée, sur batterie ; masses de 50, 150, 300 et 440 g", "Panneau à plat, masse accrochée au cadre à 100 mm de l'axe, côté capteur. Le moteur ramène le panneau de 90° à 75° : il la soulève", "150 g au moins (vent de 5 m/s), 300 g pour suivre jusqu'à 8 m/s ; pas de pas perdu au trait de crayon"),
    ("Le maintien, moteurs coupés", "Le panneau reste en place sans courant", "Masse de 500 g, au même endroit", "Couper l'alimentation, attendre 10 minutes", "Le panneau n'a pas bougé"),
    ("Le blocage", "Un moteur qui force ne casse rien", "Peson", "Retenir le panneau pendant que le moteur pousse, une fois sur chaque axe", "Le moteur cale ; aucune trace sur les dents ni les butées"),
    ("La base sur le trépied", "La tête ne glisse pas, et le manchon ne casse pas", "Trépied, fond et mors imprimés, 2 vis M5 × 40, clé de 4, barre de 200 mm et peson",
     "Serrer le fond et le mors seuls sur le manchon, à 0,8 N·m. Visser la barre dans les trous du fond et tirer au bout avec le peson, à 200 mm de l'axe", "Jusqu'à 15 N (3 N·m), la base ne tourne pas sur le manchon, ni le manchon dans le trépied ; ni fissure, ni marque"),
    ("L'azimut, câbles branchés", "Les câbles laissent tourner la tête", "Tête câblée sur le trépied", "Aller de –168° à + 168° et revenir", "Ni point dur, ni câble tendu, ni pas perdu"),
    ("Le vent de 5 m/s", "FC1 et FC6 : ni déformation visible, ni basculement", "Banc ventilateur, anémomètre, boîtier de 3 kg sanglé", "Ventilateur placé du côté d'une jambe (il pousse vers le creux opposé, le pire cas). Panneau vertical, face au vent puis de dos ; suivre une lampe pendant l'essai", "Le suivi continue ; rien ne bouge à l'œil ; les trois pieds restent posés"),
    ("Le pointage dehors", "FP1 : écart de 5° au plus", "Soleil, tige fine perpendiculaire au panneau (son ombre donne l'écart), montre", "Relever la longueur de l'ombre toutes les heures : écart = arctan (ombre / hauteur de la tige)", "5° au plus à chaque relevé"),
    ("Une journée complète", "Le tracker marche seul, du lever au coucher", "Tracker lesté, dehors, surveillé", "Le laisser suivre une journée ; relever l'énergie produite et consommée ; resserrer les M5 le soir", "Origines retrouvées le soir à moins de 0,5° ; plus d'énergie produite que consommée"),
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
