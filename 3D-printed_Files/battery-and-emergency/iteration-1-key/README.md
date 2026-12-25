# Iteration 1: outside key

A normal key opens the hook lock from outside. No power, servo or ESP32 needed.

![The key lever lifting the hook](media/labelled.jpg)

**[Watch the video](media/key.mp4)**

> **Status:** designed and calculated. Not printed or tested.

## How it works
1. A door key cylinder goes through the door. Its flat tail bar turns the purple hub and lever.
2. Turning the key about 130 degrees brings the lever under the bar on the orange hook and lifts it. A magnet takes over at the top.
3. The door opens. Turn the key back to take it out.

To get out, lift the bar on the hook by hand. There is no peg to pull first.

## Why the fork looks different
It is still a fork with two fingers. It is wider, and the space around the shaft is filled in for strength, so it can look like a gear. It has **no teeth**.

| | First fork | This fork |
|---|---|---|
| Free play around the red peg | 12 degrees each way | 43 degrees each way |
| After a move the servo | stays against the end | goes back to the middle and **parks** |
| Lifting the hook by key or hand | pushes the servo | **does not touch the servo** |

A small geared servo resists being turned. With the first fork, the key would have to fight it. With this one the peg moves
inside the wide gap: the hook can travel from 0 to 80 degrees while the fork stands still.

The other changes follow from that:

| Part | Change |
|---|---|
| `servo_bracket` | two legs moved, because the wider fork swings through where they stood |
| `base`, `front_plate` | screw holes moved to match the legs |
| `hook` | the knob is replaced by a bar for the lever |

**The magnets are still there.** All six (6 x 3 mm) are in the same places, and still snap the hook at both ends:
0.74 N holds it locked, 1.15 N holds it raised.

## The one weak moment
The move takes about a second. If the power dies in that second, the fork can stop in the way, anywhere from -28 to 32 degrees.
The key then has to push the stiff servo, and **should not be forced**: it could break the servo's gears.
The battery of [iteration 2](../iteration-2-battery/README.md) fixes this, because the move can finish.

If the servo sticks for another reason in that position, the key is blocked in the same way.

## Firmware change needed
Not written yet. The servo needs three positions: move to locked or unlocked, wait, go to park, then switch the signal off.

| Angle of the fork in the model | locked -28 | park 40 | unlocked 120 |
|---|---|---|---|

That is 148 of the servo's nominal 180 degrees. Check that yours can reach it before printing.

## Checked figures
From [`cad/checks.py`](../cad/checks.py) on the real part shapes. All results: [`checks/results.json`](../checks/results.json).

| Check | Result |
|---|---|
| Servo moves the hook, fork anywhere it can be | no parts touch |
| Fork parked (error up to 2.5 degrees), hook from locked to raised | never touches the fork |
| Key turned through its whole range | no parts touch, except the pin on its bar |
| Same with the door off by 3 mm sideways, 4 mm up or down, 2 mm back or 5 mm forward | works in all 8 corners |
| Lock still closes with the ring off by 10, 10 and 8 mm | all 8 corners |
| Servo torque needed / usable | 0.055 / 0.088 N m (margin 1.6) |
| Key torque needed | 0.06 N m, very light |

Magnets, friction and servo strength are assumed as in the first lock. The key's own friction is not included.

## Security
- It is as strong as the cylinder and the door. Buy a real pin cylinder, not a small cabinet lock. Its fixing screws must be on the inside only.
- Only a light magnet holds the parked hook down. The gap between door and frame must be covered from outside by the door stop, or by a cover strip.
- Keep the spare key away from the door. The key only opens: without power, the hook cannot be locked from outside.

## Parts
Pick the folder by where the frame is when you look at the closed door from inside: `frame-right` or `frame-left`.

| Printed | |
|---|---|
| `base`, `front_plate`, `hook`, `fork`, `servo_bracket` | changed: use these, not the first version |
| `release_peg`, `ring` | same as the first version |
| `lift_bar`, `key_plate`, `key_hub`, `key_lever`, `key_cap` | new |

| Bought, besides the first lock's list | Note |
|---|---|
| Rim cylinder with a flat tail bar, back plate and long screws, for a 40 mm door | the key must come out in **one position only**. Measure the tail bar and set `tail_w`, `tail_t`. No local price found |
| M3 x 10 screw, 2; M3 x 12 screw, 1 | lift bar, lever |
| Wood screw 3.5 x 16, 3 | key plate |

PETG. `key_lever`, `key_hub`, `lift_bar`: 100 % infill. Mark the cylinder hole **after** the lock is fitted.

## The other key design
The branch `3d-lock-mechanism` has a key that goes through the **frame** and turns the hook's pivot. It needs no hole in the door,
but its key also turns the servo. For a stiff servo, this version suits better.

## Before printing
1. How thick is the door, and may it get a 32 mm hole 50 mm from its edge?
2. Does the door already have a key lock?
3. Is the gap between door and frame covered from outside?
4. Can the servo turn 150 degrees?
