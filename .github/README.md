# CubeSat Power Distribution Unit (PDU), LTspice model

Project 02 of my electronics engineering series. This is a learning-level LTspice model of how a small Earth-observation CubeSat distributes power from a solar array and a 2S Li-ion battery to its subsystems. It is **not** flight-qualified hardware.

![Architecture](../Documentation/architecture_diagram.png)

**Status (9 Dec 2026): v1 complete and verified in simulation.** All five LTspice analyses converge, the rails regulate as designed, and the protection behaves as calculated. The known weak points are listed under [Limitations](#limitations).

Related repositories:
- [Buck-Converter-LTspice](https://github.com/dvvansia/Buck-Converter-LTspice) (Project 01, a synchronous buck converter that could replace the LDOs used here)
- [CubeSat-PDU-KiCad](https://github.com/dvvansia/CubeSat-PDU-KiCad) (Project 03, a KiCad schematic of a CubeSat PDU)

---

## Contents
1. [Architecture](#architecture)
2. [Specifications](#specifications)
3. [Circuit blocks](#circuit-blocks)
4. [Simulations](#simulations)
5. [Results](#results)
6. [Key design calculations](#key-design-calculations)
7. [Verification](#verification)
8. [Limitations](#limitations)
9. [Repository layout](#repository-layout)
10. [How to run it](#how-to-run-it)
11. [Component datasheets](#component-datasheets)
12. [Progress log](#progress-log)

---

## Architecture

```
 Solar array (9 V EMF, 2 ohm) ───D_SA (MBRS340)───┐
                                                  ├── VBUS (unregulated, 6.9 to 8.4 V, 100 uF)
 2S Li-ion (7.4 V EMF, 0.1 ohm) ─D_BAT (MBRS340)──┘     │
                                                        ├── CH1 payload: R_SENSE1 0.56 ohm + PNP limiter + P-MOSFET switch (OBC enable)
                                                        │      └── LT1529-5   → 5 V rail   → payload camera (0.40 A)
                                                        │
                                                        └── CH2 OBC: R_SENSE2 1.2 ohm + PNP limiter + P-MOSFET (always on)
                                                               └── LT1529-3.3 → 3.3 V rail → onboard computer (0.15 A)
```

- **Sources:** the solar array and the battery are combined through a Schottky diode-OR onto an unregulated bus. Whichever source is higher supplies the bus, and the diodes stop one source back-feeding the other.
- **Payload channel (CH1):** switched by the OBC and current-limited to about 1.1 A, feeding a 5 V LDO.
- **OBC channel (CH2):** always on and current-limited to about 0.53 A, feeding a 3.3 V LDO.
- Each rail has its own switch and limiter, so a payload fault does not affect the onboard computer.

## Specifications

| Parameter | Design value | Simulated |
|---|---|---|
| Solar array (idealised) | 9 V EMF behind 2 ohm | terminal 7.854 V at nominal load |
| Battery | 2S Li-ion, 7.4 V nominal (6.0 to 8.4 V usable), 0.1 ohm | 7.343 V terminal in eclipse |
| Unregulated bus | diode-OR, 100 uF | 7.543 V sunlit, 7.032 V eclipse |
| 5 V rail (payload camera) | 0.40 A, 2.0 W | 5.004 to 5.005 V |
| 3.3 V rail (onboard computer) | 0.15 A, 0.5 W | 3.301 to 3.302 V |
| Payload current limit | ~1.1 A (0.56 ohm sense) | 1.08 to 1.13 A |
| OBC current limit | ~0.53 A (1.2 ohm sense) | 0.52 to 0.53 A |
| Bus-to-load efficiency, payload on | n/a | 57.8 % sunlit, 62.0 % eclipse |
| Minimum battery EMF for 5 V within 0.5 % | n/a | 5.86 V |

## Circuit blocks

The numbered sections on the LTspice schematic match these blocks. The full part list is in [`Documentation/Component_List.csv`](../Documentation/Component_List.csv) and the block description in [`Documentation/Circuit_Description.md`](../Documentation/Circuit_Description.md).

![LTspice schematic](../Results/LTspice_schematic_circuit_zoom.png)

1. **Power sources (diode-OR).** V_SA + R_SA model the solar array and V_BAT + R_BAT the battery. Each feeds `vbus` through an MBRS340 Schottky. In sunlight the array supplies the bus, in eclipse the battery takes over with no interruption, and under heavy load in sunlight both share. C_BUS (100 uF) holds up the bus.
2. **Payload channel (CH1), switched and current-limited.** The high-side P-MOSFET M1 (FDS4685) is turned on by the OBC through a 2N7002 level shifter (`en_pay`). R_SENSE1 (0.56 ohm) and the PNP Q1 (2N3906) form an active current limiter: above about 1.1 A, Q1 pulls M1's gate up and holds the current at the limit. The output feeds an LT1529-5 LDO for the 5 V rail.
3. **OBC channel (CH2), always on and current-limited.** The same circuit with R_SENSE2 = 1.2 ohm and the gate tied low, feeding an LT1529-3.3 LDO for the 3.3 V rail.
4. **Test control sources (simulation only).** V_EN is the OBC enable command, and V_FAULT drives S_FAULT to put a 1 ohm short on the 5 V rail.

Main net names used in the measurements: `sa` (solar terminal), `bat` (battery terminal), `vbus`, `ch1_out` / `ch2_out` (switched channel outputs), `v5`, `v3v3`, `en_pay`, `fault_cmd`.

## Simulations

All five schematics in [`Circuit/`](../Circuit) contain the identical circuit; only the source settings and directives differ.

| File | Analysis | Configuration |
|---|---|---|
| `CubeSat_PDU_DCop.asc` | DC operating point | `.op`; sunlit, payload enabled, nominal loads |
| `CubeSat_PDU_Transient.asc` | Transient mission sequence | `.tran 0 100m 0 10u`, `.options plotwinsize=0`, 21 `.meas` statements |
| `CubeSat_PDU_LoadSweep.asc` | Load variation | payload resistance stepped from open to 1 ohm, sunlit and eclipse, 5 ms `.tran` with `.meas` |
| `CubeSat_PDU_BatterySweep.asc` | DC sweep (battery discharge) | `.dc V_BAT 5 8.4 0.02`, solar = 0, payload on |
| `CubeSat_PDU_OBC_OvercurrentTest.asc` | OBC channel protection | OBC load stepped 22 ohm to 0.5 ohm, eclipse |
| `CubeSat_PDU_Transient.plt` | Saved plot layout | 3 panes: voltages, currents, power |

Transient mission sequence:

| Time | Event |
|---|---|
| 0 ms | sunlit, payload off |
| 10 ms | payload enabled |
| 30 to 35 ms | eclipse entry (solar ramps 9 V to 0) |
| 50 to 60 ms | 1 ohm short on the 5 V rail |
| 70 to 75 ms | eclipse exit |
| 85 ms | payload disabled |

## Results

The full write-up is [`Documentation/Simulation_Report.md`](../Documentation/Simulation_Report.md); the generated numbers are in [`Results/results_summary.md`](../Results/results_summary.md).

### DC operating point (sunlit, payload on)

| Quantity | Value |
|---|---|
| Solar terminal voltage | 7.854 V |
| Bus | 7.543 V |
| 5 V rail / 3.3 V rail | 5.005 V / 3.302 V |
| Solar current / battery current | 0.573 A / 0 A |
| Bus power / load power | 4.323 W / 2.500 W |
| Losses: 5 V LDO / 3.3 V LDO / CH1 switch / CH2 switch | 1.036 / 0.653 / 0.101 / 0.030 W |

### Transient mission sequence

LTspice waveform viewer after the GUI run (top: voltages; middle: currents; bottom: bus power and load power):

![LTspice waveforms](../Results/LTspice_waveforms_transient.png)

Post-processed overview (grey = payload off, blue = eclipse, red = fault):

![Transient overview](../Results/transient_overview.png)

| Phase | V bus | V 5V | V 3.3V | I solar | I bat | P bus | P loads | Eff. |
|---|---|---|---|---|---|---|---|---|
| A: Sunlit, payload off | 8.430 | 0.000 | 3.302 | 0.156 | 0 | 1.319 | 0.495 | 37.6 % |
| B: Sunlit, payload on | 7.543 | 5.005 | 3.302 | 0.573 | 0 | 4.323 | 2.499 | 57.8 % |
| C: Eclipse, payload on | 7.032 | 5.005 | 3.302 | 0 | 0.573 | 4.030 | 2.500 | 62.0 % |
| D: Eclipse, 1 ohm short | 6.908 | 1.009 | 3.302 | 0 | 1.282 | 8.858 | 0.577 | n/a |
| E: Eclipse, fault cleared | 7.032 | 5.004 | 3.302 | 0 | 0.573 | 4.029 | 2.499 | 62.0 % |
| F: Sunlit again | 7.543 | 5.005 | 3.302 | 0.573 | 0 | 4.323 | 2.499 | 57.8 % |
| G: Payload disconnected | 8.430 | 0.000 | 3.302 | 0.156 | 0 | 1.319 | 0.495 | 37.6 % |

(Voltages in V, currents in A, powers in W.)

![Event zoom](../Results/transient_events_zoom.png)

- **Payload turn-on:** the limiter caps inrush at 1.30 A peak while the LDO capacitors charge. The 5 V rail reaches 95 % in 0.24 ms with no overshoot.
- **Eclipse:** solar current falls to zero and battery current rises to 0.573 A. Both rails stay within 1 mV.
- **Short circuit:** the channel current is held at 1.125 A average (1.33 A peak) and the 5 V rail collapses to 1.0 V. The 3.3 V OBC rail does not move (minimum 3.3017 V). M1 dissipates 5.6 W during the fault. The rail recovers automatically when the fault clears.
- **Payload disconnect:** the 5 V rail falls below 0.5 V within 1.24 ms; the OBC rail is unaffected.

### Load variation

![Load sweep](../Results/load_sweep.png)

- From 0 to 1.0 A of payload demand, the 5 V rail stays at 5.003 to 5.006 V in both sunlight and eclipse.
- Above the limit the current is held at about 1.08 A and the 5 V rail drops (4.33 V at a 4 ohm load, 1.07 V at 1 ohm).
- In sunlight above about 0.6 A of payload current, the solar array sags enough that the battery starts sharing the load (0.40 A from the battery at 1.0 A payload). This is expected diode-OR behaviour.
- The 3.3 V rail stays at 3.302 V in every case.

### OBC overcurrent test (eclipse)

| R_OBC | Demand | I_OBC | V 3.3V | V 5V | M2 dissipation |
|---|---|---|---|---|---|
| 22 ohm | 0.15 A | 0.150 A | 3.302 V | 5.005 V | 0.6 mW |
| 6.6 ohm | 0.50 A | 0.500 A | 3.301 V | 5.005 V | 15 mW |
| 4.4 ohm | 0.75 A | 0.500 A | 2.200 V | 5.005 V | 2.08 W |
| 1 ohm | 3.3 A | 0.506 A | 0.506 V | 5.005 V | 2.71 W |
| 0.5 ohm | 6.6 A | 0.506 A | 0.253 V | 5.005 V | 2.71 W |

A fault on the OBC rail is limited at about 0.53 A and does not disturb the payload rail.

### Battery discharge sweep (eclipse)

![Battery sweep](../Results/battery_sweep.png)

The 5 V rail stays within 0.5 % for a battery EMF of 5.86 V or more and within 2 % down to 5.74 V. Both are below the 6.0 V lower limit of a 2S Li-ion pack, so the rails hold across the usable battery range in this idealised model.

### Power budget

| Mode | P bus | P loads | Main losses |
|---|---|---|---|
| OBC only (payload off) | 1.32 W | 0.50 W | 3.3 V LDO 0.79 W |
| Payload on, sunlit | 4.32 W | 2.50 W | 5 V LDO 1.04 W, 3.3 V LDO 0.65 W |
| Payload on, eclipse | 4.03 W | 2.50 W | 5 V LDO 0.82 W, 3.3 V LDO 0.57 W |
| Payload short | 8.86 W | 0.58 W | M1 5.6 W, R_SENSE1 0.7 W, fault 1.0 W |

The energy balance closes to within 5 mW. For an illustrative orbit with 10 minutes of imaging per 95 minutes, the average bus power is about 1.64 W.

## Key design calculations

Full derivations are in [`Documentation/Engineering_Calculations.md`](../Documentation/Engineering_Calculations.md).

- **Loads:** R_PAY = 5 V / 0.4 A = 12.5 ohm; R_OBC = 3.3 V / 0.15 A = 22 ohm. Total load power 2.50 W.
- **Bus voltage:** V_bus = V_sa - Vf = (9 - 2 x 0.57) - 0.31 = 7.54 V sunlit (sim 7.543 V); 7.4 - 0.1 x 0.57 - 0.31 = 7.03 V in eclipse (sim 7.032 V).
- **Current limit:** I_limit = Vbe(on) / R_SENSE. CH1: 0.6 to 0.65 V / 0.56 ohm = 1.07 to 1.16 A (sim 1.08 to 1.13 A). CH2: 0.50 to 0.54 A (sim 0.52 to 0.53 A).
- **Sense resistor rating:** CH1 dissipates 0.71 W in limit, so it needs a 1 W or larger part.
- **Short-circuit MOSFET dissipation:** (6.9 - 0.63 - 1.4) V x 1.13 A ≈ 5.5 W (sim 5.6 W). This is the main weakness of a linear limiter.
- **Gate drive:** V_GS = -7.5 V x 100k / 110k = -6.8 V, inside the FDS4685 ±20 V rating.
- **LDO dissipation:** (7.32 - 5.0) x 0.40 = 0.93 W plus ground current (sim 1.04 W); (7.36 - 3.3) x 0.15 = 0.61 W (sim 0.65 W).
- **Soft start:** t ≈ 32 uF x 5 V / 1.15 A = 0.14 ms (sim 0.24 ms to 95 %).

## Verification

- Every schematic's LTspice-generated netlist was checked line by line against the intended connections.
- The first transient run failed to find a DC operating point because the payload channel output floated while its switch was off. Adding 47 k discharge resistors (R_DIS1/R_DIS2) fixed it; they draw 0.15 mA.
- LTspice `.meas` results agree with independent Python post-processing of the `.raw` files (for example, 5 V rail sunlit 5.00494 V in both).
- The energy balance closes, and the simulated current limits match the hand calculation.
- The transient was opened, run and plotted in the LTspice GUI, and the GUI results match the batch runs.

## Limitations

1. **Idealised sources.** The solar array is a Thevenin source, not a PV I-V curve (it has an unrealistic 4.5 A short-circuit current). The battery is a fixed EMF plus a resistor, with no state of charge.
2. **No battery charging.** The diode-OR means the battery is only ever discharged. A real EPS has a battery charge regulator or MPPT stage.
3. **No latch-off in the protection.** The linear limiter holds the current indefinitely, so M1 would dissipate about 5.6 W in a sustained payload short and overheat an SO-8 MOSFET within seconds. A real PDU needs a fault timer and latch-off (an eFuse or hot-swap controller) with OBC telemetry.
4. **No thermal modelling.** In vacuum the ~1 W in the 5 V LDO must be conducted away through the PCB.
5. **Inefficient LDOs.** Bus-to-load efficiency is 58 to 62 %. Buck converters (such as Project 01, about 92 % efficient) would cut bus power from 4.3 W to about 2.8 W.
6. **Simple loads and models.** Constant-resistor loads, 27 °C models, no tolerances, ageing or radiation effects. Parts were not checked for space or radiation suitability.
7. **Schematic authoring.** The `.asc` files were written in LTspice's native text format by `Circuit/generate_schematics.py` rather than drawn wire by wire, then opened, inspected, run and plotted in the LTspice GUI. They are normal, fully editable LTspice schematics.

## Repository layout

```
CubeSat_Power_Distribution_Unit/
├── README.md                     short project notes and folder map
├── .github/README.md             this page
├── Circuit/                      LTspice schematics and their output
│   ├── CubeSat_PDU_Transient.asc        mission-sequence transient (+ .plt plot layout)
│   ├── CubeSat_PDU_DCop.asc             DC operating point
│   ├── CubeSat_PDU_LoadSweep.asc        payload load sweep, sunlit and eclipse
│   ├── CubeSat_PDU_BatterySweep.asc     battery discharge DC sweep
│   ├── CubeSat_PDU_OBC_OvercurrentTest.asc
│   ├── generate_schematics.py           regenerates all .asc files from one circuit definition
│   └── *.raw / *.log / *.net / *.db     LTspice output written next to each schematic
├── Results/
│   ├── analyse_results.py               post-processing: CSVs, plots, results_summary.md
│   ├── results_summary.md
│   ├── *.csv                            transient, phase summary, DC op, load and battery sweeps
│   ├── *.png                            waveform plots and LTspice GUI screenshots
│   └── LTspice_output/                  copies of the .raw / .log / .net files used for the analysis
└── Documentation/
    ├── Simulation_Report.md             full report (start here)
    ├── Circuit_Description.md
    ├── Engineering_Calculations.md
    ├── Component_List.csv
    ├── architecture_diagram.png
    └── draw_architecture.py
```

The `.raw` waveform files are included so the plots can be reproduced without re-running LTspice. The largest is about 3.3 MB.

## How to run it

Requirements: [LTspice](https://www.analog.com/en/resources/design-tools-and-calculators/ltspice-simulator.html) (built and tested with 24.1.10; the LT1529, FDS4685, 2N3906, 2N7002 and MBRS340 models ship with LTspice's standard library), and Python 3 with `numpy` and `matplotlib` for post-processing.

1. **In the GUI:** open any `Circuit/*.asc` in LTspice and press Run. For the transient, use *Plot Settings > Open Plot Settings File > `CubeSat_PDU_Transient.plt`* to restore the 3-pane plot.
2. **In batch mode (Windows PowerShell):**
   ```powershell
   & "$env:LOCALAPPDATA\Programs\ADI\LTspice\LTspice.exe" -b Circuit\CubeSat_PDU_Transient.asc
   ```
   Repeat for `DCop`, `LoadSweep`, `BatterySweep` and `OBC_OvercurrentTest`. The `.meas` results appear in each `.log` file.
3. **Post-process:**
   ```powershell
   python Results\analyse_results.py
   ```
   This regenerates every CSV, plot and `results_summary.md` from the LTspice output.
4. **Regenerate the schematics** (only if you change the circuit definition): `python Circuit\generate_schematics.py`.

## Component datasheets

Vendor datasheets are not included in this repository (they are copyrighted by their manufacturers). Get them from the official sources:

| Part | Function | Source |
|---|---|---|
| LT1529-5 / LT1529-3.3 | 3 A low-dropout regulators | [Analog Devices LT1529](https://www.analog.com/en/products/lt1529.html) |
| FDS4685 | P-channel MOSFET, high-side switch | [onsemi FDS4685](https://www.onsemi.com/products/discrete-power-modules/mosfets/fds4685) |
| MBRS340 | 3 A / 40 V Schottky, OR-ing diodes | [onsemi MBRS340](https://www.onsemi.com/products/discrete-power-modules/schottky-diodes-schottky-rectifiers/mbrs340) |
| 2N3906 | PNP, current-limit transistor | [onsemi 2N3906](https://www.onsemi.com/products/discrete-power-modules/general-purpose-and-low-vcesat-transistors/2n3906) |
| 2N7002 | N-channel MOSFET, enable level shifter | [onsemi 2N7002](https://www.onsemi.com/products/discrete-power-modules/mosfets/2n7002) |

## Progress log
- 2026-12-09: Created the project and designed the PDU. Built and netlist-checked the schematics. Ran DC op, transient, load sweep, battery sweep and the OBC short test, all converged. Fixed an operating-point convergence failure by adding 47 k channel discharge resistors. Ran the transient in the LTspice GUI and captured screenshots. Wrote the report.
- 2026-12-10: Published to GitHub.
- Next (v2, not started): latching eFuse protection, a battery charger/MPPT, a PV I-V model, buck regulators, Monte Carlo and thermal estimates.

## Safety note

This is a simulation model for learning. A real spacecraft EPS handles lithium-ion batteries, which can catch fire if shorted, over-charged or over-discharged. Do not build battery-connected hardware from this model without proper protection (cell protection, fusing, a charge controller and latching fault protection).
