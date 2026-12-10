# Data Provenance Register V1

This register distinguishes reference-data acquisition from approval for
training or independent evaluation. No resume/JD dataset has been approved.

| Candidate/source | Intended use | Current status | Required evidence before use |
|---|---|---|---|
| Local transferred models and reports | Baseline runtime/evaluation context | Available locally; original training provenance incomplete | Original training config, dataset identity, license, split and checksum records |
| Original Google Drive `CV_Analyzer` | Recover historical notebooks/manifests | Blocked by Windows `Access is denied` | Ordinary-session access, source revision, read-only inventory |
| SNLI | NLI transfer/robustness | Metadata reviewed; not downloaded | Pinned release, CC BY-SA 4.0 record, checksum, source terms |
| MultiNLI | NLI transfer/robustness | Metadata reviewed; not downloaded | Dataset terms, pinned release, checksum, split policy |
| ANLI | Adversarial NLI robustness | Metadata reviewed; not downloaded | CC BY-NC 4.0 record, pinned release, checksum, non-commercial review |
| ContraDoc | Long-document contradiction methodology | Paper reviewed; not downloaded | Data/code license, source-content terms, checksum, domain-fit review |
| Djinni Recruitment Dataset | Retrieval/ranking research candidate | Paper reviewed; not downloaded | Provider terms, PII review, lawful access, candidate/job/time split, checksum |
| ESCO and O*NET | Skill/occupation normalization | O*NET 31.0 occupation table acquired as a limited unlabeled reference; ESCO not downloaded | O*NET attribution/modification notice and checksum are recorded in `evaluation/phase14c2/acquired/manifests/onet_occupation_sample_v1.json`; ESCO still requires filtered export approval |
| Project-owned fictional/consented benchmark | Primary domain evaluation | Not created; design only | Consent or fictional-generation record, annotation agreement, frozen split |
| Laptop-recovered research notebooks and progress document | Historical research context and provenance leads | 26 files copied read-only from `C:\Users\chitr\Downloads`; SHA-256 verified; not a dataset approval | Reconcile source datasets, executed outputs, licenses, consent, split manifests and training environment against original Drive records |

## Required register fields for every acquisition

`source_id`, provider, source URL, version/revision, acquisition date, license,
consent/provenance, allowed use, file list, byte size, SHA-256, PII review,
redaction/anonymization method, candidate/document/job/source group keys,
duplicate report, split manifest hash, annotator protocol, retention/deletion
date, and approval owner.

Public availability is not consent and does not imply unrestricted commercial
use. A source cannot enter the locked test set until all fields are complete.

## Phase 14C-2B acquisition note

The only acquired public source is the official O*NET 31.0 occupation table:
1,016 source rows, 268,030 bytes, with SHA-256
`a09eae1d6609686e44e05b7290993a1c8b523d8ca224bc0eedc194c855c3ee02`.
A deterministic 20-row subset is stored as an unlabeled occupational reference
sample. It contains no candidate resumes and is not eligible for screening
evaluation, ranking labels, or training ground truth. Resume/JD sources remain
gated by license, privacy, provider and annotation review.

## Phase 14C-1B evidence note

The recovered notebooks contain useful audit code and explicit safety gates,
including synthetic-benchmark and “not fraud detection” limitations for the
anomaly track. They reference raw Parquet files and external dataset sources,
but those files and complete provenance records were not copied. The recovered
`model_export_plan_v1.json` is an artifact export proposal with
`approved=false` and `runtime_verified=false`, not evidence of training or
runtime validation.
