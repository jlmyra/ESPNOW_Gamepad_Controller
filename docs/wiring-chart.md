# Controller wiring chart

ESP32 MiniKit gamepad for the RC car. Checked against the plan's MiniKit pin table, the parts sheet, and the charger and buzzer datasheets on 15 November 2026.

**18 pins**in use, none used twice, none on a boot-sensitive pin

**1 pin to drop**charge status on GPIO 33: the charger has no pad for it

**2 parts to add**0.1 µF capacitor (needed), 100 Ω resistor (optional)

## What the check found

1. **ChangeThe ADS1115 replaces the right distribution strip**

   The breakout mounts at x 109.6 to 137.5, plan y 49.2 to 66.5 — the space the right strip occupied. Rather than rehome the strip, take the right-hand 3.3 V and ground from the ADS1115's own VDD and GND pads: the board itself, the right stick and the OLED. Those are PCB pads on a ground plane rather than a hand-made splice, and the loads are small — about 210 µA for the stick, 20 mA for the screen. The left strip is unchanged. Net effect on the harness: 38 wires becomes 40, and the four analog runs get shorter.
2. **ChangeCharge status cannot be wired**

   The plan gives GPIO 33 to a charge-status signal. The charger's pads are VIN, VU, D−, D+, G, BAT, 3V and EN; charging is shown only by its orange LED. Leave GPIO 33 unconnected and keep that input switched off in the sketch.
3. **Add0.1 µF capacitor on the battery-sense pin**

   From GPIO 32 to ground, next to the two 100 kΩ resistors. Without it the reading is noisy, because the divider is too high-resistance for the ESP32's converter to sample cleanly. It is not on the parts sheet yet.
4. **Optional100 Ω resistor in series with the buzzer**

   The piezo behaves like a small capacitor, so each edge of the tone draws a short current spike from GPIO 25. A resistor limits it and costs almost no volume. At 3.3 V the buzzer will be quieter than its 85 dB rating, which is given for 5 V.
5. **RuleSwitch off before plugging in the MiniKit's own USB**

   With the slide switch on, the charger and the MiniKit's regulator would both drive the 3.3 V rail. Charging through the charger's USB-C socket is fine in either switch position.
6. **NoteThe divider stays connected when the controller is off**

   It draws about 21 µA, which would take years to empty the battery, and the 100 kΩ resistor keeps the current into the unpowered ESP32 harmless.
7. **CorrectedThe ESP32's converter loses most of one direction, not "the last few percent"**

   Espressif's suggested input range at 11/12 dB attenuation is 150 to 2450 mV, not 0 to 3.3 V. Measured on these sticks at 3.2 V with a 1700 mV centre, the positive direction goes flat at about 47 % of travel and the negative at about 79 %. The sensors themselves are clean — their output changes monotonically all the way to both endpoints. This is why the ADS1115 is in the build. An earlier version of this page said the ESP32 reads accurately to about 3.1 V; that is roughly where it hard-saturates, not where it stops being linear.

## Wiring diagram

analog signalswitch or logic signalI2C3.3 Vgroundbattery voltage

**The four stick axes no longer reach the MiniKit.** They terminate on the ADS1115 in the right wing, which joins the I2C bus at GPIO 21 and 22 alongside the OLED; the lines above are labelled with their ADS channel. The stick click signals still go to the MiniKit directly. Every other input is one wire to a MiniKit pin plus a wire to ground. Ground and 3.3 V connections to each part are written in its box instead of drawn, to keep the signal wires readable. The power switch grounds the charger's EN pad, which turns the 3.3 V output off.

## Where each wire lands on the MiniKit

analog signalswitch or logic signalI2C3.3 Vground✕ leave empty (boot, flash, serial and 5 V pins)○ free or not connected

Pin positions are redrawn from the MH-ET LIVE MiniKit pinout diagram you supplied, looking down on the module with the USB socket toward you. The short names (SVN, SVP, TMS, TCK and so on) are the ones printed on the board; the number after the dot is the GPIO. Match the printed name before soldering, because some clone boards differ. Any of the three GND pins will do for ground.

## Wire-by-wire chart

| Part | Its pin | Goes to | GPIO | Notes |
| --- | --- | --- | --- | --- |
| Power |  |  |  |  |
| Battery | JST-PH plug | Charger BATT socket | — | Red to +, black to −. Check against the + / − marks before plugging in. |
| Charger | 3V pad | MiniKit 3V3 pin | — | Also feeds both sticks and the OLED. |
| Charger | G pad | MiniKit GND | — | One common ground for every part. |
| Charger | EN pad | Rocker pin 1 | — | Twidec rocker, 2-pin SPST — pin 2 returns to the charger G pad. Closed = controller off; the battery still charges. |
| Charger | BAT pad | 100 kΩ resistor R1 | — | Top of the battery divider. |
| Divider | R1 / R2 junction | MiniKit | 32 | R2 (100 kΩ) and a 0.1 µF capacitor both go from this junction to GND. |
| Sticks (HW-504 now, Hyperkin later) |  |  |  |  |
| Left stick | HORZ | ADS1115 | A0 | Analog. No longer a MiniKit pin. |
| Left stick | VERT | ADS1115 | A1 | Analog. |
| Left stick | SEL | MiniKit | 4 | Click. Internal pull-up. Unchanged. |
| Right stick | HORZ | ADS1115 | A2 | Analog. |
| Right stick | VERT | ADS1115 | A3 | Analog. |
| Right stick | SEL | MiniKit | 16 | Click. Internal pull-up. Unchanged. |
| Both sticks | VCC and GND | 3.3 V rail and GND | — | The pin marked +5V goes to 3.3 V, never 5 V. |
| ADS1115 converter |  |  |  |  |
| ADS1115 | VDD | 3.3 V from the charger | — | This pad is also the right-hand 3.3 V node — see the finding above. |
| ADS1115 | GND | Ground from the charger | — | Likewise the right-hand ground node. |
| ADS1115 | SDA | MiniKit | 21 | Shares the bus with the OLED; two wires land on this pin. ADS is 0x48, OLED 0x3C. |
| ADS1115 | SCL | MiniKit | 22 | Two wires on this pin as well. |
| ADS1115 | ADDR | Its own GND pad | — | Sets 0x48. A solder bridge on the board, not a harness wire. ALRT is left open. |
| Display |  |  |  |  |
| OLED | SDA | MiniKit | 21 | Read the silk on the board; pin order varies between makers. |
| OLED | SCL | MiniKit | 22 |  |
| OLED | VCC and GND | 3.3 V rail and GND | — |  |
| Switches and buttons |  |  |  |  |
| Toggle A | Up lug | MiniKit | 26 | Centre lug to GND. |
| Toggle A | Down lug | MiniKit | 13 |  |
| Toggle B | Up lug | MiniKit | 27 | Centre lug to GND. |
| Toggle B | Down lug | MiniKit | 14 |  |
| Left index switch | NO terminal | MiniKit | 17 | D2F-01L: COM to GND, NC left empty. |
| Right index switch | NO terminal | MiniKit | 18 | D2F-01L: COM to GND, NC left empty. |
| MENU button | One leg | MiniKit | 19 | Opposite-corner leg to GND. |
| OK button | One leg | MiniKit | 23 | Opposite-corner leg to GND. |
| Sound |  |  |  |  |
| Piezo buzzer | Either pin | MiniKit | 25 | Other pin to GND. A 100 Ω resistor in series is a cheap safeguard. |

## Pins left alone

- **GPIO 33** is free for a later input, such as a trim knob.
- **GPIO 0, 2, 5, 12 and 15** affect how the ESP32 starts up; nothing is wired to them. GPIO 2 also drives the MiniKit's blue LED.
- **GPIO 34, 35, 36 and 39** are now free. They carried the four stick axes until the ADS1115 took them over. They are input-only with no pull-ups, so they suit another analog input rather than a switch.

## Parts check

- **On the parts sheet and wired above:** MiniKit, two sticks, OLED, two toggles, two D2F-01L switches, MENU and OK buttons with caps, buzzer, battery, charger, slide switch, two 100 kΩ resistors, wire.
- **Added at A16:** one ADS1115 breakout (Adafruit footprint, 27.94 × 17.27 mm, two M2 holes 22.86 mm apart). **No longer needed:** the right-hand perfboard strip — the ADS1115 takes its place and its job.
- **Missing from the sheet:** one 0.1 µF ceramic capacitor; one 100 Ω resistor if you want the buzzer safeguard.

Not checked: the pin numbers inside the ESPNOW_Gamepad_Controller sketch and the Cirkit drawing, which were not available for this review. The plan's first pin table (GPIO 1 to 18) is for the ESP32-S3 board and does not apply to this build.

## Inside the controller

Looking straight down into the open tub, back wall at the top, grip end toward you, drawn to scale from the A11 model and the Hall breakout gerbers. Dashed outlines sit above the floor: the charger on its posts over the battery, and the screen hanging from the bezel.

Shaded paths are channels, not single wires. The two teal boxes in the corners are the 3.3 V and ground distribution strips; the small red block on the MiniKit is the battery divider, built on the header itself. Pale blocks on the MiniKit and the breakouts are pin rows.

- 3.3 V
- ground
- analog
- digital
- I²C
- battery / charger
- above the floor: charger on posts, screen on the bezel
- pod wire hole through the floor
- distribution strip

### Routing channels

- A**back-wall channel** — on the floor across the front, under the charger and under the MiniKit
- L**left trunk** — charger pads to the left strip: over the battery top, down the lane west of the stick board, then south clear of the piezo cradle
- R**right trunk** — charger pads to the right strip, through the open band between the battery bay and the stick board
- C**centre corridor** — up between the pedestal leg and the right stick, then along the top of the battery bay wall to the left pin row
- D**right slot** — shares the corridor, turns east through the 3.8 mm band the smaller breakouts opened up, then up the 2.9 mm slot beside the MiniKit

### Why the rails are split

Ten grounds and four supplies on one tie point is not a solderable joint. The split puts the quiet loads on two nodes and leaves the worst single joint at four conductors, on the charger's G pad. Since A16 the right-hand node is the ADS1115's own VDD and GND pads rather than a perfboard strip, because the breakout occupies the space the right strip used to have. Those are PCB pads on a ground plane, which is a better joint than the scrap of perfboard they replace.

It costs nothing electrically because the only meaningful current in the build is the ESP32's, and that now has its own pair. For scale: 100 mm of 30 AWG is 0.034 Ω, so a 250 mA transmit burst makes about 8 mV — and because the ESP32's ADC references an internal bandgap rather than the supply, that droop does not move your stick readings. Everything on the strips draws under 25 mA.

**The two tight spots.** The battery bay wall ends at x 79.7 and the MiniKit starts at x 80, so there is no floor gap on its left side; those wires ride over the top of the bay wall, which stands 5 mm proud of the board. And above y 46 the shoulders pull the cavity in to x 25–115 while the MiniKit already reaches 112.1, making channel D a slot 2.9 mm wide. It is open upward so the bundle stacks rather than spreads; 30 AWG PTFE at about 0.7 mm outside diameter puts twelve wires at roughly 2.8 mm.

## Build order

Each step puts in parts that would be unreachable, or would trap a wire, if left until later.

1. **Back-wall parts first**\
   Rocker, both toggles and the piezo. They are the only parts you cannot reach once the charger and MiniKit are in. Snap the rocker in from outside, seat the toggles, press the piezo into its cradle with the leads pointing back into the tub.
2. **Pre-wire on the bench**\
   Solder the full cut length to every component before it goes in. The stick breakouts have 4 mm of clearance underneath once mounted — you will not be soldering JP1 in place.
3. **Make up the two strips**\
   A 10 × 4 hole scrap of perfboard each, about 25 × 10 mm. One row of pads bridged for 3.3 V, another for ground. They sit flat in the corners with 19.6 mm of headroom, so stand-offs or a dab of VHB is enough.
4. **Battery, then charger**\
   Drop the battery in and route the JST lead out to the front-right corner. Mount the charger on its two M2 posts — it sits at Z 13.2 directly over the battery, so that lead must already be clear of the posts.
5. **MiniKit power pair, on its own**\
   A dedicated 3.3 V and ground pair from the charger pads straight to the MiniKit's right pin row. 26 AWG. This pair carries the whole ESP-NOW transmit burst and must not share a conductor with anything else — that is the entire reason the rest of the grounds can be split without consequence.
6. **Two trunk pairs out to the corners**\
   One pair to each strip, each taken from the charger pads. Do not daisy-chain the second strip off the first, or its current rides through the first strip's trunk and reintroduces exactly what we just avoided.
7. **Divider on the header**\
   R2 and the 0.1 µF across GPIO 32 to the GND pin three positions away in the same column, R1 from the GPIO 32 pin out to a short wire to the charger BAT pad. Check the tap reads about half the battery voltage before the MiniKit is powered.
8. **MiniKit last of the boards**\
   Its left pin row sits against the battery bay wall with 0.3 mm of gap, so those wires drop in over the top of the wall. Land them before the board is screwed down, and do the right pin row before the right stick board blocks the slot.
9. **ADS1115 in the right wing**\
   Two M2 screws into the posts at x 112.07 and 134.93, hole line at plan y 52. Solder its wires before mounting: the board cantilevers off one edge and the third pad only steadies it. Bridge ADDR to its own GND pad for address 0x48. This board is also the right-hand 3.3 V and ground node, so the trunk pair from the charger, the right stick and the OLED all land on its VDD and GND pads.
10. **Stick boards, buttons and pod**\
    Pod wires up through the floor holes first, then the buttons, then the breakouts last so their harnesses lie in the space underneath. The breakouts are symmetric left to right, so either board fits either side; the JP1 mark engraved on the floor shows which end the connector goes.
11. **Domes go on AFTER the plate**\
    From A13 the stick holes are 23.5 mm and the domes are 26. The plate will not pass a fitted dome. Boards down, plate on over the bare shafts, then press the four domes on. Pull them again before lifting the plate for service.
12. **Screen on the bezel**\
    Four wires long enough to lift the bezel clear and set it aside with the screen still attached. Stranded, not solid — these flex every time you open it.
13. **Check before closing**\
    Continuity from each strip's ground rail back to the charger G pad, 3.3 V at both JP1s and the screen, divider tap sane, and the rocker actually killing the rail.

## First power-up

Do this with the case still open. Several of these are awkward or impossible once the plate is on, and the order is chosen so each step is safe to attempt only after the one before it passed.

1. **Before power**\
   Meter across the 3.3 V rail and ground: it must not be a short. Then check the battery's red and black against the + and - marks beside the 6092's JST socket, before the plug goes anywhere near it.
2. **USB only, no battery**\
   3.3 V at the charger's 3V pad, and the same at both corner strips. A strip reading nothing means its trunk pair, not the charger.
3. **Rocker**\
   With USB still in, the rocker should take both strips to 0 V and back. The charge LED stays on either way, because the rocker only pulls EN.
4. **Battery in**\
   Unplug USB. The controller should run on the battery with the rocker on. Plug USB back in and confirm it charges while running.
5. **Divider calibration**\
   Meter the pack at the JST, read GPIO 32 in firmware, and work out the factor that turns one into the other. Do it at two pack voltages, not one. Expected tap: 2.10 V at 4.2, 1.75 V at 3.5, 1.65 V at 3.3. Full procedure below.
6. **Stick supply and sweep**\
   3.3 V at both JP1 VCC pins. Then log raw HORZ and VERT at centre and at each extreme, on both sticks. Hall sticks often do not use the whole sweep, so these are the endpoints the calibration should be built on.
7. **Clicks and index switches**\
   GPIO 4, 16, 17 and 18 all read HIGH at rest and LOW when pressed. One that reads LOW at rest has its COM on the NC terminal instead of NO.
8. **Toggles**\
   All three positions on both switches: up closes one pin, down closes the other, centre leaves both open.
9. **Piezo and OLED**\
   A tone on GPIO 25 first, then an I2C scan on 21 and 22 before you try to draw anything. The SSD1309 answers at 0x3C or 0x3D.
10. **Link and failsafe**\
    Pair to the car and drive it, then switch the controller off and confirm the car goes to neutral within about 250 ms.

### Calibrating the battery reading

You are correcting two unrelated errors with one number. The divider's real ratio is not 2.000: with 1 % resistors it lands somewhere between about 1.98 and 2.02, and with 5 % parts anywhere from 1.90 to 2.11. On top of that the ESP32's own ADC carries a gain and offset error of a few percent that varies chip to chip. A single measured factor absorbs both.

**Saturation is not the problem here.** At 11 dB attenuation the usable window runs to about 2450 mV and the tap only reaches 2.10 V on a full pack, so the reading sits inside the linear part of the range with headroom to spare. What the calibration removes is gain and offset error, not compression.

1. Bring the pack near full, about 4.1 to 4.2 V. If you use a bench supply instead, never set it above 4.2 — the tap is half the input, and anything over 7.2 V on the input puts the pin past the ESP32's 3.6 V absolute maximum.
2. Meter across the JST and write down the pack voltage. Call it Vhi.
3. In firmware, average 32 reads of `analogReadMilliVolts(32)`. Call it Ahi.
4. Run the pack down to about 3.4 V, or drop the supply, and repeat for Vlo and Alo.
5. Work out k = Vhi ÷ (Ahi/1000), then the same at the low point. If the two agree within about 1 %, average them and use pack = k × mV/1000.
6. If they disagree by more, fit a line instead: slope = (Vhi − Vlo) ÷ (Ahi − Alo), offset = Vhi − slope × Ahi.
7. Store whichever you used in NVS, alongside the stick calibration.

**In firmware.** Use `analogReadMilliVolts()` rather than raw `analogRead()` scaled by 4095/3.3: it applies the factory calibration burned into the chip's eFuses and starts far closer to correct. Set the pin to the 11 dB range first (`ADC_11db` in the Arduino core; newer cores spell the same thing `ADC_ATTEN_DB_12`). Average 32 to 64 samples, because a single read carries several counts of noise. Allow about 25 ms after power-up before the first reading means anything: the divider's 50 kΩ source impedance against the 0.1 µF at the pin is a 5 ms time constant.

**Why GPIO 32 and not just any pin.** It is on ADC1, as are all four stick channels. ADC2 is unusable whenever the radio is on, so an ESP-NOW transmission would corrupt readings taken there. Nothing in this build reads ADC2.

**In service.** The pack sags on every transmit burst, so filter the reading over roughly a second and drive the warning from the filtered value, or you will get false low battery alerts in time with the radio. Warn at 3.5 V and cut at 3.3 V, with about 0.05 V of hysteresis so it does not chatter at the boundary.

**If you also meter the tap itself** to check the divider separately from the ADC, remember the meter loads it: 10 MΩ across the bottom 100 kΩ leg pulls the ratio from 2.000 to about 2.010, so the tap reads roughly 0.5 % low while you are probing it. Do not fold that into the stored factor. Derive the factor from the pack voltage and the ADC reading, which never involves the meter at the tap at all.

One standing rule once it works: switch the controller off before plugging into the MiniKit's own USB to program it, so the MiniKit's regulator and the 6092 are not both driving the 3.3 V rail.

## Wire cut list

**Run** is the routed path from solder point to destination, including the climb onto the board. **Cut** adds slack for stripping, a service loop and dressing, rounded up to 5 mm. Both in millimetres; 40 wires, about 3.7 m in total. Use 30 AWG stranded throughout except the MiniKit power pair, which is 26 AWG.

| Wire | From | Ch | To | Run | Cut |
| --- | --- | --- | --- | --- | --- |
| Power and distribution |  |  |  |  |  |
| Battery lead | Battery JST-PH | direct | Charger BATT socket | 8 | 35 |
| MiniKit 3V3 | Charger 3V pad | A | MiniKit 3V3 · right pin row | 56 | 85 |
| MiniKit GND | Charger G pad | A | MiniKit GND · right pin row | 56 | 85 |
| Rocker EN | Charger EN pad | A | Rocker pin 1 | 58 | 85 |
| Rocker return | Rocker pin 2 | A | Charger G pad | 58 | 85 |
| Divider feed | Charger BAT pad | A | R1 on the header | 27 | 55 |
| Trunk L + | Charger 3V pad | L | Left strip | 72 | 100 |
| Trunk L − | Charger G pad | L | Left strip | 72 | 100 |
| Trunk R + | Charger 3V pad | R | ADS1115 VDD pad | 83 | 110 |
| Trunk R − | Charger G pad | R | ADS1115 GND pad | 83 | 110 |
| Hall thumbsticks |  |  |  |  |  |
| L stick VCC | Left breakout JP1 | direct | Left strip | 38 | 65 |
| L stick GND | Left breakout JP1 | direct | Left strip | 38 | 65 |
| L stick HORZ | Left breakout JP1 | across the front | ADS1115 A0 | 95 | 125 |
| L stick VERT | Left breakout JP1 | across the front | ADS1115 A1 | 95 | 125 |
| L stick SEL | Left breakout JP1 | C | GPIO 4 · left pin row | 101 | 130 |
| R stick VCC | Right breakout JP1 | direct | ADS1115 VDD pad | 40 | 70 |
| R stick GND | Right breakout JP1 | direct | ADS1115 GND pad | 40 | 70 |
| R stick HORZ | Right breakout JP1 | direct | ADS1115 A2 | 40 | 65 |
| R stick VERT | Right breakout JP1 | direct | ADS1115 A3 | 40 | 65 |
| R stick SEL | Right breakout JP1 | C | GPIO 16 · left pin row | 83 | 110 |
| Screen |  |  |  |  |  |
| OLED VCC | Screen header | direct | ADS1115 VDD pad | 75 | 110 |
| OLED GND | Screen header | direct | ADS1115 GND pad | 75 | 110 |
| ADS1115 converter |  |  |  |  |  |
| ADS SDA | ADS1115 SDA pad | D | GPIO 21, alongside the OLED wire | 60 | 85 |
| ADS SCL | ADS1115 SCL pad | D | GPIO 22, alongside the OLED wire | 60 | 85 |
| OLED SDA | Screen header | C | GPIO 21 · left pin row | 60 | 100 |
| OLED SCL | Screen header | C | GPIO 22 · left pin row | 60 | 100 |
| Switches |  |  |  |  |  |
| Toggle A up | Toggle A up lug | A | GPIO 26 · right pin row | 110 | 135 |
| Toggle A down | Toggle A down lug | A | GPIO 13 · right pin row | 110 | 135 |
| Toggle A com | Toggle A centre | A | MiniKit spare GND pin | 81 | 110 |
| Toggle B up | Toggle B up lug | direct | GPIO 27 · left pin row | 46 | 75 |
| Toggle B down | Toggle B down lug | direct | GPIO 14 · right pin row | 41 | 70 |
| Toggle B com | Toggle B centre | direct | MiniKit spare GND pin | 42 | 70 |
| Pod and buttons |  |  |  |  |  |
| L index NO | Pod, through front hole | C | GPIO 17 · left pin row | 54 | 80 |
| R index NO | Pod, through rear hole | D | GPIO 18 · right pin row | 104 | 130 |
| Pod COM | Pod, both COM | direct | Left strip | 59 | 85 |
| MENU | MENU leg | D | GPIO 19 · right pin row | 90 | 115 |
| OK | OK leg | D | GPIO 23 · right pin row | 104 | 130 |
| Button GND | MENU+OK opposite legs | direct | Left strip | 61 | 90 |
| Piezo |  |  |  |  |  |
| Piezo + | Piezo lead | L | GPIO 25 · left pin row | 92 | 120 |
| Piezo − | Piezo lead | direct | Left strip | 13 | 40 |