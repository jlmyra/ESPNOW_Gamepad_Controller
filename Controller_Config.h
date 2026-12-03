#ifndef CONTROLLER_CONFIG_H
#define CONTROLLER_CONFIG_H

//********************************************************************************
// ESP-NOW GAMEPAD CONTROLLER - SETTINGS
// Board: MH-ET LIVE MiniKit (breadboard prototype)
//********************************************************************************

#include <stdint.h>

// ---------------------------------------------------------------------------
// CARS
// Nothing to enter here. Each car announces its name over ESP-NOW once a second
// (the name is VEHICLE.name in the car's Model_Variables.h). The controller
// starts on the Connect screen, lists the cars it hears and connects to the one
// you select. A car another controller is driving is shown as "in use".
// ---------------------------------------------------------------------------
#define MAX_CARS             6      // Most cars the Connect screen can list
#define CAR_LIST_TIMEOUT_MS  3500   // Drop a car from the list this long after its last announcement

// ---------------------------------------------------------------------------
// PINS (MH-ET LIVE MiniKit)
// Two controllers run this firmware. The first reads its sticks on the ESP32's
// own converter, through the pins below. The second reads them through an
// ADS1115 on the I2C bus and leaves these four pins unconnected. The sketch
// works out which board it is on at start-up - see STICKS.
// If your breadboard uses the No-Spring wiring (left X on 36, left Y on 39),
// swap PIN_LEFT_Y and PIN_LEFT_X.
// ---------------------------------------------------------------------------
#define PIN_LEFT_Y      36   // ADC1, input only. First controller only.
#define PIN_LEFT_X      39   // ADC1, input only
#define PIN_RIGHT_Y     34   // ADC1, input only
#define PIN_RIGHT_X     35   // ADC1, input only
#define PIN_VBAT        32   // ADC1, controller battery through a divider

#define PIN_SW_A_UP     26   // 3-way switch A (was AUX1)
#define PIN_SW_A_DOWN   13
#define PIN_SW_B_UP     27   // 3-way switch B (was AUX2)
#define PIN_SW_B_DOWN   14
#define PIN_CLICK_L      4   // Left stick click
#define PIN_CLICK_R     16   // Right stick click
#define PIN_SHOULDER_L  17   // Car: turbo
#define PIN_SHOULDER_R  18
#define PIN_TOP_1       19   // Menu / Back
#define PIN_TOP_2       23   // OK / Select

#define PIN_BUZZER      25   // Buzzer (see BUZZER below)

// ---------------------------------------------------------------------------
// BUZZER
// Default: passive piezo (Same Sky CPT-1207-5LTH-T) wired straight from
// PIN_BUZZER to GND and driven with a tone, so each alert sounds different.
// For an active buzzer (e.g. TMB12A03 via a transistor, or a 3-pin module),
// comment out BUZZER_PASSIVE and set BUZZER_ON_LEVEL (modules often use LOW).
// ---------------------------------------------------------------------------
#define BUZZER_PASSIVE
#define BUZZER_ON_LEVEL HIGH        // Active buzzer only
#define TONE_URGENT     4000        // Hz: link lost, car battery critical (piezo is loudest here)
#define TONE_WARN       2700        // Hz: car battery low
#define TONE_INFO       3300        // Hz: controller battery low, start-up chirp

#define PIN_I2C_SDA     21   // OLED
#define PIN_I2C_SCL     22

// All buttons and switches connect the pin to GND when pressed (internal pull-ups).

// ---------------------------------------------------------------------------
// DISPLAY - uncomment exactly ONE line. All are 128x64 I2C (address 0x3C).
// ---------------------------------------------------------------------------
#define DISPLAY_SSD1309      // 2.42" SSD1309 (AITRIP 4-pin I2C module)
// #define DISPLAY_SH1106    // 1.3" SH1106
// #define DISPLAY_SSD1306   // 0.96" / 1.3" SSD1306

// If the 2.42" screen shows garbage or is shifted, try its other setup by
// uncommenting the next line (some SSD1309 modules need it).
// #define SSD1309_ALT_INIT

// ---------------------------------------------------------------------------
// STICKS
// Defaults until you run "Calibrate sticks" from the menu (saved in flash).
// ---------------------------------------------------------------------------
// Two sets, because the two controllers read their sticks differently. The
// sketch picks between them at start-up by looking for an ADS1115 on the bus,
// so one build runs correctly on either board.
//
// ESP32 path: 12-bit, 0-4095 across a nominal 3.3 V. Espressif's suggested
// input range at 11 dB is only 150-2450 mV, which is why roughly half of one
// direction of stick travel reads flat on this path.
// ADS1115 path: gain ONE is +/-4.096 V full scale, 125 uV a count, so a 3.3 V
// supply puts full travel near 0-26400 counts, linear end to end.
#define ADS1115_ADDR     0x48    // ADDR pad bridged to its own GND pad
#define ADS_CH_LEFT_X    0       // A0
#define ADS_CH_LEFT_Y    1       // A1
#define ADS_CH_RIGHT_X   2       // A2
#define ADS_CH_RIGHT_Y   3       // A3

#define ESP_STICK_DEADZONE     60
#define ESP_CAL_MIN_SPAN      100
#define ESP_DEFAULT_CAL_MIN     0
#define ESP_DEFAULT_CAL_MID  2048
#define ESP_DEFAULT_CAL_MAX  4095

#define ADS_STICK_DEADZONE    400
#define ADS_CAL_MIN_SPAN      650
#define ADS_DEFAULT_CAL_MIN     0
#define ADS_DEFAULT_CAL_MID 13200
#define ADS_DEFAULT_CAL_MAX 26400
// Default directions: true = the raw reading goes DOWN when the stick goes up/right.
// The existing breadboard sticks read this way. Calibration detects it automatically.
#define DEFAULT_REVERSE  true

// ---------------------------------------------------------------------------
// CONTROLLER BATTERY (1S LiPo through a divider into PIN_VBAT)
// Default: two 100k resistors (halves the voltage). Below 1.0 V = not wired.
// ---------------------------------------------------------------------------
#define VBAT_R1          100000.0   // Battery + to pin
#define VBAT_R2          100000.0   // Pin to GND
#define VBAT_LOW_V       3.50       // Beep and show warning below this

// ---------------------------------------------------------------------------
// TIMING
// ---------------------------------------------------------------------------
#define TX_INTERVAL_MS       20     // 50 packets per second
#define LINK_TIMEOUT_MS      500    // No telemetry for this long = link lost
#define DISPLAY_INTERVAL_MS  100    // Screen refresh

#define DEBUG_SERIAL         true   // Print status to Serial every 500 ms

#endif // CONTROLLER_CONFIG_H
