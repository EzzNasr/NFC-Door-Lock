# Wiring

![Breadboard wiring](breadboard_wiring.png)

| Signal | ESP32 pin | Breadboard row | Connects to |
|---|---|---|---|
| PN532 SDA | GPIO 14 | 11 | reader SDA |
| PN532 SCL | GPIO 13 | 8 | reader SCL |
| PN532 power | 3V3, GND | 22, blue rail | reader VCC, GND |
| Servo signal | GPIO 26 | 13 | orange or yellow wire |
| Servo power | 5V, GND | 4, blue rail | red, brown |
| Buzzer | GPIO 27 | 12 | buzzer + |
| LED 1, 2, 3 | GPIO 25, 33, 32 | 14, 15, 16 | LED long leg, through a resistor |

- The circuit is powered from the ESP32's USB cable.
- Solder the PN532's header pins, or hold them firmly. Loose pins can cause dropouts.
- If the reader stops answering, unplug USB for 10 seconds. Restarting the ESP32 alone does not cut the reader's power.
- Set the PN532 switches to 1 ON, 2 OFF (I2C), then reconnect power.
- Many breadboards have side rails that are split in the middle. Join both halves of the ground rail.
- The single-layer PCB uses the same pins as this breadboard. The two-layer PCB uses GPIO 21 (SDA) and 22 (SCL) for the reader: set `BREADBOARD_WIRING` to `0` in `config.h` for that one.

## Photos
![Breadboard during assembly](photos/breadboard_first_build.jpg)

The breadboard during assembly, before the final wiring corrections. The capacitor, diode and green terminal are for an
optional external 5 V supply and are not used when running from USB.

![PN532 reader](photos/pn532_reader.jpg)

The PN532 reader used in the final build, in I2C mode. The green LED at its left edge is not part of the circuit.
