# Occupational Knowledge Preparation v1

## Scope

Phase 14C-3 prepares an occupational reference layer for CV screening research. It is a knowledge source for occupation, skill, technology, education and related-occupation context; it is not a resume/JD label set and must not be used as an independent evaluation set.

## Acquired source

- Source: O*NET 31.0 official CSV database.
- Source page: <https://www.onetcenter.org/database.html>
- License recorded in the manifest: CC BY 4.0, subject to the source's stated exceptions.
- Raw bundle: 8 CSV tables, 36,081,902 bytes.
- Prepared records: 1,016 occupation-centered JSONL records.
- Prepared SHA-256: `1b33f08accba67ba3280a92b018395c1c11c3727cff2812074d2116654a4dd15`.

## Tables and intended use

The bundle contains software skills, transferable skills, essential skills, knowledge, work activities, education, related occupations and the global content-model reference. Occupation-specific tables are joined on the O*NET-SOC code. The global content-model table is kept as reference metadata and is not incorrectly joined by occupation.

Potential uses are occupation-aware skill expansion, terminology normalization, transferable-skill analysis, qualification context, hard-negative design and error analysis. Any use in scoring must remain an experiment with independent human-labelled evaluation.

## Reproducibility and controls

`acquire_onet_reference_bundle.py` uses official URLs, bounded file-size limits and resumable `.part` files. `prepare_onet_reference_bundle.py` creates deterministic joined records. The manifest records source URLs, byte sizes and SHA-256 hashes. `validate_onet_reference_bundle.py` rechecks all eight files and confirms zero human labels and zero evaluation-eligible records.

No model training, ranking calibration or application integration was performed. No candidate PII is present in this reference bundle.

## Limitations

O*NET describes occupations and work context, not an applicant's actual qualifications. It does not establish that a candidate possesses a skill, satisfy an employer's legal qualification requirement, or resolve resume contradictions. Coverage, terminology and occupation mappings require human review. Attribution and license obligations must be retained in any derived research artifact.
