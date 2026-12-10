# Core AI Dataset Inventory v2

## Inventory status

This inventory distinguishes usable references from independent labels. Historical Google Drive provenance remains unresolved. No full-scale training or application integration occurred in Phase 14C-3.

| Asset | Location | Records/size | Provenance | Evaluation status | Intended use |
|---|---|---:|---|---|---|
| O*NET 31.0 raw reference bundle | `evaluation/phase14c3/acquired/onet_reference/raw/` | 8 files / 36,081,902 bytes | official public source; manifest with hashes | not eligible | occupational knowledge and terminology context |
| O*NET prepared reference | `evaluation/phase14c3/acquired/onet_reference/prepared/` | 1,016 records / 98,432,928 bytes | deterministic derived data | not eligible | bounded feature/context preparation |
| CV integrity fictional pilot | `evaluation/phase14c3/integrity/cv_integrity_pilot_v1.jsonl` | 16 records | generated synthetic fixture | not eligible | schema, offsets and pipeline tests |
| Screening fictional pilot | `evaluation/phase14c2/pilot/` | 21 records | generated synthetic fixture | not eligible | screening schema and hard-negative tests |
| SNLI transfer sample | not acquired | 0 | official source reviewed; endpoint timed out | none | optional general NLI transfer research |
| Historical research datasets | not recovered | unknown | Drive access/provenance unresolved | not eligible | blocked pending recovery/approval |

## Source and label controls

Public reference data is not applicant evidence. Synthetic records are not human ground truth. Human-labelled independent evaluation remains absent for the new integrity pilot and previously absent for the screening pilot. Any future data manifest must record license, URL, retrieval date, hashes, PII review, candidate/job grouping, split assignment and label provenance.

## Data quality gates

Before training: validate schema and offsets, exact/near duplicates, candidate/job/document grouping, class distributions, missingness, license and privacy. Before evaluation: freeze a separately versioned test set, preserve annotator disagreement and adjudication, and prohibit records derived from training documents or model-generated labels.

## Feasibility decision

The prepared assets support pipeline and feature-preparation work only. There is insufficient approved human-labelled data for a credible screening or integrity training/evaluation claim. CPU/GPU feasibility training was not run; the observed environment had approximately 1.9 GiB available RAM at inspection and no verified GPU.
