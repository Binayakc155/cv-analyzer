# CV Claim Reasoning Contracts V2

## Claim

`claim_id`, original `text`, `normalized_value`, `subject`, `predicate`, optional `object_value`, optional interval, section, `start`, `end`, and extraction `uncertainty`. Offsets must slice the exact original text.

## Claim pair

`pair_id`, two claim identifiers, candidate relation and generation reason. Pairs are candidates for review, not labels.

## Finding

`outcome`, category, explanation, method, rule/model version, uncertainty, claim identifiers, evidence spans, alternative interpretations, optional abstention reason and `weak_signal`.

## Assessment

The aggregate includes strong contradictions, potential inconsistencies, weak signals, insufficient evidence, `review_required`, abstention reasons and claim count. It contains no fake/genuine field and no probability.

## Provenance

All datasets in this phase are synthetic development data, `evaluation_eligible=false`, and not human ground truth. General NLI labels, when acquired later, must remain separate from document-level integrity outcomes.

