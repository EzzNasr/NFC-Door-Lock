"""Run time of the lock on one Li-ion cell with a 5 V booster. Plain arithmetic from assumed loads, nothing measured.

    python runtime.py
"""
V = 5.0
# mA at 5 V. The first two come from ../../../simulation (itself assumed); the split is assumed here.
WIFI_OFF = 166.0
WIFI_ON = 256.0 + 0.10 * 330.0          # 330 mA bursts, taken as 10 % of the time
READER = 100.0                          # part of WIFI_OFF that is the reader with its field on
SLOW = WIFI_OFF - READER + 0.25 * READER   # reader on for a quarter of the time
SERVO = 300.0 * 2.0 * 20 / 86400        # 20 moves a day, 2 s each, 300 mA: average mA
BOOST = 0.85                            # cell to 5 V
CELL_V = 3.6                            # average voltage of one Li-ion cell
REAL = 0.90                             # share of the label that is used before the low-battery stop
CELLS = (500, 1000, 1500, 2000, 2600, 3000)        # label mAh of one cell; add yours


def hours(mah, ma):
    return mah * CELL_V / 1000 * REAL * BOOST / (V * (ma + SERVO) / 1000)


def main():
    print(f"servo adds {SERVO:.2f} mA on average")
    for c in CELLS:
        print(f"one {c} mAh cell   Wi-Fi on ({WIFI_ON:.0f} mA) {hours(c, WIFI_ON):4.1f} h   off ({WIFI_OFF:.0f}) {hours(c, WIFI_OFF):4.1f} h"
              f"   slow reader ({SLOW:.0f}) {hours(c, SLOW):4.1f} h")


if __name__ == "__main__":
    main()
