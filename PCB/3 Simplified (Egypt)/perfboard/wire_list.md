# Wire list

Written by `tools/draw.py` from the checked design. Holes are column,row as printed on the drawings.

## Top side, insulated wire
| Wire | Net | Path |
|---|---|---|
| W1 | 3V3 | 21,18 → 21,15 → 7,15 |

Solder W1 only at its two ends.

## Solder side, bare wire
Solder at the ends, the corners and every part leg the wire passes.

| Wire | Net | Holes (column,row), in order |
|---|---|---|
| S1 | 5V_IN | 6,2 → 10,2 |
| S2 | 5V_SW | 4,2 → 4,3 |
| S3 | +5V | 4,8 → 20,8 → 20,11 |
| S4 | +5V | 4,8 → 3,8 → 3,19 |
| S5 | +5V | 11,7 → 11,8 |
| S6 | GND | 1,5 → 23,5 → 23,13 |
| S7 | GND | 21,11 → 23,11 |
| S8 | GND | 23,13 → 14,13 → 14,12 |
| S9 | GND | 12,2 → 12,5 |
| S10 | GND | 12,2 → 14,2 |
| S11 | GND | 13,4 → 13,5 |
| S12 | GND | 1,5 → 1,20 → 8,20 → 8,19 |
| S13 | GND | 8,19 → 8,17 → 6,17 → 6,14 |
| S14 | SCL | 7,19 → 7,18 → 5,18 → 5,12 → 9,12 → 9,14 |
| S15 | SDA | 10,19 → 10,16 → 8,16 → 8,14 |
| S16 | BUZZER | 11,19 → 11,12 |
| S17 | SERVO_PWM | 12,19 → 12,11 → 19,11 |
| S18 | LED1 | 13,19 → 13,16 |
| S19 | LED2 | 14,19 → 14,17 |
| S20 | LED3 | 15,19 → 15,18 |
| S21 | LED1_A | 17,16 → 17,14 |
| S22 | LED2_A | 18,17 → 18,15 → 20,15 → 20,14 |
| S23 | LED3_A | 19,18 → 19,17 → 23,17 → 23,14 |
| S24 | PWR_A | 7,7 → 7,6 |
| S25 | 3V3 | 21,19 → 21,18 |
| S26 | 3V3 | 7,15 → 7,14 |

## Where each part leg goes
| Part | Value | Legs |
|---|---|---|
| J1 | spare 5 V screw terminal | 1: 10,2, 2: 12,2 |
| J3 | USB-C breakout + (VBUS) | 1: 8,2 |
| J2 | USB-C breakout - (GND) | 1: 14,2 |
| SW1 | rocker switch, 2 wires | 1: 6,2, 2: 4,2 |
| D5 | 1N5819 | A: 4,3, K: 4,8 |
| R5 | 470 | 1: 7,7, 2: 11,7 |
| D6 | red power LED | A: 7,6, K: 7,5 |
| D4 | 1N5819 | A: 13,4, K: 13,8 |
| C1 | 1000uF | -: 18,5, +: 18,8 |
| M1 | servo SIG,+5V,GND | 1: 19,11, 2: 20,11, 3: 21,11 |
| J4 | PN532 GND,VCC,SDA,SCL | 1: 6,14, 2: 7,14, 3: 8,14, 4: 9,14 |
| BZ1 | buzzer | +: 11,12, -: 14,12 |
| R2 | 470 | 1: 13,16, 2: 17,16 |
| R3 | 470 | 1: 14,17, 2: 18,17 |
| R4 | 470 | 1: 15,18, 2: 19,18 |
| D1 | white LED | A: 17,14, K: 17,13 |
| D2 | yellow LED | A: 20,14, K: 20,13 |
| D3 | green LED | A: 23,14, K: 23,13 |
| U1 | ESP32 DevKitC signal header | pin 19 (5V) at 3,19 to pin 1 (3V3) at 21,19 |
