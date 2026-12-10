# Local Research Recovery Report

## Result

Phase 14C-1B recovered relevant AI/ML research evidence from the laptop
without changing original files. The recovery set contains 26 files and
691,313 bytes under `evaluation/recovered_research/`. Every copied file passed
source-to-destination SHA-256 verification.

## Search results

| Location | Result |
|---|---|
| `C:\Users\chitr\cv-analyzer-ai` | Existing project models, reports, source and prior audit evidence available |
| `C:\Users\chitr\Downloads` | Relevant Phase 01–12 notebooks, progress document and model export plan recovered |
| `C:\Users\chitr\Documents` | Accessible; no target research files found |
| `C:\Users\chitr\Desktop` | Not present |
| `D:` and `E:` | Not registered as filesystem drives in this session |
| `G:\My Drive\CV_Analyzer` | Still blocked with `Access is denied` |

## Recovered evidence

The copied notebooks cover dataset/readiness audits, anomaly chronology,
resume-JD matching, NER annotation/data investigation, skill taxonomy and
extraction, candidate ranking/evaluation/calibration, and Phase 12A artifact
audits. The copied progress document contains the prior Phase 01–11G AI/ML
summary and architecture context. The copied `model_export_plan_v1.json`
contains 69 proposed artifact files totaling 2,808,649,967 bytes.

The export plan itself reports `approved=false` and `runtime_verified=false`.
Its `missing` and `errors` arrays are empty, but its notes explicitly state
that static references are incomplete, no model deserialization or compatibility
testing was performed by that plan, and Python 3.13 Windows compatibility was
unverified. It is evidence of an export proposal, not a training provenance
record or runtime approval.

## Evidence interpretation

- The anomaly notebooks explicitly describe a synthetic chronology benchmark,
  not fraud detection. Their generated data assertions are code evidence only;
  the referenced raw Parquet files were not copied.
- The matching, NER, skill and ranking notebooks describe synthetic or
  controlled evaluation cases, split controls and challenge sets. They do not
  establish independent human-labeled resume/JD performance.
- Dataset collection and approval notebooks contain source hints and review
  gates, including pending license/privacy/annotation checks. They do not
  constitute a complete verified license, consent or provenance ledger.
- The recovered notebooks contain no executed outputs that establish a
  reproducible independent benchmark in the local files.

## Hash and duplicate checks

All copied hashes are recorded in
`reports/local_research_inventory_v1.json`. The source and destination hashes
matched for all 26 files. Exact duplicate pairs found during the targeted
top-level evidence scan were not copied twice: the duplicated exploratory
notebooks and duplicated progress PDFs are listed in the inventory.

## Not copied

No raw CSV/Parquet research datasets, model checkpoints, ZIP archives, private
resume files, unrelated job-portal sample data, or virtual-environment files
were copied. The presence of unrelated CSV files in a downloaded job-portal
archive was not treated as CV Analyzer research evidence.

## Remaining blockers

- Google Drive access remains unresolved.
- Original raw/processed datasets are not recovered locally.
- Complete license, consent, annotation, split and duplicate manifests remain
  unverified.
- Original executed evaluation outputs and the exact training lockfile remain
  missing.
- No human gold labels or frozen independent test set were recovered.

## Phase 14C-2 decision

Phase 14C-2 should not begin model comparison or training. The recovered files
support continued provenance review and benchmark preparation only. Proceed
after the missing provenance and independent-label gates are resolved through
the manual Drive recovery procedure in `RESEARCH_RECOVERY_STATUS_V2.md` or
through approved, fully documented local source records.
