# CubeSat PDU v1: engineering calculations

All "sim" values come from the LTspice runs in `../Circuit` (see `../Results/results_summary.md`).

## 1. Load budget (design targets)

| Load | Rail | Model | Current | Power |
|---|---|---|---|---|
| Payload (Earth-observation camera, imaging) | 5 V | R_PAY = 5 V / 0.4 A = **12.5 ohm** | 0.40 A | 2.00 W |
| Onboard computer | 3.3 V | R_OBC = 3.3 V / 0.15 A = **22 ohm** | 0.15 A | 0.495 W |
| **Total delivered to loads** | | | | **2.50 W** |

Sim: 0.400 A / 2.004 W and 0.150 A / 0.496 W.

## 2. Sources and bus

**Battery (2S Li-ion):** EMF 7.4 V nominal, usable range about 6.0 V to 8.4 V; R_BAT = 0.1 ohm (about 50 mohm per cell).

**Solar array (idealised):** 9 V EMF with R_SA = 2 ohm, so V_sa = 9 - 2 x I_sa.
At the nominal load the bus needs about 0.57 A, so V_sa = 9 - 1.15 = 7.85 V (sim 7.854 V).

**Diode-OR:** the bus is fed by whichever source is higher.
V_bus = V_sa - Vf(D_SA). With Vf about 0.31 V at 0.57 A for the MBRS340 model, V_bus = 7.54 V (sim 7.543 V).
In eclipse: V_bus = 7.4 - 0.1 x 0.57 - Vf = 7.34 - 0.31 = 7.03 V (sim 7.032 V).

**Battery sharing in sunlight:** the battery starts to conduct when V_sa - Vf_SA drops below V_bat - Vf_BAT, i.e. when the solar array sags to about 7.4 V. That happens at I_sa = (9 - 7.4) / 2 = 0.8 A. The load sweep confirms the battery starts helping at payload currents of about 0.6 A and above (bus current about 0.75 A).

## 3. Overcurrent protection (active current limit)

The PNP (Q1) turns on when the drop across R_SENSE reaches its base-emitter voltage, and it then pulls the P-MOSFET gate up so that M1 passes only the limit current.

I_limit = Vbe(on) / R_SENSE, with Vbe(on) about 0.6 to 0.65 V at the ~0.7 mA collector current set by R_G (7 V / 10 k).

| Channel | R_SENSE | Calculated limit | Simulated limit | Nominal current | Margin |
|---|---|---|---|---|---|
| Payload (CH1) | 0.56 ohm | 0.6/0.56 to 0.65/0.56 = 1.07 to 1.16 A | 1.08 to 1.13 A (channel input) | 0.40 A (+ LDO ground current) | about 2.7x |
| OBC (CH2) | 1.2 ohm | 0.50 to 0.54 A | 0.52 to 0.53 A | 0.15 A | about 3.5x |

Sense-resistor dissipation: CH1 nominal 0.4^2 x 0.56 = 0.09 W; in limit 1.13^2 x 0.56 = 0.71 W, so a 1 W (or larger) resistor is needed. CH2 in limit 0.53^2 x 1.2 = 0.34 W.

**MOSFET dissipation in a short circuit (the weak point of a linear limiter):**
P_M1 = (V_bus - I x R_SENSE - V_ch1_out) x I_limit, approximately (6.9 - 0.63 - 1.4) x 1.13 = about 5.5 W (sim 5.6 W average for a 1 ohm fault).
An SO-8 MOSFET cannot dissipate this for more than a short time, so a flight design needs a latch-off or timer (an eFuse or a hot-swap controller with a fault timer).

**Gate drive:** when ON, V_GS = -V_bus x R_GS / (R_GS + R_G) = -7.5 x 100k / 110k = -6.8 V, which is inside the FDS4685 rating of +-20 V. The 2N7002 is driven by 3.3 V logic (model Vth about 1.6 V).

## 4. Linear regulators (LT1529-5 and LT1529-3.3)

Regulator dissipation: P = (V_in - V_out) x I_out + V_in x I_ground.

| Rail | V_in (sunlit) | Calculation | Sim |
|---|---|---|---|
| 5 V | 7.32 V | (7.32 - 5.0) x 0.40 = 0.93 W, plus ground current | 1.04 W |
| 3.3 V | 7.36 V | (7.36 - 3.3) x 0.15 = 0.61 W, plus ground current | 0.65 W |

Ideal LDO efficiency = V_out / V_in: 5 / 7.32 = 68 % and 3.3 / 7.36 = 45 %.

**Dropout and minimum battery voltage (eclipse):** the 5 V LDO needs V_in >= 5 V + dropout. The battery DC sweep shows the 5 V rail stays within 0.5 % for a battery EMF >= 5.86 V and within 2 % for >= 5.74 V. Both are below the 6.0 V lower limit of a 2S Li-ion battery, so the rail is maintained across the usable battery range (in this idealised model).

**Capacitors:** C_OUT = 22 uF on each LDO output (LT1529 stability guidance), C_IN = 10 uF at each LDO input, C_BUS = 100 uF.

**Soft start:** when the payload switch closes, the limiter charges C_IN1 + C_OUT1 (32 uF) at about 1.15 A, so t is about C x V / I = 32 uF x 5 V / 1.15 A = 0.14 ms. The simulated 5 V rise to 95 % takes 0.24 ms and the inrush peak is 1.30 A. The current limiter also limits inrush.

## 5. Power consumption and efficiency

| Operating mode | P from bus | P to loads | Bus-to-load efficiency |
|---|---|---|---|
| Sunlit, payload ON | 4.32 W | 2.50 W | 57.8 % |
| Eclipse, payload ON | 4.03 W | 2.50 W | 62.0 % |
| Payload OFF (OBC only) | 1.32 W | 0.50 W | 37.6 % |
| Payload short-circuit (1 ohm) | 8.86 W | 0.58 W (+1.0 W in the fault) | n/a |

Loss breakdown (sunlit, payload ON): 5 V LDO 1.04 W, 3.3 V LDO 0.65 W, payload switch 0.10 W, OBC switch 0.03 W. That adds to 1.82 W, which matches P_bus - P_loads = 1.82 W (energy balance check).

Upstream of the bus, the solar source resistance and the diode also dissipate power: the source EMF delivers 5.16 W in total, so EMF-to-load efficiency is 48 %. Most of the loss is in the LDOs. Replacing them with buck converters (such as the converter from Project 01, about 92 % efficient) would cut the bus power from 4.3 W to about 2.8 W.

**Example orbit-average estimate** (illustrative assumptions, not a requirement): with a 95-minute orbit, the payload imaging for 10 minutes per orbit and the OBC always on, the average bus power is (4.32 x 10 + 1.32 x 85) / 95 = **1.64 W**.
