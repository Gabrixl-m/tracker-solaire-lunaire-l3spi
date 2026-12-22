"""Rendus Blender dont la 3D de la page a besoin, à partir de la scène à 360° (scene.py 360).

    python rendus_3d.py ter|lun TACHE [cle=valeur ...]

    lut        table de couleurs exacte de Blender (lumière -> pixel affiché), commune aux deux cas
    env        le ciel qui éclaire la scène
    sol        le sol vu de dessus : le tracker, l'herbe et les cailloux y laissent leur ombre sans être vus
    pano       tout le lointain à 360°, vu du centre
    cellules   la couleur des cellules solaires, vue de face
    vue        vues de contrôle, à comparer à la page (essais/comparer.py)

refaire.py donne les réglages des fichiers publiés. Il faut Blender 4.2 en module Python (pip install bpy==4.2.0)."""

import math
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

import chemins

KIND, TACHE = sys.argv[1], sys.argv[2]
OPT = dict(a.split("=", 1) for a in sys.argv[3:])
o_ = lambda k, d: type(d)(OPT.get(k, d))
B = chemins.scene(KIND)
LUN = KIND == "lun"
t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=B + "/scene.blend")
sc = bpy.context.scene
cy = sc.cycles
vl = bpy.context.view_layer
d = np.load(B + "/scene.npz")
parts = [o for o in sc.objects if "part" in o]
herbe = list(bpy.data.collections["Herbe"].objects) if "Herbe" in bpy.data.collections else []
rocs = list(bpy.data.collections["Cailloux"].objects)
print("ouvert", round(time.time() - t0), "s", len(parts), len(herbe), len(rocs))
cy.samples = o_("spp", 32)
cy.use_adaptive_sampling = True
cy.adaptive_threshold = o_("seuil", 0.02)
sc.render.use_persistent_data = False
camd = bpy.data.cameras.new("n")
cam = bpy.data.objects.new("n", camd)
sc.collection.objects.link(cam)
sc.camera = cam
camd.clip_start = 0.01
camd.clip_end = 30000


if not LUN:  # sol sans reflet rasant : la page l'éclaire sous tous les angles avec la même texture
    b_ = bpy.data.materials["sol"].node_tree.nodes["Principled BSDF"]
    b_.inputs["Specular IOR Level"].default_value = 0.0


def rendre(w, h, sortie, exr=False, transparent=True):
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.film_transparent = transparent
    im = r.image_settings
    if exr:
        sc.use_nodes, un = False, sc.use_nodes
        im.file_format = "OPEN_EXR"
        im.color_mode = "RGBA"
        im.color_depth = "32"
        im.exr_codec = "ZIP"
    else:
        im.file_format = "PNG"
        im.color_mode = "RGBA"
        im.color_depth = "8"
    r.filepath = sortie
    t = time.time()
    bpy.ops.render.render(write_still=True)
    if exr:
        sc.use_nodes = un
        i = bpy.data.images.load(sortie)
        a = np.empty(w * h * 4, np.float32)
        i.pixels.foreach_get(a)
        np.save(sortie[:-4] + ".npy", a.reshape(h, w, 4)[::-1])
        bpy.data.images.remove(i)
    print("RENDU", sortie, w, h, cy.samples, "spp", round(time.time() - t), "s", flush=True)


def camera_visible(objs, v):
    if objs is herbe:  # toute la collection d'un coup (une par une : des minutes)
        if herbe:
            vl.layer_collection.children["Herbe"].indirect_only = not v
        return
    for o in objs:
        o.visible_camera = v


if TACHE == "lut":  # table de couleurs exacte : lumière de la scène -> pixel affiché (AgX + contraste)
    n = 48
    g = np.arange(n) / (n - 1)
    lin = 2 ** (g * 16.5 - 12.47393) - 2**-12.47393  # répartition logarithmique, zéro compris
    b_, g_, r_ = np.meshgrid(lin, lin, lin, indexing="ij")  # b = tranche, g = ligne, r = colonne
    px = np.stack([r_, g_, b_, np.ones_like(r_)], -1)  # (b, g, r, 4)
    im = bpy.data.images.new("lut", n * n, n, float_buffer=True, alpha=False)
    im.colorspace_settings.name = "Linear Rec.709"
    a = px.transpose(1, 0, 2, 3).reshape(n, n * n, 4).astype(np.float32)
    im.pixels.foreach_set(a.ravel())
    im.update()
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "16"
    im.save_render(chemins.cuisson("lut.png"), scene=sc)
    print("LUT ok", lin[:3], lin[-1])

if TACHE == "env":  # le ciel qui éclaire la scène
    for n_ in ("Herbe", "Cailloux"):
        if n_ in bpy.data.collections:
            bpy.data.collections[n_].hide_render = True
    for o in list(sc.collection.objects):
        if o.type in ("MESH", "LIGHT"):
            o.hide_render = True
    camd.type = "PANO"
    (camd if hasattr(camd, "panorama_type") else camd.cycles).panorama_type = "EQUIRECTANGULAR"
    cam.location = (0, 0, 1)
    cam.rotation_euler = (math.pi / 2, 0, 0)
    cy.samples = 4
    cy.use_denoising = False
    rendre(1024, 512, B + "/env.exr", True, False)

# le sol vu de dessus : c'est exactement une texture ; tracker, herbe et cailloux y laissent leur ombre sans être vus
if TACHE == "sol":
    cote, px = o_("cote", 4.0), o_("px", 2048)
    camera_visible(parts, False)
    camera_visible(rocs, False)
    camera_visible(herbe, bool(o_("herbe", 0)))
    if o_("sanstracker", 0):
        for o in parts:
            o.hide_render = True
    camd.type = "ORTHO"
    camd.ortho_scale = cote
    cam.location = (o_("x", 0.0), o_("y", 0.0), 12)
    cam.rotation_euler = (0, 0, 0)
    n = OPT.get("nom", f"sol_{cote:g}")
    if o_("exr", 0):
        cy.use_denoising = True
        rendre(px, px, f"{B}/{n}.exr", True)
    else:
        rendre(px, px, f"{B}/{n}.png")

if TACHE == "pano":  # tout le lointain, vu du centre à la hauteur h0
    camera_visible(parts, False)
    R3 = o_("r3", 12.0)
    for o in rocs:
        o.visible_camera = math.hypot(o.location.x, o.location.y) > (R3 if o["R"] < 0.045 else o_("r3g", 60.0) if LUN else R3)
    camd.type = "PANO"
    c_ = camd if hasattr(camd, "panorama_type") else camd.cycles
    c_.panorama_type = "EQUIRECTANGULAR"
    c_.latitude_min, c_.latitude_max = math.radians(o_("bas", -10.0)), math.radians(o_("haut", 14.0))
    c_.longitude_min, c_.longitude_max = math.radians(o_("lon0", -180.0)), math.radians(o_("lon1", 180.0))
    cam.location = (0, 0, o_("h0", 1.4))
    cam.rotation_euler = (math.pi / 2, 0, 0)  # longitude 0 = vers +Y
    rendre(o_("w", 4096), o_("h", 384), f"{B}/{OPT.get('nom', 'pano')}.png")

# vues de contrôle : az, el (degrés, autour du point visé), distance, hauteur visée, focale (mm pour 36 mm de large)
if TACHE == "vue":
    for i, v in enumerate(OPT["vues"].split(";")):
        az, el, dist, zc, lens = [float(x) for x in v.split(",")[:5]]
        az, el = math.radians(az), math.radians(el)
        camd.type = "PERSP"
        camd.sensor_width = 36
        camd.sensor_fit = "HORIZONTAL"
        camd.lens = lens
        camd.shift_y = 0
        cible = Vector((0, 0, zc))
        p = cible + Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))) * dist
        cam.location = p
        cam.rotation_euler = (cible - p).to_track_quat("-Z", "Y").to_euler()
        rendre(o_("w", 960), o_("h", 540), f"{B}/{OPT.get('nom', 'ref')}{i}.png")

if TACHE == "cellules":  # couleur des cellules, vue de face (cristaux et rubans), sans éclairage
    for n_ in ("Herbe", "Cailloux"):
        if n_ in bpy.data.collections:
            bpy.data.collections[n_].hide_render = True
    c_ = [o for o in parts if o["part"] == "Cellules_PV"][0]
    for o in sc.objects:
        if o.type in ("MESH", "LIGHT") and o is not c_ and o.name in sc.collection.objects:
            o.hide_render = True
    nt = c_.data.materials[0].node_tree
    b_ = nt.nodes["Principled BSDF"]
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(b_.inputs["Base Color"].links[0].from_socket, em.inputs["Color"])
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    F = Matrix(d["frame"].tolist())
    V = np.array([(F.inverted() @ (c_.matrix_world @ v.co))[:] for v in c_.data.vertices])
    lo, hi = V.min(0), V.max(0)
    L = (hi - lo)[:2]
    ctr = (lo + hi) / 2
    camd.type = "ORTHO"
    camd.ortho_scale = float(L.max())
    cam.matrix_world = F @ Matrix.Translation((ctr[0], ctr[1], 0.5))
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    cy.samples = 16
    cy.use_denoising = False
    sc.use_nodes = False
    k = o_("px", 2048) / L.max()
    w, h = int(round(L[0] * k)), int(round(L[1] * k))
    np.save(B + "/cellules_cadre.npy", np.array([lo[0], lo[1], hi[0], hi[1]]))
    print("cadre", lo, hi, w, h)
    rendre(w, h, B + "/cellules.png")
print("FIN", round(time.time() - t0), "s")
