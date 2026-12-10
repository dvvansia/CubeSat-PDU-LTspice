"""Post-process the LTspice results of the CubeSat PDU.

Reads the .raw / .log files written by LTspice in ../Circuit and produces, in this folder:
  * CSV exports of every analysis
  * waveform plots (PNG)
  * results_summary.md  (tables used by the simulation report)
Run:  python analyse_results.py
"""
import os
import re
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
CIR = os.path.join(HERE, "..", "Circuit")


def read_raw(path):
    data = open(path, "rb").read()
    marker = "Binary:\n".encode("utf-16-le")
    idx = data.find(marker)
    header = data[:idx].decode("utf-16-le")
    body = data[idx + len(marker):]
    npts = int(re.search(r"No\. Points:\s*(\d+)", header).group(1))
    names = [ln.split()[1] for ln in header.split("\nVariables:")[1].strip().splitlines()]
    dt = np.dtype([(names[0], "<f8")] + [(n, "<f4") for n in names[1:]])
    arr = np.frombuffer(body, dtype=dt, count=npts)
    out = {n: arr[n].astype(float) for n in names}
    out[names[0]] = np.abs(out[names[0]])
    return out


def tavg(t, y, t0, t1):
    tt = np.linspace(t0, t1, 2001)
    return np.trapezoid(np.interp(tt, t, y), tt) / (t1 - t0)


def save_csv(path, cols):
    keys = list(cols)
    arr = np.column_stack([cols[k] for k in keys])
    np.savetxt(path, arr, delimiter=",", header=",".join(keys), comments="", fmt="%.6g")


def ldo_power(d, u, nodes):
    # power absorbed by LDO subcircuit = sum(V(pin) * I(into pin)); pins 1..5 = OUT,SENSE,GND,SHDN,VIN
    return sum(d[f"V({n})"] * d[f"Ix({u}:{k})"] for k, n in enumerate(nodes, 1) if n != "0")


def derived(d):
    x = {}
    x["P_solar"] = d["V(sa)"] * d["I(D_SA)"]                     # delivered at array terminal
    x["P_battery"] = d["V(bat)"] * d["I(D_BAT)"]                 # delivered at battery terminal
    x["I_bus"] = d["I(D_SA)"] + d["I(D_BAT)"]
    x["P_bus"] = d["V(vbus)"] * x["I_bus"]
    x["P_payload"] = d["V(v5)"] * d["I(R_PAY)"]
    x["P_fault"] = d["V(v5)"] * d["I(R_FAULT)"] if "I(R_FAULT)" in d else 0 * d["V(v5)"]
    x["P_obc"] = d["V(v3v3)"] * d["I(R_OBC)"]
    x["P_loads"] = x["P_payload"] + x["P_obc"]
    x["I_ch1"] = -d["I(R_SENSE1)"]
    x["I_ch2"] = -d["I(R_SENSE2)"]
    x["P_ch1_switch"] = (d["V(vbus)"] - d["V(ch1_out)"]) * x["I_ch1"]
    x["P_ch2_switch"] = (d["V(vbus)"] - d["V(ch2_out)"]) * x["I_ch2"]
    x["P_ldo5"] = ldo_power(d, "u1", ["v5", "v5", "0", "n001", "ch1_out"])
    x["P_ldo33"] = ldo_power(d, "u2", ["v3v3", "v3v3", "0", "n002", "ch2_out"])
    return x


# ------------------------------------------------------------------ transient
tr = read_raw(os.path.join(CIR, "CubeSat_PDU_Transient.raw"))
t = tr["time"]
x = derived(tr)
ms = t * 1e3

save_csv(os.path.join(HERE, "transient_data.csv"), {
    "time_s": t, "V_solar_emf": tr["V(sa_emf)"], "V_solar": tr["V(sa)"], "V_battery": tr["V(bat)"],
    "V_bus": tr["V(vbus)"], "V_5V": tr["V(v5)"], "V_3V3": tr["V(v3v3)"], "V_ch1_out": tr["V(ch1_out)"],
    "V_ch2_out": tr["V(ch2_out)"], "EN_payload": tr["V(en_pay)"], "FAULT_cmd": tr["V(fault_cmd)"],
    "I_solar": tr["I(D_SA)"], "I_battery": tr["I(D_BAT)"], "I_payload_ch_in": x["I_ch1"],
    "I_obc_ch_in": x["I_ch2"], "I_payload_load": tr["I(R_PAY)"], "I_fault": tr["I(R_FAULT)"],
    "I_obc_load": tr["I(R_OBC)"], "P_bus": x["P_bus"], "P_payload": x["P_payload"],
    "P_obc": x["P_obc"], "P_loads": x["P_loads"]})

phases = [
    ("A", "Sunlit, payload OFF", 2e-3, 9e-3),
    ("B", "Sunlit, payload ON", 20e-3, 29e-3),
    ("C", "Eclipse, payload ON", 40e-3, 49e-3),
    ("D", "Eclipse, payload SHORT (1 ohm fault)", 52e-3, 59e-3),
    ("E", "Eclipse, fault cleared", 62e-3, 69e-3),
    ("F", "Sunlit again, payload ON", 78e-3, 84e-3),
    ("G", "Sunlit, payload DISCONNECTED", 90e-3, 99e-3),
]
rows = []
for tag, name, a, b in phases:
    r = {"tag": tag, "name": name, "window": f"{a*1e3:.0f}-{b*1e3:.0f} ms"}
    for k, s in [("V_solar", tr["V(sa)"]), ("V_bat", tr["V(bat)"]), ("V_bus", tr["V(vbus)"]),
                 ("V_5V", tr["V(v5)"]), ("V_3V3", tr["V(v3v3)"]), ("I_solar", tr["I(D_SA)"]),
                 ("I_bat", tr["I(D_BAT)"]), ("I_pay", tr["I(R_PAY)"]), ("I_fault", tr["I(R_FAULT)"]),
                 ("I_obc", tr["I(R_OBC)"]), ("I_ch1", x["I_ch1"]), ("I_ch2", x["I_ch2"]),
                 ("P_solar", x["P_solar"]), ("P_bat", x["P_battery"]), ("P_bus", x["P_bus"]),
                 ("P_pay", x["P_payload"]), ("P_fault", x["P_fault"]), ("P_obc", x["P_obc"]),
                 ("P_ch1sw", x["P_ch1_switch"]), ("P_ch2sw", x["P_ch2_switch"]),
                 ("P_ldo5", x["P_ldo5"]), ("P_ldo33", x["P_ldo33"])]:
        r[k] = tavg(t, s, a, b)
    r["P_loads"] = r["P_pay"] + r["P_obc"]
    r["eff"] = r["P_loads"] / r["P_bus"] if r["P_bus"] > 0 else float("nan")
    rows.append(r)

keys = [k for k in rows[0] if k not in ("tag", "name", "window")]
with open(os.path.join(HERE, "transient_phase_summary.csv"), "w") as f:
    f.write("phase,description,window," + ",".join(keys) + "\n")
    for r in rows:
        f.write(f"{r['tag']},{r['name']},{r['window']}," + ",".join(f"{r[k]:.5g}" for k in keys) + "\n")

# event metrics
m_en = (t >= 10e-3) & (t <= 15e-3)
inrush_pk = x["I_ch1"][m_en].max()
v5 = tr["V(v5)"]
t_on = t[(t > 10e-3) & (v5 >= 0.95 * 5.0)][0]
m_fault = (t >= 50e-3) & (t <= 60e-3)
fault_pk = x["I_ch1"][m_fault].max()
m_off = t >= 85e-3
t_v5_low = t[m_off & (v5 <= 0.5)][0]
v33_all = tr["V(v3v3)"][t > 1e-3]
v5_on = v5[((t > 16e-3) & (t < 50e-3)) | ((t > 66e-3) & (t < 85e-3))]
pm1 = (tr["V(src1)"] - tr["V(ch1_out)"]) * x["I_ch1"]
events = {
    "payload_inrush_peak_A": inrush_pk,
    "payload_5V_rise_time_to_95pct_ms": (t_on - 10e-3) * 1e3,
    "fault_current_peak_A": fault_pk,
    "fault_current_avg_A": tavg(t, x["I_ch1"], 52e-3, 59e-3),
    "fault_M1_dissipation_avg_W": tavg(t, pm1, 52e-3, 59e-3),
    "payload_5V_fall_to_0.5V_after_disable_ms": (t_v5_low - 85e-3) * 1e3,
    "v3v3_min_V": v33_all.min(), "v3v3_max_V": v33_all.max(),
    "v5_min_while_enabled_no_fault_V": v5_on.min(), "v5_max_while_enabled_no_fault_V": v5_on.max(),
    "vbus_min_V": tr["V(vbus)"][t > 1e-3].min(),
}

# ---------- plots
plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": 0.3})
shade = [(0, 10, "#eeeeee", "payload off"), (30, 75, "#dde6f5", "eclipse"),
         (50, 60, "#f7d7d7", "fault"), (85, 100, "#eeeeee", "payload off")]


def deco(ax):
    for a, b, c, _ in shade:
        ax.axvspan(a, b, color=c, zorder=0)


fig, axs = plt.subplots(4, 1, figsize=(10, 11), sharex=True)
ax = axs[0]; deco(ax)
ax.plot(ms, tr["V(sa_emf)"], "--", c="#c9a227", lw=1, label="Solar EMF (source)")
ax.plot(ms, tr["V(sa)"], c="#e0a800", label="Solar terminal V(sa)")
ax.plot(ms, tr["V(bat)"], c="#2e7d32", label="Battery terminal V(bat)")
ax.plot(ms, tr["V(vbus)"], c="k", label="Unregulated bus V(vbus)")
ax.set_ylabel("V"); ax.set_ylim(-0.5, 10); ax.legend(loc="lower left", ncol=2, fontsize=8)
ax.set_title("CubeSat PDU transient: sunlit -> payload ON -> eclipse -> payload short -> sun -> payload OFF")
ax = axs[1]; deco(ax)
ax.plot(ms, tr["V(v5)"], c="#c62828", label="5 V rail (payload)")
ax.plot(ms, tr["V(v3v3)"], c="#1565c0", label="3.3 V rail (OBC)")
ax.plot(ms, tr["V(en_pay)"], ":", c="gray", label="Payload ENABLE")
ax.set_ylabel("V"); ax.set_ylim(-0.3, 6); ax.legend(loc="lower left", ncol=3, fontsize=8)
ax = axs[2]; deco(ax)
ax.plot(ms, tr["I(R_PAY)"], c="#c62828", label="Payload load current")
ax.plot(ms, tr["I(R_FAULT)"], c="#8e24aa", label="Fault path current")
ax.plot(ms, x["I_ch1"], "--", c="#ef6c00", lw=1, label="Payload channel input (limiter)")
ax.plot(ms, tr["I(R_OBC)"], c="#1565c0", label="OBC load current")
ax.plot(ms, tr["I(D_SA)"], c="#e0a800", lw=1, label="Solar current")
ax.plot(ms, tr["I(D_BAT)"], c="#2e7d32", lw=1, label="Battery current")
ax.set_ylabel("A"); ax.set_ylim(-0.1, 1.5); ax.legend(loc="upper left", ncol=3, fontsize=8)
ax = axs[3]; deco(ax)
ax.plot(ms, x["P_bus"], c="k", label="Power drawn from bus")
ax.plot(ms, x["P_loads"], c="#6a1b9a", label="Power delivered to loads")
ax.plot(ms, x["P_payload"], c="#c62828", lw=1, label="Payload")
ax.plot(ms, x["P_obc"], c="#1565c0", lw=1, label="OBC")
ax.set_ylabel("W"); ax.set_xlabel("time (ms)"); ax.set_ylim(-0.2, 10); ax.legend(loc="upper left", ncol=4, fontsize=8)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "transient_overview.png"), dpi=150)
plt.close(fig)

fig, axs = plt.subplots(1, 3, figsize=(13, 4))
for ax, (a, b, title) in zip(axs, [(9.5, 12, "Payload enable (inrush, soft start)"),
                                  (49, 62, "Payload short-circuit 50-60 ms"),
                                  (84.5, 88, "Payload disconnection at 85 ms")]):
    m = (ms >= a) & (ms <= b)
    ax.plot(ms[m], tr["V(v5)"][m], c="#c62828", label="5 V rail")
    ax.plot(ms[m], tr["V(v3v3)"][m], c="#1565c0", label="3.3 V rail")
    ax.plot(ms[m], tr["V(vbus)"][m], c="k", lw=1, label="bus")
    ax2 = ax.twinx()
    ax2.plot(ms[m], x["I_ch1"][m], "--", c="#ef6c00", label="payload ch. current")
    ax2.set_ylabel("A"); ax2.set_ylim(-0.1, 1.6)
    ax.set_title(title); ax.set_xlabel("time (ms)"); ax.set_ylabel("V"); ax.set_ylim(-0.3, 9)
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=7, loc="lower right")
fig.tight_layout()
fig.savefig(os.path.join(HERE, "transient_events_zoom.png"), dpi=150)
plt.close(fig)

# ------------------------------------------------------------------ DC operating point
op = read_raw(os.path.join(CIR, "CubeSat_PDU_DCop.raw"))
opx = derived({k: v for k, v in op.items()})
with open(os.path.join(HERE, "dc_operating_point.csv"), "w") as f:
    f.write("quantity,value\n")
    for k, v in op.items():
        f.write(f"{k},{v[0]:.6g}\n")
    for k, v in opx.items():
        f.write(f"{k},{np.atleast_1d(v)[0]:.6g}\n")
opv = {k: float(np.atleast_1d(v)[0]) for k, v in {**op, **opx}.items()}

# ------------------------------------------------------------------ battery sweep
bs = read_raw(os.path.join(CIR, "CubeSat_PDU_BatterySweep.raw"))
vb = bs["V_BAT"]
bx = derived(bs)
save_csv(os.path.join(HERE, "battery_sweep.csv"), {
    "V_BAT_emf": vb, "V_battery": bs["V(bat)"], "V_bus": bs["V(vbus)"], "V_5V": bs["V(v5)"],
    "V_3V3": bs["V(v3v3)"], "I_battery": bs["I(D_BAT)"], "P_bus": bx["P_bus"], "P_loads": bx["P_loads"]})
ok5 = vb[np.abs(bs["V(v5)"] - 5.0) <= 0.05 * 5.0]
ok33 = vb[np.abs(bs["V(v3v3)"] - 3.3) <= 0.05 * 3.3]
# minimum battery EMF above which the rail stays in tolerance for all higher voltages
def min_ok(v, y, nom, tol=0.02):
    bad = vb[np.abs(y - nom) > tol * nom]
    return bad.max() + 0.02 if len(bad) else vb.min()
vmin5 = min_ok(vb, bs["V(v5)"], 5.0)
vmin33 = min_ok(vb, bs["V(v3v3)"], 3.3)
vmin5_05 = min_ok(vb, bs["V(v5)"], 5.0, 0.005)
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.plot(vb, bs["V(vbus)"], c="k", label="Bus")
ax.plot(vb, bs["V(v5)"], c="#c62828", label="5 V rail")
ax.plot(vb, bs["V(v3v3)"], c="#1565c0", label="3.3 V rail")
ax.axvspan(6.0, 8.4, color="#e8f5e9", zorder=0, label="2S Li-ion range 6.0-8.4 V")
ax.axvline(vmin5, ls=":", c="#c62828"); ax.text(vmin5 + 0.03, 1.0, f"5 V within 2% above\n{vmin5:.2f} V battery EMF", color="#c62828", fontsize=8)
ax.set_xlabel("Battery EMF V_BAT (V)  [eclipse: solar = 0 V, payload 0.4 A, OBC 0.15 A]")
ax.set_ylabel("V"); ax.set_title("DC sweep: rails vs battery voltage (battery-only operation)")
ax.legend(fontsize=8, loc="upper left")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "battery_sweep.png"), dpi=150); plt.close(fig)

# ------------------------------------------------------------------ load sweep (from .log)
log = open(os.path.join(CIR, "CubeSat_PDU_LoadSweep.log"), encoding="latin-1").read()
steps = re.findall(r"\.step rpay=([\d.e+]+) sun=(\d)", log)
meas = {}
for name, block in re.findall(r"Measurement: (\w+)\n.*?\n((?:\s+\d+\t.*\n)+)", log):
    meas[name] = [float(ln.split("\t")[1]) for ln in block.strip().splitlines()]
ls_rows = []
for i, (rp, sun) in enumerate(steps):
    r = {"R_payload_ohm": float(rp), "sun": int(sun)}
    for k, v in meas.items():
        r[k] = v[i]
    ls_rows.append(r)
lkeys = list(ls_rows[0])
with open(os.path.join(HERE, "load_sweep.csv"), "w") as f:
    f.write(",".join(lkeys) + "\n")
    for r in ls_rows:
        f.write(",".join(f"{r[k]:.6g}" for k in lkeys) + "\n")
fig, axs = plt.subplots(1, 2, figsize=(12, 4.5))
for sun, ls_, lab in [(1, "-", "sunlit"), (0, "--", "eclipse")]:
    rr = sorted([r for r in ls_rows if r["sun"] == sun], key=lambda r: r["ipay"])
    ip = [r["ipay"] for r in rr]
    demand = [5.0 / r["R_payload_ohm"] for r in rr]
    axs[0].plot(demand, [r["v5"] for r in rr], ls_, marker="o", c="#c62828", label=f"5 V rail ({lab})")
    axs[0].plot(demand, [r["v33"] for r in rr], ls_, marker="s", c="#1565c0", label=f"3.3 V rail ({lab})")
    axs[0].plot(demand, [r["vbus"] for r in rr], ls_, marker=".", c="k", label=f"bus ({lab})")
    axs[1].plot(demand, ip, ls_, marker="o", c="#c62828", label=f"payload current ({lab})")
    axs[1].plot(demand, [r["pin"] for r in rr], ls_, marker="^", c="#6d4c41", label=f"source power ({lab})")
    axs[1].plot(demand, [r["pload"] for r in rr], ls_, marker="v", c="#6a1b9a", label=f"load power ({lab})")
for ax in axs:
    ax.set_xscale("symlog", linthresh=0.1); ax.set_xlabel("Payload demand at 5 V = 5 V / R_PAY (A)")
axs[0].set_ylabel("V"); axs[0].set_title("Rail voltages vs payload load")
axs[1].set_ylabel("A  /  W"); axs[1].set_title("Payload current (limited ~1.1 A) and power")
axs[0].legend(fontsize=7); axs[1].legend(fontsize=7)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "load_sweep.png"), dpi=150); plt.close(fig)

# ------------------------------------------------------------------ summary markdown
L = ["# CubeSat PDU - simulation results summary", "",
     "Generated by analyse_results.py from the LTspice output files in ../Circuit.", "",
     "## DC operating point (sunlit, payload enabled, nominal loads)", "",
     "| Quantity | Value |", "|---|---|"]
for k, lab, u in [("V(sa_emf)", "Solar source EMF", "V"), ("V(sa)", "Solar terminal (input) voltage", "V"),
                  ("V(bat)", "Battery terminal voltage", "V"), ("V(vbus)", "Unregulated bus", "V"),
                  ("V(v5)", "5 V rail", "V"), ("V(v3v3)", "3.3 V rail", "V"),
                  ("I(D_SA)", "Solar current", "A"), ("I(D_BAT)", "Battery current", "A"),
                  ("I(R_PAY)", "Payload load current", "A"), ("I(R_OBC)", "OBC load current", "A"),
                  ("P_bus", "Power drawn from bus", "W"), ("P_payload", "Payload power", "W"),
                  ("P_obc", "OBC power", "W"), ("P_ch1_switch", "Payload channel switch loss", "W"),
                  ("P_ch2_switch", "OBC channel switch loss", "W"), ("P_ldo5", "5 V LDO dissipation", "W"),
                  ("P_ldo33", "3.3 V LDO dissipation", "W")]:
    L.append(f"| {lab} | {opv[k]:.4g} {u} |")
L += ["", "## Transient analysis - phase averages", "",
      "| Phase | Window | V solar | V bat | V bus | V 5V | V 3.3V | I solar | I bat | I payload | I fault | I OBC | P bus | P loads | Bus->load eff. |",
      "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in rows:
    L.append(f"| {r['tag']}: {r['name']} | {r['window']} | {r['V_solar']:.3f} | {r['V_bat']:.3f} | {r['V_bus']:.3f} | "
             f"{r['V_5V']:.3f} | {r['V_3V3']:.3f} | {r['I_solar']:.3f} | {r['I_bat']:.3f} | {r['I_pay']:.3f} | "
             f"{r['I_fault']:.3f} | {r['I_obc']:.3f} | {r['P_bus']:.3f} | {r['P_loads']:.3f} | {r['eff']*100:.1f} % |")
L += ["", "### Loss breakdown per phase (W)", "",
      "| Phase | Payload ch. switch | OBC ch. switch | 5 V LDO | 3.3 V LDO | Payload | Fault | OBC |", "|---|---|---|---|---|---|---|---|"]
for r in rows:
    L.append(f"| {r['tag']} | {r['P_ch1sw']:.3f} | {r['P_ch2sw']:.3f} | {r['P_ldo5']:.3f} | {r['P_ldo33']:.3f} | "
             f"{r['P_pay']:.3f} | {r['P_fault']:.3f} | {r['P_obc']:.3f} |")
L += ["", "### Event metrics", "", "| Metric | Value |", "|---|---|"]
for k, v in events.items():
    L.append(f"| {k} | {v:.4g} |")
L += ["", "## Battery DC sweep (eclipse, solar = 0 V)", "",
      f"* 5 V rail within 2 % for battery EMF >= {vmin5:.2f} V",
      f"* 5 V rail within 0.5 % for battery EMF >= {vmin5_05:.2f} V",
      f"* 3.3 V rail within 2 % for battery EMF >= {vmin33:.2f} V (lowest value swept)", ""]
L += ["## Load sweep (payload resistance stepped, sunlit and eclipse)", "",
      "| R_PAY (ohm) | Sun | Demand @5V (A) | V 5V | V 3.3V | V bus | V bat | I payload | I OBC | I solar | I bat | P sources (EMF) | P loads | M1 loss |",
      "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in sorted(ls_rows, key=lambda r: (-r["sun"], -r["R_payload_ohm"])):
    rp = "open" if r["R_payload_ohm"] > 1e6 else f"{r['R_payload_ohm']:g}"
    dem = 5.0 / r["R_payload_ohm"]
    L.append(f"| {rp} | {'sunlit' if r['sun'] else 'eclipse'} | {dem:.3g} | {r['v5']:.3f} | {r['v33']:.3f} | {r['vbus']:.3f} | "
             f"{r['vbat']:.3f} | {r['ipay']:.3f} | {r['iobc']:.3f} | {r['isa']:.3f} | {r['ibat']:.3f} | {r['pin']:.3f} | {r['pload']:.3f} | {r['pm1']:.3f} |")
open(os.path.join(HERE, "results_summary.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))
