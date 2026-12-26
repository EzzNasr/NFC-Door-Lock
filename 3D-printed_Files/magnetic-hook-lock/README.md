# Magnetic hook lock

A servo-driven steel hook on the door that drops into a large ring on the frame. It is made for doors that do not line up well.

![The lock taken apart in layers, with the name of each part](media/exploded_view.jpg)

The piece of door is cut open to show the rod.

> **Status:** extra work, beyond the core breadboard project. Designed and checked by calculation. Not yet printed or tested on a door.
> This is a light-duty project lock, not a security lock.

## Videos
| Video | Length | Shows |
|---|---|---|
| [On a door](media/magnetic_hook_lock.mp4) | 36 s | Locking, unlocking, a door out of line, and lifting the hook by hand |
| [Five ways to open the door](media/ways_to_unlock.mp4) | 29 s | A person using a card, a web page, Apple Home, the key, and a hand from inside |
| [Every layer explained](media/exploded_view.mp4) | 64 s | The lock comes apart, part by part |
| [The key](media/key_from_outside.mp4) | 10 s | How the key outside turns the hook |
| [The magnet link](media/magnet_link.mp4) | 8 s | How magnets join the motor to the hook, and let go |
| [Close-up](media/unlocking_mechanism.mp4) | 8 s | Unlock and lock |

The card, web page and Apple Home are tested on the breadboard. The key, the hook and all printed parts are not built yet.

## How it works
- The **hook** is an ordinary steel angle bracket from a hardware store. A printed holder joins it to a steel M4 rod.
- The lock sits on the inside of the **door**. The yellow **ring** is on the frame. Nothing goes through the frame.
- The servo turns a small **motor disc**. Three pairs of magnets make the green **fork** follow it. Nothing else joins the two.
- The fork has two fingers around the red peg. The gap between them is wide on purpose: the fork only has to push the hook most of
  the way. A magnet at each end pulls it home and holds it, so the servo can switch off.
- If the hook is moved by the key or gets stuck, the magnets slide apart and the servo is not forced. They line up again by themselves
  the next time the servo passes. [Short video](media/magnet_link.mp4) (8 s).
- When someone pushes the door, the ring's front bar holds the steel hook back. The hook presses on the base and front plate, which are
  screwed to the door. The push is in line with the pivot, so it does not turn the hook or load the servo.

### Why this version

| Option | Result |
|---|---|
| Fork with magnets that carries the hook on the servo | Simple, but the servo shaft carries the door's push, and the hook is only held by the servo's gears when the signal is off |
| **Hook on its own pivot, fork with free play, magnets at the end stops** | Chosen. The servo only moves the hook, and small errors in the servo angle do not matter |
| Plain turning bar across the door, no ring | Just as strong with one part less, but nothing guides it or stops it sliding sideways |
| Sliding bolt (the earlier model in this repository) | Flat and tidy, but the bolt and its slot must line up closely |

## Opening it without power
Both ways are fully mechanical. They need no power, no servo and no working code.

**From inside:** lift the steel hook by hand. The magnet link lets go of the servo. If anything is stuck, pull the red peg out first.

**From outside, with a key:**

- An ordinary cam lock sits in a small box on the outside of the door. A short steel rod through the door joins it to the hook, in line with the hook's pivot.
- Turning the key 90 degrees pushes the arm on the rod, and the hook swings up. The magnet then holds it up.
- **Turn the key back before you take it out.** The hook cannot lock again until you do.
- In normal use the hook, rod and arm turn freely and the key stays still.
- The key does not force the servo: the magnet link slips instead, even if the servo is stuck or jammed.
- **After using the key, tap a card twice:** once to "unlock", so the magnets line up again, and once to lock. The firmware cannot tell that the
  key was used, so until then it may show "locked" while the hook is up. This also applies after a power cut.

The box is held by screws on the outside, so somebody with tools can remove it. Plug the screw holes or use one-way screws.
Keep a spare key outside the house, and try both ways before you rely on the lock.

The hook can be pushed up with something thin. The gap between door and frame must be covered from outside, by the door stop or a strip.

## Measure first
The parts are sized for an ordinary door that opens **into** the room where the lock is mounted.

| Measure | Default |
|---|---|
| Free door area beside the edge, clear of the handle | 90 mm wide, 130 mm high |
| Flat, solid frame beside the door, for the ring | 65 mm wide, 50 mm high |
| Gap between door and frame | 3 mm |
| Step between door face and frame face, door closed | 0 mm |
| Free depth in front of the door, also when it is open (wall, furniture) | 80 mm |
| Door thickness | 40 mm (`wall`), solid wood. The rod is this + 44 mm long |
| Free, flat area on the outside of the door | 80 x 80 mm, its centre 60 mm from the door's edge |
| Steel angle bracket | sides 75 and 50 mm (outside), 20 mm wide, 3 mm thick |
| Servo body, tabs and screw holes | 22.7 x 12.2 mm, 32.3 mm, 28 mm apart |

If the step is more than about 5 mm, put a flat spacer under the base or the ring. A hollow door does not hold the screws: it needs bolts right through. Other sizes: change the values at the top of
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
| Steel angle bracket 75 x 50 mm, 20 mm wide, 3 mm thick (the hook). With two 75 mm sides, saw one down to 50 mm | 1 |
| M4 x 20 countersunk screw with nut, for the bracket | 1 |
| M4 threaded rod, stainless, cut to door thickness + 44 mm (the pivot, and the link to the key) | 1 |
| M4 plain nut | 4 |
| Cam lock, 90 degree turn, 19 mm barrel with 16 mm flats, 20 mm from head to cam. Straight cam 12 to 16 mm wide, 24 to 34 mm from centre to end | 1 |
| Wood screw 4 x 30 mm, for the outside box (for a 40 mm door) | 4 |
| Countersunk wood screw 3.5 x 16 mm, for the key plate | 3 |
| M3 x 35 screw | 3 |
| Wood screw 4 x 60 mm, for the lock on the door (goes 24 mm into the wood) | 4 |
| Countersunk wood screw 3.5 x 30 mm, for the ring | 3 |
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
2. **Steel hook.** Round off the sharp edges. Push the long side of the bracket into the slot of `hook`, up to the end, with the short side pointing
   down. The holder has one hole, 36.5 mm from the end of the bracket. If no hole of yours is there, drill a 4.3 mm one. Fit the M4 screw and nut.
3. **Pivot.** Put two nuts on the rod and tighten them hard against each other, so the end of the rod stands 5.4 mm out of the
   outer nut. Add thread lock. Slide the long end through the hook from the room side, so both nuts sit in its hex pocket, then
   through the base. Add the front plate. The hook must swing freely under its own weight, and the rod must turn with it.
4. **Magnet link.** Glue three magnets into `motor_disc` and three into `fork`, flush with the surface, so that every pair pulls together. Put
   a little silicone grease on the raised ring in the middle. Put the fork on the disc: it must snap into one position and turn freely when forced.
5. **Servo.** Set the angles below in `config.h` and power up, so the servo turns to its locked angle. Push the servo into the bracket
   from the front and screw it down. Lay the horn in the slot in `motor_disc`. Hold it so the fork's fingers point straight away from the
   servo body, press it on as close to that as the teeth allow, and fit the horn's screws. The middle screw goes in through the hole in the disc.
6. Fix the servo bracket to the front plate with the three M3 screws. They go through into the base.
7. **Door.** Drill a 10 mm hole straight through the door, 60 mm from its edge. Drill from both sides if you can. Pass the rod through it
   and screw the lock to the door with the edge of the base 3 mm in from the door's edge. Leave the cable enough slack to follow the door, and
   fix it on both sides of the hinge.
8. **Ring.** Close the door, lower the hook and hold the ring so the hook hangs in the middle of it, with the underside of its arm about 11 mm
   above the ring's top edge. Screw it to the frame. This ring takes the whole push, so all three screws must sit in solid wood.
9. Push in the red peg, then lock and unlock a few times and fine-tune the angles as below.

10. **Outside.** Slide `key_plate` over the rod and screw it down where the rod turns freely. Add a nut, `key_arm` and the last nut. With
   the hook locked, point the arm straight at the frame and tighten the two nuts against each other through the arm, with thread lock.
11. Fit the cam lock in `key_box`. With the key out, its cam must point 45 degrees below the line to the frame. Fit the box over the
   plate, screw it down, and try the key with the servo unplugged.

## Servo angles
In [`config.h`](../../code/NFC_Door_Lock/config.h):

| Folder | `SERVO_LOCKED_DEG` | `SERVO_UNLOCKED_DEG` |
|---|---|---|
| `frame-right` | 90 | 0 |
| `frame-left` | 0 | 90 (the existing values) |

Fine-tune by changing **both** numbers by the same amount. If a number would go below 0, move the fork by one tooth instead.
- the hook stops before the magnet takes it when it goes up: move 2 degrees further in the unlock direction
- the servo buzzes against the end: move 2 degrees back

If the servo turns the wrong way, swap the two numbers.

## Checked figures
Calculated from the real part shapes by [`cad/checks.py`](cad/checks.py). Full results: [`checks/results.json`](checks/results.json).

| Check | Target | Result |
|---|---|---|
| Parts touching, full travel in 2 degree steps | none | none |
| Door off sideways, on its own | 10 mm | 11 mm each way |
| Door off up or down, on its own | 10 mm | 11 mm or more |
| Door off in the gap, on its own | 8 mm | 9.2 mm each way |
| All three at once (10, 10 and 8 mm) | | locks in all 8 corner cases |
| 7, 7 and 6 mm with the ring tilted | | locks in all 40 cases tried |
| Servo torque needed | under 0.088 N m | 0.056 N m each way |
| Raised hook: magnet against its weight | over 3 | 7.2 times |
| Servo position error allowed | | 2.2 degrees each way |
| Magnet link: grip against the most the hook needs | over 1.5 | 1.7 times (0.096 N m) |
| Magnet link: slips before the servo stalls | under 0.177 N m | 0.118 N m at most |
| Magnet link: lines up again after the key or a jam | | to about 1 degree |
| Steel hook at a 200 N push on the door, bending and twist | over 1.5 | factor 2.0 |
| Ring's front bar at 200 N | over 1.5 | factor 3.5 |
| Front plate at 200 N | over 1.5 | factor 7.4 |
| Ring's three screws together at 200 N | | must hold about 540 N |
| Key: hook angle reached | over 76.4 degrees | 79 to 80 degrees |
| Key: arm touching the cam or box in normal use | none | none |
| Key: torque with the servo holding still | under 0.74 N m (rod) | 0.17 N m |

**Limits to know about**
- **There is some play.** The door can move about 9 mm before the ring stops it (17 mm if the door sits 8 mm out of line). That is the price of
  the wide tolerance. Once the lock is fitted, a pad inside the ring's front bar takes up the play.
- **It does not pull the door closed.** Close the door first.
- **Weight and a light magnet keep the hook down.** A finger can lift it.
- **The steel hook also pulls on the magnets near it.** That is not in the figures. If the hook is slow to drop, use a smaller magnet at the top.

**Assumptions:** servo stall torque 1.8 kgf cm at 4.8 V, half of it usable. N35 magnets, 1.18 T. Friction 0.35. Solid PETG with
45 MPa yield, loaded along the layers. A2-50 stainless rod. Mild steel with 235 MPa yield. The 200 N push acts at the middle of the ring, slowly. Screws in the
wood, impacts, wear, heat and creep are not covered.

## Files

| Path | What it is |
|---|---|
| `stl/`, `step/` | Printable parts and the assembly, for both sides |
| `cad/lock.py` | Parametric model (CadQuery) |
| `cad/checks.py` | The checks above |
| `scene/` | Blender scenes and film scripts |
| `media/` | Video and pictures |

To rebuild: `pip install cadquery manifold3d scipy numpy bpy pillow`, then run `cad/lock.py`, `cad/checks.py` and the scripts in `scene/`.
