// Hardware settings. Edit here if your wiring differs.
#pragma once

// 1 = one-breadboard wiring (PN532 on GPIO 14/13, everything on one side of the ESP32)
// 0 = PCB wiring / project PDF (PN532 on GPIO 21/22)
#define BREADBOARD_WIRING 1

#if BREADBOARD_WIRING
  #define PIN_SDA 14
  #define PIN_SCL 13
#else
  #define PIN_SDA 21
  #define PIN_SCL 22
#endif

#define PIN_SERVO   26
#define PIN_LED_W   25   // white:  reading
#define PIN_LED_Y   33   // yellow: checking
#define PIN_LED_G   32   // green:  unlocked
#define PIN_BUZZER  27

#define SERVO_LOCKED_DEG    0    // adjust these two to fit your sliding lock
#define SERVO_UNLOCKED_DEG  90
#define SERVO_MOVE_MS       1000 // servo signal is switched off after this long
#define AUTO_LOCK_MS        0    // 0 = stay unlocked until locked again; e.g. 5000
