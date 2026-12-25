# Simulation results

Run with ngspice 42: `python3 run.py`. All numbers: [`results.txt`](results.txt). Netlists: [`netlists/`](netlists).
These are estimates. Nothing here was measured on the board.

## In short
| Question | Result |
|---|---|
| Does the servo work with C1 on its signal? | **FAIL.** GPIO 26 reaches only 0.33 V, so the servo sees no pulse. The pin is also overloaded (about 110 mA in the model; its limit is 40 mA) |
| And with C1 moved? | **PASS.** Full 3.3 V pulses, correct width |
| Does the 5 V rail survive a 600 mA stall, Wi-Fi off? | **PASS** with a good or ordinary cable, **FAIL** with a thin or long one |
| The same with Wi-Fi on? | **PASS** with a good short cable, **FAIL** with an ordinary or thin one |
| Does C1 fix a long stall? | **NO.** It smooths dips shorter than about 1 ms. A stall lasts much longer, so the cable matters more |
| Are the LED currents safe? | **PASS**, 1.2 to 5.6 mA. White is the dimmest |
| Does D4 stop motor spikes? | **Partly.** It stops the rail going below zero (-2.4 V becomes -0.35 V). It does nothing for spikes above 5 V; C1 absorbs those |

FAIL on the rail means the ESP32's own supply drops below its 3.0 V minimum, so it **may** restart.

## 5 V rail
![Rail](plots/rail_stall.png)

D5 (or the DevKit's own diode on USB) costs about 0.35 V. With an adapter, Wi-Fi on and an ordinary cable, D5 is the
difference between FAIL (4.01 V) and PASS (4.42 V). So use a short, thick cable. If the lock still restarts, replace
D5 with a wire and never connect USB and the adapter together.

## Servo signal
![Servo signal](plots/servo_pwm.png)

## Motor spike
![Motor spike](plots/motor_spike.png)

Without C1, a push-back spike reaches 5.5 V with or without D4. All three diode types clamp the negative spike; the 1N5819 does it best.
With both parts fitted there is no spike, only a slow discharge.

## LEDs
![LED current](plots/led_current.png)

If white is too dim, 100 ohm for R2 gives about 3.5 mA.

## USB and adapter together
Without D5, a USB-powered board puts 4.5 V on an unplugged adapter's lead. With D5: 0.03 V.

## Assumptions
- The ESP32 and PN532 cannot run in SPICE, so they are fixed loads: 166 mA with Wi-Fi off; 256 mA plus 330 mA bursts of 1 ms with Wi-Fi on.
- The servo is 10 mA idle and 600 mA stalled for 60 ms. Case C adds 600 mA start spikes of 300 us. Real servos vary.
- Supply is exactly 5.0 V. Cable resistance (both wires plus plugs) is 0.2, 0.5 or 1.0 ohm.
- USB passes through a Schottky diode on the DevKit, as on Espressif's design. Clones may differ.
- The DevKit regulator is an AMS1117 type that needs 1.1 V more than its output. Its recovery time and heat are not modelled.
- 10 uF on the DevKit's 5 V. C1 has 0.1 ohm internal resistance.
- GPIO output resistance is 30 ohm, and the servo input is 50 kohm. A real pin limits its current a little differently.
- Motor winding: 1 mH and 8.3 ohm. The servo's internal driver is not modelled, so spikes are examples, not predictions.
- LEDs and diodes are typical parts, not the exact ones used. Tracks and breadboard contacts are ideal.
