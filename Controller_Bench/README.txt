Controller_Bench  -  bench test and calibration tool
====================================================

A companion sketch to ESPNOW_Gamepad_Controller.  Same pins, same U8g2
SSD1309 constructor, same ESP32 core 3.0.7, and the same NVS namespace
("gamepad"), so the stick calibration it saves is read straight back by the
main firmware with no extra work.


INSTALLING
----------
1. Copy the Controller_Bench folder next to your other sketches.
2. Copy Controller_Config.h from ESPNOW_Gamepad_Controller into it.  The
   sketch picks it up with __has_include, so the pin map stays in one place.
   Without that file it falls back to the same values written inline and
   still compiles.
3. Needs only U8g2 and Preferences, both already used by the main sketch.
4. Open the Serial Monitor at 115200, line ending Newline.  Send a single
   letter and Enter.


THE MENU
--------
  m   monitor every input live, on serial and the OLED at once
  b   battery sweep and least-squares fit
  s   stick calibration
  c   input coverage test
  z   buzzer test
  d   I2C scan and display patterns
  p   print what is currently stored
  w   wipe stored calibration


BATTERY SWEEP  (menu b)
-----------------------
SAFETY: drive the TOP of the divider, never the pin, and keep the supply at
or below 4.2 V.  The tap is half the input and the ESP32's absolute maximum
on any pin is 3.6 V, so 7.2 V in is already at the limit.  If the supply and
the MiniKit are powered separately, bond their grounds first.

Set a voltage, let it settle, type the meter reading, press Enter.  Work down
from about 4.2 to 3.2 in steps of 0.1 or 0.2.  Then send f.

It fits pack = a * mV + b over every point rather than just two, and prints
the per-point error so a bad reading stands out.  It also prints what a
single fixed ratio would have been, next to the nominal 2.0000, which tells
you how far off the resistors and the ADC actually are.  Saved as the NVS
floats vslope and voff.

Worst error over 30 mV usually means the supply had not settled when you
typed, not a bad divider.


STICK CALIBRATION  (menu s)
---------------------------
Three phases.  Hands off while it measures centre and rest jitter, then sweep
both sticks through their full travel including the corners and press OK,
then hold both sticks up and to the right and press OK so it can work out
which way each axis runs.

It reports the span each axis actually used as a percentage of the ADC range.
Hall sticks commonly use 60 to 80 percent.  Well under half points at a
supply or wiring fault rather than a bad stick.

It also suggests a STICK_DEADZONE from the jitter it measured at rest, and
prints it next to the value currently in Controller_Config.h.

Saved as the NVS key "cal", byte-for-byte the StickCal[4] the main firmware
already loads.


INPUT COVERAGE  (menu c)
------------------------
Ticks off each of the six buttons once seen pressed, and each toggle once all
three of its positions have been seen.  Twelve states in total.  It tells you
when every control has been proven, instead of leaving you to remember.

If a toggle ever reads both ends closed at once it says so: that is the
centre lug not reaching ground.


USING THE BATTERY CALIBRATION IN THE MAIN FIRMWARE
--------------------------------------------------
ESPNOW_Gamepad_Controller currently hardcodes the 2.000 ratio and reads a
single sample.  Three small changes make it use the fit and steady the
reading.

1. Near the other globals:

     float vSlope = 0.0f, vOffset = 0.0f;

2. In setup(), just after loadCalibration():

     vSlope  = prefs.getFloat("vslope", 0.0f);
     vOffset = prefs.getFloat("voff", 0.0f);

3. Replace the first line of readTxBattery():

     // was:
     float v = analogReadMilliVolts(PIN_VBAT) / 1000.0 * (VBAT_R1 + VBAT_R2) / VBAT_R2;

     // now:
     uint32_t sum = 0;
     for (int i = 0; i < 16; i++) sum += analogReadMilliVolts(PIN_VBAT);
     uint32_t mv = sum / 16;
     float v = (vSlope > 0.0f) ? (vSlope * mv + vOffset)
                               : (mv / 1000.0f * (VBAT_R1 + VBAT_R2) / VBAT_R2);

The fallback keeps the old behaviour on a controller that has never been
calibrated, so nothing breaks if NVS is empty.

Averaging matters more than it looks: the pack sags on every transmit burst,
and the existing single-sample read is what produces a battery figure that
jumps around in time with the radio.


NOTES
-----
GPIO 32 and all four stick pins are on ADC1.  ADC2 is unusable while the
radio is on, which is why nothing in this build reads it.

Allow about 25 ms after power-up before the first battery reading means
anything.  The divider's 50 kohm source impedance against the 0.1 uF at the
pin is a 5 ms time constant.

The display test ends with a border frame.  If the border is clipped, the
panel wants the other init sequence: uncomment SSD1309_ALT_INIT in
Controller_Config.h and reflash.
