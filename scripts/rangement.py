"""Où sont rangés les fichiers des deux cas : pour chacun, un dossier pour la 3D, et un par partie du projet. Tous les scripts passent par ici."""
import os

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TERRESTRE = os.path.join(RACINE, "Cas Terrestre (démonstration)")
CAO = os.path.join(TERRESTRE, "Fichiers 3D (CAO)")
SOLIDWORKS = os.path.join(TERRESTRE, "Fichiers SolidWorks (macro)")
MATIERE, INFORMATION, ENERGIE = (os.path.join(TERRESTRE, "Partie " + p) for p in ("Matière", "Information", "Energie"))
IMAGES, CALCULS, DOSSIER_L3 = (os.path.join(MATIERE, d) for d in ("Images", "Calculs", "Dossier L3"))
PROGRAMMES = os.path.join(INFORMATION, "Programmes")
IMAGES_INFORMATION, IMAGES_ENERGIE = os.path.join(INFORMATION, "Images"), os.path.join(ENERGIE, "Images")
BILAN = os.path.join(ENERGIE, "Bilan sur un an")

LUNAIRE = os.path.join(RACINE, "Cas Lunaire")
CAO_LUNAIRE = os.path.join(LUNAIRE, "Fichiers 3D (CAO)")
IMAGES_LUNAIRE, CALCULS_LUNAIRE, VISSERIE_LUNAIRE = (os.path.join(LUNAIRE, "Partie Matière", d) for d in ("Images", "Calculs", "Visserie"))
IMAGES_CAPTEUR = os.path.join(LUNAIRE, "Partie Information", "Images")          # capteur solaire, commun aux deux cas

IDEAL = os.path.join(RACINE, ".modele_ideal_personnel")
EXPLICATIONS_IDEAL, APERCUS_IDEAL = (os.path.join(IDEAL, d) for d in ("explications", "apercus"))
