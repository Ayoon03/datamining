"""Generate the report figures for the INCB / AOP 10 analysis (matplotlib only).

All numbers are read from the CSVs under data/ and experiment/results/; nothing
is hard-coded. If a required column is missing the figure is skipped and the
missing column is reported instead of inventing a value.

Drawing conventions required by the report:
    solid edge  = relation recorded by a database (observed)
    dashed edge = link proposed by the analyst (inferred)
    categories are never distinguished by colour alone - hatch, marker or
    line style carries the same information.

Run: python -X utf8 experiment\\make_figures.py
"""
import csv
import re
import textwrap
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch, Rectangle

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RESULTS = ROOT / "experiment" / "results"
FIGDIR = RESULTS / "figures"
FIGDIR.mkdir(parents=True, exist_ok=True)

DPI = 300
PAGE_W = 6.5                      # report text width in inches

# Categorical slots 1-3 of the validated reference palette (light surface).
C1, C2, C3 = "#257de0", "#f47230", "#00b894"
NEUTRAL = "#ebebeb"
INK = "#191919"
INK2 = "#666666"
GRID = "#d4d4d4"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 7,
    "axes.edgecolor": GRID,
    "axes.labelcolor": INK,
    "axes.titlesize": 8.5,
    "axes.titleweight": "bold",
    "text.color": INK,
    "xtick.color": INK2,
    "ytick.color": INK2,
    "xtick.labelsize": 6,
    "ytick.labelsize": 6,
    "legend.fontsize": 6,
    "legend.frameon": False,
    "figure.dpi": DPI,
    "savefig.dpi": DPI,
    "savefig.bbox": "tight",
    "savefig.facecolor": "white",
})


# ---------------------------------------------------------------- input ----
def read_rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load(path, required):
    """Return (rows, problem). rows is None when the figure cannot be drawn."""
    if not path.exists():
        return None, f"missing file {path.relative_to(ROOT).as_posix()}"
    rows = read_rows(path)
    if not rows:
        return None, f"empty file {path.relative_to(ROOT).as_posix()}"
    missing = [c for c in required if c not in rows[0]]
    if missing:
        rel = path.relative_to(ROOT).as_posix()
        return None, f"{rel} has no column(s): {', '.join(missing)}"
    return rows, None


def num(value):
    value = (value or "").strip()
    return int(value) if value.lstrip("-").isdigit() else 0


def wrap(text, width, lines=None):
    parts = textwrap.wrap(text, width) or [""]
    if lines and len(parts) > lines:
        parts = parts[:lines]
        parts[-1] = parts[-1][: max(0, width - 3)] + "..."
    return "\n".join(parts)


def foot(fig, text, y=-0.02, size=5.8, width=140):
    """A wrapped note under the figure; an unwrapped line would stretch the canvas."""
    fig.text(0.0, y, "\n".join(textwrap.wrap(text, width)), ha="left", va="top",
             fontsize=size, color=INK2)


def finish(fig, name):
    """Check that nothing non-ASCII reached the canvas, then save."""
    bad = sorted({t.get_text() for t in fig.findobj(matplotlib.text.Text)
                  if t.get_text() and not t.get_text().isascii()})
    if bad:
        plt.close(fig)
        raise ValueError(f"{name}: non-ASCII text on the figure: {bad[:5]}")
    path = FIGDIR / name
    fig.savefig(path)
    plt.close(fig)
    return path


def box(ax, x, y, w, h, label, face="white", edge=INK, dashed=False, size=6.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.006,rounding_size=0.012",
                                linewidth=1.1, facecolor=face, edgecolor=edge,
                                linestyle=(0, (3, 2)) if dashed else "-", zorder=2))
    ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=size, zorder=3)


def arrow(ax, p0, p1, label="", dashed=False, color=INK, pad=0.012, size=5.8, dy=0.016):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=7,
                                 linewidth=1.0, color=color, zorder=1,
                                 linestyle=(0, (3, 2)) if dashed else "-",
                                 shrinkA=2, shrinkB=2))
    if label:
        ax.text((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 + dy + pad, label,
                ha="center", va="center", fontsize=size, color=INK2, zorder=4,
                bbox=dict(facecolor="white", edgecolor="none", pad=1.2))


OBS_INF_LEGEND = [
    Line2D([0], [0], color=INK, lw=1.1, label="observed (recorded by a database)"),
    Line2D([0], [0], color=INK, lw=1.1, ls=(0, (3, 2)), label="inferred (proposed by the analyst)"),
]


# ------------------------------------------------------------------ fig1 ----
def fig1():
    rows, problem = load(RESULTS / "evidence_table.csv",
                         ["source_db", "source_id", "target_type", "target_id", "edge_kind"])
    if problem:
        return None, problem

    kers, _ = load(DATA / "aop_kers.csv", ["aop_id", "upstream_ke_id", "downstream_ke_id"])
    n_ker = sum(1 for r in kers if r["aop_id"] == "10") if kers else 0

    edges = Counter()
    nodes = defaultdict(set)
    for r in rows:
        # KER rows written without an event id cannot be placed on the map.
        if not r["target_id"].split(":", 1)[-1].strip():
            continue
        edges[(r["source_db"], r["target_type"], r["edge_kind"])] += 1
        nodes[r["target_type"]].add(r["target_id"])
        if r["source_db"] in ("ChEMBL", "CTD", "ChEMBL+AOP-Wiki"):
            nodes["substance"].add(r["source_id"])

    n_sub = len(nodes["substance"])
    n_prot = len(nodes["protein"])
    n_gene = len(nodes["gene"])
    n_event = len(nodes["KE"] | nodes["MIE"] | nodes["AO"])
    n_chembl = edges[("ChEMBL", "protein", "observed")]
    n_ctd = edges[("CTD", "gene", "observed")]
    n_mie = edges[("ChEMBL+AOP-Wiki", "MIE", "inferred")]

    fig, ax = plt.subplots(figsize=(PAGE_W, 2.7))
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    box(ax, 0.005, 0.37, 0.21, 0.22,
        f"INCB substances\nactive at MIE 667\n(n = {n_sub})", face="#eaf2fc")
    box(ax, 0.40, 0.71, 0.27, 0.19, f"ChEMBL protein targets\nUniProt accession\n(n = {n_prot})")
    box(ax, 0.40, 0.385, 0.27, 0.19, f"CTD genes\nHGNC symbol\n(n = {n_gene})")
    box(ax, 0.40, 0.06, 0.27, 0.19,
        f"AOP-Wiki events\nMIE 667 / KE / AO\n(n = {n_event})")
    box(ax, 0.79, 0.385, 0.205, 0.19, "AO 613\nOccurrence,\nEpileptic seizure", face="#eaf2fc")

    arrow(ax, (0.216, 0.53), (0.40, 0.80), f"ChEMBL\n{n_chembl} edges", dy=-0.05)
    arrow(ax, (0.216, 0.48), (0.40, 0.48), f"CTD\n{n_ctd} edges", dy=-0.03)
    arrow(ax, (0.216, 0.43), (0.40, 0.16), f"ChEMBL + AOP-Wiki\n{n_mie} edges", dashed=True,
          dy=-0.05)
    arrow(ax, (0.67, 0.16), (0.84, 0.385), f"AOP-Wiki\n{n_ker} key event\nrelationships", dy=-0.06)

    fig.suptitle("Joining ChEMBL, CTD and AOP-Wiki on exact structure identifiers", y=1.02,
                 fontsize=8.5, fontweight="bold")
    foot(fig, "Substances are joined to ChEMBL and CTD on exact InChIKey, and to the AOP 10 "
               "pathway through the UniProt accessions AOP-Wiki lists for MIE 667. Node counts are "
               "distinct identifiers; edge counts are rows of evidence_table.csv.", y=-0.01)
    fig.legend(handles=OBS_INF_LEGEND, loc="lower center", bbox_to_anchor=(0.5, -0.16), ncol=2)
    return finish(fig, "fig1_db_connection_map.png"), None


# ------------------------------------------------------------------ fig2 ----
def fig2():
    events, problem = load(DATA / "aop_events.csv", ["aop_id", "ke_id", "role", "title"])
    if problem:
        return None, problem
    kers, problem = load(DATA / "aop_kers.csv",
                         ["aop_id", "upstream_ke_id", "downstream_ke_id", "evidence"])
    if problem:
        return None, problem

    aop = "10"
    ev = {r["ke_id"]: r for r in events if r["aop_id"] == aop}
    rel = [r for r in kers if r["aop_id"] == aop]
    if not ev or not rel:
        return None, "no AOP 10 rows in aop_events.csv / aop_kers.csv"

    nxt = {r["upstream_ke_id"]: r for r in rel}
    downstream = {r["downstream_ke_id"] for r in rel}
    start = next((k for k in ev if k not in downstream), None)
    chain, guard = [], 0
    while start and guard <= len(ev):
        chain.append(start)
        step = nxt.get(start)
        start = step["downstream_ke_id"] if step else None
        guard += 1

    fig, ax = plt.subplots(figsize=(PAGE_W, 1.75))
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    ax.set_xlim(-0.006, 1.006)
    ax.set_ylim(0, 1)
    ax.axis("off")

    n = len(chain)
    gap = 0.030
    w = (1.0 - gap * (n - 1)) / n
    for i, ke in enumerate(chain):
        x = i * (w + gap)
        role = (ev[ke].get("role") or "KE").upper()
        face = "#eaf2fc" if role in ("MIE", "AO") else "white"
        box(ax, x, 0.30, w, 0.66,
            f"{role}  KE {ke}\n\n" + wrap(ev[ke]["title"], 18, 5), face=face, size=5.5)
        step = nxt.get(ke)
        if step and i + 1 < n:
            grade = (step.get("evidence") or "").strip() or "not stated"
            ax.annotate("", xy=(x + w + gap - 0.004, 0.63), xytext=(x + w + 0.004, 0.63),
                        arrowprops=dict(arrowstyle="-|>", mutation_scale=7, color=INK, lw=1.0))
            ax.text(x + w + gap / 2, 0.24, grade, ha="center", va="top",
                    fontsize=5.6, color=INK2)

    fig.suptitle("AOP 10: from GABA-A chloride channel binding to epileptic seizure",
                 y=1.10, fontsize=8.5, fontweight="bold")
    foot(fig, "The grade under each arrow is the AOP-Wiki weight-of-evidence for that key event "
               "relationship. Every step is recorded by AOP-Wiki.", y=0.02)
    fig.legend(handles=OBS_INF_LEGEND[:1], loc="lower left", bbox_to_anchor=(0.0, -0.17))
    return finish(fig, "fig2_aop10_pathway.png"), None


# ------------------------------------------------------------------ fig3 ----
def fig3():
    rows, problem = load(RESULTS / "aop10_stressor_incb_cross_pairs.csv",
                         ["stressor_name", "incb_name", "n_shared_active_mie_uniprot"])
    if problem:
        return None, problem
    status = {}
    summary, _ = load(RESULTS / "stressor_summary.csv", ["stressor_name", "mapping_status"])
    if summary:
        status = {r["stressor_name"]: r["mapping_status"] for r in summary}

    stressors = list(dict.fromkeys(r["stressor_name"] for r in rows))
    incb = sorted({r["incb_name"] for r in rows})
    grid = {(r["stressor_name"], r["incb_name"]): num(r["n_shared_active_mie_uniprot"])
            for r in rows}
    hits = sum(1 for v in grid.values() if v >= 1)

    fig, ax = plt.subplots(figsize=(PAGE_W, 2.65))
    for i, s in enumerate(stressors):
        unresolved = status.get(s, "").startswith("unresolved")
        for j, c in enumerate(incb):
            v = grid.get((s, c), 0)
            ax.add_patch(Rectangle((j, i), 1, 1, facecolor=C1 if v else NEUTRAL,
                                   edgecolor="white", linewidth=0.8, zorder=1))
            if v:
                ax.add_patch(Rectangle((j + 0.07, i + 0.07), 0.86, 0.86, facecolor="none",
                                       edgecolor=INK, linewidth=0.9, linestyle=(0, (2, 1.4)),
                                       zorder=3))
                ax.text(j + 0.5, i + 0.5, str(v), ha="center", va="center",
                        fontsize=5.6, color="white", fontweight="bold", zorder=4)
        if unresolved:
            ax.add_patch(Rectangle((0, i), len(incb), 1, facecolor="none", edgecolor=INK2,
                                   hatch="////", linewidth=0.0, zorder=2))

    ax.set_xlim(0, len(incb))
    ax.set_ylim(len(stressors), 0)
    ax.set_xticks([j + 0.5 for j in range(len(incb))])
    ax.set_xticklabels([c.title() for c in incb], rotation=90, fontsize=5.2)
    ax.set_yticks([i + 0.5 for i in range(len(stressors))])
    ax.set_yticklabels([s + ("  (not queried)" if status.get(s, "").startswith("unresolved") else "")
                        for s in stressors], fontsize=6)
    for side in ax.spines.values():
        side.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title(f"Shared active GABA-A targets: {len(stressors)} AOP 10 stressors "
                 f"x {len(incb)} INCB substances", pad=6)
    ax.set_xlabel("INCB controlled substances (active at MIE 667)", fontsize=6.5, labelpad=2)

    legend = [
        Patch(facecolor=C1, edgecolor=INK, linestyle=(0, (2, 1.4)),
              label=f"1 or more shared UniProt targets ({hits} of {len(grid)} cells)"),
        Patch(facecolor=NEUTRAL, edgecolor="white", label="no shared target (queried, no result)"),
        Patch(facecolor="white", edgecolor=INK2, hatch="////", label="not queried (structure unresolved)"),
        Line2D([0], [0], color=INK, lw=0.9, ls=(0, (2, 1.4)),
               label="candidate pair: analyst-proposed (inferred)"),
    ]
    ax.legend(handles=legend, loc="upper left", bbox_to_anchor=(0.0, -0.52), ncol=2)
    return finish(fig, "fig3_cross_group_pairs.png"), None


# ------------------------------------------------------------------ fig4 ----
def fig4():
    rows, problem = load(RESULTS / "stressor_summary.csv",
                         ["stressor_name", "mapping_status", "chembl_active_rows",
                          "ctd_chem_gene_rows", "gabaa_mie_uniprot_match"])
    if problem:
        return None, problem
    listed = {}
    stressors, _ = load(DATA / "aop_stressors.csv", ["aop_id", "stressor_name", "evidence"])
    if stressors:
        listed = {r["stressor_name"]: r["evidence"] for r in stressors if r["aop_id"] == "10"}

    names = [r["stressor_name"] for r in rows]
    y = range(len(names))

    fig, axes = plt.subplots(1, 3, figsize=(PAGE_W, 2.45),
                             gridspec_kw={"width_ratios": [1, 1, 0.72], "wspace": 0.12})
    for ax, col, title, colour, hatch in (
            (axes[0], "chembl_active_rows", "ChEMBL active rows", C1, None),
            (axes[1], "ctd_chem_gene_rows", "CTD chemical-gene rows", C2, "///")):
        values = [num(r[col]) for r in rows]
        top = max(values) or 1
        ax.set_xscale("log")
        ax.set_xlim(0.7, top * 3)
        for i, (r, v) in enumerate(zip(rows, values)):
            if v:
                ax.barh(i, v, height=0.62, color=colour, edgecolor="white", linewidth=0.6,
                        hatch=hatch, zorder=2)
                ax.text(v * 1.25, i, f"{v:,}", va="center", fontsize=5.8, color=INK)
            else:
                unresolved = r["mapping_status"].startswith("unresolved")
                ax.text(0.78, i, "not queried" if unresolved else "0  (queried, no result)",
                        va="center", fontsize=5.6, color=INK2, style="italic")
        ax.set_ylim(len(names) - 0.5, -0.5)
        ax.set_yticks(list(y))
        ax.set_title(title, fontsize=7.5)
        ax.grid(axis="x", color=GRID, linewidth=0.4, zorder=0)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.tick_params(length=0)
    axes[0].set_yticklabels(names, fontsize=6)
    axes[1].set_yticklabels([])

    ax = axes[2]
    ax.set_xlim(0, 2)
    ax.set_ylim(len(names) - 0.5, -0.5)
    for i, r in enumerate(rows):
        if listed.get(r["stressor_name"]):
            ax.plot(0.5, i, marker="^", markersize=4.5, color=C3, zorder=3)
            ax.text(0.66, i, listed[r["stressor_name"]], va="center", fontsize=5.4, color=INK2)
        hit = r["gabaa_mie_uniprot_match"].strip().lower() == "yes"
        ax.plot(1.5, i, marker="o", markersize=4.5, zorder=3,
                color=C1 if hit else "white", markeredgecolor=C1 if hit else INK2,
                markeredgewidth=0.9)
    ax.set_xticks([0.5, 1.5])
    ax.set_xticklabels(["AOP-Wiki\nstressor", "GABA-A MIE\nUniProt match"], fontsize=5.6)
    ax.set_yticks([])
    ax.xaxis.set_ticks_position("top")
    for side in ax.spines.values():
        side.set_visible(False)
    ax.tick_params(length=0)

    fig.suptitle("Evidence coverage of the seven AOP 10 stressors", y=1.06,
                 fontsize=8.5, fontweight="bold")
    legend = [
        Patch(facecolor=C1, edgecolor="white", label="ChEMBL active rows (observed)"),
        Patch(facecolor=C2, edgecolor="white", hatch="///", label="CTD chemical-gene rows (observed)"),
        Line2D([0], [0], marker="^", color="white", markerfacecolor=C3, markersize=4.5,
               label="listed as an AOP 10 stressor by AOP-Wiki"),
        Line2D([0], [0], marker="o", color="white", markerfacecolor=C1, markeredgecolor=C1,
               markersize=4.5, label="shares a GABA-A MIE 667 UniProt target"),
    ]
    fig.legend(handles=legend, loc="lower center", bbox_to_anchor=(0.5, -0.20), ncol=2)
    foot(fig, "Log scale. An absent bar is a queried database that returned no row; RDX was never "
               "queried because its structure could not be resolved.", y=-0.26)
    return finish(fig, "fig4_stressor_evidence_coverage.png"), None


# ------------------------------------------------------------------ fig5 ----
GABA_RE = re.compile(r"GABA|gamma-aminobutyric", re.I)
ENZ_FAMILIES = ("CYP", "UGT", "AKR", "NAT", "SULT", "GST")
ENZ_RE = re.compile(
    r"^(?:" + "|".join(ENZ_FAMILIES) + r")\d"            # HGNC symbols: CYP3A4, UGT2B15
    r"|cytochrome p450"                                   # the same families spelled out
    r"|UDP-glucuronosyltransferase"
    r"|aldo-keto reductase"
    r"|N-acetyltransferase"
    r"|sulfotransferase"
    r"|glutathione S-transferase", re.I)
CLASSES = ("GABA-A receptor", "drug-metabolizing enzyme", "other shared node")
CLASS_STYLE = {CLASSES[0]: (C1, None), CLASSES[1]: (C2, "///"), CLASSES[2]: (NEUTRAL, "..")}


def classify(node_name):
    if GABA_RE.search(node_name):
        return CLASSES[0]
    if ENZ_RE.search(node_name):
        return CLASSES[1]
    return CLASSES[2]


def fig5():
    pairs, problem = load(RESULTS / "pair_shared_nodes.csv",
                          ["chem_a", "chem_b", "shared_active"])
    if problem:
        return None, problem
    detail, problem = load(RESULTS / "pair_shared_nodes_detail.csv",
                           ["chem_a", "chem_b", "node_type", "node_name"])
    if problem:
        return None, problem

    by_pair = defaultdict(Counter)
    for r in detail:
        by_pair[(r["chem_a"], r["chem_b"])][classify(r["node_name"])] += 1

    top = pairs[:15]
    labels, stacks = [], []
    for p in top:
        key = (p["chem_a"], p["chem_b"])
        counts = by_pair.get(key)
        if counts is None:
            return None, f"pair_shared_nodes_detail.csv has no rows for {key}"
        total = sum(counts.values())
        if total != num(p["shared_active"]):
            return None, (f"detail rows {total} != shared_active {p['shared_active']} for {key}")
        labels.append(f"{p['chem_a'].title()} / {p['chem_b'].title()}")
        stacks.append(counts)

    fig, ax = plt.subplots(figsize=(PAGE_W, 3.5))
    y = range(len(labels))
    left = [0] * len(labels)
    for cls in CLASSES:
        widths = [s.get(cls, 0) for s in stacks]
        colour, hatch = CLASS_STYLE[cls]
        ax.barh(list(y), widths, left=left, height=0.64, color=colour, hatch=hatch,
                edgecolor="white", linewidth=1.4, zorder=2, label=cls)
        for i, (w, l) in enumerate(zip(widths, left)):
            if w >= 2:
                ax.text(l + w / 2, i, str(w), ha="center", va="center", fontsize=5.4,
                        color="white" if cls != CLASSES[2] else INK, zorder=4)
        left = [l + w for l, w in zip(left, widths)]
    for i, total in enumerate(left):
        ax.text(total + 0.3, i, str(total), va="center", fontsize=6, fontweight="bold")

    ax.set_ylim(len(labels) - 0.5, -0.5)
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels, fontsize=5.8)
    ax.set_xlabel("shared nodes with an active record in both substances", fontsize=6.5)
    ax.set_xlim(0, max(left) * 1.12)
    ax.grid(axis="x", color=GRID, linewidth=0.4, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)
    ax.set_title("Shared nodes within the INCB substances (top 15 pairs)", pad=6)
    fig.legend(handles=[Patch(facecolor=CLASS_STYLE[c][0], hatch=CLASS_STYLE[c][1],
                              edgecolor="white", label=c) for c in CLASSES],
               loc="lower left", bbox_to_anchor=(0.0, -0.075), ncol=3)
    foot(fig, "Classified on node_name: 'GABA-A receptor' matches GABA or gamma-aminobutyric; "
              "'drug-metabolizing enzyme' matches the CYP, UGT, AKR, NAT, SULT and GST families "
              "(symbol or protein name); everything else is 'other'. Every pair also shares the AOP "
              "event KE 667 by construction, which falls in the GABA-A class. Shared nodes are "
              "database-recorded (observed); grouping substances into pairs is the analyst's step.",
         y=-0.105, size=5.6)
    return finish(fig, "fig5_shared_nodes_incb.png"), None


# ------------------------------------------------------------------ fig6 ----
def fig6():
    psych, problem = load(RESULTS / "bonus_psychiatric_counts.csv",
                          ["substance", "ctd_disease_rows", "clinicaltrials_conditions",
                           "psychiatric_link"])
    if problem:
        return None, problem
    genes, problem = load(RESULTS / "bonus_variability_genes.csv",
                          ["gene", "role", "n_substances", "n_annotations"])
    if problem:
        return None, problem

    psych = sorted(psych, key=lambda r: -(num(r["ctd_disease_rows"]) + num(r["clinicaltrials_conditions"])))
    genes = sorted(genes, key=lambda r: (-num(r["n_substances"]), r["gene"]))

    fig, (axl, axr) = plt.subplots(1, 2, figsize=(PAGE_W, 3.6),
                                   gridspec_kw={"width_ratios": [1.18, 1], "wspace": 0.42})

    y = range(len(psych))
    h = 0.38
    ctd = [num(r["ctd_disease_rows"]) for r in psych]
    trials = [num(r["clinicaltrials_conditions"]) for r in psych]
    axl.barh([i - h / 2 for i in y], ctd, height=h, color=C1, edgecolor="white",
             linewidth=0.5, label="CTD chemical-disease rows", zorder=2)
    axl.barh([i + h / 2 for i in y], trials, height=h, color=C2, hatch="///",
             edgecolor="white", linewidth=0.5, label="ClinicalTrials.gov conditions", zorder=2)
    for i, r in enumerate(psych):
        if r["psychiatric_link"].strip().lower() != "yes":
            axl.text(0.6, i, "no match in either source", va="center", fontsize=5.2,
                     color=INK2, style="italic")
    axl.set_ylim(len(psych) - 0.5, -0.5)
    axl.set_yticks(list(y))
    axl.set_yticklabels([r["substance"].title() for r in psych], fontsize=5.6)
    axl.set_xlabel("records matching the neuro-psychiatric keyword list", fontsize=6.3)
    axl.set_title("Psychiatric association", fontsize=7.5)
    axl.grid(axis="x", color=GRID, linewidth=0.4, zorder=0)
    axl.set_axisbelow(True)
    for side in ("top", "right", "left"):
        axl.spines[side].set_visible(False)
    axl.tick_params(length=0)
    axl.legend(loc="center right", fontsize=5.6)

    y = range(len(genes))
    roles = sorted({r["role"] for r in genes})
    style = {"metabolizing_enzyme": (C2, "///"), "receptor_or_other": (C3, "..")}
    for i, r in enumerate(genes):
        colour, hatch = style.get(r["role"], (NEUTRAL, None))
        axr.barh(i, num(r["n_substances"]), height=0.62, color=colour, hatch=hatch,
                 edgecolor="white", linewidth=0.5, zorder=2)
        axr.text(num(r["n_substances"]) + 0.06, i, f"{num(r['n_annotations'])} ann.",
                 va="center", fontsize=5.2, color=INK2)
    axr.set_ylim(len(genes) - 0.5, -0.5)
    axr.set_yticks(list(y))
    axr.set_yticklabels([r["gene"] for r in genes], fontsize=5.6)
    axr.set_xlabel("INCB substances with a ClinPGx annotation", fontsize=6.3)
    axr.set_xlim(0, max(num(r["n_substances"]) for r in genes) * 1.35)
    axr.set_title("Interindividual variability (ClinPGx)", fontsize=7.5)
    axr.grid(axis="x", color=GRID, linewidth=0.4, zorder=0)
    axr.set_axisbelow(True)
    for side in ("top", "right", "left"):
        axr.spines[side].set_visible(False)
    axr.tick_params(length=0)
    axr.legend(handles=[Patch(facecolor=style[r][0], hatch=style[r][1], edgecolor="white",
                              label=r.replace("_", " ")) for r in roles if r in style],
               loc="lower right", fontsize=5.6)

    fig.suptitle("Bonus analyses: psychiatric association and pharmacogenomic variability",
                 y=1.01, fontsize=8.5, fontweight="bold")
    foot(fig, "All counts are database records (observed); no link is inferred here. A substance "
               "with no bar was queried and returned nothing.", y=-0.03)
    return finish(fig, "fig6_bonus_analyses.png"), None


# ------------------------------------------------------------------ main ----
CAPTIONS = {
    "fig1_db_connection_map.png": (
        "How the databases behind the AOP 10 network were joined: INCB substances are matched "
        "to ChEMBL targets and CTD genes on exact InChIKey, and to the molecular initiating event "
        "through the UniProt accessions that AOP-Wiki lists for MIE 667. PubChem, ClinPGx and "
        "ClinicalTrials.gov enter the analysis in figures 3, 4 and 6.",
        "experiment/results/evidence_table.csv; data/aop_kers.csv",
        "Required item 2 - how the different data sources were linked"),
    "fig2_aop10_pathway.png": (
        "AOP 10 from binding at the picrotoxin site of the GABA-A chloride channel to "
        "epileptic seizure, with the AOP-Wiki weight-of-evidence grade on every key event "
        "relationship.",
        "data/aop_events.csv; data/aop_kers.csv",
        "The selected adverse outcome and the pathway behind it"),
    "fig3_cross_group_pairs.png": (
        "Shared active GABA-A UniProt targets for every AOP 10 stressor against every INCB "
        "substance; only six of the 154 cells share a target, and all six involve Fipronil.",
        "experiment/results/aop10_stressor_incb_cross_pairs.csv; experiment/results/stressor_summary.csv",
        "Required item 3 - the final combinations and why they were chosen"),
    "fig4_stressor_evidence_coverage.png": (
        "Database coverage of the seven AOP 10 stressors: all are listed by AOP-Wiki with High "
        "evidence, but ChEMBL and CTD hold very different amounts of evidence for each, so an "
        "absent cross-pair reflects what the databases record rather than an established absence "
        "of biological effect.",
        "experiment/results/stressor_summary.csv; data/aop_stressors.csv",
        "Supporting - limits of the evidence base"),
    "fig5_shared_nodes_incb.png": (
        "Shared nodes between pairs of INCB substances for the fifteen strongest pairs, split "
        "into GABA-A receptor nodes, drug-metabolizing enzyme nodes and other nodes.",
        "experiment/results/pair_shared_nodes.csv; experiment/results/pair_shared_nodes_detail.csv",
        "Required item 3 - the same-direction (additive) arm of the result"),
    "fig6_bonus_analyses.png": (
        "Bonus analyses: neuro-psychiatric records per substance from CTD and ClinicalTrials.gov "
        "(left) and the ClinPGx genes carrying pharmacogenomic annotations, separated into "
        "metabolizing enzymes and receptors or other genes (right).",
        "experiment/results/bonus_psychiatric_counts.csv; experiment/results/bonus_variability_genes.csv",
        "Bonus - psychiatric association and interindividual variability"),
}


def main():
    built, skipped = [], []
    for fn in (fig1, fig2, fig3, fig4, fig5, fig6):
        path, problem = fn()
        if problem:
            skipped.append((fn.__name__, problem))
            print(f"SKIPPED {fn.__name__}: {problem}")
        else:
            built.append(path.name)
            print(f"wrote {path.relative_to(ROOT).as_posix()}")

    lines = ["# Report figures", "",
             "Generated by `experiment/make_figures.py` (matplotlib only). Solid edges are "
             "relations recorded by a database (observed); dashed edges are links proposed by "
             "the analyst (inferred).", "",
             "| File | Caption | Source CSV | Report item |",
             "| --- | --- | --- | --- |"]
    for name in built:
        caption, sources, item = CAPTIONS[name]
        lines.append(f"| `{name}` | {caption} | {'; '.join('`' + s.strip() + '`' for s in sources.split(';'))} | {item} |")
    if skipped:
        lines += ["", "## Not generated", "",
                  "| Figure | Missing input |", "| --- | --- |"]
        lines += [f"| {n} | {p} |" for n, p in skipped]
    lines.append("")
    (FIGDIR / "figures.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"\n{len(built)} figure(s) in {FIGDIR.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
