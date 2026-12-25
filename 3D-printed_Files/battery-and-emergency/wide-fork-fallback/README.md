# Fallback: the wide, parked fork

An earlier way to keep the key from pushing the servo. **Not the choice now**, but kept in case the magnet link does not grip well enough in practice.

The fork is wide, and after each move the servo parks it in the middle, so the hook can move from locked to raised without touching it.

| | Magnet link (chosen) | Wide fork (this folder) |
|---|---|---|
| Key or hand lifts the hook | the magnets slip | the fork is not touched |
| Power dies during a move | **still opens** | **can block the key**, with the fork between -28 and 32 degrees |
| Hook jammed | slips, the servo is safe | the servo strains |
| Lifts the hook | grip 1.7 times the need, if the gap is right | pushes directly, cannot slip |
| Firmware | no change | needs a third servo position |
| Servo travel | 90 degrees | 148 degrees |
| Lock parts that differ | hook | base, front plate, hook, fork, servo bracket |

`stl/` has the five parts. They fit the first version of the lock, without `motor_disc`, together with that version's `release_peg` and `ring`.
Designed and calculated, not printed or tested. The model that made them is in this repository's history, in the commit "Split the parts into a key iteration and a battery iteration".
