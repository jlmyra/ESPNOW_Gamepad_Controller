#!/usr/bin/env python3
"""J10 - wiring and assembly platform for the A24 controller (narrow tub).

J10: as J9 with A24's braced right joint post, so wires take the same path.
J9: as J8 without the fixed buzzer lip.
J8: as J7 with the A22 hook bar (the J7 hooks delaminated).
J7: as J6, built from the tub script.  The shelf post and hooks, the buzzer's lip and
its clip post come through from the tub.  The shelf and clip screws keep their
pilot holes instead of becoming pins: the shelf has to slide under its hooks,
and the real shelf and buzzer clip are used on the jig.

J6: as J5, built from make_a20.  The GY-521 pins move to its floor pedestals
in the left wing (full height now - nothing rides on it).  The ADS1115 has no
holes on the floor, so the jig keeps a stub of the tub's right wall with its
two pads, the M2 pilot and the corner post, and the ADS screws on as in the tub.

J1 - wiring and assembly platform for the A16 controller.

Every mounting feature comes out of make_a16.py's own geometry rather than
being redrawn, so a harness built on this jig fits the tub by construction:
the finished tub solid is clipped to its own cavity footprint, which keeps the
floor and all internal features at their true x, y and z while the outer walls,
shoulders and handle mounts fall away.

Changes from the tub:
  - no outer walls, so every joint is reachable from any angle
  - the four boards' pilot holes become locating pins
  - a thicker base plate, since a wall-less floor has nothing stiffening it
  - a slotted screen holder on a rear extension, clear of the charger below
  - a pillar under the charger's overhang, which nothing supports in the tub

Internal walls are deliberately KEPT. The battery bay wall and the pedestal
legs are what force the real routing; without them the natural path across an
open board is shorter than the path the wire has to take in the tub.
"""
import os
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
os.makedirs(OUT, exist_ok=True)

import cadquery as cq
# make_a16 takes its output directory from argv[1] as it is imported.
sys.argv = [sys.argv[0], OUT]
import make_a24 as a

W, T, PL, B, CX = a.W, a.T, a.PL, a.B, a.CX
cyl, bx = a.cyl, a.bx

BASE_Z0 = -4.0          # base plate underside; the floor top stays at z = W
PIN_H = 4.0             # pin standing proud of the board seat
# A18: the GY-521 carries the ADS 2.5 mm above it on a header, so a 4 mm pin
# there would top out at 10.0 against an ADS underside at 10.1 - and the ADS
# has no holes at the GY's hole positions for a pin to pass through, so it
# would rest on the tips instead of its pad.  These two get a short pin: 1.2 mm
# proud of the GY board's top face, 1.3 mm clear of the ADS.
PIN_H_SHORT = 2.8
PIN_H_BY_XY = {}        # (round(x,2), round(y,2)) -> height, filled below
PIN_D = {3.2: 2.9, 2.2: 2.0}   # pin diameter per nominal hole, where it fits
COLLAR = 0.45           # chamfered collar at the pin root
REAR_Y0 = -28.0         # rear extension, behind where the back wall was


def cone(x, py, d_lo, d_hi, z0, h):
    return cq.Solid.makeCone(d_lo / 2, d_hi / 2, h,
                             cq.Vector(x, -py, z0), cq.Vector(0, 0, 1))


# Board seats, straight out of make_a16: (x, plan y, seat z, pin diameter)
MOUNTS = []
for sx, sy in a.STICKS:                                   # HW-504, 3.2 mm holes
    for hx, hy in a.HW_HOLES:
        MOUNTS.append((sx + hx, sy + hy, B - 1.6, PIN_D[3.2]))
# The MiniKit's holes gauge at 3.2 but measured tight on a 2.9 pin, so its own
# holes are smaller than the breakouts'. 2.6 fits a 3.0 or a 3.2 hole, and the
# few tenths of play that buys does not matter in a wiring fixture.
mx0, my0, mw, ml = a.MK
for hx in (mx0 + a.MK_HOLE_IN, mx0 + mw - a.MK_HOLE_IN):
    MOUNTS.append((hx, my0 + ml - a.MK_HOLE_IN, a.MK_BOARD_Z, 2.6))
chg_hy = (W + 0.3) + (a.CHG_BOARD[1] - 24.13) / 2         # charger, 2.2 mm holes
for hx in (a.CHG_X - 13.97 / 2, a.CHG_X + 13.97 / 2):
    MOUNTS.append((hx, chg_hy, a.CHG_PCB_Z, PIN_D[2.2]))
# A18: the ADS no longer stands on posts - it rides a 4-pin header on the
# GY-521 below it, so the jig locates the GY-521 and the ADS follows.  Pinning
# the old ADS holes would also foul the GY-521 board, which reaches x 110.5.
for dy in (-a.GY_HOLE_DX / 2, a.GY_HOLE_DX / 2):          # J6: GY-521 on the left-wing floor
    MOUNTS.append((a.GY_HOLE_X, a.GY_CY + dy, a.GY_SEAT_Z, PIN_D[2.2]))

def bbox(wp, name):
    sols = wp.solids().vals()
    bs = [s.BoundingBox() for s in sols]
    print(f"  {name}: {len(sols)} solids  "
          f"x {min(b.xmin for b in bs):7.1f}..{max(b.xmax for b in bs):6.1f}  "
          f"y {min(b.ymin for b in bs):7.1f}..{max(b.ymax for b in bs):6.1f}  "
          f"z {min(b.zmin for b in bs):6.1f}..{max(b.zmax for b in bs):5.1f}")


print("source geometry:")
bbox(a.outer, "outer")
bbox(a.inner, "inner")
bbox(a.tub, "tub  ")

pieces = []     # structural bodies
pins = []       # pins and their collars, fused in one go at the end

# ---------------------------------------------------------------------------
# 1. The tub, clipped to its cavity footprint
# ---------------------------------------------------------------------------
# Shape-level fuse: Workplane.union here only stacks solids, so anything built
# with it and then intersected silently uses one of the two.
cav = a.inner.val().fuse(a.inner.translate((0, 0, -(W - BASE_Z0))).val())
clipped = a.tub.intersect(cq.Workplane("XY").add(cav))
sol = clipped.solids().vals()

# Anything reaching the floor is a real feature of the platform. Anything that
# did not was hanging off a wall - bezel screw columns, toggle bosses, trigger
# towers - and is a floating fragment now, so it goes.
keep = [s for s in sol if s.BoundingBox().zmin < W + 0.3]
print(f"clipped tub: {len(sol)} solids, {len(keep)} reach the floor")
for s in keep:
    b = s.BoundingBox()
    print(f"    keep: x {b.xmin:7.1f}..{b.xmax:6.1f}  z {b.zmin:6.1f}..{b.zmax:5.1f}"
          f"  vol {s.Volume()/1000:7.2f} cm3")
pieces += keep

# J6: stub of the right wall carrying the ADS pads and the corner post.  Band
# from 3 mm outside the inner wall face to 7 mm inside it, plan y 52-90, up to
# the top of the board.
import numpy as np
_q = [a.ADS_A + a.ADS_D * -6 + a.ADS_N * -3.5, a.ADS_A + a.ADS_D * (a.ADS_LEN + 6) + a.ADS_N * -3.5,
      a.ADS_A + a.ADS_D * (a.ADS_LEN + 6) + a.ADS_N * 7.0, a.ADS_A + a.ADS_D * -6 + a.ADS_N * 7.0]
_band = cq.Workplane("XY").polyline([(p[0], -p[1]) for p in _q]).close().extrude(W + 17.27 + 1.0)
_stub = a.tub.intersect(_band).solids().vals()
_stub = max(_stub, key=lambda s: s.Volume())
print(f"ADS wall stub: vol {_stub.Volume()/1000:.2f} cm3")
pieces.append(_stub)

# ---------------------------------------------------------------------------
# 2. Base plate and rear extension
# ---------------------------------------------------------------------------
# Make the footprint - cavity plus rear extension - as one tall prism and slice
# it to thickness afterwards. Fusing two slabs that already share both their top
# and bottom planes across a wide overlap is the coplanar-face case the OCC
# boolean fails on: it returns a 0.7 cm3 fragment instead of the union.
cav_tall = a.inner.translate((0, 0, BASE_Z0 - W)).val()   # inner is z 2..33
rear_tall = bx(26.0, 114.0, REAR_Y0, 12.0, -70.0, 40.0).val()
base = cav_tall.fuse(rear_tall).intersect(
    bx(-200, 400, -200, 400, BASE_Z0, W).val())
print(f"base: vol {base.Volume()/1000:.1f} cm3  (cavity ~54 + rear ~21)")
pieces.append(base)

# The charger is carried by its two posts at plan y 4.8 and a ledge on the
# battery bay's far wall at plan y 11.8-13.0, which leaves its last 18.5 mm
# overhanging the bay. That is true of the tub as well, but there the space is
# filled by the battery and nothing presses on the board. Here you solder on it,
# so give the free end a pillar. Jig only - in the tub this is the battery.
CHG_PROP_Y = 28.0
pieces.append(cyl(a.CHG_X, CHG_PROP_Y, 7.0, W - 0.5, a.CHG_PCB_Z).val())
print(f"charger prop: x {a.CHG_X}, plan y {CHG_PROP_Y}, top z {a.CHG_PCB_Z}")

# ---------------------------------------------------------------------------
# 3. Locating pins in place of the pilot holes
# ---------------------------------------------------------------------------
for (px, py, seat_z, d) in MOUNTS:
    top = seat_z + PIN_H_BY_XY.get((round(px, 2), round(py, 2)), PIN_H)
    # Fill the pilot below the seat too, so the pin is not printed over a void.
    pins.append(cyl(px, py, d, seat_z - 7.0, top - 0.7).val())
    # Lead-in at the tip, so a board drops on without hunting for the pin.
    pins.append(cone(px, py, d, d - 1.0, top - 0.7, 0.7))
    # Collar at the root. A bare printed pin meets the seat at a layer line and
    # that is where it snaps. Costs about 0.25 mm of seat height.
    pins.append(cone(px, py, d + 2 * COLLAR, d, seat_z, COLLAR))
print(f"pins placed: {len(MOUNTS)}")

# ---------------------------------------------------------------------------
# 4. Screen holder on the rear extension: the board stands on edge
# ---------------------------------------------------------------------------
SLOT_W, SLOT_L, SLOT_D, HOLD_H = 3.0, 74.0, 9.0, 13.0
hx0, hx1 = CX - SLOT_L / 2 - 4.0, CX + SLOT_L / 2 + 4.0
hy0, hy1 = REAR_Y0 + 2.0, REAR_Y0 + 12.0
pieces.append(bx(hx0, hx1, hy0, hy1, BASE_Z0 + 1.0, W + HOLD_H).val())

# ---------------------------------------------------------------------------
# 5. Fuse once, then cut
# ---------------------------------------------------------------------------
merged = pieces[0]
for i, p in enumerate(pieces[1:], 1):
    before = merged.Volume()
    merged = merged.fuse(p)
    got, want = merged.Volume() / 1000, (before + p.Volume()) / 1000
    flag = "" if got > before / 1000 + 0.05 else "   <-- ADDED NOTHING"
    print(f"  structural fuse {i}: {before/1000:7.2f} + {p.Volume()/1000:6.2f} "
          f"-> {got:7.2f} cm3 (max {want:.2f}){flag}")
merged = merged.fuse(*pins)
print(f"  with pins: {merged.Volume()/1000:.2f} cm3")
cleaned = merged.clean()
print(f"  after clean: {cleaned.Volume()/1000:.2f} cm3")
if cleaned.Volume() > merged.Volume() * 0.98:
    merged = cleaned
else:
    print("  clean() lost volume, keeping the uncleaned solid")

jig = cq.Workplane("XY").add(merged)
fs = jig.solids().vals()
print(f"fused: solids {len(fs)}")
for s in fs:
    b = s.BoundingBox()
    print(f"    x {b.xmin:7.1f}..{b.xmax:6.1f}  y {b.ymin:7.1f}..{b.ymax:6.1f}"
          f"  z {b.zmin:6.1f}..{b.zmax:5.1f}  vol {s.Volume()/1000:7.2f} cm3")

slot_c = (hy0 + hy1) / 2
jig = jig.cut(bx(CX - SLOT_L / 2, CX + SLOT_L / 2,
                 slot_c - SLOT_W / 2, slot_c + SLOT_W / 2,
                 W + HOLD_H - SLOT_D, W + HOLD_H + 1))
jig = jig.cut(bx(CX - SLOT_L / 2, CX + SLOT_L / 2,            # stepped mouth
                 slot_c - (SLOT_W + 3.0) / 2, slot_c + (SLOT_W + 3.0) / 2,
                 W + HOLD_H - 2.0, W + HOLD_H + 1))

# ---------------------------------------------------------------------------
# 6. Check and export
# ---------------------------------------------------------------------------
solids = jig.solids().vals()
total = sum(s.Volume() for s in solids) / 1000.0
bbs = [s.BoundingBox() for s in solids]
print(f"J10: solids {len(solids)}, total vol {total:.1f} cm3")
print(f"    x {min(b.xmin for b in bbs):.1f}..{max(b.xmax for b in bbs):.1f}  "
      f"y {min(b.ymin for b in bbs):.1f}..{max(b.ymax for b in bbs):.1f}  "
      f"z {min(b.zmin for b in bbs):.1f}..{max(b.zmax for b in bbs):.1f}")

# Every pin must stand where make_a16 put its pilot.
print("pin check (seat z, pin top z):")
for (px, py, seat_z, d) in MOUNTS:
    ph = PIN_H_BY_XY.get((round(px, 2), round(py, 2)), PIN_H)
    inside = merged.isInside(cq.Vector(px, -py, seat_z + ph - 1.0))
    print(f"    x {px:6.2f} y {py:5.2f} seat {seat_z:5.2f} top {seat_z+ph:5.2f} pin d {d:.1f}"
          f" -> material at pin top: {inside}")


def export_stl(shape, path):
    """make_a16's exporter sits inside its __main__ guard, so repeat it here."""
    import trimesh
    for tol, ang in [(0.05, 0.1), (0.03, 0.08), (0.04, 0.09), (0.025, 0.07)]:
        cq.exporters.export(cq.Workplane("XY").add(shape.val().copy()), path,
                            tolerance=tol, angularTolerance=ang)
        m = trimesh.load(path)
        if m.is_watertight and m.is_winding_consistent:
            return True
        m.update_faces(m.nondegenerate_faces())
        m.remove_unreferenced_vertices()
        m.merge_vertices()
        if m.is_watertight and m.is_winding_consistent:
            m.export(path)
            return True
    print("WARNING: open STL", path)
    return False


if __name__ == "__main__":
    cq.exporters.export(jig, f"{OUT}/J10_assembly_platform.step")
    print("exported, watertight", export_stl(jig, f"{OUT}/J10_assembly_platform.stl"))
