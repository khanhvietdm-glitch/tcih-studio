"""Built-in rule library used by the demo.

Substitution variables use the ``{X}`` syntax. The framework is parametric in
the background logic (§3.1) — these are illustrative natural-deduction
schemas plus one wildcard "Step" used by the partial parser.
"""

from __future__ import annotations

from .tcih import RuleSchema


# Modus Ponens (§6.1):  P, P ⇒ Q  ⊢  Q
MODUS_PONENS = RuleSchema(
    name="MP",
    premises=("{P}", "{P} ⇒ {Q}"),
    conclusion="{Q}",
)

# ⇒-introduction (§6.2): from a derivation of B under hypothesis A, conclude A ⇒ B
IMPL_INTRO = RuleSchema(
    name="⇒I",
    premises=("{B}",),
    conclusion="{A} ⇒ {B}",
    discharged=("{A}",),
)

# ⇒-elimination (alias of MP, kept for the cut-elimination demo)
IMPL_ELIM = RuleSchema(
    name="⇒E",
    premises=("{A} ⇒ {B}", "{A}"),
    conclusion="{B}",
)

# ∧-introduction
AND_INTRO = RuleSchema(
    name="∧I",
    premises=("{A}", "{B}"),
    conclusion="{A} ∧ {B}",
)

# ∧-elimination (left/right projections)
AND_ELIM_L = RuleSchema(
    name="∧E_L",
    premises=("{A} ∧ {B}",),
    conclusion="{A}",
)
AND_ELIM_R = RuleSchema(
    name="∧E_R",
    premises=("{A} ∧ {B}",),
    conclusion="{B}",
)

# ⊥-introduction (proof by contradiction)
BOT_INTRO = RuleSchema(
    name="⊥I",
    premises=("⊥",),
    conclusion="¬{phi}",
    discharged=("{phi}",),
)

# Induction axiom (§6.4): used as an open-assumption leaf, no premises
INDUCTION_AX = RuleSchema(
    name="Ax_ind",
    premises=(),
    conclusion="P(0) ∧ (∀k. P(k) ⇒ P(k+1)) ⇒ ∀n. P(n)",
)

# Pigeonhole schema (§6.5)
PIGEON = RuleSchema(
    name="R_pigeon",
    premises=(
        "objects({n})",
        "boxes({m})",
        "assigned({n}, {m})",
    ),
    conclusion="∃ box with ≥2 objects",
    side_conditions=("{n} > {m}",),
)

# Arithmetic step (single source)
ARITH = RuleSchema(
    name="Arith",
    premises=("{input}",),
    conclusion="{result}",
)

# Substitution / equation rewrite
EQ_REWRITE = RuleSchema(
    name="EqRewrite",
    premises=("{a} = {b}", "P({a})"),
    conclusion="P({b})",
)

# Transitivity of equality
EQ_TRANS = RuleSchema(
    name="EqTrans",
    premises=("{a} = {b}", "{b} = {c}"),
    conclusion="{a} = {c}",
)

# Negation introduction (¬-intro): from a derivation of ⊥ under hypothesis A, conclude ¬A.
NOT_INTRO = RuleSchema(
    name="¬I",
    premises=("⊥",),
    conclusion="¬({A})",
    discharged=("{A}",),
)

# Negation elimination: A, ¬A ⊢ ⊥
NOT_ELIM = RuleSchema(
    name="¬E",
    premises=("{A}", "¬{A}"),
    conclusion="⊥",
)

# Disjunction introduction
OR_INTRO_L = RuleSchema(
    name="∨I_L",
    premises=("{A}",),
    conclusion="{A} ∨ {B}",
)
OR_INTRO_R = RuleSchema(
    name="∨I_R",
    premises=("{B}",),
    conclusion="{A} ∨ {B}",
)

# Disjunction elimination: from A∨B, a derivation of C from A, and a derivation
# of C from B, conclude C. Both A and B are discharged.
OR_ELIM = RuleSchema(
    name="∨E",
    premises=("{A} ∨ {B}", "{C}", "{C}"),
    conclusion="{C}",
    discharged=("{A}", "{B}"),
)

# Definitional unfolding
UNFOLD = RuleSchema(
    name="Unfold",
    premises=("def({x}) = {y}",),
    conclusion="{x} = {y}",
)

# Generic wildcard "Step" — partial parser of §7.1 + arithmetic chains.
# Skips clauses (a) and (b) of 3.7; (c)-(e) and DAG still apply.
STEP = RuleSchema(
    name="Step",
    premises=("*",),
    conclusion="*",
    wildcard=True,
)


DEFAULT_LIBRARY = [
    MODUS_PONENS,
    IMPL_INTRO,
    IMPL_ELIM,
    AND_INTRO,
    AND_ELIM_L,
    AND_ELIM_R,
    BOT_INTRO,
    NOT_INTRO,
    NOT_ELIM,
    OR_INTRO_L,
    OR_INTRO_R,
    OR_ELIM,
    INDUCTION_AX,
    PIGEON,
    ARITH,
    EQ_REWRITE,
    EQ_TRANS,
    UNFOLD,
    STEP,
]
