# NFC Smart Lock

An electronic lock for a drawer or door. An ESP32 reads an NFC card with a PN532 reader, checks it against a saved list and
turns a servo to lock or unlock. LEDs and a buzzer show the result.

![Breadboard wiring](Documentation/breadboard_wiring.png)

## Features
- Tap a saved card to unlock, tap again to lock. Unknown cards are refused with three beeps.
- Cards are stored as SHA-256 hashes and survive a power cut.
- The firmware tries to reconnect if the reader stops answering. If that fails, unplug USB for 10 seconds.

## Core project and extra work
**Core: built on the breadboard and tested.** This is the main project, and it works on its own.
- ESP32, PN532 reader and servo, with LEDs and a buzzer
- Breadboard wiring, firmware, testing and fault finding

**Extra: added beyond the core.**

| Extra work | State |
|---|---|
| Web page (port 8080), iOS Shortcuts and Apple Home | Web page and Apple Home tested on the hardware |
| Reading bank cards | In the firmware, tested in simulation only |
| [Circuit boards](PCB/README.md) and [simulation](simulation) | Designed and checked, not built |
| [3D-printed sliding lock](3D-printed_Files/README.md) | Designed |
| [Magnetic hook lock](3D-printed_Files/magnetic-hook-lock/README.md) with a key for power cuts | Designed and calculated, not printed |
| [Battery backup](3D-printed_Files/battery-backup/README.md) | Designed and calculated, not built |

![The hook lock on a door](3D-printed_Files/magnetic-hook-lock/media/on_the_door.jpg)

Watch it: [the hook lock on a door](3D-printed_Files/magnetic-hook-lock/media/magnetic_hook_lock.mp4) and
[five ways to open the door](3D-printed_Files/magnetic-hook-lock/media/ways_to_unlock.mp4).

## Get started
1. Wire the parts: [wiring guide](Documentation/WIRING.md)
2. Load the firmware: [setup guide](code/NFC_Door_Lock/README.md)
3. Open the Serial Monitor at 115200, type `@a` and tap a card to save it.

## Contents
| Folder | What is inside |
|---|---|
| [`code/NFC_Door_Lock`](code/NFC_Door_Lock) | Current firmware |
| [`Documentation`](Documentation) | [Project report](Documentation/Project_Report.pdf), wiring guide, photos |
| [`3D-printed_Files`](3D-printed_Files) | Sliding lock, magnetic hook lock with videos, battery backup |
| [`PCB`](PCB) | [Three board versions](PCB/README.md): original, corrected, and a simple single-layer board |
| [`simulation`](simulation) | Power, servo and LED simulations |
| [`DataSheets`](DataSheets) | ESP32 documents |

The other files in `code` are earlier versions kept for reference.

## Security
Simple NFC identifiers can be copied, and the web page uses plain HTTP. Use this project for learning and light home use, not to protect valuables.
