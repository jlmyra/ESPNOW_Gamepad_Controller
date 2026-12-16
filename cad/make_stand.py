"""
Table-top stand for up to four ESP-NOW gamepad controllers (ST1).

Each controller stands upright on its handle edge, sticks facing the front of
the stand, with the handles hanging free either side of a central spine.  A
cradle between the handles holds the body by its front panel and the back of
the trigger pod.

Controller numbers this is built around (make_a16.py / make_pod7.py):
  body at the handle edge, panel top (z 24.6) to pod bottom (z -18)  42.6 mm
  handles' inner edges  x 42.9 / 97.1 (A16 and G2 grips alike)
  handle tips  51.9 mm below the handle edge (plan y 138.9)
  OK button hole lowest edge  7 mm above the handle edge
  stick caps  13.65 mm proud of the panel (56.25 overall, measured), at x 45 / 95

Stand frame: X = controller x, Y = front-to-back along the row (front = -Y,
the panel side), Z up.  Print flat on the base, long side along the bed's 250.

Usage:  python3 make_stand.py <out_dir>
"""
import os
import sys

import cadquery as cq

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
os.makedirs(OUT, exist_ok=True)
HOLLOW = False   # ST1 (printed, in use).  True = ST2, see below
REV = "ST2" if HOLLOW else "ST1"

N = 4                  # controllers
BODY = 42.6            # controller thickness at the handle edge
CLR = 0.5              # per side in the cradle
SLOT = BODY + 2 * CLR
PITCH = 61.0           # 56.25 with caps + ~4.75 so a cap never reaches the next pod

SPINE_X0, SPINE_X1 = 45.0, 95.0   # 2.1 mm inside each handle's inner edge
H = 62.0               # cradle floor: handle tips 10 mm above the table
FRONT_LIP_H, FRONT_LIP_T = 5.0, 4.0          # on the panel, below the OK button / stick holes
FRONT_LIP_X = (46.0, 94.0)
BACK_LIP_H, BACK_LIP_T = 18.0, 4.5           # on the pod, between the next controller's caps
BACK_LIP_X = (61.0, 79.0)                    # caps of the next controller: x 45 / 95, assumed up to 28 dia
LEAD = 1.5             # lead-in chamfer on the lips' inner top edges

BASE_X0, BASE_X1, BASE_T = 20.0, 120.0, 4.0  # foot plate; handle tips clear it by 6 mm
BASE_R = 6.0
WIN_W, WIN_H, WIN_Z0 = 36.0, 34.0, 12.0      # lightening windows through the spine
BED = (250.0, 220.0)
# ST2 (HOLLOW = True): hollow spine.  Walls, deck, ends and cross ribs all WALL
# thick, matching the 4 mm end lips.  Sliced, it saved only ~10 % filament and
# took a minute longer than ST1 at low infill - 4 mm walls are ~9 perimeters
# each, and every cavity face adds solid layers - so ST1 is the default.  The cavity ceiling is chamfered at 45 deg so the deck
# bridges only CAV_BRIDGE mm, and a 4 mm rib sits in each trough between cradles.
WALL = 4.0
CAV_CHAMFER = 12.0


def bx(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def slot_y(i):
    """front face (panel side) of cradle i's slot."""
    return FRONT_LIP_T + i * PITCH


LEN = slot_y(N - 1) + SLOT + BACK_LIP_T

stand = bx(SPINE_X0, SPINE_X1, 0, LEN, 0, H)
base = (cq.Workplane("XY").rect(BASE_X1 - BASE_X0, LEN).extrude(BASE_T)
        .edges("|Z").fillet(BASE_R).translate(((BASE_X0 + BASE_X1) / 2, LEN / 2, 0)))
stand = stand.union(base)

for i in range(N):
    y0 = slot_y(i)
    y1 = y0 + SLOT
    lip_f = bx(FRONT_LIP_X[0], FRONT_LIP_X[1], y0 - FRONT_LIP_T, y0, H, H + FRONT_LIP_H)
    lip_b = bx(BACK_LIP_X[0], BACK_LIP_X[1], y1, y1 + BACK_LIP_T, H, H + BACK_LIP_H)
    lip_f = lip_f.edges(">Z and >Y").chamfer(LEAD)
    lip_b = lip_b.edges(">Z and <Y").chamfer(LEAD)
    stand = stand.union(lip_f).union(lip_b)
    # lightening window through the spine under each cradle
    yc = y0 + SLOT / 2
    win = (cq.Workplane("YZ").center(yc, WIN_Z0 + WIN_H / 2).rect(WIN_W, WIN_H).extrude(SPINE_X1 - SPINE_X0 + 2)
           .edges("|X").fillet(8).translate((SPINE_X0 - 1, 0, 0)))
    stand = stand.cut(win)

# ST2 only: hollow the spine into bays split by ribs midway between cradles
CAV_BRIDGE = (SPINE_X1 - SPINE_X0) - 2 * WALL - 2 * CAV_CHAMFER
ribs = [slot_y(i) + SLOT + (PITCH - SLOT) / 2 for i in range(N - 1)]
edges = [WALL] + [r for y in ribs for r in (y - WALL / 2, y + WALL / 2)] + [LEN - WALL]
for y0, y1 in (zip(edges[::2], edges[1::2]) if HOLLOW else ()):
    cav = (bx(SPINE_X0 + WALL, SPINE_X1 - WALL, y0, y1, BASE_T, H - WALL)
           .edges("|Y and >Z").chamfer(CAV_CHAMFER))
    stand = stand.cut(cav)


def placements():
    """controller-model -> stand transforms, as (x, Y, z) -> (x, Yc0 - z, Y + 87 + H)."""
    return [slot_y(i) + CLR + 24.6 for i in range(N)]


if __name__ == "__main__":
    bb = stand.val().BoundingBox()
    if HOLLOW:
        print(f"deck bridge {CAV_BRIDGE:.0f} mm")
    print(f"{REV}: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm, vol {stand.val().Volume()/1000:.0f} cm3")
    print("fits bed" if max(bb.xlen, bb.ylen) <= BED[0] and min(bb.xlen, bb.ylen) <= BED[1] else "TOO BIG for one print")
    cq.exporters.export(stand, os.path.join(OUT, f"{REV}_stand_x{N}.stl"), tolerance=0.02, angularTolerance=0.1)
    cq.exporters.export(stand, os.path.join(OUT, f"{REV}_stand_x{N}.step"))
