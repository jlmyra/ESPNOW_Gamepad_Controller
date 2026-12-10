"""Trigger pod v15 (v14 + keeper clearance; the body is unchanged).

v7: SPINE 8 -> 14, so the flat between the triggers grows 6 mm and the bays
move 3 mm outboard each (separation 24 -> 30).  BP_X0 and BASE_X1 were defined
by mirroring a fixed coordinate about the bay centre, which moved the switch
twice as far as the bay; they are now bay-relative so the assembly travels
rigidly.  Outboard mounts 44.5 -> 43.5 to keep a web between the screw hole
and the relocated bay wall.  Short bridges over the wire channels hold the
wires captive while they are pulled through into the tub.


v5 (v4 + four tub screws, mirrored stands, longer slots, pivot keepers).

v4: A9's upright, slot-adjustable D2F on a drop-in stand.

Reproduces the A9 shoulder mechanism inside the ovate pod:
  - D2F-01L upright, body 12.8 along Z, lever hinge at the TOP, lever face
    toward the trigger, pins toward the near (oval) wall
  - two M2x10 through the switch's own mounting holes into horizontal
    obround slots in a bracket plate, with captive M2 nuts in tracks behind
    -> +/- SW_ADJ of fore/aft travel = lever preload adjustment
  - the bracket is part of a separate STAND that drops into vertical slots
    in the bay walls; the tub floor traps it.  Adjustment is done on the
    bench with the stand out of the pod.

The hinge must be at the top: during a pull only points BELOW the pivot
swing toward the switch, and the pivot sits near the pod ceiling, so the
pad that presses the lever tip has to live near the pod floor.

Coordinates: x right, plan y down from far edge (3D Y = -y), Z up,
tub floor underside at Z = 0.  Pod hangs below: Z from 0 to -DEPTH."""
import sys, os, math
import cadquery as cq

OUT = sys.argv[1] if len(sys.argv) > 1 else "out_v6"
CX = 70.0

# ── D2F-01L upright (values carried over from A9) ──
D2F_Z, D2F_Y, D2F_X = 12.8, 6.5, 5.8      # length(Z), lever-face→pin-face(Y), thickness(X)
HOLE_D, HOLE_PITCH, HOLE_FROM_BACK = 2.0, 6.5, 1.9   # through the thickness, measured
LEVER_STANDOFF = 3.75      # lever tip → switch face at rest (A9 estimate; the slots absorb it)
LEVER_OVERHANG = 2.0       # lever tip past the body end when pressed flat (A9, measured)
PIN_LEN_SW, PIN_PITCH = 3.5, 5.08
SW_ADJ = 1.6               # switch slides +/- this far about Y_SW_CEN
BRKT_T = 4.0
NUT_AF, NUT_T = 4.0, 1.6

# ── pod envelope ──
HALF_W = 30.1
X0, X1 = CX - HALF_W, CX + HALF_W
Y0, Y1 = 57.9, 86.8
WALL, FLOOR = 2.0, 0.8
Y_IN = Y0 + WALL                       # 59.9
DEPTH = 18.0                           # +1 over v3: the upright switch needs the height
ZF = -DEPTH + FLOOR                    # -17.2  inner floor
SPINE, TRIG_W, RIB = 14.0, 15.6, 2.0   # v7: was 8.0
XB1_L = CX - SPINE / 2                 # 66.0
XB0_L = XB1_L - TRIG_W - 0.5           # 49.4
BAY_NEAR = 79.7
TONGUE = 0.8

PIV_Y, PIV_Z, PIV_R = Y_IN + 2.7, -2.5, 2.2      # 62.6, -2.5
FACE_Z0, FACE_Z1, FACE_PROUD, FACE_CROWN = -11.8, -0.5, 2.0, 3.0
SILL_Z = -14.6

# ── switch placement ──
SW_ZB = -14.5                          # body bottom  (top at -1.7, 1.7 under the tub floor)
SW_ZT = SW_ZB + D2F_Z
SW_ZC = SW_ZB + D2F_Z / 2              # -8.1
HOLE_ZS = [SW_ZC - HOLE_PITCH / 2, SW_ZC + HOLE_PITCH / 2]
# Fore/aft scheme.  Y_PAD and the stop are fixed; the slot runs from the most
# forward position the stop allows (so no setting can crush the lever) rearward
# until the pins would foul the near wall.
Y_PAD_REST = 64.25                     # pad back face at rest
Y_SW_FWD   = 66.2                      # forward slot end: switch face 1.0 proud of the stand front
Y_SW_CEN   = Y_SW_FWD + SW_ADJ         # 68.4  slot centre
Y_SW = 67.4                            # modelled/recommended build position (stop still protects the lever)
HOLE_Y = Y_SW_CEN + D2F_Y - HOLE_FROM_BACK   # 73.0
BAYC = (XB0_L + XB1_L) / 2             # bay centre
BP_X0 = XB0_L + 1.2                    # bracket plate, OUTER side of the bay.
                                       # v7: bay-relative.  Was 2*BAYC-64.8, which
                                       # moved the plate 2 mm per 1 mm of bay travel.
BP_X1 = BP_X0 + BRKT_T
SW_X0 = BP_X1                          # switch sits against the plate's +X face, toward the spine
SW_X1 = SW_X0 + D2F_X
SW_XC = (SW_X0 + SW_X1) / 2

# ── trigger pad (A9 proportions) ──
Y_PAD  = Y_PAD_REST                    # lever tip at rest sits 0.6 behind it = preload
PAD_Z0 = SW_ZB - LEVER_OVERHANG - 0.2  # -16.7
PAD_Z1 = SW_ZB - 0.2                   # -14.7
PAD_HW = 2.3

# ── stand ──
BASE_Y0 = 67.2                         # stand front face = the full-pull stop
BASE_X1 = XB1_L - 2.1                  # v7: bay-relative (was 2*BAYC-52.0)
BW_Y0, BW_Y1 = 76.2, 78.2              # back wall (tongues into the bay-wall slots)
NOTCH_X0, NOTCH_X1 = SW_X0 + 0.2, SW_X1 + 0.4    # lever swings through the base here
NOTCH_Y1 = 70.2

# travel to the stop, and the angle it happens at
_dy, _dz = Y_PAD - PIV_Y, (PAD_Z0 + PAD_Z1) / 2 - PIV_Z
def pad_dy(deg):
    t = math.radians(deg)
    return _dy * (math.cos(t) - 1) - _dz * math.sin(t)
def solve_stop():
    lo, hi = 0.0, 30.0
    for _ in range(60):
        m = (lo + hi) / 2
        if pad_dy(m) < BASE_Y0 - Y_PAD: lo = m
        else: hi = m
    return lo
TRAVEL_DEG = solve_stop()

MOUNT = [(CX, 83.3), (CX, 66.0), (43.5, 68.9), (2 * CX - 43.5, 68.9)]   # v7: 44.5 -> 43.5
WIRE_HOLE = (CX, Y0 + WALL + 1.0, 5.0)
WIRE2 = (CX, 76.0, 5.0)
NEAR_EDGE = 86.9
PIN_HEAD, PIN_LEN = 2.0, 20.0

def bx(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1-x0, y1-y0, z1-z0, centered=False).translate((x0, -y1, z0))
def zcyl(x, y, d, z0, z1):
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(d/2, z1-z0, cq.Vector(x, -y, z0), cq.Vector(0,0,1)))
def xcyl(y, z, d, x0, x1):
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(d/2, x1-x0, cq.Vector(x0, -y, z), cq.Vector(1,0,0)))
def mirror(s):
    return s.mirror("YZ", (CX, 0, 0))

# ── pod shell ──
def make_shell():
    yf, yn = -Y0, -Y1
    yc = yn + 12.0
    sh = (cq.Workplane("XY").moveTo(X0, yf).lineTo(X1, yf).lineTo(X1, yc)
          .threePointArc((CX, yn), (X0, yc)).close().extrude(-DEPTH))
    for cx_ in (X0, X1):
        try:
            sh = (sh.edges("|Z").edges(cq.selectors.BoxSelector(
                (cx_-0.1, yf-0.1, -DEPTH-1), (cx_+0.1, yf+0.1, 1))).fillet(3.0))
        except Exception: pass
    try: sh = sh.faces("<Z").edges().chamfer(0.8)
    except Exception: pass
    return sh

body = make_shell()
pod = body
px0_L, px1_L = XB0_L + 0.25, XB1_L - 0.25
holes_L = []
holes_L.append(bx(XB0_L, XB1_L, Y_IN, BAY_NEAR, ZF, 1))                       # bay
holes_L.append(bx(px0_L - 0.3, px1_L + 0.3, Y0 - 1, Y_IN + 0.5, SILL_Z, 1))   # face opening
holes_L.append(bx(XB0_L - TONGUE - 0.15, XB1_L + TONGUE + 0.15,               # stand slot
                  BW_Y0 - 0.15, BW_Y1 + 0.15, ZF, 1))
pin_x0_L = XB0_L - RIB - PIN_HEAD                                             # pivot pin slots
holes_L.append(bx(XB0_L - RIB - 0.01, XB0_L + 0.01, PIV_Y-1.05, PIV_Y+1.05, PIV_Z-1.05, 1))
holes_L.append(bx(pin_x0_L - 0.2, XB0_L - RIB, PIV_Y-2.2, PIV_Y+2.2, PIV_Z-2.2, 1))
holes_L.append(bx(XB1_L - 0.01, min(pin_x0_L + PIN_HEAD + PIN_LEN + 0.1, CX + 0.01),
                  PIV_Y-1.05, PIV_Y+1.05, PIV_Z-1.05, 1))
holes_L.append(bx(XB1_L - 0.01, CX + 0.01, 74.2, 78.5, -4.5, 1))              # wire notch
holes_L.append(bx(XB1_L - 0.01, XB1_L + 1.9, PIV_Y - 1.9, PIV_Y + 1.9, -0.8, 1))  # recess for the inner keeper cap
for h in holes_L + [mirror(h) for h in holes_L]:
    pod = pod.cut(h)
# ── wire channel behind the stand: removed at v13 ──────────────────────────
# v6 relieved the pod's near wall out to plan y 82.0 because the gap from the
# stand's back wall (78.2) to BAY_NEAR (79.7) was only 1.5 mm, and wires were
# expected to pass behind the stand.  They do not: the switch pins sit at about
# plan y 74, in FRONT of that back wall, and the bay itself has room, so the
# wires run inboard to the spine through the wire notch and never go behind.
#
# Removing the relief puts the near wall back to its full 3.2-6.9 mm.  That
# also retires the thin-skin problem outright rather than relocating it - v12
# had to start the channel at x 54 because the arc left only 0.40 mm of outer
# skin at x 51, and with no channel there is nothing to leave a skin beside.

pod = pod.cut(bx(CX - 2.6, CX + 2.6, 74.2, 79.5, -6.0, 1))


# ── wire retaining clips: removed at v12 ───────────────────────────────────
# v7 added 1.2 mm bridges over the wire channel so a wire threaded under one
# stayed put while the loom was pulled up into the tub.  They were the worst
# overhangs on the part - and not because 3 mm is a hard bridge, but because
# they were never bridges at all: the channel's near edge overlapped the bay,
# so each clip was anchored on one side only and cantilevered 2.6 mm into open
# air.  A 1.2 mm thick clip over that span slopes 25 deg from horizontal.
#
# They are gone rather than fixed.  Their whole job was holding wires during a
# pull-through, and since the connector moved into the pod nothing is pulled
# through any more - both pigtails are fixed at both ends.  The channel still
# guides the wire; it just no longer roofs it.
for (mx, my) in MOUNT:
    pod = pod.cut(zcyl(mx, my, 3.4, -DEPTH-1, 1))
    pod = pod.cut(zcyl(mx, my, 6.0, -DEPTH-1, -DEPTH + 5.0))
pod = pod.cut(zcyl(*WIRE_HOLE[:2], WIRE_HOLE[2], ZF + 2, 1))
pod = pod.cut(zcyl(*WIRE2[:2], WIRE2[2], -8.0, 1))

# ── v9: connector pocket ────────────────────────────────────────────────────
# Soldered in, the pod is not serviceable: the wires cannot be freed without
# unsoldering them in the tub.  A connector housing will not pass the 5 mm
# floor hole - but it does not have to.  Put the MATED PAIR in the pod and
# nothing crosses the floor when you unplug: the tub half stays as a pigtail
# through the hole, the pod half stays here, and the pod lifts away once its
# four M3 are out.  Only bare crimped terminals go through the hole, once, at
# first build, and they are about 1.5 mm across.  The shell is open-topped and
# bolts against the tub floor, so unbolting the pod exposes the connector with
# nothing else to remove.
#
# v8 sized this for ONE housing and was wrong: a mated pair is roughly double
# in the mating direction.  Grown against every keep-out - both M3 mounts and
# their counterbores, the pivot slots, the keeper recesses, WIRE_HOLE, both
# bays and the outer skin - the spine will take 14.0 x 13.5 x 12.  This uses
# 12 x 11 x 7 of that, which clears any 3-circuit pair up to about 11 mm
# mated, so the pod can be printed before the connector is chosen.  Note that
# JST SM, the family a search for "wire to wire" leads to, is about 18 mm
# mated and will NOT fit.
#
# Three conductors, not four: the two switch grounds tie together in the pod.
# That is free electrically - each switch passes about 70 uA through the
# ESP32's pull-up - and halves the ground joints, which have been this build's
# recurring failure.
#
# Cut LAST, after the retaining clips are unioned: the clips over the wire
# notch fall inside this pocket and would otherwise be added back as bridges
# across it.  The clips behind the stand are in the bays and are untouched.
# No bridge of its own - the tub floor closes the pocket when the pod is
# bolted up, so the connector is captive without one.
# v14: enlarged, checked against the whole assembly rather than the body alone -
# both stands, both triggers at rest and fully pulled, the switch at both ends
# of its slide, and the keepers.  1392 -> 2264 mm3.
#  - CONN_POCKET  main volume, now to z -12: 1 mm above the M3 counterbore
#                 ceilings at -13, which sit under its front and rear ends.
#  - CONN_WELL    between those counterbores, down to -16 for a 2 mm floor.
#                 Room for wire slack, not for the connector.
#  - CONN_LOBE    opens the 1 mm bay wall at plan y 69-74.5 into the strip
#                 between the stand's inner end (x 60.9) and the bay wall,
#                 where the switch wires already run.  Widens that band to
#                 16.2 mm; stops 1.15 mm short of the stand.
#  - SLOT_KEEP    carved back out.  The stand's back-wall tongues sit in slots
#                 reaching x 63.95 into the spine, and v9-v13 put the pocket
#                 edge at 64.0 - a 0.05 mm wall, checked against the bay at
#                 63.0 but never against the slot.  This band narrows to 10 mm
#                 to keep 1.0 mm round each slot.
CONN_POCKET = (64.0, 76.0, 69.0, 80.6, -12.0)    # x0, x1, y0, y1, z0
CONN_WELL   = (64.0, 76.0, 70.0, 79.3, -16.0)
CONN_LOBE   = (61.9, 64.0, 69.0, 74.5, -12.0)    # left; mirrored
SLOT_KEEP   = (60.0, 64.95, 75.05, 79.35)        # left; mirrored
_pk = bx(*CONN_POCKET, 1).union(bx(*CONN_WELL, 1))
_lb = bx(*CONN_LOBE, 1);       _pk = _pk.union(_lb).union(mirror(_lb))
_sk = bx(*SLOT_KEEP, -20, 2);  _pk = _pk.cut(_sk).cut(mirror(_sk))
pod = pod.cut(_pk)

# ── v10: enlarged keeper flanges, and the recesses they bed into ────────────
# Depth is -KEEP_Z (-1.45, the top of the pivot screw); it is written out here
# because the keeper block that names KEEP_T comes further down the file.
#
# Every edge keeps at least 1.0 mm of material to the nearest feature.  v10's
# first cut did not: it left 1.30 mm to the pod's outer surface, 0.50 mm to the
# M3 bore at (43.5, 68.9) and 0.50 mm to WIRE_HOLE, all as a lip only 1.45 mm
# tall - printable in theory, ragged in practice, and bought for area the parts
# did not need.  The one deliberate exception is the rib edge at x 46.85,
# effectively flush with the bay: the old tongue already went there.
KEEP_OUT_FL = (42.0,  46.85, 59.8, 66.2)   # outer flange / recess
KEEP_IN_FL  = (62.99, 66.50, 59.8, 68.0)   # inner flange / recess
for _fl in (KEEP_OUT_FL, KEEP_IN_FL):
    _rec = bx(*_fl, -1.45, 1)
    pod = pod.cut(_rec).cut(mirror(_rec))   # BOTH bays: v10 cut only the left

# ── stand (one part, two needed) ──
def stand():
    s = bx(XB0_L - TONGUE, XB1_L + TONGUE, BW_Y0, BW_Y1, ZF, 0)          # back wall + tongues
    s = s.cut(bx(SW_XC - 3.5, SW_XC + 3.5, BW_Y0 - 1, BW_Y1 + 1, -13.6, 0.01))  # pins / wires:
    # v6: open to the top and 7.0 wide (was closed at -2.4, 5.2 wide).  The top
    # terminal sits near Z -3.0, so a solder blob had only 0.6 mm of room and the
    # tab had to be bent.  Open-topped also lets the loom drop in instead of thread.
    s = s.union(bx(BP_X0, BP_X1, BASE_Y0, BW_Y0, ZF, 0))                 # bracket plate
    s = s.union(bx(BP_X0, BASE_X1, BASE_Y0, BW_Y0, ZF, SW_ZB))           # base / switch ledge
    s = s.cut(bx(NOTCH_X0, NOTCH_X1, BASE_Y0 - 1, NOTCH_Y1, ZF - 1, SW_ZB + 0.01))  # lever swing
    for hz in HOLE_ZS:
        s = s.cut(cq.Workplane("YZ").workplane(offset=BP_X0 - 1).center(-HOLE_Y, hz)
                  .slot2D(2*SW_ADJ + 2.3, 2.3, 0).extrude(BRKT_T + 2))   # adjustment slot
        s = s.cut(bx(BP_X0 - 0.1, BP_X0 + NUT_T + 0.3,                   # captive-nut track (outer face)
                     HOLE_Y - SW_ADJ - 2.45, min(HOLE_Y + SW_ADJ + 2.45, BW_Y0),
                     hz - NUT_AF/2 - 0.15, hz + NUT_AF/2 + 0.15))
    try: s = s.edges(cq.selectors.BoxSelector((BP_X0-1, -BASE_Y0-0.2, SW_ZB-0.2),
                                              (BASE_X1+1, -BASE_Y0+0.2, SW_ZB+0.2))).chamfer(0.6)
    except Exception: pass
    return s
stand_L = stand()
stand_R = mirror(stand_L)

# ── pivot keepers: fill the open slot above the pivot screw so it cannot lift ──
# v10: enlarged in PLAN.  v9's were 4.05 x 4.20 and 1.75 x 3.60 - too small to
# pick up without tweezers, and easy to lose once dropped.
#
# They cannot get THICKER.  The outer wing has 0.10 mm of air over the M2 head
# (3.8 dia on centre z -2.5 reaches -0.60) and both tongues sit directly on the
# pin, which fills the slot from -3.55 up to KEEP_Z.  The top face is the one
# that beds against the tub floor, so nothing may stand proud of it either.
#
# But they can get much WIDER.  The pod's top face around each slot is solid in
# every direction the keeper was not using, so each keeper becomes a shallow
# flange bedded into a recess cut to match - about five times the plan area,
# with no change to what the part actually does.  Both flanges are KEEP_T deep,
# so one slab serves as flange and tongue together.
KEEP_Z = PIV_Z + 1.05                       # just above a 2 mm screw
KEEP_T = -KEEP_Z                            # 1.45: flange depth = tongue depth
RX0, RX1 = XB0_L - RIB, XB0_L               # rib slot

# KEEP_OUT_FL and KEEP_IN_FL are set above, beside the recesses they must match.
KEEP_OUT_THIN = (42.6, 45.00, 60.3, 64.9)   # 0.5 thick here: the M2 head is beneath

# v15: clearance.  v10-v14 cut each keeper to EXACTLY its recess - sharing the
# constants kept them from drifting apart, but it also deleted the 0.02-0.1 mm
# clearances the v9 keepers had, and the fit check only tested for overlap,
# which a part the same size as its hole passes.  They would not go in.
# Shrunk 0.2 mm per side for FDM and the first-layer flare, and 0.1 mm lower so
# the top sits below the face that beds against the tub instead of flush.
KEEP_CLR, KEEP_TOP = 0.20, -0.10
def _inset(fl, c): return (fl[0] + c, fl[1] - c, fl[2] + c, fl[3] - c)
def keeper_outer():
    k = bx(*_inset(KEEP_OUT_FL, KEEP_CLR), -KEEP_T, KEEP_TOP)
    return k.cut(bx(*KEEP_OUT_THIN, -KEEP_T, -0.5))   # relief for the screw head
def keeper_inner():
    return bx(*_inset(KEEP_IN_FL, KEEP_CLR), -KEEP_T, KEEP_TOP)
keep_out, keep_in = keeper_outer(), keeper_inner()

# ── trigger ──
def trigger():
    px0, px1 = px0_L, px1_L
    ye, yc_face = Y0 - FACE_PROUD, Y0 - FACE_CROWN
    xm = (px0 + px1) / 2
    face = (cq.Workplane("XY").workplane(offset=FACE_Z0)
            .moveTo(px0, -(Y_IN + 0.3)).lineTo(px0, -ye)
            .threePointArc((xm, -yc_face), (px1, -ye))
            .lineTo(px1, -(Y_IN + 0.3)).close().extrude(FACE_Z1 - FACE_Z0))
    try:
        face = face.edges(cq.selectors.BoxSelector(
            (px0-1, -ye-0.05, -40), (px1+1, -yc_face+0.5, 5))).fillet(1.0)
    except Exception: print("face fillet failed")
    t = face
    t = t.union(bx(px0, px1, Y_IN + 0.2, Y_IN + 1.6, PAD_Z0, FACE_Z1))        # leg / back plate
    t = t.union(xcyl(PIV_Y, PIV_Z, 2*PIV_R, px0, px1))                        # pivot barrel
    t = t.union(bx(px0, px1, Y_IN + 0.2, PIV_Y, PIV_Z - PIV_R, PIV_Z + PIV_R))# web to barrel
    t = t.union(bx(px0, px1, Y_IN + 1.6, Y_PAD, PAD_Z0, PAD_Z1))              # pad + stop shoulders
    t = t.union(bx(px0, px1, Y_IN, Y_IN + 0.2, -16.4, -15.0))                 # rest stop on far wall
    t = t.cut(xcyl(PIV_Y, PIV_Z, 2.2, px0 - 1, px1 + 1))                      # pivot bore
    return t
trig_L = trigger()
trig_R = mirror(trig_L)

def pull(s, deg):
    return s.rotate((0, -PIV_Y, PIV_Z), (1, -PIV_Y, PIV_Z), -deg)

def switch_dummy(y_sw=Y_SW, pressed=0.0):
    """Body + pins + lever, lever hinge at the top.  pressed = tip travel (mm)."""
    s = bx(SW_X0, SW_X1, y_sw, y_sw + D2F_Y, SW_ZB, SW_ZT)
    for dz in (-PIN_PITCH, 0, PIN_PITCH):
        s = s.union(bx(SW_XC - 0.45, SW_XC + 0.45, y_sw + D2F_Y, y_sw + D2F_Y + PIN_LEN_SW,
                       SW_ZC + dz - 0.3, SW_ZC + dz + 0.3))
    gap = max(LEVER_STANDOFF - pressed, 0.0)
    lev = bx(SW_XC - 1.5, SW_XC + 1.5, y_sw - 0.3, y_sw, SW_ZB - LEVER_OVERHANG, SW_ZT)
    ang = math.degrees(math.atan2(gap, SW_ZT - (SW_ZB - LEVER_OVERHANG)))
    return s.union(lev.rotate((0, -y_sw, SW_ZT), (1, -y_sw, SW_ZT), ang))

guide = (bx(CX-29.5, CX+29.5, 54.0, NEAR_EDGE, -1.6, 0)
         .union(bx(CX-29.5, CX+29.5, NEAR_EDGE, NEAR_EDGE + 2.0, -1.6, 4.0)))
for (mx, my) in MOUNT + [WIRE_HOLE[:2], WIRE2[:2]]:
    guide = guide.cut(zcyl(mx, my, 2.6, -3, 6))
guide = guide.cut(bx(CX-0.4, CX+0.4, NEAR_EDGE-2.5, NEAR_EDGE+3, -1.7, -1.0))

if __name__ == "__main__" and not os.environ.get("POD_NO_EXPORT"):
    import trimesh
    os.makedirs(OUT, exist_ok=True)
    print(f"DEPTH={DEPTH}  stop at {TRAVEL_DEG:.2f} deg  pad travel {pad_dy(TRAVEL_DEG):.2f} mm "
          f"(A9 = 2.97)  lever standoff {LEVER_STANDOFF}")
    parts = {"TPOD15_body": pod, "TPOD15_trigger_L": trig_L, "TPOD15_trigger_R": trig_R,
             "TPOD15_stand_L": stand_L, "TPOD15_stand_R": stand_R,
             "TPOD15_keeper_outer_print2": keep_out, "TPOD15_keeper_inner_print2": keep_in,
             "TPOD15_drill_guide_4hole": guide}
    for n, p in parts.items():
        ok = False
        for tol, ang in ((0.005, 0.02), (0.01, 0.03), (0.02, 0.05), (0.05, 0.1)):
            cq.exporters.export(p, f"{OUT}/{n}.stl", tolerance=tol, angularTolerance=ang)
            if trimesh.load(f"{OUT}/{n}.stl").is_watertight: ok = True; break
        cq.exporters.export(p, f"{OUT}/{n}.step")
        b = p.val().BoundingBox()
        print(f"{n}: valid={p.val().isValid()} solids={len(p.solids().vals())} watertight={ok} "
              f"size=({b.xlen:.1f} x {b.ylen:.1f} x {b.zlen:.1f})")
    asm = cq.Assembly()
    for n, p in (("pod", pod), ("trigger_L", trig_L), ("trigger_R", trig_R),
                 ("stand_L", stand_L), ("stand_R", stand_R), ("keep_o", keep_out), ("keep_i", keep_in), ("keep_o2", mirror(keep_out)), ("keep_i2", mirror(keep_in)),
                 ("switch_L", switch_dummy()), ("switch_R", mirror(switch_dummy()))):
        asm.add(p, name=n)
    asm.export(f"{OUT}/TPOD15_assembly.step")
    print("Assembly exported.")
