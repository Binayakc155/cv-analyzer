# Phase 12C ER Diagram

```mermaid
erDiagram
  USERS ||--o| CANDIDATE_PROFILES : owns
  USERS ||--o| EMPLOYER_PROFILES : owns
  CANDIDATE_PROFILES ||--o{ RESUMES : uploads
  RESUMES ||--o| RESUME_EXTRACTIONS : has
  RESUMES ||--o{ RESUME_SKILLS : contains
  SKILLS ||--o{ RESUME_SKILLS : normalizes
  EMPLOYER_PROFILES ||--o{ JOBS : publishes
  JOBS ||--o{ JOB_SKILLS : requires
  SKILLS ||--o{ JOB_SKILLS : classifies
  CANDIDATE_PROFILES ||--o{ APPLICATIONS : submits
  JOBS ||--o{ APPLICATIONS : receives
  APPLICATIONS ||--o{ MATCH_RESULTS : scores
  JOBS ||--o{ RANKING_RUNS : ranks
  RANKING_RUNS ||--o{ RANKING_RESULTS : produces
  CANDIDATE_PROFILES ||--o{ RANKING_RESULTS : appears_in
  RESUMES ||--o{ ANOMALY_RESULTS : reviews
  CANDIDATE_PROFILES ||--o{ JOB_RECOMMENDATIONS : receives
  JOBS ||--o{ JOB_RECOMMENDATIONS : recommended
  CANDIDATE_PROFILES ||--o{ SKILL_GAP_RESULTS : receives
  JOBS ||--o{ SKILL_GAP_RESULTS : informs
  CANDIDATE_PROFILES ||--o{ LEARNING_ROADMAPS : receives
  SKILL_GAP_RESULTS ||--o{ LEARNING_ROADMAPS : informs
  USERS ||--o{ REPORTS : owns
  USERS ||--o{ AUDIT_LOGS : acts
```
