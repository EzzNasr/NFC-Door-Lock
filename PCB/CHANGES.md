# KiCad changes, revision 2 (25 Dec 2026)

Checked with KiCad 9.0.8. Reports are in [`reports/`](reports).

| Check | Before | After |
|---|---|---|
| ERC (schematic) | 2 errors, 2 warnings | **0 errors, 0 warnings** |
| DRC (board) | 31 warnings, 1 unconnected, 9 mismatches with the schematic | **0, 0, 0** |

The project file already told KiCad to skip a few minor checks (such as missing courtyards). That was not changed.
**Revision 2 has not been built.** ERC and DRC check the drawing, not the real parts.

![Board revision 2, top and bottom copper](reports/board_rev2.png)

## Faults checked

| Fault | Was it true? | Fix |
|---|---|---|
| C1 on the servo signal | Yes, in schematic and board | Moved to +5V and GND, on the servo's supply |
| Switch does nothing | **No.** Both sides had the same net *name*, but the copper was separate, so it switched. The schematic wired the switch differently from the board | Now the same in both: supply → switch → D5 → everything |
| J1 | New find: on the board, J1 was after the switch, so power there could not be switched off | J1 is now before the switch |
| PWR_FLAGs not connected | New find, the 2 ERC errors | Placed on the nets |
| D4 is a 1N4148 | Yes, and the symbol was a tiny SMD type on a through-hole footprint | 1N5819 |
| 500 ohm resistors | Yes | 470 ohm |
| USB and adapter tied together | Yes | D5 (1N5819) in series with the supply |
| Reader connector | New find: board had 0.4 mm holes, too small for a pin header, and it was named J, not J4 | Standard 2.54 mm header, J4 |
| C1 ground | New find: its ground went around the whole board edge | Short, wide ground beside the servo |
| ESP32 ground | New find: one 0.2 mm track | All 3 GND pins used, 0.8-1.5 mm tracks |
| DevKit size | New find: footprint is 25.4 mm between rows; the breadboard photo shows 22.86 mm | A second row of holes, so either fits |
| I2C pull-ups | None on the board | None added; the tested reader works without |

## Check before ordering
1. **Measure the DevKit** between the pin rows, centre to centre: 22.86 or 25.4 mm.
2. The white LED (D1) is on the **back** of the board, as in the original. If that was a mistake, solder it on the front, same + and -.
3. `DoorLock PCB-B_Cu.zip` in this folder is still **revision 1**. Do not order from it.

The `DoorLock PCB*.jpg` pictures are KiCad 3D renders of revision 2. The ESP32, the servo and the reader are not shown:
KiCad has no 3D model for the DevKit, and the other two connect by cable. LEDs all appear red because KiCad's model is red.

The original is in git: `git show 1785956:"PCB/DoorLock PCB.kicad_sch"`. `PCB/iterations` was not touched.
