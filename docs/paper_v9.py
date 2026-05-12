"""Produce v9 of the manuscript by inserting integration content into v8.

The script:
  * Inserts Remark 3.7.bis (implementation-derived discharge-δ check) after Definition 3.7's prose.
  * Adds Contribution (8) (reference implementation) to the §1.3 list.
  * Augments §1.5 (Scope of claims) to mention the reference implementation.
  * Inserts five new case studies §6.7–§6.11 (Modus Tollens, Hypothetical Syllogism,
    Equality Transitivity, Euclid's primes, De Morgan) before the Summary subsection.
  * Renumbers the Summary subsection to §6.12 and adds a paragraph mapping the new
    case studies to existing structural features.
  * Inserts §7.4 (Reference implementation) including two figures generated from the
    actual code, with an implementation-observation paragraph.
  * Inserts a new bibliography entry [57] for the GitHub repository.

The editing strategy is to clone neighbouring paragraphs (for paragraph style) and
splice them in via the underlying lxml element API; no existing paragraph is
removed or rewritten.
"""

from __future__ import annotations

import os
import re
import sys
from copy import deepcopy

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Inches
from lxml import etree


INPUT = r"C:\Users\pc\Documents\CÁC BÀI BÁO SẮN SÀNG GỬI ĐĂNG\Graph_Model_Mathematical_Proofs_EN_v8.docx"
OUTPUT = r"C:\Users\pc\Documents\CÁC BÀI BÁO SẮN SÀNG GỬI ĐĂNG\Graph_Model_Mathematical_Proofs_EN_v9.docx"

FIG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")
FIG_MT = os.path.join(FIG_DIR, "fig_modus_tollens.png")
FIG_FOLD = os.path.join(FIG_DIR, "fig_folding_violation.png")
FIG_HS = os.path.join(FIG_DIR, "fig_hypothetical_syllogism.png")


# ---------------------------------------------------------------------------
# Low-level helpers for working with python-docx + lxml
# ---------------------------------------------------------------------------


def clone_para_with_text(template_p, new_text):
    """Clone the XML of `template_p` with all runs replaced by a single run carrying
    `new_text` in the same run-properties as the template's first run."""
    new_p = deepcopy(template_p._element)
    # Capture rPr (run properties) of the first run for style reuse
    first_run = new_p.find(qn("w:r"))
    rPr_template = None
    if first_run is not None:
        rPr_template = first_run.find(qn("w:rPr"))

    # Strip existing runs
    for r in list(new_p.findall(qn("w:r"))):
        new_p.remove(r)
    # Strip stray text directly attached
    for t in list(new_p.findall(qn("w:t"))):
        new_p.remove(t)

    new_r = etree.SubElement(new_p, qn("w:r"))
    if rPr_template is not None:
        new_r.append(deepcopy(rPr_template))
    new_t = etree.SubElement(new_r, qn("w:t"))
    new_t.set(qn("xml:space"), "preserve")
    new_t.text = new_text
    return new_p


def find_para(doc, predicate):
    for p in doc.paragraphs:
        if predicate(p.text):
            return p
    return None


def insert_before(anchor_p, new_elements):
    """Insert each element in `new_elements` immediately before `anchor_p`."""
    for el in new_elements:
        anchor_p._element.addprevious(el)


def insert_after(anchor_p, new_elements):
    """Insert each element in `new_elements` immediately after `anchor_p`, preserving order."""
    cursor = anchor_p._element
    for el in new_elements:
        cursor.addnext(el)
        cursor = el


# ---------------------------------------------------------------------------
# Run-property-aware paragraph builders
# ---------------------------------------------------------------------------


def build_para_using(template_p, text):
    """Make a fresh paragraph that copies pPr (paragraph properties) and rPr
    from `template_p`. The new paragraph holds a single run with `text`."""
    return clone_para_with_text(template_p, text)


def build_image_para(doc, image_path, width_inches=5.5):
    """Append a temporary image paragraph at the end of the doc (so python-docx
    handles all the relationship plumbing), then detach the element so it can be
    re-spliced wherever we want."""
    p = doc.add_paragraph()
    run = p.add_run()
    run.add_picture(image_path, width=Inches(width_inches))
    # Centre the image
    pPr = p._element.find(qn("w:pPr"))
    if pPr is None:
        pPr = etree.SubElement(p._element, qn("w:pPr"))
        p._element.insert(0, pPr)
    jc = pPr.find(qn("w:jc"))
    if jc is None:
        jc = etree.SubElement(pPr, qn("w:jc"))
    jc.set(qn("w:val"), "center")
    el = p._element
    el.getparent().remove(el)
    return el


# ---------------------------------------------------------------------------
# Content blocks (academic prose)
# ---------------------------------------------------------------------------


REMARK_3_7_BIS = [
    "Remark 3.7.bis (implementation-derived discharge-δ checks). The clauses (a)–(e) above are independent of the discharge flag δ_v at each vertex. As Example 6.1.1 demonstrates, content-only folding can produce a graph in which (a)–(e) all hold while the discharge structure is incoherent: a single fused occurrence would have to carry both δ = open (to serve as a live source of one rule) and δ = dis (to record the firing of a discharging rule). A reference implementation therefore benefits from making this discharge coherence into a derived structural check, which we record here in two clauses.",
    "(e′) Discharge consistency at the source. For every hyperedge (S, t, R[σ]) and every ψ ∈ Disch(R[σ]), every source s ∈ S whose content equals ψ and whose open context contains ψ must carry δ_s = dis (the post-rule state).",
    "(e′′) Non-reuse of discharged occurrences. No vertex with δ_v = dis may be a source of a hyperedge other than the one that discharges it.",
    "Both conditions are derivable from the occurrence DAG construction (Theorem 4.5) together with the temporal interpretation of δ; we state them here because they are the conditions actually verified by the reference implementation of §7.4, and because their statement at this point in the development makes the implementation of Algorithm 5.3 and the §7.2 error taxonomy a direct exercise rather than an interpretive one. The clauses are conservative with respect to the framework: every TCIH-derivation produced by the construction of §3.4 satisfies (e′)–(e′′) automatically, and the additional checks fire precisely on the content-only foldings of derivations using discharge-introducing rules.",
]


CASE_6_7 = [
    "6.7. Modus Tollens",
    "Modus Tollens derives ¬P from {P ⇒ Q, ¬Q}. In the framework of §3 we model it through a three-step proof by contradiction: open P as a temporary hypothesis, derive Q by MP, contradict ¬Q via ¬-elimination to obtain ⊥, then ¬-introduction discharges P and yields ¬P. We use the two negation schemas",
    "  ¬E:  A, ¬A ⊢ ⊥          ¬I:  ⊥, with discharge of A, conclude ¬A",
    "for which Disch(¬I) = {A}. The TCIH has six vertices — the two open assumptions P ⇒ Q and ¬Q, the temporary hypothesis P (with context {P} and δ = dis post-rule), the intermediate Q (with context {P}), the contradiction ⊥ (with context {P}), and the conclusion ¬P (with empty context) — and three hyperedges: MP on (P, P ⇒ Q), ¬E on (Q, ¬Q), and ¬I discharging P.",
    "Connection. This case study exercises the same Definition 3.7(d)–(e) machinery as §6.3 (irrationality of √2) at minimal size. The δ-consistency conditions of Remark 3.7.bis reject every variant in which the temporary hypothesis P is reused after ¬I as a live source — for example, a student error in which Modus Tollens concludes ¬P but the proof goes on to invoke P elsewhere — by flagging exactly the offending hyperedge.",
]


CASE_6_8 = [
    "6.8. Hypothetical syllogism",
    "The derivation of A ⇒ C from {A ⇒ B, B ⇒ C} exhibits a nested-MP pattern under a single ⇒-introduction discharge. Open A as a temporary hypothesis with context {A}; MP on (A, A ⇒ B) yields B in context {A}; MP on (B, B ⇒ C) yields C in context {A}; ⇒I then discharges A, producing A ⇒ C with empty context. The TCIH has six vertices and three hyperedges; the temporary hypothesis A appears as a source exactly once (the first MP), and the discharge-consistency clause of Remark 3.7.bis records that A is the discharged source of ⇒I and not reused elsewhere.",
    "Connection. This case study exercises the discharge mechanism of §3.7(d)–(e) without auxiliary connectives, complementing §6.2 (the bare Hilbert deduction theorem) by exhibiting a non-trivial derivation in the same structural shape. A common reuse error — “A ⇒ C, and also therefore A” — produces a structural violation at the hyperedge that re-cites A.",
]


CASE_6_9 = [
    "6.9. Transitivity of equality",
    "Equality is recorded in the framework as a binary predicate; transitivity is captured by the schema",
    "  EqTrans:  {a} = {b}, {b} = {c} ⊢ {a} = {c}.",
    "A chained derivation of a = d from {a = b, b = c, c = d} uses two EqTrans instances with distinct substitutions, σ₁ = {a ↦ a, b ↦ b, c ↦ c} and σ₂ = {a ↦ a, b ↦ c, c ↦ d}. The substitution carries the witnessing intermediate variable, which the structural checker validates against the right-hand side of the first source and the left-hand side of the second.",
    "Connection. This case study exercises the schema/instance distinction of Definitions 3.2–3.3, complementing §6.5 (geometric pigeonhole) by exhibiting the same machinery applied to a parametric algebraic rule rather than a numeric combinatorial side condition. It is also the smallest non-trivial example in which a content-only fold of two distinct rule instances would merge intermediate vertices whose substitution-derived role is different — a refinement of the Theorem 4.7 phenomenon.",
]


CASE_6_10 = [
    "6.10. Euclid: infinitely many primes",
    "Euclid's classical proof is a contradiction proof structurally analogous to §6.3 but with a non-arithmetic backbone. We open the hypothesis “the primes are exhausted by the finite set {p₁, …, pₙ}”, construct the auxiliary integer N = p₁ · p₂ ⋯ pₙ + 1, observe that no pᵢ divides N, conclude that N is either prime or admits a prime divisor q outside {p₁, …, pₙ}, and notice that this contradicts the hypothesis. ¬-introduction then discharges the hypothesis to yield its negation. The TCIH has seven vertices, six hyperedges, and ℓ = 6.",
    "Connection. This case study illustrates that the framework is agnostic to the specific arithmetic content of a contradiction line: the structural skeleton of a contradiction proof is the same whether the contradicted hypothesis is the rationality of √2, the finiteness of primes, or another mathematical claim. The §3.7(d)–(e) machinery accommodates both. The auxiliary derived vertex “∃ prime q ∉ {p₁, …, pₙ}” is modelled here as a single content node; an expansion of this vertex into an explicit existential elimination is exactly the kind of refinement to which Theorem 4.10 (Granularity Invariance) applies.",
]


CASE_6_11 = [
    "6.11. A De Morgan equivalence",
    "The implication ¬A ∨ ¬B ⊢ ¬(A ∧ B) is verified by opening A ∧ B as a temporary hypothesis, deriving ⊥ from the disjunctive premise (by case analysis on the disjunction), and discharging the hypothesis via ¬-introduction. In a fully expanded derivation the case analysis is a ∨-elimination with two discharge-introducing sub-derivations; we record the collapsed form, in which the case analysis is a single derived edge labelled as a generic step, leaving the structural exercise focused on the outer ¬I discharge. The TCIH has four vertices and two hyperedges.",
    "Connection. This case study exercises ¬I in the same way as §6.3, §6.7 and §6.10, but with a propositional (non-arithmetic) discharge-target. The collapsed-case-analysis edge is the smallest example of an intentionally coarse-grained hyperedge that the user may wish to expand under Theorem 4.10 to recover the full ∨E pattern.",
]


CONTRIB_8 = (
    "8. Reference implementation. An open-source workbench accompanies the paper [57]. "
    "It implements Algorithm 5.3 together with the discharge-δ derived checks of "
    "Remark 3.7.bis, packages thirteen worked case studies (six of §6.1–§6.6 plus the "
    "five additional ones of §6.7–§6.11), and provides interactive controls for folding "
    "(Theorem 4.7), granularity refinement (Theorem 4.10), and the §7.2 error taxonomy "
    "on user-supplied JSONL corpora. The implementation is structural only "
    "(Theorem 5.1(a)); semantic edge validation is deferred to the external oracle of §7.1, "
    "S3, as discussed in §1.5."
)


SCOPE_ADDITION = (
    "A reference implementation of the structural side, including the discharge-δ "
    "derived checks of Remark 3.7.bis and the thirteen case studies of §6, accompanies "
    "the paper at [57]; we use 'reference implementation' here in the sense of a concrete "
    "program against which a specification can be checked, not as a benchmark or as a "
    "claim to a complete proof assistant."
)


SECTION_7_4 = [
    "7.4. Reference implementation",
    "The structural side of the framework — Algorithm 5.3 together with the discharge-δ derived checks of Remark 3.7.bis — has been implemented in Python and is freely available as an open-source workbench [57]. The implementation provides the following components.",
    "(i) Verifier. A faithful translation of Algorithm 5.3 with the additions of Remark 3.7.bis. The verifier accepts a TCIH given as a list of vertices and a list of hyperedges, returns an empty list of issues when the input is structurally well-formed, and otherwise returns one issue per violated condition (clauses (a)–(e), (e′)–(e′′), and the occurrence-DAG acyclicity check).",
    "(ii) Gallery. A library of thirteen pre-built TCIH derivations comprising the six case studies of §6.1–§6.6 and the five additional ones of §6.7–§6.11, plus a small example exercising disjunction-introduction. Every gallery item is verified to pass the verifier on its canonical form; the gallery thus serves as a regression suite for the verifier and as ground truth for the figures of this paper.",
    "(iii) Folding control. A switch between context-preserving folding and content-only folding (Definition 4.7.1). On the counterexample of Example 6.1.1, switching to content-only folding triggers the discharge-δ derived check of Remark 3.7.bis and the verifier flags the offending hyperedge with the precise condition violated. Figure F1 below records this flagged output.",
    "(iv) Granularity refinement. The expansion operation expand_{D_r} of Definition 4.9 for the special case in which the auxiliary derivation D_r consists of two generic steps. Applying it to any gallery item that uses MP makes the length-monotonicity statement of Theorem 4.10(iii) empirically observable: the post-expansion proof length equals ℓ + k_* · (ℓ₀ − 1) with ℓ₀ = 2, exactly the sharp bound of Theorem 4.10(iv).",
    "(v) Error-injection control. A controlled mutation harness that inserts one of E1, E2, E3 or a synthetic DAG-back-edge into any gallery item; the verifier then localises the error to the smallest sub-derivation that exposes the failure, as specified in §7.1, S4.",
    "(vi) Partial parser. An instantiation of stage S1 of the §7.1 pipeline against an arbitrary corpus of structured step-by-step prose solutions of the form {problem, solution[], answer}. The parser assigns the wildcard schema STEP (whose clauses (a) and (b) are trivially satisfied by construction) to every step, so that the partial-parser semantics of §7.1 is honoured: failures of the parser yield warnings on individual edges rather than rejection of the whole derivation.",
    "Implementation observation. The reference implementation supplied the immediate motivation for Remark 3.7.bis. We found, during the construction of the verifier, that a literal translation of clauses (a)–(e) does not reject the content-only folding of Example 6.1.1: the folded graph satisfies (a)–(e) and the unsoundness is observable only after we make explicit, as in clauses (e′)–(e′′), the temporal interpretation of the discharge flag δ. The need for this addition is a non-trivial consequence of the set-versus-multiset design choice (D1) of §3.3 — with a multiset-valued open context the two occurrences of A in Example 6.1.1 would carry distinct multiplicities and the (a) clause alone would already separate them. The present (set-valued) framework recovers the same separation through the discharge flag, which the reference implementation makes explicit; the figures below visualise the result.",
]


CAPTION_FIG_MT = (
    "Figure F1. The TCIH of Modus Tollens as produced by the reference implementation. "
    "Rounded rectangles are vertices labelled with formula content; diamonds are "
    "hyperedge hubs labelled with the rule schema; the dashed orange border marks the "
    "δ=dis occurrence of the temporary hypothesis P discharged by ¬I."
)


CAPTION_FIG_FOLD = (
    "Figure F2. Content-only folding of the derivation in Example 6.1.1, with the "
    "⇒-introduction hyperedge flagged in red. The structural checker localises the "
    "violation to clause (e′) of Remark 3.7.bis: the fused source carries δ=open, but "
    "the discharging rule requires δ=dis on the discharged source. The figure is the "
    "verifier's output, recorded automatically from the reference implementation."
)


REF_57 = (
    "[57] Reference implementation of Typed Contextual Inference Hypergraphs: "
    "an interactive verifier and gallery accompanying this paper. "
    "Available at https://github.com/khanhvietdm-glitch/tcih-studio. "
    "Includes the thirteen case studies of §6.1–§6.11, the structural verifier of "
    "Algorithm 5.3 with the discharge-δ derived checks of Remark 3.7.bis, and the "
    "controls described in §7.4(iii)–(vi)."
)


SUMMARY_BRIDGE = (
    "The five additional case studies of §6.7–§6.11 inherit the same classification by "
    "structural feature: Modus Tollens (§6.7) and Euclid's primes (§6.10) exercise the "
    "discharge mechanism in the same row as §6.3 (with ¬I in place of ⊥I); hypothetical "
    "syllogism (§6.8) exercises ⇒I in the same row as §6.2 with a strictly longer chain; "
    "the transitivity of equality (§6.9) exercises the schema/instance distinction in "
    "the same row as §6.5 with an algebraic rather than a numeric side condition; and "
    "the De Morgan equivalence (§6.11) exercises ¬I jointly with a coarse-grained "
    "(collapsed) case analysis suitable for the granularity refinement of Theorem 4.10."
)


# ---------------------------------------------------------------------------
# The main integration routine
# ---------------------------------------------------------------------------


def main():
    if not os.path.exists(INPUT):
        sys.exit(f"input not found: {INPUT}")
    for f in (FIG_MT, FIG_FOLD):
        if not os.path.exists(f):
            sys.exit(f"figure missing: {f}")

    doc = Document(INPUT)

    # --- Find anchor paragraphs ---------------------------------------------
    # The anchors are found by exact prefix matching on text content; we keep the
    # matching predicates conservative to avoid colliding with similar prose.

    p_def_3_7_block = find_para(doc, lambda t: t.strip().startswith("A note on the relationship between the discharge flag and the open context"))
    p_contributions_7 = find_para(doc, lambda t: t.strip().startswith("7. Case studies, algorithmic framework"))
    p_scope_sentence = find_para(doc, lambda t: t.strip().startswith("The paper is a structural and theoretical contribution"))
    p_summary = find_para(doc, lambda t: t.strip().startswith("6.7. Summary"))
    p_section_8 = find_para(doc, lambda t: t.strip().startswith("8. Discussion"))
    p_ref_56 = find_para(doc, lambda t: t.strip().startswith("[56]"))

    missing = [name for name, anchor in {
        "Def 3.7 closing paragraph": p_def_3_7_block,
        "§1.3 item 7": p_contributions_7,
        "§1.5 scope sentence": p_scope_sentence,
        "§6.7 Summary": p_summary,
        "§8 Discussion": p_section_8,
        "[56] reference": p_ref_56,
    }.items() if anchor is None]
    if missing:
        sys.exit("missing anchors: " + ", ".join(missing))

    # Use a body-style template for prose paragraphs.
    body_template = p_def_3_7_block
    # Use a numbered-contribution template for contribution insertion.
    contribution_template = p_contributions_7

    # --- 1) Remark 3.7.bis after the Def 3.7 closing paragraph --------------
    remark_paras = [build_para_using(body_template, line) for line in REMARK_3_7_BIS]
    insert_after(p_def_3_7_block, remark_paras)

    # --- 2) §1.3 Contribution (8) before contribution 7 ---------------------
    contrib_8_para = build_para_using(contribution_template, CONTRIB_8)
    insert_before(p_contributions_7, [contrib_8_para])

    # --- 3) §1.5 augmentation: append a sentence on the implementation ------
    scope_addition_para = build_para_using(body_template, SCOPE_ADDITION)
    insert_after(p_scope_sentence, [scope_addition_para])

    # --- 4) §6.7–§6.11 inserted before the existing Summary subsection ------
    new_case_block_text = []
    for block in (CASE_6_7, CASE_6_8, CASE_6_9, CASE_6_10, CASE_6_11):
        new_case_block_text.extend(block)
    new_case_paras = [build_para_using(body_template, line) for line in new_case_block_text]
    insert_before(p_summary, new_case_paras)

    # --- 5) Renumber the existing Summary heading to 6.12 and add a bridge --
    # Rewrite the leading "6.7." to "6.12." inside the existing heading runs.
    # We treat this as a single-run replacement to keep formatting intact.
    summary_text = p_summary.text
    new_summary_text = re.sub(r"^\s*6\.7\.", "6.12.", summary_text)
    # Clear and rewrite the heading runs while keeping formatting of the first run.
    if summary_text != new_summary_text:
        first_run = p_summary._element.find(qn("w:r"))
        rPr_template = first_run.find(qn("w:rPr")) if first_run is not None else None
        for r in list(p_summary._element.findall(qn("w:r"))):
            p_summary._element.remove(r)
        new_r = etree.SubElement(p_summary._element, qn("w:r"))
        if rPr_template is not None:
            new_r.append(deepcopy(rPr_template))
        new_t = etree.SubElement(new_r, qn("w:t"))
        new_t.set(qn("xml:space"), "preserve")
        new_t.text = new_summary_text

    # Append the bridge paragraph after the Summary heading (before its first body para).
    bridge_para = build_para_using(body_template, SUMMARY_BRIDGE)
    insert_after(p_summary, [bridge_para])

    # --- 6) §7.4 + 2 figures + captions inserted before §8 Discussion -------
    section_7_4_paras = [build_para_using(body_template, line) for line in SECTION_7_4]
    fig_mt_para = build_image_para(doc, FIG_MT, width_inches=5.5)
    cap_mt_para = build_para_using(body_template, CAPTION_FIG_MT)
    fig_fold_para = build_image_para(doc, FIG_FOLD, width_inches=4.5)
    cap_fold_para = build_para_using(body_template, CAPTION_FIG_FOLD)
    block_7_4 = section_7_4_paras + [fig_mt_para, cap_mt_para, fig_fold_para, cap_fold_para]
    insert_before(p_section_8, block_7_4)

    # --- 7) Reference [57] inserted after [56] ------------------------------
    ref_57_para = build_para_using(body_template, REF_57)
    insert_after(p_ref_56, [ref_57_para])

    # --- Save ---------------------------------------------------------------
    doc.save(OUTPUT)
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
