# Dataset Discovery V2

## Decision summary

No dataset was downloaded or added to the repository. Public datasets are
candidate resources only; every one requires a pinned revision, license record,
provenance note, data card, privacy review, checksum, and leakage-safe split
manifest before use.

The highest-priority dataset is a small project-owned, expert-annotated benchmark
of fictional or lawfully licensed resume/JD claims. Public NLI and occupational
taxonomies can support transfer learning and normalization, but they cannot
replace domain labels for resume relevance or contradiction.

## Candidate dataset inventory

| Dataset/resource | Size and format | Labels/content | License/access | Origin and privacy | Suitability and leakage risk | Storage estimate |
|---|---|---|---|---|---|---|
| SNLI | ~570k sentence pairs; JSONL/TSV; official page advertises ~100 MB ZIP | entailment, contradiction, neutral | CC BY-SA 4.0; public download | Crowd-written image-caption inferences; no resume PII expected, but Flickr/VisualGenome provenance must be preserved | Good NLI initialization; poor resume-domain fit; avoid mixing with domain test data | ~100 MB compressed according to official page; verify checksum before transfer |
| MultiNLI 1.0 | 433k pairs; JSONL/TSV; official ZIP 227 MB | entailment, contradiction, neutral across genres | Dataset terms must be retained; repository code is MIT; confirm corpus terms at acquisition | Crowd-sourced multi-genre text; low direct PII expectation, but source terms vary | Good cross-genre NLI transfer; not a resume contradiction benchmark; no test tuning | 227 MB official ZIP |
| ANLI v1.0 | Three adversarial rounds; official source lists train 16,946/45,460/100,459 and dev 1,000/1,000/1,200 by round | entailment, contradiction, neutral plus rationale fields in parts of dev/test/train | CC BY-NC 4.0; public ZIP; repository archived/read-only | Human-and-model-in-the-loop adversarial NLI; no resume PII expected | Good robustness/adversarial stress test; non-commercial restriction and adversarial artifacts matter | ZIP size not verified; inspect metadata before approval |
| ContraDoc | Human-annotated long-document self-contradiction resource; paper constructs 158 news, 141 story, and 150 Wikipedia positive documents | long-document self-contradiction types and scopes | Apache-2.0 release stated in paper; public code/data link | Derived public news/stories/Wikipedia; source licenses remain relevant | Strong methodology/validation resource for claim-pair reasoning; domain mismatch remains | Package size not verified; no download performed |
| Djinni Recruitment Dataset | >150k jobs and >230k candidate profiles; English/Ukrainian; associated preprocessing repo reports a ~1.28 GB candidate-data path, not an official package-size guarantee | CVs, profiles, job postings; interaction/fit labels are not established by the paper | Paper states MIT; verify current provider terms and package revision | Public platform data, anonymized per paper; resumes still carry personal/professional sensitivity and platform provenance | Best public recruitment retrieval candidate; use only after PII/license/provider review and person-level split design | Likely GB-scale; do not copy without approval; measure exact package size first |
| ESCO v1.2.x | Multilingual skills/occupations/qualifications; CSV/ODS/RDF/TTL/JSON-LD/XML | canonical skills, occupations, relations | Official EU download/API; version and reuse terms must be recorded | Occupational taxonomy, not personal data | Excellent normalization/knowledge graph resource; not evidence of candidate possession or relevance | Official English CSV example 41.4 MB for v1.2.0; choose filtered package |
| O*NET 31.0 | >1 million RDF resources plus downloadable occupation/skill tables and API | occupations, skills, knowledge, work activities, ratings, education/certification context | CC BY 4.0 except stated exceptions; attribution and modification notice required | U.S. occupational data, not resume PII | Good U.S. occupation/skill normalization and explanation; occupational averages can encode labor-market bias | API/filtered download preferred; full package size not verified |
| RESUME relation dataset (P19-1129) | Chinese resume entity-relation dataset; exact row/file size not verified | resume entities and structural relations | Paper/repository terms not verified in this review | Resume-like text; potential personal-data risk and language mismatch | Useful relation-extraction design reference; not approved for download until license and data card verified | Unknown |
| JobFair data | ACL 2024 dataset download linked from paper; exact size not verified | controlled hiring-bias/resume scoring perturbations and evaluation labels | Download link exists; license/terms not verified here | Synthetic/counterfactual resumes and job context; sensitive demographic proxies by design | Strong fairness audit methodology; use for evaluation only after terms review, not training without approval | Unknown; do not download yet |
| PopResume | 60.8K synthetic population-representative resumes across five occupations | causal fairness/path-specific evaluation attributes and resume content | ACL 2026 paper; dataset access/license not verified in this review | Synthetic but intentionally population-representative; demographic/proxy sensitivity is high | Strong fairness audit candidate; not a relevance or integrity ground truth; governance review required | Unknown; obtain metadata only first |
| Authentic/AI-generated/AI-enhanced resume corpus | 420 balanced resumes across five IT job descriptions and three classes | authentic, AI-enhanced, AI-generated | Paper is peer-reviewed; license/access terms not visible in verified page | Authentic resumes anonymized; authorship labels are sensitive and context-specific | Suitable as a small AI-authorship robustness pilot, not factual-fraud ground truth | Unknown; small, but verify package before access |
| Project-owned benchmark | Recommended 1,000-3,000 fictional/consented claim pairs and 200-500 documents in pilot | spans, relations, requirement priority, entailment/contradiction/unknown, relevance grades, anomaly reason codes, abstention | Project-owned with explicit consent/license and annotation agreement | Minimized fictional or lawfully consented text; no unnecessary contact details | Primary evaluation resource for this project; still requires careful split and adjudication | Estimated tens to hundreds of MB depending on PDF/DOCX fixtures; no data collected yet |

## Suitability by task

### Resume entity extraction and skill normalization

Public resume NER resources are fragmented and often lack stable licensing or
the project's 14-category schema. The project-owned benchmark should extend the
existing offsets with relations and section labels. ESCO and O*NET can provide
normalization candidates and occupation/skill knowledge, not gold extraction
labels.

### Resume-JD relevance and ranking

Djinni is the strongest candidate for retrieval/ranking research because it
contains large-scale candidate and job text. The paper does not establish
reliable human relevance grades for every pair, so interaction or co-occurrence
must not be treated as unbiased relevance. Build group-aware splits by candidate,
job, employer/platform time, and occupation. Use human graded judgments for the
locked test set.

### Skill possession and requirement classification

No verified public dataset found in this review directly matches the project's
applied/experienced/familiar/aspirational/negated/unspecified schema. Create a
small domain annotation set with clause scope, evidence offsets, and unknown
labels. Use SNLI/MultiNLI/ANLI only for transfer experiments and robustness, not
as the final label source.

### Contradiction and temporal consistency

ContraDoc, SNLI, MultiNLI, and ANLI can support model initialization and stress
testing. None is a ground-truth employment-history dataset. The project must
create paired claim annotations covering duration mismatch, reversed dates,
overlap, career gaps, title changes, credential conflicts, and technology-time
uncertainty.

### Document integrity and AI-authorship

The 420-resume corpus is relevant to authorship classification, but “AI-written”
is not equivalent to “fake” and classifier errors could punish legitimate editing.
PDF metadata, parsing, duplicate-content, and visual integrity require separate
controlled fixtures and should not be combined into a fraud label.

## Leakage and privacy controls

- Split by person/candidate, document, job, employer/platform, and time where
  applicable; never let near-duplicate resumes cross splits.
- Keep generated paraphrases and hard negatives tied to their source IDs and
  generate them only inside the training partition.
- Do not train on the final human-review test set or on application outcomes
  whose selection process embeds historical bias.
- Remove or tokenize names, email addresses, phone numbers, URLs, exact
  addresses, and unnecessary demographic proxies unless required for a lawful
  fairness audit.
- Store sensitive audit attributes separately with restricted access and define
  deletion/retention rules.
- Preserve upstream dataset licenses and attribution in every derived manifest.
- Treat public availability as neither consent nor unrestricted commercial use.

## Recommended acquisition order

1. Obtain Drive access and recover original provenance before adding public data.
2. Download metadata/license files only for SNLI, MultiNLI, ANLI, ContraDoc,
   ESCO, and O*NET; no large content transfer yet.
3. Create the fictional/project-owned annotation pilot and data card.
4. Request/verify Djinni, JobFair, PopResume, and the AI-resume corpus terms.
5. Approve only the minimum filtered datasets needed for a defined experiment.

No dataset acquisition was performed in Phase 14B.
