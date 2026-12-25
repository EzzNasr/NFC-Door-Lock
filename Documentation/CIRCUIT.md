# Circuit: the corrected netlist

This is what the board should connect. It was read from the KiCad files with KiCad 9.0.8, then corrected.
Breadboard version: [`WIRING.md`](WIRING.md). KiCad changes: [`CHANGES.md`](<../PCB/2 Corrected/CHANGES.md>). Simulation: [`simulation/README.md`](../simulation/README.md).

## Netlist

| Net | Connects |
|---|---|
| `5V_IN` | J1 pin 1, J3 ("Type C +"), one side of the power switch |
| `5V_SW` | other side of the switch, D5 anode |
| `+5V` | D5 cathode, ESP32 5V (pin 19), servo + (M1 pin 2), **C1 +**, D4 cathode, R5 |
| `GND` | J1 pin 2, J2 ("Type C −"), servo − (M1 pin 3), **C1 −**, D4 anode, all LED cathodes, buzzer −, PN532 GND, ESP32 GND |
| `3V3` | ESP32 3V3 (pin 1), PN532 VCC |
| `SERVO_PWM` | GPIO 26 (pin 10), servo signal (M1 pin 1). **Nothing else** |
| `BUZZER` | GPIO 27 (pin 11), buzzer + |
| LED 1 / 2 / 3 | GPIO 25 (pin 9) → R2 → D1; GPIO 33 (pin 8) → R3 → D2; GPIO 32 (pin 7) → R4 → D3 |
| Power LED | `+5V` → R5 → red LED → GND |
| `SDA` | PN532 SDA: GPIO 21 (pin 33) on the PCB, or GPIO 14 (pin 12) |
| `SCL` | PN532 SCL: GPIO 22 (pin 36) on the PCB, or GPIO 13 (pin 15) |

- Pin numbers count from the 3V3 corner: 1-19 down the signal side, 20-38 back up the other side.
- ESP32 GND is on pins 14, 32 and 38, joined inside the DevKit. Pin 14 is on the signal side, so with the reader on
  GPIO 14/13 **every connection is on one side** (pins 1-19).
- GPIO 21/22 needs `BREADBOARD_WIRING 0` in `config.h` (not yet run on hardware). GPIO 14/13 needs `1`, which is tested.
- Leave GPIO 12 (pin 13) and the flash pins 16-18 and 20-22 unconnected.

## Parts

| Ref | Value | Note |
|---|---|---|
| C1 | 1000 uF, 10 V or more | across `+5V` and `GND`, right at the servo header. 470 uF (project report) is also allowed |
| D4 | 1N5819 | across the rail, **stripe to +5V**. Was 1N4148 |
| D5 | 1N5819 | new, in series with the supply, **stripe to +5V**. Stops USB feeding back into the adapter |
| R2-R5 | 470 ohm | was 500, not a standard value |
| D1-D3, power LED | white, yellow, green, red | |
| M1 | SG90-type servo | header order: signal, +5V, GND |
| BZ1 | the tested buzzer | driven straight from the GPIO, as on the breadboard |
| J4 | 1x4, 2.54 mm | order GND, VCC, SDA, SCL |

## Before you build: measure the ESP32
The PCB footprint has its two pin rows **25.4 mm** apart. In the breadboard photo the DevKit sits in rows a and h,
which is 9 holes, or **22.86 mm**. So the real board probably does not fit the PCB. Measure it with a ruler first.

## Design choices
1. **The switch cuts the whole external supply** (ESP32 and servo). It does not cut USB power.
2. **D5 is fitted.** It costs about 0.3-0.4 V. If USB and the adapter are never used together, a wire link can replace it.
   In simulation, with Wi-Fi on and an ordinary cable, D5 is the difference between a possible restart and none. Use a short, thick cable.
3. **Reader pins**: 21/22 stay on the existing PCB; a one-sided board is easier with 14/13.
4. **No I2C pull-ups added.** The tested reader works without extra ones. Add 4.7 k to 3V3 on SDA and SCL only if a reader needs them.
5. **A larger servo (MG996R, 2.5 A) is not covered.** D5 and the tracks are chosen for an SG90.
