# PCB versions

| Folder | What it is | Status |
|---|---|---|
| [`1 Original`](<1 Original>) | The original two-layer design, unchanged | Kept for reference. It has known wiring faults, so do not order it |
| [`2 Corrected`](<2 Corrected>) | The same two-layer board with the faults fixed ([change list](<2 Corrected/CHANGES.md>)) | Passes KiCad's checks. Has 0.2 mm tracks, 0.5 mm holes and plated holes, so it needs a finer factory |
| [`3 Simplified (Egypt)`](<3 Simplified (Egypt)>) | Single-layer redesign with wide tracks, for local makers in Egypt or for hand soldering | **The one to manufacture.** Passes KiCad's checks |

None of the versions has been built and tested as a finished board yet. [`iterations`](iterations) holds the earlier drafts, unchanged.
## The corrected board
![3D views along each axis](../Documentation/report/img/pcb_views.png)
![What each part does](../Documentation/report/img/pcb_parts.png)
![Front copper traces](../Documentation/report/img/pcb_traces_front.png)
![Back copper traces, seen from behind](../Documentation/report/img/pcb_traces_back.png)

The ESP32 shape is simplified. The servo and reader connect by cable and are not shown.

The circuit is described in [`CIRCUIT.md`](../Documentation/CIRCUIT.md).

**Reader pins differ:** `3 Simplified (Egypt)` uses GPIO 14/13 (`BREADBOARD_WIRING 1` in `config.h`, the default); `2 Corrected` uses GPIO 21/22 (`BREADBOARD_WIRING 0`).
