"""MK1 - drill template for the two antenna-end mounting holes on a MiniKit
that came without them.

Board frame: x across the board (0 at the left edge, USB end toward you),
y along it from the USB-end edge, z up from the board's underside.  The
board is about 31 wide, 38-39.4 long, 1.0 thick; the antenna strip on top is
18 wide and 0.75 proud, the WROOM shield can ends about 31.4 from the USB
edge.

The template sits on top.  Two hooks catch the USB-end edge at the corners
(the end the tub locates from), two side rails centre it, and a cross bar
over the antenna end rests on two pads at the hole spots, with a guide hole
through each.  Hole centres: 35.4 from the USB edge (the tub posts are
3.5 in from the 38.9 pocket's antenna end, board edge at the pocket's USB
end) and 25.1 apart, centred (the posts' spacing).  Guides 2.3 mm for a
2.2 mm drill (M2 clearance).  Print it upside down: cross bar on the bed.
"""
import cadquery as cq, sys
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
BW = 31.25            # gap between the rails: the widest board is 31.15
TH = 1.0              # board
HOLE_Y, HOLE_DX, GUIDE = 35.4, 25.1, 2.3
PAD_D = 5.0
BAR_Y0, BAR_Y1 = 32.5, 41.5          # clear of the shield can, past the longest board
BAR_Z0, BAR_Z1 = TH + 1.0, TH + 4.5  # 1.0 over the board top (antenna strip is 0.75)
RAIL = 2.5
def bx(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
cxm = BW / 2
hx = [cxm - HOLE_DX / 2, cxm + HOLE_DX / 2]
t = bx(-RAIL, BW + RAIL, BAR_Y0, BAR_Y1, BAR_Z0, BAR_Z1)
for xl, xr in ((-RAIL, 0.0), (BW, BW + RAIL)):
    t = t.union(bx(xl, xr, -2.0, BAR_Y1, -0.6, BAR_Z1))               # rails, full length
for x in hx:
    t = t.union(cq.Workplane("XY").circle(PAD_D / 2).extrude(BAR_Z0 - TH + 0.01).translate((x, HOLE_Y, TH)))
# hooks over the USB-end edge, 3.5 in from each corner, board level only
t = t.union(bx(-RAIL, 3.5, -2.0, 0.0, -0.6, TH + 0.6))
t = t.union(bx(BW - 3.5, BW + RAIL, -2.0, 0.0, -0.6, TH + 0.6))
# rails touch the board only near the antenna end: relieve them 0.8 mm
# elsewhere (the reset button sits at the right edge by the USB end)
for xl, xr in ((-0.8, 0.0), (BW, BW + 0.8)):
    t = t.cut(bx(xl, xr, 0.0, 28.0, -1, BAR_Z1 + 1))
for x in hx:
    t = t.cut(cq.Workplane("XY").circle(GUIDE / 2).extrude(20).translate((x, HOLE_Y, -5)))
# label on the top of the bar
t = t.cut(cq.Workplane("XY").workplane(offset=BAR_Z1 - 0.4).center(cxm, (BAR_Y0 + BAR_Y1) / 2)
          .text("MK1", 3.5, 1.0, kind="bold"))
print("valid", t.val().isValid(), "vol %.2f cm3" % (t.val().Volume() / 1000), "holes at x", [round(x, 2) for x in hx], "y", HOLE_Y)
cq.exporters.export(t, f"{OUT}/MK1_minikit_drill_template.stl", tolerance=0.02, angularTolerance=0.1)
