# Phase 14D — Advanced Screening Engine V2

This directory is an isolated research workspace. It is not imported by
`app/`, does not change production scoring, and does not modify any original
checkpoint. The current executable benchmark uses the approved local Phase
14C-4 synthetic reference as development data only.

Run from the repository root:

```powershell
python evaluation/phase14d/scripts/prepare_phase14d_benchmark.py
python evaluation/phase14d/scripts/run_phase14d_experiments.py
python -m pytest evaluation/phase14d/tests -q
```

Semantic SBERT loading is deliberately optional and local-only. A missing or
resource-constrained semantic component remains `null` and produces a review
state; it is never replaced with a fabricated score.
