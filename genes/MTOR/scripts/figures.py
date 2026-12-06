"""Figures for the MTOR dossier (static SVG for print)."""
import csv, json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from matplotlib.lines import Line2D

ROOT = pathlib.Path(__file__).resolve().parent.parent
D, F = ROOT / "data", ROOT / "fig"
F.mkdir(exist_ok=True)

# Reference palette (light) — validated: slots 1–3 pass all-pairs
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK2, MUTED = "#0b0b0b", "#52514e", "#898781"
GRID, AXIS, SURF = "#e1e0d9", "#c3c2b7", "#ffffff"
PT = 1 / 72  # inch per point

plt.rcParams.update({
    "font.family": "Inter", "font.size": 8.5, "text.color": INK, "axes.labelcolor": INK2,
    "xtick.color": MUTED, "ytick.color": INK2, "axes.edgecolor": AXIS, "axes.linewidth": 0.8,
    "xtick.major.size": 0, "ytick.major.size": 0, "xtick.major.pad": 4, "ytick.major.pad": 6,
    "svg.fonttype": "path", "figure.facecolor": SURF, "axes.facecolor": SURF,
    "savefig.facecolor": SURF, "axes.titleweight": "semibold",
})

def clean(ax, grid_axis="x"):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_visible(grid_axis != "x")
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)

def rbar(ax, x, h, w, color, r_pts=3):
    """Vertical bar with rounded data-end and square baseline (data coords)."""
    fig = ax.figure
    # convert ~r_pts points to data units in y
    y0, y1 = ax.get_ylim(); hpx = ax.get_window_extent().height
    ry = (r_pts / 72 * fig.dpi) / hpx * (y1 - y0)
    x0p, x1p = ax.get_xlim(); wpx = ax.get_window_extent().width
    rx = (r_pts / 72 * fig.dpi) / wpx * (x1p - x0p)
    ax.add_patch(FancyBboxPatch((x - w / 2, 0), w, h, boxstyle=f"round,pad=0,rounding_size={min(rx, w/2)}",
                                mutation_aspect=ry / rx if rx else 1, linewidth=0, facecolor=color))
    ax.add_patch(Rectangle((x - w / 2, 0), w, min(h, h * 0.5), linewidth=0, facecolor=color))

# ---------- Figure 2: lifespan effects by species ----------
drug = [r for r in csv.DictReader(open(D / "drugage/drugage.csv", encoding="utf-8", errors="replace"))
        if any(k in r["compound_name"].lower() for k in ("rapamycin", "everolimus", "torin"))]
og = json.load(open(D / "opengenes_mtor.json"))["researches"]["increaseLifespan"]
rows = []  # (row label, value, significant)
spmap = {"Caenorhabditis elegans": "Worm", "Drosophila melanogaster": "Fly", "Mus musculus": "Mouse"}
for r in drug:
    v = r["avg_lifespan_change_percent"]
    if v:
        rows.append((f"{spmap[r['species']]} · drug", float(v), r["avg_lifespan_significance"] == "S"))
for e in og:
    res = (e.get("interventionResultForLifespan") or "")
    if res != "increases lifespan":
        continue  # skip disease-model and null-annotated entries
    ex = e["interventions"]["experiment"]
    if any(x.get("drug") == "rapamycin" for x in ex):
        continue  # pharmacological entries already counted from DrugAge
    sp = e["modelOrganism"].split()[0]
    lab = {"roundworm": "Worm", "fly": "Fly", "mouse": "Mouse"}[sp]
    v = e.get("lifespanMedianChangePercent") or e.get("lifespanMeanChangePercent")
    if v is not None and len([x for x in ex if x.get("gene") == 220]) == len(ex):
        rows.append((f"{lab} · genetic", float(v), True))
order = ["Worm · genetic", "Worm · drug", "Fly · genetic", "Fly · drug", "Mouse · genetic", "Mouse · drug"]
fig, ax = plt.subplots(figsize=(6.6, 2.9), dpi=150)
for i, lab in enumerate(order):
    vals = [(v, s) for (l, v, s) in rows if l == lab]
    for j, (v, s) in enumerate(vals):
        jitter = ((j % 5) - 2) * 0.06
        if s:
            ax.scatter(v, i + jitter, s=34, color=BLUE, edgecolor=SURF, linewidth=1.4, zorder=3)
        else:
            ax.scatter(v, i + jitter, s=34, facecolor=SURF, edgecolor=MUTED, linewidth=1.2, zorder=3)
    if vals:
        med = sorted(v for v, _ in vals)[len(vals) // 2] if len(vals) % 2 else \
            sum(sorted(v for v, _ in vals)[len(vals)//2-1:len(vals)//2+1]) / 2
        ax.plot([med, med], [i - 0.32, i + 0.32], color=INK, linewidth=1.6, zorder=4, solid_capstyle="round")
        ax.text(116, i, f"n={len(vals)} · median {med:+.0f}%", va="center", ha="left", fontsize=7.6, color=INK2)
ax.set_yticks(range(len(order)), order)
ax.set_ylim(len(order) - 0.4, -0.6)
ax.set_xlim(-5, 115)
ax.axvline(0, color=AXIS, linewidth=0.8, zorder=1)
ax.set_xlabel("Lifespan change vs control (%)  ·  mean or median as reported")
clean(ax, "x")
leg = [Line2D([0], [0], marker="o", color="none", markerfacecolor=BLUE, markeredgecolor=SURF, markersize=6.5, label="Significant"),
       Line2D([0], [0], marker="o", color="none", markerfacecolor=SURF, markeredgecolor=MUTED, markersize=6, label="Not significant"),
       Line2D([0], [0], color=INK, linewidth=1.6, label="Median of experiments")]
ax.legend(handles=leg, loc="lower right", frameon=False, fontsize=7.6, ncol=3, bbox_to_anchor=(1.0, -0.42))
fig.subplots_adjust(left=0.15, right=0.80, top=0.97, bottom=0.27)
fig.savefig(F / "fig2_lifespan.svg")
plt.close(fig)
json.dump(rows, open(D / "fig2_rows.json", "w"))

# ---------- Figure 3: ITP dose-response (Miller et al. 2014) ----------
itp = [r for r in drug if r["pubmed_id"] == "24341993"]
dose = {"4.7 ppm food": 4.7, "14 ppm food": 14, "42 ppm food": 42}
fem = sorted((dose[r["dosage"]], float(r["avg_lifespan_change_percent"])) for r in itp if r["gender"] == "Female")
mal = sorted((dose[r["dosage"]], float(r["avg_lifespan_change_percent"])) for r in itp if r["gender"] == "Male")
fig, ax = plt.subplots(figsize=(3.3, 2.5), dpi=150)
for data, col, name in ((fem, BLUE, "Females"), (mal, ORANGE, "Males")):
    xs, ys = zip(*data)
    ax.plot(xs, ys, color=col, linewidth=2, solid_capstyle="round", solid_joinstyle="round", zorder=3)
    ax.scatter(xs, ys, s=30, color=col, edgecolor=SURF, linewidth=1.4, zorder=4)
    ax.text(xs[-1] * 1.12, ys[-1], f"{name} +{ys[-1]:.0f}%", va="center", fontsize=7.8, color=INK)
ax.set_xscale("log")
ax.set_xticks([4.7, 14, 42], ["4.7", "14", "42"])
ax.minorticks_off()
ax.set_xlim(3.8, 140)
ax.set_ylim(0, 30)
ax.set_yticks([0, 10, 20, 30], ["0%", "10%", "20%", "30%"])
ax.set_xlabel("Rapamycin in chow (ppm, log scale)")
ax.set_ylabel("Median lifespan change")
clean(ax, "y")
ax.spines["left"].set_visible(False)
ax.legend(handles=[Line2D([0], [0], color=BLUE, lw=2, label="Females"), Line2D([0], [0], color=ORANGE, lw=2, label="Males")],
          frameon=False, fontsize=7.6, loc="upper left")
fig.subplots_adjust(left=0.19, right=0.97, top=0.96, bottom=0.2)
fig.savefig(F / "fig3_itp_dose.svg")
plt.close(fig)

# ---------- Figure 4: GTEx expression strip ----------
g = json.load(open(D / "gtex_median_gtex_v8.json"))["data"]
vals = sorted((x["median"], x["tissueSiteDetailId"]) for x in g)
fig, ax = plt.subplots(figsize=(6.6, 1.35), dpi=150)
ax.scatter([v for v, _ in vals], [0] * len(vals), s=26, color=BLUE, edgecolor=SURF, linewidth=1.2, zorder=3, alpha=0.9)
lab = {"Whole_Blood": "Whole blood", "Liver": "Liver", "Brain_Cortex": "Brain cortex",
       "Muscle_Skeletal": "Skeletal muscle", "Testis": "Testis", "Ovary": "Ovary"}
ups = {"Whole_Blood": 1, "Liver": -1, "Brain_Cortex": 1, "Muscle_Skeletal": 1, "Testis": 1, "Ovary": -1}
has = {"Whole_Blood": "center", "Liver": "center", "Brain_Cortex": "right", "Muscle_Skeletal": "left",
       "Testis": "right", "Ovary": "center"}
for v, t in vals:
    if t in lab:
        dy = 0.55 * ups[t]
        ax.plot([v, v], [0.12 * ups[t], dy * 0.75], color=AXIS, linewidth=0.8, zorder=2)
        nudge = {"left": 0.15, "right": -0.15, "center": 0}[has[t]]
        ax.text(v + nudge, dy, f"{lab[t]} {v:.1f}", ha=has[t], va="center", fontsize=7.4, color=INK2)
ax.set_ylim(-0.9, 0.9)
ax.set_yticks([])
ax.set_xlim(0, 38)
ax.set_xlabel("MTOR median expression across 54 GTEx v8 tissues (TPM)")
clean(ax, "x")
ax.spines["bottom"].set_color(AXIS)
fig.subplots_adjust(left=0.03, right=0.98, top=0.98, bottom=0.33)
fig.savefig(F / "fig4_gtex.svg")
plt.close(fig)

# ---------- Figure 5: Phase 2b vs Phase 3 (endpoint lesson) ----------
groups = [("Phase 2b\n(lab-confirmed)", 28, 19, "p = 0.02"),
          ("Phase 3\n(symptoms only)", 25, 26, "p = 0.65")]
fig, ax = plt.subplots(figsize=(3.3, 2.5), dpi=150)
ax.set_xlim(-0.6, 1.6)
ax.set_ylim(0, 34)
fig.canvas.draw()
w = 0.26
for i, (name, plc, drugv, p) in enumerate(groups):
    rbar(ax, i - 0.15, plc, w, MUTED)
    rbar(ax, i + 0.15, drugv, w, BLUE)
    ax.text(i - 0.15, plc + 0.8, f"{plc}%", ha="center", va="bottom", fontsize=7.8, color=INK)
    ax.text(i + 0.15, drugv + 0.8, f"{drugv}%", ha="center", va="bottom", fontsize=7.8, color=INK)
    ax.text(i, 32.5, p, ha="center", fontsize=7.6, color=INK2)
ax.set_xticks([0, 1], [g[0] for g in groups])
ax.set_yticks([0, 10, 20, 30], ["0%", "10%", "20%", "30%"])
ax.set_ylabel("Participants with event")
clean(ax, "y")
ax.spines["left"].set_visible(False)
ax.legend(handles=[Rectangle((0, 0), 1, 1, color=MUTED, label="Placebo"), Rectangle((0, 0), 1, 1, color=BLUE, label="RTB101 10 mg daily")],
          frameon=False, fontsize=7.4, loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=2)
fig.subplots_adjust(left=0.17, right=0.98, top=0.97, bottom=0.31)
fig.savefig(F / "fig5_protector.svg")
plt.close(fig)

# ---------- Figure 6: timeline of aging-intent trials ----------
trials = json.load(open(ROOT / "curated" / "trials_curated.json"))
# Registry status is stale for the resTORbio phase 2b (results published: Mannick et al. 2021)
for t in trials:
    if t["nct"] == "NCT03373903":
        t["status"] = "COMPLETED"
def bucket(s):
    if s in ("COMPLETED",):
        return "Completed"
    if s in ("TERMINATED", "WITHDRAWN"):
        return "Stopped"
    return "Ongoing"
cols = {"Completed": BLUE, "Ongoing": AQUA, "Stopped": ORANGE}
ph_order = ["P3", "P2/P3", "P2", "P1/P2", "P1", "EP1", "NA"]
ph_lab = {"P3": "Phase 3", "P2/P3": "Phase 2/3", "P2": "Phase 2", "P1/P2": "Phase 1/2", "P1": "Phase 1", "EP1": "Early phase 1", "NA": "Not phased"}
fig, ax = plt.subplots(figsize=(6.6, 2.7), dpi=150)
import datetime as dt
seen = {}
for t in trials:
    y, m = (t["start"] + "-01-01").split("-")[:2]
    x = int(y) + (int(m) - 1) / 12
    lane = ph_order.index(t["phase"]) if t["phase"] in ph_order else len(ph_order) - 1
    k = (lane, round(x * 2) / 2)
    off = seen.get(k, 0); seen[k] = off + 1
    size = 18 + min(t["n"] or 0, 1100) / 1100 * 110
    ax.scatter(x, lane + (off * 0.18 - 0.09 if off else 0), s=size, color=cols[bucket(t["status"])],
               edgecolor=SURF, linewidth=1.2, zorder=3, alpha=0.95)
    if t["nct"] == "NCT04668352":
        ax.annotate("PROTECTOR 1 (n=1,024)\nmissed primary endpoint", (x, lane), xytext=(x - 6.4, lane + 0.55),
                    fontsize=7.2, color=INK2, arrowprops=dict(arrowstyle="-", color=AXIS, lw=0.8))
    if t["nct"] == "NCT04488601":
        ax.annotate("PEARL", (x, lane), xytext=(x + 0.9, lane + 0.62), fontsize=7.2, color=INK2,
                    arrowprops=dict(arrowstyle="-", color=AXIS, lw=0.8))
ax.set_yticks(range(len(ph_order)), [ph_lab[p] for p in ph_order])
ax.set_ylim(len(ph_order) - 0.4, -0.7)
ax.set_xlim(2008.5, 2027.3)
ax.set_xticks(range(2010, 2028, 2))
clean(ax, "x")
ax.legend(handles=[Line2D([0], [0], marker="o", color="none", markerfacecolor=cols[k], markeredgecolor=SURF, markersize=7, label=k)
                   for k in ("Completed", "Ongoing", "Stopped")] +
                  [Line2D([0], [0], marker="o", color="none", markerfacecolor=MUTED, markeredgecolor=SURF, markersize=10, label="Size = enrollment")],
          frameon=False, fontsize=7.4, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.12))
fig.subplots_adjust(left=0.14, right=0.98, top=0.97, bottom=0.2)
fig.savefig(F / "fig6_trials.svg")
plt.close(fig)
print("figures written:", sorted(p.name for p in F.glob("*.svg")))
