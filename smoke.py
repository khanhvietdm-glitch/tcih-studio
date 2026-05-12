"""Quick smoke test: run StructuralCheck on every case study and the parser."""

import os
import sys
import io

# Force UTF-8 stdout on Windows consoles
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "tcih_demo.settings")

import django
django.setup()

from core.casestudies import CASE_STUDIES
from core.rules import DEFAULT_LIBRARY
from core.tcih import (
    structural_check,
    content_only_fold,
    context_preserving_fold,
    proof_length,
)
from core.parser import parse_solution


def run_case(name, fn):
    g = fn()
    issues = structural_check(g, DEFAULT_LIBRARY)
    print(f"\n[{name}] {g.title}")
    print(f"  V={len(g.vertices)} E={len(g.hyperedges)} ℓ={proof_length(g)}")
    if issues:
        print(f"  ✗ {len(issues)} structural issues:")
        for it in issues:
            print(f"    - {it.code} {it.condition}: {it.message[:120]}")
    else:
        print("  ✓ clean")


def main():
    print("== Case studies (original) ==")
    for name, fn in CASE_STUDIES.items():
        run_case(name, fn)

    print("\n== Folding the counterexample ==")
    g = CASE_STUDIES["folding_counterexample"]()
    print("Original:", len(structural_check(g, DEFAULT_LIBRARY)), "issues")
    gp = context_preserving_fold(g)
    print("Context-preserving fold:", len(structural_check(gp, DEFAULT_LIBRARY)), "issues")
    gc = content_only_fold(g)
    issues = structural_check(gc, DEFAULT_LIBRARY)
    print(f"Content-only fold: {len(issues)} issues")
    for it in issues:
        print(f"  - {it.code} {it.condition}: {it.message[:160]}")

    print("\n== Parser on a sample solution ==")
    sample_solution = [
        "Step 1: Convert all times to seconds.",
        "Step 2: 7 minutes and 23 seconds = 443 seconds.",
        "Step 3: 5 minutes and 58 seconds = 358 seconds.",
        "Step 4: Total time = 443 + 73 + 358 = 874 seconds.",
    ]
    g = parse_solution(
        problem="Lara obstacle course timing problem.",
        solution=sample_solution,
        answer="874",
        title="parser sample",
    )
    print(f"V={len(g.vertices)} E={len(g.hyperedges)}")
    issues = structural_check(g, DEFAULT_LIBRARY)
    print(f"Issues: {len(issues)}")
    for it in issues:
        print(f"  - {it.code} {it.condition}: {it.message[:160]}")


if __name__ == "__main__":
    main()
