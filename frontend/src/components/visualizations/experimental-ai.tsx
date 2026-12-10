"use client";

import { AlertTriangle, Clock3, FlaskConical, ShieldAlert } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { StatusNotice } from "@/components/ui/status-notice";
import { ModelProvenance, ReviewRequiredNotice, ScoreGauge } from "@/components/visualizations/ai-visualizations";
import type { ExperimentalIntegrity, ExperimentalRanking, ExperimentalScreening, IntegrityFinding } from "@/lib/api/experimental";

function textValue(value: unknown, fallback = "Unavailable") {
  if (value === null || value === undefined || value === "") return fallback;
  return String(value);
}

function numberValue(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function labelFor(value: string) {
  return value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function statusTone(value?: string | null): "neutral" | "success" | "warning" | "danger" | "info" {
  if (value === "evidence_supported_contradiction") return "danger";
  if (value === "potential_inconsistency" || value === "insufficient_evidence") return "warning";
  if (value === "no_contradiction_detected") return "success";
  return "info";
}

export function ExperimentalPreviewNotice({ disabled = false }: { disabled?: boolean }) {
  return (
    <StatusNotice title={disabled ? "Advanced AI preview unavailable" : "Advanced AI preview mode"} review>
      <span className="inline-flex flex-wrap items-center gap-x-2 gap-y-1">
        <FlaskConical className="h-4 w-4" aria-hidden="true" />
        Experimental local research output. Independent evaluation is pending, human review is required, and no automatic candidate rejection is performed.
        {disabled ? " The backend feature flag is currently disabled; this control cannot enable it." : ""}
      </span>
    </StatusNotice>
  );
}

function WarningList({ warnings }: { warnings?: string[] }) {
  if (!warnings?.length) return null;
  return (
    <div className="space-y-2" aria-label="Experimental warnings">
      {warnings.map((warning, index) => (
        <p className="rounded-md border border-warning/30 bg-warning/5 p-3 text-xs text-muted-foreground" key={warning + "-" + index}>
          {warning}
        </p>
      ))}
    </div>
  );
}

function FeatureList({ title, values }: { title: string; values: string[] }) {
  return (
    <div className="rounded-lg border p-4">
      <p className="text-sm font-semibold">{title}</p>
      {values.length ? (
        <ul className="mt-2 space-y-1 text-xs text-muted-foreground">
          {values.map((value) => <li key={value}>{labelFor(value)}</li>)}
        </ul>
      ) : (
        <p className="mt-2 text-xs text-muted-foreground">None returned</p>
      )}
    </div>
  );
}

export function ExperimentalScreeningResult({ result }: { result: ExperimentalScreening }) {
  const features = result.features ?? {};
  const timing = result.timing ?? {};
  return (
    <Card className="border-primary/25">
      <CardHeader>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <CardTitle>Advanced screening preview</CardTitle>
            <p className="mt-1 text-sm text-muted-foreground">The backend returned a null-aware research feature explanation for this resume and job.</p>
          </div>
          <Badge tone="warning">{textValue(result.status, "evidence_review")}</Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-5">
        <div className="grid gap-3 sm:grid-cols-2">
          <ScoreGauge label="Experimental relevance" value={result.experimental_score} />
          <ScoreGauge label="Experimental ranking score" value={result.ranking_score} />
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {result.feature_names.map((name) => (
            <ScoreGauge key={name} label={labelFor(name)} value={numberValue(features[name])} />
          ))}
        </div>
        <div className="grid gap-3 sm:grid-cols-3">
          <FeatureList title="Available evidence" values={result.available_features} />
          <FeatureList title="Unavailable evidence" values={result.missing_features} />
          <div className="rounded-lg border p-4 text-xs text-muted-foreground">
            <p className="font-semibold text-foreground">Retrieval</p>
            <p className="mt-2">Primary method: {textValue(result.retrieval?.primary)}</p>
            <p className="mt-1">Semantic fallback: {result.retrieval?.semantic_fallback_available === true ? "Available" : "Unavailable"}</p>
            <p className="mt-1">FAISS: {result.retrieval?.faiss_used === true ? "Used" : "Not used"}</p>
          </div>
        </div>
        <div className="grid gap-3 text-xs text-muted-foreground sm:grid-cols-2">
          <p className="inline-flex items-center gap-2"><Clock3 className="h-3.5 w-3.5" aria-hidden="true" />Inference time: {numberValue(timing.total_seconds)?.toFixed(2) ?? "Unavailable"} seconds</p>
          <p>Score scale: {textValue(result.score_scale)}</p>
        </div>
        <ModelProvenance provenance={result.model_provenance} modelVersion={textValue(result.model_provenance?.fusion)} />
        <WarningList warnings={result.warnings} />
        {result.fallbacks?.length ? <FeatureList title="Fallback details" values={result.fallbacks.map((item) => textValue(item.component) + ": " + textValue(item.error))} /> : null}
        <ReviewRequiredNotice title="Interpretation limits">Null values remain unavailable. These scores are not hiring probabilities, are not production-qualified, and do not trigger rejection.</ReviewRequiredNotice>
      </CardContent>
    </Card>
  );
}

function findingRows(result: ExperimentalIntegrity) {
  const deterministic: Array<{ source: string; rows: IntegrityFinding[] | undefined }> = [
    { source: "Temporal findings", rows: result.temporal_findings },
    { source: "Numerical findings", rows: result.numerical_findings },
    { source: "Cross-section findings", rows: result.cross_section_findings },
    { source: "Knowledge findings", rows: result.knowledge_findings },
    { source: "Structured reasoning", rows: result.structured_reasoning_findings },
  ];
  const semantic: Array<{ source: string; rows: IntegrityFinding[] | undefined }> = [
    { source: "Semantic findings", rows: result.semantic_findings },
    { source: "Semantic NLI findings", rows: result.semantic_nli_findings },
  ];
  return {
    deterministic: deterministic.flatMap(({ source, rows }) => (rows ?? []).map((row) => ({ source, row }))),
    semantic: semantic.flatMap(({ source, rows }) => (rows ?? []).map((row) => ({ source, row }))),
  };
}

function FindingList({ title, rows }: { title: string; rows: Array<{ source: string; row: IntegrityFinding }> }) {
  const id = title.toLowerCase().replaceAll(" ", "-") + "-heading";
  return (
    <section aria-labelledby={id}>
      <div className="mb-3 flex items-center justify-between gap-2">
        <h4 id={id} className="text-sm font-semibold">{title}</h4>
        <Badge tone={rows.length ? "warning" : "neutral"}>{rows.length} returned</Badge>
      </div>
      {rows.length ? (
        <div className="space-y-3">
          {rows.map(({ source, row }, index) => (
            <details className="rounded-lg border p-4" key={source + "-" + row.category + "-" + index}>
              <summary className="flex cursor-pointer list-none flex-wrap items-center gap-2">
                <Badge tone={statusTone(row.outcome)}>{textValue(row.outcome)}</Badge>
                <span className="font-medium">{labelFor(textValue(row.category, "Finding"))}</span>
                <span className="text-xs text-muted-foreground">{textValue(row.uncertainty)} uncertainty</span>
              </summary>
              <div className="mt-3 space-y-3 text-sm">
                <p>{textValue(row.explanation)}</p>
                <p className="text-xs text-muted-foreground">Method: {textValue(row.method)} · Source: {source}</p>
                {row.evidence?.length ? (
                  <div className="space-y-2">
                    <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Supporting evidence</p>
                    {row.evidence.map((evidence, evidenceIndex) => <blockquote className="rounded border bg-surface-subtle p-3 text-xs" key={textValue(evidence.claim_id) + "-" + evidenceIndex}>{textValue(evidence.text)} <span className="text-muted-foreground">({textValue(evidence.start)}–{textValue(evidence.end)})</span></blockquote>)}
                  </div>
                ) : <p className="text-xs text-muted-foreground">No evidence span was returned.</p>}
                {row.alternatives?.length ? <FeatureList title="Alternative explanations" values={row.alternatives} /> : null}
                {row.abstention_reason ? <p className="rounded border p-3 text-xs text-muted-foreground">Abstention reason: {row.abstention_reason}</p> : null}
              </div>
            </details>
          ))}
        </div>
      ) : <p className="text-sm text-muted-foreground">No findings returned for this category.</p>}
    </section>
  );
}

export function ExperimentalIntegrityResult({ result }: { result: ExperimentalIntegrity }) {
  const groups = findingRows(result);
  const assessment = result.assessment ?? {};
  return (
    <Card className="border-warning/30">
      <CardHeader>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <CardTitle>CV Integrity Analysis</CardTitle>
            <p className="mt-1 text-sm text-muted-foreground">Neutral evidence observations from deterministic rules and an experimental semantic review assistant.</p>
          </div>
          <Badge tone="warning">{textValue(assessment.status, "review_required")}</Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-5">
        <div className="grid gap-3 sm:grid-cols-3">
          <div className="rounded-lg border p-4"><p className="text-xs text-muted-foreground">Claims inspected</p><p className="mt-1 text-xl font-semibold">{result.claims?.length ?? "Unavailable"}</p></div>
          <div className="rounded-lg border p-4"><p className="text-xs text-muted-foreground">Deterministic observations</p><p className="mt-1 text-xl font-semibold">{groups.deterministic.length}</p></div>
          <div className="rounded-lg border p-4"><p className="text-xs text-muted-foreground">Semantic observations</p><p className="mt-1 text-xl font-semibold">{groups.semantic.length}</p></div>
        </div>
        <div className="flex items-start gap-3 rounded-lg border border-warning/30 bg-warning/5 p-4 text-sm">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-warning" aria-hidden="true" />
          <p><strong>No fraud verdict is produced.</strong> Findings are uncertain signals requiring human verification and may have legitimate alternative explanations.</p>
        </div>
        <FindingList title="Deterministic and structured observations" rows={groups.deterministic} />
        <FindingList title="Experimental semantic observations" rows={groups.semantic} />
        <WarningList warnings={result.warnings} />
        <ModelProvenance provenance={result.model_provenance} modelVersion={textValue(result.model_provenance?.engine)} />
        <p className="text-xs text-muted-foreground">Retrieval method: {textValue(result.retrieval_provenance?.method)}. Independent evaluation remains pending.</p>
      </CardContent>
    </Card>
  );
}

export function ExperimentalRankingResult({ result }: { result: ExperimentalRanking }) {
  return (
    <Card className="border-primary/25">
      <CardHeader>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <CardTitle>Advanced ranking preview</CardTitle>
            <p className="mt-1 text-sm text-muted-foreground">Authorized application records are compared with the opt-in research ranker. Candidates outside Top-K remain visible.</p>
          </div>
          <Badge tone="warning">evidence_review</Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {result.candidates.length ? (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[720px] text-left text-sm">
              <caption className="sr-only">Experimental candidate ranking preview</caption>
              <thead className="border-b text-xs uppercase tracking-wide text-muted-foreground"><tr><th className="px-3 py-3">Position</th><th className="px-3 py-3">Authorized candidate</th><th className="px-3 py-3">Relevance</th><th className="px-3 py-3">Rank score</th><th className="px-3 py-3">Retrieval</th><th className="px-3 py-3">State</th></tr></thead>
              <tbody>{result.candidates.map((candidate) => <tr className="border-b last:border-0" key={candidate.candidate_id}><td className="px-3 py-3 font-medium">{candidate.experimental_rank ?? "Unavailable"}</td><td className="px-3 py-3"><span className="font-mono text-xs">{candidate.candidate_id}</span><p className="mt-1 text-xs text-muted-foreground">Identity shown only within this authorized employer scope.</p></td><td className="px-3 py-3">{numberValue(candidate.experimental_score)?.toFixed(3) ?? "Unavailable"}</td><td className="px-3 py-3">{numberValue(candidate.ranking_score)?.toFixed(3) ?? "Unavailable"}</td><td className="px-3 py-3">{candidate.retrieval_rank ?? "Unavailable"}</td><td className="px-3 py-3"><Badge tone={candidate.status === "not_reranked" ? "neutral" : "warning"}>{textValue(candidate.status, "not_reranked")}</Badge></td></tr>)}</tbody>
            </table>
          </div>
        ) : <p className="text-sm text-muted-foreground">No active authorized applications with extractable resume text were returned.</p>}
        <ModelProvenance provenance={result.model_provenance} modelVersion={textValue(result.model_provenance?.ranker)} />
        {result.limitations?.length ? <WarningList warnings={result.limitations} /> : null}
        <ReviewRequiredNotice title="Ranking interpretation">Ranking scores are experimental review signals, not hiring probabilities. They do not include integrity findings and do not automatically reject candidates.</ReviewRequiredNotice>
      </CardContent>
    </Card>
  );
}

export function ExperimentalErrorNotice({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="flex flex-col gap-3 rounded-lg border border-danger/30 bg-danger/5 p-4 text-sm" role="alert">
      <div className="flex gap-3"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-danger" aria-hidden="true" /><p>{message}</p></div>
      {onRetry ? <button className="self-start rounded-md border px-3 py-2 text-sm font-medium hover:bg-accent" onClick={onRetry}>Retry preview</button> : null}
    </div>
  );
}
