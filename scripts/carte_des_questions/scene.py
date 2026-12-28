"""Scène Blender de la carte des questions : le tracker (maillage de la CAO), le sol, l'herbe ou les cailloux, l'horizon, le Soleil.

    python scene.py images lun|ter [cle=valeur ...]     les images de la page : accueil, mouvement de caméra (36 images), image finale
    python scene.py 360 lun|ter [cle=valeur ...]        la même scène, complétée tout autour, pour la 3D (scene.blend + scene.npz)

Dans les deux cas, ce que voit la caméra des images est identique : la 3D démarre exactement sur l'image finale.
Le ciel reste transparent : c'est la page qui dessine les étoiles et la planète.
Il faut Blender 4.2 en module Python (pip install bpy==4.2.0) et les .obj de « maillages.py images »."""

import json
import math
import os
import random
import sys
import time

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

import chemins
import matieres

MODE, KIND = sys.argv[1], sys.argv[2]
LUN = KIND == "lun"
TOUR = MODE == "360"
# réglages des images publiées ; tout autre réglage a sa valeur par défaut dans l'appel o_('nom', valeur)
OPT = dict(off="55", top="0.46", dh1="-0.15", hz1="0.5", pfrac="0.19") if LUN else dict(off="60", top="0.47")
OPT.update(a.split("=", 1) for a in sys.argv[3:])
o_ = lambda k, d: float(OPT.get(k, d))
W, H, SPP = int(o_("w", 2000)), int(o_("h", 1800)), int(o_("spp", 128))
D = chemins.dossier("maillages")
OUT = chemins.scene(KIND) if TOUR else chemins.images(KIND)
t_debut = time.time()
rng = np.random.default_rng(int(o_("seed", 7 if LUN else 11)))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
COLL = sc.collection


# ------------------------------------------------------------------ outils
def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def hash2(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return (h & 0xFFFFFF) / float(0xFFFFFF)


def vnoise(x, y, seed):
    fx0, fy0 = np.floor(x), np.floor(y)
    fx, fy = x - fx0, y - fy0
    ix, iy = fx0.astype(np.int64), fy0.astype(np.int64)
    u, v = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = hash2(ix, iy, seed), hash2(ix + 1, iy, seed)
    c, d = hash2(ix, iy + 1, seed), hash2(ix + 1, iy + 1, seed)
    return (a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v


def fbm(x, y, seed, octv, gain=0.5):
    s, amp, tot = 0.0, 1.0, 0.0
    for i in range(octv):
        s = s + amp * (vnoise(x, y, seed + i) * 2 - 1)
        tot += amp
        amp *= gain
        x, y = x * 2.03 + 17.3, y * 2.03 - 9.1
    return s / tot


def ridged(x, y, seed, octv):
    s, amp, tot = 0.0, 1.0, 0.0
    for i in range(octv):
        n = 1 - np.abs(vnoise(x, y, seed + i) * 2 - 1)
        s = s + amp * n * n
        tot += amp
        amp *= 0.5
        x, y = x * 2.1 + 5.7, y * 2.1 - 3.3
    return s / tot


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]


def lk(nt, a, b):
    nt.links.new(a, b)


def node(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k.startswith("i_"):
            n.inputs[k[2:].replace("_", " ")].default_value = v
        else:
            setattr(n, k, v)
    return n


def principled(name, base, metallic=0.0, rough=0.5, rnoise=0.25, rscale=160.0, **kw):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Metallic"].default_value = metallic
    for k, v in kw.items():
        b.inputs[k].default_value = v
    if rnoise:
        tc = node(nt, "ShaderNodeTexCoord")
        nz = node(nt, "ShaderNodeTexNoise", i_Scale=rscale, i_Detail=6.0)
        mr = node(nt, "ShaderNodeMapRange", **{"i_To Min": rough * (1 - rnoise), "i_To Max": rough * (1 + rnoise)})
        lk(nt, tc.outputs["Object"], nz.inputs["Vector"])
        lk(nt, nz.outputs["Fac"], mr.inputs["Value"])
        lk(nt, mr.outputs["Result"], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = rough
    return m


# ------------------------------------------------------------------ tracker
name = "lunaire" if LUN else "terrestre"
bpy.ops.wm.obj_import(filepath=os.path.join(D, name + ".obj"), forward_axis="NEGATIVE_Z", up_axis="Y", global_scale=0.001)
meta = {m["g"]: m for m in json.load(open(os.path.join(D, name + ".json")))}
EXCL = ("Ancrage", "Unite_Controle", "Faisceau")
root = bpy.data.objects.new("Tracker", None)
COLL.objects.link(root)
imp = list(bpy.context.selected_objects)
bpy.context.view_layer.objects.active = imp[0]
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
parts = []
for o in imp:
    m = meta.get(o.name.split(".")[0])
    if m is None or any(e in m["name"] for e in EXCL):
        bpy.data.objects.remove(o, do_unlink=True)
        continue
    o["part"] = m["name"].split("/")[-1]
    o.parent = root
    me = o.data
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    parts.append(o)


def verts(o):
    a = np.empty(len(o.data.vertices) * 3, np.float64)
    o.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


byp = lambda s: [o for o in parts if o["part"] == s]
Pc = verts(byp("Cellules_PV")[0])
cc = Pc.mean(0)
_u, _s, Vt = np.linalg.svd(Pc - cc, full_matrices=False)
e1, nrm = Vt[0], Vt[2]
if np.dot(cc - verts(byp("Lamine_PV")[0]).mean(0), nrm) < 0:
    nrm = -nrm
e2 = np.cross(nrm, e1)
frame = bpy.data.objects.new("RepereCellules", None)
COLL.objects.link(frame)
frame.matrix_world = Matrix(
    ((e1[0], e2[0], nrm[0], cc[0]), (e1[1], e2[1], nrm[1], cc[1]), (e1[2], e2[2], nrm[2], cc[2]), (0, 0, 0, 1))
)
frame.parent = root
el_n = math.asin(max(-1, min(1, nrm[2])))
phi_n = math.atan2(nrm[1], nrm[0])
allv = np.vstack([verts(o) for o in parts])
Ht = allv[:, 2].max()
print("hauteur tracker", Ht, "élévation normale", math.degrees(el_n))

# soleil : derrière la caméra, à gauche (Lune) ou à droite (Terre)
OFF = math.radians(o_("off", 38))
side = -1 if LUN else 1
sh = np.array([side * math.sin(OFF), -math.cos(OFF)])
root.rotation_euler.z = math.atan2(sh[1], sh[0]) - phi_n + math.radians(o_("rot", 0))
EL = el_n if "sunel" not in OPT else math.radians(o_("sunel", 0))
sun_dir = np.array([sh[0] * math.cos(EL), sh[1] * math.cos(EL), math.sin(EL)])

# ------------------------------------------------------------------ caméra (horizontale, horizon placé par décentrement)
LENS = o_("lens", 50.0)
fpx = LENS / 36.0 * max(W, H)
HZ, FEET, TOP = o_("hz", 0.75), o_("feet", 0.885), o_("top", 0.57)
dist = fpx * Ht / ((FEET - TOP) * H)
hc = dist * (FEET - HZ) * H / fpx
camd = bpy.data.cameras.new("cam")
camd.lens = LENS
camd.sensor_width = 36
camd.sensor_fit = "AUTO"
camd.shift_y = (HZ - 0.5) * H / max(W, H)
camd.shift_x = o_("sx", 0.0)
camd.clip_start = 0.05
camd.clip_end = 30000
cam = bpy.data.objects.new("cam", camd)
COLL.objects.link(cam)
cam.location = (o_("cx", 0.0), -dist, hc)
cam.rotation_euler = (math.radians(90), 0, 0)
sc.camera = cam
CX, CY = cam.location.x, cam.location.y
print("caméra", dist, hc)

# ------------------------------------------------------------------ fin du mouvement : vue presque de face, plus près
wrap = lambda a: (a + math.pi) % (2 * math.pi) - math.pi
bpy.context.view_layer.update()
SW, SH = int(o_("sw", 1280)), int(o_("sh", 720))
LENS0 = fpx * SH / H * 36.0 / SW  # même champ vertical que l'image d'accueil
LENS1 = o_("lens1", 45.0)
ENDOFF = math.radians(o_("endoff", 15.0))
a_sun = math.atan2(sh[1], sh[0])
a_cam0 = -math.pi / 2
a_cam1 = a_cam0 + wrap(a_sun - side * ENDOFF - a_cam0)
FM = frame.matrix_world
pc = FM.translation.copy()
E1, E2 = FM.to_3x3() @ Vector((1, 0, 0)), FM.to_3x3() @ Vector((0, 1, 0))
ext1, ext2 = np.ptp((Pc - cc) @ e1), np.ptp((Pc - cc) @ e2)
pw = ext1 if abs(E1.z) < abs(E2.z) else ext2
d1 = pw * LENS1 / 36.0 / o_("pfrac", 0.16)
h1 = pc.z + o_("dh1", -0.05)
HZ1 = o_("hz1", 0.42)
look0, look1 = a_cam0 + math.pi, a_cam1 + math.pi
WMID = (look0 + look1) / 2
WHALF = abs(look1 - look0) / 2 + o_("wmarg", 0.8)
print("fin caméra", math.degrees(a_cam1), d1, h1, "panneau", pw)


def in_wedge(x, y):
    return abs(wrap(math.atan2(y, x) - WMID)) <= WHALF


def corridor(x, y, R):
    if abs(x) < 1.5 * R + 1.0 and -dist - R < y < 1.0 + R:
        return True
    ex, ey = d1 * math.cos(a_cam1), d1 * math.sin(a_cam1)
    t = max(0.0, min(1.0, (x * ex + y * ey) / (ex * ex + ey * ey)))
    return math.hypot(x - t * ex, y - t * ey) < 1.5 * R + 0.6


RN = o_("rnear", 9.0)


def craters(n, rmin, rmax, kdist, seed):
    g = np.random.default_rng(seed)
    out = []
    craters.essais = 0
    while len(out) < n:
        craters.essais += 1
        R = min(rmax, rmin * (1 - g.random()) ** (-1 / 1.7))
        dmax = min(R * kdist, 3500.0)
        r = math.sqrt(g.uniform(1.0, dmax**2))
        th = g.uniform(-math.pi, math.pi)
        x, y = r * math.cos(th), r * math.sin(th)
        if r > RN and not in_wedge(x, y):
            continue
        if r < 1.3 * R + 1.4 or (R > 0.25 and corridor(x, y, R)):
            continue
        fresh = g.random()
        out.append((x, y, R, R * (0.07 + 0.13 * fresh), R * (0.015 + 0.035 * fresh)))
    return out


CRAT = craters(int(o_("ncrat", 2600)), 0.06, 60.0, 350, 5) if LUN else []


def craters_dehors(essais, rmin, rmax, kdist, seed):
    g = np.random.default_rng(seed)
    out = []
    for _ in range(essais):
        R = min(rmax, rmin * (1 - g.random()) ** (-1 / 1.7))
        dmax = min(R * kdist, 3500.0)
        r = math.sqrt(g.uniform(1.0, dmax**2))
        th = g.uniform(-math.pi, math.pi)
        fresh = g.random()
        if r - 2.2 * R < RN or abs(wrap(th - WMID)) - WHALF < min(1.2, 2.2 * R / r):
            continue
        out.append((r * math.cos(th), r * math.sin(th), R, R * (0.07 + 0.13 * fresh), R * (0.015 + 0.035 * fresh)))
    return out


if LUN and TOUR:
    CRAT += craters_dehors(craters.essais, 0.06, 60.0, 350, 105)
    print("cratères", len(CRAT))


def relief_proche(X, Y, polaire=None):
    if LUN:
        z = 0.22 * fbm(X / 60, Y / 60, 1, 5) + 0.09 * fbm(X / 6, Y / 6, 9, 4) + 0.018 * fbm(X / 0.7, Y / 0.7, 17, 3)
        if polaire is not None:
            r_, th_ = polaire
            nt_ = len(th_)
            pas = th_[1] - th_[0]
            Z2, X2, Y2 = z.reshape(len(r_), nt_), X.reshape(len(r_), nt_), Y.reshape(len(r_), nt_)
            for x, y, R, dep, rim in CRAT:
                rc = math.hypot(x, y)
                D3 = 3 * R
                i0, i1 = np.searchsorted(r_, rc - D3), np.searchsorted(r_, rc + D3)
                if i1 <= i0:
                    continue
                da = math.pi if D3 >= rc else math.asin(D3 / rc)
                j = np.arange(
                    math.floor((math.atan2(y, x) - da - th_[0]) / pas), math.ceil((math.atan2(y, x) + da - th_[0]) / pas) + 1
                )
                if len(j) >= nt_:
                    j = np.arange(nt_)
                j = np.unique(j % nt_)
                q = np.hypot(X2[i0:i1][:, j] - x, Y2[i0:i1][:, j] - y) / R
                h = np.where(q < 1, -dep * (1 - q * q) + rim * q**3, rim * np.exp(-(((q - 1) / 0.45) ** 2)))
                Z2[i0:i1, j] += np.where(q < 3, h, 0)
            return z
        for x, y, R, dep, rim in CRAT:
            sel = np.nonzero((np.abs(X - x) < 3 * R) & (np.abs(Y - y) < 3 * R))[0]
            if not len(sel):
                continue
            q = np.hypot(X[sel] - x, Y[sel] - y) / R
            h = np.where(q < 1, -dep * (1 - q * q) + rim * q**3, rim * np.exp(-(((q - 1) / 0.45) ** 2)))
            z[sel] += h
    else:
        z = 0.32 * fbm(X / 22, Y / 22, 3, 4) + 0.035 * fbm(X / 2.5, Y / 2.5, 7, 3)
    return z


def relief_loin(X, Y):
    dcam = np.hypot(X - CX, Y - CY)
    if LUN:  # massif à l'horizon
        return smoothstep(2200, 4800, dcam) * (
            330 * ridged(X / 1300, Y / 1300, 31, 5) ** 2.2 * smoothstep(-0.2, 0.5, fbm(X / 4000, Y / 4000, 37, 2))
            + 35 * fbm(X / 400, Y / 400, 41, 4)
        )
    # collines et montagnes de La Réunion, noyées dans la brume
    return (
        smoothstep(250, 1200, dcam) * 22 * (fbm(X / 380, Y / 380, 61, 5) * 0.5 + 0.5)
        + smoothstep(3800, 7500, dcam) * o_("mont", 950) * ridged(X / 2600, Y / 2600, 71, 7) ** 1.3
    )


z00 = relief_proche(np.zeros(1), np.zeros(1))[0]


def hauteur(X, Y, polaire=None):
    rt = np.hypot(X, Y)
    f = 0.04 + 0.96 * smoothstep(0.6, 2.4, rt)
    return (relief_proche(X, Y, polaire) - z00) * f + relief_loin(X, Y)


def sol_polaire(name, r, th, closed):
    """Grille polaire centrée sur le tracker (rayons en progression géométrique : facettes ~ constantes à l'écran)."""
    RR, TT = np.meshgrid(r, th, indexing="ij")
    X, Y = (RR * np.cos(TT)).ravel(), (RR * np.sin(TT)).ravel()
    V = np.stack([X, Y, hauteur(X, Y, (r, th) if closed else None)], 1)
    nr, nt = len(r), len(th)
    ii, jj = np.meshgrid(np.arange(nr - 1), np.arange(nt if closed else nt - 1), indexing="ij")
    j2 = (jj + 1) % nt
    F = np.stack([ii * nt + jj, (ii + 1) * nt + jj, (ii + 1) * nt + j2, ii * nt + j2], -1).reshape(-1, 4).astype(np.int32)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    o = bpy.data.objects.new(name, me)
    COLL.objects.link(o)
    print(name, len(V), "sommets")
    return o


R1 = 9000.0 if LUN else 14000.0
ground = sol_polaire(
    "Sol",
    0.03 * ((RN + 0.6) / 0.03) ** np.linspace(0, 1, int(o_("nrn", 700))),
    np.linspace(0, 2 * math.pi, int(o_("ntn", 1500)), endpoint=False),
    True,
)
ground_far = sol_polaire(
    "SolLoin",
    (RN - 0.4) * (R1 / (RN - 0.4)) ** np.linspace(0, 1, int(o_("nrf", 1500))),
    (
        np.linspace(0, 2 * math.pi, int(o_("ntf", 2000)), endpoint=False)
        if TOUR
        else np.linspace(WMID - WHALF - 0.05, WMID + WHALF + 0.05, int(o_("ntf", 800)))
    ),
    TOUR,
)


def h_at(x, y):
    return float(hauteur(np.array([x]), np.array([y]))[0])


# ------------------------------------------------------------------ cailloux
def rock_mesh(i, g):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1)
    o = bpy.context.object
    me = o.data
    off = Vector((g.uniform(-50, 50), g.uniform(-50, 50), g.uniform(-50, 50)))
    sx, sy = g.uniform(0.8, 1.4), g.uniform(0.6, 1.1)
    ang = g.uniform(0.0, 0.22)
    for v in me.vertices:
        p = v.co.copy()
        d = (
            1
            + 0.34 * noise.fractal(p * 0.9 + off, 0.9, 2.1, 5)
            + 0.05 * noise.noise(p * 5 + off)
            - ang * noise.noise(p * 1.7 + off, noise_basis="VORONOI_F2F1")
        )
        q = p * d
        v.co = Vector((q.x * sx, q.y * sy, q.z * 0.62))
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.name = f"caillou{i}"
    data = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    return data


ROCHES = []


def place_rocks(n, rmin, rmax, kdist, mat, seed, near_excl):
    g = np.random.default_rng(seed)
    meshes = [rock_mesh(i, g) for i in range(8)]
    for me in meshes:
        me.materials.append(mat)
    col = bpy.data.collections.new("Cailloux")
    COLL.children.link(col)
    k = 0
    objs = []
    g1 = g
    g2 = np.random.default_rng(seed + 1000)
    for essai in range(2 * n if TOUR else n):  # second passage : tout ce qui est hors du champ des images
        dehors = essai >= n
        g = g2 if dehors else g1
        R = min(rmax, rmin * (1 - g.random()) ** (-1 / 1.9))
        dmax = min(R * kdist, 2500.0)
        if dmax < 1.6:
            continue
        r = math.sqrt(g.uniform(0.5**2, dmax**2))
        a = g.uniform(-math.pi, math.pi)
        x, y = r * math.cos(a), r * math.sin(a)
        if (r > RN and not in_wedge(x, y)) if not dehors else (r <= RN or in_wedge(x, y)):
            continue
        rt = r
        if rt < near_excl + R or (R > 0.02 and rt < 0.75 + R):
            continue
        if R > 0.05 and corridor(x, y, R):
            continue
        amas = float(vnoise(np.array([x / 5.0]), np.array([y / 5.0]), seed + 3)[0])
        if g.random() > 0.08 + 0.92 * float(smoothstep(0.45, 0.85, amas)):
            continue
        o = bpy.data.objects.new("c", meshes[k % 8])
        k += 1
        s = R * g.uniform(0.8, 1.2)
        o.scale = (s, s, s * g.uniform(0.8, 1.3))
        o.rotation_euler = (g.uniform(-0.25, 0.25), g.uniform(-0.25, 0.25), g.uniform(0, 6.283))
        o.location = (x, y, 0.0)
        o["R"] = s
        objs.append((o, x, y, s))
        col.objects.link(o)
    zz = hauteur(np.array([q[1] for q in objs]), np.array([q[2] for q in objs]))
    for (o, x, y, s), z in zip(objs, zz):
        o.location.z = float(z) - 0.42 * s * 0.62
    ROCHES.extend(objs)
    print("cailloux", k)


# ------------------------------------------------------------------ matériaux du tracker
MATS = {}


def MAT(key):
    if key in MATS:
        return MATS[key]
    if key == "cellules":
        m = cell_material()
    else:
        s = dict(matieres.MATIERES[key])
        base = s.pop("base")
        met = s.pop("metallic")
        rough = s.pop("rough")
        rn = s.pop("rnoise", 0.25)
        m = principled(key, base, met, rough, rn, **s)
    MATS[key] = m
    return m


def cell_material():
    """Cellules polycristallines (cristaux bleus en mosaïque), 2 rubans par cellule, verre par-dessus."""
    m, nt, b = new_mat("cellules")
    tc = node(nt, "ShaderNodeTexCoord")
    tc.object = frame
    vor = node(nt, "ShaderNodeTexVoronoi", i_Scale=260.0)
    ramp = node(nt, "ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.010, 0.022, 0.075, 1)
    ramp.color_ramp.elements[1].color = (0.028, 0.06, 0.17, 1)
    lk(nt, tc.outputs["Object"], vor.inputs["Vector"])
    bw = node(nt, "ShaderNodeRGBToBW")
    lk(nt, vor.outputs["Color"], bw.inputs["Color"])
    lk(nt, bw.outputs["Val"], ramp.inputs["Fac"])
    # rubans (busbars) : lignes le long de e2 à ±cw/4 du centre de chaque cellule
    sep = node(nt, "ShaderNodeSeparateXYZ")
    lk(nt, tc.outputs["Object"], sep.inputs["Vector"])
    pitch, cw = 0.0358, 0.0338
    masks = []
    for sgn in (-1, 1):
        a = node(nt, "ShaderNodeMath", operation="SUBTRACT")
        a.inputs[1].default_value = sgn * cw / 4
        lk(nt, sep.outputs["X"], a.inputs[0])
        dv = node(nt, "ShaderNodeMath", operation="DIVIDE")
        dv.inputs[1].default_value = pitch
        lk(nt, a.outputs[0], dv.inputs[0])
        pp = node(nt, "ShaderNodeMath", operation="PINGPONG")
        pp.inputs[1].default_value = 0.5
        lk(nt, dv.outputs[0], pp.inputs[0])
        lt = node(nt, "ShaderNodeMath", operation="LESS_THAN")
        lt.inputs[1].default_value = 0.0006 / pitch
        lk(nt, pp.outputs[0], lt.inputs[0])
        masks.append(lt)
    mx = node(nt, "ShaderNodeMath", operation="MAXIMUM")
    lk(nt, masks[0].outputs[0], mx.inputs[0])
    lk(nt, masks[1].outputs[0], mx.inputs[1])
    mix = node(nt, "ShaderNodeMix", data_type="RGBA")
    mix.inputs["B"].default_value = (0.62, 0.63, 0.65, 1)
    lk(nt, mx.outputs[0], mix.inputs["Factor"])
    lk(nt, ramp.outputs["Color"], mix.inputs["A"])
    lk(nt, mix.outputs["Result"], b.inputs["Base Color"])
    lk(nt, mx.outputs[0], b.inputs["Metallic"])
    b.inputs["Roughness"].default_value = 0.35
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.02
    return m


for o in parts:
    o.data.materials.clear()
    o.data.materials.append(MAT(matieres.matiere_de(o["part"], LUN)))

# ------------------------------------------------------------------ sol, cailloux, herbe
mg, nt, b = new_mat("sol")
tc = node(nt, "ShaderNodeTexCoord")
n1 = node(nt, "ShaderNodeTexNoise", i_Scale=0.25, i_Detail=4.0)
n2 = node(nt, "ShaderNodeTexNoise", i_Scale=3.0, i_Detail=6.0)
for n in (n1, n2):
    lk(nt, tc.outputs["Object"], n.inputs["Vector"])
mixv = node(nt, "ShaderNodeMath", operation="MULTIPLY_ADD")
mixv.inputs[1].default_value = 0.35
lk(nt, n1.outputs["Fac"], mixv.inputs[0])
lk(nt, n2.outputs["Fac"], mixv.inputs[2])
ramp = node(nt, "ShaderNodeValToRGB")
lk(nt, mixv.outputs[0], ramp.inputs["Fac"])
bumps = []
for sc_, st in ((22.0, 0.35), (140.0, 0.25), (700.0, 0.12)):
    nn = node(nt, "ShaderNodeTexNoise", i_Scale=sc_, i_Detail=6.0)
    lk(nt, tc.outputs["Object"], nn.inputs["Vector"])
    bp = node(nt, "ShaderNodeBump", i_Strength=st, i_Distance=0.004 if sc_ < 100 else 0.0015)
    lk(nt, nn.outputs["Fac"], bp.inputs["Height"])
    if bumps:
        lk(nt, bumps[-1].outputs["Normal"], bp.inputs["Normal"])
    bumps.append(bp)
if LUN:
    vo = node(nt, "ShaderNodeTexVoronoi", i_Scale=7.0)
    lk(nt, tc.outputs["Object"], vo.inputs["Vector"])
    vr = node(nt, "ShaderNodeMapRange", **{"i_From Min": 0.0, "i_From Max": 0.45, "i_To Min": 0.0, "i_To Max": 1.0})
    vr.interpolation_type = "SMOOTHSTEP"
    lk(nt, vo.outputs["Distance"], vr.inputs["Value"])
    bpv = node(nt, "ShaderNodeBump", i_Strength=0.45, i_Distance=0.03)
    lk(nt, vr.outputs["Result"], bpv.inputs["Height"])
    lk(nt, bpv.outputs["Normal"], bumps[0].inputs["Normal"])
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (0.07, 0.068, 0.065, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (0.17, 0.164, 0.155, 1)
    dif = node(nt, "ShaderNodeBsdfDiffuse", i_Roughness=1.0)
    lk(nt, ramp.outputs["Color"], dif.inputs["Color"])
    lk(nt, bumps[-1].outputs["Normal"], dif.inputs["Normal"])
    out = nt.nodes["Material Output"]
    lk(nt, dif.outputs["BSDF"], out.inputs["Surface"])
    nt.nodes.remove(b)
else:
    e = ramp.color_ramp.elements
    e[0].position = 0.3
    e[0].color = (0.045, 0.035, 0.022, 1)
    e[1].position = 0.7
    e[1].color = (0.05, 0.085, 0.022, 1)
    geo = node(nt, "ShaderNodeNewGeometry")
    sz = node(nt, "ShaderNodeSeparateXYZ")
    lk(nt, geo.outputs["Position"], sz.inputs["Vector"])
    mz = node(nt, "ShaderNodeMapRange", **{"i_From Min": 2.0, "i_From Max": 30.0})
    mz.interpolation_type = "SMOOTHSTEP"
    lk(nt, sz.outputs["Z"], mz.inputs["Value"])
    nf = node(nt, "ShaderNodeTexNoise", i_Scale=0.02, i_Detail=5.0)
    lk(nt, tc.outputs["Object"], nf.inputs["Vector"])
    nd = node(nt, "ShaderNodeTexNoise", i_Scale=0.06, i_Detail=3.0)
    lk(nt, tc.outputs["Object"], nd.inputs["Vector"])
    fm = node(nt, "ShaderNodeMath", operation="MULTIPLY")
    lk(nt, mz.outputs["Result"], fm.inputs[0])
    lk(nt, nf.outputs["Fac"], fm.inputs[1])
    fm2 = node(nt, "ShaderNodeMath", operation="MULTIPLY", use_clamp=True)
    fm2.inputs[1].default_value = 1.6
    lk(nt, fm.outputs[0], fm2.inputs[0])
    dr = node(nt, "ShaderNodeMapRange", **{"i_From Min": 0.55, "i_From Max": 0.75})
    lk(nt, nd.outputs["Fac"], dr.inputs["Value"])
    m1 = node(nt, "ShaderNodeMix", data_type="RGBA")
    m1.inputs["B"].default_value = (0.13, 0.11, 0.05, 1)
    lk(nt, ramp.outputs["Color"], m1.inputs["A"])
    lk(nt, dr.outputs["Result"], m1.inputs["Factor"])
    m2 = node(nt, "ShaderNodeMix", data_type="RGBA")
    m2.inputs["B"].default_value = (0.016, 0.036, 0.013, 1)
    lk(nt, m1.outputs["Result"], m2.inputs["A"])
    lk(nt, fm2.outputs[0], m2.inputs["Factor"])
    lk(nt, m2.outputs["Result"], b.inputs["Base Color"])
    lk(nt, bumps[-1].outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.85
ground.data.materials.append(mg)
ground_far.data.materials.append(mg)

mr, nt, b = new_mat("caillou")
tc = node(nt, "ShaderNodeTexCoord")
ob = node(nt, "ShaderNodeObjectInfo")
nn = node(nt, "ShaderNodeTexNoise", i_Scale=6.0, i_Detail=8.0)
lk(nt, tc.outputs["Object"], nn.inputs["Vector"])
bp = node(nt, "ShaderNodeBump", i_Strength=0.6, i_Distance=0.05)
lk(nt, nn.outputs["Fac"], bp.inputs["Height"])
ramp = node(nt, "ShaderNodeValToRGB")
add = node(nt, "ShaderNodeMath", operation="MULTIPLY_ADD")
add.inputs[1].default_value = 0.5
lk(nt, nn.outputs["Fac"], add.inputs[0])
lk(nt, ob.outputs["Random"], add.inputs[2])
lk(nt, add.outputs[0], ramp.inputs["Fac"])
if LUN:
    ramp.color_ramp.elements[0].color = (0.10, 0.098, 0.094, 1)
    ramp.color_ramp.elements[1].color = (0.24, 0.235, 0.225, 1)
    dif = node(nt, "ShaderNodeBsdfDiffuse", i_Roughness=1.0)
    lk(nt, ramp.outputs["Color"], dif.inputs["Color"])
    lk(nt, bp.outputs["Normal"], dif.inputs["Normal"])
    lk(nt, dif.outputs["BSDF"], nt.nodes["Material Output"].inputs["Surface"])
    nt.nodes.remove(b)
    place_rocks(int(o_("nrock", 34000)), 0.012, 2.2, 1400, mr, 21, 0.55)
else:
    ramp.color_ramp.elements[0].color = (0.025, 0.024, 0.024, 1)
    ramp.color_ramp.elements[1].color = (0.07, 0.065, 0.06, 1)
    lk(nt, ramp.outputs["Color"], b.inputs["Base Color"])
    lk(nt, bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.7
    place_rocks(int(o_("nrock", 3000)), 0.03, 0.9, 700, mr, 23, 0.5)


def tuft_mesh(i, g):
    V, F, RN, TT = [], [], [], []
    nb = int(g.integers(22, 36))
    for _ in range(nb):
        a = g.uniform(0, 6.283)
        rr_ = 0.045 * math.sqrt(g.random())
        bx, by = rr_ * math.cos(a), rr_ * math.sin(a)
        hb = g.uniform(0.05, 0.19)
        la = a + g.normal(0, 0.6)
        lean = g.uniform(0.05, 0.65)
        lx, ly = math.cos(la), math.sin(la)
        ps = g.uniform(0, 6.283)
        wx, wy = math.cos(ps), math.sin(ps)
        w0 = g.uniform(0.0025, 0.0055)
        u = g.random()
        k0 = len(V)
        K = 5
        for k in range(K + 1):
            t = k / K
            cx = bx + lx * hb * lean * t * t
            cy = by + ly * hb * lean * t * t
            cz = hb * t * (1 - 0.35 * lean * t)
            w = w0 * (1 - t) ** 0.7 + 0.0003
            V += [(cx - wx * w / 2, cy - wy * w / 2, cz), (cx + wx * w / 2, cy + wy * w / 2, cz)]
            RN += [u, u]
            TT += [t, t]
        for k in range(K):
            j = k0 + 2 * k
            F.append((j, j + 1, j + 3, j + 2))
    me = bpy.data.meshes.new(f"touffe{i}")
    me.from_pydata(V, [], F)
    me.update()
    for nm, arr in (("rnd", RN), ("hh", TT)):
        at = me.attributes.new(nm, "FLOAT", "POINT")
        at.data.foreach_set("value", arr)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return me


if not LUN:
    mh = bpy.data.materials.new("herbe")
    mh.use_nodes = True
    nt = mh.node_tree
    b = nt.nodes["Principled BSDF"]
    a1 = node(nt, "ShaderNodeAttribute", attribute_name="rnd")
    a2 = node(nt, "ShaderNodeAttribute", attribute_name="hh")
    ob = node(nt, "ShaderNodeObjectInfo")
    mx_ = node(nt, "ShaderNodeMath", operation="MULTIPLY_ADD")
    mx_.inputs[1].default_value = 0.6
    ob6 = node(nt, "ShaderNodeMath", operation="MULTIPLY")
    ob6.inputs[1].default_value = 0.4
    lk(nt, ob.outputs["Random"], ob6.inputs[0])
    lk(nt, a1.outputs["Fac"], mx_.inputs[0])
    lk(nt, ob6.outputs[0], mx_.inputs[2])
    ramp = node(nt, "ShaderNodeValToRGB")
    lk(nt, mx_.outputs[0], ramp.inputs["Fac"])
    e = ramp.color_ramp.elements
    e[0].position = 0.0
    e[0].color = (0.040, 0.080, 0.012, 1)
    e[1].position = 0.55
    e[1].color = (0.10, 0.15, 0.028, 1)
    e3 = e.new(0.82)
    e3.color = (0.22, 0.20, 0.06, 1)
    e4 = e.new(1.0)
    e4.color = (0.36, 0.30, 0.14, 1)
    dk = node(nt, "ShaderNodeMath", operation="MULTIPLY_ADD")
    dk.inputs[1].default_value = 0.65
    dk.inputs[2].default_value = 0.35
    lk(nt, a2.outputs["Fac"], dk.inputs[0])
    mul = node(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    mul.inputs["Factor"].default_value = 1.0
    lk(nt, ramp.outputs["Color"], mul.inputs["A"])
    lk(nt, dk.outputs[0], mul.inputs["B"])
    lk(nt, mul.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.5
    b.inputs["Specular IOR Level"].default_value = 0.35
    tr = node(nt, "ShaderNodeBsdfTranslucent")
    lk(nt, mul.outputs["Result"], tr.inputs["Color"])
    ms = node(nt, "ShaderNodeMixShader")
    ms.inputs["Fac"].default_value = 0.3
    lk(nt, b.outputs["BSDF"], ms.inputs[1])
    lk(nt, tr.outputs["BSDF"], ms.inputs[2])
    lk(nt, ms.outputs["Shader"], nt.nodes["Material Output"].inputs["Surface"])
    g = np.random.default_rng(31)
    tufts = [tuft_mesh(i, g) for i in range(12)]
    for me in tufts:
        me.materials.append(mh)
    col = bpy.data.collections.new("Herbe")
    COLL.children.link(col)
    NTF = int(o_("ntuft", 140000))
    k = 0
    RG = o_("rgrass", 200.0)
    objs = []
    g1 = g
    g2 = np.random.default_rng(1031)
    for essai in range(2 * NTF if TOUR else NTF):
        dehors = essai >= NTF
        g = g2 if dehors else g1
        r = g.uniform(0.12, RG)
        a = g.uniform(-math.pi, math.pi)
        x, y = r * math.cos(a), r * math.sin(a)
        if ((r > RN and not in_wedge(x, y)) if not dehors else (r <= RN or in_wedge(x, y))) or (r > 40 and g.random() > 40 / r):
            continue
        o = bpy.data.objects.new("t", tufts[k % 12])
        k += 1
        s = g.uniform(0.7, 1.35)
        o.scale = (s, s, s * g.uniform(0.75, 1.3))
        o.rotation_euler = (g.normal(0, 0.06), g.normal(0, 0.06), g.uniform(0, 6.283))
        o.location = (x, y, 0.0)
        o["t"] = (k - 1) % 12
        objs.append((o, x, y))
        col.objects.link(o)
    zz = hauteur(np.array([q[1] for q in objs]), np.array([q[2] for q in objs]))
    for (o, x, y), z in zip(objs, zz):
        o.location.z = float(z) - 0.004
    TOUFFES = [q[0] for q in objs]
    print("touffes", k)

# ------------------------------------------------------------------ lumière et monde
sd = bpy.data.lights.new("Soleil", "SUN")
sd.angle = math.radians(0.53)
sun = bpy.data.objects.new("Soleil", sd)
COLL.objects.link(sun)
sun.rotation_euler = Vector(tuple(-sun_dir)).to_track_quat("-Z", "Y").to_euler()
world = bpy.data.worlds.new("Monde")
sc.world = world
world.use_nodes = True
wn = world.node_tree
bg = wn.nodes["Background"]
if LUN:
    sd.energy = o_("sun", 5.0)
    sd.color = (1.0, 0.985, 0.96)
    bg.inputs["Color"].default_value = (0.0016, 0.0019, 0.0026, 1)
    bg.inputs["Strength"].default_value = o_("fill", 1.0)
else:
    sd.energy = o_("sun", 4.2)
    sd.color = (1.0, 0.80, 0.58)
    sky = wn.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_disc = False
    sky.sun_elevation = EL
    sky.sun_rotation = math.atan2(sh[0], sh[1])
    sky.dust_density = 2.5
    wn.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = o_("fill", 0.22)
    # reflets : le ciel vu dans le verre du panneau est atténué (sinon le panneau paraît blanc)
    lp = wn.nodes.new("ShaderNodeLightPath")
    bg2 = wn.nodes.new("ShaderNodeBackground")
    wn.links.new(sky.outputs["Color"], bg2.inputs["Color"])
    bg2.inputs["Strength"].default_value = o_("fill", 0.22) * o_("refl", 0.2)
    mxw = wn.nodes.new("ShaderNodeMixShader")
    out_w = wn.nodes["World Output"]
    wn.links.new(lp.outputs["Is Glossy Ray"], mxw.inputs["Fac"])
    wn.links.new(bg.outputs["Background"], mxw.inputs[1])
    wn.links.new(bg2.outputs["Background"], mxw.inputs[2])
    wn.links.new(mxw.outputs["Shader"], out_w.inputs["Surface"])

# ------------------------------------------------------------------ rendu
sc.render.engine = "CYCLES"
cy = sc.cycles
cy.device = "CPU"
cy.samples = SPP
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.02
try:
    cy.use_denoising = True
    cy.denoiser = "OPENIMAGEDENOISE"
except Exception as ex:
    print("pas de débruitage", ex)
    cy.use_denoising = False
cy.max_bounces = 6
cy.diffuse_bounces = 3
cy.glossy_bounces = 3
cy.transmission_bounces = 3
cy.transparent_max_bounces = 8
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.render.image_settings.color_depth = "8"
sc.view_settings.view_transform = "AgX"
try:
    sc.view_settings.look = OPT.get("look", "AgX - Medium High Contrast")
except Exception as ex:
    print("look", ex)
sc.view_settings.exposure = o_("exp", 0.0)

if not LUN:  # brume : mélange vers la couleur du ciel bas selon la distance (passe Mist), alpha conservé
    bpy.context.view_layer.use_pass_mist = True
    world.mist_settings.start = 25
    world.mist_settings.depth = 9000
    world.mist_settings.falloff = "LINEAR"
    sc.use_nodes = True
    tree = sc.node_tree
    for n_ in list(tree.nodes):
        tree.nodes.remove(n_)
    rl = tree.nodes.new("CompositorNodeRLayers")
    comp = tree.nodes.new("CompositorNodeComposite")
    pw = tree.nodes.new("CompositorNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 0.7
    mu = tree.nodes.new("CompositorNodeMath")
    mu.operation = "MULTIPLY"
    mu.inputs[1].default_value = o_("haze", 0.85)
    rgb = tree.nodes.new("CompositorNodeRGB")
    rgb.outputs[0].default_value = (o_("hr", 0.26), o_("hg", 0.34), o_("hb", 0.54), 1)
    pm = tree.nodes.new("CompositorNodeMixRGB")
    pm.blend_type = "MULTIPLY"
    pm.inputs[0].default_value = 1
    mx2 = tree.nodes.new("CompositorNodeMixRGB")
    mx2.blend_type = "MIX"
    L = tree.links
    L.new(rl.outputs["Mist"], pw.inputs[0])
    L.new(pw.outputs[0], mu.inputs[0])
    L.new(rgb.outputs[0], pm.inputs[1])
    L.new(rl.outputs["Alpha"], pm.inputs[2])
    L.new(mu.outputs[0], mx2.inputs[0])
    L.new(rl.outputs["Image"], mx2.inputs[1])
    L.new(pm.outputs[0], mx2.inputs[2])
    L.new(mx2.outputs[0], comp.inputs["Image"])
    L.new(rl.outputs["Alpha"], comp.inputs["Alpha"])


def exporter_3d():
    """Relief, cailloux, touffes d'herbe et caméra : ce dont la page et la cuisson de la lumière ont besoin."""
    n = 1536
    L = 14.0  # carte de hauteur du sol proche (28 m x 28 m)
    g_ = (np.arange(n) + 0.5) / n * 2 * L - L
    XX, YY = np.meshgrid(g_, g_)
    hp = np.concatenate([hauteur(XX[i : i + 128].ravel(), YY[i : i + 128].ravel()) for i in range(0, n, 128)]).reshape(n, n)
    rr = np.geomspace(8.0, 9000.0 if LUN else 14000.0, 420)
    tt = np.linspace(0, 2 * math.pi, 720, endpoint=False)
    RR, TT = np.meshgrid(rr, tt, indexing="ij")
    hl = hauteur((RR * np.cos(TT)).ravel(), (RR * np.sin(TT)).ravel(), (rr, tt)).reshape(420, 720)
    bpy.context.view_layer.update()
    d = dict(
        kind=KIND,
        sun=np.array(sun_dir),
        root_rot=root.rotation_euler.z,
        EL=EL,
        a_cam1=a_cam1,
        d1=d1,
        h1=h1,
        hz1=HZ1,
        lens1=LENS1,
        pc=np.array(pc),
        nrm=np.array(FM.to_3x3() @ Vector((0, 0, 1))),
        frame=np.array(FM),
        hp=hp.astype(np.float32),
        hpL=L,
        hl=hl.astype(np.float32),
        hlr=rr,
        hlt=tt,
    )
    # cailloux : formes et poses
    rm = {}
    for q in ROCHES:
        rm.setdefault(q[0].data.name, len(rm))
    formes = sorted(rm, key=lambda s: rm[s])
    d["rocs_v"] = np.stack([np.array([v.co[:] for v in bpy.data.meshes[s].vertices]) for s in formes]).astype(np.float32)
    d["rocs_f"] = np.array([p.vertices[:] for p in bpy.data.meshes[formes[0]].polygons], np.int32)
    d["rocs_m"] = np.stack([np.array(q[0].matrix_world)[:3] for q in ROCHES]).astype(np.float32)
    d["rocs_t"] = np.array([rm[q[0].data.name] for q in ROCHES], np.int32)
    d["rocs_R"] = np.array([q[3] for q in ROCHES], np.float32)
    if not LUN:
        vs, fs, rnd, hh = [], [], [], []
        for me in tufts:
            vs.append(np.array([v.co[:] for v in me.vertices], np.float32))
            fs.append(np.array([p.vertices[:] for p in me.polygons], np.int32))
            rnd.append(np.array([a.value for a in me.attributes["rnd"].data], np.float32))
            hh.append(np.array([a.value for a in me.attributes["hh"].data], np.float32))
        for i in range(12):
            d[f"tv{i}"], d[f"tf{i}"], d[f"tr{i}"], d[f"th{i}"] = vs[i], fs[i], rnd[i], hh[i]
        pr = [o for o in TOUFFES if math.hypot(o.location.x, o.location.y) < 30]
        d["touffes_m"] = np.stack([np.array(o.matrix_world)[:3] for o in pr]).astype(np.float32)
        d["touffes_t"] = np.array([o["t"] for o in pr], np.int32)
    np.savez_compressed(chemins.scene(KIND, "scene.npz"), **d)
    print(
        "soleil",
        sun_dir,
        "touffes < 30 m",
        len(d.get("touffes_t", [])),
        "cailloux",
        len(ROCHES),
        "dont < 12 m",
        sum(math.hypot(q[1], q[2]) < 12 for q in ROCHES),
    )
    bpy.ops.wm.save_as_mainfile(filepath=chemins.scene(KIND, "scene.blend"), compress=False)
    print("scène enregistrée", round(time.time() - t_debut), "s")


if TOUR:
    exporter_3d()
    sys.exit()

# ------------------------------------------------------------------ images de la page
OUTD = OUT
DO = OPT.get("do", "hero,seq,fin").split(",")
INFO = {"kind": KIND}


def still(camobj, w, h, spp, path):
    sc.camera = camobj
    sc.render.resolution_x, sc.render.resolution_y = w, h
    cy.samples = spp
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


sc.render.use_motion_blur = False
if "hero" in DO:
    still(cam, W, H, SPP, os.path.join(OUTD, "hero.png"))

camSd = bpy.data.cameras.new("camS")
camSd.sensor_fit = "HORIZONTAL"
camSd.sensor_width = 36
camSd.clip_start = 0.05
camSd.clip_end = 30000
camS = bpy.data.objects.new("camS", camSd)
COLL.objects.link(camS)
NF = int(o_("nf", 36))


def etat(t):
    e = t * t * t * (t * (t * 6 - 15) + 10)
    return (
        a_cam0 + (a_cam1 - a_cam0) * e,
        dist * (d1 / dist) ** e,
        hc + (h1 - hc) * e,
        0.75 + (HZ1 - 0.75) * e,
        LENS0 + (LENS1 - LENS0) * e,
    )


def poser(t, w, h):
    a, d, hg, hz, lens = etat(t)
    camS.location = (d * math.cos(a), d * math.sin(a), hg)
    camS.rotation_euler = (math.pi / 2, 0, a + math.pi / 2)
    camSd.lens = lens
    camSd.shift_y = (hz - 0.5) * h / w
    return hz, lens


if "seq" in DO:
    hzs = []
    for i in range(NF):
        hz, lens = poser(i / (NF - 1), SW, SH)
        hzs.append([round(hz, 5), round(lens, 3)])
        camS.keyframe_insert("location", frame=i + 1)
        camS.keyframe_insert("rotation_euler", frame=i + 1)
        camSd.keyframe_insert("lens", frame=i + 1)
        camSd.keyframe_insert("shift_y", frame=i + 1)
    for ad in (camS.animation_data, camSd.animation_data):
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    INFO["seq"] = {"w": SW, "h": SH, "n": NF, "hz_lens": hzs}
    sc.frame_start, sc.frame_end = int(o_("deb", 1)), NF  # deb=25 : reprendre une séquence interrompue
    sc.camera = camS
    sc.render.resolution_x, sc.render.resolution_y = SW, SH
    cy.samples = int(o_("sspp", 24))
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    sc.render.use_persistent_data = True  # la scène (sol, herbe, cailloux) n'est pas reconstruite à chaque image
    sc.render.filepath = os.path.join(OUTD, "f_####")
    bpy.ops.render.render(animation=True)
    sc.render.use_motion_blur = False
    camS.animation_data_clear()
    camSd.animation_data_clear()

FW, FH = int(o_("fw", 2880)), int(o_("fh", 1620))
hz1, _l = poser(1.0, FW, FH)
sc.camera = camS
sc.render.resolution_x, sc.render.resolution_y = FW, FH
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
camloc = camS.matrix_world.translation.copy()


def ecran(p):
    v = world_to_camera_view(sc, camS, p)
    return v.x, 1 - v.y, v.z


_v, _f = [], []
if not LUN:  # le tracker seul : lancer un rayon sur les 140 000 touffes d'herbe prendrait 10 minutes
    for o in parts:
        M_ = o.matrix_world
        n0 = len(_v)
        _v += [M_ @ v.co for v in o.data.vertices]
        _f += [[n0 + i for i in q.vertices] for q in o.data.polygons]
BVH = BVHTree.FromPolygons(_v, _f) if _v else None


def visible(p):
    d = p - camloc
    L = d.length
    if BVH is not None:
        loc = BVH.ray_cast(camloc, d.normalized(), L + 0.003)[0]
        return loc is None or (loc - p).length < 0.004
    ok, loc, _n, _i, _o, _m = sc.ray_cast(dg, camloc, d.normalized(), distance=L + 0.003)
    return (not ok) or (loc - p).length < 0.004


def points(o, nmax=500):
    M = o.matrix_world
    vs = o.data.vertices
    step = max(1, len(vs) // nmax)
    return [M @ vs[i].co for i in range(0, len(vs), step)]


# une pièce visée par thème, dans l'ordre des thèmes de page/donnees.js : (débuts de noms, position dans la pièce)
TER_A = [
    (["Bras_"], 0.5, 0.5),
    (["Moteur_Elevation", "Berceau_Elevation"], 0.5, 0.5),
    (["Couronne_Azimut", "Ferrure_Secteur"], 0.5, 0.5),
    (["Palier_Axe", "Berceau_"], 0.5, 0.5),
    (["Trepied_Corps", "Trepied_Tube_Haut", "Trepied_Colonne", "Socle"], 0.5, 0.4),
    (["Boite_Corps", "Boite_Couvercle", "Antenne_LoRa", "Console_Boite", "Moteur_Azimut", "Socle"], 0.5, 0.5),
    (["Socle"], 0.5, 0.72),
    (["Capteur_Solaire_Boitier"], 0.5, 0.5),
    (["Cellules_PV"], 0.3, 0.62),
    (["Cellules_PV"], 0.72, 0.25),
    (["Eclisse", "Potence", "Socle"], 0.5, 0.5),
]
LUN_A = [
    (["SOL"], 0.5, 0.5),
    (["Chape", "Support_Moteur", "Palier", "Socle"], 0.5, 0.5),
    (["Roue_Elevation", "Roue_Azimut"], 0.5, 0.5),
    (["Moteur_Elevation", "Moteur_Azimut"], 0.5, 0.5),
    (["Capteur_Solaire_Boitier"], 0.5, 0.5),
    (["Tube_Jambe_Superieur", "Colonne"], 0.5, 0.3),
    (["Cellules_PV"], 0.5, 0.5),
]
anchors = []
for prefs, fx, fy in (LUN_A if LUN else TER_A):
    best = None
    for pre in prefs:
        if pre == "SOL":
            vd = Vector((math.cos(a_cam1 + math.pi), math.sin(a_cam1 + math.pi), 0))
            sd_ = Vector((-vd.y, vd.x, 0))
            cand = []
            for k_ in range(40):
                q = vd * (1.2 + 0.15 * k_) + sd_ * (0.9 if k_ % 2 else -0.9)
                p = Vector((q.x, q.y, h_at(q.x, q.y) + 0.005))
                x_, y_, z_ = ecran(p)
                if 0.05 < x_ < 0.95 and 0.05 < y_ < 0.95 and z_ > 0 and visible(p):
                    cand.append((x_, y_))
            if cand:
                best = min(cand, key=lambda c: (c[1] - 0.8) ** 2 + (abs(c[0] - 0.5) - 0.12) ** 2)
            break
        vis = []
        for o in parts:
            if not o["part"].startswith(pre):
                continue
            for p in points(o):
                x_, y_, z_ = ecran(p)
                if 0 < x_ < 1 and 0 < y_ < 1 and z_ > 0 and visible(p):
                    vis.append((x_, y_))
        if len(vis) >= 3:
            xs, ys = [v[0] for v in vis], [v[1] for v in vis]
            tx, ty = min(xs) + fx * (max(xs) - min(xs)), min(ys) + fy * (max(ys) - min(ys))
            best = min(vis, key=lambda v: (v[0] - tx) ** 2 + (v[1] - ty) ** 2)
            break
    anchors.append([round(best[0], 4), round(best[1], 4)] if best else None)
allp = [ecran(p) for o in parts for p in points(o, 60)]
INFO["fin"] = {
    "w": FW,
    "h": FH,
    "hz": round(hz1, 5),
    "anchors": anchors,
    "bbox": [
        round(min(a[0] for a in allp), 4),
        round(min(a[1] for a in allp), 4),
        round(max(a[0] for a in allp), 4),
        round(max(a[1] for a in allp), 4),
    ],
}
print("ancrages", anchors)
json.dump(INFO, open(os.path.join(OUTD, "info.json"), "w"), indent=1)
if "fin" in DO:
    still(camS, FW, FH, int(o_("fspp", 96)), os.path.join(OUTD, "fin.png"))
print("FIN", OUT)
