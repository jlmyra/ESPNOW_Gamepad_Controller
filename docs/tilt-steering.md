# Tilt steering

Steer the car by tilting the controller, using a GY-521 (MPU-6050).

Part of the main sketch, `ESPNOW_Gamepad_Controller.ino`, since 21 Dec 2026 (it
was developed in a separate `the main sketch/` sketch folder until then). The
sensor is detected at run time, so the same firmware runs on a controller with
no GY-521 fitted: tilt simply never engages and the stick steers.

On the original tub the GY-521 is stacked under the ADS1115
(`diagrams/gy521-stack.svg`); on the narrow tub it sits on the floor of the
left wing, turned 90 degrees - run the orientation set-up once (README).

## How it works

Hold the **right index switch (IDX-R, GPIO 18)** to steer by tilt. Release and
the left stick has it back.

Pressing captures whatever attitude you are already holding as neutral, so it
does not matter how you are sitting, and setting the controller down cannot
steer the car. `PIN_SHOULDER_L` is already turbo on the car side; 18 was free.

Angles come from a complementary filter — gravity gives an absolute reference
but answers every bump, the gyro is smooth but drifts, so the gyro carries each
step and gravity pulls it back slowly.

Engaged, tilt replaces the steering axis and nothing else. The packet builder,
the stick calibration and the on-screen bars are untouched, which means the
steering bar on the main screen shows the tilt value live.

## Before the first run: set the axis mapping

The chip's orientation on the breakout varies between batches, so the mapping
is not guessed in code — you set it at the bench in two minutes.

1. Flash, then open **Diagnostics → Tilt sensor**.
2. Hold the controller level. The `g` line reads about `+1.00` on whichever
   axis points down.
3. Roll the controller to the right, as if steering.
   - If **pitch** moves rather than **roll**, set `TILT_STEER_FROM_PITCH` to 1.
   - If it moves the wrong way, set `TILT_STEER_INVERT` to 1.

Both live in `Controller_Config.h` under `TILT CONTROL`.

## Tuning

| Setting | Default | What it does |
|---|---|---|
| `TILT_FULL_DEG` | 10.0 | Tilt from neutral that means full lock |
| `TILT_DEADBAND_DEG` | 2.0 | Ignored either side of neutral |
| `TILT_SETTLE_S` | 0.4 | Seconds for gravity to correct gyro drift; shorter = snappier return, more bump noise |
| `TILT_EXPO` | 0.0 | Response curve, 0 = linear; 0.3-0.5 softens small tilts, same full lock |

The deadband is deliberately wider than it looks like it should be. A wrist at
rest wanders considerably more than a thumb resting on a stick, and the
accelerometer reports every bit of it. The range beyond the deadband is
rescaled, so the first degree of real movement is not a jump.

## Throttle is deliberately not wired up

Pitch is computed, filtered and shown on the diagnostic screen, but it drives
nothing.

Roll has a natural neutral — hands return to level against gravity, and
steering is self-centring. Pitch has none: your wrists rest at whatever angle
is comfortable, and that changes as you shift in your seat. Holding a fixed
pitch angle for a whole run is also tiring, and there is no detent to find.

So watch the pitch figure on a real run first and decide from what you see.
Wiring it to throttle afterwards is a mapping change, not new plumbing.

## Hardware

See `diagrams/gy521-stack.svg`. In short: a 4-pin header joins the two boards —
VCC, GND, SCL, SDA — and no new wire reaches the MiniKit. Three devices on the
bus, no address conflict: OLED `0x3C`, ADS1115 `0x48`, MPU-6050 `0x68`.

**Fit a 4-pin header, not an 8-pin.** A longer strip would tie the GY-521's
AD0 and INT into the ADS1115's ADDR and A0 — and A0 to A3 are the four stick
channels.

## Status

Compiled and running on the second controller (15 Dec 2026). It finds the GY-521
at boot, and Diagnostics → Tilt sensor shows live, sensible roll, pitch and
gravity (about +0.97 g on z with the controller flat). Check the steering
direction on a car and set `TILT_STEER_INVERT` if it is backwards.
