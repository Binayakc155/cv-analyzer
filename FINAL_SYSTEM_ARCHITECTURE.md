# Final System Architecture

The diagrams below are derived from the local FastAPI routes, services, model adapters, PostgreSQL models, Next.js routes and Phase 14H experimental contracts. Experimental nodes are explicitly marked.

## Overall system

```mermaid
flowchart LR
  Browser[Candidate / Employer / Administrator browser] --> Next[Next.js App Router]
  Next --> BFF[Same-origin BFF allowlist + CSRF]
  BFF --> API[FastAPI authenticated API]
  API --> Auth[JWT/session and role authorization]
  API --> Services[Feature services]
  Services --> DB[(PostgreSQL)]
  Services --> Files[Private local storage]
  Services --> Loader[Lazy CPU model loader/cache]
  Loader --> Registry[MODEL_REGISTRY.json]
  Loader --> Artifacts[Local model artifacts]
  Services --> Exp[Opt-in experimental core-AI services]
  Exp -. disabled by default .-> Research[Phase 14G frozen research manifest]
```

## CV screening pipeline

```mermaid
flowchart LR
  Resume[Resume text] --> Parse[Document parsing]
  JD[Job description] --> Req[Requirement extraction/classification]
  Parse --> NER[Constrained BERT NER + Viterbi + regex]
  NER --> Skills[Skill taxonomy/context/possession]
  Req --> SkillReq[Mandatory/preferred requirements]
  Skills --> Lex[TF-IDF or lexical features]
  Skills --> Sem[SBERT/FAISS semantic fallback]
  SkillReq --> Fusion[Weighted feature fusion]
  Lex --> Fusion
  Sem --> Fusion
  Fusion --> Score[Review-scoped match score]
  Score --> Human[Human review]
  Exp[Experimental HGB screening] -. opt-in .-> Fusion
```

## CV integrity reasoning pipeline

```mermaid
flowchart LR
  Text[Resume text and structured evidence] --> Claims[Claim extraction and offsets]
  Claims --> Normalize[Claim normalization]
  Normalize --> Retrieve[Hybrid structured/lexical/SBERT pair retrieval]
  Retrieve --> NLI[Fine-tuned MiniLM NLI signal]
  Normalize --> Rules[Temporal, numeric and deterministic rules]
  NLI --> Evidence[Evidence validation and abstention]
  Rules --> Evidence
  Evidence --> Review[Neutral human-review observations]
  Review --> Null[fraud_verdict = null]
```

## Resume processing

```mermaid
flowchart LR
  Upload[Authenticated upload] --> Validate[Size, signature, extension, path and archive checks]
  Validate --> Store[UUID private storage + SHA-256]
  Store --> Parse[PDF/DOCX/TXT parser]
  Parse --> Text[Normalized text and metadata]
  Text --> Extract[NER and regex extraction]
  Extract --> Persist[(Resume + ResumeExtraction)]
  Extract --> Review[Review-required structured evidence]
```

## Candidate ranking

```mermaid
flowchart LR
  Job[Employer-owned published job] --> Req[JD requirements]
  Apps[Active submitted applications] --> Access[Application-scoped resume access]
  Access --> Retrieve[FAISS/SBERT retrieval]
  Req --> Features[Structured match features]
  Retrieve --> Features
  Features --> Rank[Pointwise ranker / experimental RF]
  Rank --> Results[Ranked and not-reranked result states]
  Results --> Human[Employer human review]
```

## Job recommendation

```mermaid
flowchart LR
  Resume[Candidate resume evidence] --> SkillSim[25% weighted skill similarity]
  Resume --> SBERT[75% rescaled frozen SBERT similarity]
  Jobs[Published local jobs] --> SkillSim
  Jobs --> SBERT
  SkillSim --> Fuse[Existing recommendation fusion]
  SBERT --> Fuse
  Fuse --> Candidate[Candidate-private recommendations]
```

## Skill gap and roadmap

```mermaid
flowchart LR
  Resume[Resume evidence] --> Possession[Contextual skill possession]
  Job[Job requirements] --> Requirement[Requirement classifier]
  Possession --> Gap[Review-required skill gap rows]
  Requirement --> Gap
  Gap --> Confirm[Candidate confirmation]
  Confirm --> Graph[Curated prerequisite knowledge graph]
  Graph --> Roadmap[Ordered learning roadmap]
  Roadmap --> Progress[Candidate-reported progress]
```

## Candidate, employer and administrator workflows

```mermaid
flowchart TB
  Candidate[Candidate] --> C1[Resume / skills / matching / recommendations]
  Candidate --> C2[Applications / gaps / roadmap / reports]
  Employer[Employer] --> E1[Owned jobs / requirements / applications]
  Employer --> E2[Authorized shared resume / ranking / reports]
  Admin[Administrator] --> A1[Health / users / audit / reports]
  Admin --> A2[Sanitized model metadata only]
  E2 -. active submitted application required .-> Candidate
```

## Database entities and relationships

```mermaid
erDiagram
  USER ||--o| CANDIDATE_PROFILE : owns
  USER ||--o| EMPLOYER_PROFILE : owns
  USER ||--o{ RESUME : uploads
  RESUME ||--o{ RESUME_EXTRACTION : has
  RESUME ||--o{ RESUME_SKILL : contains
  SKILL ||--o{ RESUME_SKILL : normalizes
  USER ||--o{ JOB : creates
  JOB ||--o{ JOB_SKILL : requires
  SKILL ||--o{ JOB_SKILL : classifies
  RESUME ||--o{ APPLICATION : shared_by
  JOB ||--o{ APPLICATION : receives
  APPLICATION ||--o{ MATCH_RESULT : produces
  JOB ||--o{ RANKING_RUN : ranks
  RANKING_RUN ||--o{ RANKING_RESULT : contains
  RESUME ||--o{ ANOMALY_RESULT : reviews
  USER ||--o{ JOB_RECOMMENDATION : receives
  RESUME ||--o{ SKILL_GAP_RESULT : analyzes
  SKILL_GAP_RESULT ||--o{ SKILL_GAP_CONFIRMATION : confirms
  SKILL_GAP_RESULT ||--o{ LEARNING_ROADMAP : orders
  USER ||--o{ REPORT : requests
  USER ||--o{ AUDIT_LOG : acts
  USER ||--o{ REFRESH_SESSION : authenticates
```
