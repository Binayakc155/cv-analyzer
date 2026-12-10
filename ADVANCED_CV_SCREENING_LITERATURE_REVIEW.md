# Advanced CV Screening Literature Review

## Review scope

This review prioritizes 2023-2026 publications and official model/dataset
documentation, while retaining foundational NLI and ranking work. Publication
status is identified explicitly. Findings are research evidence, not claims that
the CV Analyzer has achieved the reported results.

## Resume-job matching and retrieval

### ConFit and ConFit v2

**ConFit: Improving Resume-Job Matching using Data Augmentation and Contrastive
Learning** (Yu et al., 2024) is available as an arXiv preprint. It studies
contrastive bi-encoder matching, section-level augmentation, and resume/job
ranking under sparse interaction labels. The work is directly relevant to the
existing SBERT-plus-FAISS design, but its reported gains require the authors'
datasets and split protocol; they are not transferable to this project without
reproduction.

**ConFit v2: Improving Resume-Job Matching using Hypothetical Resume Embedding
and Runner-Up Hard-Negative Mining** (Yu et al., Findings of ACL 2025) extends
the direction with hypothetical reference resumes and hard-negative mining. The
paper reports average absolute improvements of 13.8% in recall and 17.5% in
nDCG across job- and resume-ranking tasks. The useful research implication is
the training method: improve negative quality and query/document alignment
before increasing model size. Synthetic hypothetical resumes must be treated as
augmentation, not ground truth, and LLM-generated text is not allowed in the
current product's core inference path.

Sources: [ConFit arXiv](https://arxiv.org/abs/2401.16349), [ConFit v2 ACL
Anthology](https://aclanthology.org/2025.findings-acl.661/).

### Learning to retrieve for job matching

**Learning to Retrieve for Job Matching** (2024 preprint) describes a two-stage
retrieval setting in which standardized entities and dense representations can
support scalable candidate/job search. This is compatible with the current
FAISS shortlist architecture. The experiment must separate retrieval recall
from downstream qualification and ranking quality.

Source: [arXiv: Learning to Retrieve for Job
Matching](https://arxiv.org/abs/2402.13435).

### Competence-aware matching

**Competence-Level Prediction and Resume & Job Description Matching Using
Context-Aware Transformer Models** (Li et al., EMNLP 2020, peer-reviewed)
provides a direct precedent for jointly modeling competence level and resume-JD
fit. It is older than the target review window but relevant to the project's
current possession labels and contextual BERT approach. The important design
lesson is to evaluate competence and fit as distinct tasks rather than collapsing
them into a single score.

Source: [ACL Anthology](https://aclanthology.org/2020.emnlp-main.679/).

### Human comparison and ecological validity

**Human and LLM-Based Resume Matching: An Observational Study** (Vaishampayan
et al., Findings of NAACL 2025, peer-reviewed) compares GPT-4 ratings with
human ratings on 736 real-world resumes submitted to job openings. The authors
report only minor correlation between LLM and human scores and conclude that the
scores are not interchangeable. This supports the project's human-review rule
and warns against treating a fluent explanation or a numeric score as a
validated hiring judgment.

Source: [ACL Anthology](https://aclanthology.org/2025.findings-naacl.270/).

## Ranking and learning-to-rank

The project's current neural pointwise ranker should be compared with:

- pairwise RankNet-style objectives when candidate preference pairs exist;
- listwise ListNet/ListMLE-style objectives when complete job-level order labels
  exist; and
- LambdaMART/XGBoost ranking when structured evidence features and query groups
  are reliable.

The official XGBoost learning-to-rank documentation describes grouped query
  data, graded relevance, `rank:ndcg`, `rank:map`, and pairwise objectives. It
  also documents position-bias concerns for click-derived labels. This matters
  because application, click, interview, and hire outcomes are not equivalent
  relevance labels.

Source: [XGBoost learning-to-rank documentation](https://xgboost.readthedocs.io/en/stable/tutorials/learning_to_rank.html).

Recommended experiment order: current pointwise baseline, structured-feature
LambdaMART, pairwise neural reranker, then listwise learning only if enough
job-level judgments exist. Compare NDCG@K, Recall@K, MRR, pairwise accuracy,
calibration/abstention, and subgroup sensitivity.

## Skills, requirements, and qualifications

The literature and official resources support a layered representation rather
than a single keyword score:

1. extract canonical skills and evidence spans;
2. classify requirement priority and entailment/unknown;
3. link skills to roles, projects, education, certifications, and dates;
4. compute relevance using explicit missingness and uncertainty; and
5. rerank only evidence-authorized candidates.

ESCO and O*NET are suitable knowledge resources for occupation/skill/qualification
normalization, but neither is a resume truth source. ESCO is multilingual and
available through official downloadable packages and APIs. O*NET 31.0 includes
occupations, skills, ratings, and related resources and is licensed under CC BY
4.0 except for stated exceptions. Their taxonomies can support normalization and
coverage analysis, not proof that a candidate possesses a skill.

Sources: [ESCO download and API documentation](https://esco.ec.europa.eu/en/use-esco/download),
[O*NET database and license](https://www.onetcenter.org/database.html).

## Fairness and robustness evidence

**JobFair: A Framework for Benchmarking Gender Hiring Bias in Large Language
Models** (Wang et al., Findings of EMNLP 2024, peer-reviewed) proposes level and
spread bias concepts for resume scoring and reports that debiasing can create
new failure modes. It is useful as an evaluation framework, not as a model to
install.

**Gender, Race, and Intersectional Bias in Resume Screening via Language Model
Retrieval** (Wilson & Caliskan, 2024 preprint) audits 500 public resumes and 500
job descriptions across nine occupations and reports sensitivity to names and
document length. The dataset and audit design are relevant, but the source and
license should be reviewed before any reuse.

**Evaluating Bias in LLMs for Job-Resume Matching: Gender, Race, and Education**
(Iso et al., NAACL 2025 Industry Track, peer-reviewed) reports that explicit
gender/race bias can decrease while educational-background bias remains. The
project should therefore test institution and credential proxies, not only
names.

**Small Changes, Large Consequences: Analyzing the Allocational Fairness of LLMs
in Hiring Contexts** (Seshadri et al., IJCNLP-AACL 2025, peer-reviewed) evaluates
controlled demographic perturbations and finds ranking/retrieval sensitivity to
small changes. This supports a paired-resume robustness suite for the existing
retriever and ranker.

**PopResume: Causal Fairness Evaluation of LLM/VLM Resume Screeners with
Population-Representative Dataset** (Yu et al., EMNLP 2026, peer-reviewed)
introduces a 60.8K-resume population-representative dataset across five
occupations and path-specific fairness analysis. It is highly relevant for
fairness evaluation, but access terms and sensitive-data governance must be
confirmed before use.

Sources: [JobFair](https://aclanthology.org/2024.findings-emnlp.184/), [Wilson &
Caliskan preprint](https://arxiv.org/abs/2407.20371), [Iso et al.](https://aclanthology.org/2025.naacl-industry.55/),
[Seshadri et al.](https://aclanthology.org/2025.ijcnlp-long.143/), [PopResume](https://aclanthology.org/2026.emnlp-main.2/).

## Research conclusions for this project

- Improve data quality, hard negatives, evidence relations, and evaluation
  before increasing the number or size of models.
- Keep retrieval, matching, scoring, and ranking as distinct evaluated stages.
- Add explicit unknown/abstain states for requirement and qualification claims.
- Treat education, certification, institution, project, and experience features
  as potential proxy and prestige risks.
- Use human-labelled, leakage-safe, job-level evaluation; application outcomes
  alone are biased and not equivalent to relevance.
- Retain human review and never convert any score into automatic rejection or a
  hiring probability.
