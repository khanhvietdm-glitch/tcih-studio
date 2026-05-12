"""Typed Contextual Inference Hypergraph (TCIH) core types.

Implements Definitions 3.2-3.8 of the paper:
    - Vertex     = (content, context, sort, discharge_flag)            (Def. 3.6)
    - Hyperedge  = (sources, target, rule_instance)                    (Def. 3.7)
    - RuleSchema = (name, premises, conclusion, side_conds, sort, discharged)
    - RuleInstance = (schema, substitution)                            (Def. 3.3)
    - TCIH                                                             (Def. 3.8)

A Vertex is hashable by its id (an occurrence identifier), not by its content,
to honour design choice (D2): the discharge flag is at the occurrence level.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, FrozenSet, Iterable, List, Optional, Sequence, Tuple


OPEN = "open"
DIS = "dis"

_VAR_RE = re.compile(r"\{([^{}]+)\}")


@dataclass(frozen=True)
class Vertex:
    """A TCIH vertex (Definition 3.6).

    `id` is an occurrence identifier — distinct vertices may carry the same
    `content` but live as different occurrences. This is essential for the
    Context-Preserving Folding theorem (4.7): merging two occurrences with
    incompatible discharge flags is unsound (see Example 6.1.1).
    """

    id: str
    content: str
    context: FrozenSet[str] = field(default_factory=frozenset)
    sort: str = "*"
    discharge: str = OPEN  # "open" or "dis"

    def with_discharge(self, flag: str) -> "Vertex":
        return Vertex(self.id, self.content, self.context, self.sort, flag)

    def triple(self) -> Tuple[str, FrozenSet[str], str]:
        """The (content, context, discharge) triple used by context-preserving folding."""
        return (self.content, self.context, self.discharge)


@dataclass(frozen=True)
class RuleSchema:
    """A rule schema (Definition 3.2).

    `discharged` is a subset of `premises` (by string-equality) listing the
    schema-level premise names that are discharged when the rule fires.

    `wildcard=True` schemas are used by the partial parser and by arithmetic
    chains where the structural rule is generic: the (a) and (b) clauses of
    Definition 3.7 are then skipped (matching what §7.1 calls a "partial
    parser"). All other clauses still apply.
    """

    name: str
    premises: Tuple[str, ...]
    conclusion: str
    side_conditions: Tuple[str, ...] = ()
    sort: str = "*"
    discharged: Tuple[str, ...] = ()
    wildcard: bool = False


@dataclass(frozen=True)
class RuleInstance:
    """A rule instance R[sigma] (Definition 3.3).

    `substitution` maps schema-variable names to concrete content strings.
    The instantiated premises/conclusion are produced by `instantiate`.
    """

    schema: RuleSchema
    substitution: Dict[str, str] = field(default_factory=dict)

    def _apply(self, template: str) -> str:
        """Substitute template variables. Variables are written as ``{X}``.

        Single-pass substitution that never re-scans substituted text, so
        a substitution value can safely contain another variable's literal
        name. Unknown variables are left untouched.
        """
        if not self.substitution:
            return template

        def repl(m: re.Match) -> str:
            key = m.group(1)
            return self.substitution.get(key, m.group(0))

        return _VAR_RE.sub(repl, template)

    def instantiated_premises(self) -> Tuple[str, ...]:
        return tuple(self._apply(p) for p in self.schema.premises)

    def instantiated_conclusion(self) -> str:
        return self._apply(self.schema.conclusion)

    def instantiated_discharged(self) -> Tuple[str, ...]:
        return tuple(self._apply(p) for p in self.schema.discharged)


@dataclass
class Hyperedge:
    """A TCIH hyperedge (Definition 3.7).

    `sources` is an ordered list of vertex ids (used as a multiset for
    matching). `target` is a single vertex id. `rule` is the rule instance.
    """

    id: str
    sources: List[str]
    target: str
    rule: RuleInstance


@dataclass
class TCIH:
    """A Typed Contextual Inference Hypergraph (Definition 3.8)."""

    vertices: Dict[str, Vertex] = field(default_factory=dict)
    hyperedges: List[Hyperedge] = field(default_factory=list)
    title: str = ""
    description: str = ""
    # Insertion order of hyperedges -> used to build the occurrence DAG (Def. 4.4).
    edge_order: List[str] = field(default_factory=list)

    # ---- builders -------------------------------------------------------------

    def add_vertex(self, v: Vertex) -> Vertex:
        self.vertices[v.id] = v
        return v

    def add_hyperedge(self, e: Hyperedge) -> Hyperedge:
        self.hyperedges.append(e)
        self.edge_order.append(e.id)
        return e

    # ---- queries --------------------------------------------------------------

    def leaves(self) -> List[Vertex]:
        """Vertices with no incoming hyperedge."""
        targets = {e.target for e in self.hyperedges}
        return [v for vid, v in self.vertices.items() if vid not in targets]

    def incoming(self, vid: str) -> List[Hyperedge]:
        return [e for e in self.hyperedges if e.target == vid]

    def to_cytoscape(self) -> Dict:
        """Serialise to Cytoscape.js elements format.

        Each hyperedge becomes a small intermediate node + one fan-in arc per
        source, so the multi-source structure shows up cleanly in the layout.
        """
        elements: List[Dict] = []
        for v in self.vertices.values():
            elements.append(
                {
                    "data": {
                        "id": v.id,
                        "label": v.content,
                        "context": sorted(v.context),
                        "sort": v.sort,
                        "discharge": v.discharge,
                        "kind": "vertex",
                    }
                }
            )
        for e in self.hyperedges:
            hub_id = f"__hub_{e.id}"
            elements.append(
                {
                    "data": {
                        "id": hub_id,
                        "label": e.rule.schema.name,
                        "kind": "edge_hub",
                        "rule": e.rule.schema.name,
                        "substitution": e.rule.substitution,
                    }
                }
            )
            for s in e.sources:
                elements.append(
                    {
                        "data": {
                            "id": f"{e.id}_in_{s}",
                            "source": s,
                            "target": hub_id,
                            "kind": "fan_in",
                        }
                    }
                )
            elements.append(
                {
                    "data": {
                        "id": f"{e.id}_out",
                        "source": hub_id,
                        "target": e.target,
                        "kind": "fan_out",
                    }
                }
            )
        return {"elements": elements}


# ===========================================================================
# Algorithm 5.3 — StructuralCheck
# ===========================================================================


@dataclass
class CheckIssue:
    """A single structural issue found by StructuralCheck."""

    edge_id: Optional[str]
    code: str          # E1..E6 / DAG (taxonomy from §7.2 + acyclicity)
    condition: str     # which clause of Def. 3.7 failed
    message: str


def structural_check(tcih: TCIH, library: Sequence[RuleSchema]) -> List[CheckIssue]:
    """Run Algorithm 5.3 (StructuralCheck) on a TCIH against a rule library.

    Returns the list of issues found. An empty list means the TCIH is
    structurally well-formed (Def. 3.7) and its occurrence DAG (Def. 4.4) is
    acyclic.

    Mapping to the §7.2 error taxonomy:
        E1 — missing premise            (clause (a))
        E2 — wrong open context         (clause (d))
        E3 — discharge w/o open witness (clause (e))
        Plus structural mismatches on (b), (c) and the DAG-acyclicity check.
    """
    issues: List[CheckIssue] = []
    library_index = {r.name: r for r in library}

    for e in tcih.hyperedges:
        schema = e.rule.schema
        if schema.name not in library_index:
            issues.append(
                CheckIssue(
                    edge_id=e.id,
                    code="UNKNOWN_RULE",
                    condition="library",
                    message=f"Rule '{schema.name}' is not in the library.",
                )
            )
            continue

        # (a) source content multiset must equal the instantiated premises
        # (skipped for wildcard schemas — see RuleSchema docstring)
        target = tcih.vertices[e.target]
        if not schema.wildcard:
            src_contents = sorted(tcih.vertices[s].content for s in e.sources)
            want_contents = sorted(e.rule.instantiated_premises())
            if src_contents != want_contents:
                issues.append(
                    CheckIssue(
                        edge_id=e.id,
                        code="E1",
                        condition="(a) source content multiset",
                        message=(
                            f"Sources have contents {src_contents}, "
                            f"rule instance expects {want_contents}."
                        ),
                    )
                )

            # (b) target content must equal instantiated conclusion
            want_conc = e.rule.instantiated_conclusion()
            if target.content != want_conc:
                issues.append(
                    CheckIssue(
                        edge_id=e.id,
                        code="E1",
                        condition="(b) target content",
                        message=(
                            f"Target content {target.content!r} differs from "
                            f"expected conclusion {want_conc!r}."
                        ),
                    )
                )

        # (c) sort compatibility (a soft check: target sort must match schema sort
        # unless the schema sort is the wildcard '*')
        if schema.sort != "*" and target.sort != "*" and schema.sort != target.sort:
            issues.append(
                CheckIssue(
                    edge_id=e.id,
                    code="E1",
                    condition="(c) sort compatibility",
                    message=(
                        f"Target sort {target.sort!r} incompatible with "
                        f"rule sort {schema.sort!r}."
                    ),
                )
            )

        # (d) Gamma_t = (union Gamma_s) \ Disch(R[sigma])
        union_ctx: set[str] = set()
        for s in e.sources:
            union_ctx |= set(tcih.vertices[s].context)
        discharged = set(e.rule.instantiated_discharged())
        want_ctx = union_ctx - discharged
        if set(target.context) != want_ctx:
            issues.append(
                CheckIssue(
                    edge_id=e.id,
                    code="E2",
                    condition="(d) activation condition",
                    message=(
                        f"Target context {sorted(target.context)} differs from "
                        f"(union of source contexts) \\ discharged = "
                        f"{sorted(want_ctx)}."
                    ),
                )
            )

        # (e) every discharged formula must appear in some source's open context
        for psi in discharged:
            witnesses = [
                s for s in e.sources if psi in tcih.vertices[s].context
            ]
            if not witnesses:
                issues.append(
                    CheckIssue(
                        edge_id=e.id,
                        code="E3",
                        condition="(e) open witness for discharge",
                        message=(
                            f"Rule discharges {psi!r} but no source vertex "
                            "has it in its open context."
                        ),
                    )
                )

    # Discharge–δ consistency. The (e) clause requires the discharged formula
    # to be present in some source context; §6.1.1 also requires the source's
    # occurrence to be marked δ=dis (post-rule state) AND that a δ=dis vertex
    # is not reused as a live source of an unrelated hyperedge — otherwise the
    # content-only folding of Example 6.1.1 would pass the structural check.
    # This pair of checks is what makes Theorem 4.7(b) operational for the
    # demo.
    discharger_of: Dict[str, str] = {}
    for e in tcih.hyperedges:
        for psi in e.rule.instantiated_discharged():
            for sid in e.sources:
                s = tcih.vertices[sid]
                if s.content != psi or psi not in s.context:
                    continue
                if s.discharge != DIS:
                    issues.append(
                        CheckIssue(
                            edge_id=e.id,
                            code="E3",
                            condition="(e′) discharge δ consistency",
                            message=(
                                f"Source {sid!r} is discharged by {e.id} but "
                                f"its δ is {s.discharge!r}; expected 'dis'."
                            ),
                        )
                    )
                discharger_of[sid] = e.id

    for e in tcih.hyperedges:
        for sid in e.sources:
            if sid in discharger_of and discharger_of[sid] != e.id:
                s = tcih.vertices[sid]
                if s.discharge == DIS:
                    issues.append(
                        CheckIssue(
                            edge_id=e.id,
                            code="E3",
                            condition="(e′) dis source reuse",
                            message=(
                                f"Vertex {sid!r} has δ=dis (discharged by "
                                f"{discharger_of[sid]}) but is also a source "
                                f"of {e.id}."
                            ),
                        )
                    )

    # Acyclicity of the occurrence DAG (Theorem 4.5).
    if not _occurrence_dag_is_acyclic(tcih):
        issues.append(
            CheckIssue(
                edge_id=None,
                code="DAG",
                condition="occurrence DAG acyclic",
                message="Occurrence DAG contains a directed cycle.",
            )
        )

    return issues


def _occurrence_dag_is_acyclic(tcih: TCIH) -> bool:
    """Build the content-only quotient and DFS-detect cycles.

    By Theorem 4.5 the occurrence DAG is acyclic by construction; the only way
    to introduce a cycle is to fold occurrences (the content-only quotient,
    Proposition 4.6.1). This routine works on the *current* TCIH, which is
    therefore the right place to detect the DAG-violation that a careless
    folding produces.
    """
    # adjacency in the current graph: source_vertex -> target_vertex via hyperedge
    adj: Dict[str, List[str]] = {vid: [] for vid in tcih.vertices}
    for e in tcih.hyperedges:
        for s in e.sources:
            adj.setdefault(s, []).append(e.target)

    color: Dict[str, int] = {vid: 0 for vid in tcih.vertices}
    # 0 = white, 1 = gray (on stack), 2 = black (done)

    def visit(u: str) -> bool:
        color[u] = 1
        for v in adj.get(u, ()):
            if color.get(v, 0) == 1:
                return False  # back-edge => cycle
            if color.get(v, 0) == 0 and not visit(v):
                return False
        color[u] = 2
        return True

    for vid in tcih.vertices:
        if color[vid] == 0 and not visit(vid):
            return False
    return True


# ===========================================================================
# Folding (Definition 4.7.1, Theorem 4.7)
# ===========================================================================


def context_preserving_fold(tcih: TCIH) -> TCIH:
    """Fold vertices that share the triple (content, context, discharge).

    By Theorem 4.7(a), this folding produces a TCIH-derivation.
    """
    return _fold_by_key(tcih, key=lambda v: v.triple())


def content_only_fold(tcih: TCIH) -> TCIH:
    """Fold vertices that share content alone — UNSOUND in general (4.7(b))."""
    return _fold_by_key(tcih, key=lambda v: v.content)


def _fold_by_key(tcih: TCIH, key) -> TCIH:
    # Build representative map: vertex id -> representative id
    groups: Dict = {}
    rep_of: Dict[str, str] = {}
    for vid, v in tcih.vertices.items():
        k = key(v)
        if k not in groups:
            groups[k] = vid
        rep_of[vid] = groups[k]

    folded = TCIH(
        title=tcih.title + " (folded)",
        description=tcih.description,
    )
    seen_reps = set()
    for vid, v in tcih.vertices.items():
        rep = rep_of[vid]
        if rep in seen_reps:
            continue
        seen_reps.add(rep)
        folded.add_vertex(v)

    for e in tcih.hyperedges:
        folded.add_hyperedge(
            Hyperedge(
                id=e.id,
                sources=[rep_of[s] for s in e.sources],
                target=rep_of[e.target],
                rule=e.rule,
            )
        )
    return folded


# ===========================================================================
# Granularity refinement (Definition 4.9, Theorem 4.10)
# ===========================================================================


def proof_length(tcih: TCIH) -> int:
    """l_R(H, phi) (Def. 3.13) — number of hyperedges."""
    return len(tcih.hyperedges)


def expand_rule(
    tcih: TCIH,
    rule_name: str,
    derivation_template,  # callable: (sources, target, edge_id_prefix) -> list[Hyperedge]
    intermediate_vertices,  # callable: (edge_id_prefix) -> list[Vertex]
) -> TCIH:
    """expand_{D_r}(G): replace every r-labelled hyperedge by a copy of D_r.

    `derivation_template(sources, target, prefix)` returns the new hyperedges
    in the inserted D_r copy; `intermediate_vertices(prefix)` returns the
    fresh intermediate vertices that the copy needs.
    """
    expanded = TCIH(
        title=tcih.title + " (expanded)",
        description=tcih.description,
    )
    for v in tcih.vertices.values():
        expanded.add_vertex(v)
    for e in tcih.hyperedges:
        if e.rule.schema.name != rule_name:
            expanded.add_hyperedge(e)
            continue
        prefix = f"{e.id}_exp"
        for v in intermediate_vertices(prefix):
            expanded.add_vertex(v)
        for sub in derivation_template(e.sources, e.target, prefix):
            expanded.add_hyperedge(sub)
    return expanded
