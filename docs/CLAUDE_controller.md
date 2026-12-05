# Project Instructions for Claude Code

## Project Overview

ESP32 transmitters using ESP-NOW. Two generations live here: the original
MultiWii drone transmitters, and the gamepad controller that drives the RC cars.

- **Board:** ESP32 MH-ET LIVE MiniKit (or any ESP32 with ADC1 pins)
- **Framework:** Arduino (ESP32 Core 3.0.7+)
- **Protocol:** ESP-NOW (bi-directional)
- **License:** GPL

## Transmitter Variants

| Variant | Folder | Use Case |
|---------|--------|----------|
| Standard | `NEW_FPV_Transmitter_Code_ESP32_ESPNOW/` | Spring-return joysticks, drone |
| No-Spring | `Transmitter_ESP32_No_Spring_Joy/` | No-spring throttle (linear mapping, EMA smoothing) |
| Gamepad | `ESPNOW_Gamepad_Controller/` | 3D-printed gamepad, drives the RC cars |
| Bench tool | `Controller_Bench/` | Calibration and hardware checkout for the gamepad |

The gamepad sends the same 7-byte packet as the drone transmitters, so a drone
profile could be added later without touching the drone. It currently supports
cars only.

## Relationship to Flight Controller

The drone transmitters target the MultiWii ESP32 drone:
`../NEW_FPV_DRONE_Code-MultiWII_ESP32/MultiWii_Drone_FLT_CNTL_ESP32-ESPNOW/`

All codebases must use matching data structures with `__attribute__((packed))`.

## Data Structure Sync Locations

When modifying `struct_message` or `struct_ack`, update ALL of these:

| Location | File | Lines |
|----------|------|-------|
| Flight Controller | `ESP_NOW_RX.cpp` | 17-38 |
| Standard TX | `NEW_FPV_Transmitter_Code_ESP32_ESPNOW.ino` | 76-95 |
| No-Spring TX | `Transmitter_ESP32_No_Spring_Joy.ino` | 57-75 |
| Gamepad + cars | `ESPNOW_Packets.h` | whole file, byte-identical both repos |

**Structures:**
- `struct_message` (7 bytes): throttle, yaw, pitch, roll, AUX1, AUX2, switches
- `struct_ack` (11 bytes): vbat, rssi, heading, pitch, roll, alt, flags
- `struct_beacon` (15 bytes): cars only — magic, flags, vbat, 12-char name

Sizes are frozen by `static_assert`. The three lengths must stay different:
receivers tell the packet types apart by length.

**Joystick Button Mapping:**
- `switches` bit0 (left button) → AUX3
- `switches` bit1 (right button) → AUX4 (can trigger BOXBEEPERON)

---

# Gamepad Controller

## Hardware

MiniKit, 2.42" SSD1309 OLED (I2C), two Hall thumbsticks on dbenoy breakout
boards, Adafruit bq25185 3.3 V buck charger (#6092), 1S LiPo, Twidec rocker.

**Gamepad pin map** (authoritative copy is `Controller_Config.h`):

| Function | GPIO | Function | GPIO |
|---|---|---|---|
| Left stick Y / X | 36 / 39 | Switch A up / down | 26 / 13 |
| Right stick Y / X | 34 / 35 | Switch B up / down | 27 / 14 |
| Stick clicks L / R | 4 / 16 | Index switches L / R | 17 / 18 |
| Battery sense | 32 | MENU / OK | 19 / 23 |
| Buzzer | 25 | I2C SDA / SCL | 21 / 22 |

GPIO 33 is free. All five analog inputs are on ADC1 — ADC2 is unusable while
the radio is on, so never move an analog input there.

## NVS contract

Namespace `gamepad`, shared by the bench sketch and the main firmware:

| Key | Type | Written by | Read by |
|---|---|---|---|
| `cal` | `StickCal[4]` bytes | `Controller_Bench` menu `s` | both |
| `vslope` / `voff` | float | `Controller_Bench` menu `b` | both |

`StickCal` is `{min, mid, max, reverse}` per axis, in the order LY, LX, RY, RX.
Change that struct and both sketches must change together.

## Build and flash rules

- **Never enable "Erase All Flash Before Sketch Upload".** It wipes NVS, which
  means the stick calibration and the battery fit are gone and both have to be
  redone on the bench.
- **Switch the controller off before plugging in the MiniKit's USB.** Otherwise
  the charger's 3.3 V buck and the MiniKit's own regulator both drive the rail.
- **The rocker's printed labels are inverted.** The controller-off position is
  the one with *continuity* across the rocker terminals, not the one marked "O".
  Check with a meter, never by the legend.

## Known hardware behaviour — not bugs

- **The Hall sticks rail at roughly half their mechanical travel.** Output hits
  0 V and VCC well before the mechanical stop. There is no datasheet for these
  sticks anywhere; the breakout's own designer couldn't find one. Decided to
  live with it. A printed travel restrictor is the fix if it ever matters, and
  calibration must be re-run after fitting one.
- **All four axes calibrate as reversed or two-and-two** depending on how the
  breakouts are mounted. The boards are symmetric and the silkscreen marks V up
  and H *left*. The `reverse` flag handles it; don't rewire.
- **Breakout JP1 pinout, left to right: VCC, VERT, HORZ, SEL, GND.** Nothing
  like the HW-504 order it replaced.
- **Divider fit as measured:** `pack = 0.001985 * mV + 0.0345`, against a
  nominal 0.002 and 0. Under 10 mV of difference across 3.2–4.2 V.

## Pin Safety Rules

**Safe ADC pins (input-only, use for joysticks):**
- GPIO 34, 35, 36, 39

**Safe GPIO pins (use for switches/buttons):**
- GPIO 4, 16, 26, 27 (have internal pullups)

**Avoid these pins:**
- GPIO 0, 2, 5, 12, 15 - Strapping pins
- GPIO 6-11 - Connected to internal flash

## Key Files

| File | Purpose |
|------|---------|
| `ESPNOW_Gamepad_Controller/` | Gamepad firmware for the cars |
| `Controller_Bench/` | Bench calibration tool, serial menu at 115200 |
| `NEW_FPV_Transmitter_Code_ESP32_ESPNOW/` | Standard spring-return transmitter |
| `Transmitter_ESP32_No_Spring_Joy/` | No-spring throttle transmitter |
| [README.md](README.md) | Hardware setup and usage guide |
| [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md) | Session history and decisions |

The wiring chart, firmware description and checkout list live as artifacts on
claude.ai; the design plan and parts sheet are Google Docs. Ask for the links
rather than guessing at them.
