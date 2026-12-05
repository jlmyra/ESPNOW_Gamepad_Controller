/* ============================================================================
 * Controller_Bench - bench test and calibration tool
 *
 * Companion to ESPNOW_Gamepad_Controller.  Same pins, same libraries, same
 * NVS namespace, so anything it saves is picked up by the main firmware.
 *
 * Board:     MH-ET LIVE MiniKit (classic ESP32), Arduino core 3.0.7 or newer
 * Display:   2.42" SSD1309 over I2C, U8g2
 * Serial:    115200, menu driven.  Send a single letter, then Enter.
 *
 * Drop this in a folder next to a copy of Controller_Config.h and it uses the
 * real pin map.  Without that file it falls back to the same values inline, so
 * it still compiles on its own.
 *
 * SAFETY, battery calibration:  drive the TOP of the divider, never the pin.
 * Keep the supply at or below 4.2 V.  The tap is half the input, and the
 * ESP32's absolute maximum on any pin is 3.6 V, so 7.2 V in is already at the
 * limit.  If the supply and the MiniKit are powered separately, bond their
 * grounds before connecting anything.
 * ========================================================================= */

#include <Wire.h>
#include <Preferences.h>
#include <U8g2lib.h>

#if __has_include("Controller_Config.h")
  #include "Controller_Config.h"
#else
  #define PIN_LEFT_Y      36
  #define PIN_LEFT_X      39
  #define PIN_RIGHT_Y     34
  #define PIN_RIGHT_X     35
  #define PIN_VBAT        32
  #define PIN_SW_A_UP     26
  #define PIN_SW_A_DOWN   13
  #define PIN_SW_B_UP     27
  #define PIN_SW_B_DOWN   14
  #define PIN_CLICK_L      4
  #define PIN_CLICK_R     16
  #define PIN_SHOULDER_L  17
  #define PIN_SHOULDER_R  18
  #define PIN_TOP_1       19
  #define PIN_TOP_2       23
  #define PIN_BUZZER      25
  #define PIN_I2C_SDA     21
  #define PIN_I2C_SCL     22
  #define BUZZER_PASSIVE
  #define TONE_URGENT     4000
  #define TONE_WARN       2700
  #define TONE_INFO       3300
  #define VBAT_R1         100000.0
  #define VBAT_R2         100000.0
  #define STICK_DEADZONE  60
#endif

#ifndef ADS1115_ADDR         // absent from a Controller_Config.h predating the converter
  #define ADS1115_ADDR  0x48
#endif

U8G2_SSD1309_128X64_NONAME0_F_HW_I2C display(U8G2_R0, U8X8_PIN_NONE);
Preferences prefs;

// ---- axis layout, identical to the main sketch so "cal" stays compatible ----
enum Axis { AX_LY = 0, AX_LX, AX_RY, AX_RX, AXIS_COUNT };
const uint8_t AXIS_PIN[AXIS_COUNT]  = {PIN_LEFT_Y, PIN_LEFT_X, PIN_RIGHT_Y, PIN_RIGHT_X};
const char   *AXIS_NAME[AXIS_COUNT] = {"LY", "LX", "RY", "RX"};

struct StickCal {          // byte-for-byte the same as ESPNOW_Gamepad_Controller
  int16_t min;
  int16_t mid;
  int16_t max;
  bool    reverse;
};
StickCal cal[AXIS_COUNT];

// ---- digital inputs ---------------------------------------------------------
struct Btn { uint8_t pin; const char *name; };
const Btn BTN[] = {
  {PIN_CLICK_L,    "click L"},
  {PIN_CLICK_R,    "click R"},
  {PIN_SHOULDER_L, "index L"},
  {PIN_SHOULDER_R, "index R"},
  {PIN_TOP_1,      "MENU"},
  {PIN_TOP_2,      "OK"},
};
const int BTN_COUNT = sizeof(BTN) / sizeof(BTN[0]);

// ---- battery calibration ----------------------------------------------------
float vSlope = 0.0f;       // volts per mV at the pin;  0 = not calibrated
float vOffset = 0.0f;

// ---- which controller is this? ----------------------------------------------
// This sketch reads the sticks on the ESP32's own converter.  The second
// controller reads them through an ADS1115 at 0x48 and leaves GPIO 34-39
// soldered to nothing, which makes two menu entries here worse than useless on
// that board: 's' would save under the key "cal", which that firmware never
// reads, and 'm' would report floating pins as stick position.  A bare bus
// probe tells the two apart, so no ADS library is needed.
//
// Everything this sketch is actually for - the battery sweep on GPIO 32, the
// input coverage test and the buzzer sweep - is the same on both controllers.
bool adsPresent = false;

// ============================================================================
//                              SMALL HELPERS
// ============================================================================

void buzzOn(uint16_t f) {
#ifdef BUZZER_PASSIVE
  ledcWriteTone(PIN_BUZZER, f);
#else
  digitalWrite(PIN_BUZZER, BUZZER_ON_LEVEL);
#endif
}
void buzzOff() {
#ifdef BUZZER_PASSIVE
  ledcWriteTone(PIN_BUZZER, 0);
#else
  digitalWrite(PIN_BUZZER, !BUZZER_ON_LEVEL);
#endif
}
void beep(uint16_t f, uint16_t ms) { buzzOn(f); delay(ms); buzzOff(); }

// True when an ADS1115 answers at its address, i.e. this is the converter
// controller and the stick menus below do not apply to it.
bool probeAds() {
  Wire.beginTransmission(ADS1115_ADDR);
  return Wire.endTransmission() == 0;
}

// Used by the two stick menus.  Returns true when the caller should stop.
bool stickMenuBlocked(const char *what) {
  if (!adsPresent) return false;
  Serial.printf("\n  %s is not meaningful on this controller.\n", what);
  Serial.println(F("  An ADS1115 answered at 0x48, so the sticks are read through the"));
  Serial.println(F("  converter and GPIO 34-39 are unconnected on this board."));
  Serial.println(F("  Calibrate from the firmware instead: MENU > Calibrate sticks,"));
  Serial.println(F("  which writes the key that matches whichever board it runs on.\n"));
  show2("ADS BOARD", "use the firmware");
  return true;
}

bool pressed(uint8_t pin) { return digitalRead(pin) == LOW; }

int readAxis(int a, int samples = 8) {
  uint32_t sum = 0;
  for (int i = 0; i < samples; i++) { sum += analogRead(AXIS_PIN[a]); delayMicroseconds(200); }
  return sum / samples;
}

uint32_t readVbatMilliVolts(int samples = 32) {
  uint32_t sum = 0;
  for (int i = 0; i < samples; i++) { sum += analogReadMilliVolts(PIN_VBAT); delayMicroseconds(200); }
  return sum / samples;
}

float packVolts(uint32_t mv) {
  if (vSlope > 0.0f) return vSlope * mv + vOffset;              // calibrated
  return mv / 1000.0f * (VBAT_R1 + VBAT_R2) / VBAT_R2;          // nominal 2.000
}

void show2(const char *l1, const char *l2) {
  display.clearBuffer();
  display.setFont(u8g2_font_7x14B_tf);
  display.drawStr(0, 14, l1);
  display.setFont(u8g2_font_6x10_tf);
  if (l2) display.drawStr(0, 30, l2);
  display.sendBuffer();
}

// Blocking line read from Serial.  Returns when Enter is seen.
String readLine() {
  String s = "";
  while (true) {
    while (!Serial.available()) delay(5);
    char c = Serial.read();
    if (c == '\r') continue;
    if (c == '\n') return s;
    s += c;
    if (s.length() > 40) return s;
  }
}

bool anyKey() { if (Serial.available()) { while (Serial.available()) Serial.read(); return true; } return false; }

// ============================================================================
//                            STORED CALIBRATION
// ============================================================================

bool calIsValid(const StickCal &c) {
  return c.max - c.min > 500 && c.mid > c.min && c.mid < c.max;
}

void loadAll() {
  for (int a = 0; a < AXIS_COUNT; a++) { cal[a] = {0, 2048, 4095, false}; }
  StickCal saved[AXIS_COUNT];
  if (prefs.getBytesLength("cal") == sizeof(saved)) {
    prefs.getBytes("cal", saved, sizeof(saved));
    bool ok = true;
    for (int a = 0; a < AXIS_COUNT; a++) ok = ok && calIsValid(saved[a]);
    if (ok) memcpy(cal, saved, sizeof(cal));
  }
  vSlope  = prefs.getFloat("vslope", 0.0f);
  vOffset = prefs.getFloat("voff", 0.0f);
}

void printStored() {
  Serial.println(F("\n--- stored calibration ---"));
  for (int a = 0; a < AXIS_COUNT; a++)
    Serial.printf("  %s  min %4d  mid %4d  max %4d  %s\n",
                  AXIS_NAME[a], cal[a].min, cal[a].mid, cal[a].max,
                  cal[a].reverse ? "reversed" : "normal");
  if (vSlope > 0.0f) {
    Serial.printf("  battery  pack = %.6f * mV + %.4f\n", vSlope, vOffset);
    Serial.printf("           (a perfect 100k/100k divider would give 0.002000 and 0)\n");
  } else {
    Serial.println(F("  battery  not calibrated, using the nominal 2.000 ratio"));
  }
  uint32_t mv = readVbatMilliVolts();
  Serial.printf("  reading now: %lu mV at the pin, pack %.3f V\n\n", (unsigned long)mv, packVolts(mv));
}

// ============================================================================
//                          BATTERY SWEEP + FIT
// ============================================================================

const int MAX_PTS = 16;
float ptV[MAX_PTS];
float ptMv[MAX_PTS];
int   nPts = 0;

void batterySweep() {
  nPts = 0;
  Serial.println(F("\n=== battery sweep ==="));
  Serial.println(F("Drive the TOP of the divider. Keep the supply at or below 4.2 V."));
  Serial.println(F("Set a voltage, let it settle, then type the METER reading and Enter."));
  Serial.println(F("Work down from about 4.2 to 3.2 in steps of 0.1 or 0.2."));
  Serial.println(F("  f = fit and save     x = discard and leave\n"));

  while (true) {
    uint32_t mv = readVbatMilliVolts();
    char l2[24];
    snprintf(l2, sizeof(l2), "%lu mV  n=%d", (unsigned long)mv, nPts);
    show2("BATT SWEEP", l2);
    Serial.printf("  pin %4lu mV   nominal pack %.3f V   points %d  > ",
                  (unsigned long)mv, mv / 1000.0f * 2.0f, nPts);

    String s = readLine();
    s.trim();
    if (s.equalsIgnoreCase("x")) { Serial.println(F("left without saving\n")); return; }
    if (s.equalsIgnoreCase("f")) break;

    float v = s.toFloat();
    if (v < 2.5f || v > 4.3f) {
      Serial.println(F("  ignored: expected a pack voltage between 2.5 and 4.3"));
      continue;
    }
    if (nPts >= MAX_PTS) { Serial.println(F("  full, fitting now")); break; }
    // re-read after the pause spent typing, so the point matches the meter
    mv = readVbatMilliVolts(64);
    ptV[nPts] = v; ptMv[nPts] = mv; nPts++;
    Serial.printf("  recorded %.3f V at %lu mV\n", v, (unsigned long)mv);
    beep(TONE_INFO, 40);
  }

  if (nPts < 3) {
    Serial.println(F("\nNeed at least 3 points to fit. Nothing saved.\n"));
    return;
  }

  // least squares:  V = a * mV + b
  double sx = 0, sy = 0, sxx = 0, sxy = 0;
  for (int i = 0; i < nPts; i++) { sx += ptMv[i]; sy += ptV[i]; sxx += (double)ptMv[i] * ptMv[i]; sxy += (double)ptMv[i] * ptV[i]; }
  double den = nPts * sxx - sx * sx;
  if (fabs(den) < 1e-9) { Serial.println(F("\nAll points at the same voltage. Nothing saved.\n")); return; }
  double a = (nPts * sxy - sx * sy) / den;
  double b = (sy - a * sx) / nPts;

  // residuals and R2
  double ybar = sy / nPts, ssTot = 0, ssRes = 0, worst = 0;
  Serial.println(F("\n  meter     pin mV    fitted    error"));
  for (int i = 0; i < nPts; i++) {
    double f = a * ptMv[i] + b, e = ptV[i] - f;
    ssTot += (ptV[i] - ybar) * (ptV[i] - ybar);
    ssRes += e * e;
    if (fabs(e) > fabs(worst)) worst = e;
    Serial.printf("  %6.3f  %8.0f  %8.3f  %+7.4f\n", ptV[i], ptMv[i], f, e);
  }
  double r2 = ssTot > 0 ? 1.0 - ssRes / ssTot : 0.0;

  // what a single ratio would have given, for comparison
  double kSum = 0;
  for (int i = 0; i < nPts; i++) kSum += ptV[i] / (ptMv[i] / 1000.0);
  double k = kSum / nPts;

  Serial.printf("\n  fit:    pack = %.6f * mV %+0.4f\n", a, b);
  Serial.printf("  R2 = %.5f, worst error %+0.4f V\n", r2, worst);
  Serial.printf("  simple ratio would be %.4f (nominal 2.0000, %+0.2f %%)\n", k, (k - 2.0) / 2.0 * 100.0);
  if (fabs(worst) > 0.03)
    Serial.println(F("  worst error over 30 mV: check that point, or that the supply had settled."));

  Serial.print(F("\n  save this? (y/n) > "));
  String ans = readLine(); ans.trim();
  if (ans.equalsIgnoreCase("y")) {
    vSlope = a; vOffset = b;
    prefs.putFloat("vslope", vSlope);
    prefs.putFloat("voff", vOffset);
    Serial.println(F("  saved to NVS as vslope / voff\n"));
    beep(TONE_INFO, 120);
  } else {
    Serial.println(F("  not saved\n"));
  }
}

// ============================================================================
//                           STICK CALIBRATION
// ============================================================================

void stickCalibrate() {
  int16_t mid[AXIS_COUNT], lo[AXIS_COUNT], hi[AXIS_COUNT], jit[AXIS_COUNT];

  if (stickMenuBlocked("Stick calibration")) return;

  Serial.println(F("\n=== stick calibration ==="));
  Serial.println(F("1. Let both sticks sit at rest. Do not touch them."));
  show2("STICK CAL", "centre: hands off");
  for (int t = 3; t > 0; t--) { Serial.printf("   %d\n", t); delay(1000); }

  for (int a = 0; a < AXIS_COUNT; a++) { lo[a] = 4095; hi[a] = 0; }
  uint32_t sum[AXIS_COUNT] = {0, 0, 0, 0};
  const int N = 200;
  for (int i = 0; i < N; i++) {
    for (int a = 0; a < AXIS_COUNT; a++) {
      int r = readAxis(a, 2);
      sum[a] += r;
      if (r < lo[a]) lo[a] = r;
      if (r > hi[a]) hi[a] = r;
    }
    delay(5);
  }
  for (int a = 0; a < AXIS_COUNT; a++) { mid[a] = sum[a] / N; jit[a] = hi[a] - lo[a]; }

  Serial.println(F("\n  centre and rest jitter:"));
  int worstJit = 0;
  for (int a = 0; a < AXIS_COUNT; a++) {
    Serial.printf("   %s  centre %4d  jitter %3d counts\n", AXIS_NAME[a], mid[a], jit[a]);
    if (jit[a] > worstJit) worstJit = jit[a];
  }
  int suggest = worstJit * 3 + 10;
  Serial.printf("  suggested STICK_DEADZONE: %d  (config has %d)\n", suggest, STICK_DEADZONE);

  Serial.println(F("\n2. Sweep both sticks through their full travel, corners included."));
  Serial.println(F("   Take your time. Press OK (top right) when done.\n"));
  show2("STICK CAL", "sweep, OK to end");
  for (int a = 0; a < AXIS_COUNT; a++) { lo[a] = mid[a]; hi[a] = mid[a]; }

  uint32_t lastPrint = 0;
  while (!pressed(PIN_TOP_2)) {
    for (int a = 0; a < AXIS_COUNT; a++) {
      int r = readAxis(a, 2);
      if (r < lo[a]) lo[a] = r;
      if (r > hi[a]) hi[a] = r;
    }
    if (millis() - lastPrint > 400) {
      lastPrint = millis();
      Serial.printf("   LY %4d-%4d  LX %4d-%4d  RY %4d-%4d  RX %4d-%4d\r",
                    lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], lo[3], hi[3]);
      char l2[24];
      snprintf(l2, sizeof(l2), "LY %d-%d", lo[0], hi[0]);
      show2("SWEEPING", l2);
    }
  }
  while (pressed(PIN_TOP_2)) delay(10);
  Serial.println();

  Serial.println(F("\n3. Hold BOTH sticks up and to the right, then press OK."));
  show2("STICK CAL", "up+right, then OK");
  while (!pressed(PIN_TOP_2)) delay(10);
  int dir[AXIS_COUNT];
  for (int a = 0; a < AXIS_COUNT; a++) dir[a] = readAxis(a, 16);
  while (pressed(PIN_TOP_2)) delay(10);

  Serial.println(F("\n  result:"));
  bool allOk = true;
  for (int a = 0; a < AXIS_COUNT; a++) {
    cal[a].min = lo[a];
    cal[a].mid = mid[a];
    cal[a].max = hi[a];
    cal[a].reverse = dir[a] < mid[a];
    int span = hi[a] - lo[a];
    float pct = span * 100.0f / 4095.0f;
    bool ok = calIsValid(cal[a]);
    allOk = allOk && ok;
    Serial.printf("   %s  min %4d  mid %4d  max %4d  span %4d (%.0f%% of range)  %s %s\n",
                  AXIS_NAME[a], cal[a].min, cal[a].mid, cal[a].max, span, pct,
                  cal[a].reverse ? "reversed" : "normal", ok ? "" : "  <-- BAD");
  }
  Serial.println(F("\n  Hall sticks commonly use 60-80% of the range. Well under half means"));
  Serial.println(F("  a supply or wiring problem, not a bad stick."));

  if (!allOk) { Serial.println(F("\n  At least one axis is bad. Nothing saved.\n")); return; }
  Serial.print(F("\n  save? (y/n) > "));
  String ans = readLine(); ans.trim();
  if (ans.equalsIgnoreCase("y")) {
    prefs.putBytes("cal", cal, sizeof(cal));
    Serial.println(F("  saved to NVS as cal, ready for the main firmware\n"));
    beep(TONE_INFO, 120);
  } else {
    Serial.println(F("  not saved\n"));
    loadAll();
  }
}

// ============================================================================
//                            INPUT COVERAGE
// ============================================================================

void coverage() {
  bool seenBtn[BTN_COUNT] = {false};
  bool seenA[3] = {false, false, false};   // up, centre, down
  bool seenB[3] = {false, false, false};
  Serial.println(F("\n=== input coverage ==="));
  Serial.println(F("Work every control. Each one ticks off once it has been seen."));
  Serial.println(F("Toggles need all three positions. Any serial key to stop.\n"));

  while (!anyKey()) {
    for (int i = 0; i < BTN_COUNT; i++) if (pressed(BTN[i].pin)) seenBtn[i] = true;
    bool au = pressed(PIN_SW_A_UP), ad = pressed(PIN_SW_A_DOWN);
    bool bu = pressed(PIN_SW_B_UP), bd = pressed(PIN_SW_B_DOWN);
    if (au && !ad) seenA[0] = true;
    if (!au && !ad) seenA[1] = true;
    if (ad && !au) seenA[2] = true;
    if (bu && !bd) seenB[0] = true;
    if (!bu && !bd) seenB[1] = true;
    if (bd && !bu) seenB[2] = true;
    if (au && ad) Serial.println(F("  !! toggle A reads both ends at once: centre lug not on GND?"));
    if (bu && bd) Serial.println(F("  !! toggle B reads both ends at once: centre lug not on GND?"));

    int done = 0, total = BTN_COUNT + 6;
    for (int i = 0; i < BTN_COUNT; i++) if (seenBtn[i]) done++;
    for (int i = 0; i < 3; i++) { if (seenA[i]) done++; if (seenB[i]) done++; }

    static uint32_t last = 0;
    if (millis() - last > 250) {
      last = millis();
      Serial.print(F("  "));
      for (int i = 0; i < BTN_COUNT; i++) Serial.printf("%s%s ", BTN[i].name, seenBtn[i] ? "+" : "-");
      Serial.printf("| A %c%c%c B %c%c%c | %d/%d\r",
                    seenA[0] ? 'U' : '.', seenA[1] ? 'C' : '.', seenA[2] ? 'D' : '.',
                    seenB[0] ? 'U' : '.', seenB[1] ? 'C' : '.', seenB[2] ? 'D' : '.', done, total);
      char l2[24];
      snprintf(l2, sizeof(l2), "%d of %d seen", done, total);
      show2("COVERAGE", l2);
    }
    if (done == total) {
      Serial.println(F("\n\n  all inputs proven.\n"));
      show2("COVERAGE", "all inputs OK");
      beep(TONE_INFO, 80); delay(60); beep(TONE_INFO, 80);
      return;
    }
    delay(10);
  }
  Serial.println(F("\n  stopped early.\n"));
}

// ============================================================================
//                                MONITOR
// ============================================================================

void monitor() {
  if (stickMenuBlocked("The live monitor")) return;

  Serial.println(F("\n=== monitor ===  any serial key to stop\n"));
  while (!anyKey()) {
    int raw[AXIS_COUNT];
    for (int a = 0; a < AXIS_COUNT; a++) raw[a] = readAxis(a, 4);
    uint32_t mv = readVbatMilliVolts(8);

    Serial.printf("LY%4d LX%4d RY%4d RX%4d | A%s%s B%s%s | L%s R%s iL%s iR%s M%s O%s | %lumV %.2fV\r",
                  raw[0], raw[1], raw[2], raw[3],
                  pressed(PIN_SW_A_UP) ? "U" : "-", pressed(PIN_SW_A_DOWN) ? "D" : "-",
                  pressed(PIN_SW_B_UP) ? "U" : "-", pressed(PIN_SW_B_DOWN) ? "D" : "-",
                  pressed(PIN_CLICK_L) ? "*" : "-", pressed(PIN_CLICK_R) ? "*" : "-",
                  pressed(PIN_SHOULDER_L) ? "*" : "-", pressed(PIN_SHOULDER_R) ? "*" : "-",
                  pressed(PIN_TOP_1) ? "*" : "-", pressed(PIN_TOP_2) ? "*" : "-",
                  (unsigned long)mv, packVolts(mv));

    display.clearBuffer();
    display.setFont(u8g2_font_6x10_tf);
    char l[26];
    snprintf(l, sizeof(l), "LY%4d LX%4d", raw[0], raw[1]); display.drawStr(0, 10, l);
    snprintf(l, sizeof(l), "RY%4d RX%4d", raw[2], raw[3]); display.drawStr(0, 22, l);
    snprintf(l, sizeof(l), "batt %.2f V", packVolts(mv));  display.drawStr(0, 34, l);
    snprintf(l, sizeof(l), "A%s%s B%s%s  %s%s%s%s%s%s",
             pressed(PIN_SW_A_UP) ? "U" : "-", pressed(PIN_SW_A_DOWN) ? "D" : "-",
             pressed(PIN_SW_B_UP) ? "U" : "-", pressed(PIN_SW_B_DOWN) ? "D" : "-",
             pressed(PIN_CLICK_L) ? "L" : ".", pressed(PIN_CLICK_R) ? "R" : ".",
             pressed(PIN_SHOULDER_L) ? "l" : ".", pressed(PIN_SHOULDER_R) ? "r" : ".",
             pressed(PIN_TOP_1) ? "M" : ".", pressed(PIN_TOP_2) ? "O" : ".");
    display.drawStr(0, 46, l);
    display.sendBuffer();
    delay(60);
  }
  Serial.println(F("\n"));
}

// ============================================================================
//                            BUZZER / DISPLAY
// ============================================================================

void buzzerTest() {
  Serial.println(F("\n=== buzzer ==="));
  struct { const char *n; uint16_t f; } t[] = {{"INFO", TONE_INFO}, {"WARN", TONE_WARN}, {"URGENT", TONE_URGENT}};
  for (auto &x : t) {
    Serial.printf("  %s  %u Hz\n", x.n, x.f);
    show2("BUZZER", x.n);
    beep(x.f, 400); delay(200);
  }
  Serial.println(F("  sweep 1000-5000 Hz, note where it is loudest"));
  show2("BUZZER", "sweep 1-5 kHz");
  for (uint16_t f = 1000; f <= 5000; f += 100) { buzzOn(f); delay(60); }
  buzzOff();
  Serial.println(F("  done\n"));
}

void displayTest() {
  Serial.println(F("\n=== I2C scan ==="));
  int found = 0;
  for (uint8_t addr = 1; addr < 127; addr++) {
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() == 0) {
      Serial.printf("  device at 0x%02X%s\n", addr,
                    (addr == 0x3C || addr == 0x3D) ? "   <- OLED" : "");
      found++;
    }
  }
  if (!found) {
    Serial.println(F("  nothing found. Check SDA 21, SCL 22, and that the OLED has 3.3 V."));
    return;
  }
  Serial.println(F("\n=== display patterns ==="));
  const char *steps[] = {"all pixels on", "border frame", "checkerboard", "text sizes"};
  for (int i = 0; i < 4; i++) {
    Serial.printf("  %s\n", steps[i]);
    display.clearBuffer();
    if (i == 0) display.drawBox(0, 0, 128, 64);
    if (i == 1) { display.drawFrame(0, 0, 128, 64); display.drawFrame(2, 2, 124, 60); }
    if (i == 2) for (int y = 0; y < 64; y += 4) for (int x = (y / 4 % 2) * 4; x < 128; x += 8) display.drawBox(x, y, 4, 4);
    if (i == 3) {
      display.setFont(u8g2_font_7x14B_tf); display.drawStr(0, 14, "SSD1309 ok");
      display.setFont(u8g2_font_6x10_tf);  display.drawStr(0, 30, "6x10 the quick brown");
      display.drawStr(0, 42, "fox jumps over 0123456789");
      display.drawStr(0, 56, "edges visible? -> good");
    }
    display.sendBuffer();
    delay(1500);
  }
  Serial.println(F("  if the border is clipped the controller is set for the wrong panel;"));
  Serial.println(F("  try SSD1309_ALT_INIT in Controller_Config.h\n"));
}

// ============================================================================
//                                 MENU
// ============================================================================

void menu() {
  Serial.println(F("\n================ Controller_Bench ================"));
  Serial.println(F("  m  monitor every input live"));
  Serial.println(F("  b  battery sweep and fit     (supply on the divider)"));
  Serial.println(F("  s  stick calibration"));
  Serial.println(F("  c  input coverage test"));
  Serial.println(F("  z  buzzer test"));
  Serial.println(F("  d  I2C scan and display patterns"));
  Serial.println(F("  p  print stored calibration"));
  Serial.println(F("  w  wipe stored calibration"));
  Serial.println(F("=================================================="));
  Serial.print(F("> "));
}

void setup() {
  Serial.begin(115200);
  delay(300);

  for (int i = 0; i < BTN_COUNT; i++) pinMode(BTN[i].pin, INPUT_PULLUP);
  pinMode(PIN_SW_A_UP, INPUT_PULLUP);
  pinMode(PIN_SW_A_DOWN, INPUT_PULLUP);
  pinMode(PIN_SW_B_UP, INPUT_PULLUP);
  pinMode(PIN_SW_B_DOWN, INPUT_PULLUP);

#ifdef BUZZER_PASSIVE
  ledcAttach(PIN_BUZZER, TONE_URGENT, 8);
#else
  pinMode(PIN_BUZZER, OUTPUT);
#endif
  buzzOff();

  analogReadResolution(12);
  analogSetAttenuation(ADC_11db);     // tap reaches 2.1 V, inside the 2450 mV window

  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  display.setBusClock(400000);
  display.begin();
  show2("BENCH", "serial 115200");

  prefs.begin("gamepad", false);
  loadAll();

  adsPresent = probeAds();

  Serial.println(F("\n\nController_Bench ready."));
  if (adsPresent) {
    Serial.println(F("  ADS1115 found at 0x48: this is the converter controller."));
    Serial.println(F("  Battery sweep (b), coverage (c) and buzzer (z) work as usual."));
    Serial.println(F("  Stick menus (s, m) do not apply - use the firmware's own menu."));
  } else {
    Serial.println(F("  No ADS1115 on the bus: sticks are on the ESP32 converter."));
  }
  printStored();
  beep(TONE_INFO, 80);
  menu();
}

void loop() {
  if (!Serial.available()) return;
  String s = readLine();
  s.trim();
  if (s.length() == 0) { menu(); return; }
  switch (tolower(s[0])) {
    case 'm': monitor();        break;
    case 'b': batterySweep();   break;
    case 's': stickCalibrate(); break;
    case 'c': coverage();       break;
    case 'z': buzzerTest();     break;
    case 'd': displayTest();    break;
    case 'p': printStored();    break;
    case 'w':
      // Clears every key the firmware reads, not just the ones this sketch
      // writes.  cal16 is the ADS controller's stick calibration and hasads is
      // the one-way latch that makes a board insist on the converter; without
      // removing those two, erasing the whole NVS partition was the only way
      // to return a converter board to behaving like a plain one, and that
      // takes the battery fit with it.
      Serial.println(F("  wipe ALL stored calibration:"));
      Serial.println(F("    cal     stick calibration, ESP32 converter"));
      Serial.println(F("    cal16   stick calibration, ADS1115"));
      Serial.println(F("    hasads  the latch that marks this board as an ADS one"));
      Serial.println(F("    vslope / voff   the battery divider fit"));
      Serial.print(F("  proceed? (y/n) > "));
      { String a = readLine(); a.trim();
        if (a.equalsIgnoreCase("y")) {
          prefs.remove("cal");    prefs.remove("cal16");  prefs.remove("hasads");
          prefs.remove("vslope"); prefs.remove("voff");
          loadAll();
          Serial.println(F("  wiped. Re-run the battery sweep, and calibrate the"));
          Serial.println(F("  sticks from the firmware's own menu.\n"));
        } else Serial.println(F("  kept\n")); }
      break;
    default: Serial.println(F("  unknown")); break;
  }
  show2("BENCH", "serial 115200");
  menu();
}
