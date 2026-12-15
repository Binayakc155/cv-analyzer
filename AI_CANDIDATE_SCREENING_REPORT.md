# AI Candidate Screening Integration

The organization UI reuses the existing local screening path: authorized submitted applications are passed to the existing ranking service, with persisted ranking runs/results and review-required state. Candidate matching and weighted compatibility services remain available through their existing authorized endpoints. No model weights or scoring configuration were changed.

The current employer UI exposes job selection, local ranking execution, run history and ranking results. Complete candidate comparison and a unified assessment view remain limited by the current frontend/API contract and are not claimed as fully accepted here.
