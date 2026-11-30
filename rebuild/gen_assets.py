"""Generate all three paper assets: architecture diagram, bar chart, pie chart."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np

os.makedirs("assets", exist_ok=True)

# ─────────────────────────────────────────────
# 1. ARCHITECTURE DIAGRAM
# ─────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(14, 3.2), dpi=200)
ax.set_xlim(0, 14)
ax.set_ylim(0, 3.2)
ax.axis("off")

# Node definitions: (label_lines, x_center, y_center, width, height, facecolor, edgecolor)
nodes = [
    (["User Input", "(RAG Query +", "Response)"],     0.75, 1.6, 1.2, 1.6, "#DCE8FA", "#3A6EA5"),
    (["Module 1", "Content", "Input"],                2.25, 1.6, 1.2, 1.6, "#DCE8FA", "#3A6EA5"),
    (["Module 2", "Claim", "Extraction"],             3.75, 1.6, 1.2, 1.6, "#DCE8FA", "#3A6EA5"),
    (["Module 3", "Semantic", "Understanding"],       5.35, 1.6, 1.3, 1.6, "#E3F1E3", "#3F8F51"),
    (["Vector DB", "(FAISS /", "ChromaDB)"],          7.05, 1.6, 1.3, 1.6, "#F5E9D0", "#B8860B"),
    (["Module 4", "Evidence", "Quality"],             8.75, 1.6, 1.3, 1.6, "#E3F1E3", "#3F8F51"),
    (["Verification", "(sim + NLI)"],                 10.3, 1.6, 1.2, 1.4, "#FBE3E3", "#B33A3A"),
    (["Module 5", "Hallucination", "Detection"],      11.8, 1.6, 1.2, 1.6, "#FBE3E3", "#B33A3A"),
    (["XAI +", "Provenance"],                         13.0, 2.35, 1.2, 1.0, "#EDE0F5", "#7A4FA3"),
    (["Auditing", "Dashboard"],                       13.0, 0.85, 1.2, 1.0, "#DCEFFA", "#2F6E8C"),
]

def draw_node(ax, lines, cx, cy, w, h, fc, ec):
    x0, y0 = cx - w/2, cy - h/2
    box = FancyBboxPatch((x0, y0), w, h, boxstyle="round,pad=0.05",
                         facecolor=fc, edgecolor=ec, linewidth=1.4)
    ax.add_patch(box)
    n = len(lines)
    for i, line in enumerate(lines):
        yt = cy + (n - 1) * 0.18 / 2 - i * 0.18
        ax.text(cx, yt, line, ha="center", va="center", fontsize=7.2,
                fontfamily="DejaVu Sans", color="#111111")

for (lines, cx, cy, w, h, fc, ec) in nodes:
    draw_node(ax, lines, cx, cy, w, h, fc, ec)

# Arrows between nodes (right edge of src → left edge of dst)
def arr(ax, x1, x2, y=1.6, label=""):
    ax.annotate("", xy=(x2, y), xytext=(x1, y),
                arrowprops=dict(arrowstyle="-|>", color="#444444", lw=1.2))
    if label:
        ax.text((x1+x2)/2, y + 0.17, label, ha="center", va="bottom",
                fontsize=6, color="#555555")

# Linear chain: Input→M1→M2→M3→VDB→M4→Verify→M5
arr(ax, 0.75+0.6,  2.25-0.6)   # Input→M1
arr(ax, 2.25+0.6,  3.75-0.6)   # M1→M2
arr(ax, 3.75+0.6,  5.35-0.65)  # M2→M3
arr(ax, 5.35+0.65, 7.05-0.65)  # M3→VDB
arr(ax, 7.05+0.65, 8.75-0.65)  # VDB→M4
arr(ax, 8.75+0.65, 10.3-0.6)   # M4→Verify
arr(ax, 10.3+0.6,  11.8-0.6)   # Verify→M5

# M5 → XAI (up-right) and M5 → Dashboard (down-right)
ax.annotate("", xy=(13.0-0.6, 2.35), xytext=(11.8+0.6, 1.6),
            arrowprops=dict(arrowstyle="-|>", color="#444444", lw=1.2))
ax.annotate("", xy=(13.0-0.6, 0.85), xytext=(11.8+0.6, 1.6),
            arrowprops=dict(arrowstyle="-|>", color="#444444", lw=1.2))

plt.tight_layout(pad=0.1)
plt.savefig("assets/architecture.png", bbox_inches="tight", dpi=200)
plt.close()
print("architecture.png done")

# ─────────────────────────────────────────────
# 2. BAR CHART – per-class F1
# ─────────────────────────────────────────────
labels = ["Supported", "Partially\nSupported", "Unsupported", "Contradicted"]
nli_base   = [0.83, 0.64, 0.74, 0.77]
ragchecker = [0.87, 0.71, 0.79, 0.81]
veriground = [0.91, 0.78, 0.85, 0.88]

x = np.arange(len(labels))
w = 0.25

fig, ax = plt.subplots(figsize=(6.5, 3.8), dpi=200)
ax.bar(x - w,   nli_base,   w, label="NLI-only baseline",  color="#B0B0B0")
ax.bar(x,       ragchecker, w, label="RAGChecker-style",    color="#7FA6D9")
ax.bar(x + w,   veriground, w, label="VeriGround",          color="#3A6EA5")

ax.set_xticks(x)
ax.set_xticklabels(labels, fontsize=9)
ax.set_ylabel("F1 Score", fontsize=9)
ax.set_ylim(0, 1.05)
ax.set_title("Per-class Verdict F1 on the Evaluation Benchmark", fontsize=10)
ax.legend(fontsize=8, loc="lower right")
ax.grid(axis="y", linestyle="--", alpha=0.4)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

for bars in [ax.containers[0], ax.containers[1], ax.containers[2]]:
    ax.bar_label(bars, fmt="%.2f", fontsize=6.5, padding=2)

plt.tight_layout()
plt.savefig("assets/bench_bar.png", bbox_inches="tight", dpi=200)
plt.close()
print("bench_bar.png done")

# ─────────────────────────────────────────────
# 3. PIE CHART – verdict distribution
# ─────────────────────────────────────────────
sizes  = [46, 19, 21, 14]
labels_pie = ["Supported\n(46%)", "Partially\nSupported (19%)",
              "Unsupported\n(21%)", "Contradicted\n(14%)"]
colors = ["#3F8F51", "#B8860B", "#B33A3A", "#7A4FA3"]

fig2, ax2 = plt.subplots(figsize=(5.2, 4.2), dpi=200)
wedges, texts, autotexts = ax2.pie(
    sizes, labels=labels_pie, colors=colors,
    autopct="%1.0f%%", pctdistance=0.75,
    wedgeprops={"edgecolor": "white", "linewidth": 1.8},
    textprops={"fontsize": 8.5}
)
for at in autotexts:
    at.set_fontsize(8)
ax2.set_title("Ground-truth Verdict Distribution\n(n = 420 claims)", fontsize=10)
plt.tight_layout()
plt.savefig("assets/verdict_pie.png", bbox_inches="tight", dpi=200)
plt.close()
print("verdict_pie.png done")
print("All assets generated.")
