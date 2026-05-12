"""Pre-built TCIH derivations for the case study gallery.

Each constructor returns a fully-built TCIH whose vertices and rule labels
encode a canonical proof. They serve as ground truth for the structural
checker and as visualisation templates.
"""

from __future__ import annotations

from typing import Dict, List

from .rules import (
    AND_INTRO,
    BOT_INTRO,
    EQ_TRANS,
    IMPL_INTRO,
    INDUCTION_AX,
    MODUS_PONENS,
    NOT_ELIM,
    NOT_INTRO,
    OR_INTRO_L,
    OR_INTRO_R,
    PIGEON,
    STEP,
)
from .tcih import DIS, OPEN, Hyperedge, RuleInstance, TCIH, Vertex


# ---------------------------------------------------------------------------
# Modus Ponens (chained)
# ---------------------------------------------------------------------------

def case_modus_ponens() -> TCIH:
    g = TCIH(
        title="Modus Ponens (chained)",
        description=(
            "Two consecutive applications of MP derive C from {A, A⇒B, B⇒C}. "
            "Exercises the multi-source hyperedge pattern and context "
            "propagation."
        ),
    )
    a = g.add_vertex(Vertex("a", "A", frozenset(), "*", OPEN))
    ab = g.add_vertex(Vertex("ab", "A ⇒ B", frozenset(), "*", OPEN))
    bc = g.add_vertex(Vertex("bc", "B ⇒ C", frozenset(), "*", OPEN))
    b = g.add_vertex(Vertex("b", "B", frozenset(), "*", OPEN))
    c = g.add_vertex(Vertex("c", "C", frozenset(), "*", OPEN))

    g.add_hyperedge(
        Hyperedge(
            id="e1",
            sources=[a.id, ab.id],
            target=b.id,
            rule=RuleInstance(MODUS_PONENS, {"P": "A", "Q": "B"}),
        )
    )
    g.add_hyperedge(
        Hyperedge(
            id="e2",
            sources=[b.id, bc.id],
            target=c.id,
            rule=RuleInstance(MODUS_PONENS, {"P": "B", "Q": "C"}),
        )
    )
    return g


# ---------------------------------------------------------------------------
# Folding counterexample
# ---------------------------------------------------------------------------

def case_folding_counterexample() -> TCIH:
    """Derives (A ⇒ A) ∧ A from {A}. Merging u_in with u_open by content alone
    is unsound — switching to the content-only folding view triggers the
    discharge-δ violation in the structural checker.
    """
    g = TCIH(
        title="Folding counterexample",
        description=(
            "Two distinct vertices both carry content A under context {A}. "
            "u_in is the discharged premise of ⇒I (δ=dis post-rule); "
            "u_open is a live source of ∧I (δ=open). Toggle 'content-only' "
            "folding to see the structural checker flag the δ-mismatch."
        ),
    )
    u_open = g.add_vertex(
        Vertex("u_open", "A", frozenset({"A"}), "*", OPEN)
    )
    u_in = g.add_vertex(
        Vertex("u_in", "A", frozenset({"A"}), "*", DIS)
    )
    aimpla = g.add_vertex(
        Vertex("aimpla", "A ⇒ A", frozenset(), "*", OPEN)
    )
    final = g.add_vertex(
        Vertex("final", "A ⇒ A ∧ A", frozenset({"A"}), "*", OPEN)
    )

    g.add_hyperedge(
        Hyperedge(
            id="e_impl_i",
            sources=[u_in.id],
            target=aimpla.id,
            rule=RuleInstance(IMPL_INTRO, {"A": "A", "B": "A"}),
        )
    )
    g.add_hyperedge(
        Hyperedge(
            id="e_and_i",
            sources=[aimpla.id, u_open.id],
            target=final.id,
            rule=RuleInstance(AND_INTRO, {"A": "A ⇒ A", "B": "A"}),
        )
    )
    return g


# ---------------------------------------------------------------------------
# Hilbert deduction theorem
# ---------------------------------------------------------------------------

def case_hilbert_deduction() -> TCIH:
    g = TCIH(
        title="Hilbert deduction theorem",
        description=(
            "From a derivation of B under context Γ ∪ {A}, ⇒I produces "
            "A ⇒ B with context Γ. Exercises the activation condition "
            "(context strip) and the open-witness requirement for discharge."
        ),
    )
    a = g.add_vertex(Vertex("a", "A", frozenset({"A"}), "*", DIS))
    b = g.add_vertex(Vertex("b", "B", frozenset({"A"}), "*", OPEN))
    final = g.add_vertex(Vertex("final", "A ⇒ B", frozenset(), "*", OPEN))

    g.add_hyperedge(
        Hyperedge(
            id="e_blackbox",
            sources=[a.id],
            target=b.id,
            rule=RuleInstance(STEP, {}),
        )
    )
    g.add_hyperedge(
        Hyperedge(
            id="e_impl_i",
            sources=[b.id],
            target=final.id,
            rule=RuleInstance(IMPL_INTRO, {"A": "A", "B": "B"}),
        )
    )
    return g


# ---------------------------------------------------------------------------
# √2 is irrational
# ---------------------------------------------------------------------------

def case_sqrt2_irrational() -> TCIH:
    g = TCIH(
        title="√2 is irrational",
        description=(
            "Proof by contradiction: open the hypothesis '√2 = p/q with gcd=1', "
            "derive 2|p ∧ 2|q which contradicts the coprimality, then ⊥I "
            "discharges the temporary hypothesis."
        ),
    )
    H = "√2 = p/q ∧ gcd(p,q)=1"
    h = g.add_vertex(Vertex("h", H, frozenset({H}), "*", DIS))
    sq = g.add_vertex(Vertex("sq", "2q² = p²", frozenset({H}), "*", OPEN))
    even_p = g.add_vertex(Vertex("even_p", "2 | p", frozenset({H}), "*", OPEN))
    p4 = g.add_vertex(Vertex("p4", "p = 2k", frozenset({H}), "*", OPEN))
    even_q = g.add_vertex(Vertex("even_q", "2 | q", frozenset({H}), "*", OPEN))
    both = g.add_vertex(
        Vertex("both", "2 | p ∧ 2 | q", frozenset({H}), "*", OPEN)
    )
    bot = g.add_vertex(Vertex("bot", "⊥", frozenset({H}), "*", OPEN))
    final = g.add_vertex(Vertex("final", f"¬{H}", frozenset(), "*", OPEN))

    g.add_hyperedge(Hyperedge("e1", [h.id], sq.id, RuleInstance(STEP, {})))
    g.add_hyperedge(Hyperedge("e2", [sq.id], even_p.id, RuleInstance(STEP, {})))
    g.add_hyperedge(Hyperedge("e3", [even_p.id], p4.id, RuleInstance(STEP, {})))
    g.add_hyperedge(Hyperedge("e4", [p4.id, sq.id], even_q.id, RuleInstance(STEP, {})))
    g.add_hyperedge(
        Hyperedge(
            "e5",
            [even_p.id, even_q.id],
            both.id,
            RuleInstance(AND_INTRO, {"A": "2 | p", "B": "2 | q"}),
        )
    )
    g.add_hyperedge(Hyperedge("e6", [both.id], bot.id, RuleInstance(STEP, {})))
    g.add_hyperedge(
        Hyperedge(
            "e7",
            [bot.id],
            final.id,
            RuleInstance(BOT_INTRO, {"phi": H}),
        )
    )
    return g


# ---------------------------------------------------------------------------
# Mathematical induction
# ---------------------------------------------------------------------------

def case_induction() -> TCIH:
    g = TCIH(
        title="Induction: 1+2+…+n = n(n+1)/2",
        description=(
            "The induction axiom is a leaf vertex. The inductive hypothesis "
            "P(k) is opened and discharged by ⇒I to yield P(k) ⇒ P(k+1), "
            "the conjunction with the base case feeds into the axiom via MP."
        ),
    )
    base = g.add_vertex(Vertex("base", "P(0)", frozenset(), "ℕ", OPEN))
    pk = g.add_vertex(Vertex("pk", "P(k)", frozenset({"P(k)"}), "ℕ", DIS))
    pk1 = g.add_vertex(Vertex("pk1", "P(k+1)", frozenset({"P(k)"}), "ℕ", OPEN))
    step = g.add_vertex(Vertex("step", "P(k) ⇒ P(k+1)", frozenset(), "ℕ", OPEN))
    forall_step = g.add_vertex(
        Vertex("fastep", "(∀k. P(k) ⇒ P(k+1))", frozenset(), "ℕ", OPEN)
    )
    conj = g.add_vertex(
        Vertex("conj", "P(0) ∧ (∀k. P(k) ⇒ P(k+1))", frozenset(), "ℕ", OPEN)
    )
    ax = g.add_vertex(
        Vertex(
            "ax",
            "P(0) ∧ (∀k. P(k) ⇒ P(k+1)) ⇒ ∀n. P(n)",
            frozenset(),
            "ℕ",
            OPEN,
        )
    )
    final = g.add_vertex(Vertex("final", "∀n. P(n)", frozenset(), "ℕ", OPEN))

    g.add_hyperedge(Hyperedge("e_step", [pk.id], pk1.id, RuleInstance(STEP, {})))
    g.add_hyperedge(
        Hyperedge(
            "e_impl",
            [pk1.id],
            step.id,
            RuleInstance(IMPL_INTRO, {"A": "P(k)", "B": "P(k+1)"}),
        )
    )
    g.add_hyperedge(Hyperedge("e_forall", [step.id], forall_step.id, RuleInstance(STEP, {})))
    g.add_hyperedge(
        Hyperedge(
            "e_and",
            [base.id, forall_step.id],
            conj.id,
            RuleInstance(
                AND_INTRO,
                {"A": "P(0)", "B": "(∀k. P(k) ⇒ P(k+1))"},
            ),
        )
    )
    g.add_hyperedge(
        Hyperedge(
            "e_mp",
            [conj.id, ax.id],
            final.id,
            RuleInstance(
                MODUS_PONENS,
                {
                    "P": "P(0) ∧ (∀k. P(k) ⇒ P(k+1))",
                    "Q": "∀n. P(n)",
                },
            ),
        )
    )
    return g


# ---------------------------------------------------------------------------
# Geometric pigeonhole
# ---------------------------------------------------------------------------

def case_pigeon() -> TCIH:
    g = TCIH(
        title="Pigeonhole principle (geometric)",
        description=(
            "Five points inside an equilateral triangle of side 2 force two "
            "points within distance 1. The schema R_pigeon is parameterised "
            "by n and m; the substitution records the choice n=5, m=4, and "
            "the side condition n > m is verified."
        ),
    )
    tri = g.add_vertex(Vertex("tri", "objects(5)", frozenset(), "Geom", OPEN))
    sub = g.add_vertex(Vertex("sub", "boxes(4)", frozenset(), "Geom", OPEN))
    asg = g.add_vertex(Vertex("asg", "assigned(5, 4)", frozenset(), "Geom", OPEN))
    out = g.add_vertex(
        Vertex("out", "∃ box with ≥2 objects", frozenset(), "Geom", OPEN)
    )

    g.add_hyperedge(
        Hyperedge(
            "e_pigeon",
            [tri.id, sub.id, asg.id],
            out.id,
            RuleInstance(PIGEON, {"n": "5", "m": "4"}),
        )
    )
    return g


# ---------------------------------------------------------------------------
# gcd linear combination
# ---------------------------------------------------------------------------

def case_gcd() -> TCIH:
    g = TCIH(
        title="gcd(a,b) divides ax + by",
        description=(
            "Six hyperedges: definitional gcd-divisibility, multiplicative "
            "closure parameterised by x and y, then ∧I and additive closure."
        ),
    )
    d_a = g.add_vertex(Vertex("d_a", "d | a", frozenset(), "ℤ", OPEN))
    d_b = g.add_vertex(Vertex("d_b", "d | b", frozenset(), "ℤ", OPEN))
    xy = g.add_vertex(Vertex("xy", "x, y ∈ ℤ", frozenset(), "ℤ", OPEN))
    d_ax = g.add_vertex(Vertex("d_ax", "d | ax", frozenset(), "ℤ", OPEN))
    d_by = g.add_vertex(Vertex("d_by", "d | by", frozenset(), "ℤ", OPEN))
    both = g.add_vertex(Vertex("both", "d | ax ∧ d | by", frozenset(), "ℤ", OPEN))
    final = g.add_vertex(Vertex("final", "d | (ax + by)", frozenset(), "ℤ", OPEN))

    g.add_hyperedge(Hyperedge("e_mul_a", [d_a.id, xy.id], d_ax.id, RuleInstance(STEP, {})))
    g.add_hyperedge(Hyperedge("e_mul_b", [d_b.id, xy.id], d_by.id, RuleInstance(STEP, {})))
    g.add_hyperedge(
        Hyperedge(
            "e_and",
            [d_ax.id, d_by.id],
            both.id,
            RuleInstance(AND_INTRO, {"A": "d | ax", "B": "d | by"}),
        )
    )
    g.add_hyperedge(Hyperedge("e_add", [both.id], final.id, RuleInstance(STEP, {})))
    return g


# ---------------------------------------------------------------------------
# Modus Tollens
# ---------------------------------------------------------------------------

def case_modus_tollens() -> TCIH:
    """P⇒Q, ¬Q ⊢ ¬P, derived through proof by contradiction.

    Assume P, derive Q via MP, contradict ¬Q to obtain ⊥, then ¬I discharges P.
    """
    g = TCIH(
        title="Modus Tollens",
        description=(
            "Derives ¬P from {P ⇒ Q, ¬Q}. Open P as a temporary hypothesis, "
            "use MP and ¬E to reach ⊥, then ¬I discharges P. Exercises a "
            "nested-hypothesis pattern similar to proof by contradiction."
        ),
    )
    pimplq = g.add_vertex(Vertex("pimplq", "P ⇒ Q", frozenset(), "*", OPEN))
    notq = g.add_vertex(Vertex("notq", "¬Q", frozenset(), "*", OPEN))
    p = g.add_vertex(Vertex("p", "P", frozenset({"P"}), "*", DIS))
    q = g.add_vertex(Vertex("q", "Q", frozenset({"P"}), "*", OPEN))
    bot = g.add_vertex(Vertex("bot", "⊥", frozenset({"P"}), "*", OPEN))
    final = g.add_vertex(Vertex("final", "¬(P)", frozenset(), "*", OPEN))

    g.add_hyperedge(
        Hyperedge(
            "e_mp",
            [p.id, pimplq.id],
            q.id,
            RuleInstance(MODUS_PONENS, {"P": "P", "Q": "Q"}),
        )
    )
    g.add_hyperedge(
        Hyperedge(
            "e_neg",
            [q.id, notq.id],
            bot.id,
            RuleInstance(NOT_ELIM, {"A": "Q"}),
        )
    )
    g.add_hyperedge(
        Hyperedge(
            "e_ni",
            [bot.id],
            final.id,
            RuleInstance(NOT_INTRO, {"A": "P"}),
        )
    )
    return g


# ---------------------------------------------------------------------------
# Hypothetical syllogism
# ---------------------------------------------------------------------------

def case_hypothetical_syllogism() -> TCIH:
    """A⇒B, B⇒C ⊢ A⇒C — exercises ⇒I discharging a hypothesis used twice."""
    g = TCIH(
        title="Hypothetical syllogism",
        description=(
            "Derives A ⇒ C from {A ⇒ B, B ⇒ C}. Open A as a temporary "
            "hypothesis, chain two MP applications to get C, then ⇒I "
            "discharges A. The discharge-δ check verifies that the source "
            "hypothesis is consumed exactly once."
        ),
    )
    aimplb = g.add_vertex(Vertex("aimplb", "A ⇒ B", frozenset(), "*", OPEN))
    bimplc = g.add_vertex(Vertex("bimplc", "B ⇒ C", frozenset(), "*", OPEN))
    a = g.add_vertex(Vertex("a", "A", frozenset({"A"}), "*", DIS))
    b = g.add_vertex(Vertex("b", "B", frozenset({"A"}), "*", OPEN))
    c = g.add_vertex(Vertex("c", "C", frozenset({"A"}), "*", OPEN))
    final = g.add_vertex(Vertex("final", "A ⇒ C", frozenset(), "*", OPEN))

    g.add_hyperedge(
        Hyperedge(
            "e_mp1",
            [a.id, aimplb.id],
            b.id,
            RuleInstance(MODUS_PONENS, {"P": "A", "Q": "B"}),
        )
    )
    g.add_hyperedge(
        Hyperedge(
            "e_mp2",
            [b.id, bimplc.id],
            c.id,
            RuleInstance(MODUS_PONENS, {"P": "B", "Q": "C"}),
        )
    )
    g.add_hyperedge(
        Hyperedge(
            "e_ii",
            [c.id],
            final.id,
            RuleInstance(IMPL_INTRO, {"A": "A", "B": "C"}),
        )
    )
    return g


# ---------------------------------------------------------------------------
# Transitivity of equality
# ---------------------------------------------------------------------------

def case_equality_transitivity() -> TCIH:
    """a=b, b=c, c=d ⊢ a=d — exercises the EqTrans schema parameterically."""
    g = TCIH(
        title="Transitivity of equality (chained)",
        description=(
            "Chains the EqTrans schema twice to derive a = d from "
            "{a = b, b = c, c = d}. The substitution carries the parameter "
            "values, distinguishing each application."
        ),
    )
    ab = g.add_vertex(Vertex("ab", "a = b", frozenset(), "*", OPEN))
    bc = g.add_vertex(Vertex("bc", "b = c", frozenset(), "*", OPEN))
    cd = g.add_vertex(Vertex("cd", "c = d", frozenset(), "*", OPEN))
    ac = g.add_vertex(Vertex("ac", "a = c", frozenset(), "*", OPEN))
    ad = g.add_vertex(Vertex("ad", "a = d", frozenset(), "*", OPEN))

    g.add_hyperedge(
        Hyperedge(
            "e_t1",
            [ab.id, bc.id],
            ac.id,
            RuleInstance(EQ_TRANS, {"a": "a", "b": "b", "c": "c"}),
        )
    )
    g.add_hyperedge(
        Hyperedge(
            "e_t2",
            [ac.id, cd.id],
            ad.id,
            RuleInstance(EQ_TRANS, {"a": "a", "b": "c", "c": "d"}),
        )
    )
    return g


# ---------------------------------------------------------------------------
# Euclid: infinitude of primes
# ---------------------------------------------------------------------------

def case_euclid_primes() -> TCIH:
    """There are infinitely many primes — Euclid's classical proof by
    contradiction.
    """
    H = "primes are finite: {p₁, …, pₙ}"
    g = TCIH(
        title="Euclid: infinitely many primes",
        description=(
            "Open the hypothesis 'primes are finite', construct N = p₁⋯pₙ+1, "
            "case-split on whether N is prime, derive a contradiction in "
            "either case, then ¬I discharges the finiteness assumption."
        ),
    )
    h = g.add_vertex(Vertex("h", H, frozenset({H}), "ℤ", DIS))
    N = g.add_vertex(Vertex("N", "N = p₁·p₂·…·pₙ + 1", frozenset({H}), "ℤ", OPEN))
    no_pi = g.add_vertex(Vertex("no_pi", "no pᵢ divides N", frozenset({H}), "ℤ", OPEN))
    prime_q = g.add_vertex(Vertex("prime_q", "N is prime, or has a prime factor q ∉ {pᵢ}", frozenset({H}), "ℤ", OPEN))
    new_prime = g.add_vertex(Vertex("new_prime", "∃ prime q ∉ {p₁,…,pₙ}", frozenset({H}), "ℤ", OPEN))
    bot = g.add_vertex(Vertex("bot", "⊥", frozenset({H}), "*", OPEN))
    final = g.add_vertex(Vertex("final", f"¬({H})", frozenset(), "*", OPEN))

    g.add_hyperedge(Hyperedge("e1", [h.id], N.id, RuleInstance(STEP, {})))
    g.add_hyperedge(Hyperedge("e2", [N.id], no_pi.id, RuleInstance(STEP, {})))
    g.add_hyperedge(Hyperedge("e3", [no_pi.id], prime_q.id, RuleInstance(STEP, {})))
    g.add_hyperedge(Hyperedge("e4", [prime_q.id], new_prime.id, RuleInstance(STEP, {})))
    g.add_hyperedge(Hyperedge("e5", [new_prime.id, h.id], bot.id, RuleInstance(STEP, {})))
    g.add_hyperedge(
        Hyperedge(
            "e6",
            [bot.id],
            final.id,
            RuleInstance(NOT_INTRO, {"A": H}),
        )
    )
    return g


# ---------------------------------------------------------------------------
# De Morgan: ¬A ∨ ¬B ⊢ ¬(A ∧ B)
# ---------------------------------------------------------------------------

def case_de_morgan() -> TCIH:
    """¬A ∨ ¬B ⊢ ¬(A ∧ B) — short natural deduction with case analysis collapsed
    into a single STEP, ending with ¬I.
    """
    g = TCIH(
        title="De Morgan: ¬A ∨ ¬B ⊢ ¬(A ∧ B)",
        description=(
            "Open A ∧ B as a temporary hypothesis. The disjunction ¬A ∨ ¬B, "
            "combined with A and B obtained by ∧-elimination of the "
            "hypothesis, leads to ⊥ by case analysis. ¬I then discharges "
            "the hypothesis."
        ),
    )
    disj = g.add_vertex(Vertex("disj", "¬A ∨ ¬B", frozenset(), "*", OPEN))
    H = "A ∧ B"
    h = g.add_vertex(Vertex("h", H, frozenset({H}), "*", DIS))
    bot = g.add_vertex(Vertex("bot", "⊥", frozenset({H}), "*", OPEN))
    final = g.add_vertex(Vertex("final", f"¬({H})", frozenset(), "*", OPEN))

    # case analysis collapsed into a single STEP for the demo
    g.add_hyperedge(
        Hyperedge(
            "e_case",
            [disj.id, h.id],
            bot.id,
            RuleInstance(STEP, {}),
        )
    )
    g.add_hyperedge(
        Hyperedge(
            "e_ni",
            [bot.id],
            final.id,
            RuleInstance(NOT_INTRO, {"A": H}),
        )
    )
    return g


# ---------------------------------------------------------------------------
# Disjunction introduction (left/right)
# ---------------------------------------------------------------------------

def case_or_intro() -> TCIH:
    """From A derive A ∨ B and B ∨ A — exercises both ∨I_L and ∨I_R."""
    g = TCIH(
        title="Disjunction introduction",
        description=(
            "From a single premise A, ∨I_L derives A ∨ B and ∨I_R derives "
            "B ∨ A. The parameter B is recorded in the substitution."
        ),
    )
    a = g.add_vertex(Vertex("a", "A", frozenset(), "*", OPEN))
    left = g.add_vertex(Vertex("left", "A ∨ B", frozenset(), "*", OPEN))
    right = g.add_vertex(Vertex("right", "B ∨ A", frozenset(), "*", OPEN))

    g.add_hyperedge(
        Hyperedge(
            "e_l",
            [a.id],
            left.id,
            RuleInstance(OR_INTRO_L, {"A": "A", "B": "B"}),
        )
    )
    g.add_hyperedge(
        Hyperedge(
            "e_r",
            [a.id],
            right.id,
            RuleInstance(OR_INTRO_R, {"A": "B", "B": "A"}),
        )
    )
    return g


CASE_STUDIES: Dict[str, callable] = {
    "modus_ponens": case_modus_ponens,
    "modus_tollens": case_modus_tollens,
    "hypothetical_syllogism": case_hypothetical_syllogism,
    "equality_transitivity": case_equality_transitivity,
    "or_intro": case_or_intro,
    "de_morgan": case_de_morgan,
    "hilbert": case_hilbert_deduction,
    "folding_counterexample": case_folding_counterexample,
    "sqrt2": case_sqrt2_irrational,
    "euclid_primes": case_euclid_primes,
    "induction": case_induction,
    "pigeon": case_pigeon,
    "gcd": case_gcd,
}


def case_study_titles() -> List[Dict[str, str]]:
    return [
        {"slug": slug, "title": fn().title}
        for slug, fn in CASE_STUDIES.items()
    ]
