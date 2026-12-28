# RC controller — state of play

Dec 2, 2026 · @Jim

## Where things stand

The controller works. It links to the car, drives it, and the failsafe stops the motor. Everything below is refinement, not repair.

**Print A16 with the wing fillet switched off.** That gives every change made since A13 and none of the open problems.

| Part | Version | Note |
| --- | --- | --- |
| Tub | A16, fillet off | the only part that changes between A13 and A16 except the two below |
| Main plate | A16 | stick holes 23.5, stacked MENU/OK, OK boss flattened |
| Screen bezel | A16 | notch pulled back to plan y 53.7 |
| Grips L and R | A13 | byte-identical through A16, do not reprint |
| Trigger pod | v7 | unchanged since 29 November |

**What is verified in A16.** Every part builds as a single valid watertight solid. The OK switch pocket is clear to plan y 81.5 and the plate boss to 80.6. The bezel reaches 53.7 against a dome tangent at 54.0. The ADC posts sit at z 8.0 with 6.0 mm of thread. The stick holes are 23.5 at the top face coning to 26.5, with 1.2 to 1.5 mm of clearance round the dome skirt the whole way through.

**What is not done.** The 5 mm comfort fillet on the wing edges, and everything downstream of the distribution board. Both have their own sections below.

## Tub change log

| Ver | Change | Why |
| --- | --- | --- |
| A13 | MENU and OK buttons 2.5 mm toward the grip | clearance to the screen board went 1.15 to 3.65 mm; they had been filed to fit |
| A13 | stick plate holes 0.75 mm toward the far wall | measured eccentricity was 0.50 and 1.00 mm, both the same way |
| A13 | stick holes 29.5 to 23.5, coned to 26.5 underneath | hole was larger than the 26 mm dome; the cone clears the skirt, which is still 24.0 wide at the plate underside |
| A13 | back wall lettering bigger and bolder, 0.8 mm deep | 2.3 mm text was one extrusion wide and illegible; wall is only 2.0 so 1.0 mm depth was not safe |
| A13 | JP1 engraved on the floor under each stick | the breakout's hole pattern is symmetric, so it bolts down 180 degrees out without resistance |
| A14 | SS12F15G5 slide switch replaces the rocker | rocker was labelled backwards and fouled the screen assembly |
| A15 | slide switch mounting pad removed | it threaded correctly but was near-impossible to seat by hand |
| A15 | 9 mm hole through the OK pocket floor | 30 AWG is too limp to fish without pliers and sight of the wire |
| A16 | OK plate boss faced off at plan y 80.6, tub post at 81.6 | the (70,84) screw is only 9 mm from the button; its 10 mm boss ate 1.0 mm of the hole and 2.15 mm of the pocket |
| A16 | MENU and OK restacked as upright letters, 4.2 mm | rotated words read poorly; stacking costs 0.2 mm of size against the bezel edge |
| A16 | bezel notch 52.7 to 53.7 | it was sized for the old 29.5 hole; cannot go entirely, the dome is through the lip by y 54.5 |
| A16 | ADS1115 posts in the right wing | see the joystick section |

**Assembly orders that changed and are easy to forget.** The stick domes go on BEFORE the plate, because a 26 mm dome cannot be fitted through a 23.5 hole from above; the coned holes let the plate lower over them and lift off again. The slide switch bracket goes against the inside of a flat wall, held by two M2 screws from outside into nuts behind.

## Joystick range — solved, not yet built

The sticks railing at about half travel is the ESP32's converter, not the sensors. This overturns what I told you in an earlier session, when I said it was intrinsic to the Hall sticks and worth accepting.

**The measurement that settled it.** On 3.2 V, output against travel: 0, 182, 800, 1300, 1700, 2000, 2500, 2900, 3200 mV from full one way to full the other. It changes monotonically all the way to both endpoints — the sensor never goes flat.

Espressif's own suggested input range at 11/12 dB attenuation is **150 to 2450 mV**, not 0 to 3.3 V. Against a 1700 mV centre that gives:

| Direction | Clips at | Cause |
| --- | --- | --- |
| Positive | \~47% of travel | output passes 2450 mV between the 25+ and 50+ points |
| Negative | \~79% of travel | output falls under 150 mV only in the last quarter |

The asymmetry is the signature, and it matches the symptom.

**Decided fix: an ADS1115 on the existing I2C bus.** 16-bit, linear across the whole range, no dead zone at either end, four single-ended channels for four axes. Shares GPIO 21/22 with the OLED at address 0x48, frees GPIO 34/35/36/39, and at \~215 SPS per channel across four is ample for a 50 Hz link. PGA at +/-4.096 V covers the 3.2 V swing at 125 uV per count.

The alternative — dropping the stick supply to 2.5 V — would take the worst axis from 47% to about 75% for one LDO, but cannot fix the bottom because a ratiometric output goes to 0 V and the converter will not follow it below 150 mV.

**Mounting is in A16.** Right wing, posts at x 112.07 and 134.93 on a hole line at plan y 52, board spanning plan y 49.2 to 66.5, tops at z 8.0, 6.0 mm of M2 thread. A third pad at (123.5, 65) carries no screw — the Adafruit board has both holes on one edge, so it cantilevers, and that pad takes the push when jumpers go on.

**After any of this, re-run the stick calibration.** The stored min and max currently encode the clipped range, so the firmware believes full scale is at 47% travel.

**One correction owed to the wiring chart.** It says "the last few percent of stick travel will read flat" and "the ESP32 reads accurately up to about 3.1 V". Both are wrong; 3.1 V is roughly where it hard-saturates. The same document gives the correct 2450 mV figure in its calibration section.

## Distribution board A

Scoped and specified, blocked on three caliper measurements. Full detail is in two separate documents; this is the state.

**Decided.** A rectangle where the MiniKit sits now, carrying the MiniKit on sockets, the battery divider, the buzzer resistor, the 3.3 V and ground pours, and eight JST-XH connectors. 38 wires become 33, and roughly 30 shared solder joints become crimps. No ICs, nothing needing an assembly service. MiniKit socketed, not soldered. Deliverable is a netlist plus outline plus placement table, not a KiCad project.

**Blocked on.** Three measurements off the MiniKit, because a wrong footprint costs a board and two weeks:

- [ ] Outer pin row to outer pin row, centre to centre across the board
- [ ] Row to row within one side (expected 2.54)
- [ ] First pin to last pin along one row (expected 22.86; catches a nine-pin variant)

Published sources describe these generic D1-mini-format boards as four rows of ten at 2.54 mm pitch with the blocks 25.40 mm apart, but that phrasing is ambiguous by one full pin pitch and the sources describe clones — the same boards that had blank MAC eFuses.

**Two things the board forces that are not obvious.**

Standard 8.5 mm female headers do not fit. They put the WROOM module at z 21.8 against a plate underside of 21.6 — it fouls by 0.2 mm. **Low-profile 5.0 mm sockets** clear it with 3.3 mm to spare.

Either way the back wall has to be reworked. Socketing lifts the MiniKit 6.6 mm, so its micro-USB opening moves from z 6.1–13.1 to roughly 12.7–19.7. That clips the A14 slide switch bracket, which occupies z 18.0–27.0 across x 73.25–92.75, by about 1.9 mm in x. One of them shifts — most likely the switch moves left, where it has 4.35 mm to toggle B. The ESP32 label beneath the port moves up with it, and cannot move until the port does.

## The wing fillet

A 5 mm comfort round-over on the grip-side wing edges, where the hands wrap. The code is in `make_a16.py` behind `WING_FILLET_ON`, currently `False`. Turning it on reproduces both the working part and the defect.

**What works, and is verified.** Valid watertight single solid. Profile tracks a true R5 within 0.1 mm at plan y 57, 70 and 80. 25 steps gives 0.20 mm risers — one layer at 0.2 mm, so the slicer cannot resolve them. Each step is sampled at its lower edge, so the bottom of the radius is full depth rather than truncated the way it was at 9 steps. Run-outs ramp from 0 to full over plan y 42–48 and back over 80–86, so it fades into the square edge instead of ending in a point. It stays off the handle edge at y 87 and off the grip tabs, which stand out to y 103.

**The defect.** The bead that puts material behind the round-over is defined as `plan_inset(W).cut(plan_inset(W + 6.0))`, meaning `outline.buffer(-8)` sets its inner edge. The wing tip is a narrow protrusion and an 8 mm inward buffer collapses it entirely, so there is nothing to subtract and the "6 mm band" becomes the whole wing interior, solid to z 6.8. Probed on the finished tub at plan y 52: cavity at x 112.07, solid at 123.5 and 134.93.

That is also why an ADC post went missing. Not the invalid solid I blamed first.

**The fix.** Stop defining the bead by a deep inward buffer. Derive it from the round-over cutter's own footprint, which is bounded by `WING_FIL` and therefore cannot collapse the wing. A 3.5 mm band would also do — plus the 2 mm wall that is 5.5 mm, just enough under a 5 mm round-over.

**Then verify five things:** valid and watertight; profile against a true R5; wing interior still cavity at z 4.0; both ADC posts present; wall thickness through the bead.

**Three approaches that do not work**, so they are not retried:

1. `.fillet()` aimed at part of the edge. The bottom perimeter is a single 297 mm spline; a box selector matches nothing and it throws.
2. A cutter from `body_solid(d)`. Its offset is a 3D inset that lifts the floor to z = d, so the ring it leaves at low z is the whole interior.
3. Offsetting the bottom face outline with `offset2D`. Builds, but produces a non-manifold tub and the volume goes up.

Also settled: wings only. All the way round would foul the piezo cradle in the left shoulder, and on the back wall a 5 mm round-over reaches z 5.0 where CHG and ESP32 are engraved at z 2.3–5.5.

## Open items

| Item | Needs | Blocks |
| --- | --- | --- |
| Wing fillet | the bead fix above, two builds | nothing |
| Distribution board A | three MiniKit caliper measurements | the back wall rework |
| Back wall rework | board A's socket decision | nothing printable today |
| Slide switch wiring | meter which end terminal closes to common at the OFF (left) end | fitting the switch |
| Firmware doc, failsafe section | one edit | nothing |
| CLAUDE\_car.md | strike "handleWinch() is not called" | nothing |
| Wiring chart | fix the "last few percent" ADC line; add domes-before-the-plate to the build order | nothing |

**The three documentation items have been open for several days.** They are small and they are all cases where a document now says something untrue, which is worse than saying nothing. The wiring chart in particular is the one you build from.

**On the slide switch.** The engraving is fixed in plastic now, so the wiring has to match it rather than the other way round. It is SPDT non-shorting; grounding EN kills the 3.3 V rail; find the end terminal that closes to common with the knob at the OFF end and run EN to that one.

**Not blocking anything, worth knowing.** Three separate ground faults have been found in this build — the MiniKit ground, R2's ground, and a disconnected ground at the Arduino board. All three were hand-made joints. That is the single strongest argument for board A.

## Picking this up again

**Hand over two things and nothing else is needed:** `make_a16.py` and `make_pod7.py`. Those are the only artefacts of this project that cannot be regenerated — they hold every dimension and the reasoning behind each one in comments. They were sent to you on 2 December; keep them somewhere that is not a chat window.

Everything else persists on its own:

| Document | Holds |
| --- | --- |
| Controller wiring chart | GPIO map, wire-by-wire cut list, build order, first power-up, calibration |
| ESP-NOW controller and car firmware | what the firmware does, protocol, per-car settings |
| Car and controller checkout | the bench and field test sequence |
| Controller PCB: scoping two options | why board A rather than the full L-shaped board |
| Distribution board A — design | netlist, connector schedule, BOM, height stack, footprint measurements needed |
| This document | current state and open items |

**A fresh conversation is worth starting.** Not urgent, but this one has run several days and was compacted once, which means some of what I recall about early decisions is reconstructed rather than remembered. That cost real time today: I blamed a missing ADC post on an invalid solid when the evidence for the actual cause had been in front of me two steps earlier.

The natural moment is when you have the three MiniKit measurements. Open a new conversation, attach `make_a16.py`, link this document, and say what you want to do. Reading those two gets anyone current in a few minutes.

**If you want the fillet before then**, that is self-contained: attach `make_a16.py`, point at the fillet section above, and ask for the bead fix. Two builds.
