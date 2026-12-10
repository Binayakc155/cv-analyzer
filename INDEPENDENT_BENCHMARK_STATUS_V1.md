# Independent Benchmark Status V1

## Current status

**Blocked at the human annotation gate.** The preparation workflow is ready, but there are currently zero eligible independent CV/JD records, zero human annotations and zero frozen ranking groups.

| Item | Minimum target | Actual | Status |
|---|---:|---:|---|
| Consented anonymized CVs | 20 | 0 | Blocked |
| Job descriptions | 10 | 0 | Blocked |
| Human relevance pairs | 100 | 0 | Blocked |
| Contextual skill annotations | 100 | 0 | Blocked |
| Integrity cases | 50 | 0 | Blocked |
| Ranking groups | 10 | 0 | Blocked |
| Independent evaluators | 2 | 0 | Pending |

## Source investigation

- O*NET 31.0 is available under CC BY 4.0 and is already present locally only as an unlabeled occupational reference. It cannot supply candidate labels.
- ESCO is a useful occupational/skill reference, but its version, package and attribution record must be pinned before acquisition.
- The Djinni Recruitment Dataset and its Lang-UK distribution are promising public recruitment candidates, but CV/profile text remains sensitive professional data. Provider terms, exact artifact revision, consent/privacy basis, retention and permitted derivative use require project approval before any download.
- No approved human-labelled resume/JD relevance or CV contradiction benchmark is currently available locally.

## Not counted

All Phase 14F synthetic records, existing model outputs, O*NET records and recovered historical notebooks are excluded from independent benchmark counts.

