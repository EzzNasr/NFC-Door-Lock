# Magnetic hook lock

A servo-driven hook that drops into a large ring on the door. It is made for doors that do not line up well.

![Lock in the locked position](media/locked.jpg)

**[Watch the video](media/magnetic_hook_lock.mp4)** (37 s) or the [short close-up](media/unlocking_mechanism.mp4) (8 s).

**[Five ways to open the door](media/ways_to_unlock.mp4)** (27 s): NFC card, Apple Pay, Visa card, Wi-Fi page, and by hand from inside.
Only the NFC card has been tested, on the breadboard. Bank cards and Wi-Fi are in the firmware but untested on the hardware.
Apple Pay has no code of its own: it would go through the bank card reading and may not work.

> **Status:** designed and checked by calculation. Not yet printed or tested on a door.
> This is a light-duty project lock, not a security lock.

## How it works
- The orange **hook** swings on a steel M4 rod in the base on the frame. The yellow **ring** is on the door.
- The servo turns a small **motor disc**. Three pairs of magnets make the green **fork** follow it. Nothing else joins the two.
- The fork has two fingers around the red peg. The gap between them is wide on purpose: the fork only has to push the hook most of
  the way. A magnet at each end pulls it home and holds it, so the servo can switch off.
- If the hook is moved by the key or gets stuck, the magnets slide apart and the servo is not forced. They line up again by themselves
  the next time the servo passes. [Short video](media/magnet_link.mp4) (8 s).
- When someone pushes the door, the ring's back plate presses on the hook. The hook presses on the front plate and base, which are
  screwed to the frame. The push is in line with the pivot, so it does not turn the hook or load the servo.
- The ring's front bar and funnel guide the hook in. The back plate does the holding.

![Cut open, the magnets in blue](media/magnets.jpg)

*Cut open: the blue magnets hold the hook at each end.*

![Locked with the door out of line](media/misaligned_locked.jpg)

*Still locked with the door 8 mm low, 8 mm towards the room and 7 mm sideways.*

*The older videos show the fork as one piece, before the magnet link was added. The movement is the same.*

### What is inside

![The lock taken apart in layers, with the name of each part](media/exploded_view.jpg)

[Video: every layer explained](media/exploded_view.mp4) (about a minute). The piece of door frame is cut open to show the rod.

### Why this version

| Option | Result |
|---|---|
| Fork with magnets that carries the hook on the servo | Simple, but the servo shaft carries the door's push, and the hook is only held by the servo's gears when the signal is off |
| **Hook on its own pivot, fork with free play, magnets at the end stops** | Chosen. The servo only moves the hook, and small errors in the servo angle do not matter |
| Plain turning bar across the door, no ring | Just as strong with one part less, but nothing guides it or stops it sliding sideways |
| Sliding bolt (the earlier model in this repository) | Flat and tidy, but the bolt and its slot must line up closely |

## Opening it without power
Both ways are fully mechanical. They need no power, no servo and no working code.

**From inside:** pull the red peg straight out, then lift the hook by its knob.

**From outside, with a key:** [video](media/key_from_outside.mp4) (10 s)

![Outside box and wall removed: key, cam, arm, rod and hook](media/key_mechanism.jpg)

- An ordinary cam lock sits in a small box on the outside of the frame. A steel rod joins it to the hook, in line with the hook's pivot.
- Turning the key 90 degrees pushes the arm on the rod, and the hook swings up. The magnet then holds it up.
- **Turn the key back before you take it out.** The hook cannot lock again until you do.
- In normal use the hook, rod and arm turn freely and the key stays still.
- The key does not force the servo: the magnet link slips instead, even if the servo is stuck or jammed.
- **After using the key, tap a card twice:** once to "unlock", so the magnets line up again, and once to lock. The firmware cannot tell that the
  key was used, so until then it may show "locked" while the hook is up. This also applies after a power cut.

The box is held by screws on the outside, so somebody with tools can remove it. Plug the screw holes or use one-way screws.
Keep a spare key outside the house, and try both ways before you rely on the lock.

## Measure first
The parts are sized for an ordinary door that opens **into** the room where the lock is mounted.

| Measure | Default |
|---|---|
| Flat, solid frame beside the door | 90 mm wide, 90 mm high |
| Gap between door and frame | 3 mm |
| Step between door face and frame face, door closed | 0 mm |
| Free depth in front of the frame (nearby wall, furniture) | 71 mm |
| Free door area beside the edge, clear of the handle | 75 mm wide, 60 mm high |
| Thickness of solid wood behind the frame face | 33 mm for the 60 mm screws |
| Frame thickness, room face to outside face | 100 mm (`wall`). Only the rod length depends on it: thickness + 44 mm |
| Free, flat area outside, opposite the pivot | 80 x 80 mm, 60 mm from the door edge to its centre |
| Servo body, tabs and screw holes | 22.7 x 12.2 mm, 32.3 mm, 28 mm apart |

If the step is more than about 5 mm, put a flat spacer under the base or the ring. Other sizes: change the values at the top of
[`cad/lock.py`](cad/lock.py) and run it again.

## Parts

Pick the folder by where the frame is **when you look at the closed door from inside the room**: `frame-right` or `frame-left`.

| Printed part | Qty |
|---|---|
| `base`, `front_plate`, `hook`, `fork`, `motor_disc`, `release_peg`, `servo_bracket`, `ring`, `key_box`, `key_plate`, `key_arm` | 1 each |

| Bought part | Qty |
|---|---|
| SG90-type servo with its two-arm horn and small screws | 1 |
| Disc magnet 6 x 3 mm, N35 | 12 |
| M4 threaded rod, stainless, cut to frame thickness + 44 mm (the pivot, and the link to the key) | 1 |
| M4 plain nut | 4 |
| Cam lock, 90 degree turn, 19 mm barrel with 16 mm flats, 20 mm from head to cam. Straight cam 12 to 16 mm wide, 24 to 34 mm from centre to end | 1 |
| Wood screw 4 x 60 mm, for the outside box | 4 |
| Countersunk wood screw 3.5 x 16 mm, for the key plate | 3 |
| M3 x 35 screw | 3 |
| Wood screw 4 x 60 mm, for the frame | 4 |
| Countersunk wood screw 3.5 x 16 mm, for the ring | 3 |
| Glue for the magnets, thread lock for the nut | |

## Print settings
- PETG, 0.2 mm layers, 0.4 mm nozzle. No supports. The STL files already lie the right way up.
- `hook`, `front_plate`, `fork`, `motor_disc`, `ring`: 100 % infill. The strength figures assume solid parts.
- `key_arm`: 100 % infill.
- `base`, `servo_bracket`, `release_peg`, `key_box`, `key_plate`: 4 walls, 40 % infill.
- Print `release_peg` first and try a magnet in its end. If it is tight or loose, change `mag_fit`.

## Assembly
1. **Magnets.** Put one in the base's lower pocket and one in its upper pocket, pushed to the bottom. Hold the hook in place and mark the
   sides that attract. Glue the hook's two magnets so they are **pulled towards** the base magnets. Do the same for the
   magnet in the peg hole and the one in the peg. Let the glue dry.
2. **Pivot.** Put two nuts on the rod and tighten them hard against each other, so the end of the rod stands 5.4 mm out of the
   outer nut. Add thread lock. Slide the long end through the hook from the room side, so both nuts sit in its hex pocket, then
   through the base. Add the front plate. The hook must swing freely under its own weight, and the rod must turn with it.
3. **Magnet link.** Glue three magnets into `motor_disc` and three into `fork`, flush with the surface, so that every pair pulls together. Put
   a little silicone grease on the raised ring in the middle. Put the fork on the disc: it must snap into one position and turn freely when forced.
4. **Servo.** Set the angles below in `config.h` and power up, so the servo turns to its locked angle. Push the servo into the bracket
   from the front and screw it down. Lay the horn in the slot in `motor_disc`. Hold it so the fork's fingers point straight away from the
   servo body, press it on as close to that as the teeth allow, and fit the horn's screws. The middle screw goes in through the hole in the disc.
5. Fix the bracket to the front plate with the three M3 screws. They go through into the base.
6. **Frame.** Drill a 10 mm hole straight through the frame, 60 mm from the door's edge. Drill from both sides if you can. Pass the
   rod through it and screw the lock to the frame with the edge of the base level with the frame's edge, 3 mm from the door.
7. **Ring.** Close the door, lower the hook and hold the ring so the hook hangs in the middle of it, about 11 mm above its top edge.
   Screw it to the door.
8. Push in the red peg, then lock and unlock a few times and fine-tune the angles as below.

9. **Outside.** Slide `key_plate` over the rod and screw it down where the rod turns freely. Add a nut, `key_arm` and the last nut. With
   the hook locked, point the arm straight at the door and tighten the two nuts against each other through the arm, with thread lock.
10. Fit the cam lock in `key_box`. With the key out, its cam must point 45 degrees below the line to the door. Fit the box over the
   plate, screw it down, and try the key with the servo unplugged.

## Servo angles
In [`config.h`](../../code/NFC_Door_Lock/config.h):

| Folder | `SERVO_LOCKED_DEG` | `SERVO_UNLOCKED_DEG` |
|---|---|---|
| `frame-right` | 0 | 90 (the existing values) |
| `frame-left` | 90 | 0 |

Fine-tune by changing **both** numbers by the same amount. If a number would go below 0, move the fork by one tooth instead.
- the hook stops before the magnet takes it when it goes up: move 2 degrees further in the unlock direction
- the servo buzzes against the end: move 2 degrees back

If the servo turns the wrong way, swap the two numbers.

## Checked figures
Calculated from the real part shapes by [`cad/checks.py`](cad/checks.py). Full results: [`checks/results.json`](checks/results.json).

| Check | Target | Result |
|---|---|---|
| Parts touching, full travel in 2 degree steps | none | none |
| Door off sideways, on its own | 10 mm | 13 mm towards the frame, 14 mm away |
| Door off vertically, on its own | 10 mm | 11 mm up, 13 mm down |
| Door off in the gap, on its own | 8 mm | 9.2 mm into the room, 9.9 mm back |
| All three at once (10, 10 and 8 mm) | | locks in all 8 corner cases |
| 7, 7 and 6 mm with the ring tilted | | locks in all 40 cases tried |
| Servo torque needed | under 0.088 N m | 0.050 N m to unlock, 0.041 N m to lock |
| Magnet force, locked / raised | | 0.7 N / 1.1 N |
| Raised hook: magnet against its weight | over 3 | 11.4 times |
| Servo position error allowed | | 3.1 degrees each way |
| Magnet link: grip against the most the hook needs | over 1.5 | 1.9 times (0.096 N m) |
| Magnet link: slips before the servo stalls | under 0.177 N m | 0.118 N m at most |
| Magnet link: lines up again after the key or a jam | | to about 1 degree |
| Hook at a 200 N push on the door | over 1.5 | factor 2.0 |
| Front plate at 200 N | over 1.5 | factor 3.7 |
| M4 rod, 200 N sideways | over 1.5 | factor 5.3 |
| Key: hook angle reached | over 74.5 degrees | 79 to 80 degrees |
| Key: arm touching the cam or box in normal use | none | none |
| Key: torque with the servo holding still | under 0.74 N m (rod) | 0.17 N m |

**Limits to know about**
- **There is some play.** The door can move about 9 mm before the hook stops it (17 mm if the door sits 8 mm back). That is the price of
  the wide tolerance. Once the lock is fitted, a thicker `ring_back` or a pad on the ring's back plate takes up the play. Each
  millimetre added also takes a millimetre off the "into the room" tolerance.
- **It hardly pulls the door closed.** The sloped edges give about 0.4 N. Close the door first.
- **The magnets hold lightly.** They keep the hook in place with the servo off, but a finger can lift it.

**Assumptions:** servo stall torque 1.8 kgf cm at 4.8 V, half of it usable. N35 magnets, 1.18 T. Friction 0.35. Solid PETG with
45 MPa yield, loaded along the layers. A2-50 stainless rod. The 200 N push acts at the middle of the ring, slowly. Screws in the
wood, impacts, wear, heat and creep are not covered.

## Files

| Path | What it is |
|---|---|
| `stl/`, `step/` | Printable parts and the assembly, for both sides |
| `cad/lock.py` | Parametric model (CadQuery) |
| `cad/checks.py` | The checks above |
| `scene/` | Blender scene and film script, driven by the checked angles |
| `media/` | Video and pictures |

To rebuild: `pip install cadquery manifold3d scipy numpy bpy pillow`, then run `cad/lock.py`, `cad/checks.py`, `scene/scene.py`, `scene/people.py`, `scene/key.py`, `scene/link.py` and `scene/explode.py`.
