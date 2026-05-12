"""Generate publication-quality TCIH figures for the paper.

We render each TCIH as a layered DAG with:
- Rounded rectangles for vertices labelled with content φ.
- Small diamond nodes for hyperedges labelled with the rule name.
- Dashed orange border for δ=dis vertices.
- A red 'X' on edges that violate the structural checker.

Outputs PNG at 300 dpi for clean inclusion in the LaTeX/Word manuscript.
"""

from __future__ import annotations

import os
import sys

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Polygon
from matplotlib.lines import Line2D


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "tcih_demo.settings")

import django
django.setup()

from core.casestudies import CASE_STUDIES
from core.rules import DEFAULT_LIBRARY
from core.tcih import content_only_fold, structural_check, DIS


# -------------------------- layout & drawing --------------------------------

def _layered_positions(g):
    """Topologically layer vertices and hubs; return positions dict."""
    # Build adjacency for topological layering: source -> hub, hub -> target
    nodes = list(g.vertices.keys())
    hub_ids = [f"__hub_{e.id}" for e in g.hyperedges]
    nodes_all = nodes + hub_ids

    parents = {n: [] for n in nodes_all}
    for e in g.hyperedges:
        hub = f"__hub_{e.id}"
        for s in e.sources:
            parents[hub].append(s)
        parents[e.target].append(hub)

    # Compute layer index = longest path from leaves
    layer = {}
    def L(n):
        if n in layer:
            return layer[n]
        if not parents[n]:
            layer[n] = 0
        else:
            layer[n] = 1 + max(L(p) for p in parents[n])
        return layer[n]
    for n in nodes_all:
        L(n)

    # Group by layer
    by_layer = {}
    for n, lv in layer.items():
        by_layer.setdefault(lv, []).append(n)

    pos = {}
    for lv, items in by_layer.items():
        items.sort()
        for i, n in enumerate(items):
            x = (i - (len(items) - 1) / 2) * 2.6
            y = -lv * 1.8
            pos[n] = (x, y)
    return pos


def _draw_vertex(ax, x, y, label, dis=False, flagged=False):
    """Draw a rounded-rectangle vertex with content label."""
    w = max(1.4, 0.18 * len(label) + 0.4)
    h = 0.7
    edge = "#cc6a1a" if dis else "#1f4f8a"
    style = "round,pad=0.05"
    box = FancyBboxPatch(
        (x - w / 2, y - h / 2),
        w, h,
        boxstyle=style,
        linewidth=1.6,
        edgecolor=edge,
        facecolor="white",
        linestyle="--" if dis else "-",
    )
    ax.add_patch(box)
    ax.text(x, y, label, ha="center", va="center", fontsize=9, family="serif")
    if flagged:
        ax.plot(
            [x - w / 2 - 0.1, x + w / 2 + 0.1],
            [y - h / 2 - 0.1, y + h / 2 + 0.1],
            color="#c0392b", linewidth=1.8,
        )
        ax.plot(
            [x - w / 2 - 0.1, x + w / 2 + 0.1],
            [y + h / 2 + 0.1, y - h / 2 - 0.1],
            color="#c0392b", linewidth=1.8,
        )


def _draw_hub(ax, x, y, label, flagged=False):
    s = 0.35
    diamond = Polygon(
        [(x, y + s), (x + s, y), (x, y - s), (x - s, y)],
        closed=True,
        edgecolor="#7e6bbf" if not flagged else "#c0392b",
        facecolor="#e8defc" if not flagged else "#fad6d0",
        linewidth=1.4,
    )
    ax.add_patch(diamond)
    ax.text(x, y, label, ha="center", va="center", fontsize=8, family="serif")


def _arrow(ax, p, q, color="#3a3a4a"):
    dx, dy = q[0] - p[0], q[1] - p[1]
    ax.annotate(
        "",
        xy=(q[0] - 0.04 * dx, q[1] - 0.04 * dy),
        xytext=(p[0] + 0.04 * dx, p[1] + 0.04 * dy),
        arrowprops=dict(arrowstyle="-|>", color=color, lw=1.0, mutation_scale=12),
    )


def render(g, out_path, title=None, flagged_edges=None, flagged_vertices=None):
    flagged_edges = flagged_edges or set()
    flagged_vertices = flagged_vertices or set()

    pos = _layered_positions(g)

    fig, ax = plt.subplots(figsize=(8.5, max(3.5, 1.4 * (1 + max(abs(y) for x, y in pos.values()) / 1.8))))
    ax.set_aspect("equal")
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=11, family="serif")

    # Draw vertices
    for vid, v in g.vertices.items():
        x, y = pos[vid]
        _draw_vertex(
            ax, x, y, v.content,
            dis=(v.discharge == DIS),
            flagged=(vid in flagged_vertices),
        )

    # Draw hubs + edges
    for e in g.hyperedges:
        hub = f"__hub_{e.id}"
        hx, hy = pos[hub]
        _draw_hub(ax, hx, hy, e.rule.schema.name, flagged=(e.id in flagged_edges))
        for s in e.sources:
            _arrow(ax, pos[s], (hx, hy))
        _arrow(ax, (hx, hy), pos[e.target])

    # Legend
    legend_handles = [
        mpatches.Patch(facecolor="white", edgecolor="#1f4f8a", label="Vertex (δ=open)"),
        mpatches.Patch(facecolor="white", edgecolor="#cc6a1a", linestyle="--", label="Vertex (δ=dis)"),
        mpatches.Patch(facecolor="#e8defc", edgecolor="#7e6bbf", label="Hyperedge hub"),
    ]
    if flagged_edges or flagged_vertices:
        legend_handles.append(
            mpatches.Patch(facecolor="#fad6d0", edgecolor="#c0392b", label="Flagged by StructuralCheck")
        )
    ax.legend(
        handles=legend_handles, loc="lower center", ncol=len(legend_handles),
        bbox_to_anchor=(0.5, -0.06), fontsize=8, frameon=False,
    )

    # Tighten limits
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    ax.set_xlim(min(xs) - 1.4, max(xs) + 1.4)
    ax.set_ylim(min(ys) - 0.8, max(ys) + 0.8)

    plt.tight_layout()
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {out_path}")


# -------------------------- the actual figures -----------------------------

def main():
    out_dir = HERE
    os.makedirs(out_dir, exist_ok=True)

    # Figure A: Modus Tollens, clean
    g = CASE_STUDIES["modus_tollens"]()
    render(
        g,
        os.path.join(out_dir, "fig_modus_tollens.png"),
        title="Modus Tollens as a TCIH (six vertices, three hyperedges)",
    )

    # Figure B: folding counterexample — content-only fold with flagged hyperedge
    g0 = CASE_STUDIES["folding_counterexample"]()
    g_folded = content_only_fold(g0)
    issues = structural_check(g_folded, DEFAULT_LIBRARY)
    flagged_edges = {it.edge_id for it in issues if it.edge_id}
    render(
        g_folded,
        os.path.join(out_dir, "fig_folding_violation.png"),
        title="Content-only folding of Example 6.1.1; the dashed edge is flagged by the δ-consistency check",
        flagged_edges=flagged_edges,
    )

    # Figure C: Hypothetical syllogism (additional showcase)
    g = CASE_STUDIES["hypothetical_syllogism"]()
    render(
        g,
        os.path.join(out_dir, "fig_hypothetical_syllogism.png"),
        title="Hypothetical syllogism: A⇒B, B⇒C ⊢ A⇒C, with ⇒I discharging the temporary hypothesis A",
    )


if __name__ == "__main__":
    main()
