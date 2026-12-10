# Phase 14B Research Evidence Recovery

## Scope

This inventory records what was recoverable locally on 2026-12-09 and what
could not be verified. It does not copy, download, modify, or retrain anything.

## Source access results

| Source | Result | Evidence |
|---|---|---|
| `C:\Users\chitr\cv-analyzer-ai` | Accessible | Local application, `models/`, `reports/`, tests, and documentation inspected |
| `G:\My Drive\CV_Analyzer` | Not readable | Windows returned `Access is denied` while checking the mounted path |
| `/content/drive/MyDrive/CV_Analyzer` | Not present locally | This is a Colab path and is not mounted in the Windows workspace |

The Drive failure is an access blocker, not evidence that the research files are
absent. No permission changes or alternate copying operation was attempted.

## Recovered local evidence

### Model and runtime artifacts

- `MODEL_REGISTRY.json`: inventory metadata, 71 transferred files, 13/13
  historical offline runtime cases, selected production candidates, and
  experimental alternatives.
- `models/`: transferred inference modules, model configurations, tokenizer
  files, taxonomy parquet files, ranking artifacts, autoencoder artifacts, and
  roadmap knowledge graph. Original transfer checksums are recorded in
  `reports/model_transfer_verification_20261208.json`.
- `models/ner_pipeline_v1/pipeline.py`: actual constrained BIO decoding,
  overlapping-window inference, offsets, regex contacts, and document parsing.
- Matching, ranking, skill, recommendation, skill-gap, roadmap, and anomaly
  inference modules inspected during Phase 14A and again for this review.

### Existing reports

Recovered reports include model runtime/dependency/compatibility reports,
skill-matching, scoring/ranking, anomaly, recommendation, skill-gap/roadmap,
resume-processing, backend performance, and acceptance reports. These provide
integration evidence and selected synthetic measurements, not the original
training provenance.

### Local notebook and manifests

- `notebooks/phase_12a2_colab_artifact_audit.ipynb` is a non-destructive artifact
  audit notebook, not a training notebook.
- `artifact_audit.json` and `artifact_audit_colab_probe.json` record local/Colab
  artifact-audit results.
- No local research training notebook, dataset manifest, annotation guideline,
  dataset card, licensing ledger, or leakage-safe split manifest was found by
  the inventory search.

## Missing or unverified evidence

The following could not be recovered from the local workspace:

- original Colab training notebooks and preprocessing code;
- dataset names, versions, source URLs, licenses, consent terms, and provenance;
- annotation schemas, annotator instructions, adjudication records, and label
  definitions;
- person/document/source-disjoint train/dev/test manifests;
- original training dependency lockfile and exact seed/configuration records;
- original evaluation reference outputs and benchmark tables;
- training population and threshold provenance for the chronology autoencoder;
- dataset size and storage requirements for the original research data;
- evidence that the local curated skill taxonomy is licensed for redistribution.

These are unknowns and must not be filled with assumptions. They block claims
of reproducible research performance and block new training until resolved.

## Recovered implementation evidence

The local implementation supports a useful baseline: constrained BERT NER with
14 categories and regex contacts; taxonomy/context skill normalization;
possession and JD requirement rules; original/contextual BERT matching; frozen
and fine-tuned SBERT; FAISS retrieval; null-aware weighted scoring; neural
pointwise ranking with review abstention; chronology rules and experimental
autoencoder; and review-preserving APIs. The detailed capability classification
is in `ADVANCED_CV_SCREENING_AUDIT.md` and
`ADVANCED_FAKE_CV_DETECTION_AUDIT.md`.

## Recovery decision

Phase 14B literature and dataset discovery proceeds using verified public
documentation only. No external dataset is downloaded. The Drive workspace
should be made readable in a future evidence-recovery action before any claim
about the original training data, labels, licenses, or metrics is accepted.
