# ESP-NOW Gamepad Controller

Handheld controller for the ESP32 RC cars, using ESP-NOW. A small ESP-Drone
quadcopter has a receiver written for the same 7-byte packet, but it has not flown
yet and lives outside this repository.

Firmware and the hardware it runs in live together here: the pin map in
`Controller_Config.h` and the hole positions in the tub scripts (`cad/original_tub/make_a16.py`,
`cad/narrow_tub/make_a24.py`) have to agree.

## Files

The repository root **is** the Arduino sketch folder — open this folder in the IDE.

| Path | Purpose |
|------|---------|
| `ESPNOW_Gamepad_Controller.ino` | Main sketch |
| `Controller_Config.h` | Pins, display type, battery divider, car-list settings |
| `ESPNOW_Packets.h` | Packet format; identical copy in the car sketch |
| `Controller_Bench/` | Separate sketch for the battery-divider calibration. Stick calibration and the hardware checks now live in the firmware's own Diagnostics menu |
| `cad/original_tub/` | The original wide tub: `make_a16.py` (A19 tub, L2 main plate and screen bezel), `make_jig.py` (J5 assembly platform) |
| `cad/narrow_tub/` | The narrow tub: `make_a24.py` (A24 tub, breadboard shelf, buzzer clip, L3 main plate and screen bezel), `make_jig24.py` (J10 assembly platform) |
| `cad/` | Parts shared by both tubs: `make_grip_g2.py` (G2 grips), `make_pod7.py` (trigger pod, now TPOD15), `make_stand.py` (ST1 desk stand for four controllers), `make_mk_drill.py` (MK1 template for drilling a MiniKit that came without antenna-end holes) |
| `docs/` | `wiring-chart.md` and `.html` with `diagrams/*.svg`, plus the project notes |
| `print/` | Ready-to-print PrusaSlicer projects (`.3mf`) for the narrow controller; see `print/README.md` |
| `geometry/` | Generated STLs, sliced `.bgcode`, and the `.3mf` files for the original tub. Not in git |

`geometry/` is gitignored because STLs are output — rerun the script in `cad/` to
rebuild any part. **The `.3mf` project files are different: they hold plate layout,
orientation, supports and slicer settings, none of which is in a CadQuery script, so
they cannot be regenerated.** The narrow controller's are in `print/`, in git. The
original tub's are only in `geometry/`, so don't delete them when clearing out STLs.

Libraries (Arduino Library Manager): **U8g2** and **Adafruit ADS1X15**, which pulls in
Adafruit BusIO. Board: ESP32 Dev Module, core 3.0.7 or newer. **Upload at 115200** —
921600 fails on the CH340 under recent macOS.

## Two tubs

Both tubs take the same sticks, screen, MiniKit, charger, battery, trigger pod
and grips' tab screw.

- **Original (A19, `cad/original_tub/`)** - 146 mm across the shoulders. The
  ADS1115 and GY-521 stack in the right shoulder. Lids: L2 main plate and screen
  bezel (stick holes recentred, dome clearance in the bezel lip).
- **Narrow (A24, `cad/narrow_tub/`)** - 110 mm across the shoulders, 127 at the
  handle edge, for smaller hands. First built in this form 27 Dec 2026; everything fitted. The GY-521
  sits flat on the floor of the left wing, turned 90 degrees; the ADS1115 stands
  on edge against the right wall on three pads with one M2x4 screw, its lower
  end held by the right corner lid post (VDD end toward the handle). Lids: L3,
  with two extra screws at the joint between the main plate and the screen bezel.

### Narrow tub: parts and assembly

| Print | What it is | Screws |
|---|---|---|
| `A24_tub` | The tub. At least 4 walls, so the posts come out solid | |
| `A24_shelf` | Removable shelf over the battery for the 3.3 V / ground breadboard | One M2x6 to the tub, two **M2x4** for the board |
| `A23_buzzer_clip` | Ring that holds the piezo down, sound port over the floor grille | One M2x6 |
| `L3_main_plate`, `L3_screen_bezel` | Lids | M3 |
| G2 grips for the narrow tub | See below | M3 |
| `J10_assembly_platform` | Bench jig for making the harness; not part of the controller | |

- **Breadboard:** 20 mm wide perfboard cut about 23 mm long (8 holes by 6). The
  front edge goes under the shelf's lip; open the end holes of the back row to
  2.2 mm for the two screws. Three rows are 3.3 V, three are ground.
- **Never use more than 4 mm of screw there: the battery is right underneath.**
- **To lift the shelf out:** undo its one screw, slide it 2 mm toward the left
  switch, then lift. Leave about 40 mm of slack in its wires.
- **Order in the right wing:** ADS1115, buzzer and clip, then the right joystick.
- Changing the battery also means undoing the charger's two screws.

The same script writes two repair parts for older prints: `A24_post_repair` (the
right joint post, for an A20-A23 tub) and `A22_hook_repair` (the shelf hooks, for
an A21 tub or a J7 jig).

Grips: 30 degree G2 grips with no fairing onto the tub, built for each tub:

    cd cad
    G2_FAIR_END=87 G2_FACE_DEPTH=none python3 make_grip_g2.py out 30          # original tub
    python3 narrow_tub/make_a24.py out_a24                                   # writes consts_A24.json
    G2_CONSTS=out_a24/consts_A24.json python3 make_grip_g2.py out 30         # narrow tub

Grips already printed for the A20 tub fit A24: those constants have not changed.

Superseded parts (A16-A18 and A20-A23 tubs, A16 lids, 40 degree grips, J2-J4 and
J6-J9 jigs, the FIT1 hand-fit shell) are kept in `archive/`, which is not in git.

## Two controllers, one build

The first controller reads its sticks on the ESP32's own converter. The second reads
them through an ADS1115 on the I2C bus, because Espressif's suggested input range at
11/12 dB attenuation is 150 to 2450 mV rather than 0 to 3.3 V, and roughly half of one
direction of stick travel read flat as a result.

You do not choose between them, and there is nothing to edit before uploading. At
start-up the sketch looks for an ADS1115 at 0x48 and sets the read path, the stick
constants and the calibration key from what it finds. The splash says which it chose.
The two calibrations live under separate keys, `cal` and `cal16`, so neither
controller can disturb the other's.

Once a board has been seen with an ADS1115, that fact is kept in flash. If the
converter later fails to answer on that board, the sketch reports a fault and holds
every axis centred instead of falling back to GPIO 34-39 — unconnected on that board,
and a floating input-only pin can map to full throttle.

## Tilt steering

The firmware steers by rolling the controller like a steering wheel when a
GY-521 (MPU-6050) is fitted. It is found at run time, so the same sketch runs
on every controller; without one, tilt never engages. Merged into the main
sketch on 21 Dec 2026 (it was developed as `Controller_Tilt/`); response is on a
par with the stick. Details in `docs/tilt-steering.md`.

- **Hold the right index switch** to steer by tilt; release and the right stick
  has the steering back. Pressing captures the attitude you are already holding
  as neutral, so it does not matter how you are sitting and a controller set
  down cannot steer.
- **TILT** shows inverted on the main screen while it is engaged, and the
  steering bar shows the tilt value live.
- It works at any holding angle: steering is measured as the turn about a level
  forward axis, so holding the controller flat or tilted back toward you gives
  the same response.
- **The GY-521 can be mounted any way round.** Diagnostics > Tilt sensor > OK
  runs a two-step set-up: rest the controller flat, OK; tip it right (right
  handle down, ~30 deg), OK. The orientation is saved in flash per controller.
  A controller with nothing saved uses the original A19 mount. The narrow tub
  needs this once, since its GY-521 is turned 90 degrees. Afterwards, check that
  roll reads positive when turned clockwise.
- The Tilt sensor screen's title shows the chip ID (`Tilt sensor 0x68`).
  MPU-6050 relatives (0x70, 0x71, 0x73) are accepted too.
- Tuning is in `Controller_Config.h`:

| Setting | Default | Effect |
|---|---|---|
| `TILT_FULL_DEG` | 10 | Tilt from neutral for full lock. Smaller = quicker |
| `TILT_DEADBAND_DEG` | 2 | Ignored either side of neutral |
| `TILT_EXPO` | 0 | Response curve. 0.3-0.5 softens small corrections, same full lock |
| `TILT_SETTLE_S` | 0.4 | How fast gravity corrects gyro drift. Raise toward 0.6 if bumps make it twitch |
| `TILT_STEER_INVERT` / `_FROM_PITCH` | 0 / 0 | Set at the bench if it steers backwards or on the wrong axis |


Throttle by tilt is deliberately not wired up. Pitch is computed and shown on
its diagnostic screen but drives nothing — roll self-centres against gravity,
pitch has no natural neutral and no detent to find.

## Wiring (MH-ET LIVE MiniKit)

| Function | GPIO | Notes |
|---|---|---|
| Left stick Y / X | 36 / 39 | First controller only; unused on the ADS1115 board |
| Right stick Y / X | 34 / 35 | First controller only |
| Left stick X / Y | ADS1115 A0 / A1 | Second controller. Swap the channel numbers in the config if an axis drives the wrong control |
| Right stick X / Y | ADS1115 A2 / A3 | Second controller |
| ADS1115 SDA / SCL | 21 / 22 | Shares the bus with the OLED. Address 0x48, ADDR bridged to its own GND pad |
| GY-521 SDA / SCL | 21 / 22 | Optional. Original tub: stacked under the ADS1115 on a 4-pin header, so it adds no wire to the MiniKit. Narrow tub: four wires of its own. Address 0x68 |
| Controller battery | 32 | 1S LiPo through 100k/100k divider (optional). Always the ESP32 ADC: the divider puts it near 1.9 V, inside the linear window |
| Switch A up / down | 26 / 13 | On-off-on switch, centre pin to GND |
| Switch B up / down | 27 / 14 | On-off-on switch, centre pin to GND |
| Stick click L / R | 4 / 16 | |
| Index switch L / R | 17 / 18 | D2F-01L in the trigger pod, COM to GND. Left one is turbo on the car; the right one engages tilt steering |
| Top button 1 / 2 | 19 / 23 | MENU-BACK / OK |
| Buzzer | 25 | CPT-1207-5LTH-T piezo, other pin to GND (active buzzer selectable in config) |
| OLED SDA / SCL | 21 / 22 | 2.42" SSD1309, VDD to 3.3 V (SH1106/SSD1306 selectable in config) |

Buttons and switches connect the pin to GND; the sketch turns on internal pull-ups.
If your breadboard uses the No-Spring wiring (left X on 36), swap `PIN_LEFT_Y` and
`PIN_LEFT_X` in `Controller_Config.h`.

A controller running the ADS1115 for the first time starts from defaults, so run
**Calibrate sticks** from the menu before driving it. The first controller keeps the
calibration it already has.

## Diagnostics

MENU → **Diagnostics** holds the bench tests. They live in the firmware rather than a
separate sketch so they are available on a finished controller, not only on one that
is still open on the bench.

| Test | What it shows |
|---|---|
| Stick test | Each axis raw and mapped, plus a compact line of every switch |
| Buttons & switches | All ten digital inputs as labels that invert when pressed. MENU and OK are among them, so **hold MENU** to leave rather than tapping it |
| I2C & converter | Which addresses answered on the bus, which stick source the firmware chose, and the four channels in volts on the ADS1115 path or counts on the ESP32 path |
| Display test | Every pixel on, a checkerboard, a frame with diagonals, then a summary. Finds dead rows and a mis-initialised SSD1309 |
| Buzzer test | The info, warn and urgent tones in turn. OK plays them again |
| Battery | The pin in millivolts, the voltage shown on the main screen, and the stored `vslope`/`voff` or the divider values in use |
| Controller MAC | This controller's address and the car it sends to |
| Tilt sensor | Filtered roll and pitch, gravity per axis, steering-axis and pitch rates with the loop time, and ENGAGED with the steering value while the right index switch is held |

Every screen other than the main one transmits neutral, so nothing here can move a car.

The battery screen reports the divider calibration but does not let you re-enter it;
two buttons and a stick make a poor keyboard for typing a measured voltage.

## First run

1. Flash each car with the `esp-now` branch of RC_Car_Brushless_Motor (select the car
   in its `Model_Variables.h`; that sets the name it announces).
2. Upload this sketch to each controller. There are no MAC addresses to enter.
3. **MENU > Calibrate sticks**: let go and press OK; move both sticks in circles and
   press OK; hold both sticks up-and-right and press OK. Saved to flash.
4. **MENU > Stick test**: check every stick reads about 128 centred and 255 when pushed
   up or right, and that every button shows.
5. Go back to the **Connect** screen (**MENU > Connect to car**), pick a car, then drive.

## Connecting to a car

- The controller always starts on the **Connect** screen. Each car that is switched on
  announces its name once a second, and the screen lists the cars it hears.
- The Connect header shows the **controller's battery voltage**, so the charge is known
  before choosing a car. It is inverted below 3.50 V and reads `USB` when no pack is
  detected.
- Right stick up/down moves the highlight; **OK** connects. Each row shows the signal
  strength, `in use` (another controller is driving it) or `yours`.
- A car marked `in use` cannot be selected (double beep). It becomes free 3 seconds
  after its controller stops sending, for example when that controller is switched off
  or connects to a different car.
- To change car: **MENU > Connect to car**. The car you leave stops by itself.
- If the main screen shows `CAR IN USE - MENU`, another controller got to that car
  first; press MENU and pick again.
- The choice is not remembered. Every power-up starts on the Connect screen.

## Safety behaviour

- The car stops by itself if packets stop for 250 ms.
- After power-up, a vehicle change, or leaving the menu, the controller sends "stop"
  until the left stick is centred.
- While any menu screen is open the car gets "stop".
- A car listens only to the controller that selected it, so several controllers can
  drive several cars at once and none can take over a car that is being driven.

## Alerts

| Sound | Meaning |
|---|---|
| 3 quick beeps | Link to the car lost (car has stopped) |
| Double beep every 10 s | Car battery low |
| Long beep every 5 s | Car battery critical; car has stopped until recharged |
| Chirp every 30 s | Controller battery low |
