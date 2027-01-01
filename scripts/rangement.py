"""Où sont rangés les fichiers du cas terrestre : un dossier pour la 3D, et un par partie du projet. Tous les scripts passent par ici."""
import os

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TERRESTRE = os.path.join(RACINE, "Cas Terrestre (démonstration)")
CAO = os.path.join(TERRESTRE, "Fichiers 3D (CAO)")
MATIERE, INFORMATION, ENERGIE = (os.path.join(TERRESTRE, "Partie " + p) for p in ("Matière", "Information", "Energie"))
IMAGES, CALCULS, DOSSIER_L3 = (os.path.join(MATIERE, d) for d in ("Images", "Calculs", "Dossier L3"))
PROGRAMMES = os.path.join(INFORMATION, "Programmes")
IMAGES_INFORMATION, IMAGES_ENERGIE = os.path.join(INFORMATION, "Images"), os.path.join(ENERGIE, "Images")
BILAN = os.path.join(ENERGIE, "Bilan sur un an")
