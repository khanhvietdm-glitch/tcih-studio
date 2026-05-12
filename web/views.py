from __future__ import annotations

import json
from dataclasses import asdict
from typing import Dict, List

from django.http import Http404, JsonResponse
from django.shortcuts import render

from core.casestudies import CASE_STUDIES, case_study_titles
from core.parser import parse_solution
from core.rules import DEFAULT_LIBRARY, MODUS_PONENS, STEP
from core.tcih import (
    Hyperedge,
    RuleInstance,
    Vertex,
    content_only_fold,
    context_preserving_fold,
    expand_rule,
    proof_length,
    structural_check,
)

from . import data_index as data_index_mod


# ---------------------------------------------------------------------------
# Static / overview pages
# ---------------------------------------------------------------------------


def home(request):
    return render(
        request,
        "web/home.html",
        {
            "cases": case_study_titles(),
            "data_categories": data_index_mod.categories(),
        },
    )


def about(request):
    return render(request, "web/about.html")


# ---------------------------------------------------------------------------
# Case studies
# ---------------------------------------------------------------------------


def case_list(request):
    return render(
        request,
        "web/case_list.html",
        {"cases": case_study_titles()},
    )


def case_detail(request, slug: str):
    if slug not in CASE_STUDIES:
        raise Http404("case study not found")
    g = CASE_STUDIES[slug]()
    return _render_tcih_page(
        request,
        g,
        kind="case",
        slug=slug,
        back_url="/cases/",
        back_label="← Gallery",
    )


# ---------------------------------------------------------------------------
# DATA TOAN browsing
# ---------------------------------------------------------------------------


def data_index(request):
    rows = data_index_mod.categories()
    return render(request, "web/data_index.html", {"rows": rows})


def data_list(request, batch: str, category: str):
    fi = data_index_mod.find(batch, category)
    if fi is None:
        raise Http404("category not found")
    limit = int(request.GET.get("limit", 100))
    problems = data_index_mod.iter_problems(batch, category, limit=limit)
    return render(
        request,
        "web/data_list.html",
        {
            "batch": batch,
            "category": category,
            "problems": problems,
            "total": fi.line_count,
            "shown": len(problems),
        },
    )


def data_detail(request, batch: str, category: str, idx: int):
    obj = data_index_mod.get_problem(batch, category, idx)
    if obj is None:
        raise Http404("problem not found")
    g = parse_solution(
        problem=obj.get("problem", ""),
        solution=obj.get("solution", []),
        answer=str(obj.get("answer", "")),
        title=f"{batch}/{category} — #{idx}",
    )
    return _render_tcih_page(
        request,
        g,
        kind="data",
        slug=f"{batch}/{category}/{idx}",
        back_url=f"/data/{batch}/{category}/",
        back_label=f"← {batch}/{category}",
        extra={
            "raw_problem": obj.get("problem", ""),
            "raw_solution": obj.get("solution", []),
            "raw_answer": str(obj.get("answer", "")),
        },
    )


# ---------------------------------------------------------------------------
# Helpers — apply optional transforms before rendering
# ---------------------------------------------------------------------------


def _render_tcih_page(request, g, *, kind: str, slug: str, back_url: str, back_label: str, extra: Dict = None):
    fold = request.GET.get("fold", "none")
    inject = request.GET.get("inject", "")
    expand = request.GET.get("expand", "")

    pristine_length = proof_length(g)  # ℓ on the unmodified TCIH (Definition 3.13)

    notice = None
    if expand == "MP":
        g = _expand_modus_ponens(g)
        notice = "Granularity refinement applied: every MP hyperedge replaced by two generic steps (ℓ₀ = 2)."
    if inject:
        g, notice = _inject_error(g, inject)
    if fold == "context":
        g = context_preserving_fold(g)
    elif fold == "content":
        g = content_only_fold(g)

    issues = structural_check(g, DEFAULT_LIBRARY)
    cy = g.to_cytoscape()

    return render(
        request,
        "web/tcih_view.html",
        {
            "kind": kind,
            "slug": slug,
            "back_url": back_url,
            "back_label": back_label,
            "title": g.title,
            "description": g.description,
            "fold": fold,
            "expand": expand,
            "inject": inject,
            "notice": notice,
            "issues": issues,
            "n_vertices": len(g.vertices),
            "n_hyperedges": len(g.hyperedges),
            "proof_length_original": pristine_length,
            "proof_length_now": proof_length(g),
            "cy_json": cy,
            "vertices": [
                {
                    "id": v.id,
                    "content": v.content,
                    "context": sorted(v.context),
                    "sort": v.sort,
                    "discharge": v.discharge,
                }
                for v in g.vertices.values()
            ],
            "hyperedges": [
                {
                    "id": e.id,
                    "rule": e.rule.schema.name,
                    "substitution": e.rule.substitution,
                    "sources": e.sources,
                    "target": e.target,
                }
                for e in g.hyperedges
            ],
            "extra": extra or {},
        },
    )


def _inject_error(g, code: str):
    """Mutate the TCIH to demo a specific error class from §7.2."""
    from core.tcih import TCIH as _TCIH  # local import to avoid cycles in some IDEs

    out = _TCIH(title=g.title + f" (inject {code})", description=g.description)
    for v in g.vertices.values():
        out.add_vertex(v)
    for e in g.hyperedges:
        out.add_hyperedge(
            Hyperedge(id=e.id, sources=list(e.sources), target=e.target, rule=e.rule)
        )

    notice = None
    if code == "E1" and out.hyperedges:
        e = out.hyperedges[0]
        if e.sources:
            dropped = e.sources.pop(0)
            notice = f"E1 injection: dropped source {dropped!r} from {e.id} — premise multiset no longer matches."
    elif code == "E2" and out.hyperedges:
        e = out.hyperedges[0]
        v = out.vertices[e.target]
        out.vertices[e.target] = Vertex(
            id=v.id,
            content=v.content,
            context=frozenset(v.context | {"__bogus__"}),
            sort=v.sort,
            discharge=v.discharge,
        )
        notice = f"E2 injection: added '__bogus__' to target {e.target}'s context — activation condition violated."
    elif code == "E3" and out.hyperedges:
        target_edge = None
        for e in out.hyperedges:
            if e.rule.schema.discharged:
                target_edge = e
                break
        if target_edge is not None:
            for sid in target_edge.sources:
                v = out.vertices[sid]
                stripped = frozenset(c for c in v.context if c not in target_edge.rule.instantiated_discharged())
                out.vertices[sid] = Vertex(v.id, v.content, stripped, v.sort, v.discharge)
            notice = (
                f"E3 injection: stripped the discharged witness from sources of {target_edge.id} — "
                "open-witness requirement violated."
            )
        else:
            notice = "This derivation has no discharging hyperedge; E3 injection is a no-op."
    elif code == "DAG" and len(out.hyperedges) >= 2:
        first = out.hyperedges[0]
        last = out.hyperedges[-1]
        out.add_hyperedge(
            Hyperedge(
                id="__cycle__",
                sources=[last.target],
                target=first.sources[0] if first.sources else last.target,
                rule=last.rule,
            )
        )
        notice = "DAG injection: added a back-edge closing a cycle — occurrence DAG no longer acyclic."

    return out, notice


def _expand_modus_ponens(g):
    """Granularity refinement (Theorem 4.10): replace each MP edge by a length-2
    derivation in a sub-library. We use the wildcard STEP schema to make the
    expansion structurally valid regardless of the substitution carried by the
    original MP edge, so the demo focuses on the length difference (ℓ₀=2)
    rather than the choice of replacement rule.
    """

    def template(sources, target, prefix):
        intermediate_id = f"{prefix}_mid"
        return [
            Hyperedge(
                id=f"{prefix}_a",
                sources=list(sources),
                target=intermediate_id,
                rule=RuleInstance(STEP, {}),
            ),
            Hyperedge(
                id=f"{prefix}_b",
                sources=[intermediate_id],
                target=target,
                rule=RuleInstance(STEP, {}),
            ),
        ]

    def vertices(prefix):
        return [
            Vertex(
                id=f"{prefix}_mid",
                content="(intermediate)",
                context=frozenset(),
                sort="*",
                discharge="open",
            )
        ]

    return expand_rule(g, "MP", template, vertices)
