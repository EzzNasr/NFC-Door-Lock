# Emergency key and battery backup

Two separate upgrades for the [magnetic hook lock](../magnetic-hook-lock/README.md). Build either one, or both.

| | [Iteration 1: key](iteration-1-key/README.md) | [Iteration 2: battery](iteration-2-battery/README.md) |
|---|---|---|
| What it does | A key opens the lock from outside with no power at all | The lock keeps working in a power cut |
| Video | [26 s](iteration-1-key/media/key.mp4) | [19 s](iteration-2-battery/media/battery.mp4) |
| Lock parts | only the hook changes | **none change** |
| New printed parts | five small ones | a tray and a strap |
| Work on the door | one 32 mm hole | none |
| Works with a dead servo or ESP32 | yes | no |
| Electronics | none | charger, switch-over and booster boards |
| Firmware | none needed | none needed. Low-battery warning is a useful extra |

> **Status:** designed, and checked by calculation. Nothing here has been printed, bought, wired or tested.
> The breadboard build stays as it is. This is a light-duty project lock, not a security lock.

**Order:** the battery is easier and touches nothing on the lock. But only the key helps when the battery is empty or something breaks.

**Both together** is the best result, and they do not get in each other's way.

## Considered and rejected
- **Key through the door frame:** the frame cannot be drilled for it.
- **Mini UPS:** one Li-ion cell with its own charging circuit is used instead.
- **Wide, parked fork:** the lock's magnet link does the job better. Kept in [`wide-fork-fallback/`](wide-fork-fallback/README.md).

## Files
| Path | What it is |
|---|---|
| `iteration-1-key/`, `iteration-2-battery/` | Printable parts (`stl`), CAD (`step`), video and explanation |
| `wide-fork-fallback/` | The earlier way to keep the key from pushing the servo |
| `cad/upgrade.py`, `cad/checks.py` | Parametric model and collision checks, built on the hook lock's `lock.py` |
| `checks/` | Results of the checks |
| `power/runtime.py`, `power/switchover.py` | Battery run time, and what happens when the adapter is pulled |
| `scene/` | Film script and picture labels |

To rebuild: `pip install cadquery manifold3d scipy numpy bpy pillow`, then run `cad/upgrade.py`, `cad/checks.py` and `scene/film.py`.
