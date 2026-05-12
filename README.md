# TCIH Studio

A visual workbench for mathematical proofs as **Typed Contextual Inference Hypergraphs**.

Each vertex carries a quadruple `(φ, Γ, τ, δ)` — formula, open context, sort, and discharge flag. Each
hyperedge is a rule instance `R[σ]`. The structural checker runs in polynomial time and pinpoints
malformed proofs by error class. Soundness of the inferences themselves is delegated to an external
oracle and is deliberately out of scope.

![screenshot](docs/screenshot.png)

## Features

- **Gallery of 13 hand-crafted derivations** — Modus Ponens, Modus Tollens, Hypothetical Syllogism,
  Equality Transitivity, OR introduction, De Morgan, the Hilbert deduction theorem, a folding
  counterexample, the irrationality of √2, Euclid's infinitude of primes, mathematical induction,
  the geometric pigeonhole principle, and the gcd linear-combination property.
- **Live structural checker** running Algorithm 5.3 — verifies the five clauses of the well-formedness
  definition, the occurrence-DAG acyclicity, and a δ-consistency check that exposes unsound
  content-only foldings.
- **Folding toggle** — switch between *context-preserving* (always sound) and *content-only* (risky)
  folding to see the checker react.
- **Granularity refinement** — expand each `MP` hyperedge into a length-2 chain (`ℓ₀ = 2`); the
  proof length monotonicity is reflected in the live statistics.
- **Error injection** — corrupt a derivation with one click to demonstrate `E1` (premise multiset),
  `E2` (activation context), `E3` (discharge witness / δ-consistency), or `DAG` (occurrence cycle).
- **JSONL dataset browser** — point `TCIH_DATA_ROOT` at any tree of `{problem, solution[], answer}`
  files and the partial parser will produce a candidate TCIH for each problem; the structural checker
  then runs on the result.

## Tech stack

- **Backend**: Django 5+, Python 3.10+
- **Visualisation**: Cytoscape.js + dagre layout (delivered via CDN, no build step)
- **Math rendering**: KaTeX (auto-render on `\( … \)` and `$…$` delimiters)

## Quick start

```bash
git clone https://github.com/khanhvietdm-glitch/tcih-studio.git
cd tcih-studio
pip install -r requirements.txt
python manage.py runserver
```

Then open <http://127.0.0.1:8000>.

### Pointing at a dataset

Set the `TCIH_DATA_ROOT` environment variable to a directory containing batches of JSONL files:

```
$TCIH_DATA_ROOT/
├── data_1/
│   ├── algebra_1.jsonl
│   ├── geometry_1.jsonl
│   └── …
├── data_2/
└── …
```

Each JSONL line should look like:

```json
{"problem": "…", "solution": ["Step 1: …", "Step 2: …", "…"], "answer": "874"}
```

If no dataset is configured, the gallery still works — the gallery is fully self-contained.

## Project layout

```
tcih-studio/
├── manage.py
├── requirements.txt
├── tcih_demo/          # Django project package (settings, urls, wsgi)
├── core/               # TCIH primitives + algorithms
│   ├── tcih.py         #   Vertex, Hyperedge, TCIH, structural_check, folding, expand_rule
│   ├── rules.py        #   built-in rule library
│   ├── casestudies.py  #   13 hand-crafted derivations
│   └── parser.py       #   partial JSONL solution → TCIH parser
├── web/                # Django app: views, templates, static
│   ├── views.py
│   ├── data_index.py   #   streaming JSONL with byte-offset index
│   └── urls.py
├── templates/
├── static/
└── smoke.py            # CLI smoke test
```

## Structural checker — what it enforces

For every hyperedge `(S, t, R[σ])`:

| Clause | Check |
|--------|-------|
| (a)    | multiset of source contents = instantiated premises of `R[σ]` |
| (b)    | target content = instantiated conclusion |
| (c)    | sort labels of sources/target compatible with `Sort(R)` |
| (d)    | `Γ_t = (⋃ Γ_s) ∖ Disch(R[σ])`  (activation condition) |
| (e)    | every discharged formula appears in some source's open context |
| (e′)   | discharged sources carry `δ = dis`; a `δ = dis` vertex is not reused as a live source |

Then occurrence-DAG acyclicity is verified by DFS.

`(e′)` is the addition that operationalises the content-only folding counterexample: without it, a
content-only fold that fuses an open occurrence with a discharged one passes (a)–(e) but is semantically
unsound.

## Error taxonomy

| Code | Meaning | Detection |
|------|---------|-----------|
| `E1` | Missing or wrong premise / target content | Structural — clauses (a), (b) |
| `E2` | Wrong open context | Structural — clause (d) |
| `E3` | Discharge without open witness, or δ inconsistency | Structural — clauses (e), (e′) |
| `E4` | Unsound inference | Requires external semantic oracle (not implemented) |
| `DAG` | Occurrence DAG contains a directed cycle | Structural — DFS |

## Smoke test

```bash
python smoke.py
```

Runs the structural checker against all 13 gallery items, the folding toggle on the counterexample,
and the partial parser on a sample problem.

## License

MIT
