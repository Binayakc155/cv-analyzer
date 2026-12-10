# Disagreement and adjudication procedure

- Assign two independent annotators who cannot see each other's labels or model
  outputs.
- Compare label disagreements by category: evidence span, claim relation,
  requirement status, relevance and ranking preference.
- First resolve offset and normalization disagreements using the source text.
- If the evidence supports more than one interpretation, retain
  `uncertain`/`insufficient_evidence` rather than forcing agreement.
- A senior adjudicator reviews only the disagreement packet, source evidence,
  annotation guide and annotator rationale. The adjudicator records a reason
  code and may mark the item unresolvable.
- Freeze the adjudicated test set. Never revise test labels after seeing model
  performance except through a documented correction process applied to every
  affected split.
- Report raw agreement, category-specific agreement, adjudication rate and
  unresolved rate. Do not hide disagreements in a single accuracy number.
