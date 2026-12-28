"""A19: the GY-521 gets a centre support; the floor engraving now tracks TUB_REV.

    The floor mark was a hardcoded "A16" through A17 and A18, so tubs printed
    from those revisions are engraved A16.  It reads TUB_REV from here on.

A17: A16 with the ADS1115 support pad pulled 5 mm toward the back wall.
  - The pad was at ADS_HOLE_Y + 13.0, directly under the breakout's header
    edge, where it fouled the wires soldered into the header on the first
    A16 build.  Now +8.0: still under the board, still resisting the push
    when jumpers go on, but with clear air beneath the header.
  - Nothing else moves.  ADS_HOLE_Y stays 52.0, so the board, its two M2
    posts, the 22.86 hole spacing and the jig's locating pins are all
    unchanged, and an A16 tub and an A17 tub take the same board.

A15: A14 with the slide-switch mounting simplified and a wire access hole.
  - Slide switch mounting pad removed.  The bracket now lies flat against the
    inner face of a plain 2.0 mm wall, held by two M2 screws from outside into
    M2 nuts behind.  Knob still stands 3.0 mm proud.  The pad threaded fine but
    made the switch near-impossible to seat by hand, which is why it is gone.
  - 9.0 mm square hole through the OK button pocket floor, so the pod wires can
    be fished up with pliers instead of along the pedestal tunnel.

A14: A13 + the SS12F15G5 power slide switch, replacing the Twidec rocker.
  - Rocker cutout gone.  In its place, at the same spot on the far wall: a
    6.4 x 4.0 knob slot, two M2 screw holes 15 mm apart, a 0.5 mm pocket in the
    inner face for the switch bracket, and two bosses behind it to thread into.
  - ON and OFF engraved either side of the slot.  Looking at the back panel from
    outside, OFF is to the left and ON to the right - which is +x and -x
    respectively, because the view mirrors x.
  Measured off the part: knob stands 5.0 mm proud of the bracket face, slot
  6.0 mm for a 3.0 mm knob with 3.0 mm of travel, body 4.5 mm deep behind the
  bracket.  Bracket 19.5 x 9 x 0.4 with 2 x dia 2.5 holes at 15 c/c.

A13: A12 + the November build-review changes.
  - MENU/OK and their pedestal 2.5 mm toward the grip (the switch holders were
    1.15 mm off the screen board, which print tolerance ate; now 3.65).
  - Stick holes in the plate 0.75 mm toward the far wall (measured eccentricity
    was 0.50 and 1.00 mm, both the same way) and down from 29.5 to 23.5 at the
    top face, coned out to 26.5 at the underside to clear the dome skirt.  The
    domes must go on BEFORE the plate.
  - Back wall lettering: the three-line instruction dropped, the rest larger,
    bolder and deeper so it can be paint-filled.
  - MENU and OK engraved on the main plate, which prints face-down and so holds
    fine detail far better than the vertical wall.
  - JP1 orientation marks beside each stick board: the breakout's mounting holes
    are symmetric both ways, so it bolts down 180 degrees out without complaint.
  - Outboard pod posts 44.5 -> 43.5 to match pod v7.
  - Rocker cutout retained: the slide switch opening waits on its measurements.

A10: A9 without shoulder triggers (the switch pod replaces them): rounded shoulders, piezo cradle +
grille, built-in pod mounting and wire holes, charger on two M2 posts, MiniKit 6 mm nearer the far wall,
toggles raised, USB opening lowered.

A9: A8 with the trigger on an M2 screw axle and an upright, slot-adjustable D2F.

A8: A7 + hinged shoulder triggers (shoulder edge 20 mm above the sticks, flat corners), MiniKit on
screw posts, screen window 60 x 30 shifted toward the top edge, 1.2 mm glass pocket in the bezel.

A7: A6 with the print-test fixes (counterbored button-head screws, shoulder switch cradle with
locating pins, closed near wall, tapered sides, flush grip roots, short bezel posts).

A6: tub + two top plates. Every part mounts in the tub; the main plate and the screen bezel
are flat plates that print face-down with no supports.

Coordinates: plan (x right, y down from the far/top edge) -> 3D X = x, Y = -y, Z up. mm.
Usage: python make_a6_tub.py OUTDIR
"""
import sys, os, math
import numpy as np
import math
import cadquery as cq
from shapely.geometry import box as sbox, Point, LineString
from shapely.affinity import rotate as srotate
from shapely.ops import unary_union

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

# =====================================================================
# PARAMETERS
# =====================================================================
W = 2.0                    # tub wall / floor
PL = 3.0                   # top plate and bezel thickness
CX = 70.0
S = 66.0                   # plan y of the stick centres
STICKS = [(CX - 25.0, S), (CX + 25.0, S)]
J = S + 21.0               # grip joint line

# HW-504 (measured): board 26.75 x 33.75, holes 20.32 x 26.67, stick off-centre on the board
# The tub is the only part that has moved since A16: the plate, bezel and
# grips are unchanged and keep that name.  Engraving and export name both read
# this, so bumping it here is the whole job - which is why the floor said A16
# on the A17 and A18 prints, where it was a hardcoded string.
TUB_REV = "A19"
# Plate and bezel revision.  L2 = stick holes centred on the sticks and the
# bezel lip notched round the domes (the A16 names before that).
LID_REV = "L2"

HW_LEFT, HW_RIGHT = 12.25, 14.5        # stick centre to board edges (label side = right)
HW_TOP, HW_PINS = 16.5, 17.25          # stick centre to the far edge / the pin edge (pins toward grips)
# A12: Hall-effect thumbstick breakout (from the PCBWay gerbers).
# Board 25.4 x 31.75, stick centre 12.70 from each side, 13.97 from the far edge.
# Holes are Nd3.302 NPTH on 20.32 x 26.67, symmetric in x, offset 1.905 toward the far edge.
HW_HOLES = [(-10.16, -11.43), (10.16, -11.43), (-10.16, 15.24), (10.16, 15.24)]
HW_UNDER = 4.0             # clearance under the board for soldered wires
B = W + HW_UNDER + 1.6     # board top
DOME_TOP = 20.0            # board to dome top
DOME_PROUD = 3.0
T = B + DOME_TOP - DOME_PROUD          # deck (plate top)
STICK_HOLE = 23.5          # A13: finished opening at the plate's top face (was 29.5)
STICK_HOLE_LOW = 26.5      # A13: bore at the plate's underside, to clear the dome skirt
BEZEL_DOME_R = 14.25       # L2: bezel lip cleared to this radius round each stick axis
STICK_HOLE_DY = -0.05      # L2: plate hole this far toward the far wall.  Was 0.75 (A13);
                           # the built controller measured the stick 0.8 mm nearer the
                           # handles than the hole (11.2 / 9.6 mm gaps), so -0.05 = centred
# The thumbstick dome is a separate moulded part - spherical skirt, neck, cap -
# that pulls off the gimbal shaft.  Its skirt is ~26.0 mm at the base (+/- 0.1,
# and not perfectly round), and the base sits about 8 mm below the plate's top
# face, so the skirt is still 24.0 mm wide where it passes the plate underside.
# A straight 23.5 bore would therefore foul it at rest, which is why the hole is
# coned out to 26.5 at the underside: 1.2-1.5 mm of radial clearance the whole
# way through.  The skirt is a spherical segment centred on the gimbal pivot, so
# it does not move in its own silhouette as the stick tilts and costs no travel.
# ASSEMBLY: a 26 mm dome cannot be fitted through a 23.5 hole from above.
# Boards down, domes pressed onto the shafts, then the plate lowered over them.
# The coned holes let the plate lift off again with the domes in place.

# raised screen section
TOWER = (23.0, 0.0, 94.0, 56.0, 10.0)
TX0, TX1 = TOWER[0], TOWER[0] + TOWER[2]
KINK = S - 15.0
TILT = 12.0
TAN = math.tan(math.radians(TILT))

# shoulders: far edge 35 mm above the sticks, corners slope down (steeper than 45 deg -> no supports)
SHOULDER_Y = S - 20.0       # far edge of the shoulder corners: 20 mm above the stick centres
BEVEL_Y = SHOULDER_Y        # (no slope any more; kept for the plate split)
SHOULDER_X = [11.0, 129.0]
# hinged trigger on an M2 screw axle (A9)
TRIG_W = 12.0               # paddle width
TRIG_Z0, TRIG_Z1 = 7.0, 15.4  # paddle face, bottom and top
PIVOT_R = 2.5               # barrel round the axle
AXLE_HOLE = 2.2             # paddle bore for the M2 screw (drill 2.2 if it prints tight)
AXLE_CLR, AXLE_PILOT = 2.4, 1.6   # inner tower clearance hole / outer tower blind pilot (screw threads in)
Z_AX = 17.0                 # axle height
TOWER_T = 4.0               # inner tower thickness (outer tower runs into the side wall)
AX_GAP = 0.25               # side gap paddle <-> tower
PAD_HW = 2.6                # half width of the lever pad (narrow, so it passes beside the switch bracket while fitting)
FACE_PROUD, FACE_CROWN = 2.0, 3.0   # paddle face: edges / crown proud of the far wall (convex across its width)
TRAVEL_DEG = 13.0           # paddle swing until the stop tab meets the far wall
FIT_LIFT = 0.3              # spare height in the slot above the paddle
# upright D2F-01L: length 12.8 vertical, lever face toward the paddle, lever hinge at the top
D2F = (12.8, 6.5, 5.8)      # length (Z), lever face to pin face (Y), thickness (X)
D2F_HOLE_D, D2F_HOLE_PITCH, D2F_HOLE_FROM_BACK = 2.0, 6.5, 1.9   # holes through the thickness, measured
LEVER_STANDOFF = 3.75       # lever tip to the switch face at rest (estimate; the slots absorb the error)
LEVER_OVERHANG = 2.0        # lever tip past the end of the body when pressed flat (measured)
SW_ADJ = 1.5                # switch slides +/- this far toward / away from the paddle
SW_ZB = 5.0                 # switch body bottom
BRKT_T = 4.0                # bracket thickness (on the side-wall side of the switch)
NUT_AF, NUT_T = 4.0, 1.6    # M2 nut

# screen (AITRIP 2.42" SSD1309) hangs from the bezel on 4 M2 bosses
SCR_W, SCR_H = 70.0, 48.0
GLASS = (62.34, 38.79)
GLASS_FROM_TOP = 4.4
LIT = (58.0, 30.0)
WINDOW = (60.0, 30.0)
WINDOW_SHIFT = 2.0                     # toward the top (far) edge
GLASS_POCKET = 1.2                     # glass sits 1.2 mm into the bezel underside
SCR_HOLE_IN = 2.4
SCR_STANDOFF = 2.6
SCR_BOTTOM_S = 0.0
RABBET = 4.0               # bezel tongue that slides under the main plate

# MENU / OK on a pedestal
TACT = [(CX, S - 6.0), (CX, S + 9.0)]    # A13: both +2.5 toward the grip
TACT_HOLE = 10.0                # Omron B32-16x0 9.5 mm cap (panel cutout 9.7)
TACT_H = 7.3
PED_WIRE_SQ = 9.0               # A15: wire access hole in the OK pocket floor

# far wall
TOGGLE_X = [39.0, 101.0]
TOGGLE_Z = 20.0                 # A10: raised 2.5 so the holes clear the MiniKit USB opening
SHOULDER_R = 12.0
PZ_X, PZ_D, PZ_H = 17.0, 12.5, 7.0     # piezo CPT-1207: centre x, diameter, height (axis toward the far wall)
PZ_Z = W + 0.6 + 12.5 / 2
POD_MOUNT = [(CX, 66.0, 6.0), (CX, 83.3, 9.0), (43.5, 68.9, 4.0), (2 * CX - 43.5, 68.9, 4.0)]   # x, y, boss top
POD_WIRE = [(CX, 60.9), (CX, 76.0)]
CHG_BOARD = (19.05, 29.2)       # Adafruit 6092, x by y; holes 13.97 x 24.13
FAR_Z = 17.5
SLIDE_X = 80.0          # old SS12D00 position (unused in A11)
# A11: Twidec rocker (SPST 2-pin, body 21x15x24, cutout 19x12.5)
# A14: SS12F15G5 slide switch, in the spot the rocker used to have.
# That spot was chosen because the charger and MiniKit block depth below z~13,
# and it still holds: the rocker needed 15 mm behind the wall, this needs 9.5
# (4.5 body + 5 pins), so the clearance only improves.
SLIDE_X     = 83.0      # between the USB-C recess (ends 68.6) and toggle B (starts 97.85)
SLIDE_Z     = 22.5
SLIDE_SLOT_W = 6.4      # 6.0 of travel slot + 0.4; the switch's own detents limit the knob
SLIDE_SLOT_H = 4.0      # 3.0 knob + 1.0
SLIDE_HOLE_DX = 7.5     # mounting holes 15.0 apart
SLIDE_SCREW_D = 2.3     # M2 clearance through the wall (bracket's own holes are 2.5)
SLIDE_BRK_W, SLIDE_BRK_H = 20.1, 9.6    # bracket 19.5 x 9 + clearance
SLIDE_BRK_T = 0.5       # recess for the bracket; it is 0.4 thick
SLIDE_BODY_W, SLIDE_BODY_H = 11.3, 9.8  # body 10.5 x 9 + clearance
SLIDE_BODY_D = 4.5      # body depth behind the bracket (measured)
# The screw holes sit inside the bracket's own footprint, so free-standing
# bosses would be cut free of the wall by the bracket recess.  Instead the wall
# is locally thickened over the whole switch and the bracket and body are
# recessed into it; what is left either side of the body is the thread.
SLIDE_PAD_W, SLIDE_PAD_H, SLIDE_PAD_D = 21.0, 13.0, 5.0
# Pad left edge lands at x 72.5, clear of the charger board (ends 71.53), and
# the right at 93.5, clear of toggle B (starts 97.85).  Its underside is cut
# back at 45 degrees so the tub still prints with no support inside.
# Adafruit 6092 (bq25185 charger + 3.3 V buck), 30.2 x 19.0, USB-C facing the far wall
CHG_X, CHG_L, CHG_W = 62.0, 30.2, 19.0
CHG_PCB_Z = W + BAT_H if False else 13.2     # sits just above the battery
CHG_COMP_H = 5.0                             # tallest part above the PCB (JST-PH side entry, estimate)
USBC_Z = CHG_PCB_Z + 1.6 + 1.6

# MiniKit 31 x 39, USB toward the far wall
MK = (80.0, 4.0, 32.1, 38.9)          # x0, y0, w, l (measured)
MK_HOLE_IN = 3.5                       # mounting holes at the antenna end, 3.5 mm from the side and end edges
MK_BOARD_Z = W + 5.0
MK_USB_X = MK[0] + 16.9               # micro-USB centre, measured from the photo

# battery bay: JLJLUP 2000 mAh, 52 x 34 x 10
BAT = (26.5, 13.0, 52.0, 34.0, 10.5)   # x0, y0, w, l, h

# screws (M3 countersunk from the top into 2.6 mm pilots)
SCREW_HEAD_D, SCREW_HEAD_H = 5.7, 1.65     # M3 button head (ISO 7380)
CB_D, CB_DEPTH = 6.4, 2.0                  # counterbore
LID_BOSS_D, LID_BOSS_H = 10.0, 1.5         # thickening under each lid screw
PLATE_SCREWS = [(24.0, 72.0), (116.0, 72.0), (8.0, 78.0), (132.0, 78.0), (CX, 84.0)]
BEZEL_SCREWS = [(28.5, 7.5), (111.5, 7.5)]

# grips (A5 40 deg)
GRIP_W, GRIP_TIP_W, GRIP_LEN = 40.0, 30.0, 91.0
GRIP_TILT, GRIP_CX, GRIP_CY = 16.0, 25.0, 79.0
DROP = 40.0
GRIP_REACH = 58.0
TAB_W, TAB_H, TAB_L = 22.0, 8.0, 16.0
FIT = 0.25
SCREW_FROM_JOINT = 9.0

print(f"board top {B:.1f}, deck {T:.1f}, far edge {T + KINK * TAN:.1f}")

# =====================================================================
# 2D OUTLINE
# =====================================================================
def rrect(x, y, w, h, r):
    return sbox(x + r, y + r, x + w - r, y + h - r).buffer(r, quad_segs=32)

def tapered_grip(cx):
    top_y = GRIP_CY - 66.0 / 2
    r1, r2 = GRIP_W / 2, GRIP_TIP_W / 2
    return unary_union([Point(cx, top_y + r1).buffer(r1, quad_segs=32),
                        Point(cx, top_y + GRIP_LEN - r2).buffer(r2, quad_segs=32)]).convex_hull

tower2d = rrect(*TOWER)
from shapely.geometry import Polygon
band = unary_union([rrect(-3, SHOULDER_Y, 146, 4 * SHOULDER_R, SHOULDER_R).intersection(sbox(-50, -50, 250, SHOULDER_Y + SHOULDER_R + 0.01)),
                    Polygon([(-3, SHOULDER_Y + SHOULDER_R), (143, SHOULDER_Y + SHOULDER_R), (136.0, J + 2), (4.0, J + 2)])])
bridge = rrect(36, 50, 68, 42, 14)
grip_l = srotate(tapered_grip(GRIP_CX), GRIP_TILT, origin=(GRIP_CX, GRIP_CY))
grip_r = srotate(tapered_grip(140 - GRIP_CX), -GRIP_TILT, origin=(140 - GRIP_CX, GRIP_CY))
full = unary_union([tower2d, band, bridge, grip_l, grip_r]).buffer(6, quad_segs=32).buffer(-6, quad_segs=32)
outline = full.intersection(sbox(-50, -50, 250, J))

def root_of(g):
    c = g.buffer(0.01).intersection(LineString([(-50, J - 1e-6), (250, J - 1e-6)]))
    xs = [p[0] for p in c.coords]
    return (min(xs), max(xs))
roots = [root_of(grip_l), root_of(grip_r)]

def profile(poly, flat_y=None):
    if flat_y is not None:
        poly = poly.segmentize(1.0)          # dense points so the splines can't overshoot on long straight sides
    pts = [(x, -y) for x, y in list(poly.exterior.coords)[:-1]]
    if flat_y is None:
        return cq.Workplane("XY").polyline(pts).close()
    pts = [(x, -flat_y) if abs(y + flat_y) < 0.05 else (x, y) for x, y in pts]
    on = [abs(y + flat_y) < 1e-6 for x, y in pts]
    n = len(pts)
    st = next(i for i in range(n) if on[i] and not on[(i + 1) % n])
    pts, on = pts[st:] + pts[:st], on[st:] + on[:st]
    runs, cur = [], [pts[0]]
    for p, j in zip(pts[1:], on[1:]):
        cur.append(p)
        if j:
            runs.append(cur); cur = [p]
    cur.append(pts[0]); runs.append(cur)
    wp = cq.Workplane("XY").moveTo(*pts[0])
    for r in runs:
        if len(r) == 2 or all(abs(p[1] + flat_y) < 1e-3 for p in r):
            wp = wp.lineTo(*r[-1])
        else:
            k = [r[0]] + r[1:-1][::3] + [r[-1]]
            wp = wp.spline(k[1:], includeCurrent=True)
    return wp.close()

def yz_prism(pts_yz, x0, x1):
    pts = [(-y, z) for y, z in pts_yz]
    return cq.Workplane("YZ").workplane(offset=x0).polyline(pts).close().extrude(x1 - x0)

def cyl(x, py, d, z0, z1):
    return cq.Workplane("XY").center(x, -py).circle(d / 2).extrude(z1 - z0).translate((0, 0, z0))

def bx(x0, x1, py0, py1, z0, z1):
    return (cq.Workplane("XY").center((x0 + x1) / 2, -(py0 + py1) / 2)
            .rect(x1 - x0, py1 - py0).extrude(z1 - z0).translate((0, 0, z0)))

def ztop(py, off=0.0):
    """outer (off=0) or offset surface height of the tilted section."""
    return T - off / math.cos(math.radians(TILT)) + (KINK - py) * TAN

# =====================================================================
# BODY ENVELOPE (outer) AND CAVITY (inner)
# =====================================================================
def body_solid(off):
    o2 = outline.buffer(-off, quad_segs=16) if off else outline
    body = profile(o2, flat_y=J - off).extrude(80 - off).translate((0, 0, off))
    x, y, w, h, r = TOWER
    x, y, w, h, r = x - 0.6, y - 0.6, w + 1.2, h + 1.2, r + 0.6
    big = cq.Workplane("XY").center(70, -60).rect(400, 400).extrude(300).translate((0, 0, T - off))
    hole2d = rrect(x + off, y + off, w - 2 * off, h - 2 * off, r - off).intersection(sbox(-50, -50, 250, KINK))
    body = body.cut(big.cut(profile(hole2d).extrude(410).translate((0, 0, -10))))
    ya, yb = KINK, -20
    body = body.cut(yz_prism([(ya, ztop(ya, off)), (yb, ztop(yb, off)), (yb, 300), (ya, 300)], -10, 160))
    return body

outer = body_solid(0.0)
inner = body_solid(W)
# A16: 5 mm comfort round-over on the grip-side wing edges, where the hands wrap.
# body_solid() cannot build the cutter - its offset is a 3D inset that lifts the
# floor to z = off - but the outline it buffers is a plain shapely polygon, so
# the same buffer gives a plan-only inset with the floor left at z 0.
# A round-over of radius R eats R up the wall face against a 2.0 floor, so the
# material is put there first: a 6 mm band round the cavity, solid to z 6.8.
# Grip side only (plan y > 58).  All the way round would foul the piezo cradle
# in the left shoulder, and on the back wall a 5 mm round-over reaches z 5.0
# where the CHG and ESP32 engraving spans z 2.3 to 5.5.
# Set True to re-enable.  KNOWN DEFECT when on: the bead below is defined by
# outline.buffer(-(W+6)), and the wing tip is a narrow protrusion that an 8 mm
# inward buffer collapses entirely - so instead of a 6 mm band the "bead"
# becomes the whole wing interior, solid to z 6.8.  Fix before re-enabling:
# derive the bead from the round-over cutter's own footprint, which is bounded
# by WING_FIL and therefore cannot collapse the wing.
# The round-over ITSELF is correct and verified: valid watertight solid, the
# profile matches a true R5 within 0.1 mm, 0.2 mm risers at 25 steps, ramped
# run-outs at each end, and it stays off the handle edge at y 87.
WING_FILLET_ON = False
WING_FIL = 5.0
WING_XL, WING_XR = 28.0, 112.0        # outer strip each side
# Zone follows the three distinct edges the outline actually has.  Walking the
# right side: out from (117,40) through (122,46) and (137.6,48), round the
# widest point at (143,58), then back in to (137,87) where it meets the
# straight handle edge running across at y 87.  The handle edge is excluded -
# the hands do not wrap there and the grip tabs stand past it to y 103.
# The run-out is ramped rather than stopped: the zone's ceiling rises 0 to 5
# over y 42-48 and falls back over y 80-86, so the round-over fades into the
# square edge instead of ending in a point.
_RAMP = [(42.0, 0.0), (48.0, WING_FIL), (80.0, WING_FIL), (86.0, 0.0),
         (86.0, -6.0), (42.0, -6.0)]
_zones = yz_prism(_RAMP, -60.0, WING_XL).union(yz_prism(_RAMP, WING_XR, 200.0))

def plan_inset(d):
    """The body inset d in plan only, floor left at z 0."""
    return profile(outline.buffer(-d, quad_segs=16) if d else outline,
                   flat_y=J - d).extrude(80)

# bead: material behind the round-over, or it would cut straight through the
# 2.0 floor.  Box zone here - it is internal, so the ramp does not matter.
_beadzone = (bx(-60, WING_XL, 40.0, 88.0, -1, W + WING_FIL - 0.2)
             .union(bx(WING_XR, 200, 40.0, 88.0, -1, W + WING_FIL - 0.2)))
if WING_FILLET_ON:
    inner = inner.cut(plan_inset(W).cut(plan_inset(W + 6.0)).intersect(_beadzone))
_sel = cq.selectors.BoxSelector((-20, -200, -1), (170, 20, 0.5))
for _kind, _r in (("fillet", 1.0), ("fillet", 0.8), ("chamfer", 0.8), ("chamfer", 0.6), ("none", 0)):
    if _kind == "none":
        print("bottom edge left square"); break
    try:
        _o = getattr(outer.edges(_sel), _kind)(_r)
        if _o.val().isValid() and len(_o.solids().vals()) == 1:
            outer = _o; print("bottom edge:", _kind, _r); break
    except Exception:
        pass
if WING_FILLET_ON:
    # Build ONE cutter and cut ONCE.  37 sequential cuts produced an invalid
    # tub; the versions that unioned the slabs first were valid.  25 steps
    # gives 0.20 mm risers - one layer at 0.2 mm, so the slicer cannot resolve
    # them.  Each step is sampled at its LOWER edge so the bottom of the radius
    # is full depth rather than truncated.
    _N = 25
    _round = None
    for _i in range(_N):
        _z0, _z1 = _i * WING_FIL / _N, (_i + 1) * WING_FIL / _N
        _d = WING_FIL - math.sqrt(max(WING_FIL ** 2 - (WING_FIL - _z0) ** 2, 0.0))
        if _d < 0.02:
            continue
        _slab = bx(-60, 200, -40, 130, _z0, _z1).cut(plan_inset(_d))
        _round = _slab if _round is None else _round.union(_slab)
    outer = outer.cut(_round.intersect(_zones))
    print("wing round-over", WING_FIL, "mm in", _N, "steps; outer valid",
          outer.val().isValid(), "solids", len(outer.solids().vals()))
else:
    print("wing round-over OFF")

# =====================================================================
# LIDS: main plate (flat) and screen bezel (tilted)
# =====================================================================
tower_lid2d = tower2d.buffer(0.6, quad_segs=16).intersection(sbox(-50, -50, 250, KINK))
corners2d = sbox(-60, -60, -59, -59)   # nothing: the plate covers the shoulder corners
plate2d = outline.buffer(3.0, quad_segs=16).difference(tower_lid2d.union(sbox(TX0 - 0.6, -50, TX1 + 0.6, 10))).difference(corners2d)   # oversize: outer skin trims it
plate2d = max(getattr(plate2d, "geoms", [plate2d]), key=lambda g: g.area)
assert len(plate2d.interiors) == 0, "plate outline has a hole"

plate_cut = profile(plate2d).extrude(200).translate((0, 0, T - PL))       # region removed from the tub
tower_prism = profile(tower_lid2d).extrude(300).translate((0, 0, -10))
ya, yb = KINK + 0.01, -20
bezel_cut = tower_prism.intersect(yz_prism([(ya, ztop(ya, PL)), (yb, ztop(yb, PL)), (yb, 300), (ya, 300)], -10, 160))

rab = bx(TX0 + W + 0.3, TX1 - W - 0.3, KINK, KINK + RABBET, T - PL, T - PL / 2)

plate = outer.intersect(plate_cut).cut(rab.translate((0, 0, 0)).union(
    bx(TX0 + W + 0.3 - 0.25, TX1 - W - 0.3 + 0.25, KINK - 0.01, KINK + RABBET + 0.25, T - PL - 1, T - PL / 2 + 0.15)))
plate = plate.intersect(bx(-50, 200, -50, 200, T - PL - 1, T))   # drop hairline slivers above the deck
bezel = outer.intersect(bezel_cut).union(rab)

tub_env = outer.cut(plate_cut).cut(bezel_cut)
tub = tub_env.cut(inner)

def feat(s):
    """clip a tub feature to the tub envelope (never into the lids or out of the skin)."""
    return s.intersect(tub_env)

# =====================================================================
# TUB FEATURES
# =====================================================================
# HW-504 posts (M3 into 2.6 pilots from above)
for sx, sy in STICKS:
    for hx, hy in HW_HOLES:
        tub = tub.union(feat(cyl(sx + hx, sy + hy, 6.0, W - 0.5, B - 1.6)))
        tub = tub.cut(cyl(sx + hx, sy + hy, 2.6, W - 0.4, B))

# plate screw columns
for px, py in PLATE_SCREWS:
    tub = tub.union(feat(cyl(px, py, 7.0, W - 0.5, T - PL - LID_BOSS_H)))
    tub = tub.cut(cyl(px, py, 2.6, T - PL - LID_BOSS_H - 10, T))
    tub = tub.cut(cyl(px, py, LID_BOSS_D + 0.6, T - PL - LID_BOSS_H - 0.01, T))   # room for the lid boss
# A16: that post is 7.0 dia at (70,84), so it spans plan y 80.5-87.5 and stood
# 5.9 mm proud of the OK pocket floor, fouling the switch body.  Face it off at
# 81.6, clear of the pocket edge at 81.15.  The cut starts just above the pocket
# floor so the floor itself survives.
OK_CLEAR_TUB = 81.6
tub = tub.cut(bx(CX - 6, CX + 6, 80.0, OK_CLEAR_TUB,
                 T - PL + 0.5 - TACT_H - 0.59, T))

# bezel screw columns (pilot along the bezel normal)
nrm = cq.Vector(0, -math.sin(math.radians(TILT)), math.cos(math.radians(TILT)))
def bezel_axis_hole(px, py, d, depth_below, height_above):
    zc = ztop(py, PL)
    base = cq.Vector(px, -py, zc) - nrm * depth_below
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(d / 2, depth_below + height_above, base, nrm))
COL_LEN = 12.0
for px, py in BEZEL_SCREWS:
    ztc = ztop(py, PL) - LID_BOSS_H
    col = cyl(px, py, 7.0, ztc - COL_LEN, ztc)
    cone = cq.Workplane("XY").add(cq.Solid.makeCone(0.5, 3.5, 3.0, cq.Vector(px, -py, ztc - COL_LEN - 3.0), cq.Vector(0, 0, 1)))
    tub = tub.union(feat(col.union(cone)))                  # hangs from the corner walls, 45 deg underside
    tub = tub.cut(bezel_axis_hole(px, py, 2.6, 10 + LID_BOSS_H, 5))
    tub = tub.cut(cq.Workplane("XY").add(cq.Solid.makeCylinder((LID_BOSS_D + 0.6) / 2, PL + LID_BOSS_H + 4,
                   cq.Vector(px, -py, ztop(py)) - nrm * (PL + LID_BOSS_H + 0.05), nrm)))

# battery bay walls
bx0, by0, bw, bl, bh = BAT
tub = tub.union(feat(bx(bx0 - 1.2, bx0 + bw + 1.2, by0 - 1.2, by0 + bl + 1.2, W - 0.1, W + bh)
                     .cut(bx(bx0, bx0 + bw, by0, by0 + bl, 0, 50))))

# MiniKit ledges
mx0, my0, mw, ml = MK
tub = tub.union(feat(bx(mx0 + 7, mx0 + mw - 7, my0, my0 + 2.5, W - 0.1, MK_BOARD_Z)))     # ledge under the USB end
for hx in (mx0 + MK_HOLE_IN, mx0 + mw - MK_HOLE_IN):
    hy = my0 + ml - MK_HOLE_IN
    tub = tub.union(feat(cyl(hx, hy, 5.2, W - 0.5, MK_BOARD_Z)))
    tub = tub.cut(cyl(hx, hy, 1.7, W + 0.5, MK_BOARD_Z + 0.1))                              # M2 pilot

# MENU / OK pedestal: platform on two side walls, open at both ends for wires
plat_z = T - PL + 0.5 - TACT_H
py0, py1 = TACT[0][1] - 7.5, TACT[1][1] + 7.5
ped = bx(CX - 7.5, CX + 7.5, py0, py1, plat_z - 1.6, plat_z)
ped = ped.union(bx(CX - 7.5, CX - 5.9, py0, py1, W - 0.1, plat_z)).union(bx(CX + 5.9, CX + 7.5, py0, py1, W - 0.1, plat_z))
for tx, ty in TACT:
    ped = ped.cut(bx(tx - 6.15, tx + 6.15, ty - 6.15, ty + 6.15, plat_z - 0.6, plat_z + 1))   # locating pocket
    for dy in (-2.5, 2.5):
        for dx in (-6.25, 6.25):
            ped = ped.cut(cyl(tx + dx, ty + dy, 1.4, plat_z - 3, plat_z + 1))
# A15: access hole through the OK pocket floor.  30 AWG is limp enough that the
# pod wires have to be fished through with needle-nose pliers, and a slot you
# cannot also see down is no use.  The switch is carried by its four legs in the
# 1.4 mm holes at the pocket edges, so the floor in the middle does little; 9.0
# leaves a 1.65 mm frame for the body and clears every leg hole by about 1 mm.
# It sits almost over the pod wire hole at plan y 76.0, giving a straight
# sight line from the pedestal down through the tub floor.
_ox, _oy = TACT[1]
ped = ped.cut(bx(_ox - PED_WIRE_SQ / 2, _ox + PED_WIRE_SQ / 2,
                 _oy - PED_WIRE_SQ / 2, _oy + PED_WIRE_SQ / 2,
                 plat_z - 3, plat_z + 1))
tub = tub.union(feat(ped))

# ---- A10: shoulders closed.  Piezo cradle in the left shoulder corner, grille in the far wall ----
Y_IN = SHOULDER_Y + W
pz_c = PZ_Z
cr = bx(PZ_X - PZ_D / 2 - 1.8, PZ_X + PZ_D / 2 + 1.8, Y_IN - 0.1, Y_IN + PZ_H + 0.3, W - 0.1, pz_c + 2.0)
bore = cq.Workplane("XY").add(cq.Solid.makeCylinder((PZ_D + 0.4) / 2, PZ_H + 2, cq.Vector(PZ_X, -(Y_IN - 0.5), pz_c), cq.Vector(0, -1, 0)))
cr = cr.cut(bore)
stopw = bx(PZ_X - PZ_D / 2 - 1.8, PZ_X + PZ_D / 2 + 1.8, Y_IN + PZ_H + 0.3, Y_IN + PZ_H + 1.8, W - 0.1, pz_c - 3.4)   # back stop, below the pins
tub = tub.union(feat(cr.union(stopw)))
for k in range(-2, 3):                                             # grille: five slots through the far wall
    tub = tub.cut(bx(PZ_X + k * 2.4 - 0.6, PZ_X + k * 2.4 + 0.6, SHOULDER_Y - 2, Y_IN + 0.2, pz_c - 3.0, pz_c + 3.0))

# ---- A10: built-in switch-pod mounting (pod bolts on from below with four M3) and wire holes ----
for (mx, my, ztop_) in POD_MOUNT:
    tub = tub.union(feat(cyl(mx, my, 7.5, W - 0.5, ztop_)))
    tub = tub.cut(cyl(mx, my, 2.6, -1, ztop_ - 0.8 if ztop_ > 7 else ztop_ + 1))
# A16: ADS1115 breakout in the right wing.  Adafruit fab print: 27.94 x 17.27,
# two holes 22.86 apart, 2.54 in from the sides, 2.79 down from the hole edge.
# Both holes sit on one edge, so the board cantilevers - hence the third pad,
# which takes the push when jumpers go on.
#
# A17: that pad was at ADS_HOLE_Y + 13.0, directly under the header edge, and
# it fouled the wires soldered into the header on the first A16 build.  Pulled
# in to +8.0, so it still sits under the board (which spans plan y 49.2-66.5)
# and still resists the push, but with 5 mm of clear air under the header.
# Less leverage against the cantilever than before - that is the trade.
# The board itself does NOT move: ADS_HOLE_Y stays at 52.0, so the two M2
# posts, the hole spacing and the jig's locating pins are all unchanged.
ADS_X, ADS_HOLE_Y, ADS_HOLE_DX = 123.5, 52.0, 22.86
ADS_EDGE_NEAR = ADS_HOLE_Y - 2.79              # 49.21, edge nearest the back wall
ADS_EDGE_HDR  = ADS_EDGE_NEAR + 17.27          # 66.48, the header edge
ADS_POST_Z    = 6.0 + 1.6 + 2.5                # 10.1: GY-521 seat + its PCB + the
                                               # 2.5 mm header separator

# A18: GY-521 (MPU-6050) beneath the ADS1115, joined by a 4-pin header.
# Both modules put the header on one long edge and two mounting holes at the
# opposite corners, but the hole spacings differ - 22.86 against 15.70 - so
# neither can bolt through to the other.  One board has to hang, and it must
# not be the accelerometer: anything flexing between it and the shell reads as
# tilt.  So the GY-521 takes pedestals and the ADS rides the header.
#
# That also costs the ADS its own M2 posts.  Aligning VCC/GND/SCL/SDA puts
# GY-521 pin 1 under ADS pin 1 at x 112.07, which is exactly where the left
# post stood - the board would sit through it.  In their place the ADS gets one
# pad under its right-hand overhang, past x 131.4 where the GY-521 ends, far
# from the header so the wire clearance won opened at A17 stays open.
GY_L, GY_W, GY_HOLE_DX = 20.88, 15.81, 15.70
GY_SEAT_Z  = B - 1.6                           # 6.0, same pedestal height as the sticks
_ads_pin1  = ADS_X - 9 * 2.54 / 2              # 112.07, ADS header is 10 pins
GY_CX      = _ads_pin1 + 7 * 2.54 / 2          # 120.96, GY header is 8, centred
GY_HOLE_Y  = ADS_EDGE_HDR - 12.5               # 53.98, measured off the board
for _dx in (-GY_HOLE_DX / 2, GY_HOLE_DX / 2):
    _gp = feat(cyl(GY_CX + _dx, GY_HOLE_Y, 6.0, W - 0.5, GY_SEAT_Z))
    if len(_gp.solids().vals()) == 0:
        print("  WARNING: GY-521 pedestal at x", round(GY_CX + _dx, 2), "found no envelope")
        continue
    tub = tub.union(_gp)
    tub = tub.cut(cyl(GY_CX + _dx, GY_HOLE_Y, 1.7, W, GY_SEAT_Z + 0.5))

# A19: third support under the GY-521's free end.  Its two screws sit 3.31 mm
# from the board's near edge, so 12.50 mm of a 15.81 mm board - 79% of it -
# overhangs them, and the ADS's weight lands at the far end of that overhang.
# A compliant accelerometer mount is the one thing this design cannot have:
# the cantilever's own resonance would answer every hand tremor, and the
# complementary filter cannot tell that from real steering.  One pad mid-board
# makes the mount a determinate 3-point support - two screws and this - and
# drops tip deflection to about a tenth.  It stands 0.1 mm proud so the screws
# preload the board down onto it; level or short leaves a gap it can buzz in.
# Kept well short of the header line at plan y 65.1 so it cannot foul the
# solder fillets under the pins.
GY_SUPPORT_Y = 60.5
_gs = feat(cyl(GY_CX, GY_SUPPORT_Y, 5.0, W - 0.5, GY_SEAT_Z + 0.1))
if len(_gs.solids().vals()):
    tub = tub.union(_gs)
else:
    print("  WARNING: GY-521 centre support found no envelope")

_pad = feat(cyl(134.7, 52.0, 4.0, W - 0.5, ADS_POST_Z))
if len(_pad.solids().vals()):
    tub = tub.union(_pad)
else:
    print("  WARNING: ADS support pad found no envelope")

for (wx, wy) in POD_WIRE:
    tub = tub.cut(cyl(wx, wy, 5.0, -1, W + 1))
    tub = tub.cut(cq.Workplane("XY").add(cq.Solid.makeCone(2.5, 3.3, 0.8, cq.Vector(wx, -wy, W - 0.79), cq.Vector(0, 0, 1))))

# far wall: toggles, USB-C (placeholder), power slide switch, MiniKit USB
def far_hole(x, z, w, h):
    return bx(x - w / 2, x + w / 2, -2, W + 3, z - h / 2, z + h / 2)
for tx in TOGGLE_X:
    tub = tub.cut(cq.Workplane("XY").add(cq.Solid.makeCylinder(3.15, W + 6, cq.Vector(tx, 3, TOGGLE_Z), cq.Vector(0, -1, 0))))
# 6092: USB-C slot with an outside recess so the plug overmold reaches the socket, plus a cradle
tub = tub.cut(far_hole(CHG_X, USBC_Z, 9.4, 3.6))
tub = tub.cut(bx(CHG_X - 6.6, CHG_X + 6.6, -2, 1.4, USBC_Z - 3.6, USBC_Z + 3.6))
chg_y0 = W + 0.3                                   # board edge against the far wall
chg_hy = chg_y0 + (CHG_BOARD[1] - 24.13) / 2       # front hole row; the rear row is over the battery
for hx in (CHG_X - 13.97 / 2, CHG_X + 13.97 / 2):
    tub = tub.union(feat(cyl(hx, chg_hy, 5.6, W - 0.5, CHG_PCB_Z)))
    tub = tub.cut(cyl(hx, chg_hy, 1.6, CHG_PCB_Z - 7, CHG_PCB_Z + 1))                     # M2 pilot
tub = tub.union(feat(bx(CHG_X - 8.5, CHG_X + 8.5, BAT[1] - 1.2, BAT[1], W + BAT[4] - 0.1, CHG_PCB_Z)))   # rest for the board on the bay wall
# A14: SS12F15G5 slide switch, replacing the self-retaining rocker.
# Order matters here.  The bosses are unioned onto the un-pocketed inner face
# first, then the bracket pocket is cut; that leaves each boss's front face
# sitting exactly where the bracket's back face lands, so the bracket depth is
# never dimensioned twice and cannot drift out of step with the pocket.
# A15: the A14 mounting pad is gone.  It threaded correctly and clashed with
# nothing, but it asked you to seat the switch squarely into a close-tolerance
# blind cavity at the top of a 32 mm wall - sound in CAD, awkward in the hand.
# The wall is now flat here: the bracket simply lies against the inner face and
# two M2 screws come in from outside into nuts behind it.
tub = tub.cut(far_hole(SLIDE_X, SLIDE_Z, SLIDE_SLOT_W, SLIDE_SLOT_H))       # knob slot
for _dx in (-SLIDE_HOLE_DX, SLIDE_HOLE_DX):
    tub = tub.cut(cq.Workplane("XY").add(cq.Solid.makeCylinder(   # M2 clearance through the wall
        SLIDE_SCREW_D / 2, W + 2.0,
        cq.Vector(SLIDE_X + _dx, 1.0, SLIDE_Z), cq.Vector(0, -1, 0))))
slide_ret = None
usb_z = MK_BOARD_Z + 1.6 + 1.5
tub = tub.cut(far_hole(MK_USB_X, usb_z - 0.5, 12.0, 7.0))     # A10: top edge 1 mm lower

# grip tabs on the floor (below nothing: the tub wall above is one piece now)
tabs = []
for x0, x1 in roots:
    xc = (x0 + x1) / 2
    tab = (cq.Workplane("XY").center(xc, -J - TAB_L / 2 + 0.5).rect(TAB_W, TAB_L + 1).extrude(TAB_H)
           .edges("|Y and >Z").fillet(2))
    sy = J + SCREW_FROM_JOINT
    tab = tab.cut(cyl(xc, sy, 3.4, -0.5, TAB_H + 1)).cut(cyl(xc, sy, 6.2, -0.01, 3.6))
    tub = tub.union(tab)
    tabs.append((xc, x1 - x0))

# =====================================================================
# LID FEATURES
# =====================================================================
def csk(x, py, z_top):
    """M3 countersunk hole through a flat plate whose top is at z_top."""
    h = cyl(x, py, 3.4, z_top - 10, z_top + 1)
    cone = cq.Solid.makeCone(0.0, 3.3, 3.3, cq.Vector(x, -py, z_top - 3.3 + 0.01), cq.Vector(0, 0, 1))
    return h.union(cq.Workplane("XY").add(cone)).union(cyl(x, py, 6.6, z_top, z_top + 2))

for sx, sy in STICKS:
    # A13: the posts stay on the stick centre; only the clearance hole shifts.
    hx, hy = sx, sy - STICK_HOLE_DY
    hole = cyl(hx, hy, STICK_HOLE, T, T + 5)                      # above the deck
    hole = hole.union(cq.Workplane("XY").add(                     # cone through the plate
        cq.Solid.makeCone(STICK_HOLE_LOW / 2, STICK_HOLE / 2, PL,
                          cq.Vector(hx, -hy, T - PL), cq.Vector(0, 0, 1))))
    hole = hole.union(cyl(hx, hy, STICK_HOLE_LOW, T - 10, T - PL + 0.01))
    plate = plate.cut(hole)
    # L2: notch the bezel's lower lip (a 1.5 mm rail at z 21.60-23.10, ending at
    # plan y 53.75) round the dome, centred on the STICK, not the hole.  The old
    # cut intersected the hole with a box starting at y 53.8 - past the lip - so
    # it removed nothing, and on the built controller the dome rubbed the lip.
    # Lip edge was 12.25 from the stick axis; now BEZEL_DOME_R.
    bezel = bezel.cut(cyl(sx, sy, 2 * BEZEL_DOME_R, T - 10, T - PL + 1.55))
for tx, ty in TACT:
    hole = cyl(tx, ty, TACT_HOLE, T - 10, T + 5)
    plate = plate.cut(hole)
    # A16: the bezel's lower lip is a 1.5 mm rail at z 21.60-23.10.  The dome
    # is through it by plan y 54.5, so the notch cannot go; but it was sized
    # for the old 29.5 hole and is 1.3 mm deeper than it needs to be.
    bezel = bezel.cut(hole.intersect(bx(-60, 200, 53.8, 130, -20, 45)))
def cbore_plate(x, py, z_top):
    return cyl(x, py, 3.4, z_top - 10, z_top + 1).union(cyl(x, py, CB_D, z_top - CB_DEPTH, z_top + 2))
for px, py in PLATE_SCREWS:
    boss = cyl(px, py, LID_BOSS_D, T - PL - LID_BOSS_H, T - PL + 0.01).intersect(tub_env.union(plate))
    if (px, py) == (CX, 84.0):          # A16: 10 dia boss ate 1.0 mm of the OK hole
        boss = boss.cut(bx(px - 10, px + 10, py - 20, 80.6, T - PL - LID_BOSS_H - 1, T))
    plate = plate.union(boss).cut(cbore_plate(px, py, T))

# bezel: window, screen bosses, countersunk screws along the normal
u = cq.Vector(0, math.cos(math.radians(TILT)), math.sin(math.radians(TILT)))
kink_pt = cq.Vector(0, -KINK, T)
def slope_pt(x, s, d):
    return cq.Vector(x, 0, 0) + kink_pt + u * s - nrm * d
board_c_s = SCR_BOTTOM_S + SCR_H / 2
glass_c_s = SCR_BOTTOM_S + SCR_H - GLASS_FROM_TOP - GLASS[1] / 2
def splane(s, d, x=CX):
    return cq.Plane(origin=slope_pt(x, s, d), xDir=(1, 0, 0), normal=nrm)
win_s = glass_c_s + WINDOW_SHIFT
w_in = cq.Workplane(splane(win_s, PL + 0.01)).rect(*WINDOW).val()
w_out = cq.Workplane(splane(win_s, -0.5)).rect(WINDOW[0] + 5, WINDOW[1] + 5).val()
bezel = bezel.cut(cq.Workplane("XY").add(cq.Solid.makeLoft([w_in, w_out])))
bezel = bezel.cut(cq.Workplane(splane(glass_c_s, PL + 0.01)).rect(GLASS[0] + 0.8, GLASS[1] + 0.8).extrude(GLASS_POCKET + 0.01))
glass_keep = cq.Workplane(splane(glass_c_s, PL)).rect(GLASS[0] + 0.8, GLASS[1] + 0.8).extrude(-12)
for hx in (-1, 1):
    for hs in (-1, 1):
        s = board_c_s + hs * (SCR_H / 2 - SCR_HOLE_IN)
        x = CX + hx * (SCR_W / 2 - SCR_HOLE_IN)
        b = cq.Workplane(splane(s, PL - 0.5, x)).circle(2.4).extrude(-(SCR_STANDOFF + 0.5)).cut(glass_keep)
        b = b.cut(cq.Workplane(splane(s, PL + SCR_STANDOFF + 0.1, x)).circle(0.85).extrude(3.8))
        bezel = bezel.union(b)
for px, py in BEZEL_SCREWS:
    zt = ztop(py)
    top_pt = cq.Vector(px, -py, zt)
    boss = cq.Workplane("XY").add(cq.Solid.makeCylinder(LID_BOSS_D / 2, LID_BOSS_H + 0.01, top_pt - nrm * (PL + LID_BOSS_H), nrm))
    bezel = bezel.union(boss.intersect(outer))
    shaft = cq.Solid.makeCylinder(1.7, 14, top_pt - nrm * 12, nrm)
    cb = cq.Solid.makeCylinder(CB_D / 2, CB_DEPTH + 3, top_pt - nrm * CB_DEPTH, nrm)
    bezel = bezel.cut(cq.Workplane("XY").add(shaft).union(cq.Workplane("XY").add(cb)))

# 0.6 mm chamfer on the visible top edges of both plates
for name in ("plate", "bezel"):
    p = globals()[name]
    try:
        top_face = ">Z" if name == "plate" else None
        if name == "plate":
            p = p.edges(cq.selectors.BoxSelector((-20, -200, T - 0.05), (170, 20, T + 0.05))).chamfer(0.6)
        globals()[name] = p
    except Exception:
        print("chamfer skipped on", name)

# =====================================================================
# SMALL PARTS
# =====================================================================

# =====================================================================
# GRIPS (40 deg, root sized to this body)
# =====================================================================
def superellipse(a, b, n, m=72):
    t = np.linspace(0, 2 * np.pi, m, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    return np.stack([a * np.sign(c) * np.abs(c) ** (2 / n), b * np.sign(s) * np.abs(s) ** (2 / n)], 1)

def section(origin, xdir, ydir, a, b, n):
    pts = [cq.Vector(*(origin + p[0] * xdir + p[1] * ydir)) for p in superellipse(a, b, n)]
    return cq.Wire.assembleEdges([cq.Edge.makeSpline(pts, periodic=True)])

def make_grip(xc, root_w, side, drop):
    th, sp = math.radians(drop), math.radians(GRIP_TILT)
    d = np.array([side * math.sin(sp) * math.cos(th), -math.cos(sp) * math.cos(th), -math.sin(th)])
    root_c = np.array([xc, -J, T / 2])
    hx, hz = root_w / 2, T / 2
    X, Z = np.array([1.0, 0, 0]), np.array([0, 0, 1.0])
    secs = [section(root_c, X, Z, hx, hz, 8)]
    STRAIGHT = 6.0
    k_ = 1.0
    prof = [(STRAIGHT, hx, hz - 0.2, 7.0), (12, 19.6, 13.4 * k_, 4.0), (22, 19.0, 13.4, 3.0), (34, 17.8, 13.0, 2.6),
            (GRIP_REACH - 12, 16.0, 12.0, 2.3), (GRIP_REACH - 5, 14.0, 10.5, 2.1),
            (GRIP_REACH - 1.2, 9.0, 7.0, 2.0), (GRIP_REACH + 0.3, 3.0, 2.5, 2.0)]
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
            dd = dir_at(sc)
            xd = np.cross(dd, [0, 0, 1.0]); xd /= np.linalg.norm(xd)
            if xd[0] < 0: xd = -xd
            yd = np.cross(xd, dd); yd /= np.linalg.norm(yd)
            if yd[2] < 0: yd = -yd
            _, a, b, n = prof[k]
            secs.append(section(pos, xd, yd, a, b, n))
            k += 1
    g = cq.Workplane("XY").add(cq.Solid.makeLoft(secs, ruled=False))
    g = g.cut(bx(xc - TAB_W / 2 - FIT, xc + TAB_W / 2 + FIT, J - 0.01, J + TAB_L + FIT, -60, TAB_H + FIT))
    g = g.cut(cyl(xc, J + SCREW_FROM_JOINT, 2.6, TAB_H, TAB_H + 9))
    return g

grip_L = make_grip(tabs[0][0], tabs[0][1], -1, DROP)
grip_R = make_grip(tabs[1][0], tabs[1][1], +1, DROP)

# =====================================================================
# EXPORT
# =====================================================================

# =====================================================================
# A12: engraved notations (were PrusaSlicer emboss on A11, now in the model)
# =====================================================================
# LETTERING  (A13)
# =====================================================================
# The far wall is 2.0 mm thick, so 0.8 mm is as deep as the engraving can
# sensibly go: it leaves 1.2 mm behind each letter and still holds paint.
# Everything here is bold and at least 4 mm tall - 2.3 mm text with a 0.4 mm
# nozzle was one extrusion wide and came out illegible.
ENGRAVE = 0.8

def wall_text(s_, x, z, size):
    """Cut into the OUTER face of the far wall (material at Y < 0, viewer at Y > 0).
    Workplane XZ has normal -Y, so its text reads correctly only from inside the
    tub.  Mirroring about YZ flips it so it reads from outside, where +x runs to
    the left."""
    t = (cq.Workplane("XZ").center(0, z)
         .text(s_, size, ENGRAVE + 0.2, halign="center", valign="center", kind="bold")
         .mirror("YZ"))
    return t.translate((x, 0.2, 0))

FLOOR_CUT = 0.6

def floor_text(s_, x, py, size):
    """Engraved into the interior floor (top at Z = W).  Keep it on open floor:
    close to the back wall the 32 mm wall hides it."""
    return (cq.Workplane("XY").center(x, -py)
            .text(s_, size, FLOOR_CUT + 0.3, halign="center", valign="center", kind="bold")
            .translate((0, 0, W - FLOOR_CUT)))

PLATE_CUT = 0.5

def plate_text(s_, x, py, size, rot=0.0):
    """Engraved into the top of the main plate.  The plate prints face-down, so
    this surface forms against the build plate and holds detail far better than
    the vertical wall - 0.5 mm is plenty here."""
    t = (cq.Workplane("XY")
         .text(s_, size, PLATE_CUT + 0.4, halign="center", valign="center", kind="bold")
         .translate((0, 0, T - PLATE_CUT)))
    if rot:
        t = t.rotate((0, 0, 0), (0, 0, 1), rot)
    return t.translate((x, -py, 0))

# far wall: switch letters up top, connector labels along the bottom.
# The three-line "CHARGER / POWER OFF / BEFORE CONNECTING" is gone - a procedure
# belongs in the checkout document, not moulded into the case, and dropping it
# is what makes room for the rest to be readable.
# The micro-USB opening bottom is at z 6.2 (it spans x 91.0-102.8), and that is
# the binding constraint: ESP32 has to live in the 5.6 mm of wall beneath it.
# CHG has far more room (solid to z 14.6) but shares the size and baseline so
# the two read as a pair rather than as two unrelated labels.
for _s, _x, _z, _sz in [("A",     39.0, 27.0, 5.0),
                        ("B",    101.0, 27.0, 5.0),
                        ("CHG",   62.0,  3.9, 4.2),    # under the USB-C
                        ("ESP32", 96.9,  3.9, 4.2),    # under the micro-USB
                        # A14: +x is the viewer's LEFT, so OFF goes at the higher x.
                        ("OFF",   89.5, 17.2, 4.2),
                        ("ON",    76.5, 17.2, 4.2)]:
    tub = tub.cut(wall_text(_s, _x, _z, _sz))

# main plate: name the two buttons.  Rotated into the 5.2 mm channel between
# each button hole and the left stick hole, which is the only clear space -
# above MENU is the bezel rabbet and below OK is the centre screw boss.
# 3.2 mm put each stroke at about one extrusion width and MENU filled in solid.
# 4.4 takes the strokes to roughly 0.6 mm, which a 0.4 nozzle resolves cleanly.
# The channel is 9.4 mm wide so height was never the limit - length was: the
# screen bezel covers everything above plan y 55, so MENU is nudged 1.5 mm
# toward the grip to buy the room, and still lands beside its own button.
# A16: upright letters stacked down the channel instead of the word rotated.
# Four stacked letters run 13.6 mm against the rotated word's 12.2, and the
# bezel still covers everything above plan y 55, so the size comes down from
# 4.4 to 4.2.  Strokes stay near 0.59 mm, well over one extrusion.
PLATE_TEXT, PLATE_PITCH = 4.2, 3.47

def stacked_text(word, x, y_mid, size, pitch):
    y0 = y_mid - (len(word) - 1) * pitch / 2.0
    out = None
    for i, ch in enumerate(word):
        g = plate_text(ch, x, y0 + i * pitch, size, 0)
        out = g if out is None else out.union(g)
    return out

plate = plate.cut(stacked_text("MENU", 62.0, 62.3, PLATE_TEXT, PLATE_PITCH))
plate = plate.cut(stacked_text("OK",   62.0, 75.0, PLATE_TEXT, PLATE_PITCH))

# floor: which way round the stick breakouts go.  Their four mounting holes are
# symmetric about the board centre in both axes, so the board bolts down 180
# degrees out without resistance - and the stick pivot then lands 3.81 mm from
# where the plate hole expects it.  Mark the connector end.
# Plan y 80 puts it inside the board footprint (52.0-83.8), between the two
# grip-end mounting posts at plan y 77.4 and clear of both in x.  Being hidden
# once the board is down is the point: you read it off the bare floor while
# deciding which way round the board goes.
for _sx, _sy in STICKS:
    tub = tub.cut(floor_text("JP1", _sx, 80.0, 3.5))

tub = tub.cut(floor_text(TUB_REV, 95.0, 25.0, 8.0))

if __name__ == "__main__" and not os.environ.get("A6_NO_EXPORT"):
    import trimesh
    def export_stl(shape, path):
        for tol, ang in [(0.05, 0.1), (0.03, 0.08), (0.04, 0.09), (0.025, 0.07), (0.06, 0.1)]:
            cq.exporters.export(cq.Workplane("XY").add(shape.val().copy()), path, tolerance=tol, angularTolerance=ang)
            m = trimesh.load(path)
            if m.is_watertight and m.is_winding_consistent:
                return
            m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices(); m.merge_vertices()
            if m.is_watertight and m.is_winding_consistent:
                m.export(path); return
        print("WARNING: open STL", path)
    parts = {f"{TUB_REV}_tub": tub, f"{LID_REV}_main_plate": plate, f"{LID_REV}_screen_bezel": bezel,
             "A16_grip_40deg_L": grip_L, "A16_grip_40deg_R": grip_R}
    # slide_ret removed: rocker switch is self-retaining (no separate retainer part)
    for name, p in parts.items():
        v = p.val()
        print(f"{name}: valid {v.isValid()}, solids {len(p.solids().vals())}, vol {v.Volume()/1000:.1f} cm3")
        cq.exporters.export(p, f"{OUT}/{name}.step")
        export_stl(p, f"{OUT}/{name}.stl")
    asm = cq.Assembly()
    for name in (f"{TUB_REV}_tub", f"{LID_REV}_main_plate", f"{LID_REV}_screen_bezel", "A16_grip_40deg_L", "A16_grip_40deg_R"):
        asm.add(parts[name], name=name)
    asm.export(f"{OUT}/A16_assembly.step")
