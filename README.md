# NFC Smart Lock

An electronic lock for a drawer or door. An ESP32 reads an NFC card with a PN532 reader, checks it against a saved list and
moves a 3D-printed sliding lock with a servo. LEDs and a buzzer show the result.

![Breadboard wiring](Documentation/breadboard_wiring.png)

## Features
- Tap a saved card to unlock, tap again to lock. Unknown cards are refused with three beeps.
- Cards are stored as SHA-256 hashes and survive a power cut.
- The firmware tries to reconnect if the reader stops answering. If that fails, unplug USB for 10 seconds.
- Optional web page (port 8080), iOS Shortcuts and Apple Home support over Wi-Fi.

**Status:** card reading, servo, LEDs, buzzer, web page and Apple Home were tested on the breadboard. Reading real bank cards is
in the firmware but has not been tested on the hardware. The corrected and single-layer PCBs pass KiCad's checks but have not been built.

## Get started
1. Wire the parts: [wiring guide](Documentation/WIRING.md)
2. Load the firmware: [setup guide](code/NFC_Door_Lock/README.md)
3. Open the Serial Monitor at 115200, type `@a` and tap a card to save it.

## Contents
| Folder | What is inside |
|---|---|
| [`code/NFC_Door_Lock`](code/NFC_Door_Lock) | Current firmware |
| [`Documentation`](Documentation) | [Project report](Documentation/Project_Report.pdf), wiring guide, photos |
| [`3D-printed_Files`](3D-printed_Files) | Sliding lock and servo bracket |
| [`PCB`](PCB) | [Three board versions](PCB/README.md): original, corrected, and a simple single-layer board |
| [`simulation`](simulation) | Power, servo and LED simulations |
| [`DataSheets`](DataSheets) | ESP32 documents |

The other files in `code` are earlier versions kept for reference.

## Security
Simple NFC identifiers can be copied, and the web page uses plain HTTP. Use this project for learning and light home use, not to protect valuables.
