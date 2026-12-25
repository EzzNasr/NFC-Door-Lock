# NFC Door Lock firmware

Wiring: [`Documentation/breadboard_wiring.png`](../../Documentation/breadboard_wiring.png)

The full pin table is in [`Documentation/WIRING.md`](../../Documentation/WIRING.md). To test the servo, type `@s` in the Serial Monitor.

## Flash it
1. Arduino IDE → File → Preferences → Additional boards URL:
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
2. Boards Manager: install **esp32 by Espressif** version **3.3.13** (not 4.x: HomeSpan does not build on it).
3. Library Manager: install **HomeSpan** (tested 2.1.8).
4. Copy `secrets.example.h` to `secrets.h` and fill it in.
5. Tools → Board **ESP32 Dev Module**, Partition Scheme **Huge APP**.
6. Remove the external 5 V supply's + lead, plug in USB, Upload.
   If it sticks at "Connecting...", hold the BOOT button.

## Or flash the ready-made binary (no Arduino IDE)
```bash
pip install esptool
```
Replace `COM3` with your own port.
```bash
esptool --port COM3 write-flash 0x0 firmware/nfc_door_lock_esp32.bin
```
To update later and **keep** stored cards: `esptool --port COM3 write-flash 0x10000 firmware/update_only.bin`

Built for the breadboard wiring, with no Wi-Fi or PIN inside. The full image erases stored cards and settings.
In Serial Monitor type `W` to set Wi-Fi and `@p1234` (your own PIN) for the dashboard.

## First run
- PN532 switches: both OFF (UART) or 1 ON, 2 OFF (I2C). Same four wires; the code detects which. Re-plug power after changing them.
- Serial Monitor at 115200. Expect a line starting `PN532 ready`.
- Type `@a`, press Enter, tap a card. Repeat for each card. Cards survive power cuts.
- Tap an added card to unlock, tap again to lock.
- Dashboard: `http://<esp32-ip>:8080`. iOS Shortcut URL: `http://<esp32-ip>:8080/unlock?token=YOUR_API_TOKEN`
- Apple Home: Add Accessory → NFC Door Lock → your `HOMEKIT_CODE`.

## Using the PCB or GPIO 21/22
Set `BREADBOARD_WIRING` to `0` in `config.h`.

## Limits
- A tag UID can be cloned. Do not protect anything valuable with this.
- The web PIN travels over plain HTTP, so use it on your own Wi-Fi only.
- Phones present changing card numbers/UIDs, so they may not work as a key.
