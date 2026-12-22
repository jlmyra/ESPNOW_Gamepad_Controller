/*
 * ESP-NOW Gamepad Controller
 * Breadboard version for the MH-ET LIVE MiniKit (ESP32)
 *
 * Drives the ESP32 RC cars (esp-now branch of RC_Car_Brushless_Motor).
 * Uses the same 7-byte packet as the MultiWii drone, so a drone profile can be
 * added later without changing the drone. This version supports cars only.
 *
 * Controls (car):
 *   Left stick up/down  = throttle / reverse
 *   Right stick left/right = steering
 *   Left shoulder       = turbo
 *   Switch A            = winch out / off / in (winch car only)
 *   Top button 1        = MENU / BACK
 *   Top button 2        = OK
 *   In menus, the right stick up/down moves the selection.
 *
 * Display: 2.42" SSD1309 OLED, I2C (select another type in Controller_Config.h).
 * Libraries: U8g2 (Library Manager). ESP32 Arduino core 3.0.7 or newer.
 * Cars announce themselves over ESP-NOW. The controller starts on the Connect
 * screen and lists the cars it hears; no MAC addresses are entered anywhere.
 * Settings (pins, display type) are in Controller_Config.h.
 * License: GPL
 */

#include <esp_now.h>
#include <WiFi.h>
#include <Wire.h>
#include <Adafruit_ADS1X15.h>
#include <esp_mac.h>
#include <Preferences.h>
#include <U8g2lib.h>
#include "ESPNOW_Packets.h"
#include "Controller_Config.h"

// ============================================================================
//                                DISPLAY
// ============================================================================
#if defined(DISPLAY_SSD1309) && defined(SSD1309_ALT_INIT)
U8G2_SSD1309_128X64_NONAME2_F_HW_I2C display(U8G2_R0, U8X8_PIN_NONE);
#elif defined(DISPLAY_SSD1309)
U8G2_SSD1309_128X64_NONAME0_F_HW_I2C display(U8G2_R0, U8X8_PIN_NONE);
#elif defined(DISPLAY_SSD1306)
U8G2_SSD1306_128X64_NONAME_F_HW_I2C display(U8G2_R0, U8X8_PIN_NONE);
#else
U8G2_SH1106_128X64_NONAME_F_HW_I2C display(U8G2_R0, U8X8_PIN_NONE);
#endif

// ============================================================================
//                              TYPES AND STATE
// ============================================================================
enum Axis { AX_LY = 0, AX_LX, AX_RY, AX_RX, AXIS_COUNT };
const uint8_t AXIS_PIN[AXIS_COUNT]    = {PIN_LEFT_Y, PIN_LEFT_X, PIN_RIGHT_Y, PIN_RIGHT_X};
const uint8_t AXIS_ADS_CH[AXIS_COUNT] = {ADS_CH_LEFT_Y, ADS_CH_LEFT_X, ADS_CH_RIGHT_Y, ADS_CH_RIGHT_X};
const char   *AXIS_NAME[AXIS_COUNT]  = {"LY", "LX", "RY", "RX"};

// Stick calibration (saved in flash by the calibration menu)
struct StickCal {
  int16_t min;
  int16_t mid;
  int16_t max;
  bool    reverse;   // true = raw reading goes down when the stick goes up/right
};
StickCal cal[AXIS_COUNT];

// Which converter reads the sticks. Settled in setup() by looking for an
// ADS1115 on the bus, so one build runs on either controller.
enum StickSource { SRC_ESP32, SRC_ADS1115 };
StickSource stickSource = SRC_ESP32;
Adafruit_ADS1115 ads;

// True when this board has run with an ADS1115 before and the converter is not
// answering now. The sticks are then held centred rather than read off GPIO
// 34-39, which on that board are soldered to nothing: a floating input-only
// pin reads arbitrarily, and a low reading maps to full throttle.
bool stickFault = false;

// ---- tilt (GY-521) --------------------------------------------------------
bool  gyroPresent  = false;   // answered at MPU6050_ADDR this boot
int   gyroWhoAmI   = -1;      // WHO_AM_I the chip gave at boot, -1 = no reply
bool  gyroExpected = false;   // this board has run with one before
bool  tiltEngaged  = false;   // engage button held right now
float tiltRoll = 0, tiltPitch = 0;                // filtered, degrees
float tiltRollNeutral = 0, tiltPitchNeutral = 0;  // captured on engage
int16_t tiltA[3] = {0, 0, 0}, tiltG[3] = {0, 0, 0};
float tiltDt = 0;               // last filter step, s (shown in Diagnostics)
float tiltRollRate = 0;         // steering-axis rate the filter used, deg/s
uint32_t tiltLastUs = 0;
// Mounting orientation.  tiltMap[c] says which sensor axis feeds controller
// axis c (X forward, Y right, Z up) and its sign: +1..+3 / -1..-3 for sensor
// X..Z.  Learnt once per controller (Diagnostics > Tilt sensor > OK) and kept
// in flash, so the same sketch runs a GY-521 mounted any way round.  Nothing
// saved = {+1,+2,+3}, the A19 mount every earlier controller uses.
int8_t  tiltMap[3] = {1, 2, 3};
int16_t tiltRawA[3] = {0, 0, 0};   // sensor frame, before tiltMap (setup uses it)
int8_t  orientZ = 0;               // set-up step 1 result, held for step 2
const char *orientMsg = "";

// Set to one of the two sets in Controller_Config.h once stickSource is known,
// so the rest of the sketch need not care which converter it is reading.
int         stickDeadzone = ESP_STICK_DEADZONE;
int         calMinSpan    = ESP_CAL_MIN_SPAN;
int         defaultCalMin = ESP_DEFAULT_CAL_MIN;
int         defaultCalMid = ESP_DEFAULT_CAL_MID;
int         defaultCalMax = ESP_DEFAULT_CAL_MAX;
int         calRawMax     = 4095;    // Largest reading this converter can return


const char *calKey        = "cal";

// Everything read from the hardware each cycle
struct Inputs {
  int     raw[AXIS_COUNT];    // 0-4095 on the ESP32 path, 0-26400 on the ADS1115
  uint8_t axis[AXIS_COUNT];   // 0-255, 128 = centre, up/right = 255
  bool swAUp, swADown, swBUp, swBDown;
  bool clickL, clickR, shoulderL, shoulderR, top1, top2;
};
Inputs in;

enum Screen {
  SCR_MAIN, SCR_MENU, SCR_CONNECT,
  SCR_CAL_CENTER, SCR_CAL_MOVE, SCR_CAL_DIR, SCR_CAL_DONE,
  SCR_STICK_TEST, SCR_MAC,
  SCR_DIAG,                                    // The diagnostics submenu
  SCR_DIAG_BUTTONS, SCR_DIAG_I2C, SCR_DIAG_DISPLAY, SCR_DIAG_BUZZER, SCR_DIAG_BATTERY,
  SCR_DIAG_TILT, SCR_TILT_FLAT, SCR_TILT_RIGHT, SCR_TILT_DONE
};
Screen screen = SCR_CONNECT;   // Always start by choosing a car

const char *MENU_ITEMS[] = {"Connect to car", "Calibrate sticks", "Diagnostics", "Exit"};
const int MENU_COUNT = sizeof(MENU_ITEMS) / sizeof(MENU_ITEMS[0]);
int menuIndex = 0;

// Bench tests, kept in the firmware rather than a separate sketch so they are
// there when a finished controller misbehaves, not only while it is on the
// bench. Stick test and Controller MAC moved in here from the main menu.
const char *DIAG_ITEMS[] = {"Stick test", "Buttons & switches", "I2C & converter",
                            "Display test", "Buzzer test", "Battery",
                            "Controller MAC", "Tilt sensor", "Back"};
const int DIAG_COUNT = sizeof(DIAG_ITEMS) / sizeof(DIAG_ITEMS[0]);
int diagIndex = 0;

int           diagPhase   = 0;     // Step within the buzzer and display tests
unsigned long diagPhaseAt = 0;
unsigned long diagHoldAt  = 0;     // MENU held down, to leave the button test
uint8_t       i2cFound[8];         // What answered on the bus
int           i2cCount    = 0;
uint8_t connectSelMac[6] = {0};   // Car highlighted on the Connect screen

// ESP-NOW
struct_message txData;
portMUX_TYPE ackMux = portMUX_INITIALIZER_UNLOCKED;
struct_ack lastAck = {};
volatile unsigned long lastAckTime = 0;
volatile bool ackReceived = false;

// Cars heard on the air (from their once-a-second announcements)
struct FoundCar {
  uint8_t mac[6];
  char    name[BEACON_NAME_LEN + 1];
  uint8_t flags;               // BEACON_ flags
  uint8_t vbat;                // 0.1 V units
  int8_t  rssi;                // dBm
  unsigned long lastSeen;
  bool    used;
};
FoundCar found[MAX_CARS];
portMUX_TYPE foundMux = portMUX_INITIALIZER_UNLOCKED;

// The car this controller is connected to
uint8_t targetMac[6] = {0};
char    targetName[BEACON_NAME_LEN + 1] = "";
unsigned long targetSince = 0;
bool targetEverLinked = false; // The chosen car has answered us at least once
bool peerAdded = false;
bool targetValid = false;      // A car has been chosen on the Connect screen
bool sticksReleased = false;   // Hold-off: send neutral until the left stick is centred
bool linkUp = false;
bool wasLinked = false;

// Calibration working values
int16_t calNewMid[AXIS_COUNT], calNewMin[AXIS_COUNT], calNewMax[AXIS_COUNT];
bool calSucceeded = false;

// Controller battery
float txBattery = 0;           // Volts, 0 = not wired

// Divider calibration measured by Controller_Bench and stored in NVS.
// Zero slope means never calibrated, and readTxBattery() falls back to the
// nominal 2.000 ratio below.
float vSlope = 0.0f, vOffset = 0.0f;

// Buzzer
int beepRemaining = 0;
bool beepOn = false;
uint16_t beepOnMs = 0, beepOffMs = 0, beepFreq = TONE_URGENT;
unsigned long beepNext = 0;

// Timers and button edges
unsigned long lastTxTime = 0, lastDisplayTime = 0, lastDebugTime = 0, lastVbatTime = 0;
unsigned long lastCarLowBeep = 0, lastCarCritBeep = 0, lastTxLowBeep = 0;
bool prevTop1 = false, prevTop2 = false;
unsigned long lastButtonEdge = 0;
int prevNavZone = 0;
unsigned long navRepeatAt = 0;

Preferences prefs;

// ============================================================================
//                              ESP-NOW
// ============================================================================

// Everything received: car announcements (any car) and telemetry (our car only)
void onDataRecv(const esp_now_recv_info *info, const uint8_t *data, int len) {

  // A car announcing itself: remember it for the Connect screen
  if (len == sizeof(struct_beacon) && data[0] == BEACON_MAGIC) {
    const struct_beacon *b = (const struct_beacon *)data;
    unsigned long now = millis();

    portENTER_CRITICAL(&foundMux);
    int slot = -1, spare = -1;
    for (int i = 0; i < MAX_CARS; i++) {
      if (found[i].used && memcmp(found[i].mac, info->src_addr, 6) == 0) { slot = i; break; }
      if (spare < 0 && (!found[i].used || now - found[i].lastSeen > CAR_LIST_TIMEOUT_MS)) spare = i;
    }
    if (slot < 0) slot = spare;
    if (slot >= 0) {
      memcpy(found[slot].mac, info->src_addr, 6);
      memcpy(found[slot].name, b->name, BEACON_NAME_LEN);
      found[slot].name[BEACON_NAME_LEN] = '\0';
      found[slot].flags = b->flags;
      found[slot].vbat = b->vbat;
      found[slot].rssi = (int8_t)info->rx_ctrl->rssi;
      found[slot].lastSeen = now;
      found[slot].used = true;
    }
    portEXIT_CRITICAL(&foundMux);
    return;
  }

  // Telemetry from the car we are connected to
  if (len != sizeof(struct_ack)) return;
  if (!targetValid) return;
  if (memcmp(info->src_addr, targetMac, 6) != 0) return;

  portENTER_CRITICAL(&ackMux);
  memcpy(&lastAck, data, sizeof(lastAck));
  lastAckTime = millis();
  ackReceived = true;
  portEXIT_CRITICAL(&ackMux);
}

// Copy the cars heard recently into out[] (room for MAX_CARS). Returns how many.
int listCars(FoundCar *out) {
  int n = 0;
  unsigned long now = millis();
  portENTER_CRITICAL(&foundMux);
  for (int i = 0; i < MAX_CARS; i++) {
    if (found[i].used && now - found[i].lastSeen <= CAR_LIST_TIMEOUT_MS) out[n++] = found[i];
  }
  portEXIT_CRITICAL(&foundMux);
  return n;
}

// Position of a car in a list by its address, or -1
int findCar(const FoundCar *list, int count, const uint8_t *mac) {
  for (int i = 0; i < count; i++) {
    if (memcmp(list[i].mac, mac, 6) == 0) return i;
  }
  return -1;
}

// Connect to a car from the list. The previous car stops by itself (its failsafe)
// and frees itself for other controllers a few seconds later.
void connectToCar(const FoundCar &car) {
  if (peerAdded) {
    esp_now_del_peer(targetMac);
    peerAdded = false;
  }

  memcpy(targetMac, car.mac, 6);
  strncpy(targetName, car.name, sizeof(targetName) - 1);
  targetName[sizeof(targetName) - 1] = '\0';
  targetValid = true;
  targetSince = millis();
  targetEverLinked = false;

  portENTER_CRITICAL(&ackMux);
  ackReceived = false;
  portEXIT_CRITICAL(&ackMux);
  linkUp = false;
  wasLinked = false;
  sticksReleased = false;

  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, targetMac, 6);
  peer.channel = 0;
  peer.encrypt = false;
  peerAdded = (esp_now_add_peer(&peer) == ESP_OK);

  Serial.printf("Connected to %s (%02X:%02X:%02X:%02X:%02X:%02X)\n", targetName,
                targetMac[0], targetMac[1], targetMac[2], targetMac[3], targetMac[4], targetMac[5]);
}

// True when our car does not answer us but announces that it is being driven:
// another controller has it. If the car never answered, 1.5 s is enough to tell.
// If we were driving it and lost the signal, the car still counts as ours for
// 3 s, so wait 5 s before blaming another controller.
bool targetTakenByOther() {
  if (!targetValid || linkUp) return false;
  if (targetEverLinked) {
    portENTER_CRITICAL(&ackMux);
    unsigned long quiet = millis() - lastAckTime;
    portEXIT_CRITICAL(&ackMux);
    if (quiet < 5000) return false;
  } else if (millis() - targetSince < 1500) {
    return false;
  }
  FoundCar list[MAX_CARS];
  int n = listCars(list);
  int i = findCar(list, n, targetMac);
  return i >= 0 && (list[i].flags & BEACON_IN_USE);
}

void updateLink() {
  portENTER_CRITICAL(&ackMux);
  unsigned long t = lastAckTime;
  bool received = ackReceived;
  portEXIT_CRITICAL(&ackMux);

  linkUp = targetValid && received && (millis() - t < LINK_TIMEOUT_MS);
  if (linkUp) targetEverLinked = true;
}

struct_ack getAck() {
  portENTER_CRITICAL(&ackMux);
  struct_ack a = lastAck;
  portEXIT_CRITICAL(&ackMux);
  return a;
}

// ============================================================================
//                              INPUTS
// ============================================================================

long scaleRange(long x, long inMin, long inMax, long outMin, long outMax) {
  if (inMax <= inMin) return outMin;
  x = constrain(x, inMin, inMax);
  return outMin + (x - inMin) * (outMax - outMin) / (inMax - inMin);
}

// Raw converter counts to 0-255 with a centre dead zone. Up/right = 255.
// stickDeadzone is in whichever converter's counts this board reads.
uint8_t mapAxis(int raw, const StickCal &c) {
  int s;
  if (raw > c.mid - stickDeadzone && raw < c.mid + stickDeadzone) {
    s = 0;
  } else if (raw <= c.mid - stickDeadzone) {
    s = scaleRange(raw, c.min, c.mid - stickDeadzone, -127, 0);
  } else {
    s = scaleRange(raw, c.mid + stickDeadzone, c.max, 0, 127);
  }
  if (c.reverse) s = -s;
  return (uint8_t)(128 + constrain(s, -127, 127));
}

int readStickRaw(int axis) {
  if (stickFault) return cal[axis].mid;          // Hold centre, never read dead pins
  if (stickSource == SRC_ADS1115) {
    // One conversion, about 1.2 ms at 860 SPS. No averaging: the converter
    // integrates across its own window and is far quieter than the ESP32's.
    int32_t v = ads.readADC_SingleEnded(AXIS_ADS_CH[axis]);
    return v < 0 ? 0 : (int)v;                   // Single-ended: below ground is noise
  }
  // Average 4 readings to calm the ESP32 ADC noise
  int sum = 0;
  for (int i = 0; i < 4; i++) sum += analogRead(AXIS_PIN[axis]);
  return sum / 4;
}

bool pressed(int pin) {
  return digitalRead(pin) == LOW;   // Pull-up: pressed = connected to GND
}

// ============================================================================
//                         TILT  (GY-521 / MPU-6050)
// ============================================================================
// Raw Wire rather than a driver library, deliberately: the bus is already open
// for the OLED and the ADS, this needs six registers, and a missing library is
// a build failure on a machine that has never built this sketch before.

bool mpuWrite(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(MPU6050_ADDR);
  Wire.write(reg); Wire.write(val);
  return Wire.endTransmission() == 0;
}

bool mpuReadBytes(uint8_t reg, uint8_t *buf, uint8_t n) {
  Wire.beginTransmission(MPU6050_ADDR);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;        // repeated start
  if (Wire.requestFrom((int)MPU6050_ADDR, (int)n) != n) return false;
  for (uint8_t i = 0; i < n; i++) buf[i] = Wire.read();
  return true;
}

// WHO_AM_I, not a bare address probe. Nothing else should sit at 0x68 - the
// ADS is at 0x48 and the OLED at 0x3C - but a bare ACK would be satisfied by
// any stray device, and steering off one is not worth risking.
// WHO_AM_I replies accepted.  GY-521 boards carry the genuine MPU-6050 (0x68)
// or one of its relatives, which keep the accel/gyro data and the config
// registers this sketch uses in the same places: MPU-6500 0x70, MPU-9250 0x71,
// MPU-9255 0x73.  Anything else at 0x68 (an RTC, say) is refused, so it can
// never end up steering.
const uint8_t GYRO_IDS[] = {MPU6050_WHOAMI, 0x70, 0x71, 0x73};

bool probeGyro() {
  uint8_t who = 0;
  gyroWhoAmI = -1;
  if (!mpuReadBytes(0x75, &who, 1)) return false;
  gyroWhoAmI = who;
  for (uint8_t id : GYRO_IDS) if (who == id) return true;
  return false;
}

const float GYRO_LSB_PER_DPS = 32.8f;   // counts per deg/s at +/-1000 (GYRO_CONFIG 0x10)

bool gyroBegin() {
  if (!mpuWrite(0x6B, 0x00)) return false;   // PWR_MGMT_1: wake, internal osc
  delay(10);
  // GYRO_CONFIG +/-1000 deg/s.  At +/-250 a wrist snapping back to level
  // clipped the gyro, the filter under-counted the return, and gravity had to
  // walk the last few degrees home - steering lingered off-centre for seconds.
  if (!mpuWrite(0x1B, 0x10)) return false;
  if (!mpuWrite(0x1C, 0x00)) return false;   // ACCEL_CONFIG  +/-2 g
  if (!mpuWrite(0x1A, 0x03)) return false;   // DLPF 44 Hz - a wrist is slow
  tiltLastUs = micros();
  return true;
}

// ---- mounting orientation ---------------------------------------------
// A map is good if it uses each sensor axis once and is a rotation (not a
// mirror): X must equal Y x Z.
int8_t crossAxis(int8_t y, int8_t z) {          // signed axis code of y x z
  int a = abs(y) - 1, b = abs(z) - 1;
  if (a == b) return 0;
  int k = 3 - a - b;
  int sg = ((b - a + 3) % 3 == 1) ? 1 : -1;     // e_a x e_b = +e_k if cyclic
  if (y < 0) sg = -sg;
  if (z < 0) sg = -sg;
  return (int8_t)(sg * (k + 1));
}

bool tiltMapValid(const int8_t *m) {
  for (int c = 0; c < 3; c++) if (m[c] == 0 || abs(m[c]) > 3) return false;
  return m[0] == crossAxis(m[1], m[2]);
}

void loadTiltMap() {
  int8_t m[3];
  if (prefs.getBytesLength("tiltmap") == 3) {
    prefs.getBytes("tiltmap", m, 3);
    if (tiltMapValid(m)) { memcpy(tiltMap, m, 3); return; }
    Serial.println("Tilt: stored orientation is not valid, using the default");
  }
}

const char *axisName(int8_t code) {
  static const char *n[] = {"-Z", "-Y", "-X", "?", "+X", "+Y", "+Z"};
  return n[constrain(code, -3, 3) + 3];
}

// Step 1, resting flat and face up: the axis carrying gravity is Z (up).
bool orientCaptureFlat() {
  int k = 0;
  for (int i = 1; i < 3; i++) if (abs(tiltRawA[i]) > abs(tiltRawA[k])) k = i;
  if (abs(tiltRawA[k]) < 0.8f * 16384) { orientMsg = "not still? try again"; return false; }
  for (int i = 0; i < 3; i++)
    if (i != k && abs(tiltRawA[i]) > 0.5f * 16384) { orientMsg = "not flat - try again"; return false; }
  orientZ = (int8_t)((tiltRawA[k] > 0 ? 1 : -1) * (k + 1));
  return true;
}

// Step 2, tipped right (right handle down): the axis that took up gravity is
// Y.  X follows as Y x Z.  Saved at once.
bool orientCaptureRight() {
  int z = abs(orientZ) - 1, k = -1;
  for (int i = 0; i < 3; i++)
    if (i != z && (k < 0 || abs(tiltRawA[i]) > abs(tiltRawA[k]))) k = i;
  if (abs(tiltRawA[k]) < 0.35f * 16384) { orientMsg = "tip further (30 deg)"; return false; }
  int8_t m[3];
  m[1] = (int8_t)((tiltRawA[k] > 0 ? 1 : -1) * (k + 1));
  m[2] = orientZ;
  m[0] = crossAxis(m[1], m[2]);
  if (!tiltMapValid(m)) { orientMsg = "odd - start again"; return false; }
  memcpy(tiltMap, m, 3);
  prefs.putBytes("tiltmap", tiltMap, 3);
  tiltRoll = tiltPitch = 0;                     // the filter restarts in the new frame
  Serial.printf("Tilt: orientation saved  X=%s Y=%s Z=%s\n",
                axisName(m[0]), axisName(m[1]), axisName(m[2]));
  return true;
}

// One burst from 0x3B: accel XYZ, temperature, gyro XYZ.
void tiltUpdate() {
  if (!gyroPresent) { tiltEngaged = false; return; }

  uint8_t b[14];
  if (!mpuReadBytes(0x3B, b, 14)) {
    gyroPresent = false;          // gone mid-run: the stick takes over
    gyroWhoAmI  = -1;             // so the screen says "not answering"
    tiltEngaged = false;
    Serial.println("Tilt: GY-521 stopped answering, steering back on the stick");
    return;
  }
  int16_t rawG[3];
  for (int i = 0; i < 3; i++) tiltRawA[i] = (int16_t)((b[i * 2]     << 8) | b[i * 2 + 1]);
  for (int i = 0; i < 3; i++) rawG[i]     = (int16_t)((b[8 + i * 2] << 8) | b[9 + i * 2]);
  // Into the controller frame (see tiltMap).  -(-32768) does not fit, hence
  // the constrain.
  for (int c = 0; c < 3; c++) {
    int k = abs(tiltMap[c]) - 1, sg = tiltMap[c] > 0 ? 1 : -1;
    tiltA[c] = (int16_t)constrain(sg * (int32_t)tiltRawA[k], -32767, 32767);
    tiltG[c] = (int16_t)constrain(sg * (int32_t)rawG[k],     -32767, 32767);
  }

  uint32_t now = micros();
  float dt = (now - tiltLastUs) / 1000000.0f;
  tiltLastUs = now;
  if (dt <= 0 || dt > 0.25f) dt = TX_INTERVAL_MS / 1000.0f;   // first pass, or a stall

  float ax = tiltA[0], ay = tiltA[1], az = tiltA[2];

  // ROLL = steering, measured so it does not matter how far the controller is
  // tilted back toward you.  Steering turns it about a horizontal axis pointing
  // away from you; the chip's Y (left-right) axis stays square to that axis,
  // so the angle Y makes with level IS the steering angle at any hold.
  //  - gravity: asin of the sideways component (atan2 form, same thing)
  //  - gyro: rate about that horizontal forward axis, f = Y x gravity, so the
  //    X and Z gyro axes are blended by how far back it is held
  // The old atan2(ay, az) and gyro-X-only assumed the controller flat.  Held
  // tilted back they disagreed (gravity over-read, gyro under-read), and the
  // filter spent its settling time walking between them: the slow return.
  // Flat on the table this is exactly the old calculation.
  float rollAcc = atan2f(ay, sqrtf(ax * ax + az * az)) * 57.2957795f;
  float gxz = sqrtf(ax * ax + az * az);
  float wx = tiltG[0] / GYRO_LSB_PER_DPS, wz = tiltG[2] / GYRO_LSB_PER_DPS;
  float rollRate = (gxz > 0.2f * 16384.0f) ? (wx * az - wz * ax) / gxz
                                           : wx;    // on its side: fall back

  // Pitch is not used for steering unless TILT_STEER_FROM_PITCH; unchanged.
  float pitchAcc = atan2f(-ax, sqrtf(ay * ay + az * az)) * 57.2957795f;
  float pitchRate = tiltG[1] / GYRO_LSB_PER_DPS;

  // Gravity gives an absolute angle but answers every bump; the gyro is smooth
  // but drifts. Lean on the gyro across a step and let gravity pull it back.
  // The blend is set by a settling TIME, not a fixed weight per step: a per-
  // step 0.98 meant ~1 s at 20 ms and ~2 s when the ADS1115 reads stretched
  // the loop, so the steering crept back to centre.
  float alpha = TILT_SETTLE_S / (TILT_SETTLE_S + dt);
  tiltRoll  = alpha * (tiltRoll  + rollRate  * dt) + (1.0f - alpha) * rollAcc;
  tiltPitch = alpha * (tiltPitch + pitchRate * dt) + (1.0f - alpha) * pitchAcc;
  tiltDt = dt;
  tiltRollRate = rollRate;

  bool want = pressed(PIN_TILT_ENGAGE);
  if (want && !tiltEngaged) {             // rising edge: here is neutral
    tiltRollNeutral  = tiltRoll;
    tiltPitchNeutral = tiltPitch;
  }
  tiltEngaged = want;
}

// Steering angle as a 0-255 axis value, same convention as mapAxis.
uint8_t tiltSteerAxis() {
  float a = TILT_STEER_FROM_PITCH ? (tiltPitch - tiltPitchNeutral)
                                  : (tiltRoll  - tiltRollNeutral);
  if (TILT_STEER_INVERT) a = -a;

  // A wrist at rest wanders far more than a thumb on a stick, so the deadband
  // is wider than it looks like it should be, and the range beyond it is
  // rescaled so the first degree of real movement is not a jump.
  if (a > -TILT_DEADBAND_DEG && a < TILT_DEADBAND_DEG) return 128;
  a += (a > 0) ? -TILT_DEADBAND_DEG : TILT_DEADBAND_DEG;

  float span = TILT_FULL_DEG - TILT_DEADBAND_DEG;
  float x = constrain(a / span, -1.0f, 1.0f);

  // Response curve, the usual RC expo: gentle for small tilts, the same full
  // lock at TILT_FULL_DEG.  0 = linear.
  x = (1.0f - TILT_EXPO) * x + TILT_EXPO * x * x * x;

  int sv = (int)(x * 127.0f);
  return (uint8_t)(128 + constrain(sv, -127, 127));
}

void readInputs() {
  for (int a = 0; a < AXIS_COUNT; a++) {
    in.raw[a]  = readStickRaw(a);
    in.axis[a] = mapAxis(in.raw[a], cal[a]);
  }
  in.swAUp     = pressed(PIN_SW_A_UP);
  in.swADown   = pressed(PIN_SW_A_DOWN);
  in.swBUp     = pressed(PIN_SW_B_UP);
  in.swBDown   = pressed(PIN_SW_B_DOWN);
  in.clickL    = pressed(PIN_CLICK_L);
  in.clickR    = pressed(PIN_CLICK_R);
  in.shoulderL = pressed(PIN_SHOULDER_L);
  in.shoulderR = pressed(PIN_SHOULDER_R);
  in.top1      = pressed(PIN_TOP_1);
  in.top2      = pressed(PIN_TOP_2);

  // Tilt last: it needs the engage button, which was just read. Engaged, it
  // replaces the steering axis and nothing else, so the packet builder, the
  // calibration and the on-screen bars all carry on unchanged - and the bar
  // shows the tilt steering live, which is how you tune the deadband.
  tiltUpdate();
  // The car steers from roll = the RIGHT stick X (ESPNOW_Receiver: ctrl.rx =
  // pkt.roll).  Until 16 Dec 2026 this wrote AX_LX (yaw), which the car ignores,
  // so tilt did nothing on a car although Diagnostics showed it working.
  if (tiltEngaged) in.axis[AX_RX] = tiltSteerAxis();
}

// ============================================================================
//                              CALIBRATION STORAGE
// ============================================================================

bool calIsValid(const StickCal &c) {
  return c.min >= 0 && c.max <= calRawMax &&
         c.min < c.mid - stickDeadzone - calMinSpan &&
         c.max > c.mid + stickDeadzone + calMinSpan;
}

void setDefaultCalibration() {
  for (int a = 0; a < AXIS_COUNT; a++) {
    cal[a].min = defaultCalMin;
    cal[a].mid = defaultCalMid;
    cal[a].max = defaultCalMax;
    cal[a].reverse = DEFAULT_REVERSE;
  }
}

void loadCalibration() {
  setDefaultCalibration();
  StickCal saved[AXIS_COUNT];
  // calKey is "cal" on the ESP32 path and "cal16" on the ADS1115 path. The two
  // are stored in different counts, and an ESP32 calibration still passes
  // calIsValid against ADS thresholds, so they must not share a key.
  if (prefs.getBytesLength(calKey) == sizeof(saved)) {
    prefs.getBytes(calKey, saved, sizeof(saved));
    bool ok = true;
    for (int a = 0; a < AXIS_COUNT; a++) ok = ok && calIsValid(saved[a]);
    if (ok) {
      memcpy(cal, saved, sizeof(cal));
      Serial.println("Stick calibration loaded from flash");
      return;
    }
  }
  Serial.println("Using default stick calibration - run Calibrate sticks from the menu");
}

// ============================================================================
//                              PACKET
// ============================================================================

// neutral = sticks centred, switches off, no buttons (menu open or hold-off)
void buildPacket(bool neutral) {
  // NOTE: for cars, neutral = 128 (stop). A future drone profile must send
  // throttle 0 here instead.
  if (neutral) {
    txData.throttle = 128;
    txData.yaw      = 128;
    txData.pitch    = 128;
    txData.roll     = 128;
    txData.AUX1     = 0;
    txData.AUX2     = 0;
    txData.switches = 0;
    return;
  }

  txData.throttle = in.axis[AX_LY];
  txData.yaw      = in.axis[AX_LX];
  txData.pitch    = in.axis[AX_RY];
  txData.roll     = in.axis[AX_RX];
  txData.AUX1     = in.swAUp ? 1 : 0;
  txData.AUX2     = in.swBUp ? 1 : 0;

  uint8_t sw = 0;
  if (in.clickL)    sw |= SW_CLICK_L;
  if (in.clickR)    sw |= SW_CLICK_R;
  if (in.swADown)   sw |= SW_A_DOWN;
  if (in.swBDown)   sw |= SW_B_DOWN;
  if (in.shoulderL) sw |= SW_SHOULDER_L;
  if (in.shoulderR) sw |= SW_SHOULDER_R;
  // Top buttons drive the controller menu and are not sent
  txData.switches = sw;
}

void sendPacket() {
  if (!targetValid || !peerAdded) return;

  // Hold-off: after power-up, vehicle change or leaving the menu, the car
  // gets "stop" until the throttle stick is back in the centre.
  if (!sticksReleased && abs((int)in.axis[AX_LY] - 128) <= 8) {
    sticksReleased = true;
  }

  bool neutral = (screen != SCR_MAIN) || !sticksReleased;
  buildPacket(neutral);
  esp_now_send(targetMac, (uint8_t *)&txData, sizeof(txData));
}

// ============================================================================
//                              BUZZER
// ============================================================================

void buzzerOn(uint16_t freq) {
#ifdef BUZZER_PASSIVE
  ledcWriteTone(PIN_BUZZER, freq);
#else
  digitalWrite(PIN_BUZZER, BUZZER_ON_LEVEL);
#endif
}

void buzzerOff() {
#ifdef BUZZER_PASSIVE
  ledcWriteTone(PIN_BUZZER, 0);
#else
  digitalWrite(PIN_BUZZER, !BUZZER_ON_LEVEL);
#endif
}

// freq is used by a passive piezo; an active buzzer has its own fixed tone
void beep(int count, uint16_t onMs, uint16_t offMs, uint16_t freq) {
  if (beepRemaining > 0) return;   // Let the current pattern finish
  beepFreq = freq;
  beepRemaining = count;
  beepOnMs = onMs;
  beepOffMs = offMs;
  beepOn = false;
  beepNext = millis();
}

void beeperUpdate() {
  if (beepRemaining == 0) return;
  if ((long)(millis() - beepNext) < 0) return;

  if (!beepOn) {
    buzzerOn(beepFreq);
    beepOn = true;
    beepNext = millis() + beepOnMs;
  } else {
    buzzerOff();
    beepOn = false;
    beepRemaining--;
    beepNext = millis() + beepOffMs;
  }
}

void updateAlerts() {
  unsigned long now = millis();

  // Link lost: 3 quick beeps once (the car has already stopped itself)
  if (linkUp) {
    wasLinked = true;
  } else if (wasLinked) {
    wasLinked = false;
    beep(3, 80, 80, TONE_URGENT);
  }

  if (linkUp) {
    uint8_t flags = getAck().flags;
    if (flags & ACK_IS_CAR) {
      if ((flags & ACK_CAR_BATT_CRIT) && now - lastCarCritBeep > 5000) {
        lastCarCritBeep = now;
        beep(1, 600, 100, TONE_URGENT);                       // Long beep every 5 s
      } else if ((flags & ACK_CAR_BATT_LOW) && !(flags & ACK_CAR_BATT_CRIT) &&
                 now - lastCarLowBeep > 10000) {
        lastCarLowBeep = now;
        beep(2, 120, 120, TONE_WARN);                       // Double beep every 10 s
      }
    }
  }

  if (txBattery > 1.0 && txBattery < VBAT_LOW_V && now - lastTxLowBeep > 30000) {
    lastTxLowBeep = now;
    beep(1, 60, 60, TONE_INFO);                             // Short chirp every 30 s
  }
}

// ============================================================================
//                              CONTROLLER BATTERY
// ============================================================================

void readTxBattery() {
  // Average 16 samples: the pack sags on every transmit burst, and a single
  // read makes the battery figure jump in time with the radio.
  uint32_t sum = 0;
  for (int i = 0; i < 16; i++) sum += analogReadMilliVolts(PIN_VBAT);
  uint32_t mv = sum / 16;
  float v = (vSlope > 0.0f) ? (vSlope * mv + vOffset)
                            : (mv / 1000.0f * (VBAT_R1 + VBAT_R2) / VBAT_R2);
  if (v < 1.0) {
    txBattery = 0;                 // Divider not wired
  } else if (txBattery < 1.0) {
    txBattery = v;                 // First reading
  } else {
    txBattery = txBattery * 0.8 + v * 0.2;
  }
}

// ============================================================================
//                              MENU HANDLING
// ============================================================================

// Right stick up/down as menu navigation: -1 = up, +1 = down, 0 = none
int navStep() {
  int zone = 0;
  if (in.axis[AX_RY] > 200) zone = -1;        // Stick up = move up the list
  else if (in.axis[AX_RY] < 56) zone = 1;     // Stick down = move down

  int step = 0;
  if (zone != prevNavZone) {
    step = zone;
    navRepeatAt = millis() + 400;
  } else if (zone != 0 && (long)(millis() - navRepeatAt) >= 0) {
    step = zone;
    navRepeatAt = millis() + 200;
  }
  prevNavZone = zone;
  return step;
}

int wrapIndex(int i, int count) {
  if (i < 0) return count - 1;
  if (i >= count) return 0;
  return i;
}

void startCalibrationCentre() {
  for (int a = 0; a < AXIS_COUNT; a++) {
    const int n = (stickSource == SRC_ADS1115) ? 8 : 32;   // ADS reads are slower
    long sum = 0;
    for (int i = 0; i < n; i++) sum += readStickRaw(a);
    calNewMid[a] = sum / n;
    calNewMin[a] = calNewMid[a];
    calNewMax[a] = calNewMid[a];
  }
}

void trackCalibrationRange() {
  for (int a = 0; a < AXIS_COUNT; a++) {
    if (in.raw[a] < calNewMin[a]) calNewMin[a] = in.raw[a];
    if (in.raw[a] > calNewMax[a]) calNewMax[a] = in.raw[a];
  }
}

// Both sticks held up and to the right: work out each axis direction and save
void finishCalibration() {
  StickCal next[AXIS_COUNT];
  calSucceeded = true;

  for (int a = 0; a < AXIS_COUNT; a++) {
    // Pull the ends in slightly so full deflection reliably reaches 0 / 255
    int span = calNewMax[a] - calNewMin[a];
    next[a].min = calNewMin[a] + span / 50;
    next[a].max = calNewMax[a] - span / 50;
    next[a].mid = calNewMid[a];

    int deflection = in.raw[a] - calNewMid[a];
    int needed = span / 4;   // Must be pushed at least a quarter of the range
    if (abs(deflection) < needed) {
      calSucceeded = false;
    }
    next[a].reverse = deflection < 0;   // Up/right gives a LOWER reading = reversed

    if (!calIsValid(next[a])) calSucceeded = false;
  }

  if (calSucceeded) {
    memcpy(cal, next, sizeof(cal));
    prefs.putBytes(calKey, cal, sizeof(cal));
    Serial.println("Stick calibration saved:");
    for (int a = 0; a < AXIS_COUNT; a++) {
      Serial.printf("  %s min %d  mid %d  max %d  %s\n", AXIS_NAME[a],
                    cal[a].min, cal[a].mid, cal[a].max, cal[a].reverse ? "reversed" : "normal");
    }
  } else {
    Serial.println("Stick calibration FAILED - previous calibration kept");
  }
}

// ---------------------------------------------------------------------------
// Diagnostics
// ---------------------------------------------------------------------------

// Arduino-ESP32 core 3.x will not report the MAC until the WiFi interface has
// actually been started - WiFi.mode(WIFI_STA) alone is not enough, and
// WiFi.macAddress() then returns 00:00:00:00:00:00. Reading it out of eFuse
// always works, and unlike WiFi.STA.begin() it starts no connection machinery
// that this ESP-NOW-only sketch would have to work around.
String controllerMac() {
  uint8_t m[6];
  esp_read_mac(m, ESP_MAC_WIFI_STA);
  char s[18];
  snprintf(s, sizeof(s), "%02X:%02X:%02X:%02X:%02X:%02X",
           m[0], m[1], m[2], m[3], m[4], m[5]);
  return String(s);
}


void i2cScan() {
  i2cCount = 0;
  for (uint8_t addr = 1; addr < 127 && i2cCount < 8; addr++) {
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() == 0) i2cFound[i2cCount++] = addr;
  }
}

// The three alert tones in turn, so you can hear the piezo and judge loudness.
void diagBuzzerStep() {
  if (diagPhase > 2) return;
  if ((long)(millis() - diagPhaseAt) < 900) return;
  diagPhaseAt = millis();
  switch (diagPhase) {
    case 0: beep(1, 350, 0,   TONE_INFO);   break;
    case 1: beep(1, 350, 0,   TONE_WARN);   break;
    case 2: beep(2, 150, 120, TONE_URGENT); break;
  }
  diagPhase++;
}

// Four patterns, 1.5 s each, then hold on the last.
void diagDisplayStep() {
  if (diagPhase < 3 && (long)(millis() - diagPhaseAt) >= 1500) {
    diagPhaseAt = millis();
    diagPhase++;
  }
}

void handleUi() {
  bool okEdge   = in.top2 && !prevTop2 && millis() - lastButtonEdge > 150;
  bool backEdge = in.top1 && !prevTop1 && millis() - lastButtonEdge > 150;
  if (okEdge || backEdge) lastButtonEdge = millis();
  prevTop1 = in.top1;
  prevTop2 = in.top2;

  int nav = (screen == SCR_MENU || screen == SCR_CONNECT || screen == SCR_DIAG)
              ? navStep() : 0;

  switch (screen) {
    case SCR_MAIN:
      if (backEdge) {
        screen = SCR_MENU;
        menuIndex = 0;
      }
      break;

    case SCR_MENU:
      menuIndex = wrapIndex(menuIndex + nav, MENU_COUNT);
      // With no car chosen yet, leaving the menu goes back to the Connect screen
      if (backEdge) {
        screen = targetValid ? SCR_MAIN : SCR_CONNECT;
        sticksReleased = false;
      } else if (okEdge) {
        switch (menuIndex) {
          case 0: screen = SCR_CONNECT; break;
          case 1: screen = SCR_CAL_CENTER; break;
          case 2: screen = SCR_DIAG; diagIndex = 0; break;
          default: screen = targetValid ? SCR_MAIN : SCR_CONNECT; sticksReleased = false; break;
        }
      }
      break;

    case SCR_CONNECT: {
      FoundCar list[MAX_CARS];
      int n = listCars(list);

      // Keep the highlight on the same car while cars come and go
      int sel = findCar(list, n, connectSelMac);
      if (sel < 0) sel = 0;
      if (n > 0) {
        sel = wrapIndex(sel + nav, n);
        memcpy(connectSelMac, list[sel].mac, 6);
      }

      if (backEdge) {
        screen = SCR_MENU;
        menuIndex = 0;
      } else if (okEdge && n > 0) {
        bool mine = targetValid && memcmp(list[sel].mac, targetMac, 6) == 0;
        if (!mine && (list[sel].flags & BEACON_IN_USE)) {
          beep(2, 60, 60, TONE_WARN);          // Another controller is driving it
        } else {
          if (!mine) connectToCar(list[sel]);
          screen = SCR_MAIN;
          sticksReleased = false;
        }
      }
      break;
    }

    case SCR_CAL_CENTER:
      if (backEdge) screen = SCR_MENU;
      else if (okEdge) { startCalibrationCentre(); screen = SCR_CAL_MOVE; }
      break;

    case SCR_CAL_MOVE:
      trackCalibrationRange();
      if (backEdge) screen = SCR_MENU;
      else if (okEdge) screen = SCR_CAL_DIR;
      break;

    case SCR_CAL_DIR:
      if (backEdge) screen = SCR_MENU;
      else if (okEdge) { finishCalibration(); screen = SCR_CAL_DONE; }
      break;

    case SCR_CAL_DONE:
      if (backEdge || okEdge) screen = SCR_MENU;
      break;

    case SCR_DIAG:
      diagIndex = wrapIndex(diagIndex + nav, DIAG_COUNT);
      if (backEdge) screen = SCR_MENU;
      else if (okEdge) {
        switch (diagIndex) {
          case 0: screen = SCR_STICK_TEST;   break;
          case 1: screen = SCR_DIAG_BUTTONS; diagHoldAt = 0; break;
          case 2: screen = SCR_DIAG_I2C;     i2cScan();      break;
          case 3: screen = SCR_DIAG_DISPLAY; diagPhase = 0; diagPhaseAt = millis(); break;
          case 4: screen = SCR_DIAG_BUZZER;  diagPhase = 0; diagPhaseAt = millis() - 1000; break;
          case 5: screen = SCR_DIAG_BATTERY; break;
          case 6: screen = SCR_MAC;          break;
          case 7: screen = SCR_DIAG_TILT;    break;
          default: screen = SCR_MENU;        break;
        }
      }
      break;

    case SCR_STICK_TEST:
    case SCR_MAC:
    case SCR_DIAG_I2C:
    case SCR_DIAG_BATTERY:
      if (backEdge || okEdge) screen = SCR_DIAG;
      break;

    case SCR_DIAG_TILT:                        // OK = set the orientation
      if (backEdge) screen = SCR_DIAG;
      else if (okEdge) {
        if (gyroPresent) { orientMsg = ""; screen = SCR_TILT_FLAT; }
        else screen = SCR_DIAG;
      }
      break;

    case SCR_TILT_FLAT:
      if (backEdge) screen = SCR_DIAG_TILT;
      else if (okEdge && orientCaptureFlat()) { orientMsg = ""; screen = SCR_TILT_RIGHT; }
      break;

    case SCR_TILT_RIGHT:
      if (backEdge) screen = SCR_DIAG_TILT;
      else if (okEdge && orientCaptureRight()) screen = SCR_TILT_DONE;
      break;

    case SCR_TILT_DONE:
      if (backEdge || okEdge) screen = SCR_DIAG_TILT;
      break;

    case SCR_DIAG_BUTTONS:
      // MENU and OK are two of the inputs under test, so a tap has to register
      // on screen rather than leave it. Hold MENU to go back instead.
      if (in.top1) {
        if (diagHoldAt == 0) diagHoldAt = millis();
        else if (millis() - diagHoldAt > 800) { screen = SCR_DIAG; diagHoldAt = 0; }
      } else {
        diagHoldAt = 0;
      }
      break;

    case SCR_DIAG_DISPLAY:
      diagDisplayStep();
      if (backEdge || okEdge) screen = SCR_DIAG;
      break;

    case SCR_DIAG_BUZZER:
      diagBuzzerStep();
      if (backEdge) screen = SCR_DIAG;
      else if (okEdge) { diagPhase = 0; diagPhaseAt = millis() - 1000; }
      break;
  }
}

// ============================================================================
//                              DRAWING
// ============================================================================

// Horizontal bar centred on 128
void drawCentreBar(int y, const char *label, uint8_t value) {
  const int x0 = 26, w = 98, h = 9;
  display.setFont(u8g2_font_6x10_tf);
  display.drawStr(0, y + 8, label);
  display.drawFrame(x0, y, w, h);
  int mid = x0 + w / 2;
  display.drawVLine(mid, y - 1, h + 2);
  int len = ((int)value - 128) * (w / 2 - 2) / 127;
  if (len > 0) display.drawBox(mid, y + 2, len, h - 4);
  if (len < 0) display.drawBox(mid + len, y + 2, -len, h - 4);
}

void drawWarning(const char *msg) {
  display.setFont(u8g2_font_6x10_tf);
  display.drawBox(0, 52, 128, 12);
  display.setDrawColor(0);
  int w = display.getStrWidth(msg);
  display.drawStr((128 - w) / 2, 62, msg);
  display.setDrawColor(1);
}

void drawMain() {
  char line[32];
  struct_ack ack = getAck();

  // Title row: vehicle name and link state
  display.setFont(u8g2_font_7x14B_tf);
  display.drawStr(0, 12, targetName);
  display.setFont(u8g2_font_6x10_tf);
  const char *linkText = linkUp ? "LINK" : "----";
  display.drawStr(128 - display.getStrWidth(linkText), 11, linkText);
  display.drawHLine(0, 15, 128);

  // Vehicle battery and signal
  if (linkUp) {
    snprintf(line, sizeof(line), "Car %.1fV  Sig %d%%", ack.vbat / 10.0, ack.rssi);
  } else {
    snprintf(line, sizeof(line), "Car --");
  }
  display.drawStr(0, 26, line);

  // Controller battery and turbo
  if (txBattery > 1.0) snprintf(line, sizeof(line), "TX  %.2fV", txBattery);
  else                 snprintf(line, sizeof(line), "TX  --");
  display.drawStr(0, 37, line);
  if (in.shoulderL && screen == SCR_MAIN) {
    display.drawBox(86, 28, 42, 11);
    display.setDrawColor(0);
    display.drawStr(91, 37, "TURBO");
    display.setDrawColor(1);
  }
  // Tilt has the steering while the engage switch is held
  if (tiltEngaged && screen == SCR_MAIN) {
    display.drawBox(57, 28, 27, 11);
    display.setDrawColor(0);
    display.drawStr(59, 37, "TILT");
    display.setDrawColor(1);
  }

  // Bars show what is being sent (or the most important warning)
  drawCentreBar(40, "THR", txData.throttle);

  const char *warning = nullptr;
  if (targetTakenByOther())                            warning = "CAR IN USE - MENU";
  else if (linkUp && (ack.flags & ACK_CAR_BATT_CRIT))  warning = "CAR BATT CRITICAL";
  else if (linkUp && (ack.flags & ACK_CAR_BATT_LOW))   warning = "CAR BATTERY LOW";
  else if (!sticksReleased)                            warning = "CENTER LEFT STICK";
  else if (!linkUp)                                    warning = "NO SIGNAL FROM CAR";
  else if (txBattery > 1.0 && txBattery < VBAT_LOW_V)  warning = "CONTROLLER BATT LOW";

  if (warning) drawWarning(warning);
  else         drawCentreBar(53, "STR", txData.roll);
}

void drawList(const char *title, const char *const *items, int count, int selected, int current) {
  display.setFont(u8g2_font_7x14B_tf);
  display.drawStr(0, 12, title);
  display.drawHLine(0, 15, 128);
  display.setFont(u8g2_font_6x10_tf);

  const int rows = 4;
  int first = constrain(selected - rows + 1, 0, max(0, count - rows));
  for (int r = 0; r < rows && first + r < count; r++) {
    int i = first + r;
    int y = 27 + r * 12;
    if (i == selected) {
      display.drawBox(0, y - 9, 128, 12);
      display.setDrawColor(0);
    }
    if (i == current) display.drawStr(2, y, "*");
    display.drawStr(10, y, items[i]);
    display.setDrawColor(1);
  }
}

// Connect screen: the cars heard on the air, with signal strength or "in use"
void drawConnect() {
  FoundCar list[MAX_CARS];
  int n = listCars(list);

  display.setFont(u8g2_font_7x14B_tf);
  display.drawStr(0, 12, "Connect");
  int titleW = display.getStrWidth("Connect");
  display.setFont(u8g2_font_6x10_tf);
  int okX = 128 - display.getStrWidth("OK");
  if (n > 0) display.drawStr(okX, 11, "OK");

  // Controller battery, centred between the title and "OK", so the charge is
  // known before choosing a car.  Inverted below VBAT_LOW_V; "USB" when no
  // pack is detected (powered from USB only).
  char vb[8];
  bool low = txBattery > 1.0 && txBattery < VBAT_LOW_V;
  if (txBattery > 1.0) snprintf(vb, sizeof(vb), "%.2fV", txBattery);
  else                 snprintf(vb, sizeof(vb), "USB");
  int vw = display.getStrWidth(vb);
  int vx = titleW + (okX - titleW - vw) / 2;
  if (low) {
    display.drawBox(vx - 2, 2, vw + 4, 11);
    display.setDrawColor(0);
  }
  display.drawStr(vx, 11, vb);
  display.setDrawColor(1);
  display.drawHLine(0, 15, 128);

  if (n == 0) {
    display.drawStr(0, 30, "Searching for cars...");
    display.drawStr(0, 44, "Switch a car on.");
    display.drawStr(0, 63, "MENU = settings");
    return;
  }

  int sel = findCar(list, n, connectSelMac);
  if (sel < 0) sel = 0;

  const int rows = 4;
  int first = constrain(sel - rows + 1, 0, max(0, n - rows));
  for (int r = 0; r < rows && first + r < n; r++) {
    int i = first + r;
    int y = 27 + r * 12;
    bool mine = targetValid && memcmp(list[i].mac, targetMac, 6) == 0;

    char status[8];
    if (mine)                               snprintf(status, sizeof(status), "yours");
    else if (list[i].flags & BEACON_IN_USE) snprintf(status, sizeof(status), "in use");
    else snprintf(status, sizeof(status), "%d%%",
                  (int)map(constrain((int)list[i].rssi, -100, -30), -100, -30, 0, 100));

    if (i == sel) {
      display.drawBox(0, y - 9, 128, 12);
      display.setDrawColor(0);
    }
    if (mine) display.drawStr(2, y, "*");
    display.drawStr(10, y, list[i].name);
    display.drawStr(126 - display.getStrWidth(status), y, status);
    display.setDrawColor(1);
  }
}

void drawText(const char *title, const char *l1, const char *l2, const char *l3, const char *l4) {
  display.setFont(u8g2_font_7x14B_tf);
  display.drawStr(0, 12, title);
  display.drawHLine(0, 15, 128);
  display.setFont(u8g2_font_6x10_tf);
  if (l1) display.drawStr(0, 28, l1);
  if (l2) display.drawStr(0, 40, l2);
  if (l3) display.drawStr(0, 52, l3);
  if (l4) display.drawStr(0, 63, l4);
}

void drawScreen() {
  display.clearBuffer();
  char a[24], b[24], c[24], d[24];

  switch (screen) {
    case SCR_MAIN:
      drawMain();
      break;

    case SCR_MENU:
      drawList("Menu", MENU_ITEMS, MENU_COUNT, menuIndex, -1);
      break;

    case SCR_CONNECT:
      drawConnect();
      break;

    case SCR_CAL_CENTER:
      drawText("Calibrate 1/3", "Let go of both", "sticks, then", "press OK.", "MENU = cancel");
      break;

    case SCR_CAL_MOVE:
      drawText("Calibrate 2/3", "Move both sticks in", "full circles a few", "times, then OK.", "MENU = cancel");
      break;

    case SCR_CAL_DIR:
      drawText("Calibrate 3/3", "Hold BOTH sticks", "UP and RIGHT", "(top-right corner)", "and press OK.");
      break;

    case SCR_CAL_DONE:
      if (calSucceeded) drawText("Calibrated", "Saved.", "Check it in", "Stick test.", "OK = back");
      else              drawText("Failed", "Nothing changed.", "Move the sticks", "further; try again.", "OK = back");
      break;

    case SCR_STICK_TEST:
      display.setFont(u8g2_font_6x10_tf);
      for (int ax = 0; ax < AXIS_COUNT; ax++) {
        snprintf(a, sizeof(a), "%s raw %5d out %3d", AXIS_NAME[ax], in.raw[ax], in.axis[ax]);
        display.drawStr(0, 9 + ax * 11, a);
      }
      snprintf(b, sizeof(b), "A%c B%c S%c%c C%c%c T%c%c",
               in.swAUp ? 'U' : (in.swADown ? 'D' : '-'),
               in.swBUp ? 'U' : (in.swBDown ? 'D' : '-'),
               in.shoulderL ? 'L' : '-', in.shoulderR ? 'R' : '-',
               in.clickL ? 'L' : '-', in.clickR ? 'R' : '-',
               in.top1 ? '1' : '-', in.top2 ? '2' : '-');
      display.drawStr(0, 54, b);
      display.drawStr(0, 64, "Up/right=255  OK=back");
      break;

    case SCR_MAC: {
      String mac = controllerMac();
      snprintf(c, sizeof(c), "%s", mac.c_str());
      snprintf(d, sizeof(d), "Sends to: %s", targetValid ? targetName : "-");
      drawText("Controller", "This controller's", "address:", c, d);
      break;
    }

    case SCR_DIAG:
      drawList("Diagnostics", DIAG_ITEMS, DIAG_COUNT, diagIndex, -1);
      break;

    case SCR_DIAG_BUTTONS: {
      // IDX-L/R are the trigger-pod index switches. The chart and the bench
      // both call them "index", so the screen does too.
      static const char *BTN_LABEL[10] = {"A-UP", "A-DN", "B-UP", "B-DN", "CLK-L",
                                          "CLK-R", "IDX-L", "IDX-R", "MENU", "OK"};
      const bool pressedNow[10] = {in.swAUp, in.swADown, in.swBUp, in.swBDown,
                                   in.clickL, in.clickR, in.shoulderL, in.shoulderR,
                                   in.top1, in.top2};
      display.setFont(u8g2_font_7x14B_tf);
      display.drawStr(0, 12, "Buttons");
      display.drawHLine(0, 15, 128);
      display.setFont(u8g2_font_6x10_tf);
      for (int i = 0; i < 10; i++) {
        int x = (i % 4) * 32;
        int y = 25 + (i / 4) * 12;
        if (pressedNow[i]) {
          display.drawBox(x, y - 9, 32, 12);
          display.setDrawColor(0);
        }
        display.drawStr(x + 1, y, BTN_LABEL[i]);
        display.setDrawColor(1);
      }
      display.drawStr(0, 62, "hold MENU to go back");
      break;
    }

    case SCR_DIAG_I2C: {
      display.setFont(u8g2_font_7x14B_tf);
      display.drawStr(0, 12, "I2C & sticks");
      display.drawHLine(0, 15, 128);
      display.setFont(u8g2_font_6x10_tf);

      char bus[40];
      int p = snprintf(bus, sizeof(bus), "found:");
      for (int i = 0; i < i2cCount && p < (int)sizeof(bus) - 4; i++)
        p += snprintf(bus + p, sizeof(bus) - p, " %02X", i2cFound[i]);
      if (i2cCount == 0) snprintf(bus, sizeof(bus), "found: nothing");
      display.drawStr(0, 27, bus);

      if (stickFault)                      snprintf(a, sizeof(a), "src: ADS1115 MISSING");
      else if (stickSource == SRC_ADS1115) snprintf(a, sizeof(a), "src: ADS1115 @ 0x48");
      else                                 snprintf(a, sizeof(a), "src: ESP32 ADC");
      display.drawStr(0, 38, a);

      if (stickSource == SRC_ADS1115 && !stickFault) {
        snprintf(b, sizeof(b), "LY %.3f LX %.3f", ads.computeVolts(in.raw[AX_LY]),
                                                  ads.computeVolts(in.raw[AX_LX]));
        snprintf(c, sizeof(c), "RY %.3f RX %.3f", ads.computeVolts(in.raw[AX_RY]),
                                                  ads.computeVolts(in.raw[AX_RX]));
      } else {
        snprintf(b, sizeof(b), "LY %5d LX %5d", in.raw[AX_LY], in.raw[AX_LX]);
        snprintf(c, sizeof(c), "RY %5d RX %5d", in.raw[AX_RY], in.raw[AX_RX]);
      }
      display.drawStr(0, 50, b);
      display.drawStr(0, 62, c);
      break;
    }

    case SCR_DIAG_DISPLAY:
      switch (diagPhase) {
        case 0:
          display.drawBox(0, 0, 128, 64);                        // Every pixel on
          break;
        case 1:
          for (int y = 0; y < 64; y++)                           // Checkerboard
            for (int x = y % 2; x < 128; x += 2) display.drawPixel(x, y);
          break;
        case 2:
          display.drawFrame(0, 0, 128, 64);                      // Edges and corners
          display.drawLine(0, 0, 127, 63);
          display.drawLine(127, 0, 0, 63);
          break;
        default:
          display.setFont(u8g2_font_6x10_tf);
          display.drawStr(0, 10, "Display test done");
          display.drawStr(0, 24, "all pixels, checker,");
          display.drawStr(0, 36, "frame + diagonals");
          display.drawStr(0, 50, "edges cut off? try");
          display.drawStr(0, 62, "SSD1309_ALT_INIT");
          break;
      }
      break;

    case SCR_DIAG_BUZZER:
      drawText("Buzzer test",
               diagPhase > 2 ? "Done. Heard three?" : "Playing tones...",
               "info, warn, urgent",
               diagPhase > 2 ? "OK = play again" : "",
               "MENU = back");
      break;

    case SCR_DIAG_TILT: {
      if (!gyroPresent) {
        if (gyroWhoAmI >= 0) snprintf(c, sizeof(c), "chip id 0x%02X unknown", gyroWhoAmI);
        else c[0] = 0;
        drawText("Tilt sensor",
                 gyroWhoAmI >= 0 ? "GY-521 not accepted"
                 : gyroExpected  ? "GY-521 not answering" : "no GY-521 fitted",
                 "steering on the stick", c, "OK = back");
        break;
      }
      snprintf(a, sizeof(a), "roll%+.1f pitch%+.1f", tiltRoll, tiltPitch);
      // g rather than counts: about +1.00 appears on whichever axis points
      // down, which is how you work out the orientation without a datasheet.
      snprintf(b, sizeof(b), "g %+.2f %+.2f %+.2f",
               tiltA[0] / 16384.0f, tiltA[1] / 16384.0f, tiltA[2] / 16384.0f);
      if (tiltEngaged) snprintf(c, sizeof(c), "ENGAGED  steer %3d", tiltSteerAxis());
      // Gyro rates show whether the gyro is pulling its weight: they should
      // swing to hundreds of deg/s on a snap.  The step time is the loop.
      else             snprintf(c, sizeof(c), "gyr%+4.0f%+4.0f %2dms",
                                tiltRollRate, tiltG[1] / GYRO_LSB_PER_DPS,
                                (int)(tiltDt * 1000.0f + 0.5f));
      snprintf(d, sizeof(d), "Tilt sensor 0x%02X", gyroWhoAmI);   // chip id
      drawText(d, a, b, c, "OK=orient MENU=back");
      break;
    }

    case SCR_TILT_FLAT:
      drawText("Orientation 1/2", "Rest it flat on the",
               "table, face up.", orientMsg[0] ? orientMsg : "OK = capture",
               "MENU = cancel");
      break;

    case SCR_TILT_RIGHT:
      drawText("Orientation 2/2", "Tip it right: right",
               "handle down ~30 deg", orientMsg[0] ? orientMsg : "OK = capture",
               "MENU = cancel");
      break;

    case SCR_TILT_DONE:
      snprintf(a, sizeof(a), "X=%s Y=%s Z=%s", axisName(tiltMap[0]),
               axisName(tiltMap[1]), axisName(tiltMap[2]));
      drawText("Orientation saved", a, "kept in flash", "", "OK = back");
      break;

    case SCR_DIAG_BATTERY: {
      uint32_t sum = 0;
      for (int i = 0; i < 8; i++) sum += analogReadMilliVolts(PIN_VBAT);
      uint32_t mv = sum / 8;
      snprintf(a, sizeof(a), "pin: %lu mV", (unsigned long)mv);
      snprintf(b, sizeof(b), "shown: %.2f V", txBattery);
      if (vSlope > 0.0f) snprintf(c, sizeof(c), "cal %.5f %+.3f", vSlope, vOffset);
      else               snprintf(c, sizeof(c), "no cal, %gk/%gk",
                                  VBAT_R1 / 1000.0, VBAT_R2 / 1000.0);
      drawText("Battery", a, b, c, "OK = back");
      break;
    }
  }

  display.sendBuffer();
}

// ============================================================================
//                              DEBUG
// ============================================================================

void printDebug() {
  struct_ack ack = getAck();
  Serial.printf("TX %s T=%3d Y=%3d P=%3d R=%3d AUX=%d/%d SW=%02X %s",
                targetValid ? targetName : "(no car)", txData.throttle, txData.yaw, txData.pitch,
                txData.roll, txData.AUX1, txData.AUX2, txData.switches,
                (screen != SCR_MAIN || !sticksReleased) ? "[neutral]" : "");
  if (linkUp) {
    Serial.printf(" | Car %.1fV %d%% flags=%02X", ack.vbat / 10.0, ack.rssi, ack.flags);
  } else {
    Serial.print(" | no link");
  }
  if (txBattery > 1.0) Serial.printf(" | TX %.2fV", txBattery);
  Serial.println();
}

// ============================================================================
//                              SETUP
// ============================================================================

void setup() {
  Serial.begin(115200);
  delay(300);
  Serial.println("\n========================================");
  Serial.println("  ESP-NOW Gamepad Controller (MiniKit)");
  Serial.println("========================================");

  const int inputPins[] = {PIN_SW_A_UP, PIN_SW_A_DOWN, PIN_SW_B_UP, PIN_SW_B_DOWN,
                           PIN_CLICK_L, PIN_CLICK_R, PIN_SHOULDER_L, PIN_SHOULDER_R,
                           PIN_TOP_1, PIN_TOP_2};
  for (int p : inputPins) pinMode(p, INPUT_PULLUP);
#ifdef BUZZER_PASSIVE
  ledcAttach(PIN_BUZZER, TONE_URGENT, 8);   // PWM channel for the piezo tone
#else
  pinMode(PIN_BUZZER, OUTPUT);
#endif
  buzzerOff();

  analogReadResolution(12);
  analogSetAttenuation(ADC_11db);   // Battery divider, and the sticks on the first controller

  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  display.setBusClock(400000);
  display.begin();
  display.clearBuffer();
  display.setFont(u8g2_font_7x14B_tf);
  display.drawStr(0, 14, "ESP-NOW");
  display.drawStr(0, 30, "Controller");
  display.sendBuffer();

  prefs.begin("gamepad", false);

  // Which converter reads the sticks. An ADS1115 answering at 0x48 means the
  // second controller. Once a board has run that way the fact is kept in flash,
  // so a converter that goes missing later is reported as a fault instead of
  // quietly falling back to GPIO 34-39 - unconnected on that board, and a
  // floating input-only pin can map to full throttle.
  bool adsFound    = ads.begin(ADS1115_ADDR, &Wire);
  bool adsExpected = prefs.getBool("hasads", false);

  if (adsFound || adsExpected) {
    stickSource   = SRC_ADS1115;
    stickDeadzone = ADS_STICK_DEADZONE;
    calMinSpan    = ADS_CAL_MIN_SPAN;
    defaultCalMin = ADS_DEFAULT_CAL_MIN;
    defaultCalMid = ADS_DEFAULT_CAL_MID;
    defaultCalMax = ADS_DEFAULT_CAL_MAX;
    calKey        = "cal16";
    calRawMax     = 32767;   // ADS1115 single-ended full scale at any gain
  }

  if (adsFound) {
    ads.setGain(GAIN_ONE);                     // +/-4.096 V, 125 uV a count
    ads.setDataRate(RATE_ADS1115_860SPS);      // about 1.2 ms a conversion
    if (!adsExpected) prefs.putBool("hasads", true);
    Serial.println("Sticks: ADS1115 at 0x48, channels A0-A3");
  } else if (adsExpected) {
    stickFault = true;
    Serial.println("FAULT: this controller has run with an ADS1115 and it is not");
    Serial.println("answering now. Sticks held centred. Check SDA, SCL and its 3.3 V.");
  } else {
    Serial.println("Sticks: ESP32 ADC on GPIO 36, 39, 34, 35");
  }

  // Tilt sensor. Same remembered-flag idea as the converter above, but the
  // failure branch has to differ. A converter that goes missing leaves nothing
  // safe to read, so that one faults. A gyro that goes missing just means the
  // stick steers, which every board can do - so this reports it and carries on.
  gyroExpected = prefs.getBool("hasgyro", false);
  loadTiltMap();
  gyroPresent  = probeGyro() && gyroBegin();
  if (gyroPresent) {
    if (!gyroExpected) prefs.putBool("hasgyro", true);
    Serial.printf("Tilt: GY-521 at 0x%02X, chip id 0x%02X. Hold the right index switch to steer by tilt.\n",
                  MPU6050_ADDR, gyroWhoAmI);
  } else if (gyroWhoAmI >= 0) {
    Serial.printf("Tilt: a device at 0x%02X answered with id 0x%02X, which is not an MPU-6050\n"
                  "or a known relative. Steering stays on the right stick.\n", MPU6050_ADDR, gyroWhoAmI);
  } else if (gyroExpected) {
    Serial.println("Tilt: this controller has run with a GY-521 and it is not");
    Serial.println("answering now. Steering stays on the right stick.");
  } else {
    Serial.println("Tilt: no GY-521 fitted, steering on the right stick");
  }

  display.clearBuffer();
  display.setFont(u8g2_font_7x14B_tf);
  display.drawStr(0, 14, "ESP-NOW");
  display.drawStr(0, 30, "Controller");
  display.setFont(u8g2_font_6x10_tf);
  if (stickFault) {
    display.drawStr(0, 46, "ADS1115 MISSING");
    display.drawStr(0, 58, "sticks held centred");
  } else {
    display.drawStr(0, 46, stickSource == SRC_ADS1115 ? "sticks: ADS1115"
                                                      : "sticks: ESP32 ADC");
  }
  display.sendBuffer();
  delay(stickFault ? 4000 : 700);

  loadCalibration();
  vSlope  = prefs.getFloat("vslope", 0.0f);
  vOffset = prefs.getFloat("voff", 0.0f);

  WiFi.mode(WIFI_STA);
  Serial.print("Controller MAC: ");
  Serial.println(controllerMac());

  if (esp_now_init() != ESP_OK) {
    Serial.println("ERROR: ESP-NOW init failed");
    display.clearBuffer();
    display.drawStr(0, 14, "ESP-NOW FAILED");
    display.sendBuffer();
    while (true) delay(1000);
  }
  esp_now_register_recv_cb(onDataRecv);

  // No car is remembered: every power-up starts on the Connect screen.

  readInputs();
  beep(1, 60, 0, TONE_INFO);
  Serial.println("Ready - choose a car on the Connect screen\n");
}

// ============================================================================
//                              MAIN LOOP
// ============================================================================

void loop() {
  unsigned long now = millis();

  if (now - lastTxTime >= TX_INTERVAL_MS) {
    lastTxTime = now;
    readInputs();
    handleUi();
    sendPacket();
  }

  updateLink();
  updateAlerts();
  beeperUpdate();

  if (now - lastVbatTime >= 500) {
    lastVbatTime = now;
    readTxBattery();
  }

  if (now - lastDisplayTime >= DISPLAY_INTERVAL_MS) {
    lastDisplayTime = now;
    drawScreen();
  }

  if (DEBUG_SERIAL && now - lastDebugTime >= 500) {
    lastDebugTime = now;
    printDebug();
  }
}
