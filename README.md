# Project 02: CubeSat Power Distribution Unit (PDU), v1

This is a beginner-level LTspice model of a CubeSat power distribution unit with these parts:
- **Sources:** a solar array and a 2S Li-ion battery, combined through a diode-OR onto an unregulated bus.
- **Payload channel:** switched and current-limited (about 1.1 A), feeding a 5 V LDO for the payload camera.
- **OBC channel:** always on and current-limited (about 0.53 A), feeding a 3.3 V LDO for the onboard computer.

Status (9 Dec 2026): **v1 complete and verified in simulation**. Start with `Documentation/Simulation_Report.md`.

## Folder map
| Folder | Contents |
|---|---|
| `Circuit/` | Editable LTspice schematics (`*.asc`): Transient, DCop, LoadSweep, BatterySweep, OBC_OvercurrentTest. Also the saved plot layout `CubeSat_PDU_Transient.plt` and `generate_schematics.py`, which regenerates all `.asc` files from one circuit definition. LTspice also writes its `.raw`/`.log`/`.net` output here. |
| `Results/` | LTspice GUI screenshots, waveform plots (PNG), CSV data exports, `results_summary.md`, `analyse_results.py` (post-processing) and `LTspice_output/` (copies of the `.raw`/`.log`/`.net` files). |
| `Documentation/` | `Simulation_Report.md`, `Circuit_Description.md`, `Component_List.csv`, `Engineering_Calculations.md`, `architecture_diagram.png` (+ `draw_architecture.py`). |

## How to re-run
1. Open any `Circuit/*.asc` in LTspice and press Run. For the transient, use Plot Settings > Open Plot Settings File > `CubeSat_PDU_Transient.plt` to restore the 3-pane plot.
2. Batch alternative: `LTspice.exe -b Circuit\CubeSat_PDU_<name>.asc`
3. `python Results\analyse_results.py` regenerates all CSVs, plots and `results_summary.md`.

## Progress log
- 2026-12-09: Created the project and designed the PDU. Built and netlist-checked the schematics. Ran DC op, transient, load sweep, battery sweep and the OBC short test, all converged. Fixed an operating-point convergence failure by adding 47 k channel discharge resistors. Ran the transient in the LTspice GUI and captured screenshots. Wrote the report.
- Next (v2, not started; waiting for Dhruv's go-ahead): latching eFuse protection, a battery charger/MPPT, a PV I-V model, buck regulators.
