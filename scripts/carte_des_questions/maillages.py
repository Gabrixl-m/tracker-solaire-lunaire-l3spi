"""Maillages des deux trackers, tirés de la CAO du dépôt.

    python maillages.py images lun|ter     un .obj par tracker, pour les images de la page (scene.py images)
    python maillages.py 3d lun|ter         un .npz par tracker, pour la 3D : normales exactes des surfaces CAO et triangles
                                           réguliers sur les grandes faces (la lumière y est cuite point par point)

Repère : Y en haut, millimètres, comme les rendus du dépôt. Le cas lunaire est posé pour un Soleil à 30° de hauteur,
le cas terrestre à 15°. Il faut : cadquery, numpy, triangle."""

import json
import math
import os
import sys
import time

import chemins

sys.path.insert(0, chemins.SCRIPTS)
import cadquery as cq
import numpy as np
import triangle as tr
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.GeomAbs import GeomAbs_Cone, GeomAbs_Cylinder, GeomAbs_Plane
from OCP.StdPrs import StdPrs_ToolTriangulatedShape
from OCP.TopAbs import TopAbs_REVERSED
from OCP.TopLoc import TopLoc_Location

EL = {"lun": 30.0, "ter": 15.0}  # hauteur du Soleil pour la pose (degrés)
LMAX = 7.0  # arête la plus longue sur les grandes pièces (mm)
PETIT = (
    "Vis_M",
    "Ecrou",
    "Rondelle",
    "Insert",
    "Cale_",
    "Goupille",
    "Vis_Pression",
    "Trepied_Vis",
    "Vis_Butee",
    "Roulement",
    "Tige_",
    "Bille",
)
EXCL = ("Ancrage", "Unite_Controle", "Faisceau")  # absents de la scène
CACHES = ("Batterie_12V", "Regulateur_Charge", "Plaque_Electronique", "Support_Plaque", "Wattmetres", "Joint_EPDM")  # dans la boîte fermée


# ---------------------------------------------------------------------------------------- les deux assemblages
def lunaire():
    import generate_tracker as G

    G.build_parts()
    G.build_tripod()
    pose = list(G.POSES)[0]
    return G.build_assembly(G.POSES[pose][0], EL["lun"], pose)


def terrestre():
    import generate_boite as BO
    import generate_fourche as F
    import generate_tracker as G

    F.construire()
    # sans l'amorce de câble : la scène ne montre aucun câble
    G.PARTS["Presse_Etoupe_PG7"] = (BO.presse_etoupe(cable=False), *G.PARTS["Presse_Etoupe_PG7"][1:])
    D, noms = F.sur_trepied()
    return D.assemblage(0.0, EL["ter"], noms, lest=False)


# ---------------------------------------------------------------------------------------- pour les images
def ecrire_obj(assy, nom, tol):
    lignes, meta, nv = [f"# {nom}\n"], [], 0
    for i, (shape, name, loc, col) in enumerate(assy):
        if any(c in name for c in CACHES):
            continue
        vs, tri = shape.moved(loc).tessellate(tol, 0.2)
        if not tri:
            continue
        c = col.toTuple() if col else (0.8, 0.8, 0.8, 1)
        g = f"p{i:04d}"
        meta.append(dict(g=g, name=name, col=[round(x, 3) for x in c[:3]]))
        lignes.append(f"o {g}\n")
        lignes += [f"v {v.x:.3f} {v.y:.3f} {v.z:.3f}\n" for v in vs]
        lignes += [f"f {a + 1 + nv} {b + 1 + nv} {d + 1 + nv}\n" for a, b, d in tri]
        nv += len(vs)
    open(chemins.maillages(nom + ".obj"), "w").writelines(lignes)
    json.dump(meta, open(chemins.maillages(nom + ".json"), "w"), ensure_ascii=False, indent=0)
    print(nom, len(meta), "pièces", nv, "sommets")


# ---------------------------------------------------------------------------------------- pour la 3D
def couper_bord(V2, seg, L3, lmax):
    """Coupe les arêtes de bord trop longues en morceaux égaux : la règle ne dépend que de la longueur, donc deux faces voisines coupent pareil."""
    pts, segs, orig = [], [], []
    n = len(V2)
    for (a, b), L in zip(seg, L3):
        k = int(math.ceil(L / lmax - 1e-6))
        prev = a
        for i in range(1, k):
            pts.append((a, b, i / k))
            cur = n + len(pts) - 1
            segs.append((prev, cur))
            prev = cur
        segs.append((prev, b))
    return pts, segs


def face_mesh(f, lmax, raff):
    loc = TopLoc_Location()
    T = BRep_Tool.Triangulation_s(f, loc)
    if T is None:
        return None
    StdPrs_ToolTriangulatedShape.ComputeNormals_s(f, T)
    n, m = T.NbNodes(), T.NbTriangles()
    M = loc.Transformation()
    P = np.array([[p.X(), p.Y(), p.Z()] for p in (T.Node(i + 1).Transformed(M) for i in range(n))])
    rev = f.Orientation() == TopAbs_REVERSED
    # ComputeNormals tient déjà compte de l'orientation de la face
    N = np.array([[d.X(), d.Y(), d.Z()] for d in (T.Normal(i + 1).Transformed(M) for i in range(n))])
    F = np.array([T.Triangle(i + 1).Get() for i in range(m)]) - 1
    if rev:
        F = F[:, ::-1].copy()
    # orientation : la normale géométrique doit suivre la normale exacte
    g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    s = (g * N[F].mean(1)).sum(1)
    if s.sum() < 0:
        N = -N
    if not raff:
        return P, N, F
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    L = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1)
    if L.max() <= lmax * 1.3:
        return P, N, F
    A = BRepAdaptor_Surface(f)
    ty = A.GetType()
    UV = np.array([[q.X(), q.Y()] for q in (T.UVNode(i + 1) for i in range(n))])
    if ty == GeomAbs_Plane:
        sc = np.array([1.0, 1.0])
    elif ty == GeomAbs_Cylinder:
        # autant de facettes en rond que le maillage de départ
        sc = np.array([max(A.Cylinder().Radius(), lmax / face_mesh.ang), 1.0])
    elif ty == GeomAbs_Cone:
        r = np.abs(A.Cone().RefRadius() + UV[:, 1].mean() * math.sin(A.Cone().SemiAngle()))
        sc = np.array([max(r, lmax / face_mesh.ang), 1.0])
    else:
        return P, N, F
    Q = UV * sc
    U, cnt = np.unique(E, axis=0, return_counts=True)
    B = U[cnt == 1]
    LB = np.linalg.norm(P[B[:, 0]] - P[B[:, 1]], axis=1)
    pts, segs = couper_bord(Q, B, LB, lmax)
    if pts:
        ab = np.array([(a, b) for a, b, _ in pts])
        t = np.array([p[2] for p in pts])[:, None]
        Q2 = np.vstack([Q, Q[ab[:, 0]] * (1 - t) + Q[ab[:, 1]] * t])
        P2 = np.vstack([P, P[ab[:, 0]] * (1 - t) + P[ab[:, 1]] * t])
        N2 = np.vstack([N, N[ab[:, 0]] * (1 - t) + N[ab[:, 1]] * t])
    else:
        Q2, P2, N2 = Q, P, N
    # trous : un point au milieu de chaque triangle est « plein » ; Triangle remplit tout l'intérieur du contour, on retire ensuite ce qui est dehors
    d = dict(vertices=Q2, segments=np.array(segs))
    try:
        R = tr.triangulate(d, f"pq28a{0.55 * lmax * lmax:.3f}YYQ")
    except Exception:
        return P, N, F
    q, tri_ = R["vertices"], R["triangles"]
    if len(q) < len(Q2) or not np.allclose(q[: len(Q2)], Q2):
        return P, N, F
    # appartenance : centre de chaque nouveau triangle dans un des anciens triangles
    c = q[tri_].mean(1)
    a0, e1, e2 = Q[F[:, 0]], Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]]
    det = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    ok = np.abs(det) > 1e-12
    a0, e1, e2, det, Fo = a0[ok], e1[ok], e2[ok], det[ok], F[ok]

    def localise(pt):
        best = np.full(len(pt), -1)
        bary = np.zeros((len(pt), 3))
        val = np.full(len(pt), -1e9)
        for i0 in range(0, len(pt), 4000):
            pp = pt[i0 : i0 + 4000]
            w = pp[:, None, :] - a0[None]
            u = (w[..., 0] * e2[None, :, 1] - w[..., 1] * e2[None, :, 0]) / det
            v = (e1[None, :, 0] * w[..., 1] - e1[None, :, 1] * w[..., 0]) / det
            mn = np.minimum(np.minimum(u, v), 1 - u - v)
            k = mn.argmax(1)
            r = np.arange(len(pp))
            best[i0 : i0 + 4000] = k
            val[i0 : i0 + 4000] = mn[r, k]
            bary[i0 : i0 + 4000] = np.stack([1 - u[r, k] - v[r, k], u[r, k], v[r, k]], 1)
        return best, bary, val

    _, _, val = localise(c)
    tri_ = tri_[val > -1e-6]
    if len(q) > len(Q2):
        k, b, _ = localise(q[len(Q2) :])
        Pn = (P[Fo[k]] * b[..., None]).sum(1)
        Nn = (N[Fo[k]] * b[..., None]).sum(1)
        if ty != GeomAbs_Plane:  # points intérieurs posés sur la vraie surface
            for i, (u, v) in enumerate(q[len(Q2) :] / sc):
                p_ = A.Value(float(u), float(v))
                pe = np.array([p_.X(), p_.Y(), p_.Z()])
                if np.linalg.norm(pe - Pn[i]) < 0.6:
                    Pn[i] = pe
        P2 = np.vstack([P2, Pn])
        N2 = np.vstack([N2, Nn])
    N2 = N2 / np.maximum(np.linalg.norm(N2, axis=1, keepdims=True), 1e-12)
    # aire conservée ? sinon on garde l'ancien maillage
    ar = lambda P_, F_: 0.5 * np.linalg.norm(np.cross(P_[F_[:, 1]] - P_[F_[:, 0]], P_[F_[:, 2]] - P_[F_[:, 0]]), axis=1).sum()
    if abs(ar(P2, tri_) - ar(P, F)) > 0.01 * ar(P, F) + 1e-3:
        face_mesh.rates += 1
        return P, N, F
    g = np.cross(P2[tri_[:, 1]] - P2[tri_[:, 0]], P2[tri_[:, 2]] - P2[tri_[:, 0]])
    fl = (g * N2[tri_].mean(1)).sum(1) < 0
    tri_ = tri_.copy()
    tri_[fl] = tri_[fl][:, ::-1]
    u_ = np.unique(tri_)
    mp = np.full(len(P2), -1)
    mp[u_] = np.arange(len(u_))
    return P2[u_], N2[u_], mp[tri_]


face_mesh.rates = 0
face_mesh.ang = 0.14


def ecrire_3d(assy, k):
    t0 = time.time()
    VV, NN, FF, PP, noms, faces = [], [], [], [], [], []
    nv = nf = 0
    for shape, name, loc, col in assy:
        court = name.split("/")[-1]
        if any(e in court for e in EXCL + CACHES):
            continue
        s = shape.moved(loc)
        petit = court.startswith(PETIT)
        # grandes pièces rondes : corde plus fine, pour une silhouette lisse de près
        lin, ang = (0.08, 0.30) if petit else (0.04, 0.14)
        if court.startswith(("Couronne", "Ferrure_Secteur", "Roue_")):
            lin, ang = 0.05, 0.2
        if court.startswith(("Tige_", "Vis_Sans_Fin")):
            lin, ang = 0.05, 0.22
        if court.startswith("Patin"):
            lin, ang = 0.10, 0.25
        face_mesh.ang = ang
        BRepMesh_IncrementalMesh(s.wrapped, lin, False, ang, True)
        pid = len(noms)
        noms.append(court)
        for f in s.Faces():
            r = face_mesh(f.wrapped, LMAX, not petit)
            if r is None:
                continue
            P, N, F = r
            VV.append(P)
            NN.append(N)
            FF.append(F + nv)
            PP.append(np.full(len(F), pid))
            faces.append(np.full(len(P), nf))
            nv += len(P)
            nf += 1
    V, N, F, Pt = np.vstack(VV), np.vstack(NN), np.vstack(FF), np.concatenate(PP)
    np.savez(
        chemins.maillages(k + "_3d.npz"),
        V=V.astype(np.float32),
        N=N.astype(np.float32),
        F=F.astype(np.int32),
        part=Pt.astype(np.int32),
        face=np.concatenate(faces).astype(np.int32),
        noms=np.array(noms),
    )
    A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    print(
        k,
        len(noms),
        "pièces",
        nf,
        "faces",
        len(V),
        "sommets",
        len(F),
        "triangles, aire",
        round(A.sum() / 1e6, 3),
        "m², boîte",
        V.min(0).round(1),
        V.max(0).round(1),
        "faces non raffinées :",
        face_mesh.rates,
        f"{time.time() - t0:.0f} s",
    )


if __name__ == "__main__":
    quoi, k = sys.argv[1], sys.argv[2]
    assemblage = lunaire() if k == "lun" else terrestre()
    if quoi == "images":
        ecrire_obj(assemblage, chemins.NOMS[k], 0.15 if k == "lun" else 0.1)
    else:
        ecrire_3d(assemblage, k)
