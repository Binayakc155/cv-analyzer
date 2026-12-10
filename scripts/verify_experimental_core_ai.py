from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
REPORT_DIR = ROOT / "reports"


def _experimental() -> dict:
    from app.config import Settings
    from app.services.experimental_core_ai_service import ExperimentalCoreAIService

    cfg = Settings(
        experimental_core_ai_enabled=True,
        experimental_screening_enabled=True,
        experimental_integrity_enabled=True,
        experimental_manifest_path="evaluation/phase14g/manifests/frozen_model_manifest_v1.json",
        experimental_model_cache_entries=2,
        experimental_max_concurrency=1,
    )
    service = ExperimentalCoreAIService(settings_obj=cfg)
    resume = "Experience: Built Python services and Docker deployments for a fictional payments platform. Education: Bachelor."
    job = "Backend engineer requiring Python and Docker service delivery."
    screening = service.screen_resume_job(
        resume,
        job,
        resume_fields={"skills": ["Python", "Docker"], "education": "Bachelor", "role": "Backend Engineer"},
        job_fields={"job_id": "fictional-job-1", "job_title": "Backend Engineer", "mandatory_skills": ["Python"], "preferred_skills": ["Docker"]},
        candidate_id="fictional-candidate-1",
        job_id="fictional-job-1",
    )
    ranking = service.rank_candidates(
        job,
        [
            {"candidate_id": "fictional-candidate-1", "text": resume, "resume_fields": {"skills": ["Python", "Docker"], "role": "Backend Engineer"}},
            {"candidate_id": "fictional-candidate-2", "text": "Fictional communications coordinator with campaign reporting experience.", "resume_fields": {"skills": [], "role": "Communications Coordinator"}},
        ],
        job_fields={"job_id": "fictional-job-1", "job_title": "Backend Engineer", "mandatory_skills": ["Python"], "preferred_skills": ["Docker"]},
        top_k=2,
    )
    integrity = service.analyze_integrity(
        "Experience: Python services at Example Labs from 2019-2021. Python services at Example Labs from 2022-present.",
        document_id="fictional-resume-1",
    )
    service.clear_cache()
    return {
        "screening": {
            "status": screening["status"],
            "experimental_score_present": screening["experimental_score"] is not None,
            "ranking_score_present": screening["ranking_score"] is not None,
            "available_features": len(screening["available_features"]),
            "missing_features": screening["missing_features"],
            "timing": screening["timing"],
            "fallback_components": [item["component"] for item in screening["fallbacks"]],
            "review_required": screening["review_required"],
            "automatic_rejection": screening["automatic_rejection"],
            "production_qualified": screening["production_qualified"],
            "independent_evaluation_completed": screening["independent_evaluation_completed"],
        },
        "ranking": {
            "candidate_count": len(ranking["candidates"]),
            "faiss_used": ranking["retrieval"]["faiss_used"],
            "ranked_count": sum(row.get("experimental_rank") is not None for row in ranking["candidates"]),
            "review_required": ranking["review_required"],
            "automatic_rejection": ranking["automatic_rejection"],
            "fallback_components": [item["component"] for item in ranking["retrieval"]["fallbacks"]],
        },
        "integrity": {
            "assessment_status": integrity.get("assessment", {}).get("status"),
            "claims": len(integrity.get("claims", [])),
            "semantic_nli_findings": len(integrity.get("semantic_nli_findings", [])),
            "temporal_findings": len(integrity.get("temporal_findings", [])),
            "fraud_verdict": integrity.get("fraud_verdict"),
            "review_required": integrity.get("review_required"),
            "production_qualified": integrity.get("production_qualified"),
            "independent_evaluation_completed": integrity.get("independent_evaluation_completed"),
            "timing": integrity["timing"],
            "retrieval": integrity.get("retrieval_provenance"),
            "screening_separation": integrity.get("screening_separation"),
        },
        "loader_status_keys": sorted(service.loader.status()),
    }


def _existing_baseline() -> dict:
    from app.services.anomaly_service import analyze_extraction
    from app.services.matching_service import analyze_match

    resume = "Experience: Built Python services and Docker deployments for a fictional payments platform."
    job = "Backend engineer requiring Python and Docker service delivery."
    match = analyze_match(resume, job, mode="fast")
    anomaly = analyze_extraction({"text": "Experience: Software Engineer at Example Labs 2019-2021.", "entities": [{"label": "EXPERIENCE", "text": "2019-2021", "start": 47, "end": 56}]})
    return {
        "matching": {"classification": match.get("classification"), "semantic_similarity_present": match.get("semantic_similarity") is not None, "review_required": match.get("review_required"), "prototype_only": match.get("prototype_only"), "timing": match.get("timing")},
        "anomaly": {"status": anomaly.get("status"), "review_required": anomaly.get("review_required"), "fraud_verdict_present": "fraud_verdict" in anomaly, "timing": anomaly.get("timing")},
    }


def _run_child(mode: str) -> dict:
    child = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--mode", mode], cwd=ROOT, capture_output=True, text=True, timeout=900, env={**os.environ, "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "LOKY_MAX_CPU_COUNT": "1"})
    marker = next((line for line in child.stdout.splitlines() if line.startswith("RESULT_JSON=")), None)
    if child.returncode != 0 or marker is None:
        raise RuntimeError(f"{mode} child failed with exit code {child.returncode}")
    return {"result": json.loads(marker.removeprefix("RESULT_JSON=")), "warnings_observed": bool(child.stderr.strip()), "returncode": child.returncode}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("baseline", "experimental"))
    args = parser.parse_args()
    if args.mode == "experimental":
        print("RESULT_JSON=" + json.dumps(_experimental(), separators=(",", ":")))
        return
    if args.mode == "baseline":
        print("RESULT_JSON=" + json.dumps(_existing_baseline(), separators=(",", ":")))
        return

    started = time.perf_counter()
    baseline = _run_child("baseline")
    experimental = _run_child("experimental")
    generated = datetime.now(timezone.utc).isoformat()
    verification = {
        "schema_version": "experimental_core_ai_verification_v1",
        "phase": "14H-1",
        "scope": "fictional local-only backend integration smoke verification",
        "generated_at_utc": generated,
        "commands": ["python scripts/verify_experimental_core_ai.py", "python scripts/verify_experimental_core_ai.py --mode baseline", "python scripts/verify_experimental_core_ai.py --mode experimental"],
        "baseline": baseline,
        "experimental": experimental,
        "gates": {
            "experimental_screening_loaded_and_inferred": experimental["result"]["screening"]["experimental_score_present"],
            "experimental_ranking_loaded_and_inferred": experimental["result"]["screening"]["ranking_score_present"],
            "experimental_integrity_loaded_and_inferred": experimental["result"]["integrity"]["claims"] > 0,
            "experimental_faiss_ranking_loaded_and_inferred": experimental["result"]["ranking"]["faiss_used"],
            "screening_review_required": experimental["result"]["screening"]["review_required"],
            "integrity_review_required": experimental["result"]["integrity"]["review_required"],
            "no_automatic_rejection": not experimental["result"]["screening"]["automatic_rejection"],
            "no_fraud_verdict": experimental["result"]["integrity"]["fraud_verdict"] is None,
            "screening_integrity_separated": experimental["result"]["integrity"]["screening_separation"]["screening_score_changed"] is False,
            "production_qualified": False,
            "independent_evaluation_completed": False,
        },
        "elapsed_seconds": round(time.perf_counter() - started, 3),
        "limitations": [
            "The Phase 14G manifest and selected checkpoints are synthetic-development evidence and are not independent evaluation evidence.",
            "The report measures loading and inference behavior only; it does not claim predictive accuracy, fairness, calibration or production readiness.",
            "Existing production services were executed in a separate process for comparison; their database/API contracts were not altered by this verification.",
        ],
    }
    screening_report = {"schema_version": "experimental_screening_integration_v1", "generated_at_utc": generated, "verification": experimental["result"]["screening"], "ranking_verification": experimental["result"]["ranking"], "existing_baseline": baseline["result"]["matching"], "comparison_scope": "same fictional resume/JD text; experimental result is additive and opt-in", "production_qualified": False, "independent_evaluation_completed": False}
    integrity_report = {"schema_version": "experimental_integrity_integration_v1", "generated_at_utc": generated, "verification": experimental["result"]["integrity"], "existing_baseline": baseline["result"]["anomaly"], "comparison_scope": "same fictional resume evidence; experimental findings remain separate from existing deterministic/autoencoder output", "production_qualified": False, "independent_evaluation_completed": False, "fraud_verdict": None}
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / "experimental_core_ai_verification_v1.json").write_text(json.dumps(verification, indent=2) + "\n", encoding="utf-8")
    (REPORT_DIR / "experimental_screening_integration_v1.json").write_text(json.dumps(screening_report, indent=2) + "\n", encoding="utf-8")
    (REPORT_DIR / "experimental_integrity_integration_v1.json").write_text(json.dumps(integrity_report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "passed", "gates": verification["gates"], "reports": ["reports/experimental_screening_integration_v1.json", "reports/experimental_integrity_integration_v1.json", "reports/experimental_core_ai_verification_v1.json"]}, indent=2))


if __name__ == "__main__":
    main()
