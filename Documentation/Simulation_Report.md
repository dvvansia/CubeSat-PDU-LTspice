# Project 02: CubeSat Power Distribution Unit (PDU), simulation report

**Date:** 9 December 2026. **Tools:** LTspice 24.1.10 (GUI and batch), Python 3 (numpy/matplotlib) for post-processing.
**Status:** v1 simulated and verified. All rails regulate as designed. The limitations are listed in section 7.

## 1. Summary
- The **5 V rail** measured **5.004 to 5.005 V** and the **3.3 V rail** measured **3.301 to 3.302 V** in every non-fault condition. Conditions covered: sunlit, eclipse, payload on/off, payload load from 0 to 1.0 A, and battery EMF down to 5.86 V.
- The **diode-OR** hands the bus from the solar array to the battery during eclipse with no disturbance on either rail.
- **Overcurrent protection works:** a 1 ohm short on the payload rail is limited to **1.13 A**, and the **3.3 V OBC rail does not move** (minimum 3.3017 V during the fault). A short on the OBC rail is limited to **0.53 A**, and the 5 V rail does not move.
- **Payload disconnection:** the 5 V rail falls to 0 V within 1.2 ms of the OFF command, and the OBC rail is unaffected.
- **Power:** with the payload ON, the bus delivers 4.32 W for 2.50 W of load power, a bus-to-load efficiency of 58 % in sunlight and 62 % in eclipse. Most of the loss is in the linear regulators (about 1.7 W).
- **Weak points:** the linear current limiter would dissipate about 5.6 W in M1 during a sustained short, which is not survivable for an SO-8 part. The LDOs are inefficient. Section 7 covers both.

## 2. Circuit
See `Circuit_Description.md` for the block-by-block explanation and the idealised assumptions, and `Component_List.csv` for all parts.

![Architecture](architecture_diagram.png)

Schematic as built and opened in LTspice:

![LTspice schematic](../Results/LTspice_schematic_circuit_zoom.png)

## 3. Simulation set-up (files in `../Circuit`)
| File | Analysis | Configuration |
|---|---|---|
| `CubeSat_PDU_DCop.asc` | DC operating point | `.op`; sunlit, payload enabled, nominal loads |
| `CubeSat_PDU_Transient.asc` | Transient / mission sequence | `.tran 0 100m 0 10u`, `.options plotwinsize=0`, 21 `.meas` statements |
| `CubeSat_PDU_LoadSweep.asc` | Load variation | `.step param RPAY list 1e9 50 25 16.67 12.5 8.333 6.25 5 4 2 1` x `.step param SUN list 1 0`, 5 ms `.tran` with `.meas` |
| `CubeSat_PDU_BatterySweep.asc` | DC sweep (battery discharge) | `.dc V_BAT 5 8.4 0.02`, solar = 0, payload ON |
| `CubeSat_PDU_OBC_OvercurrentTest.asc` | OBC channel protection | `.step param ROBC list 22 11 6.6 4.4 2 1 0.5`, eclipse |
| `CubeSat_PDU_Transient.plt` | Saved LTspice plot layout | 3 panes: voltages, currents, power |

Transient sequence:

| Time | Event |
|---|---|
| 0 ms | sunlit, payload OFF |
| 10 ms | payload ENABLE |
| 30 to 35 ms | eclipse entry (solar ramps 9 V to 0) |
| 50 to 60 ms | 1 ohm short on the 5 V rail |
| 70 to 75 ms | eclipse exit |
| 85 ms | payload DISABLE |

## 4. Results

### 4.1 DC operating point (sunlit, payload ON)
| Quantity | Value |
|---|---|
| Solar terminal (input) voltage `V(sa)` | 7.854 V (EMF 9 V) |
| Battery terminal voltage `V(bat)` | 7.400 V (idle; 22 uA reverse leakage through D_BAT) |
| Bus `V(vbus)` | 7.543 V |
| 5 V rail | 5.005 V |
| 3.3 V rail | 3.302 V |
| Solar current / battery current | 0.573 A / 0 A |
| Payload current / OBC current | 0.400 A / 0.150 A |
| Bus power / load power | 4.323 W / 2.500 W |
| Losses: 5 V LDO / 3.3 V LDO / CH1 switch / CH2 switch | 1.036 / 0.653 / 0.101 / 0.030 W |

### 4.2 Transient analysis
LTspice waveform viewer after the GUI run (top: voltages; middle: currents; bottom: bus power in red, load power in yellow):

![LTspice waveforms](../Results/LTspice_waveforms_transient.png)

Post-processed overview (shaded areas: grey = payload off, blue = eclipse, red = fault):

![Transient overview](../Results/transient_overview.png)

Phase averages:

| Phase | V solar | V bat | V bus | V 5V | V 3.3V | I solar | I bat | I payload | I OBC | P bus | P loads | Eff. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A: Sunlit, payload OFF | 8.687 | 7.400 | 8.430 | 0.000 | 3.302 | 0.156 | 0 | 0 | 0.150 | 1.319 | 0.495 | 37.6 % |
| B: Sunlit, payload ON | 7.854 | 7.400 | 7.543 | 5.005 | 3.302 | 0.573 | 0 | 0.400 | 0.150 | 4.323 | 2.499 | 57.8 % |
| C: Eclipse, payload ON | 0 | 7.343 | 7.032 | 5.005 | 3.302 | 0 | 0.573 | 0.400 | 0.150 | 4.030 | 2.500 | 62.0 % |
| D: Eclipse, 1 ohm short | 0 | 7.272 | 6.908 | 1.009 | 3.302 | 0 | 1.282 | 0.081 (+0.999 in fault) | 0.150 | 8.858 | 0.577 | n/a |
| E: Eclipse, fault cleared | 0 | 7.343 | 7.032 | 5.004 | 3.302 | 0 | 0.573 | 0.400 | 0.150 | 4.029 | 2.499 | 62.0 % |
| F: Sunlit again | 7.854 | 7.400 | 7.543 | 5.005 | 3.302 | 0.573 | 0 | 0.400 | 0.150 | 4.323 | 2.499 | 57.8 % |
| G: Payload disconnected | 8.687 | 7.400 | 8.430 | 0.000 | 3.302 | 0.156 | 0 | 0 | 0.150 | 1.319 | 0.495 | 37.6 % |

(Voltages in V, currents in A, powers in W.)

Event detail:

![Event zoom](../Results/transient_events_zoom.png)

- **Payload turn-on (10 ms):** the limiter caps the inrush at 1.30 A peak (about 1.15 A plateau) while C_IN1 and C_OUT1 charge. The 5 V rail reaches 95 % in 0.24 ms. It then rises from about 4.85 V to 5.00 V over about 2 ms, as the LT1529 model completes its start-up. There is no overshoot.
- **Eclipse (30 to 35 ms):** solar current falls to zero and battery current rises to 0.573 A. The bus drops from 7.54 V to 7.03 V. The rails do not change (to within 1 mV).
- **Short circuit (50 to 60 ms):** the channel current is held at 1.125 A average (1.33 A peak) and the 5 V rail collapses to 1.0 V. In the LTspice current plot, I(R_FAULT) shows a brief spike of about 4.7 A at 50 ms. That spike is C_OUT1 (22 uF at 5 V) discharging directly into the fault, not current drawn through the limiter. The OBC rail stays at 3.302 V. M1 dissipates **5.6 W** during the fault. After the fault clears, the 5 V rail recovers automatically.
- **Payload disconnection (85 ms):** the channel current drops to zero and the 5 V rail decays to below 0.5 V in 1.24 ms (through R_PAY). The bus rises to 8.43 V because the solar array is less loaded.

### 4.3 Load variation analysis
![Load sweep](../Results/load_sweep.png)

- With payload demand from 0 to 1.0 A, the 5 V rail measured 5.003 to 5.006 V (load regulation about 3 mV/A) in both sunlit and eclipse cases.
- At a demand of 1.25 A (4 ohm), the limiter holds the current at 1.08 A and the 5 V rail drops to 4.33 V. At 2 ohm the rail drops to 2.15 V, and at 1 ohm to 1.07 V.
- In sunlight above about 0.6 A of payload current, the solar array sags enough for the **battery to share the load**: 0.04 A at 0.6 A, 0.21 A at 0.8 A, and 0.40 A at 1.0 A. This is the expected diode-OR behaviour. In a real spacecraft it would discharge the battery while in the sun.
- The 3.3 V rail stays at 3.302 V for every payload load case.

### 4.4 OBC channel overcurrent test (eclipse)
| R_OBC | Demand | I_OBC | V 3.3V | V 5V | M2 dissipation |
|---|---|---|---|---|---|
| 22 ohm | 0.15 A | 0.150 A | 3.302 V | 5.005 V | 0.6 mW |
| 6.6 ohm | 0.50 A | 0.500 A | 3.301 V | 5.005 V | 15 mW |
| 4.4 ohm | 0.75 A | 0.500 A | 2.200 V | 5.005 V | 2.08 W |
| 1 ohm | 3.3 A | 0.506 A | 0.506 V | 5.005 V | 2.71 W |
| 0.5 ohm | 6.6 A | 0.506 A | 0.253 V | 5.005 V | 2.71 W |

The OBC channel limits at about 0.53 A at its input, and a fault on the OBC rail does not disturb the payload rail.

### 4.5 Battery discharge DC sweep (eclipse)
![Battery sweep](../Results/battery_sweep.png)

- The 5 V rail stays within 0.5 % for a battery EMF of 5.86 V or more, and within 2 % for 5.74 V or more.
- The 3.3 V rail stays regulated over the whole sweep (5.0 to 8.4 V).
- This covers the usable 2S Li-ion range (6.0 to 8.4 V).

### 4.6 Power consumption analysis
| Mode | P bus | P loads | Main losses |
|---|---|---|---|
| OBC only (payload off) | 1.32 W | 0.50 W | 3.3 V LDO 0.79 W |
| Payload ON, sunlit | 4.32 W | 2.50 W | 5 V LDO 1.04 W, 3.3 V LDO 0.65 W |
| Payload ON, eclipse | 4.03 W | 2.50 W | 5 V LDO 0.82 W, 3.3 V LDO 0.57 W |
| Payload short | 8.86 W | 0.58 W | M1 5.6 W, R_SENSE1 0.7 W, fault 1.0 W |

The energy balance closes: the sum of the losses equals P_bus - P_loads to within 5 mW. For an illustrative orbit with 10 minutes of imaging per 95 minutes, the average bus power is about 1.64 W (see `Engineering_Calculations.md`).

## 5. Verification checks performed
- I checked the LTspice-generated netlist of every schematic line by line against the intended connections. Every simulation file uses the identical circuit netlist; only the source settings and directives differ.
- The first transient run **failed to find a DC operating point**, because the payload channel output floated while its switch was off. I fixed this by adding R_DIS1/R_DIS2 (47 k discharge resistors), and every analysis now converges.
- The LTspice `.meas` results (in the `.log` files) agree with the independent Python post-processing of the `.raw` files. Example: 5 V rail sunlit 5.00494 V in both.
- The energy balance closes. The simulated current limits match the hand calculation (1.07 to 1.16 A calculated, 1.08 to 1.13 A simulated).
- I opened the transient schematic in the LTspice GUI, ran it there, and plotted the waveforms. The GUI results match the batch results.

## 6. Data exports (in `../Results`)
- `transient_data.csv`: all key voltages, currents and powers vs time (full resolution, no compression).
- `transient_phase_summary.csv`
- `dc_operating_point.csv`
- `load_sweep.csv`
- `battery_sweep.csv`
- `results_summary.md`
- The raw `.raw`, `.log` and `.net` files from LTspice are in `Circuit/`, next to each schematic.

## 7. Limitations and assumptions
1. **Idealised sources.**
   - The solar array is a Thevenin source, not a PV I-V curve (it has an unrealistic 4.5 A short-circuit current).
   - The battery is a fixed EMF plus a resistor.
   - **There is no battery charging or charge regulation.** The battery is only discharged in this model.
2. **No latch-off in the protection.** The linear limiter holds the current indefinitely. M1 would dissipate about 5.6 W in a sustained payload short, which would overheat an SO-8 MOSFET within seconds. A real PDU needs a fault timer and latch-off (an eFuse or hot-swap controller), with OBC telemetry and reset.
3. **Thermal effects are not modelled.** In vacuum, the 1.0 W dissipated in the 5 V LDO must be conducted away through the PCB.
4. **The LDOs are inefficient** (bus-to-load efficiency 58 to 62 %). For v2, I recommend buck converters for at least the 5 V payload rail.
5. **Simple loads.** The loads are constant resistors at 27 deg C, with no component tolerances, ageing or radiation effects.
6. **Parts not checked for space.** Part choice is from the LTspice library. I checked LT1529 output-capacitor and SHDN guidance and the FDS4685 ratings online (-40 V, -8.2 A, +-20 V V_GS). I did not check the full datasheets for every part, nor space-grade or radiation suitability.
7. **Schematic authoring method.** The `.asc` schematics were authored as LTspice's native text format by `generate_schematics.py` rather than by drawing each wire with the mouse. I then opened the result in the LTspice GUI, inspected it, ran it and plotted it there. The files are fully editable in LTspice.

## 8. Recommended next steps (v2)
- Replace the linear limiters with latching eFuses (with a fault flag to the OBC).
- Add a battery charge regulator or MPPT stage.
- Use a PV I-V model for the solar array.
- Replace the LDOs with buck regulators.
- Add a Monte Carlo/tolerance run and a thermal estimate.
