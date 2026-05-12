"""S1 parser: turn a JSONL `solution[]` into a candidate TCIH.

The paper is explicit (§7.1) that the parser is **partial** — failures yield
warnings, not rejections. We use a deliberately simple heuristic suitable for
the arithmetic/word-problem dominated DATA TOAN dataset:

1. Each "Step k: ..." string becomes one vertex with content = the step body.
2. The dependency graph is the linear chain step_k -> step_{k+1}, with
   targeted upgrades when a step body explicitly references "Step j".
3. Every edge is labelled with the generic ``Arith`` rule schema; the
   substitution carries the concrete step text. This makes StructuralCheck
   exercise conditions (a)/(b) on the parsed contents but stays honest about
   the lack of a true logical schema.

The "answer" field, when present, is wired into the final vertex as the
target content, so the framework can compare prose-derived to declared
final answer.
"""

from __future__ import annotations

import re
from typing import Dict, List, Sequence

from .rules import STEP
from .tcih import OPEN, Hyperedge, RuleInstance, TCIH, Vertex


_STEP_PREFIX = re.compile(r"^\s*Step\s+(\d+)\s*[:.\-]\s*", re.IGNORECASE)
_REFS = re.compile(r"\bStep\s+(\d+)\b", re.IGNORECASE)


def parse_solution(
    problem: str,
    solution: Sequence[str],
    answer: str = "",
    title: str = "",
) -> TCIH:
    """Build a heuristic TCIH from a `solution[]` array."""
    g = TCIH(
        title=title or "Parsed problem",
        description=problem,
    )

    # Problem statement = the open-assumption leaf.
    g.add_vertex(
        Vertex(
            id="H",
            content=_truncate(problem, 160),
            context=frozenset(),
            sort="*",
            discharge=OPEN,
        )
    )

    step_vertex_ids: Dict[int, str] = {}
    for raw in solution:
        m = _STEP_PREFIX.match(raw)
        idx = int(m.group(1)) if m else len(step_vertex_ids) + 1
        body = raw[m.end():].strip() if m else raw.strip()
        vid = f"s{idx}"
        g.add_vertex(
            Vertex(
                id=vid,
                content=body,
                context=frozenset(),
                sort="*",
                discharge=OPEN,
            )
        )
        step_vertex_ids[idx] = vid

    if not step_vertex_ids:
        return g

    sorted_indices = sorted(step_vertex_ids)
    last_index = sorted_indices[-1]

    # Build hyperedges: explicit "Step j" references take priority; otherwise
    # default to a chain from the immediately preceding step (or H for step 1).
    for idx in sorted_indices:
        body = g.vertices[step_vertex_ids[idx]].content
        refs = sorted({int(r) for r in _REFS.findall(body) if int(r) < idx})
        if refs:
            sources = [step_vertex_ids[r] for r in refs if r in step_vertex_ids]
        else:
            prev = idx - 1
            if prev in step_vertex_ids:
                sources = [step_vertex_ids[prev]]
            else:
                sources = ["H"]
        if not sources:
            sources = ["H"]
        g.add_hyperedge(
            Hyperedge(
                id=f"e_{idx}",
                sources=sources,
                target=step_vertex_ids[idx],
                rule=RuleInstance(STEP, {}),
            )
        )

    # If we have a declared final answer, attach it as a derived vertex from the last step.
    if answer:
        ans_vid = "ans"
        g.add_vertex(
            Vertex(
                id=ans_vid,
                content=f"Answer: {answer}",
                context=frozenset(),
                sort="*",
                discharge=OPEN,
            )
        )
        g.add_hyperedge(
            Hyperedge(
                id="e_ans",
                sources=[step_vertex_ids[last_index]],
                target=ans_vid,
                rule=RuleInstance(STEP, {}),
            )
        )

    return g


def _truncate(s: str, n: int) -> str:
    s = s.strip()
    if len(s) <= n:
        return s
    return s[: n - 1] + "…"
