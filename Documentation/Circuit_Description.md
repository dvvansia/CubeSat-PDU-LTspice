# CubeSat PDU v1: circuit description

![Architecture](architecture_diagram.png)

## Purpose
This is a beginner-level model of how a small Earth-observation CubeSat distributes power from its solar array and battery to its subsystems. It is a learning model and is **not** flight-qualified hardware.

## Functional blocks (they match the numbered sections on the LTspice schematic)

1. **Power sources (diode-OR).**
   - The solar array is modelled as a 9 V source behind 2 ohm.
   - The 2S Li-ion battery is modelled as a 7.4 V source behind 0.1 ohm.
   - Each source feeds the unregulated bus (`vbus`) through an MBRS340 Schottky diode. Whichever source is higher supplies the bus, and the diodes stop one source back-feeding the other.
   - In sunlight the array supplies the bus. In eclipse the battery takes over with no interruption. Under heavy loads in sunlight, both sources share the load.
   - A 100 uF capacitor (C_BUS) holds up the bus.
2. **Payload channel (CH1): switched and current-limited.**
   - The high-side P-MOSFET switch M1 (FDS4685) is turned on by the OBC through the 2N7002 level shifter (`en_pay`).
   - R_SENSE1 (0.56 ohm) and the PNP Q1 form an active current limiter. If the current exceeds about 1.1 A, Q1 pulls M1's gate up and holds the current at the limit.
   - The switched output feeds an LT1529-5 LDO, which makes the **5 V rail** (`v5`) for the payload camera (R_PAY, 0.4 A).
3. **OBC channel (CH2): always on and current-limited.**
   - This is the same circuit with R_SENSE2 = 1.2 ohm (about 0.53 A limit). The gate is tied low, so the channel is always on.
   - It feeds an LT1529-3.3 LDO, which makes the **3.3 V rail** (`v3v3`) for the onboard computer (R_OBC, 0.15 A).
   - Because each rail has its own switch and limiter, a payload fault does not affect the computer.
4. **Test control sources.** These are idealised sources for simulation only: the OBC enable command (`V_EN`) and a test fault injector (`V_FAULT`, which drives switch S_FAULT to put a 1 ohm short on the 5 V rail).

## Net names used in measurements
| Net | Meaning |
|---|---|
| `sa_emf`, `sa` | solar EMF; solar terminal voltage (the "input voltage") |
| `bat_emf`, `bat` | battery EMF; battery terminal voltage |
| `vbus` | unregulated distribution bus |
| `src1/2`, `g1/2`, `ch1_out/ch2_out` | channel sense node, gate, switched channel output |
| `v5`, `v3v3` | regulated rails |
| `en_pay`, `fault_cmd` | payload enable, fault injector command |

## Idealised assumptions (v1)
- The solar array is an ideal voltage source plus a resistor (a Thevenin equivalent). A real array behaves as a current source with an I-V knee and maximum-power point, depends on temperature and illumination, and has no "9 V EMF".
- The battery is an ideal EMF plus R_int. The model has no state-of-charge, capacity, temperature or relaxation dynamics.
- **No battery charger.** The diode-OR means the battery is never charged in this model. A real EPS has a battery charge regulator (BCR) or MPPT stage.
- Loads are constant resistors. Real payload and OBC currents are dynamic, with switching ripple and inrush.
- The enable and fault commands are ideal sources.
- The LTspice models are behavioural/vendor models at 27 deg C. They do not include thermal shutdown, self-heating, radiation effects or tolerances.
- The current limiter is linear with no latch-off or timer, so it would overheat in a sustained short (see Engineering_Calculations.md section 3).
- The 47 k discharge resistors on each channel output are needed for the LTspice operating-point solution. They draw a negligible 0.15 mA.
