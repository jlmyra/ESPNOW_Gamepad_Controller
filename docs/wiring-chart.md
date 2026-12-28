# Controller wiring chart

ESP32 MiniKit gamepad for the RC cars. One firmware runs on every controller. The original wide tub (A19) and the narrow tub (A24) share the wiring; where they differ is marked, and *Narrow tub* below lists the differences.

## Standing notes

1.  **0.1 µF capacitor on the battery-sense pin.** From GPIO 32 to ground, next to the two 100 kΩ resistors. Without it the reading is noisy: the divider is too high-resistance for the ESP32's converter to sample cleanly.
2.  **Optional: 100 Ω in series with the buzzer.** The piezo behaves like a small capacitor, so each edge of the tone draws a short current spike from GPIO 25. A resistor limits it and costs almost no volume.
3.  **Switch off before plugging in the MiniKit's own USB.** With the slide switch on, the charger and the MiniKit's regulator would both drive the 3.3 V rail. Charging through the charger's USB-C socket is fine in either switch position.
4.  **The divider stays connected when the controller is off.** It draws about 21 µA, which would take years to empty the battery.
5.  **Keep the divider clear of the ESP32 module's metal can.** The can is grounded. On controller #4 a leaning divider touched it, IO32 read 142 mV and the Connect screen showed "USB" on battery. Build it at the charger's BAT pad and run one wire to IO32, or put Kapton over the can.
6.  **Solder every header pin.** Unsoldered VERT pins on a stick board leave that ADS input floating; on the right stick the menus then scroll on their own.

## Wiring diagram

![wiring diagram](diagrams/wiring-diagram.svg)

— analog signal — switch or logic signal — I2C — 3.3 V — ground — battery voltage

**The four stick axes stop at the ADS1115.** They reach the MiniKit only as I2C, on GPIO 21 and 22, shared with the screen — so two wires land on each of those two pins. The stick clicks bypass the converter and go straight to the MiniKit; the left one steps around the block rather than through it. GPIO 34, 35, 36 and 39 are free now that the converter has the axes. Every other input is one wire to a MiniKit pin plus a wire to ground. Ground and 3.3 V connections to each part are written in its box instead of drawn, to keep the signal wires readable. The power switch grounds the charger's EN pad, which turns the 3.3 V output off. Not drawn: the optional GY-521 tilt sensor, a fourth device on the same I2C pair (see the chart).

## Where each wire lands on the MiniKit

![where each wire lands on the minikit](diagrams/where-each-wire-lands-on-the-minikit.svg)

— analog signal — switch or logic signal — I2C — 3.3 V — ground — ✕ leave empty (boot, flash, serial and 5 V pins) — ○ free or not connected

Pin positions are redrawn from the MH-ET LIVE MiniKit pinout diagram you supplied, looking down on the module with the USB socket toward you. The short names (SVN, SVP, TMS, TCK and so on) are the ones printed on the board; the number after the dot is the GPIO. Match the printed name before soldering, because some clone boards differ. Any of the three GND pins will do for ground.

## Wire-by-wire chart

| Part | Its pin | Goes to | GPIO | Notes |
| --- | --- | --- | --- | --- |
| **Power** |  |  |  |  |
| Battery | JST-PH plug | Charger BATT socket | — | Red to +, black to −. Check against the + / − marks before plugging in. |
| Charger | 3V pad | MiniKit 3V3 pin | — | Also feeds the strip, and from it the sticks, OLED and converter. |
| Charger | G pad | MiniKit GND | — | One common ground for every part. |
| Charger | EN pad | Slide switch, centre lug | — | SS12F15G5 on the back wall. The outer lug the knob selects at OFF returns to the charger G pad; the other outer lug stays empty. Meter which is which before soldering. EN grounded = controller off; the battery still charges. |
| Charger | BAT pad | 100 kΩ resistor R1 | — | Top of the battery divider. |
| Divider | R1 / R2 junction | MiniKit | 32 | R2 (100 kΩ) and a 0.1 µF capacitor both go from this junction to GND. |
| **Hall thumbsticks (dbenoy breakouts; JP1: VCC, VERT, HORZ, SEL, GND)** |  |  |  |  |
| Left stick | HORZ | ADS1115 | A0 | Analog. No longer a MiniKit pin. |
| Left stick | VERT | ADS1115 | A1 | Analog. |
| Left stick | SEL | MiniKit | 4 | Click. Internal pull-up. Also arms reverse on the car. |
| Right stick | HORZ | ADS1115 | A2 | Analog. |
| Right stick | VERT | ADS1115 | A3 | Analog. |
| Right stick | SEL | MiniKit | 16 | Click. Internal pull-up. |
| Both sticks | VCC and GND | 3.3 V rail and GND | — | The pin marked +5V goes to 3.3 V, never 5 V. |
| **ADS1115 converter** |  |  |  |  |
| ADS1115 | VDD | 3.3 V, strip | — | Its own supply only. Nothing else lands on this pad. |
| ADS1115 | GND | Ground, strip | — | Its own ground, plus the ADDR bridge. |
| ADS1115 | SDA | MiniKit | 21 | Shares the bus with the OLED; two wires land on this pin. ADS is 0x48, OLED 0x3C. |
| ADS1115 | SCL | MiniKit | 22 | Two wires on this pin as well. |
| ADS1115 | ADDR | Its own GND pad | — | Sets 0x48. A solder bridge on the board, not a harness wire. ALRT is left open. |
| **GY-521 tilt sensor (optional)** |  |  |  |  |
| GY-521 | VCC | 3.3 V, strip | — | Original tub: VCC, GND, SCL, SDA reach it on a 4-pin header under the ADS1115. Narrow tub: four wires of its own. |
| GY-521 | GND | Ground, strip | — | |
| GY-521 | SDA | MiniKit | 21 | Third device on this pin. MPU-6050 at 0x68 (AD0 open). |
| GY-521 | SCL | MiniKit | 22 | |
| GY-521 | AD0, INT, XDA, XCL | — | — | Leave empty. A longer header strip would tie AD0 and INT into the ADS1115's ADDR and A0. |
| **Display** |  |  |  |  |
| OLED | SDA | MiniKit | 21 | Read the silk on the board; pin order varies between makers. |
| OLED | SCL | MiniKit | 22 |  |
| OLED | VCC and GND | 3.3 V rail and GND | — |  |
| **Switches and buttons** |  |  |  |  |
| Toggle A | Up lug | MiniKit | 26 | Centre lug to GND. |
| Toggle A | Down lug | MiniKit | 13 |  |
| Toggle B | Up lug | MiniKit | 27 | Centre lug to GND. |
| Toggle B | Down lug | MiniKit | 14 |  |
| Left index switch | NO terminal | MiniKit | 17 | D2F-01L: COM to GND, NC left empty. |
| Right index switch | NO terminal | MiniKit | 18 | D2F-01L: COM to GND, NC left empty. Held = tilt steering (with a GY-521). |
| MENU button | One leg | MiniKit | 19 | Opposite-corner leg to GND. |
| OK button | One leg | MiniKit | 23 | Opposite-corner leg to GND. |
| **Sound** |  |  |  |  |
| Piezo buzzer | Either pin | MiniKit | 25 | Other pin to GND. A 100 Ω resistor in series is a cheap safeguard. |

## Pins left alone

  - **GPIO 33** is free for a later input, such as a trim knob.
  - **GPIO 0, 2, 5, 12 and 15** affect how the ESP32 starts up; nothing is wired to them. GPIO 2 also drives the MiniKit's blue LED.
  - **GPIO 34, 35, 36 and 39** are free on every controller with an ADS1115 (all but #1, which still reads its sticks on them). They are input-only with no pull-ups, so they suit another analog input rather than a switch.

## Parts

  - **Boards:** MiniKit, ADS1115 breakout (27.94 × 17.27 mm, two M2 holes 22.86 apart), 2.42" SSD1309 OLED, two Hall sticks on dbenoy breakouts, Adafruit bq25185 charger (#6092), optional GY-521.
  - **Switches:** two toggles, two D2F-01L index switches in the trigger pod, MENU and OK buttons with caps, SS12F15G5 slide switch.
  - **Other:** 1S LiPo, piezo buzzer, two 100 kΩ resistors, one 0.1 µF capacitor, optional 100 Ω, a 10 × 4 hole perfboard strip (narrow tub: 8 × 6), 30 AWG and 26 AWG wire.

## Inside the controller — original tub (A19)

Looking straight down into the open tub, back wall at the top, grip end toward you, drawn to scale from the A11 model and the Hall breakout gerbers. Dashed outlines sit above the floor: the charger on its posts over the battery, and the screen hanging from the bezel.

![inside the controller](diagrams/inside-the-controller.svg)

Shaded paths are channels, not single wires. The teal box in the left corner is the 3.3 V and ground distribution strip; the block facing it across the tub is the ADS1115, which since A16 occupies the space the second strip used to have. The small red block on the MiniKit is the battery divider, built on the header itself. Pale blocks on the MiniKit and the breakouts are pin rows.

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
  - R**right branch** — left strip out to the ADS1115, the right stick and the screen, through the open band between the battery bay and the stick board
  - C**centre corridor** — up between the pedestal leg and the right stick, then along the top of the battery bay wall to the left pin row
  - D**right slot** — shares the corridor, turns east through the 3.8 mm band the smaller breakouts opened up, then up the 2.9 mm slot beside the MiniKit

### Why the rails are split

Ten grounds and four supplies on one tie point is not a solderable joint — but a strip is not a tie point. A 10 × 4 hole scrap of perfboard gives each rail ten holes along one run, which takes the half dozen supplies and grounds this build needs with room between them to work. Since A16 there is one strip rather than two, in the left wing, because the ADS1115 now occupies the space the right strip had. The worst single joint is still four conductors, on the charger's G pad.

It costs nothing electrically because the only meaningful current in the build is the ESP32's, and that now has its own pair. For scale: 100 mm of 30 AWG is 0.034 Ω, so a 250 mA transmit burst makes about 8 mV — and because the ESP32's ADC references an internal bandgap rather than the supply, that droop does not move your stick readings. Everything on the strip draws under 25 mA.

**The two tight spots.** The battery bay wall ends at x 79.7 and the MiniKit starts at x 80, so there is no floor gap on its left side; those wires ride over the top of the bay wall, which stands 5 mm proud of the board. And above y 46 the shoulders pull the cavity in to x 25–115 while the MiniKit already reaches 112.1, making channel D a slot 2.9 mm wide. It is open upward so the bundle stacks rather than spreads; 30 AWG PTFE at about 0.7 mm outside diameter puts twelve wires at roughly 2.8 mm.

## Narrow tub (A24): what changes

![narrow tub layout](diagrams/narrow-tub-layout.png)

The wiring is the same — same pins, same devices — but several boards sit elsewhere, so the routing channels above do not apply. It has its own cut list at the end.

  - **Breadboard (the distribution strip):** on a removable shelf over the battery, left of the charger. 20 mm wide perfboard, 8 × 6 holes, about 23 mm long: three rows of 3.3 V toward the toggle, three of ground toward the sticks. Front edge under the shelf’s lip, two screws through the ends of the back row, opened to 2.2 mm. **M2×4 only: the battery is right underneath.** Its wires leave between the two hooks. To lift the shelf out, undo its one M2×6, slide it 2 mm toward the toggle, then lift.
  - **Piezo:** drops in port-down over the floor grille in the right wing; the ring clip holds its rim with one M2×6, pins up through the opening.
  - **ADS1115:** stands on edge against the right wall, parts facing in, header edge up, VDD end toward the handle. Three 1.5 mm pads; one M2×4 into the upper pad; the right corner lid post holds the lower end. Wire it and screw it in before the piezo and the right stick board go in — the screwdriver comes in from the stick bay.
  - **GY-521:** flat on two posts on the floor of the left wing, turned 90°, header toward the left stick; its four wires run to the breadboard and to GPIO 21/22. File its corners if they touch the wall or the corner post. After first power-up run Diagnostics → Tilt sensor → OK (rest flat, OK; tip right, OK) once.
  - **Grounds:** the screen and toggle A return to the breadboard, not the MiniKit, so each MiniKit GND pin has one job: divider (left row, antenna end), toggle B (left row, 4th from USB), power (right row, antenna end).
  - **GPIO 21 and 22:** each take three wires: screen, ADS1115 and GY-521. Join the three to one short lead, sleeve it, and solder that to the pin.
  - **Right joint post:** braced to the wall. Wires passing to its right go over the web, not along the floor.
  - **Lid:** two extra screws at the joint between the main plate and the screen bezel; nothing to wire.

## Build order

Each step puts in parts that would be unreachable, or would trap a wire, if left until later.

1.  **Flash and calibrate the MiniKit before anything is soldered to it**  
    Bare board on the bench, USB straight into it. A board that will not take firmware is far cheaper to find out about now than after forty wires are on it, and from here on every step below can be checked on the spot from MENU → Diagnostics rather than saving one moment of truth for the end.  
      
    Build the battery divider now as well, while meter and supply leads can still reach it. R2 and the 0.1 µF across GPIO 32 to the GND pin three positions away in the same column; R1 soldered to the GPIO 32 pin with its far end left as a flying lead, which goes to the charger's BAT pad much later at step 8. Then flash `Controller_Bench`, run its **b** sweep with the supply driving R1's flying lead, send `f` to fit and save, and reflash `ESPNOW_Gamepad_Controller`. Confirm the splash, and set it aside.  
      
    Doing the sweep here rather than in the tub is deliberate. It needs supply leads, meter leads and USB connected at once with a hand free to type, which is miserable around a populated tub; and in service R1 hangs off the charger's BAT pad, so with USB plugged in the charger is driving the very node you are trying to measure.  
      
    Two things silently throw the fit away. **"Erase All Flash Before Sketch Upload" must stay off** for the reflash. And both sketches must be built with the same board selection and **the same partition scheme**, or the NVS partition lands at a different offset and the stored keys are gone. Full procedure below.
2.  **Back-wall parts first**  
    Slide switch, both toggles and the piezo. They are the only parts you cannot reach once the charger and MiniKit are in. Push the slide switch through from outside and secure it with its nuts, seat the toggles, press the piezo into its cradle with the leads pointing back into the tub (narrow tub: the piezo drops in from above, under its ring clip, after the ADS1115 at step 10). While the switch is still loose, meter which outer lug the knob selects at OFF: that is the one that goes to ground.
3.  **Pre-wire on the bench**  
    Solder the full cut length to every component before it goes in. The stick breakouts have 4 mm of clearance underneath once mounted — you will not be soldering JP1 in place.  
      
    If you are binding wires into looms, **thread the sleeves on before the second end is soldered**: a 5 mm collar will not go onto a bundle that is captive at both ends. Short lengths of heat-shrink used *unshrunk* make good collars — 2 mm bore passes four 30 AWG wires, 1.5 mm a pair. Left unshrunk they still let a bundle flatten into a narrow channel, where a shrunk collar locks a round cross-section that will not. Thread on one or two more than you think you need. Do any actual shrinking on the assembly jig (J5, or J10 for the narrow tub), never in the tub: PLA softens around 60 °C and a heat gun runs far above that.
4.  **Make up the strip**  
    A 10 × 4 hole scrap of perfboard, about 25 × 10 mm, for the left wing (narrow tub: 8 × 6 holes of 20 mm wide perfboard, on the shelf over the battery). One row for 3.3 V, another for ground. It sits flat in the corner with 19.6 mm of headroom, so stand-offs or a dab of VHB is enough. There is no right-hand strip since A16: the ADS1115 has that space, and the right-hand loads run back across to this one.  
      
    **Thread a bare solid wire down each row rather than bridging pad to pad.** 22 AWG tinned copper, through the holes, soldered along its length. This matters more than it sounds. On a bridged strip the mechanical joint and the electrical connection are two separate things: a wire can be soldered firmly into its own hole and still sit on an island, because what joins that pad to the rail is a different bead of solder that may not have flowed. It looks right, it holds a tug, and it conducts nothing. With a bus wire there is only one joint, so soldering the wire to it *is* connecting it — and the extra thermal mass makes landing 30 AWG easier, not harder.  
      
    Both faults found on the second controller were this: a cold joint on the trunk feed that read 100–126 kΩ, and two pod switch grounds that looked soldered but never reached the rail.
5.  **Battery, then charger**  
    Drop the battery in and route the JST lead out to the front-right corner. Mount the charger on its two M2 posts — it sits at Z 13.2 directly over the battery, so that lead must already be clear of the posts. Those posts, at plan y 4.8, and a ledge on the bay's far wall at plan y 11.8 to 13.0 are the only things carrying it: the last 18.5 mm of the board overhangs the bay with nothing beneath it, because the battery tops out at Z 12.5 and the board sits at 13.2. That is fine in service, where nothing presses on it, but **prop the free end before soldering to its pads**, on the bench and in the tub alike.
6.  **MiniKit power pair, on its own**  
    A dedicated 3.3 V and ground pair from the charger pads straight to the MiniKit's right pin row. 26 AWG. This pair carries the whole ESP-NOW transmit burst and must not share a conductor with anything else — that is the entire reason the rest of the grounds can be split without consequence.
7.  **One trunk pair out to the strip**  
    A 3.3 V and ground pair from the charger pads to the left strip. Everything quiet hangs off it: both sticks, the OLED, the pod, the buttons, the piezo return and the ADS1115. What matters is that this pair stays separate from the MiniKit's own power pair above, not how many strips there are.
8.  **Divider on the header**  
    R2 and the 0.1 µF across GPIO 32 to the GND pin three positions away in the same column, R1 from the GPIO 32 pin out to a short wire to the charger BAT pad. Check the tap reads about half the battery voltage before the MiniKit is powered.
9.  **MiniKit last of the boards**  
    Its left pin row sits against the battery bay wall with 0.3 mm of gap, so those wires drop in over the top of the wall. Land them before the board is screwed down, and do the right pin row before the right stick board blocks the slot. That wall is a printed edge and its layer lines are mildly abrasive, so a longer sleeve, 10 to 15 mm, where the loom crosses it does bundling and abrasion protection in one.
10. **ADS1115 in the right wing**  
    Narrow tub: on edge against the right wall, see *Narrow tub*, and before the right stick board. Original tub: two M2 screws into the posts at x 112.07 and 134.93, hole line at plan y 52. Solder its wires before mounting: the board cantilevers off one edge and the third pad only steadies it. Bridge ADDR to its own GND pad for address 0x48. Its supply pair runs back to the single strip in the left wing, as does everything else on this side of the tub.
11. **Stick boards, buttons and pod**  
    Pod wires up through the floor holes first, then the buttons, then the breakouts last so their harnesses lie in the space underneath. The breakouts are symmetric left to right, so either board fits either side; the JP1 mark engraved on the floor shows which end the connector goes.
12. **Domes go on BEFORE the plate**  
    The domes are 26 mm wide and the stick holes 23.5 mm, so a dome cannot be fitted through the plate from above. Press both domes onto the stick shafts first, then lower the plate over them. The holes are coned underneath to clear the domes, so the plate lifts off for service with the domes in place.
13. **Screen on the bezel**  
    Four wires long enough to lift the bezel clear and set it aside with the screen still attached. Stranded, not solid — these flex every time you open it.  
      
    Three of the four travel together: GND, SDA and SCL all take channel C to the MiniKit, 60 mm, and only VCC runs channel R to the left strip, 125 mm. Grounding the screen at the MiniKit rather than the strip is deliberate — it is the shorter run, it keeps the display's return off the shared rail, and it puts the I2C pair alongside its own ground for the whole length, which is the arrangement worth having. Bind those three as one bundle and let VCC go its own way. **Do not twist SDA against SCL.** They are two single-ended signals that both return through ground, so twisting them shrinks no loop and does nothing but maximise coupling between the fastest aggressor on the bus and the line least able to resist it — open-drain, held high by a passive pull-up. A loose bundle that includes the ground wire is the right arrangement. At 60 mm none of this is load-bearing, but the habit is.
14. **Check before closing**  
    **Measure every conductor that lands on the strip from its far end back to the charger pad**, in ohms, and read the number — see step 2 of first power-up for why the beeper is not enough. Walking the rows pad to pad is not the same test: it proves the rail, not that your wire reached it, and a wire soldered to an island passes the first and fails the second. Expect well under an ohm on each. Then 3.3 V at both JP1s and the screen, divider tap sane, and the slide switch actually killing the rail.

## First power-up

Do this with the case still open. Several of these are awkward or impossible once the plate is on, and the order is chosen so each step is safe to attempt only after the one before it passed. The firmware is already on the MiniKit by now, loaded bare before any wiring along with the divider fit, so from the screen onwards every check has a page under MENU → Diagnostics behind it.

1.  **Before power**  
    Meter across the 3.3 V rail and ground: it must not be a short. Then check the battery's red and black against the + and - marks beside the 6092's JST socket, before the plug goes anywhere near it.
2.  **USB only, no battery**  
    3.3 V at the charger's 3V pad, and the same at the left strip. The strip reading nothing means its trunk pair, not the charger.  
      
    **Measure the strip's rails in ohms and read the number, rather than trusting a continuity beeper or your eyes.** A cold joint on the trunk pair can look perfectly soldered and still measure 100 to 130 kΩ — not an open, so it does not present as an obvious fault, but nowhere near able to carry a rail. Downstream it looks like this: the charger pad reads a healthy 3.3 V, the strip's own two rails sit less than a volt apart, and anything powered from the strip is dead while anything grounded elsewhere looks fine. On this bus an unpowered device also drags SDA and SCL to about 0.64 V below the rail, because the pull-ups feed backwards through its ESD clamps — idle lines at 2.66 V instead of 3.3 are that fingerprint. Expect well under an ohm end to end; remelt anything that is not.
3.  **Slide switch**  
    With USB still in, the switch should take the strip to 0 V and back. The charge LED stays on either way, because the switch only pulls EN.
4.  **Battery in**  
    Unplug USB. The controller should run on the battery with the switch on. Plug USB back in and confirm it charges while running.
5.  **Screen**  
    The splash should appear within a second of power-up, and it names the stick source the firmware found. Nothing at all is usually the screen's 3.3 V pair, or SDA and SCL swapped; a garbled or shifted image is the SSD1309 wanting `SSD1309_ALT_INIT` uncommented. Diagnostics → Display test walks a filled field, a checkerboard and a frame across it to find dead rows. Everything below this point is read off this screen, so it has to work first.
6.  **Divider reading**  
    A check now, not a procedure — the fit was made at step 1 of the build order, before installation. Diagnostics → Battery should show a `cal` line carrying your stored slope and offset rather than falling back to the nominal 2.000 ratio, and the pack voltage it reports should agree with a meter at the JST. Expected tap: 2.10 V at 4.2, 1.75 V at 3.5, 1.65 V at 3.3. No `cal` line means the reflash wiped NVS; a reading out by roughly half means R1 has come adrift. Full procedure below.
7.  **Converter before sticks**  
    Diagnostics → I2C & converter. It should list 3C and 48 (and 68 with a GY-521) and read `src: ADS1115`. A missing 48 is SDA, SCL, the supply pair or the ADDR bridge, and says nothing about the sticks — fix it before reading anything further. Until the converter answers once, the firmware believes it is on the first controller and reads GPIO 34–39, which are soldered to nothing here, so do not connect to a car before this passes.
8.  **Stick supply and sweep**  
    3.3 V at both JP1 VCC pins. Then sweep each axis on that same screen and watch the ends: full travel should run close to 0 V and close to the supply, with no flat spot at either end. Those are the endpoints the calibration is built on, so run Calibrate sticks next.
9.  **Every switch at once**  
    Diagnostics → Buttons & switches shows all ten digital inputs as labels that invert when pressed. Work along them: both toggles through all three positions, both stick clicks, both index switches, MENU and OK. A label stuck on at rest has its COM on the NC terminal instead of NO. Hold MENU to leave, since MENU is one of the ten under test.
10. **Piezo**  
    Diagnostics → Buzzer test plays the info, warn and urgent tones in turn.
11. **Tilt sensor, if fitted**  
    Diagnostics → Tilt sensor: the title shows the chip ID (`Tilt sensor 0x68`). Narrow tub, or any GY-521 not mounted the A19 way: press OK and run the orientation set-up. Then roll should read positive turning clockwise. "Not answering" with 0x68 in the I2C list is a poor contact at boot: power-cycle and reflow its joints.
12. **Link and failsafe**  
    Pair to the car and drive it, then switch the controller off and confirm the car goes to neutral within about 250 ms.

### Calibrating the battery reading

One measured line corrects both the divider's real ratio (1 % resistors land between about 1.98 and 2.02) and the ESP32 converter's own gain and offset error. It is made once, before installation (build order step 1), with `Controller_Bench`, the only sketch that writes `vslope` and `voff`:

1.  Drive the top of R1 (its flying lead), never the GPIO 32 pin, from a supply or the pack. **Never above 4.2 V.**
2.  Run the Bench's **b** sweep: enter the metered voltage at several points between about 3.3 and 4.2 V. It prints the per-point error so a bad reading stands out.
3.  **f** fits and saves. **p** prints the result — write it down, so a wiped NVS is obvious later.
4.  Reflash `ESPNOW_Gamepad_Controller` with "Erase All Flash" off and the same partition scheme.

Expect a slope near 0.002: controller #1 measured `pack = 0.001985 × mV + 0.0345`. **A slope near 0.001 means the supply drove the tap instead of R1** — it still fits cleanly, so check the number. The firmware warns below 3.5 V (`VBAT_LOW_V`).

## Wire cut list — original tub (A19)

Narrow tub: use its own list below.


**Run** is the routed path from solder point to destination, including the climb onto the board. **Cut** adds slack for stripping, a service loop and dressing, rounded up to 5 mm. Both in millimetres; 40 wires, about 4.05 m in total. The six runs that cross to the right-hand side are the long ones; measure them in the tub before cutting rather than trusting the estimate. Use 30 AWG stranded throughout except the MiniKit power pair, which is 26 AWG.

| Wire | From | Ch | To | Run | Cut |
| --- | --- | --- | --- | --- | --- |
| **Power and distribution** |  |  |  |  |  |
| Battery lead | Battery JST-PH | direct | Charger BATT socket | 8 | 35 |
| MiniKit 3V3 | Charger 3V pad | A | MiniKit 3V3 · right pin row | 56 | 85 |
| MiniKit GND | Charger G pad | A | MiniKit GND · right pin row | 56 | 85 |
| Switch EN | Charger EN pad | A | Slide switch centre lug | 58 | 85 |
| Switch return | Slide switch OFF lug | A | Charger G pad | 58 | 85 |
| Divider feed | Charger BAT pad | A | R1 on the header | 27 | 55 |
| Trunk L + | Charger 3V pad | L | Left strip | 72 | 100 |
| Trunk L − | Charger G pad | L | Left strip | 72 | 100 |
| Trunk R + | Left strip | R | ADS1115 VDD pad | 140 | 170 |
| Trunk R − | Left strip | R | ADS1115 GND pad | 140 | 170 |
| **Hall thumbsticks** |  |  |  |  |  |
| L stick VCC | Left breakout JP1 | direct | Left strip | 38 | 65 |
| L stick GND | Left breakout JP1 | direct | Left strip | 38 | 65 |
| L stick HORZ | Left breakout JP1 | across the front | ADS1115 A0 | 95 | 125 |
| L stick VERT | Left breakout JP1 | across the front | ADS1115 A1 | 95 | 125 |
| L stick SEL | Left breakout JP1 | C | GPIO 4 · left pin row | 101 | 130 |
| R stick VCC | Right breakout JP1 | R | Left strip | 105 | 135 |
| R stick GND | Right breakout JP1 | R | Left strip | 105 | 135 |
| R stick HORZ | Right breakout JP1 | direct | ADS1115 A2 | 40 | 65 |
| R stick VERT | Right breakout JP1 | direct | ADS1115 A3 | 40 | 65 |
| R stick SEL | Right breakout JP1 | C | GPIO 16 · left pin row | 83 | 110 |
| **Screen** |  |  |  |  |  |
| OLED VCC | Screen header | R | Left strip | 125 | 160 |
| OLED GND | Screen header | C | MiniKit spare GND pin | 60 | 100 |
| **ADS1115 converter** |  |  |  |  |  |
| ADS SDA | ADS1115 SDA pad | D | GPIO 21, alongside the OLED wire | 60 | 85 |
| ADS SCL | ADS1115 SCL pad | D | GPIO 22, alongside the OLED wire | 60 | 85 |
| OLED SDA | Screen header | C | GPIO 21 · left pin row | 60 | 100 |
| OLED SCL | Screen header | C | GPIO 22 · left pin row | 60 | 100 |
| **Switches** |  |  |  |  |  |
| Toggle A up | Toggle A up lug | A | GPIO 26 · right pin row | 110 | 135 |
| Toggle A down | Toggle A down lug | A | GPIO 13 · right pin row | 110 | 135 |
| Toggle A com | Toggle A centre | A | MiniKit spare GND pin | 81 | 110 |
| Toggle B up | Toggle B up lug | direct | GPIO 27 · left pin row | 46 | 75 |
| Toggle B down | Toggle B down lug | direct | GPIO 14 · right pin row | 41 | 70 |
| Toggle B com | Toggle B centre | direct | MiniKit spare GND pin | 42 | 70 |
| **Pod and buttons** |  |  |  |  |  |
| L index NO | Pod, through front hole | C | GPIO 17 · left pin row | 54 | 80 |
| R index NO | Pod, through rear hole | D | GPIO 18 · right pin row | 104 | 130 |
| Pod COM | Pod, both COM | direct | Left strip | 59 | 85 |
| MENU | MENU leg | D | GPIO 19 · right pin row | 90 | 115 |
| OK | OK leg | D | GPIO 23 · right pin row | 104 | 130 |
| Button GND | MENU+OK opposite legs | direct | Left strip | 61 | 90 |
| **Piezo** |  |  |  |  |  |
| Piezo + | Piezo lead | L | GPIO 25 · left pin row | 92 | 120 |
| Piezo − | Piezo lead | direct | Left strip | 13 | 40 |

## Wire cut list — narrow tub (A24)

44 wires, about 5.1 m in total, in millimetres. Used for controller #3 (27 Dec 2026), where these lengths were close enough throughout. Lengths include about 25 mm for stripping and dressing, and 30 to 40 mm more on every breadboard wire so the shelf can lift out. Use 30 AWG stranded except where marked. The battery plugs into the charger with its own lead.

Lay each wire on the assembly platform (J10) before cutting. Fit the slide switch and toggle wires in the tub itself: the platform has no walls to hold those switches. Colours are a suggestion; label both ends of the four stick-axis wires, since left and right share colours.

| Wire | From | To | Colour | Cut |
| --- | --- | --- | --- | --- |
| **Power, around the charger** |  |  |  |  |
| MiniKit 3V3 | Charger 3V | MiniKit 3V3 | Red, 26 AWG | 85 |
| MiniKit GND | Charger G | MiniKit GND, right row, antenna end | Black, 26 AWG | 85 |
| Switch EN | Charger EN | Slide switch, centre lug | White | 85 |
| Switch return | Slide switch, OFF lug | Charger G | Black | 85 |
| Divider feed | Charger BAT | R1 on the divider | Orange | 55 |
| Breadboard + | Charger 3V | Breadboard 3.3 V | Red | 70 |
| Breadboard − | Charger G | Breadboard ground | Black | 70 |
| **Left side to the breadboard** |  |  |  |  |
| L stick VCC | Left stick JP1 | Breadboard 3.3 V | Red | 115 |
| L stick GND | Left stick JP1 | Breadboard ground | Black | 115 |
| GY VCC | GY-521 VCC | Breadboard 3.3 V | Red | 130 |
| GY GND | GY-521 GND | Breadboard ground | Black | 130 |
| Toggle A com | Toggle A centre lug | Breadboard ground | Black | 75 |
| **Centre** |  |  |  |  |
| Pod COM | Pod, both COM | Breadboard ground | Black | 135 |
| Button GND | MENU, ground leg | Breadboard ground | Black | 140 |
| Button link | MENU, ground leg | OK, ground leg | Black | 40 |
| OLED VCC | Screen header | Breadboard 3.3 V | Red | 130 |
| OLED GND | Screen header | Breadboard ground | Black | 130 |
| OLED SDA | Screen header | GPIO 21 | Green | 130 |
| OLED SCL | Screen header | GPIO 22 | Yellow | 130 |
| **Right side to the breadboard** |  |  |  |  |
| R stick VCC | Right stick JP1 | Breadboard 3.3 V | Red | 160 |
| R stick GND | Right stick JP1 | Breadboard ground | Black | 160 |
| ADS VDD | ADS1115 VDD | Breadboard 3.3 V | Red | 205 |
| ADS GND | ADS1115 GND | Breadboard ground | Black | 205 |
| Piezo − | Piezo pin | Breadboard ground | Black | 185 |
| **Stick axes to the ADS1115** |  |  |  |  |
| L stick HORZ | Left stick JP1 | ADS1115 A0 | Blue | 145 |
| L stick VERT | Left stick JP1 | ADS1115 A1 | White | 145 |
| R stick HORZ | Right stick JP1 | ADS1115 A2 | Blue | 75 |
| R stick VERT | Right stick JP1 | ADS1115 A3 | White | 75 |
| **Signals to the MiniKit** |  |  |  |  |
| ADS SDA | ADS1115 SDA | GPIO 21 | Green | 125 |
| ADS SCL | ADS1115 SCL | GPIO 22 | Yellow | 125 |
| GY SDA | GY-521 SDA | GPIO 21 | Green | 130 |
| GY SCL | GY-521 SCL | GPIO 22 | Yellow | 130 |
| L stick SEL | Left stick JP1 | GPIO 4 | Violet | 130 |
| R stick SEL | Right stick JP1 | GPIO 16 | Violet | 110 |
| MENU | MENU, signal leg | GPIO 19 | White | 115 |
| OK | OK, signal leg | GPIO 23 | Violet | 130 |
| L index NO | Pod, front hole | GPIO 17 | White | 80 |
| R index NO | Pod, rear hole | GPIO 18 | Violet | 130 |
| Toggle A up | Toggle A up lug | GPIO 26 | White | 135 |
| Toggle A down | Toggle A down lug | GPIO 13 | Violet | 135 |
| Toggle B up | Toggle B up lug | GPIO 27 | White | 75 |
| Toggle B down | Toggle B down lug | GPIO 14 | Violet | 70 |
| Toggle B com | Toggle B centre lug | MiniKit GND, left row, 4th from USB | Black | 70 |
| Piezo + | Piezo pin | GPIO 25 | Orange | 115 |
