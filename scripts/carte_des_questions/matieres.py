"""Matières des pièces : les mêmes pour les images Blender et pour la 3D de la page.

base : couleur en lumière linéaire ; metallic : 1 = métal ; rough : 0 = miroir, 1 = mat ; rnoise : variation de la rugosité.
Les autres clés sont des réglages du matériau « Principled » de Blender."""

MATIERES = {
    "alu": dict(base=(0.91, 0.92, 0.93), metallic=1, rough=0.26, Anisotropic=0.4),
    "alu_satin": dict(base=(0.90, 0.91, 0.92), metallic=1, rough=0.45),
    "alu_brut": dict(base=(0.86, 0.87, 0.88), metallic=1, rough=0.36),
    "alodine": dict(base=(0.86, 0.73, 0.43), metallic=1, rough=0.34),
    "anod_dur": dict(base=(0.32, 0.29, 0.26), metallic=0.85, rough=0.42),
    "bronze": dict(base=(0.74, 0.52, 0.31), metallic=1, rough=0.3),
    "inox": dict(base=(0.78, 0.78, 0.80), metallic=1, rough=0.2),
    "acier": dict(base=(0.64, 0.64, 0.66), metallic=1, rough=0.24),
    "titane": dict(base=(0.55, 0.53, 0.50), metallic=1, rough=0.32),
    "noir_anod": dict(base=(0.03, 0.03, 0.035), metallic=0.6, rough=0.36),
    "noir_plast": dict(base=(0.022, 0.022, 0.025), metallic=0, rough=0.45),
    "clair_plast": dict(base=(0.60, 0.61, 0.62), metallic=0, rough=0.42),
    "gris_plast": dict(base=(0.09, 0.09, 0.10), metallic=0, rough=0.5),
    "bleu_plast": dict(base=(0.010, 0.075, 0.21), metallic=0, rough=0.42),
    "orange_plast": dict(base=(0.86, 0.20, 0.012), metallic=0, rough=0.35),
    "jaune_plast": dict(base=(0.62, 0.64, 0.24), metallic=0, rough=0.12),
    "caoutchouc": dict(base=(0.018, 0.018, 0.018), metallic=0, rough=0.75),
    "petg_blanc": dict(base=(0.80, 0.80, 0.78), metallic=0, rough=0.3, **{"Subsurface Weight": 0.15, "Subsurface Scale": 0.004}),
    "petg_orange": dict(
        base=(0.86, 0.24, 0.035), metallic=0, rough=0.3, **{"Subsurface Weight": 0.15, "Subsurface Scale": 0.004}
    ),
    "petg_gris": dict(base=(0.20, 0.21, 0.23), metallic=0, rough=0.32, **{"Subsurface Weight": 0.1, "Subsurface Scale": 0.003}),
    "petg_noir": dict(base=(0.03, 0.03, 0.03), metallic=0, rough=0.34),
    "laiton": dict(base=(0.86, 0.64, 0.33), metallic=1, rough=0.24),
    "moteur_28": dict(base=(0.70, 0.71, 0.73), metallic=0.9, rough=0.36),
    "diode": dict(base=(0.02, 0.02, 0.05), metallic=0, rough=0.1, **{"Coat Weight": 1.0}),
    "lamine": dict(base=(0.80, 0.81, 0.82), metallic=0, rough=0.4, rnoise=0, **{"Coat Weight": 1.0, "Coat Roughness": 0.03}),
}
# les cellules solaires ont leur propre matière dans scene.py (cristaux et rubans) ; ici, leur couleur moyenne
CELLULES = dict(base=(0.03, 0.055, 0.14), metallic=0, rough=0.35)
# vernis ou verre par-dessus, dans la page : (force, rugosité)
VERNIS = {"cellules": (1.0, 0.02), "lamine": (1.0, 0.03), "diode": (1.0, 0.03)}


def matiere_de(p, LUN):
    """Matière d'une pièce d'après son nom dans la CAO."""
    if p == "Cellules_PV":
        return "cellules"
    if p == "Lamine_PV":
        return "lamine"
    if p.startswith("Photodiode"):
        return "diode"
    if p in ("Vis_Azimut", "Vis_Elevation"):
        return "inox" if LUN else "petg_noir"
    if p.startswith(("Vis_Sans_Fin", "Molette_Vis")):  # imprimées, comme les roues
        return "petg_gris"
    if p.startswith(("Vis_", "Ecrou", "Rondelle", "Cale_", "Trepied_Vis")):
        return "inox"
    if p.startswith("Roulement"):
        return "acier"
    if p.startswith("Insert"):
        return "laiton"
    if p.startswith(("Arbre_", "Tige_", "Pivot_", "Bague_Arret")):
        return "acier"
    if p == "Cadre_Panneau":
        return "alu_satin"
    if p.startswith("Accouplement") or p in ("Plateau_Alu", "Chapeau_U"):
        return "alu"
    if p.startswith("Roue_"):
        return "bronze" if LUN else "petg_noir"
    if p.startswith("Moteur_"):
        return "noir_anod" if LUN else "moteur_28"
    if p in ("Boite_Jonction", "Capteur_Solaire_Boitier"):
        return "noir_anod" if LUN else ("noir_plast" if p == "Boite_Jonction" else "petg_noir")
    if LUN:
        if p in ("Socle", "Fond_Socle"):
            return "anod_dur"
        if p.startswith(("Chape", "Palier", "Support_Moteur")):
            return "alodine"
        if p.startswith(("Tube_Jambe", "Colonne", "Entretoise")):
            return "alu_brut"
        if p == "Capteur_Solaire_Support":
            return "alu"
        return "titane"
    if p.startswith(("Couronne_", "Ferrure_", "Bague_Moyeu", "Bague_Axe")):
        return "petg_gris"
    if p == "Micro_Rupteur":
        return "noir_plast"
    if p in ("Boite_Corps", "Boite_Couvercle"):
        return "clair_plast"
    if p.startswith("Interrupteur"):  # sous son capuchon
        return "caoutchouc"
    if p.startswith(("Bras_", "Palier_Axe")):
        return "petg_orange"
    if p.startswith(
        ("Socle", "Fond_Socle", "Mors_Trepied", "Berceau", "Potence", "Eclisse", "Moyeu", "Support_Fin_Course", "Capteur_Solaire_Support", "Console_Boite")
    ):
        return "petg_blanc"
    if p.startswith(("Trepied_Tube", "Trepied_Colonne", "Trepied_Entretoise")):
        return "alu_satin"
    if p.startswith("Trepied_Rallonge"):
        return "alu"
    if p.startswith("Trepied_Rivet"):
        return "acier"
    if p.startswith(("Trepied_Charniere", "Trepied_Verrou", "Trepied_Attache")):
        return "bleu_plast"
    if p in ("Trepied_Molette", "Trepied_Niveau_Repere", "Trepied_Bague") or p.startswith("Trepied_Clip"):
        return "orange_plast"
    if p == "Trepied_Niveau":
        return "jaune_plast"
    if p.startswith("Trepied_Embout"):
        return "caoutchouc"
    return "noir_plast"
