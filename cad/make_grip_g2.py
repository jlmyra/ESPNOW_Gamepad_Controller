"""
G2 grips - filled tab notch, underside fairing, matched joint.

Replaces A16_grip_40deg_L/R.  The tub is unchanged: same tab, same screw.

1. Joint fit.  The A16 root was ~0.8 mm inside the tub's outer edge at the
   joint and, being an n=8 superellipse, rounded its bottom corner ~4 mm more
   than the tub's 0.8 mm fillet, so the tub corner stood proud of the grip.
   G2 puts the root's outer edge on the tub's measured edge with a near-square
   (n=24) section, blending into the unchanged A16 loft by s = 6.  The A16
   loft's own ~1 mm waist 2-6 mm out is left as it was; holding the root
   section longer to remove it made the loft bulge on the inner side.

2. Notch fill.  A16 cut the tab pocket clean through the bottom of the grip
   (z -60), leaving a notch that is ~11 mm deep where the grip drops away.
   G2 cuts the pocket only from z -FIT, so the grip keeps its material under
   the tab; a 6.6 mm bore leaves the tab screw reachable from below.

3. Fairing.  A skirt on the underside runs from the grip back past the joint
   and onto the tub floor, ending at plan y FAIR_END (22 mm from the grip face,
   as marked on the print).  Its centreline underside is a cubic Hermite:
   flat at the tip, meeting the grip's own underside tangentially at
   FAIR_MEET.  It stops FAIR_TIP thick rather than feathering to nothing, and
   rides FAIR_GAP below the tub floor so the grip still slides on.

   Print standing on the root as before: the skirt tip now touches the bed and
   the root face sits FAIR_LEN up on supports.

Usage:  python3 make_grip_g2.py <out_dir> [drop_deg]     (default: make_a16's DROP, 40)
  Original tub (A19), 30 deg, no skirt:  G2_FAIR_END=87 G2_FACE_DEPTH=none python3 make_grip_g2.py out 30
  Narrow tub (A24), 30 deg:  G2_CONSTS=<a24 out>/consts_A24.json python3 make_grip_g2.py out 30
"""
import json
import math
import os
import sys

import numpy as np
import cadquery as cq

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
DROP_ARG = float(sys.argv[2]) if len(sys.argv) > 2 else None   # grip drop angle, deg (A16: 40)
os.makedirs(OUT, exist_ok=True)

if os.environ.get("G2_CONSTS"):                 # fast path for development
    _c = json.load(open(os.environ["G2_CONSTS"]))
    T, J, tabs, roots = _c["T"], _c["J"], _c["tabs"], _c["roots"]
    TAB_W, TAB_H, TAB_L, FIT = _c["TAB_W"], _c["TAB_H"], _c["TAB_L"], _c["FIT"]
    SCREW_FROM_JOINT = _c["SCREW_FROM_JOINT"]
    GRIP_TILT, GRIP_REACH, DROP = _c["GRIP_TILT"], _c["GRIP_REACH"], _c["DROP"]
    _TUB_OUT_X, _NO_SKIRT = _c.get("TUB_OUT_X"), _c.get("NO_SKIRT", False)   # written by narrow_tub/make_a24.py
else:
    sys.argv = [sys.argv[0], OUT]
    os.environ["A6_NO_EXPORT"] = "1"
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "original_tub"))
    import make_a16 as a
    T, J, tabs, roots = a.T, a.J, a.tabs, a.roots
    TAB_W, TAB_H, TAB_L, FIT = a.TAB_W, a.TAB_H, a.TAB_L, a.FIT
    SCREW_FROM_JOINT = a.SCREW_FROM_JOINT
    GRIP_TILT, GRIP_REACH, DROP = a.GRIP_TILT, a.GRIP_REACH, a.DROP

CX = 70.0
GRIP_REV = "G2"
if DROP_ARG is not None:
    DROP = DROP_ARG
_fd = os.environ.get("G2_FACE_DEPTH")
_fm = os.environ.get("G2_MEET")

# --- joint ---------------------------------------------------------------
TUB_OUT_X = 3.53     # tub outer edge at the joint (measured on the A19 tub solid)
ROOT_N = 24          # near-square root, to meet the tub's 0.8 mm edge fillet
COLLAR_N = 12
COLLAR = 0           # mm to hold the root section; a held collar made the loft bulge, so off

# --- fairing -------------------------------------------------------------
FAIR_END = 81.7      # plan y of the tip, on the tub floor (22 mm from the grip face)
FAIR_MEET = 118.0    # plan y where it lands on the grip's own underside
FACE_Y = 103.25      # plan y of the grip face at the end of the tab pocket
FACE_DEPTH = 11.0    # fairing depth below the floor at FACE_Y - the ~11 mm measured
                     # on the controller (A16 is ~5.5 there).  None = just restore
                     # the A16 surface over the notch.
FAIR_TIP = 0.8       # thickness at the tip
FAIR_GAP = 0.10      # clearance under the tub floor
FAIR_N = 3.0         # cross-section squareness (the grip's underside is ~3)
FAIR_LEN = J - FAIR_END
INSET = 0.3          # where it is not pushed, the station sits this far inside the grip
PUSH_H = 7.0        # height over which the push fades out up the sides
if _fd is not None:
    FACE_DEPTH = None if _fd.lower() == "none" else float(_fd)
if _fm is not None:
    FAIR_MEET = float(_fm)
if os.environ.get("G2_CONSTS") and _TUB_OUT_X is not None:   # the tub's own constants file
    TUB_OUT_X = _TUB_OUT_X
if os.environ.get("G2_CONSTS") and _NO_SKIRT:
    FAIR_END = J
    FACE_DEPTH = None     # no skirt: just restore the A16 surface over the notch
if os.environ.get("G2_TUB_OUT_X"):          # a different tub (e.g. the FIT1 shell)
    TUB_OUT_X = float(os.environ["G2_TUB_OUT_X"])
if os.environ.get("G2_FAIR_END"):           # = J: no skirt onto the tub; root
    FAIR_END = float(os.environ["G2_FAIR_END"])   # face stays flat, prints unsupported
ACCESS_D = 6.6       # screwdriver / head access to the tab screw


def cyl(x, py, d, z0, z1):
    return cq.Workplane("XY").center(x, -py).circle(d / 2).extrude(z1 - z0).translate((0, 0, z0))


def bx(x0, x1, py0, py1, z0, z1):
    return (cq.Workplane("XY").center((x0 + x1) / 2, -(py0 + py1) / 2)
            .rect(x1 - x0, py1 - py0).extrude(z1 - z0).translate((0, 0, z0)))


def superellipse(a, b, n, m=72):
    t = np.linspace(0, 2 * np.pi, m, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    return np.stack([a * np.sign(c) * np.abs(c) ** (2 / n), b * np.sign(s) * np.abs(s) ** (2 / n)], 1)


def section(origin, xdir, ydir, a, b, n):
    pts = [cq.Vector(*(origin + p[0] * xdir + p[1] * ydir)) for p in superellipse(a, b, n)]
    return cq.Wire.assembleEdges([cq.Edge.makeSpline(pts, periodic=True)])


def grip_loft(xc, root_w):
    """The A16 loft (left grip), with the root moved onto the tub edge."""
    side, th, sp = -1, math.radians(DROP), math.radians(GRIP_TILT)
    d = np.array([side * math.sin(sp) * math.cos(th), -math.cos(sp) * math.cos(th), -math.sin(th)])
    root_c = np.array([xc, -J, T / 2])
    hx, hz = root_w / 2, T / 2
    X, Z = np.array([1.0, 0, 0]), np.array([0, 0, 1.0])
    x_in = xc + hx                                   # inner edge stays where it was
    hx0 = (x_in - TUB_OUT_X) / 2
    off = np.array([(x_in + TUB_OUT_X) / 2 - xc, 0, 0])
    secs = [section(root_c + off, X, Z, hx0, hz, ROOT_N)]     # root on the tub's edge
    STRAIGHT = 6.0
    prof = ([(COLLAR, hx0, hz, COLLAR_N, off)] if COLLAR else []) + [
            (STRAIGHT, hx, hz - 0.2, 7.0, None), (12, 19.6, 13.4, 4.0, None), (22, 19.0, 13.4, 3.0, None),
            (34, 17.8, 13.0, 2.6, None),
            (GRIP_REACH - 12, 16.0, 12.0, 2.3, None), (GRIP_REACH - 5, 14.0, 10.5, 2.1, None),
            (GRIP_REACH - 1.2, 9.0, 7.0, 2.0, None), (GRIP_REACH + 0.3, 3.0, 2.5, 2.0, None)]
    out = np.array([0, -1.0, 0])

    def dir_at(s):
        t = min(1.0, max(0.0, (s - STRAIGHT) / 18.0))
        v = (1 - t) * out + t * d
        return v / np.linalg.norm(v)

    pos, sc, k = root_c.copy(), 0.0, 0
    while k < len(prof):
        step = min(0.25, prof[k][0] - sc)
        pos = pos + dir_at(sc + step / 2) * step
        sc += step
        if abs(sc - prof[k][0]) < 1e-9:
            _, a_, b_, n_, o_ = prof[k]
            if o_ is not None:                       # collar: plain extrusion of the root
                secs.append(section(pos + o_, X, Z, a_, b_, n_))
            else:
                dd = dir_at(sc)
                xd = np.cross(dd, [0, 0, 1.0]); xd /= np.linalg.norm(xd)
                if xd[0] < 0: xd = -xd
                yd = np.cross(xd, dd); yd /= np.linalg.norm(yd)
                if yd[2] < 0: yd = -yd
                secs.append(section(pos, xd, yd, a_, b_, n_))
            k += 1
    return cq.Workplane("XY").add(cq.Solid.makeLoft(secs, ruled=False))


def mesh_of(wp, path):
    import trimesh
    cq.exporters.export(wp, path, tolerance=0.03, angularTolerance=0.08)
    return trimesh.load(path)


def underside(m, x, py):
    """lowest z of mesh m on the vertical line (x, plan y)."""
    loc, _, _ = m.ray.intersects_location(np.array([[x, -py, -80.0]]), np.array([[0, 0, 1.0]]))
    return float(loc[:, 2].min()) if len(loc) else None


def extents(m, py, z):
    """x range of mesh m on the horizontal line (plan y, z)."""
    loc, _, _ = m.ray.intersects_location(np.array([[-80.0, -py, z]]), np.array([[1.0, 0, 0]]))
    return (float(loc[:, 0].min()), float(loc[:, 0].max())) if len(loc) >= 2 else None


import shapely.geometry as sg


def ray_points(P, n=120, inset=0.0):
    """n points on polygon P's outline on equal-angle rays from its centroid,
    so two outlines sampled this way correspond point for point."""
    c = np.array(P.centroid.coords[0])
    r = 2 * max(P.bounds[2] - P.bounds[0], P.bounds[3] - P.bounds[1])
    out = []
    for th in np.linspace(0, 2 * np.pi, n, endpoint=False):
        hit = sg.LineString([c, c + r * np.array([math.cos(th), math.sin(th)])]).intersection(P.exterior)
        q = np.array(max((g.coords[0] for g in getattr(hit, "geoms", [hit])),
                         key=lambda v: np.hypot(v[0] - c[0], v[1] - c[1])))
        out.append(q - inset * (q - c) / np.linalg.norm(q - c))
    return np.array(out), c


def mesh_poly(m, py):
    sec = m.section(plane_origin=[0, -py, 0], plane_normal=[0, 1, 0])
    return max((sg.Polygon(e[:, [0, 2]]) for e in sec.discrete if len(e) > 3), key=lambda p: p.area)


def make_grip_g2():
    xc, root_w = tabs[0]
    g = grip_loft(xc, root_w)
    m = mesh_of(g, os.path.join(OUT, "_g2_loft_tmp.stl"))
    x_in = xc + root_w / 2
    root_poly = sg.Polygon(superellipse((x_in - TUB_OUT_X) / 2, T / 2, ROOT_N, 288)
                           + np.array([(x_in + TUB_OUT_X) / 2, T / 2]))

    # centreline the fairing must land on, tangentially
    z1 = underside(m, xc, FAIR_MEET)
    s1 = (underside(m, xc, FAIR_MEET + 0.5) - underside(m, xc, FAIR_MEET - 0.5)) / 1.0
    SKIRT = FAIR_END < J - 0.01
    z0, s0, L = (-(FAIR_GAP + FAIR_TIP) if SKIRT else 0.0), 0.0, FAIR_MEET - FAIR_END

    from scipy.interpolate import CubicHermiteSpline
    if FACE_DEPTH is None:
        ys, zs, ss = [FAIR_END, FAIR_MEET], [z0, z1], [s0, s1]
    else:
        zm = -FACE_DEPTH
        sm = 0.5 * ((zm - z0) / (FACE_Y - FAIR_END) + (z1 - zm) / (FAIR_MEET - FACE_Y))
        ys, zs, ss = [FAIR_END, FACE_Y, FAIR_MEET], [z0, zm, z1], [s0, sm, s1]
    zf = CubicHermiteSpline(ys, zs, ss)

    # Fairing stations: the grip's own cross-section at each plan y (the root
    # outline back on the tub), with its underside pushed down to the target
    # curve.  Points move straight down, fully at the bottom and fading to
    # nothing PUSH_H above it, so the grip keeps its own (asymmetric) shape.
    def grip_poly(py):
        return mesh_poly(m, py)
    def station(py, push):
        P = root_poly if py <= J + 0.05 else grip_poly(py)
        c = np.array(P.centroid.coords[0]); zmin = P.bounds[1]
        r = max(P.bounds[2] - P.bounds[0], P.bounds[3] - P.bounds[1])
        pts = []
        for th in np.linspace(0, 2 * np.pi, 120, endpoint=False):
            ray = sg.LineString([c, c + 2 * r * np.array([math.cos(th), math.sin(th)])])
            hit = ray.intersection(P.exterior)
            q = np.array(hit.coords[0] if hit.geom_type == "Point"
                         else max((g.coords[0] for g in getattr(hit, "geoms", [hit])),
                                  key=lambda v: np.hypot(v[0] - c[0], v[1] - c[1])))
            w = min(1.0, max(0.0, (zmin + PUSH_H - q[1]) / PUSH_H))
            q = q - INSET * (1 - w) * (q - c) / np.linalg.norm(q - c)   # sides tucked inside the grip
            pts.append(cq.Vector(q[0], -py, q[1] - push * w))
        return cq.Wire.assembleEdges([cq.Edge.makeSpline(pts, periodic=True)])
    def push_at(py):
        P = root_poly if py <= J + 0.05 else grip_poly(py)
        return P.bounds[1] - float(zf(py))
    stations = ((list(np.linspace(FAIR_END, J, 5)) if SKIRT else [J + 0.3])
                + list(np.arange(J + 1.5, FAIR_MEET - 0.01, 1.5)))
    secs = [station(py, max(0.0, push_at(py))) for py in stations]
    secs.append(station(FAIR_MEET, -0.3))             # end buried just inside the grip
    fair = cq.Workplane("XY").add(cq.Solid.makeLoft(secs, ruled=False))
    # under the tub: stay below the floor; past the joint: overlap into the grip
    keep = bx(-50, 200, FAIR_END - 1, J, -60, -FAIR_GAP).union(bx(-50, 200, J, FAIR_MEET + 5, -60, 60))
    fair = fair.intersect(keep)

    g = g.union(fair)
    # tab pocket - now with a floor
    g = g.cut(bx(xc - TAB_W / 2 - FIT, xc + TAB_W / 2 + FIT, J - 0.01, J + TAB_L + FIT, -FIT, TAB_H + FIT))
    sy = J + SCREW_FROM_JOINT
    g = g.cut(cyl(xc, sy, 2.6, TAB_H, TAB_H + 9))            # pilot, as A16
    g = g.cut(cyl(xc, sy, ACCESS_D, -40, -FIT + 0.01))        # screw access through the floor
    os.remove(os.path.join(OUT, "_g2_loft_tmp.stl"))
    return g, dict(z_meet=z1, slope_meet=s1, zf=zf)


grip_L, info = make_grip_g2()
grip_R = grip_L.mirror("YZ", basePointVector=(CX, 0, 0))

def export_stl(shape, path):
    """as make_a16: retry tolerances until the mesh is closed."""
    import trimesh
    for tol, ang in [(0.03, 0.08), (0.05, 0.1), (0.04, 0.09), (0.025, 0.07), (0.06, 0.1)]:
        cq.exporters.export(cq.Workplane("XY").add(shape.val().copy()), path, tolerance=tol, angularTolerance=ang)
        mm = trimesh.load(path)
        if mm.is_watertight and mm.is_winding_consistent:
            return
        mm.update_faces(mm.nondegenerate_faces()); mm.remove_unreferenced_vertices(); mm.merge_vertices()
        if mm.is_watertight and mm.is_winding_consistent:
            mm.export(path); return
    print("WARNING: open STL", path)


if __name__ == "__main__":
    print(f"fairing lands at plan y {FAIR_MEET}: z {info['z_meet']:.2f}, slope {info['slope_meet']:.3f}")
    for nm, g in ((f"{GRIP_REV}_grip_{DROP:.0f}deg_L", grip_L), (f"{GRIP_REV}_grip_{DROP:.0f}deg_R", grip_R)):
        export_stl(g, os.path.join(OUT, nm + ".stl"))
        cq.exporters.export(g, os.path.join(OUT, nm + ".step"))
        print("wrote", nm)
