# Iteration 1: outside key

A normal key opens the hook lock from outside. No power, servo or ESP32 needed.

![The key lever lifting the hook](media/labelled.jpg)

**[Watch the video](media/key.mp4)** (26 s)

> **Status:** designed and calculated. Not printed or tested.

## How it works
1. A door key cylinder goes through the door. Its flat tail bar turns the purple hub and lever.
2. Turning the key about 130 degrees brings the lever under the bar on the orange hook and lifts it. A magnet takes over at the top.
3. The door opens. Turn the key back to take it out.

To get out, lift the bar on the hook by hand. There is no peg to pull first.

## Why the key does not fight the servo
A small geared servo resists being turned. In the [lock](../../magnetic-hook-lock/README.md) the servo is not fixed to the green fork:
three pairs of magnets join them. In normal use the fork follows the servo. When the key or a hand lifts the hook, the magnets slide apart and the
**servo stays still**. They line up again the next time the servo passes.

It works wherever the servo has stopped, also if the power dies in the middle of a move, and needs no firmware change.

| Magnet link, needed 0.055 N m to lift the hook with its bar | Grip | Against the need |
|---|---|---|
| Gap 0.8 mm as designed | 0.096 N m | 1.7 times |
| Gap 0.8 mm, magnets 10 % weak | 0.078 N m | 1.4 times |
| Gap 1.1 mm, magnets 10 % weak | 0.066 N m | 1.2 times |
| Gap 1.3 mm, magnets 10 % weak | 0.059 N m | 1.07 times, **too close** |

So the gap matters: glue the magnets flush and aim for 0.8 mm. The link slips at 0.118 N m at most, well below the servo's 0.177 N m stall torque.

The magnets that snap the hook at both ends are unchanged.

## Two habits
- **Keep the key turned until the door is open.** If the servo stopped about halfway, its magnets can pull the hook down again when the key is turned back.
- **After using the key, unlock and lock once with a card.** The lock cannot tell that the key was used, so it may think it is locked while the hook is up.

## Checked figures
From [`cad/checks.py`](../cad/checks.py) on the real part shapes. All results: [`checks/results.json`](../checks/results.json).

| Check | Result |
|---|---|
| Servo moves the hook, fork anywhere it can be | no parts touch |
| Key turned through its whole range, servo holding still | no parts touch, except the pin on its bar |
| Same with the door off by 3 mm sideways, 4 mm up or down, 2 mm back or 5 mm forward | works in all 8 corners. The hook goes at least 3 degrees higher than the door needs |
| Lever bending while the magnets slip | costs 0.8 of those 3 degrees |
| Lock still closes with the ring off by 10, 10 and 8 mm | all 8 corners |
| Servo torque needed / usable | 0.055 / 0.088 N m (margin 1.6) |
| Key torque with the servo holding still | up to 0.36 N m, an ordinary key turn |

Magnets, friction and servo strength are assumed as in the lock. The key's own friction is not included.

## Security
- It is as strong as the cylinder and the door. Buy a real pin cylinder, not a small cabinet lock. Its fixing screws must be on the inside only.
- Only light magnets hold the hook down. The gap between door and frame must be covered from outside by the door stop, or by a cover strip.
- Keep the spare key away from the door. The key only opens: without power, the hook cannot be locked from outside.

## Parts
Pick the folder by where the frame is when you look at the closed door from inside: `frame-right` or `frame-left`.

| Printed | |
|---|---|
| `hook` | changed: a bar takes the place of the knob. Use this one |
| `base`, `front_plate`, `fork`, `motor_disc`, `servo_bracket`, `release_peg`, `ring` | the lock's own parts, not changed |
| `lift_bar`, `key_plate`, `key_hub`, `key_lever`, `key_cap` | new |

| Bought, besides the lock's list | Note |
|---|---|
| Rim cylinder with a flat tail bar, back plate and long screws, for a 40 mm door | the key must come out in **one position only**. Measure the tail bar and set `tail_w`, `tail_t`. No local price found |
| M3 x 10 screw, 2; M3 x 12 screw, 1 | lift bar, lever |
| Wood screw 3.5 x 16, 3 | key plate |

PETG. `key_lever`, `key_hub`, `lift_bar`: 100 % infill. Mark the cylinder hole **after** the lock is fitted.

The lock's own `key_box`, `key_plate` and `key_arm` belong to its key through the frame. They are **not used**: the frame cannot be drilled for it.
The lock's long rod is then not needed either. It has to become a short pivot that ends inside the base, which is not designed yet.

**Mounting:** four wood screws into the frame, as in the lock's own design. Adhesive is the builder's choice: it has not been calculated, and the strength figures assume screws.

**Hole:** a hole through the door is fine, either a new one or the one of the old lock. The old lock is disabled and stays unused for now.
The design places the hole 110 mm from the hook's pivot and 76 mm above it. A hole elsewhere means a different lever length.

## Open questions
Do not print or drill before these are settled.
1. How thick is the door? The cylinder and its screws must match.
2. Is the gap between the closed door and the frame covered from outside?
