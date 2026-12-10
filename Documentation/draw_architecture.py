"""Draw the CubeSat PDU block diagram (architecture_diagram.png)."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
fig, ax = plt.subplots(figsize=(13, 6.2))
ax.set_xlim(0, 130); ax.set_ylim(0, 62); ax.axis("off")


def box(x, y, w, h, title, sub, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=fc, ec="#333", lw=1.2))
    ax.text(x + w / 2, y + h * 0.66, title, ha="center", va="center", fontsize=8.8, weight="bold")
    ax.text(x + w / 2, y + h * 0.30, sub, ha="center", va="center", fontsize=7.0)


def arrow(x0, y0, x1, y1, label="", c="#333"):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", lw=1.6, color=c))
    if label:
        ax.text((x0 + x1) / 2, (y0 + y1) / 2 + 1.2, label, ha="center", fontsize=7.5, color=c)


box(2, 40, 20, 12, "Solar array", "V_SA 9 V + R_SA 2 ohm\n(idealised Thevenin)", "#fff3c4")
box(2, 14, 20, 12, "Battery 2S Li-ion", "V_BAT 7.4 V + R_BAT 0.1 ohm\n(no charger modelled)", "#d9f2d9")
box(28, 40, 12, 12, "D_SA", "MBRS340\nSchottky", "#eeeeee")
box(28, 14, 12, 12, "D_BAT", "MBRS340\nSchottky", "#eeeeee")
box(46, 24, 14, 18, "Unregulated bus", "VBUS 6.9 - 8.4 V\nC_BUS 100 uF\n(diode-OR)", "#e3ecfa")
box(66, 38, 20, 14, "CH1 protected switch", "P-MOS FDS4685 + PNP limiter\nR_SENSE 0.56 ohm -> ~1.1 A\nENABLE from OBC", "#fde2e2")
box(66, 10, 20, 14, "CH2 protected switch", "P-MOS FDS4685 + PNP limiter\nR_SENSE 1.2 ohm -> ~0.53 A\nalways ON", "#fde2e2")
box(91, 38, 15, 14, "5 V LDO", "LT1529-5\nC_OUT 22 uF", "#ffe8cc")
box(91, 10, 15, 14, "3.3 V LDO", "LT1529-3.3\nC_OUT 22 uF", "#ffe8cc")
box(111, 38, 17, 14, "Payload (camera)", "R_PAY 12.5 ohm\n0.4 A / 2.0 W", "#f3e5f5")
box(111, 10, 17, 14, "Onboard computer", "R_OBC 22 ohm\n0.15 A / 0.5 W", "#f3e5f5")
arrow(22.8, 46, 27.6, 46); arrow(22.8, 20, 27.6, 20)
arrow(40.6, 46, 45.6, 37, "I_solar"); arrow(40.6, 20, 45.6, 29, "I_bat")
arrow(60.6, 37, 65.6, 45); arrow(60.6, 29, 65.6, 17)
arrow(86.6, 45, 90.6, 45); arrow(86.6, 17, 90.6, 17)
arrow(106.6, 45, 110.6, 45, "5V"); arrow(106.6, 17, 110.6, 17, "3V3")
ax.annotate("", xy=(76, 52.6), xytext=(119, 24.6), arrowprops=dict(arrowstyle="-|>", lw=1.1, ls="--", color="#1565c0",
            connectionstyle="arc3,rad=0.35"))
ax.text(104, 58, "EN_PAY (OBC GPIO, 3.3 V logic)", color="#1565c0", fontsize=8)
ax.text(65, 2.5, "Overcurrent protection = active current limit in each channel (linear limiting, no latch-off / timer in v1)",
        ha="center", fontsize=8, style="italic")
ax.text(65, 60.5, "CubeSat PDU v1 - power architecture (beginner model, not flight hardware)", ha="center", fontsize=12, weight="bold")
fig.savefig(os.path.join(HERE, "architecture_diagram.png"), dpi=160, bbox_inches="tight")
