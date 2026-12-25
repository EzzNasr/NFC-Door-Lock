# Backup power and outside emergency key

A proposed upgrade for the [magnetic hook lock](../magnetic-hook-lock/README.md): the lock keeps working in a power cut,
and a key opens it from outside when there is no power at all.

![The key lever lifting the hook](media/labelled.jpg)

**[Watch the video](media/backup_and_emergency.mp4)** (33 s)

> **Status:** designed, and checked by calculation. Nothing here has been printed, bought, wired or tested.
> The breadboard build stays as it is. This is a light-duty project lock, not a security lock.

## The problem
The hook lock can be opened by hand from inside only. If the power fails while everyone is out, nobody can get in.

## The proposal
| Part | Choice | Why |
|---|---|---|
| Backup power | A **closed mini UPS with a 5 V USB output** (the kind sold for routers), between the adapter and the lock | No loose lithium cells and no battery soldering. Made to be charged and used at the same time |
| Cheaper backup | A **power bank that can charge and supply at the same time**, if it passes the test below | You may already own one |
| Emergency opening | A **door key cylinder** that turns a printed lever, which lifts the hook | Works with no power, a dead servo or a dead ESP32 |
| Getting out | Lift the bar on the hook by hand | No key, phone or power. No peg to pull first |

## Backup power

### Options
| | Mini UPS, 5 V output | Power bank with pass-through | 18650 battery shield (V3 type) | 4 x AA NiMH |
|---|---|---|---|---|
| Price seen in Egypt | 888 EGP (12 V model), 1435 to 3121 EGP (others). **No local 5 V model confirmed** | about 950 to 1600 EGP | 100 EGP, out of stock, plus a cell (130 to 235 EGP) | holder 22 EGP, cells about 300 to 600 EGP |
| When mains fails | No gap, according to one maker (WGP) | Differs by model. Some cut out briefly, which restarts the ESP32 | Users report a gap of a few seconds | Needs an extra diode circuit |
| Charges by itself | yes | yes, if it has pass-through | yes, but it has no load sharing | no, take the cells out |
| Run time, Wi-Fi on / off | 11 h / 20 h | 14 h / 25 h | 6 h / 10 h | 5.5 h / 9.6 h |
| Soldering | none | none | a little | some |
| Safety | closed product | closed product | loose lithium cell: wrong way round destroys it | safest cells |
| Verdict | **pick** | **cheaper fallback** | no | no |

**The charger trap.** A small charger board (TP4056) with a boost converter is not a real UPS. The lock and the cell share the
charger's current, so the charger cannot tell when the cell is full. A proper unit feeds the lock from the adapter and charges the
battery separately ("power path" or "load sharing").

### Run time
From [`power/runtime.py`](power/runtime.py). **Every load below is assumed, not measured.** Measure the real current with a USB meter before buying.

`hours = label mAh x cell volts / 1000 x real share x converter / (5 V x load)`

For the mini UPS with 10400 mAh on its label: `10400 x 3.7 / 1000 = 38.5 Wh`, `x 0.5 x 0.85 = 16.4 Wh`.

| Mode | Load at 5 V | Arithmetic | Run time |
|---|---|---|---|
| Wi-Fi on | 289 mA (256 + a tenth of the 330 mA bursts) | 16.4 / 1.45 W | 11 h |
| Wi-Fi off | 166 mA | 16.4 / 0.83 W | 20 h |
| Wi-Fi off, reader on a quarter of the time | 91 mA (66 + a quarter of 100) | 16.4 / 0.46 W | 36 h |

Assumed: half of the label capacity is real (labels are often too high), 85 % converter efficiency, 100 mA of the load belongs to the reader.
The servo adds almost nothing: 20 moves a day average 0.14 mA. Below about 100 mA some supplies switch themselves off, so do not go to the slow mode without trying it.

### Wiring
```
wall adapter -> mini UPS -> 5 V USB output -> board's 5 V input -> switch -> D5 -> +5V (ESP32, servo)
      |
      +-- 100k --+-- GPIO 35          optional: tells the ESP32 that mains is off
                 |
                150k
                 |
                GND
```
- The supply plugs in where the adapter plugs in now. **No signal pin changes.** On the breadboard it is simply the USB cable.
- D5 still costs about 0.35 V, as with the adapter. Use a short, thick cable.
- The divider is for a **5 V** adapter (it gives 3.0 V at the pin). For a 12 V adapter use 300k and 100k (3.0 V). GPIO 35 is free, is input only and works with Wi-Fi on.
- Only a 12 V mini UPS for sale? Put a ready-made 12 V to 5 V USB converter after it.

### What the lock should do
| State | Action |
|---|---|
| Mains lost | Two short beeps. Keep the card working. Turn Wi-Fi off after a few minutes to double the run time |
| Running for a long time (70 % of the measured run time) | A low beep at each card and a slow blink |
| Nearly empty | Finish any movement, park the servo, stay as it is. **Never open by itself.** Inside and the key still work |
| Mains back | Restart Wi-Fi. If the ESP32 had switched off, it locks when it starts, as today |

A closed supply does not report its charge, so the warning counts time since mains was lost. This firmware is not written yet.

### Safety
- Use a closed unit with its own charger. Never charge a bare lithium cell from 5 V, and never solder on a cell.
- Do not use old laptop or "recycled" cells. Stop using a unit that swells, smells or gets hot.
- Keep it in the open tray, away from curtains, sun and heat, and not on the escape route. PETG burns: the tray holds the unit, it is not a fire barrier.

### Test for a power bank
Run the lock from it with its charger plugged in, then pull the charger, 10 times. Plug it back in, 10 times. The ESP32 must not
restart (the LEDs and buzzer stay quiet). Then leave it overnight on battery: it must not switch itself off.

## Emergency opening

| | Key cylinder and lever | Hidden cable pull | Power contacts outside |
|---|---|---|---|
| Needs | a key | knowing where it is | the normal card and a power bank |
| Dead battery | works | works | works |
| Dead servo or ESP32 | **works** | works | **does not work** |
| Against an outsider | as good as the cylinder | weak: once found, anyone can use it | good, if the contacts carry power only and no USB data |
| Printing and building | 5 small parts, one 32 mm hole in the door | easy | easy |
| Looks | like an ordinary lock | invisible | two small contacts |
| Verdict | **pick** | no | useful extra later |

### Another key design in this repository
The hook lock's own branch, `3d-lock-mechanism`, has since gained a second key release: a rod through the **frame**, in line with the hook's pivot,
turned by a small cam lock in a box outside. Build one of the two, not both.

| | Key in the door (this folder) | Key in the frame (hook lock folder) |
|---|---|---|
| Hole | 32 mm, through the door | small, for an M4 rod, straight through about 100 mm of frame |
| Seen from outside | an ordinary keyhole | an 80 x 80 mm box, 44 mm deep |
| Key cylinder | full-size door cylinder | small 20 mm cam lock, usually weaker |
| Door out of line | works within 3 to 5 mm | does not matter |
| Servo | parked out of the way | the key also turns the servo. Calculated to work even if it is stalled |
| Lock parts to change | five | base, front plate and hook, slightly |

Choose the door if it may be drilled and security matters more. Choose the frame if the door may not be drilled and the frame is solid.
The wide, parked fork could also free the servo in the frame design, but that combination has not been checked.

### How it works
1. The cylinder goes through the door. Its flat tail bar turns the purple hub and lever.
2. Turning the key about 130 degrees brings the lever's pin under the bar on the hook and lifts it. A magnet takes over at the top.
3. The door opens. Turn the key back to take it out, and the lever is out of the way again.

**The fork had to change.** In the first design the servo's fork would hold the hook back. The new fork is wide, and the servo
**parks it in the middle** after each move. The hook is then free for a hand or a key over its whole travel.

### Security, honestly
- It is as strong as the cylinder and the door. Buy a real pin cylinder, not a small cabinet lock. Its fixing screws must be on the inside only.
- With the fork parked, only a light magnet holds the hook down. The gap between door and frame must be covered from outside by the door stop. If it is not, fit a cover strip.
- Keep the spare key away from the door.
- The key only opens. With no power, the hook cannot be locked from outside.
- If power is lost in the second when the servo is moving, the fork may stop in the way. The key can then have to push the unpowered servo, which could damage its small gears. The backup makes this unlikely.

## Checked figures
From [`cad/checks.py`](cad/checks.py) on the real part shapes. All results: [`checks/results.json`](checks/results.json).

| Check | Result |
|---|---|
| Servo moves the hook, fork anywhere it can be, 2 degree steps | no parts touch |
| Fork parked (error up to 2.5 degrees): hook goes from locked to raised | never touches the fork |
| Key turned through its whole range | no parts touch, except the pin on its bar |
| Same with the door off by 3 mm sideways, 4 mm up or down, 2 mm back or 5 mm forward | works in all 8 corners. The hook reaches at least 76.3 degrees, and the magnet takes over from 75.2 |
| Door opens with the lever at rest, or with the key still turned | no parts touch |
| Lock still closes with the ring off by 10, 10 and 8 mm | all 8 corners |
| Servo torque needed / usable | 0.055 / 0.088 N m (margin 1.6) |
| Key torque needed | 0.06 N m, very light |

The checks pass with the hook lock as it is on this branch, and with its newer version on `3d-lock-mechanism`. The STL files here belong to
the version on this branch: run `cad/upgrade.py` again if the newer one is merged.

The model uses the first lock's assumptions for magnets, friction and servo. The key's own friction is not included.
The door errors allowed here are smaller than the ring's own, so mark the cylinder hole **after** the lock is fitted.

## Parts
The lock keeps `release_peg` and `ring`. These are new or changed:

| Printed part | |
|---|---|
| `base`, `front_plate`, `hook`, `fork`, `servo_bracket` | changed: use these instead of the first version |
| `lift_bar`, `key_plate`, `key_hub`, `key_lever`, `key_cap` | the emergency key |
| `ups_tray`, `ups_strap` | holds the backup supply |

| Bought part | Note |
|---|---|
| Mini UPS with 5 V USB output | measure it, then set `ups_l`, `ups_w`, `ups_h` |
| Rim cylinder with a flat tail bar, back plate and long screws, for a 40 mm door | key must come out in **one position only**. Measure the tail bar and set `tail_w`, `tail_t` |
| M3 x 10 screw, 4; M3 x 12 screw, 1 | lift bar, strap, lever |
| Wood screw 3.5 x 16, 3; 4 x 30, 2 | key plate, tray |

Print in PETG as for the first lock. `key_lever`, `key_hub`, `lift_bar`: 100 % infill. `key_plate` and `key_lever` have small undersides
that may need supports. Do not order or print before the open questions below are answered.

## Firmware change needed
The servo needs three positions instead of two: move to locked or unlocked, wait, then go to park, then switch the signal off.

| Angle of the fork in the model | locked -28 | park 40 | unlocked 120 |
|---|---|---|---|

That uses 148 of the servo's nominal 180 degrees. A servo that cannot reach this will not work with the new fork, so check yours first.

## Prices
Seen in **search results on 25 December 2026**. The shop pages themselves could not be opened, so check price and stock.

| Item | Price | Source |
|---|---|---|
| 12 V 2 A mini UPS | 888 EGP | [Pricena, Amazon EG](https://eg.pricena.com/en/product/12v-2a-uninterruptible-power-supply-mini-ups-battery-backup-for-wifi-router-modem-security-camera-universal-interface-ups-uninterruptible-power-supply-price-in-Egypt-31070555) |
| Mini UPS, 4050 mAh, output voltage not stated | 1435 EGP | [Ubuy](https://www.ubuy.com.eg/en/productuk/TYS1GXVH4-mini-ups-4050mah) |
| Mini UPS 12 V 3 A, 10400 mAh | 3121 EGP | [Ubuy](https://www.ubuy.com.eg/en/productuk/R1X0G3XFK-uttasu-router-uninterruptible) |
| 10000 mAh power bank (pass-through not confirmed) | 950 to 1600 EGP | [Majentik](https://eg.pricena.com/en/product/majentik-power-bank-mj-21-10000-mah-price-in-Egypt-30854204), [Oraimo](https://eg.oraimo.com/en/collections/power-banks) |
| 18650 shield V3 | 100 EGP, out of stock | [Makers Electronics](https://makerselectronics.com/product/18650-battery-development-board-module-for-esp32-raspberry-arduino) |
| 4 x AA holder | 22 EGP | Makers Electronics |
| Cylinder for an ordinary door lock (not the rim type) | 80 to 372 EGP | [Kanbkam](https://www.kanbkam.com/eg/ar/calon-cylinder-heart-italian-copper-computer-door-5-keys-B09BC9T78G) |
| Rim cylinder, PETG | not found | ask a lock shop and a print shop |

Other sources: [WGP 103A mini UPS](https://wgpups.com/wgp-103-multioutput-mini-ups-product) (no gap, 5 V 1.5 A),
[output drop on the V3 shield](https://forum.arduino.cc/t/momentary-output-power-drop-on-18650-lithium-battery-shield-v3/1154936),
[its missing load sharing](https://forum.arduino.cc/t/load-sharing-mod-for-the-18650-battery-shield-v3/658135),
[TP4056 and load sharing](https://www.best-microcontroller-projects.com/tp4056-page2.html).

## Open questions
1. Key in the door or key in the frame?
1. How thick is the door, and may it get a 32 mm hole 50 mm from its edge?
2. Does the door already have a key lock? If that lock alone keeps the door shut, this lever may not be needed.
3. Is the gap between door and frame covered from outside?
4. What current does the real lock draw? A USB meter answers this in a minute.
5. Which mini UPS with a 5 V output can be bought locally, and what size is it?

## Files
| Path | What it is |
|---|---|
| `stl/`, `step/` | Printable parts and the assembly, for both sides |
| `cad/upgrade.py` | Parametric model, built on the hook lock's `lock.py` |
| `cad/checks.py`, `checks/` | The checks above and their results |
| `power/runtime.py` | Run time arithmetic |
| `scene/film.py` | Film script, built on the hook lock's scene |
| `media/` | Video and pictures |

To rebuild: `pip install cadquery manifold3d scipy numpy bpy pillow`, then run `cad/upgrade.py`, `cad/checks.py` and `scene/film.py`.
