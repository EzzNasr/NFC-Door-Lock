"""What the 5 V booster sees when the adapter is pulled: a small time-step model, not a measurement.

    python switchover.py

Circuit: adapter -> Schottky -> LOAD;  battery -> P-MOSFET (source on LOAD, gate on the adapter line,
pull-down R) -> LOAD;  LOAD -> 5 V booster -> the lock. The adapter line also feeds the charger board.
"""
V_ADAPTER, V_SCHOTTKY, V_BODY = 5.0, 0.35, 0.75
R_BATTERY = 0.15                 # cell, protection and wires, ohm
C_LINE, C_LOAD = 10e-6, 22e-6    # capacitors on the charger's input and the booster's input, F
V_TH, G_ON = 1.0, 15.0           # MOSFET: AO3401 type, starts at 1 V, about 15 A/V per volt above that
EFF, V_OUT, V_STOP = 0.85, 5.1, 2.3      # booster; V_STOP: below this it is taken as stopped
I_LIMIT = 2.0                    # booster switch limit, A


def run(v_bat, i_out, r_gate, t_end=0.6, dt=4e-6):
    line, load = V_ADAPTER, V_ADAPTER - V_SCHOTTKY
    low, t_on, i_max, t = load, None, 0.0, 0.0
    while t < t_end:
        i_load = V_OUT * i_out / EFF / max(load, 1.0)
        i_diode = max(0.0, (line - load - V_SCHOTTKY) / 0.05)
        vgs = load - line
        g = 1 / (R_BATTERY + 1 / (G_ON * (vgs - V_TH))) if vgs > V_TH + 0.01 else 0.0
        i_fet = g * (v_bat - load)
        i_body = max(0.0, (v_bat - load - V_BODY) / R_BATTERY)
        i_bat = max(i_fet, i_body)
        line += dt * (-line / r_gate - i_diode) / C_LINE
        load += dt * (i_diode + i_bat - i_load) / C_LOAD
        low, i_max = min(low, load), max(i_max, i_load)
        if t_on is None and load > v_bat - 0.35 and vgs > V_TH + 0.2:
            t_on = t
        t += dt
    return low, t_on, i_max, load


def main():
    print("cell V  lock mA  pull-down   lowest V   MOSFET on   peak booster A   verdict")
    for r in (100e3, 10e3):
        for v in (4.1, 3.7, 3.4):
            for i in (0.29, 0.59, 0.86):
                low, on, a, end = run(v, i, r, 0.25 if r < 5e4 else 0.6)
                ok = low > V_STOP and a < I_LIMIT
                print(f"{v:5.1f} {i*1000:8.0f} {r/1e3:7.0f} k {low:10.2f} {(on or 0)*1000:8.0f} ms {a:12.2f}        {'keeps running' if ok else 'MAY RESTART'}")


if __name__ == "__main__":
    main()
