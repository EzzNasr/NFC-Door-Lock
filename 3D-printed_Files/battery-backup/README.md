# Battery backup

One lithium-ion cell keeps the lock running in a power cut, and charges by itself while the adapter is in. The lock and its signal wires do not change.

![The battery tray with its parts](media/battery_tray.jpg)

> **Status:** extra work. Designed and calculated. Not wired or tested.

## How it works
With the adapter in, the lock runs from the adapter and the charger has the cell to itself. When the adapter loses power, a transistor
connects the cell, and a booster turns the cell's voltage into 5 V.

```
5 V adapter --+--> charger board IN+ ;  charger board B+ B- --> cell
(Type-C)      |
              +--> Schottky diode ------------------+--> LOAD --> 5 V booster --> lock's 5 V input
              |                                     |
              |    charger board OUT+ --> P-MOSFET -+      (drain to OUT+, source to LOAD)
              |                              |
              +----------------- gate -------+
                                   |
                                  10k
                                   |
                                  GND       (all grounds joined, at the board's OUT-)
```

| Part | Type | Job |
|---|---|---|
| Cell | one **new, protected** 18650 lithium-ion cell in a holder | stores the energy |
| Charger board | TP4056, Type-C, with protection (`B+ B- OUT+ OUT-`) | charges one cell |
| Schottky diode | 3 A, such as SS34 | adapter feeds the lock, never the other way |
| P-MOSFET | logic level, such as AO3401 | connects the cell when the adapter is gone |
| Resistor | 10k | turns the MOSFET on quickly |
| Capacitor | 470 uF on LOAD | bridges the change |
| Booster | 5 V, at least 2 A at its input, set to 5.1 V before connecting the lock | makes 5 V from the cell |

Use a 5 V, 3 A adapter. A plain Type-C socket board cannot charge a cell: never connect one to it.

## Run time
From [`power/runtime.py`](power/runtime.py). **The loads are assumed**, so measure the real current with a USB meter.

| One cell | Wi-Fi on (289 mA) | Wi-Fi off (166 mA) |
|---|---|---|
| 2000 mAh | 3.8 h | 6.6 h |
| 2600 mAh | 5.0 h | 8.6 h |
| 3000 mAh | 5.7 h | 9.9 h |

## When the adapter is pulled
From [`power/switchover.py`](power/switchover.py), a time-step model and not a measurement. The lock keeps running at 4.1 V and 3.7 V, with the
servo working or blocked. At 3.4 V a blocked servo may restart it, so treat 3.5 V as empty.

## When the battery is empty
The [hook lock](../magnetic-hook-lock/README.md) still opens: by hand from inside, or with the key from outside.

## Safety
- Never solder on a cell. Use a holder, or a cell that already has wires.
- Check plus and minus with a meter before connecting. A swapped cell destroys the board and can catch fire.
- Do not use cells taken from old devices, or any cell that is dented, creased, swollen or hot.
- Watch the first full charge from start to end. It must stop at 4.2 V.
- PETG burns: the tray holds the cell, it is not a fire barrier. Keep it away from curtains, sun and the escape route.
- Build the circuit on its own board and test it with a resistor as load before it goes near the lock.

## Printed parts
`battery_tray` and `battery_strap`, for one 18650 cell (20 x 20 x 72 mm) and boards up to 32 mm wide. Also two M3 x 10 screws and two 4 x 30 mm wood screws.
To change the size, edit the values at the top of [`cad/tray.py`](cad/tray.py) and run it (needs `cadquery`).
