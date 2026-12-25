# Simplified (Egypt)

The door lock circuit redrawn as a **single-layer board** that a local maker, or a person with a soldering iron, can make.
It follows [`CIRCUIT.md`](../../Documentation/CIRCUIT.md), with the reader on GPIO 14 (SDA) and 13 (SCL).
**It has not been built yet.** The wiring is checked by script and by KiCad, not on hardware.

## Files
| Purpose | File |
|---|---|
| **Order the board** | [`Simplified (Egypt) - SEND TO PCB MAKER.zip`](<single_layer/Simplified (Egypt) - SEND TO PCB MAKER.zip>): Gerber and drill files with order notes |
| See or edit the circuit | [`DoorLock_Simplified_Egypt.kicad_pro`](single_layer/DoorLock_Simplified_Egypt.kicad_pro) in KiCad 9, or [`schematic.pdf`](single_layer/schematic.pdf) |
| Buy the parts | [`parts_list.csv`](single_layer/parts_list.csv) |
| Solder by hand on perfboard | [`perfboard_print.pdf`](perfboard/perfboard_print.pdf). Not for a manufacturer |

## Which way to build it
- **Single-layer PCB:** for a maker. The local maker with published limits asks for at least 0.6 mm tracks and holes; the thinnest track here is 1.0 mm.
- **Perfboard:** the same circuit and part positions, with no waiting, etching or drilling. Mistakes are fixed by moving one wire.

## Power input: USB-C breakout board
Solder two short wires: **V (VBUS) to TYPE C +** and **G (GND) to TYPE C -**.
Wires are used because breakout boards differ in pin order. The rocker switch goes to the two SWITCH pads. J1 is a spare input.

- Choose a breakout with two 5.1k resistors (often marked 512, on CC1 and CC2). Without them, a USB-C to USB-C charger gives no power;
  a USB-A charger with an A-to-C cable still works.
- Use a short, thick cable. In [simulation](../../simulation/README.md), an ordinary cable with Wi-Fi on can drop the supply enough to restart the ESP32.

## Firmware
Nothing to change: `BREADBOARD_WIRING 1` in `config.h` is the setting for this board, and the ready-made binary already uses it.
(`0` means GPIO 21/22, which is wrong here.) GPIO 12 is unused.

## Measure first
Measure between the centres of the two ESP32 pin rows. The board works with both sizes because **only one row carries signals**:

| Row spacing | Put the second (support) header in |
|---|---|
| 22.86 mm | row 28 |
| 25.40 mm | row 29 |

Any other size: stop, it does not fit. Also check that pin 1 is 3V3, pin 14 GND, pin 19 5V.

## Perfboard
![Component side](perfboard/component_side.png)
![Solder side, mirrored](perfboard/solder_side_mirrored.png)

Print both: [`perfboard_print.pdf`](perfboard/perfboard_print.pdf). Every wire and leg: [`wire_list.md`](perfboard/wire_list.md).

### Parts
| Qty | Part | Note |
|---|---|---|
| 1 | **Dotted** perfboard, 2.54 mm, **at least 24 x 30 holes** | 9x15 cm or larger is the safe choice; count the holes on a 7x9. Do not buy "line" board: its strips would short this layout |
| 2 | Female header, 19 pins | cut from two 1x40 strips |
| 1 | Male header, 2.54 mm | cut 3 (servo) + 4 (reader) |
| 1 | C1: 1000 uF, 10 V or more (470 uF allowed) | room for up to 16 mm diameter. For 5 mm legs use holes 18,5 and 18,7 and join 18,7 to 18,8 |
| 2 | D4, D5: 1N5819, **through-hole (DO-41)** | not the tiny SMD version |
| 4 | R2-R5: 470 ohm, 1/4 W | |
| 4 | LEDs: white, yellow, green, red | |
| 1 | Buzzer, the one already tested | legs in holes 11 and 14 are 7.6 mm apart; bend them if yours differ |
| 1 | USB-C female breakout board, power | main input, see above |
| 1 | Rocker switch, 1 A or more | two wires, holes 4,2 and 6,2 |
| 1 | J1: 2-pin screw terminal, 5.08 mm | optional spare input |
| | Tinned wire 0.5-0.6 mm, plus thicker (or doubled) wire for GND and +5V; 10 cm insulated wire; solder | |
| 1 | 5 V 2 A USB adapter and a short, thick cable | |

Use the USB-C board **or** J1, never both.

### Build
1. Mark holes 1,1 and 24,30 and number the edges on **both** sides. Placing the board so that column 24 is at an edge keeps the ESP32 antenna at the edge.
2. Solder the low parts: resistors, D4, D5. **Diode stripes go to row 8 (+5V).**
3. Fit W1 (insulated) flat on top: 7,15 → 21,15 → 21,18. Solder only the ends.
4. Fit the headers with the ESP32 plugged in to hold them straight, tack the end pins, unplug the ESP32, then solder the rest.
5. Fit the switch wires, USB-C board wires (+ in 8,2 and - in 14,2), J1 if wanted, LEDs (long leg in row 14 for D1-D3, row 6 for D6), buzzer (+ in 11,12).
6. Run the bare wires on the solder side, S1 to S26. Thick wire for GND and +5V.
7. Fit C1 last: **minus stripe at 18,5 (GND), plus at 18,8 (+5V)**. Backwards, it can burst.

### Test, in this order
**A. No power. ESP32, servo and reader unplugged. Multimeter on beep.**
1. `+5V` (20,8) to `GND` (23,5): no steady beep. A short beep while C1 charges is normal.
2. Beep from ESP32 header pin 14 (8,19) to: TYPE C - (14,2), servo minus (21,11), reader G (6,14), every LED short leg, buzzer minus.
3. Beep from ESP32 header pin 19 (3,19) to: servo plus (20,11), C1 plus, both diode stripes.
4. Beep from ESP32 pin 1 (21,19) to reader V (7,14). No beep from 3V3 to +5V or to GND.
5. Check each neighbour pair on the ESP32, servo and reader headers: no beep.
6. Look again at C1, D4 and D5 polarity.

**B. Power, still without ESP32, servo and reader.**
1. Switch off. Plug in USB-C. Between 8,2 (+) and 14,2 (-) expect 4.9 to 5.2 V. No voltage: check the breakout wires and its 5.1k resistors.
2. Switch on. Red LED lights. Between 3,19 and 8,19 expect about 4.5 to 4.9 V, with 3,19 positive.
3. Reader V (7,14) must read 0 V. Anything warm, smoking or below 4.4 V: switch off.

**C. One part at a time. Remove power before every change.**
1. ESP32 alone, on external 5 V: its own LED lights, 3V3 pin reads about 3.3 V.
2. Unplug the USB-C supply, plug the computer into the ESP32's own USB: Serial Monitor at 115200 shows the start-up text.
3. Reader: match labels G, V, SDA, SCL one by one (switches 1 ON, 2 OFF). Expect `PN532 ready`.
4. Servo: brown to minus, red to plus, orange to S. Type `@s`. If the ESP32 restarts, check C1 and the supply.
5. Tap a card: LEDs, buzzer and servo together. Then repeat on the USB-C supply with the computer unplugged.
6. Do 20 unlock/lock cycles before relying on it.

**Never connect the USB-C supply and the ESP32's own USB together.** D5 protects the adapter from USB, but not the computer from the adapter.
The switch cuts the USB-C supply, not the ESP32's own USB.

Keep the reader off this board, on a cable under 20 cm, with no metal, wires or board behind its antenna.
Use plastic, not metal, spacers near the ESP32 antenna.

## Single-layer PCB
![Parts side](single_layer/board_top.png)
![Copper side](single_layer/board_bottom.png)

The faint shapes on the parts side are copper seen through the board. Copper and parts together: [`layout.png`](single_layer/layout.png).

62.3 x 75.3 mm, copper on the bottom only, **one wire link (W1)**.

| Check | Result |
|---|---|
| KiCad 9.0.8 DRC | **0 violations, 0 unconnected, 0 differences from the schematic** ([report](single_layer/drc_report.txt)). One check is off: "footprint differs from library" fires on identical copies of bottom-only pads |
| Schematic check (ERC) | 0 errors, 0 warnings ([report](single_layer/erc_report.txt)) |
| Netlist from the schematic | all 16 nets match `CIRCUIT.md` |
| Netlist rebuilt from copper shapes | all 16 nets match `CIRCUIT.md` |
| Thinnest track / smallest gap | 1.0 mm / 0.64 mm |
| GND and +5V main tracks | 3.5 mm (narrower only where they enter pins) |
| Smallest hole / pad ring | 0.9 mm / 0.40 mm |

- **For a maker:** send the zip listed under Files; order notes are inside. Say "single-sided, copper on bottom". The drill file says "PTH", but plating is not needed.
- **For home etching:** print [`copper_1to1_toner.pdf`](single_layer/copper_1to1_toner.pdf) at 100%, **not mirrored**; "SOLDER SIDE" looks backwards on paper and must read normally on the copper.
  Before etching, check that ESP32 pins 1 to 19 measure 45.72 mm on paper.
- The top-copper layer in the KiCad file only represents the W1 wire. Do not make it.
- Four 3.2 mm mounting holes. The two under the ESP32 are for plastic screws.
- Fit only one support header row, as above. C1 needs 7.5 mm leg spacing, or bend the legs.

## Research: Egyptian suppliers
Looked up on **25 Dec 2026**. These figures are **from search results for the linked pages**; the pages themselves were not opened.
The listings carry no reliable date, and stock changes. **Confirm by phone before travelling.**

| Item | Shop | Shown |
|---|---|---|
| Dotted FR4 perfboard 9x15 cm, single-sided | [Micro Ohm](https://microohm-eg.com/pcb-dot-fr4-915-cm2/) | 38 EGP, in stock |
| Dotted FR4 perfboard 10x15 cm | [MechatronX](https://mecha-tronx.com/category/pcb-boards) | 30 EGP, in stock |
| Perfboard 12x18 cm | [RAM Electronics](https://www.ram-e-shop.com/shop/category/perforated-proto-board-119) | 30 EGP; its [9x15 FR4](https://www.ram-e-shop.com/shop/pcb20-holes-9x15-fr4-pcb-15x9-cm2-dots-holes-fr-4-with-green-musk-sku-pcb20-6571) was out of stock |
| Dotted FR2 perfboard, several sizes | [Makers Electronics](https://makerselectronics.com/product/pcb-prototype-board-vero-board-fr-2-dotted-line-center-splitted-breadboard/) | 18-40 EGP; choose "dotted" |
| 1N5819, DO-41 | [UGE](https://uge-one.com/product/schottky-diode-1n5819-1a-40v-low-drop-do-41/), [Micro Ohm](https://microohm-eg.com/product-category/electronic-components/basic-electronic-components/diodes) | about 1.3 EGP; 2 EGP (package not stated) |
| USB-C female breakout, 12-pin | [Micro Ohm](https://microohm-eg.com/product/usb-type-c-female-pcb-connector-breakout-module-12pin/) | listed; price, stock and 5.1k resistors not shown. The [RAM one](https://www.ram-e-shop.com/shop/kit-usb9-c-type-usb-type-c-female-interface-board-8031) was "not available for sale" |
| Female header 1x40 | [Micro Ohm](https://microohm-eg.com/2-54mm-0-100-pin-header-female-1x40-straight/), [Makers](https://makerselectronics.com/product/pin-headers-female-2-54mm-40-pin/) | 5 EGP each |
| Copper board 10x15 cm, FR2 (etching) | [Micro Ohm](https://microohm-eg.com/pcb-10x15-cm-single-sided-fr2-copper-clad-board/), [Ekostra](https://ekostra.com/product/pcb-single-layer-fr2-10x15-cm2/) | 24 EGP; 32 EGP |
| Ferric chloride 125 mL (etching) | [Micro Ohm](https://microohm-eg.com/product/etching-solution-acid-ferric-chloride-hexahydrate-125ml/), [Makers](https://makerselectronics.com/product/etching-solution-ferric-chloride/) | 45 EGP; 55 EGP (another figure on that page was higher) |

**Opening hours:** Micro Ohm lists 31 Selim El Awal St., Hadayek El Zaitoun, Cairo, and [daily 10:00-20:00](https://microohm-eg.com/contact-us/).
Other pages on its site say Monday-Saturday, or pickup until 18:00 or 19:00. RAM's hours differ between
[directories](https://www.cybo.com/EG-biz/ram-electronics-%D8%B1%D8%A7%D9%85-%D9%84%D9%84%D8%A7%D9%84%D9%83%D8%AA%D8%B1%D9%88%D9%86%D9%8A%D8%A7%D8%AA). Call either one first.

**Local PCB makers**

| Maker | Shown | Fit |
|---|---|---|
| [Hawk 3D Vision](https://hawk3dvision.com/pcb) | single-sided FR4 2.4 EGP/cm²; minimum track, gap and hole 0.6 mm; "within a week", but [2-5 days](https://hawk3dvision.com/) and [2-4 days](https://hawk3dvision.com/about) on other pages; Cairo/Giza delivery 95 EGP, pickup free | Layout meets the limits. 46.9 cm² works out at about 113 EGP before delivery. This is arithmetic, not a quote |
| [Alpha Electronics](https://www.alpha-electronics.shop/) | delivery within 72 hours of confirmed payment | price and minimum track width not found |

**Could not confirm:** live prices and stock, minimum orders or set-up fees, same-day delivery, prices for the capacitor, switch and other small parts,
and the exact hole count of any perfboard on sale.

## Limits
- D5 can be replaced with a wire only if the ESP32's own USB and the USB-C supply are never connected together.
- A large servo (MG996R) is not covered. The capacitor does not help if the servo stays stalled.

## Rebuild or re-check
`tools/design.py` holds the one design used for both boards. `tools/build.sh` rebuilds and checks everything.
The checks stop with an error if the netlist in `CIRCUIT.md` changes. They were also tried on a deliberately cut track and a deliberate short; both were caught.
