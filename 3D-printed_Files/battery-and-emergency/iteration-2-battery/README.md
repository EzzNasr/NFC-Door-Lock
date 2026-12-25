# Iteration 2: battery backup

One lithium-ion cell keeps the lock running in a power cut, and charges by itself while the adapter is in.
**The lock itself does not change:** use the parts from [magnetic-hook-lock](../../magnetic-hook-lock/README.md).

![The battery tray beside the lock](media/labelled.jpg)

**[Watch the video](media/battery.mp4)** (19 s). It shows the fork as one piece, before the lock got its magnet link. The battery works the same way.

> **Status:** designed and calculated. Not wired or tested.

## Look at your battery and board first
| If the battery is | Then |
|---|---|
| **one 3.7 V cell** (4.2 V when full) with a protection board | this design fits |
| a pack of 7.4 V, 11.1 V or more | **stop.** The charger below is for one cell only. The pack needs its own charger |
| a closed USB power bank | no circuit needed. Plug it in between, and check that it does not cut out when its charger is pulled |

| If the Type-C board is | Then |
|---|---|
| a plain socket board (only 5 V and ground come out) | it **cannot charge or switch** a battery. Never connect a cell to it |
| a charger board (TP4056 or similar, marked `B+ B- OUT+ OUT-`) | right for charging. It still needs the small switch-over circuit below |

### A cell taken from a rechargeable vape
The plan is for a **5.6 Wh cell: one 3.7 V cell of about 1500 mAh**.
- **Charging:** 0.5 A is the gentle choice and lets a 2 A adapter do. For that, put 2.4k on the charger chip's `PROG` pin. The usual 1 A is
  0.7 times the capacity: only if the vape itself was made to charge that fast, and then with a 3 A adapter.
- **Protection:** the vape's protection may be on the circuit left behind. Use a charger board with its own (`OUT+` and `OUT-` beside `B+` and `B-`).
- **Peaks:** a cell from a vape with a 20 to 30 W heater gives far more current than the lock needs.
- **Before connecting:** measure plus and minus. Expect 3.0 to 4.2 V, and the same again an hour later. Below 2.5 V, recycle it.
- Do not use it if it is dented, swollen or leaking. Keep its wires long, cut and tape them one at a time, and never solder on the cell.
- Measure its size and set `bat_l`, `bat_w`, `bat_h`: the tray is drawn for 20 x 20 x 72 mm.

A new, protected 18650 cell in a holder is safer and lasts about twice as long.

## Why a charger board alone is not enough
If the lock hangs on the battery while it charges, the charger sees the lock's current and cannot tell when the cell is full.
The three parts below fix it: with the adapter in, the lock runs from the adapter and the charger has the cell to itself.

## Wiring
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
| Charger board | TP4056, Type-C, **with protection** | charges one cell, 1 A |
| Schottky diode | 3 A, such as SS34 | adapter feeds the lock, never the other way |
| P-MOSFET | logic level, such as AO3401 | connects the cell when the adapter is gone. Off while the adapter is in |
| Resistor | 10k, not 100k | turns the MOSFET on quickly |
| Capacitor | 470 uF on LOAD | bridges the change |
| Booster | 5 V, at least 2 A at its input, set to 5.1 V **before** connecting the lock | makes 5 V from the cell |

- Adapter: 5 V. 2 A when charging at 0.5 A, 3 A when charging at 1 A. It runs the lock at the same time.
- Some charger boards get no power from a C-to-C cable, because two 5.1k resistors are missing. Use an A-to-C cable then.
- The lock's signal pins do not change. Build this on its own board and test it with a resistor as load before it goes near the lock.

## What happens when the adapter is pulled
From [`power/switchover.py`](../power/switchover.py), a time-step model, **not a measurement**:

| Cell | Lock at 290 mA | 590 mA | 860 mA (stiff or blocked servo) |
|---|---|---|---|
| 4.1 V | keeps running | keeps running | keeps running |
| 3.7 V | keeps running | keeps running | keeps running, at the booster's limit |
| 3.4 V | keeps running | keeps running | **may restart** |

So treat 3.5 V as empty. The lock's magnet link makes the last column rare, because it slips before the servo stalls. A stronger booster gives more margin. When Wi-Fi sends while the servo is blocked, the current can be higher still.

## Run time
From [`power/runtime.py`](../power/runtime.py). **The loads are assumed.** Measure the real current with a USB meter.

| One cell | Wi-Fi on (289 mA) | Wi-Fi off (166 mA) |
|---|---|---|
| **1500 mAh (5.6 Wh)** | **2.9 h** | **5.0 h** |
| 2000 mAh | 3.8 h | 6.6 h |
| 2600 mAh | 5.0 h | 8.6 h |
| 3000 mAh | 5.7 h | 9.9 h |

## Optional: let the ESP32 see it
Both pins are free and are inputs only. Not written in the firmware yet.

| Signal | Divider | Pin |
|---|---|---|
| Battery voltage | 100k from the cell, 100k to ground | GPIO 35 (half the voltage) |
| Adapter present | 100k from the adapter's 5 V, 150k to ground | GPIO 34 (3.0 V) |

Suggested behaviour: beep twice when the adapter is lost, turn Wi-Fi off after a few minutes, warn at 3.6 V, stop moving the servo at 3.5 V.
**Never open by itself.**

## When the battery is empty
From inside: pull the red peg out, then lift the hook. That never needs power.
From **outside there is no way in** until power returns. That is what [iteration 1](../iteration-1-key/README.md) is for.

## Safety
- Use a protected cell with wires or tabs already on it, or a holder. **Never solder on a cell.**
- Check plus and minus with a meter before connecting. A swapped cell destroys the board and can catch fire.
- No old laptop cells. Stop using one that swells, smells or gets hot.
- Watch the first full charge from start to end. It must stop at 4.2 V.
- The tray is open so the charger can cool. PETG burns: the tray holds the cell, it is not a fire barrier. Keep it away from curtains, sun and the escape route.

## Parts
| Printed | |
|---|---|
| `battery_tray`, `battery_strap` | sized for one 18650 cell with wires (20 x 20 x 72 mm) and boards up to 32 mm wide. Change `bat_l`, `bat_w`, `bat_h`, `brd_w` in [`cad/upgrade.py`](../cad/upgrade.py) |

Also M3 x 10 screws, 2, and wood screws 4 x 30, 2. A cell not in a holder needs its bare ends covered.

Prices seen in **search results on 25 December 2026**; the shop pages could not be opened. TP4056 Type-C board: 18 to 35 EGP
([Makers Electronics](https://makerselectronics.com/product/tp4056-type-c-lithium-battery-chargi/), [Electrolik](https://electrolik-eg.com/?p=9980)).
No local price found for the booster and the MOSFET.

Sources for the switch-over: [TP4056 and load sharing](https://www.best-microcontroller-projects.com/tp4056-page2.html),
[load sharing explained](https://ttsiodras.github.io/loadsharing.html).
