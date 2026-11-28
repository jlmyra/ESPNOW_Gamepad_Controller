# ESP-NOW Gamepad Controller (MiniKit breadboard version)

Handheld controller for the ESP32 RC cars, using ESP-NOW. It sends the same 7-byte
packet as the MultiWii drone transmitters, so the drone can be added later as a
second profile. This version drives **cars only**.

## Files

| File | Purpose |
|------|---------|
| `ESPNOW_Gamepad_Controller.ino` | Main sketch |
| `Controller_Config.h` | Pins, display type, battery divider, car-list settings |
| `ESPNOW_Packets.h` | Packet format; identical copy in the car sketch |

Library: **U8g2** (Arduino Library Manager). Board: ESP32 Dev Module, core 3.0.7 or newer.

## Wiring (MH-ET LIVE MiniKit)

| Function | GPIO | Notes |
|---|---|---|
| Left stick Y / X | 36 / 39 | Same as the standard transmitter |
| Right stick Y / X | 34 / 35 | Same as the standard transmitter |
| Controller battery | 32 | 1S LiPo through 100k/100k divider (optional) |
| Switch A up / down | 26 / 13 | On-off-on switch, centre pin to GND |
| Switch B up / down | 27 / 14 | On-off-on switch, centre pin to GND |
| Stick click L / R | 4 / 16 | |
| Shoulder L / R | 17 / 18 | Left shoulder = turbo |
| Top button 1 / 2 | 19 / 23 | MENU-BACK / OK |
| Buzzer | 25 | CPT-1207-5LTH-T piezo, other pin to GND (active buzzer selectable in config) |
| OLED SDA / SCL | 21 / 22 | 2.42" SSD1309, VDD to 3.3 V (SH1106/SSD1306 selectable in config) |

Buttons and switches connect the pin to GND; the sketch turns on internal pull-ups.
If your breadboard uses the No-Spring wiring (left X on 36), swap `PIN_LEFT_Y` and
`PIN_LEFT_X` in `Controller_Config.h`.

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
