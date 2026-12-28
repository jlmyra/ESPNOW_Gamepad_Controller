# Project Instructions for Claude Code

## Project Overview

ESP32 transmitters using ESP-NOW. Two generations live here: the original
MultiWii drone transmitters, and the gamepad controller that drives the RC cars and is meant
to fly the MiniKit drone (see *Flying the drone*).

- **Board:** ESP32 MH-ET LIVE MiniKit (or any ESP32 with ADC1 pins)
- **Framework:** Arduino (ESP32 Core 3.0.7+)
- **Protocol:** ESP-NOW (bi-directional)
- **License:** GPL

## Transmitter Variants

Each lives in its own repository; only the gamepad is in this one.

| Variant | Repository | Use Case |
|---------|-----------|----------|
| Standard | `NEW_FPV_Transmitter_Code_ESP32_ESPNOW` | Spring-return joysticks, drone |
| No-Spring | `Transmitter_ESP32_No_Spring_Joy` | No-spring throttle (linear mapping, EMA smoothing) |
| **Gamepad** | **`ESPNOW_Gamepad_Controller` — this repo** | 3D-printed gamepad, drives the RC cars; drone receiver written, not yet flown |
| Bench tool | `Controller_Bench/`, inside this repo | Divider calibration for the gamepad. Stick calibration and hardware checkout now live in the firmware's own menu |

The gamepad sends the same 7-byte packet to cars and drone. There is no drone
profile in this firmware and none is needed: the drone does the translating.

## Repository layout

The repository root **is** the Arduino sketch folder: `ESPNOW_Gamepad_Controller.ino`
sits at the top level and the folder name matches it, which is what the IDE
requires. Everything else hangs off that.

```
ESPNOW_Gamepad_Controller/
├── ESPNOW_Gamepad_Controller.ino   firmware, every controller (tilt included)
├── Controller_Config.h             authoritative pin map
├── ESPNOW_Packets.h                byte-identical with the car repo
├── Controller_Bench/               divider-calibration sketch
├── cad/                            shared: make_grip_g2.py, make_pod7.py,
│   │                               make_stand.py, make_mk_drill.py
│   ├── original_tub/               make_a16.py (A19 tub, L2 lids), make_jig.py (J5)
│   └── narrow_tub/                 make_a24.py (A24 tub, shelf, L3 lids), make_jig24.py (J10)
├── docs/                           notes, wiring chart, diagrams/*.svg
├── print/                          .3mf projects for the narrow controller, in git
├── geometry/                       original_tub/, narrow_tub/, trigger_pod/ — gitignored
└── archive/                        superseded scripts and parts — gitignored
```

**Two tubs, kept side by side (20 Dec 2026).** `cad/original_tub/` holds the
wide A19 tub; `cad/narrow_tub/` holds the narrow A24 tub (110 shoulders / 127
handle edge). `make_a24.py` descends from a copy of `make_a16.py` and is its
own file - a change to one tub does not reach the other. Shared parts stay in
`cad/`. Only the latest version of each part is kept; superseded scripts and
geometry are in `archive/` (gitignored). `make_grip_g2.py` builds grips for
either tub: with no `G2_CONSTS` it imports `original_tub/make_a16.py`; for the
narrow tub point `G2_CONSTS` at the `consts_A24.json` that `make_a24.py` writes
(it carries the tabs, roots, the tub's edge at the joint and no-skirt).

**Narrow tub layout (A24).** GY-521 flat on the left-wing floor, turned 90
degrees, header toward the stick (boards may need a corner filed where they meet
the wall and corner post). ADS1115 on edge against the right wall: pads 1.5 mm
off the wall at both holes and one behind the centre; M2x4 into the upper pad;
the right corner lid post traps the lower end, its face relieved above the
board's bottom 4.5 mm so it presses only round the hole (VDD end toward the
handle - the resistor row runs to 1.6 mm from that end). Lid screws: joint
screws at (26.5, 53) and (113.5, 53) through the plate and a locally thinned
(1.0) bezel tongue, corners at (12.2, 83) and (123.08, 82.73), centre (70, 84).
Stick-dome rule: nothing above z 10.5 within 14 mm of a stick axis.

- **Breadboard shelf over the battery** (`A24_shelf`, underside z 12.7). One M2x6
  at (48.8, 8.6) in front; two tongues through windows in the hook bar behind.
  Slide 2 mm toward the left toggle to free it. Takes 20 mm wide perfboard, 8 x 6
  holes, front edge under a lip, two screws through the back row 16.0 from the
  front edge and 17.7 apart. **M2x4 only: the battery is under it.** Wires leave
  between the hooks. About 1 mm between them and the back of the screen.
- **Piezo** (12.4 dia x 7.0 high) drops in port-down over the floor grille in the
  right wing; `A23_buzzer_clip`, a ring on one post at (112, 82.4), holds its rim.
- **Hook bar and right joint post are braced for a reason:** see *Printed-part
  lessons*. Wires on the right of that post go over its web, not along the floor.

**How it got there (A20 to A24, 24-27 Dec 2026).** A20 hung the breadboard on the
piezo's pins in the right wing; it worked loose and sat under the right stick's
dome. A21 moved it to the shelf. A22 rebuilt the shelf's hooks, A23 replaced a
piezo lip that could not be assembled, A24 braced the right joint post. A
controller has been built with the revised parts (27 Dec 2026) and everything fitted.

**Printed-part lessons, all learnt the hard way here:**
- Two 1.6 x 2 mm legs in tension across the layers delaminate at first use. Make
  hooks windows in a long bar that rises from the floor.
- A free-standing 7 mm post 19 mm tall shears off the floor. Flare its foot and
  web it to a wall. Print tubs with at least 4 walls.
- A fixed lip opposite a post as tall as the part cannot be assembled. Check the
  path a part takes going in, not only that it fits once there.
- Check a layout against photos of a wired controller. The boards left room; the
  wires did not.

**Version the generator, not the generated.** Every printed part comes from a
script in `cad/`: `make_a16.py` builds the tub, A16 grips, main plate and
bezel, `make_grip_g2.py` the G2 grips, `make_jig.py` the assembly platform,
`make_pod7.py` the trigger pod (TPOD15 now; the file name is historical) and
`make_stand.py` the four-controller table stand.
`.gitignore` excludes `geometry/`, `*.stl` and `*.step`, because those are
output and are rebuilt by running the script.

**The tub carries its own revision; the rest of the family does not.** `TUB_REV`
in `make_a16.py` feeds both the engraving in the tub floor and the tub's export
name, so bumping that one constant is the whole job. Only the tub has moved
since A16 — the plate, bezel and grips are unchanged and keep that name — so do
not collapse it into a single family-wide constant. In `make_a24.py` the lids,
shelf and clip have their own (`LID_REV`, `SHELF_REV`, `CLIP_REV`). Note that the mark was a
hardcoded string through A17 and A18, so tubs printed from those revisions are
engraved `A16`.

**Grips come in two versions; the tub takes either.** Both slide onto the same
22 × 8 × 16 mm floor tab and use the same screw.
- `A16_grip_40deg_L/R` (in `make_a16.py`): the tab pocket is cut clean through
  the bottom of the grip, leaving a notch under the middle finger, and the root
  sits ~0.8 mm inside the tub's outer edge.
- `G2_grip_40deg_L/R` (`make_grip_g2.py`, imports `make_a16.py`): the pocket
  has a floor, with a 6.6 mm hole to reach the screw; an underside fairing runs
  from 11 mm deep at the grip face back onto the tub floor, ending 22 mm from the
  grip face (plan y 81.7) at 0.8 mm thick and 0.1 mm under the floor; the root's
  outer edge sits on the tub's measured edge (`TUB_OUT_X` 3.53). The A16 loft's
  own ~1 mm waist 2-6 mm out is deliberately left: holding the root section
  longer made the loft bulge on the inner side. Print standing on the root as
  before - the fairing tip is now the lowest face (use "place on face"), with
  the root 5.3 mm up on supports, and a brim. Volume booleans between two
  spline lofts failed silently here (union smaller than either part); check a
  union's volume before trusting it.
- Controller #1 keeps its A16 grips. Swapping to G2 is two screws and fully
  reversible, but do not change #1 without asking.

**The stand (`make_stand.py`, ST1)** holds four controllers upright on their
handle edges, sticks facing front, in a row at 61 mm pitch; 100 × 235 × 80 mm,
one print on the Core One. Cradle 43.6 mm (body 42.6 at the handle edge + 0.5
per side); 5 mm front lip on the panel (below the OK button and stick holes),
18 mm back lip on the pod, 18 mm wide so it clears the next controller's caps;
floor 62 mm up so the handle tips hang 10 mm above the table. Stick caps are not
in the CAD: modelled as 24 mm dia, 13.65 mm proud (56.25 overall, measured);
the back lip clears caps up to 28 mm. Checked against four full controllers
(both grip versions): no overlaps. Printed and in use (15 Dec 2026): it holds
four controllers as designed. Print at low infill (5-8 % gyroid). `HOLLOW = True`
builds ST2, a 4 mm-walled hollow spine; it saved only ~10 % filament and printed
slower, so ST1 stays the default.

**The `.3mf` project files are the exception, and they are not reproducible.**
They carry plate layout, orientation, supports and slicer settings for the Core
One — none of which exists in a CadQuery script. Since 28 Dec 2026 the narrow
controller's are in git, in `print/` (see its README). After changing a part, save
its project there again. The original tub's `.3mf` files are still only in the
gitignored `geometry/`: do not delete them when pruning STLs. `.bgcode` stays out
of git and goes on a GitHub release (tag `narrow-A24`, which also has the STLs).
Keep the A24 tub at 4 perimeters or more.

Firmware and hardware share one repository on purpose: the pin map in
`Controller_Config.h` and the hole positions in the tub scripts
(`cad/original_tub/make_a16.py`, `cad/narrow_tub/make_a24.py`) have to agree,
and splitting them is how they drift apart.

**The car is a separate repository, `RC_Car_Brushless_Motor`, and its live
branch is `esp-now`, not `main`.** `main` there is still the pre-ESP-NOW PS3
version. The car sources live in its `RC_Vehicle_Brushless_Motor/` subfolder.

## Relationship to Flight Controller

The drone transmitters target the MultiWii ESP32 drone:
`../NEW_FPV_DRONE_Code-MultiWII_ESP32/MultiWii_Drone_FLT_CNTL_ESP32-ESPNOW/`

**Do not fly that firmware with this controller.** Its `ESP_NOW_RX.cpp` maps the
throttle inverted, goes to full throttle with both AUX channels high when the
signal drops, and accepts any ESP-NOW packet, a car's beacon included. The
MiniKit drone below replaces it.

All codebases must use matching data structures with `__attribute__((packed))`.

## Flying the drone (Dec 2026)

The drone is Espressif's ESP-Drone with a receiver written for this controller
(`gamepad_logic.c`, `gamepad_link.c`), on a MiniKit with four 6x15 mm brushed
motors. It is an ESP-IDF 5.5 project, not an Arduino sketch. It has no GitHub
repository yet; the source is `MiniKit_Drone.zip`, delivered 23 Dec 2026.

**Status: compiles, and its arming and signal-loss logic passes tests on a
computer. Not yet run on a board.** The motor drivers are being built first.

It announces itself with the same beacon as the cars, so it shows as "Drone" on
the Connect screen, and it needed no change here. **It depends on these
controller behaviours; do not change one without changing the drone too:**

- **Arming is Toggle B: down, then up within 2 s,** left stick centred.
  B up is `AUX2`, B down is `SW_B_DOWN`. Anything but up stops the motors.
- **Every screen but the main one sends neutral with no switches set.** The drone
  reads that as B off, so opening the menu in flight stops the motors, and
  leaving it cannot re-arm them.
- **The left stick is throttle and must spring back to centre.** Centre (128) and
  below is motors off; the upper half is 0 to full.
- **Packets every 20 ms.** After 250 ms without one the drone levels, ramps the
  throttle to zero over 1 s and disarms.
- **Pitch up, roll right and yaw right are the high end of each axis (255).**

The drone sets `ACK_IS_CAR` in its telemetry on purpose: the controller only
beeps for a low battery when that flag is set. Tilt steering would drive roll;
leave it alone until the drone flies well on the sticks.

## Data Structure Sync Locations

When modifying `struct_message` or `struct_ack`, update ALL of these:

| Location | File | Lines |
|----------|------|-------|
| Flight Controller | `ESP_NOW_RX.cpp` | 17-38 |
| Standard TX | `NEW_FPV_Transmitter_Code_ESP32_ESPNOW.ino` | 76-95 |
| No-Spring TX | `Transmitter_ESP32_No_Spring_Joy.ino` | 57-75 |
| Gamepad + cars | `ESPNOW_Packets.h` | whole file, byte-identical both repos |
| MiniKit drone | `components/core/crazyflie/hal/interface/ESPNOW_Packets.h` | whole file, byte-identical copy |

**Structures:**
- `struct_message` (7 bytes): throttle, yaw, pitch, roll, AUX1, AUX2, switches
- `struct_ack` (11 bytes): vbat, rssi, heading, pitch, roll, alt, flags
- `struct_beacon` (15 bytes): cars and the MiniKit drone — magic, flags, vbat, 12-char name

Sizes are frozen by `static_assert`. The three lengths must stay different:
receivers tell the packet types apart by length.

**Joystick Button Mapping:**
- `switches` bit0 (left button) → AUX3
- `switches` bit1 (right button) → AUX4 (can trigger BOXBEEPERON)

---

# Gamepad Controller

## Hardware

MiniKit, 2.42" SSD1309 OLED (I2C), two Hall thumbsticks on dbenoy breakout
boards, ADS1115 converter, optionally a GY-521 (MPU-6050), Adafruit bq25185
3.3 V buck charger (#6092), 1S LiPo, SS12F15G5 slide switch.

**Four controllers run this firmware (Dec 2026), one build for all.**
- **#1** (the grandson's, original tub) reads its sticks on the ESP32's own
  converter: no ADS1115, no GY-521. Don't change it without asking.
- **The others read the sticks through an ADS1115** and leave GPIO 34–39
  unconnected; see *Stick input*.
- **GY-521:** #2 (original tub) has one stacked under its ADS1115 on a 4-pin
  header; #4, the first narrow A20 controller (built 21 Dec 2026 on a re-used
  MiniKit), has one flat on the left-wing floor, turned 90 degrees, wired with
  four wires to the bus, its orientation set once in Diagnostics > Tilt sensor.
- **#3 was rebuilt on 27 Dec 2026** from the original tub into the revised narrow
  one (breadboard shelf, piezo clip), and gained its GY-521 then. All but #1 now
  have a tilt sensor.
- Without a GY-521, tilt never engages and the Tilt sensor page says
  "no GY-521 fitted".

**Connect screen header:** `Connect  3.95V  OK` - the controller battery, inverted
below `VBAT_LOW_V`, `USB` when no pack is detected; `OK` only once a car is listed.

**Gamepad pin map** (authoritative copy is `Controller_Config.h`):

| Function | GPIO | Function | GPIO |
|---|---|---|---|
| Stick axes, ADS board | ADS1115 A0–A3 | Switch A up / down | 26 / 13 |
| Stick axes, first board | 36 / 39 / 34 / 35 | Switch B up / down | 27 / 14 |
| Stick clicks L / R | 4 / 16 | Index switches L / R | 17 / 18 |
| Battery sense | 32 | MENU / OK | 19 / 23 |
| Buzzer | 25 | I2C SDA / SCL | 21 / 22 |

GPIO 33 is free, and so are 34, 35, 36 and 39 on the ADS controller. The OLED
(0x3C) and the ADS1115 (0x48) both sit on GPIO 21/22, so two wires land on each
of those pins. A GY-521 (0x68) is a third device on that bus: on the original tub it stacks
under the ADS1115 on a 4-pin header and adds no wire to the MiniKit; on the
narrow tub it has its own four wires to the bus. Battery sense is the only analog input left on ADC1 — ADC2 is
unusable while the radio is on, so never move an analog input there.

## Stick input: two paths, chosen at boot

`ads.begin(0x48)` runs in `setup()` after `Wire.begin()`:

- **Found** → gain ONE (±4.096 V, 125 µV a count), 860 SPS, full travel about
  0–26400 counts, key `cal16`, dead zone 400. One blocking conversion per axis,
  roughly 1.2 ms, so about 5 ms inside each 20 ms transmit interval.
- **Not found, never seen** → ESP32 ADC, 0–4095, key `cal`, dead zone 60.
  Behaviour identical to before the converter existed.
- **Seen before but missing now** → `stickFault`. Every axis reports its
  calibrated centre and the splash reads `ADS1115 MISSING`. It deliberately
  does *not* fall back to GPIO 34–39: those are soldered to nothing on that
  board, and a floating input-only pin maps to full throttle.

The `hasads` latch is one-way. Erasing NVS is the only way to make an ADS
controller behave as a plain one again.

## NVS contract

Namespace `gamepad`, shared by the bench sketch and the main firmware:

| Key | Type | Written by | Read by |
|---|---|---|---|
| `cal` | `StickCal[4]` bytes | `Controller_Bench` menu `s`, ESP32-path firmware | both |
| `cal16` | `StickCal[4]` bytes | ADS-path firmware | firmware |
| `hasads` | bool | firmware, first boot that finds the converter | firmware |
| `hasgyro` | bool | first boot that finds the GY-521 | the firmware |
| `tiltmap` | 3 x int8 | Diagnostics > Tilt sensor > OK (orientation set-up) | the firmware |
| `vslope` / `voff` | float | `Controller_Bench` menu `b` | both |

`StickCal` is `{min, mid, max, reverse}` per axis, in the order LY, LX, RY, RX.
Change that struct and both sketches must change together.

**The two calibration keys must stay separate.** A calibration stored in 12-bit
ESP32 counts still passes `calIsValid` against the ADS thresholds, and would
read as near-full travel at rest. `Controller_Bench` writes `cal`, so its stick
calibration is only meaningful for the first controller.

## Diagnostics, MENU → Diagnostics

Stick test · Buttons & switches · I2C & converter · Display test · Buzzer test ·
Battery · Controller MAC. They live in the firmware rather than a bench sketch
so they are available on a finished controller.

- **Buttons & switches: hold MENU to leave.** MENU and OK are two of the ten
  inputs under test, so a tap has to register rather than exit.
- **I2C & converter** is the one to reach for first on a new build: it lists
  what answered on the bus, names the stick source the firmware chose, and
  shows all four channels in volts.
- **Tilt sensor** shows filtered roll and pitch, the accelerometer in g, and
  the engage state; its title carries the chip ID (`Tilt sensor 0x68`). **OK
  runs the orientation set-up** (rest flat, OK; tip right, OK), saved as
  `tiltmap`. A rejected chip shows "GY-521 not accepted" with its ID.
- Every screen except the main one transmits neutral, by construction
  (`screen != SCR_MAIN`), so nothing in Diagnostics can move a car.

## Tilt steering

**Merged into the main sketch on 21 Dec 2026.** It was developed as a fork in
`Controller_Tilt/`, which was a strict superset of the main sketch by then; the
fork's `.ino` and `Controller_Config.h` replaced the root ones and the folder
went to `archive/` (gitignored). The GY-521 is found at run time, so one
firmware serves every controller: without a sensor tilt never engages.
Background and wiring: `docs/tilt-steering.md`, `docs/diagrams/gy521-stack.svg`.

- Engaged by holding the right index switch (GPIO 18, `PIN_SHOULDER_R`, free on
  the car side; the left one is turbo). The rising edge captures the attitude
  being held as neutral, so posture does not matter and a controller set down
  cannot steer. Holding it still sets `SW_SHOULDER_R` in the packet, as it does
  in the main firmware.
- **Status: working on the car** (16 Dec 2026), response on a par with the stick.
- Tilt replaces `in.axis[AX_RX]` - the right stick X, which the car steers from
  (`ctrl.rx = pkt.roll`) - at the end of `readInputs()` and nothing else. The
  first version wrote `AX_LX` (yaw), which the car ignores: Diagnostics showed
  tilt working while the car never steered.
  so `buildPacket`, the calibration path and the on-screen bars are untouched —
  and the steering bar shows the tilt value live.
- Detection mirrors `hasads` with a `hasgyro` key, **but the failure branch
  differs on purpose.** A missing converter faults and holds the sticks centred
  because nothing is safe to read. A missing gyro falls back to the stick and
  reports it, because every board can steer that way.
- The probe is `WHO_AM_I` at `0x75`, not a bare address ACK: a stray device
  answering at 0x68 must not end up steering.
- Raw `Wire`, no driver library. The bus is already open for the OLED and the
  ADS, this needs six registers, and a missing library is a build failure on a
  machine that has never built the sketch.
- **Throttle by tilt is deliberately unwired.** Pitch is computed, filtered and
  displayed but drives nothing. Roll self-centres against gravity; pitch has no
  natural neutral and no detent, and holding a wrist angle for a run is tiring.
- Axis mapping is not hardcoded. Chip orientation varies between batches, so
  `TILT_STEER_FROM_PITCH` and `TILT_STEER_INVERT` are set at the bench from the
  diagnostic screen.
- **Mounting orientation is learnt and kept in flash** (`tiltmap`, 3 signed
  bytes: which sensor axis feeds controller X/Y/Z, +-1..3). Diagnostics > Tilt
  sensor > OK: rest flat (the gravity axis becomes Z), then tip right (the axis
  that takes up gravity becomes Y); X = Y x Z, so a mirrored map is impossible.
  Applied to accel and gyro right after the read, so the roll maths is
  unchanged. Nothing saved = {+1,+2,+3}, the A19 mount. Added 18 Dec 2026 for
  the A20 tub's rotated GY-521; working on the narrow controller (21 Dec 2026).
- **WHO_AM_I accepts the MPU-6050 family:** 0x68 (MPU-6050), 0x70 (MPU-6500),
  0x71 (MPU-9250), 0x73 (MPU-9255) - same data and config registers. Anything
  else at 0x68 is refused. The ID read at boot is printed on serial and in the
  Tilt sensor screen's title (`Tilt sensor 0x68`); a refused chip shows
  "GY-521 not accepted" with its ID. (Added while chasing a "not answering"
  on the narrow controller that turned out to be a poor contact at boot - its
  chip is a genuine 0x68.)
- `TILT_DEADBAND_DEG` 2 and `TILT_FULL_DEG` 10 (tuned on the car, 16 Dec 2026):
  a wrist at rest wanders more than a thumb, and the range beyond the deadband
  is rescaled so the first degree of real movement is not a jump. `TILT_EXPO`
  (0 = linear) adds an RC-style response curve with the same full lock.
- **Roll is measured for the controller as it is held, not flat.** Steering is
  the angle the chip's Y (left-right) axis makes with level, and the gyro rate
  is taken about the horizontal forward axis (Y x gravity, blending gyro X and
  Z). The first version used `atan2(ay, az)` and gyro X alone, which assume
  flat; held tilted back they disagreed (gravity over-read, gyro under-read)
  and the filter crept between them, so steering took 2 s to return to centre.
- **The filter settles by time,** `TILT_SETTLE_S` (0.4 s), not by a weight per
  step: the old `TILT_ALPHA` 0.98 per step stretched with the loop. Gyro range
  is +/-1000 deg/s. Diagnostics > Tilt sensor shows the steering-axis rate,
  pitch rate and loop time (`gyr +12 -3 20ms`).
- The main screen shows **TILT** (inverted) while engaged.

## Build and flash rules

- **Libraries:** U8g2 and Adafruit ADS1X15, which pulls in Adafruit BusIO.
- **Upload at 115200.** 921600 fails on the CH340 under recent macOS with
  "No more data to read from the serial port". That wording means the port
  died mid-handshake — a driver or cable problem, not the bootloader. Compare
  with "No serial data received", which is the board not answering.
- **Never enable "Erase All Flash Before Sketch Upload"** unless you mean it.
  It wipes NVS: stick calibration, divider fit and the `hasads` latch.
- **Keep the same board and partition scheme across both sketches.** The build
  swaps between `Controller_Bench` and the firmware — the bench is the only one
  that writes `vslope`/`voff`, so a divider calibration means flashing it, then
  flashing back. NVS lives in its own partition, and if the two compiles use
  different partition schemes that partition lands at a different offset and
  every stored key reads as absent. Same failure as an erase, with nothing on
  screen to say so.
- **The divider fit is made before installation**, at build order step 1: build
  R1, R2 and the 0.1 µF on the header, flash the bench, sweep, flash the
  firmware back, then start the build. Two reasons. The sweep wants supply
  leads, meter leads and USB at once with a hand free to type. And in service
  R1 hangs off the charger's BAT pad, so USB — which the serial monitor needs —
  has the charger driving the node being measured.
- **Drive the top of the divider, never the pin.** This is the accuracy rule as
  well as the safety one: feeding the tap directly bypasses R1, so the fit
  encodes nothing about the real divider and comes out near half the right
  slope. Expect a slope around 0.002; controller #1 measured
  `pack = 0.001985 × mV + 0.0345`.
- **Switch the controller off before plugging in the MiniKit's USB** - better,
  unplug the battery. Otherwise the charger's 3.3 V buck and the MiniKit's own
  regulator both drive the rail. The second controller's first charger died
  (3V pad 1.2 V loaded, 0.17 V unloaded, EN high, BAT 4 V); back-feed is the
  suspect, not proven.
- **Tin stranded wire before soldering it to the charger's pads.** On the
  replacement, one strand bridged BAT and 3V: the "3.3 V" rail sat at 4.0 V
  (over the ESP32's 3.6 V limit) and the slide switch appeared dead because EN
  was being bypassed. Check BAT, 3V and EN under a magnifier after soldering.
- **Meter the slide switch, don't trust the legend.** Centre lug to the
  charger's EN pad; whichever outer lug the knob selects at OFF goes to ground.
  Which one that is depends on how the switch sits in the back wall.
- **`.ino` files hoist prototypes.** The Arduino preprocessor inserts every
  generated prototype immediately before the *first function definition in the
  file*. Put a helper above the struct declarations and every prototype moves
  up with it, and anything taking a `FoundCar*` or similar stops compiling.
  Keep new functions below the type declarations.

## Known hardware behaviour — not bugs

- **Corrected: the sticks do not rail.** This file used to say the Hall sticks
  hit 0 V and VCC at about half their mechanical travel and that we had decided
  to live with it. That was wrong. A voltage sweep showed the sensors change
  monotonically all the way to both endpoints — the ESP32's converter was
  clipping, not the sticks. Espressif's suggested input range at 11/12 dB is
  150–2450 mV, not 0–3.3 V; at a 3.2 V supply with a 1700 mV centre the
  positive direction went flat at about 47 % of travel and the negative at
  about 79 %. The ADS1115 is the fix, and no travel restrictor is needed.
- **All four axes calibrate as reversed or two-and-two** depending on how the
  breakouts are mounted. The boards are symmetric and the silkscreen marks V up
  and H *left*. The `reverse` flag handles it; don't rewire.
- **Breakout JP1 pinout, left to right: VCC, VERT, HORZ, SEL, GND.** Nothing
  like the HW-504 order it replaced.
- **Divider fit as measured:** `pack = 0.001985 * mV + 0.0345`, against a
  nominal 0.002 and 0. Under 10 mV of difference across 3.2–4.2 V.
- **`WiFi.macAddress()` returns all zeros on Arduino-ESP32 core 3.x** unless
  the interface has actually been started; `WiFi.mode(WIFI_STA)` is not enough.
  `controllerMac()` reads it from eFuse with `esp_read_mac(m, ESP_MAC_WIFI_STA)`
  instead, which cannot return zeros and does not disturb the radio state
  ESP-NOW depends on. This worked under core 1.x and broke silently on update,
  with no compile error and no runtime complaint.
- **The charger overhangs the battery bay by 18.5 mm**, in the tub as well as
  on the jig. It is carried only by its two M2 posts at plan y 4.8 and a ledge
  on the bay's far wall at plan y 11.8–13.0; the battery tops out at Z 12.5 and
  the board sits at 13.2, so nothing touches it. Fine in service, but prop the
  free end before soldering to its pads.

- **A cold joint can read 100 kΩ, look soldered, and still kill a rail.** On
  controller #2 the feed from the charger to the distribution strip measured
  100–126 kΩ back to other ground points. Not an open, so it did not present as
  a clear fault, and it looked properly soldered; remelting it fixed everything.
  The signature, in the order you meet it: the display is black; the charger
  pad reads a healthy 3.3 V but the strip's own two rails sit under a volt
  apart; everything powered from the strip is dead while anything grounded
  elsewhere looks fine; and SDA and SCL idle near 2.66 V instead of 3.3. That
  last one is the giveaway — 0.64 V is a diode drop, and it means an unpowered
  device on the bus is being fed backwards through its ESD clamps and holding
  both lines one drop below the rail. Measure rails in ohms and read the
  number. A continuity beeper tells you nothing at 100 kΩ.

- **The GY-521 is looked for once, at boot.** A wire that is not making contact
  at that moment leaves tilt off until the next power-up, even after the
  contact is good. "GY-521 not answering" on a board whose I2C scan does list
  0x68 is that: power-cycle, and reflow its four joints if it recurs (#4, 21
  Dec 2026).
- **A re-used MiniKit keeps its old NVS.** `hasgyro`, `hasads`, `cal`,
  `vslope`/`voff` survive a reflash, so a board from another project can say
  "not answering" rather than "not fitted", or carry an old divider fit. Check
  Diagnostics > Battery's `cal` line against the build's own bench fit.
- **"USB" in the Connect header on battery = IO32 sees under 1 V.** On #4 the
  divider's leads were touching the ESP32 module's grounded shield can (pin
  read 142 mV). Keep the divider away from the can - build it at the
  charger's BAT pad and run one wire to IO32, or Kapton the can.
- **Menus scrolling on their own = the right stick's VERT not connected.**
  Navigation reads AX_RY; an unconnected ADS input floats (~5000 counts against
  ~13000 at rest). On #4 the stick board's VERT pins were simply unsoldered.

## Pin Safety Rules

**Input-only ADC pins:**
- GPIO 34, 35, 36, 39 — free on the ADS controller, stick axes on the first.
  Input-only with no internal pull-ups, so they suit another analog input,
  never a switch.

**Safe GPIO pins (use for switches/buttons):**
- GPIO 4, 13, 14, 16, 17, 18, 19, 23, 26, 27 — ordinary bidirectional pins with
  internal pull-ups. This build uses 4 and 16 for the stick clicks, 17 and 18
  for the index switches, 19 and 23 for MENU and OK, and 26, 13, 27, 14 for the
  two toggles. An earlier version of this list named only 4, 16, 26 and 27,
  which read as though the rest were doubtful. They are not.
- **GPIO 16 and 17 are the PSRAM pins on ESP32-WROVER modules.** The MiniKit is
  WROOM-based, so they are free here — but a board swap to a WROVER would take
  the left stick click and the left index switch with it.

**Avoid these pins:**
- GPIO 0, 2, 5, 12, 15 - Strapping pins
- GPIO 6-11 - Connected to internal flash

## Key Files

| File | Purpose |
|------|---------|
| `ESPNOW_Gamepad_Controller.ino` | Gamepad firmware, every controller; tilt steering built in |
| `Controller_Config.h` | Authoritative pin map and both constant sets (`ESP_*`, `ADS_*`) |
| `Controller_Bench/` | Divider calibration (`vslope`/`voff`). Its stick calibration writes `cal`, so it is valid only for the first controller; most of the rest is now in the firmware's Diagnostics menu |
| `docs/tilt-steering.md` | Tilt steering in depth (was `Controller_Tilt/README.md`), with `docs/diagrams/gy521-stack.svg` |
| `cad/narrow_tub/make_a24.py` | The narrow A24 tub, its breadboard shelf, piezo clip, L3 main plate and screen bezel; writes `consts_A24.json` for the grips. Also two glue-on repair parts for older prints: `A24_post_repair`, `A22_hook_repair` |
| `cad/narrow_tub/make_jig24.py` | J10 assembly platform, cut from the A24 tub. Uses the real shelf and piezo clip |
| `cad/make_mk_drill.py` | MK1: drill template for the two antenna-end holes on a MiniKit that has none. Registers on the USB end; holes 35.4 from it, 25.1 apart |
| `cad/original_tub/make_a16.py` | The tub, A16 grips, main plate and screen bezel. Holds the constants every other script reads, and `TUB_REV` for the tub's engraving and export name |
| `cad/make_grip_g2.py` | G2 grips: filled tab notch, underside fairing onto the tub floor, root matched to the tub edge. Imports `make_a16.py` |
| `cad/original_tub/make_jig.py` | Assembly platform (currently J5): the tub without walls, boards on locating pins. Generated from `make_a16.py`'s own constants, so every seat matches the tub by construction — tub pads and pedestals propagate automatically |
| `cad/make_pod7.py` | Trigger pod, now TPOD15: connector pocket for a 3-pin 1.25 mm pair (switch grounds shared in the pod), enlarged keepers with 0.2 mm side clearance; wire clips and channels removed (TPOD12-13) |
| `cad/make_stand.py` | ST1 table stand for four controllers |
| `docs/wiring-chart.md` | Wire-by-wire chart, MiniKit landings and cut list, with `docs/diagrams/*.svg`. Each tub has its own cut list; the narrow one is as built on #3 |
| `docs/wiring-chart.html` | The same chart as the rendered page — the reliable view if the SVGs look unstyled |
| `docs/state-of-play.md` | Where the build had got to |
| [README.md](README.md) | Hardware setup and usage guide |

The SVGs in `docs/diagrams/` are class-driven with the page's stylesheet
embedded in each file. Browsers and editor previews render them correctly; a
command-line converter that ignores CSS will draw them unstyled, and so may
GitHub if its sanitiser strips the `<style>` block. The `.html` is the fallback.

**Build on the jig, cut to the cut list.** The platform reproduces positions,
not routing. A wire trimmed to the neat path across an open board comes up
short in a tub that has walls to climb.

The firmware description and checkout list live as artifacts on claude.ai; the
design plan and parts sheet are Google Docs. Ask for the links rather than
guessing at them. The wiring chart is also an artifact, but `docs/` holds a
current copy, so read that first.
