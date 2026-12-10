# Advanced Screening Dataset Plan V1

## Scope and status

This plan prepares separate development datasets for CV screening. It does not
approve a public download, create human labels, train models, compare models,
or alter the application. The fictional pilot is under
`evaluation/phase14c2/pilot/` and is explicitly ineligible for independent
evaluation claims.

## Dataset tracks

| Track | Unit | Required fields | Intended use |
|---|---|---|---|
| Resume-JD relevance | resume/JD pair | evidence, relevance grade, missingness, review state | matching/error analysis |
| Contextual skill possession | skill mention/clause | canonical skill, span, possession status, scope | applied/experienced/familiar/aspirational/negated/unknown classification |
| Requirement priority | JD skill/clause | mandatory/preferred/optional/not-required/unspecified, evidence | requirement classifier and coverage |
| Relevant experience | resume claim/requirement | role, duration precision, recency, relevance evidence | structured feature evaluation |
| Education matching | education claim/requirement | qualification, field, equivalence state, evidence | qualification review; no prestige inference |
| Certification matching | certification claim/requirement | credential, issuer, status, evidence, verification state | credential evidence review |
| Project relevance | project/requirement | project evidence, skill relation, relevance state | project evidence analysis |
| Hard negatives | pair/group | source pair, construction reason, overlap type, label status | robustness and false-positive analysis |
| Candidate ranking | complete job candidate group | group IDs, relevance grade, ranking position, abstention state | NDCG@10, Recall@K, MRR and error analysis |

Every track carries `source_type`, `label_status`, `human_label`, `provenance_ref`,
group identifiers, and `evaluation_eligible`. Synthetic development records
must have `human_label=false` and `evaluation_eligible=false`.

## Required fields from the existing implementation

The current matching service consumes resume/JD text, canonical `skill_id`,
`canonical_name`, evidence offsets, requirement `category`, semantic similarity,
original/contextual BERT labels, model disagreement and review state. The skill
engine emits possession statuses `applied`, `experienced`, `familiar`,
`aspirational`, `negated`, and `unspecified`, plus evidence and ambiguity.
The scorer keeps mandatory/preferred coverage, semantic/context values, null
experience/education/certification fields, available weight, matched IDs and
review flags separate. The ranking engine requires unique `candidate_id`,
non-empty candidate `text`, a job-level candidate group, retrieval order,
feature evidence and explicit statuses such as `experimental_ranked`,
`evidence_review`, and `not_reranked`.

## Public candidate policy

Candidate public resources remain metadata-only until their exact revision,
license, provenance, privacy, checksum and split policy are approved. SNLI,
MultiNLI and ANLI are NLI transfer candidates, not resume relevance ground
truth. Djinni is a recruitment retrieval candidate but requires provider/PII
review. ESCO and O*NET are normalization resources, not proof of candidate
skills or qualifications. No public dataset is downloaded in this phase.

## Split and quality gates

1. Normalize Unicode and whitespace while preserving original evidence offsets.
2. Reject missing group IDs and keep candidate/document/job groups intact.
3. Detect exact duplicates and near duplicates before splitting.
4. Keep paraphrases, hard negatives and derived records with their source group.
5. Freeze an independent test manifest before model inspection.
6. Require two independent annotators plus adjudication for human labels.
7. Report class distribution, missingness, ambiguity, disagreement and review
   coverage separately for every track.

## Colab preparation plan after approval

1. Mount the approved source in read-only mode and record source revision.
2. Download only approved metadata/content into a versioned staging directory.
3. Run schema, license, PII, duplicate and group-leakage checks before split.
4. Write immutable train/development/test manifests with SHA-256 values.
5. Generate hard negatives only inside the training partition.
6. Export aggregate distributions and a data card; never export raw resume text
   to reports.
7. Run the existing model pipelines only after the benchmark approval gate in a
   later phase. This phase performs no training or model comparison.
