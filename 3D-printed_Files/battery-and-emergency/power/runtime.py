"""Run time of the lock on a backup supply. Plain arithmetic from assumed loads, nothing measured.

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
SUPPLY = {
    # name: (label mAh, cell V, share of the label that is really there)
    "Closed mini UPS, 10400 mAh label": (10400, 3.7, 0.50),
    "Battery shield, one 3000 mAh cell": (3000, 3.6, 0.90),
    "Power bank, 10000 mAh label": (10000, 3.7, 0.65),
    "4 x AA NiMH, 2000 mAh, no converter": (2000, 4.8, 0.80),
}


def main():
    print(f"servo adds {SERVO:.2f} mA on average")
    for n, (mah, cell, real) in SUPPLY.items():
        wh = mah * cell / 1000 * real * (1.0 if "no converter" in n else BOOST)
        if "no converter" in n:         # current comes straight from the cells
            h = lambda i: mah * real / (i + SERVO)
        else:
            h = lambda i: wh / (V * (i + SERVO) / 1000)
        print(f"{n:38s} {wh:5.1f} Wh   Wi-Fi on ({WIFI_ON:.0f} mA) {h(WIFI_ON):4.1f} h   off ({WIFI_OFF:.0f}) {h(WIFI_OFF):4.1f} h   slow reader ({SLOW:.0f}) {h(SLOW):4.1f} h")


if __name__ == "__main__":
    main()
