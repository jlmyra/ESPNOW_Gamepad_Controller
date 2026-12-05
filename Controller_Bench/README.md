# Controller_Bench — battery calibration and bench checks

A companion sketch to `ESPNOW_Gamepad_Controller`. Same pins, same U8g2 SSD1309
constructor, same ESP32 core 3.0.7, and the same NVS namespace (`gamepad`), so what
it saves is read straight back by the main firmware with no extra work.

## What this is still for

Most of what this sketch used to do now lives in the firmware's own **MENU →
Diagnostics**, where it is available on a finished controller rather than only on one
still open on the bench. Three things are still only here:

| Menu | Why it is still here |
|---|---|
| `b` battery sweep | **The main reason to keep this sketch.** The firmware reads the fit but cannot produce it — typing meter readings needs a keyboard, and the controller has two buttons and a stick |
| `c` input coverage | The firmware shows every input live, but does not tick off that all twelve states have actually been exercised |
| `z` buzzer sweep | The firmware plays the three fixed tones; only this sweeps 1000–5000 Hz to find where the piezo is loudest |

Everything else — stick calibration, live monitoring, the I2C scan, the display
patterns — is in Diagnostics and is better there. In particular, **calibrate sticks
from the firmware, not from here**: see the warning below.

## On the ADS1115 controller

At start-up the sketch probes the bus for an ADS1115 at `0x48` and says which
controller it is talking to. It does not read the converter — a bare bus probe is
enough, and no ADS library is needed.

The battery sweep, the input coverage test and the buzzer sweep behave the same on
both controllers; none of them goes near the sticks, and GPIO 32 is on ADC1 either
way. **The two stick menus do not apply when the converter is present**, and the
sketch now says so and stops rather than appearing to work:

- **`s` stick calibration** saves under the key `cal`. A converter controller's
  firmware reads `cal16`, so the result would be discarded without a word. Use
  **MENU → Calibrate sticks** in the firmware instead, on either controller — it
  writes whichever key matches the board it is running on, and it runs on an
  assembled controller rather than a bench.
- **`m` monitor** reads GPIO 34–39 directly, which are soldered to nothing on that
  board, so it would report floating pins as stick position. Use
  **Diagnostics → Stick test**.

### Resetting a converter board

`hasads` is a one-way latch: once a board has seen an ADS1115 the firmware keeps
insisting on it, and refuses to fall back to unconnected pins that can read as full
throttle. **`w` is the way to clear it.** It removes every key the firmware reads —
`cal`, `cal16`, `hasads`, `vslope` and `voff` — and lists them before asking.

Erasing the whole NVS partition would also work, but it takes the battery fit with
it, and that costs twenty minutes with a meter to recreate.

## Installing

1. Open `Controller_Bench/` as its own sketch.
2. It picks up `Controller_Config.h` from the parent folder with `__has_include`, so
   the pin map stays in one place. Without that file it falls back to the same values
   written inline and still compiles.
3. Needs only U8g2 and Preferences, both already used by the main sketch.
4. Open the Serial Monitor at **115200**, line ending Newline. Send a single letter
   and Enter.

## The menu

```
  m   monitor every input live, on serial and the OLED at once   (superseded)
  b   battery sweep and least-squares fit
  s   stick calibration                                          (superseded)
  c   input coverage test
  z   buzzer test, including a 1000-5000 Hz sweep
  d   I2C scan and display patterns                              (superseded)
  p   print what is currently stored
  w   wipe all stored calibration, including the hasads latch
```

`m` and `s` stop with an explanation when an ADS1115 is on the bus.

## Battery sweep (menu `b`)

**SAFETY: drive the TOP of the divider, never the pin, and keep the supply at or below
4.2 V.** The tap is half the input and the ESP32's absolute maximum on any pin is
3.6 V, so 7.2 V in is already at the limit. If the supply and the MiniKit are powered
separately, bond their grounds first.

Set a voltage, let it settle, type the meter reading, press Enter. Work down from
about 4.2 to 3.2 in steps of 0.1 or 0.2. Then send `f`.

It fits `pack = a * mV + b` over every point rather than just two, and prints the
per-point error so a bad reading stands out. It also prints what a single fixed ratio
would have been, next to the nominal 2.0000, which tells you how far off the resistors
and the ADC actually are. Saved as the NVS floats `vslope` and `voff`.

Worst error over 30 mV usually means the supply had not settled when you typed, not a
bad divider.

**The firmware already uses this.** `readTxBattery()` averages 16 samples and applies
`vslope`/`voff` when they are present, falling back to the nominal 2.000 ratio when
they are not — so a controller that has never been swept still works. Nothing needs
editing after a sweep; the firmware picks the fit up at the next boot. Diagnostics →
Battery shows which of the two it is using.

## Input coverage (menu `c`)

Ticks off each of the six buttons once seen pressed, and each toggle once all three of
its positions have been seen. Twelve states in total. It tells you when every control
has been proven, instead of leaving you to remember.

If a toggle ever reads both ends closed at once it says so: that is the centre lug not
reaching ground.

## Stick calibration (menu `s`) — superseded

Kept because it still works on the first controller, but the firmware's own
**MENU → Calibrate sticks** does the same three phases, writes the correct key for
whichever board it is on, and is available on an assembled controller. Prefer it.

What this one reports that the firmware does not: the span each axis actually used as
a percentage of the ADC range, and a suggested `STICK_DEADZONE` from the measured rest
jitter. Hall sticks commonly use 60 to 80 percent; well under half points at a supply
or wiring fault rather than a bad stick.

## Notes

GPIO 32 and all four of the first controller's stick pins are on ADC1. ADC2 is
unusable while the radio is on, which is why nothing in this build reads it.

Allow about 25 ms after power-up before the first battery reading means anything. The
divider's 50 kΩ source impedance against the 0.1 µF at the pin is a 5 ms time constant.

The display test ends with a border frame. If the border is clipped, the panel wants
the other init sequence: uncomment `SSD1309_ALT_INIT` in `Controller_Config.h` and
reflash.
