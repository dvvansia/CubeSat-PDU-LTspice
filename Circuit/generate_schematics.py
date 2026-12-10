"""Generate the CubeSat PDU LTspice schematics (.asc, native LTspice format).

All four schematics share exactly the same circuit; only the source settings and
simulation directives differ.  Run:  python generate_schematics.py
The generated .asc files are normal, fully editable LTspice schematics.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

# Pin offsets of the symbols used (from LTspice lib/sym/*.asy, rotation R0)
PINS = {
    "voltage": {"+": (0, 16), "-": (0, 96)},
    "res": {"A": (16, 16), "B": (16, 96)},
    "cap": {"A": (16, 0), "B": (16, 64)},
    "schottky": {"A": (16, 0), "K": (16, 64)},
    "pmos": {"D": (48, 0), "G": (0, 80), "S": (48, 96)},
    "nmos": {"D": (48, 0), "G": (0, 80), "S": (48, 96)},
    "pnp": {"C": (64, 0), "B": (0, 48), "E": (64, 96)},
    "sw": {"A": (0, 16), "B": (0, 96), "NC+": (-48, 80), "NC-": (-48, 32)},
    "PowerProducts\\LT1529-5": {"IN": (-144, -48), "SHDN": (-144, 48), "OUT": (144, -48),
                                 "SENSE": (144, 48), "GND": (0, 112)},
    "PowerProducts\\LT1529-3.3": {"IN": (-144, -48), "SHDN": (-144, 48), "OUT": (144, -48),
                                   "SENSE": (144, 48), "GND": (0, 112)},
}


def rot(p, r):
    x, y = p
    return {"R0": (x, y), "R90": (-y, x), "R180": (-x, -y), "R270": (y, -x),
            "M0": (-x, y)}[r]


class Sheet:
    def __init__(self):
        self.lines = []
        self.wires = []
        self.flags = []
        self.syms = []
        self.texts = []

    def sym(self, kind, x, y, r, name, value, extra=None):
        self.syms.append((kind, x, y, r, name, value, extra or []))
        return {k: (x + rot(p, r)[0], y + rot(p, r)[1]) for k, p in PINS[kind].items()}

    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            assert a[0] == b[0] or a[1] == b[1], (a, b)
            self.wires.append((a, b))

    def flag(self, p, net):
        self.flags.append((p, net))

    def gnd(self, p, stub=32):
        q = (p[0], p[1] + stub)
        self.wire(p, q)
        self.flag(q, "0")

    def text(self, x, y, s, size=2):
        self.texts.append((x, y, s, size))

    def render(self, w=2400, h=1700):
        out = ["Version 4", f"SHEET 1 {w} {h}"]
        for a, b in self.wires:
            out.append(f"WIRE {a[0]} {a[1]} {b[0]} {b[1]}")
        for p, n in self.flags:
            out.append(f"FLAG {p[0]} {p[1]} {n}")
        for kind, x, y, r, name, value, extra in self.syms:
            out.append(f"SYMBOL {kind} {x} {y} {r}")
            out.extend(extra)
            out.append(f"SYMATTR InstName {name}")
            if value is not None:
                out.append(f"SYMATTR Value {value}")
        for x, y, s, size in self.texts:
            out.append(f"TEXT {x} {y} Left {size} {s}")
        return "\n".join(out) + "\n"


RWIN = ["WINDOW 0 0 56 VBottom 2", "WINDOW 3 32 56 VTop 2"]  # labels for horizontal resistors


def channel(s, dy, tag, ldo, vout_net, enable, rsense, load_name, load_val, fault=False):
    """One protected distribution channel: current-limited P-MOS switch + LDO + load."""
    Y = -48 + dy
    X = 64                                          # horizontal offset of the whole channel
    s.flag((640 + X, Y), "vbus")
    rs = s.sym("res", 752 + X, Y - 16, "R90", f"R_SENSE{tag}", rsense, RWIN)
    s.wire((640 + X, Y), rs["B"])
    m = s.sym("pmos", 896 + X, Y - 48, "R90", f"M{tag}", "FDS4685")
    s.wire(rs["A"], (768 + X, Y))
    s.wire((768 + X, Y), m["S"])
    s.flag((768 + X, Y), f"src{tag}")
    q = s.sym("pnp", 704 + X, Y - 160, "M0", f"Q{tag}", "2N3906", ["WINDOW 0 -8 32 Left 2", "WINDOW 3 -8 64 Left 2"])
    s.wire(q["E"], (640 + X, Y))                    # emitter -> bus side of sense resistor
    s.wire(q["B"], (768 + X, q["B"][1]), (768 + X, Y))   # base -> MOSFET source side
    gate_line = q["C"][1]
    rgs = s.sym("res", 464 + X, gate_line - 16, "R0", f"R_GS{tag}", "100k",
                ["WINDOW 0 -56 40 Left 2", "WINDOW 3 -56 72 Left 2"])
    s.wire(rgs["A"], q["C"])
    s.wire(rgs["B"], (480 + X, Y), (640 + X, Y))
    s.wire(q["C"], (816 + X, gate_line))
    s.wire((816 + X, gate_line), m["G"])
    s.wire((816 + X, gate_line), (960 + X, gate_line))
    s.flag((960 + X, gate_line), f"g{tag}")
    rg = s.sym("res", 944 + X, gate_line - 112, "R0", f"R_G{tag}", "10k")
    s.wire(rg["B"], (960 + X, gate_line))
    if enable:
        n = s.sym("nmos", 1008 + X, rg["A"][1], "R180", "M_EN", "2N7002")
        s.flag(n["S"], "0")
        s.wire(n["G"], (1072 + X, n["G"][1]))
        s.flag((1072 + X, n["G"][1]), "en_pay")
        s.text(1104 + X, n["G"][1] + 48, ";Payload ENABLE from OBC (3.3 V logic)", 1)
    else:
        s.flag(rg["A"], "0")
        s.text(1056 + X, rg["A"][1] + 48, ";Always ON (gate tied low)", 1)
    # channel output -> LDO  (spread out for readability)
    cout_net = f"ch{tag}_out"
    s.wire(m["D"], (1008 + X, Y), (1104 + X, Y))
    rdis = s.sym("res", 992 + X, Y - 16, "R0", f"R_DIS{tag}", "47k")   # output discharge / DC path
    s.gnd(rdis["B"])
    cin = s.sym("cap", 1088 + X, Y, "R0", f"C_IN{tag}", "10u")
    s.gnd(cin["B"])
    s.wire((1104 + X, Y), (1184 + X, Y))
    u = s.sym(ldo, 1424 + X, Y + 48, "R0", f"U{tag}", None)
    s.wire((1184 + X, Y), (1232 + X, Y), u["IN"])
    s.flag((1232 + X, Y), cout_net)
    rsh = s.sym("res", 1168 + X, Y - 16, "R0", f"R_SHDN{tag}", "100k")
    s.wire(rsh["B"], (1184 + X, u["SHDN"][1]), u["SHDN"])
    s.gnd(u["GND"])
    xs = u["OUT"][0] + 48
    s.wire(u["SENSE"], (xs, u["SENSE"][1]), (xs, Y))
    s.wire(u["OUT"], (xs, Y), (xs + 96, Y))
    s.flag((xs + 96, Y), vout_net)
    co = s.sym("cap", xs + 80, Y, "R0", f"C_OUT{tag}", "22u", ["SYMATTR SpiceLine Rser=50m"])
    s.gnd(co["B"])
    rl = s.sym("res", xs + 208, Y - 16, "R0", load_name, load_val)
    s.wire((xs + 96, Y), rl["A"])
    s.gnd(rl["B"])
    if fault:
        sw = s.sym("sw", xs + 464, Y - 16, "R0", "S_FAULT", "SFAULT")
        s.wire(rl["A"], sw["A"])
        rf = s.sym("res", xs + 448, sw["B"][1] - 16, "R0", "R_FAULT", "1")
        s.gnd(rf["B"])
        s.wire(sw["NC+"], (sw["NC+"][0], sw["NC+"][1] + 64))
        s.flag((sw["NC+"][0], sw["NC+"][1] + 64), "fault_cmd")
        s.wire(sw["NC-"], (sw["NC-"][0] - 48, sw["NC-"][1]))
        s.flag((sw["NC-"][0] - 48, sw["NC-"][1]), "0")
        s.text(xs + 496, Y + 160, ";Test fault: 1 ohm short", 1)


def build(variant):
    s = Sheet()
    if variant == "tran":
        vsa = "PWL(0 9 30m 9 35m 0 70m 0 75m 9)"
        ven = "PWL(0 0 10m 0 10.01m 3.3 85m 3.3 85.01m 0)"
        vfault = "PWL(0 0 50m 0 50.01m 1 60m 1 60.01m 0)"
        vbat, rpay = "7.4", "12.5"
    elif variant == "op":
        vsa, ven, vfault, vbat, rpay = "9", "3.3", "0", "7.4", "12.5"
    elif variant == "load":
        vsa, ven, vfault, vbat, rpay = "{9*SUN}", "3.3", "0", "7.4", "{RPAY}"
    elif variant == "batt":
        vsa, ven, vfault, vbat, rpay = "0", "3.3", "0", "7.4", "12.5"
    elif variant == "obc":
        vsa, ven, vfault, vbat, rpay = "0", "3.3", "0", "7.4", "12.5"

    # ---------------- Power sources ----------------
    DWIN = ["WINDOW 0 -8 -40 VBottom 2", "WINDOW 3 40 -40 VTop 2"]
    s.text(16, -288, ";1. POWER SOURCES (solar array + battery, diode-OR)", 2)
    v = s.sym("voltage", 64, 0, "R0", "V_SA", vsa)
    s.gnd(v["-"])
    s.wire(v["+"], (64, -48))
    s.flag((64, -48), "sa_emf")
    r = s.sym("res", 208, -64, "R90", "R_SA", "2", RWIN)
    s.wire((64, -48), r["B"])
    s.wire(r["A"], (272, -48), (320, -48))
    s.flag((272, -48), "sa")
    d = s.sym("schottky", 320, -32, "R270", "D_SA", "MBRS340", DWIN)
    s.wire(d["K"], (464, -48))
    s.text(16, -240, ";Solar array: 9 V Thevenin source, 2 ohm", 1)

    v = s.sym("voltage", 64, 304, "R0", "V_BAT", vbat)
    s.gnd(v["-"])
    s.wire(v["+"], (64, 256))
    s.flag((64, 256), "bat_emf")
    r = s.sym("res", 208, 240, "R90", "R_BAT", "0.1", RWIN)
    s.wire((64, 256), r["B"])
    s.wire(r["A"], (272, 256), (320, 256))
    s.flag((272, 256), "bat")
    d = s.sym("schottky", 320, 272, "R270", "D_BAT", "MBRS340", DWIN)
    s.wire(d["K"], (464, 256))
    s.wire((464, 256), (464, -48))
    s.text(16, 480, ";Battery: 2S Li-ion, 7.4 V nominal, 0.1 ohm internal", 1)
    s.wire((464, -48), (560, -48))
    s.flag((464, -48), "vbus")
    c = s.sym("cap", 544, -48, "R0", "C_BUS", "100u", ["SYMATTR SpiceLine Rser=20m"])
    s.gnd(c["B"])

    # ---------------- Distribution channels ----------------
    s.text(560, -480, ";2. PAYLOAD CHANNEL: switched + current-limited (~1.15 A) -> 5 V LDO -> payload camera", 2)
    channel(s, 0, "1", r"PowerProducts\LT1529-5", "v5", True, "0.56", "R_PAY", rpay, fault=True)
    s.text(560, 272, ";3. OBC CHANNEL: always-on + current-limited (~0.54 A) -> 3.3 V LDO -> onboard computer", 2)
    channel(s, 640, "2", r"PowerProducts\LT1529-3.3", "v3v3", False, "1.2", "R_OBC", "{ROBC}" if variant == "obc" else "22")

    # ---------------- Test / control sources ----------------
    s.text(16, 640, ";4. TEST CONTROL SOURCES (idealised)", 2)
    v = s.sym("voltage", 64, 720, "R0", "V_EN", ven)
    s.wire(v["+"], (64, 704), (160, 704))
    s.flag((160, 704), "en_pay")
    s.gnd(v["-"])
    v = s.sym("voltage", 64, 912, "R0", "V_FAULT", vfault)
    s.wire(v["+"], (64, 896), (160, 896))
    s.flag((160, 896), "fault_cmd")
    s.gnd(v["-"])

    # ---------------- Directives ----------------
    dy = 1120
    s.text(16, dy, "!.model SFAULT SW(Ron=10m Roff=100Meg Vt=0.5 Vh=0)", 2)
    s.text(1000, dy, "!.options plotwinsize=0  ; no waveform compression (full-resolution data export)", 1)
    if variant == "tran":
        s.text(16, dy + 40, "!.tran 0 100m 0 10u", 2)
        meas = [
            ".meas TRAN Vbus_sun AVG V(vbus) FROM 20m TO 29m",
            ".meas TRAN V5_sun AVG V(v5) FROM 20m TO 29m",
            ".meas TRAN V33_sun AVG V(v3v3) FROM 20m TO 29m",
            ".meas TRAN Vbus_ecl AVG V(vbus) FROM 40m TO 49m",
            ".meas TRAN Vbat_ecl AVG V(bat) FROM 40m TO 49m",
            ".meas TRAN V5_ecl AVG V(v5) FROM 40m TO 49m",
            ".meas TRAN V33_ecl AVG V(v3v3) FROM 40m TO 49m",
            ".meas TRAN Ipay_sun AVG I(R_PAY) FROM 20m TO 29m",
            ".meas TRAN Iobc_sun AVG I(R_OBC) FROM 20m TO 29m",
            ".meas TRAN Pin_sun AVG -V(sa_emf)*I(V_SA)-V(bat_emf)*I(V_BAT) FROM 20m TO 29m",
            ".meas TRAN Pload_sun AVG V(v5)*I(R_PAY)+V(v3v3)*I(R_OBC) FROM 20m TO 29m",
            ".meas TRAN Eff_sun PARAM Pload_sun/Pin_sun",
            ".meas TRAN Iinrush_pay MAX -I(R_SENSE1) FROM 9m TO 15m",
            ".meas TRAN Ifault MAX -I(R_SENSE1) FROM 50m TO 60m",
            ".meas TRAN Ifault_avg AVG -I(R_SENSE1) FROM 52m TO 59m",
            ".meas TRAN V5_fault AVG V(v5) FROM 52m TO 59m",
            ".meas TRAN V33_min_fault MIN V(v3v3) FROM 50m TO 62m",
            ".meas TRAN V5_off AVG V(v5) FROM 92m TO 99m",
            ".meas TRAN V33_off AVG V(v3v3) FROM 92m TO 99m",
            ".meas TRAN V33_min_all MIN V(v3v3) FROM 1m TO 100m",
            ".meas TRAN V33_max_all MAX V(v3v3) FROM 1m TO 100m",
        ]
        for i, mline in enumerate(meas):
            s.text(16 + (i // 11) * 900, dy + 96 + (i % 11) * 32, "!" + mline, 1)
    elif variant == "op":
        s.text(16, dy + 40, "!.op", 2)
    elif variant == "load":
        s.text(16, dy + 40, "!.tran 0 5m 0 10u", 2)
        s.text(16, dy + 80, "!.step param RPAY list 1e9 50 25 16.67 12.5 8.333 6.25 5 4 2 1", 2)
        s.text(16, dy + 120, "!.step param SUN list 1 0", 2)
        meas = [
            ".meas TRAN V5 AVG V(v5) FROM 4m TO 5m",
            ".meas TRAN V33 AVG V(v3v3) FROM 4m TO 5m",
            ".meas TRAN Vbus AVG V(vbus) FROM 4m TO 5m",
            ".meas TRAN Vbat AVG V(bat) FROM 4m TO 5m",
            ".meas TRAN Ipay AVG I(R_PAY) FROM 4m TO 5m",
            ".meas TRAN Iobc AVG I(R_OBC) FROM 4m TO 5m",
            ".meas TRAN Isa AVG I(D_SA) FROM 4m TO 5m",
            ".meas TRAN Ibat AVG I(D_BAT) FROM 4m TO 5m",
            ".meas TRAN Ich1 AVG -I(R_SENSE1) FROM 4m TO 5m",
            ".meas TRAN Pin AVG -V(sa_emf)*I(V_SA)-V(bat_emf)*I(V_BAT) FROM 4m TO 5m",
            ".meas TRAN Pload AVG V(v5)*I(R_PAY)+V(v3v3)*I(R_OBC) FROM 4m TO 5m",
            ".meas TRAN PM1 AVG V(src1,ch1_out)*(-I(R_SENSE1)) FROM 4m TO 5m",
        ]
        for i, mline in enumerate(meas):
            s.text(16 + (i // 6) * 900, dy + 176 + (i % 6) * 32, "!" + mline, 1)
    elif variant == "obc":
        s.text(16, dy + 40, "!.tran 0 5m 0 10u", 2)
        s.text(16, dy + 80, "!.step param ROBC list 22 11 6.6 4.4 2 1 0.5", 2)
        s.text(16, dy + 120, ";OBC overload / short test in eclipse (battery only), payload ON at 0.4 A", 1)
        for i, mline in enumerate([".meas TRAN V33 AVG V(v3v3) FROM 4m TO 5m", ".meas TRAN Iobc AVG I(R_OBC) FROM 4m TO 5m",
                                   ".meas TRAN Ich2 AVG -I(R_SENSE2) FROM 4m TO 5m", ".meas TRAN V5 AVG V(v5) FROM 4m TO 5m",
                                   ".meas TRAN Vbus AVG V(vbus) FROM 4m TO 5m",
                                   ".meas TRAN PM2 AVG V(src2,ch2_out)*(-I(R_SENSE2)) FROM 4m TO 5m"]):
            s.text(16, dy + 176 + i * 32, "!" + mline, 1)
    elif variant == "batt":
        s.text(16, dy + 40, "!.dc V_BAT 5 8.4 0.02", 2)
        s.text(16, dy + 80, ";Eclipse case: solar = 0 V, payload enabled, battery swept 5.0 -> 8.4 V", 1)
    return s.render()


FILES = {
    "tran": "CubeSat_PDU_Transient.asc",
    "op": "CubeSat_PDU_DCop.asc",
    "load": "CubeSat_PDU_LoadSweep.asc",
    "batt": "CubeSat_PDU_BatterySweep.asc",
    "obc": "CubeSat_PDU_OBC_OvercurrentTest.asc",
}

if __name__ == "__main__":
    for k, fn in FILES.items():
        with open(os.path.join(HERE, fn), "w", newline="\r\n") as f:
            f.write(build(k))
        print("wrote", fn)
