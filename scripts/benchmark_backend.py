"""Measure representative local prototype inference, API, database, and report paths."""

from __future__ import annotations

import asyncio
import json
import os
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import httpx
import psutil
from sqlalchemy import select, text

from app.database.session import SessionLocal, engine
from app.main import app
from app.models import User
from app.services.anomaly_service import analyze_extraction
from app.services.dashboard_service import candidate_dashboard
from app.services.matching_service import analyze_match
from app.services.ranking_service import rank_candidates
from app.services.recommendation_service import generate_recommendations
from app.services.report_service import serialize_payload
from app.services.skill_gap_service import analyze_skill_gap

RESUME = "Fictional candidate uses Python, SQL, FastAPI, and Docker with four years of experience."
JOB = "Python and SQL are required. FastAPI is preferred for this fictional backend role."
PROCESS = psutil.Process()


def rss_mb() -> float:
    return round(PROCESS.memory_info().rss / (1024 * 1024), 2)


def measure(name: str, action) -> dict:
    before = rss_mb()
    started = time.perf_counter()
    value = action()
    elapsed = round(time.perf_counter() - started, 4)
    after = rss_mb()
    return {"name": name, "status": "passed", "seconds": elapsed, "rss_before_mb": before, "rss_after_mb": after, "rss_delta_mb": round(after - before, 2), "output_type": type(value).__name__}


def api_latency(path: str, count: int = 5) -> dict:
    async def run() -> list[float]:
        transport = httpx.ASGITransport(app=app)
        values = []
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            for _ in range(count):
                started = time.perf_counter()
                response = await client.get(path)
                response.raise_for_status()
                values.append(time.perf_counter() - started)
        return values

    values = asyncio.run(run())
    return {"path": path, "count": count, "min_seconds": round(min(values), 4), "median_seconds": round(statistics.median(values), 4), "max_seconds": round(max(values), 4)}


def main() -> int:
    jobs = [{"job_id": str(uuid4()), "description": JOB, "title": "Fictional API role", "employer_id": str(uuid4()), "content_version": 1, "skills": []}]
    benchmark = {
        "matching": [measure("cold", lambda: analyze_match(RESUME, JOB, mode="hybrid")), measure("warm", lambda: analyze_match(RESUME, JOB, mode="hybrid"))],
        "recommendation": [measure("cold", lambda: generate_recommendations(RESUME, jobs, 1)), measure("warm", lambda: generate_recommendations(RESUME, jobs, 1))],
        "skill_gap": [measure("cold", lambda: analyze_skill_gap(RESUME, JOB)), measure("warm", lambda: analyze_skill_gap(RESUME, JOB))],
        "ranking": [measure("cold", lambda: rank_candidates(JOB, [{"candidate_id": "fictional-1", "text": RESUME}], 1)), measure("warm", lambda: rank_candidates(JOB, [{"candidate_id": "fictional-1", "text": RESUME}], 1))],
        "inconsistency": [measure("cold", lambda: analyze_extraction({"EXPERIENCE": ["Example Labs 2021-2024"]})), measure("warm", lambda: analyze_extraction({"EXPERIENCE": ["Example Labs 2021-2024"]}))],
        "reports": [measure(fmt, lambda fmt=fmt: serialize_payload({"scope": "fictional", "review_required": True}, fmt, "Benchmark")) for fmt in ("json", "csv", "pdf")],
        "api": [api_latency("/health"), api_latency("/health/database"), api_latency("/openapi.json")],
        "memory": {"process_rss_after_mb": rss_mb()},
        "offline": {key: os.getenv(key) for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_DATASETS_OFFLINE")},
    }
    if SessionLocal is not None:
        with SessionLocal() as session:
            candidate = session.scalar(select(User).where(User.role == "candidate").order_by(User.created_at).limit(1))
            if candidate:
                benchmark["database"] = [measure("candidate_dashboard", lambda: candidate_dashboard(session, candidate))]
                candidate_id = candidate.id
                def dashboard_request(_index: int) -> dict:
                    with SessionLocal() as worker_session:
                        worker = worker_session.get(User, candidate_id)
                        return candidate_dashboard(worker_session, worker)
                started = time.perf_counter()
                with ThreadPoolExecutor(max_workers=4) as pool:
                    concurrent_results = list(pool.map(dashboard_request, range(4)))
                benchmark["concurrency"] = {"operation": "candidate_dashboard", "workers": 4, "requests": len(concurrent_results), "elapsed_seconds": round(time.perf_counter() - started, 4), "all_completed": len(concurrent_results) == 4}
        if engine is not None:
            with engine.connect() as connection:
                started = time.perf_counter(); connection.execute(text("SELECT 1")); benchmark["database_health_seconds"] = round(time.perf_counter() - started, 4)
    benchmark["cache_status"] = {
        "matching": __import__("app.services.matching_service", fromlist=["_loader"])._loader.status(),
        "recommendation": __import__("app.services.recommendation_service", fromlist=["_loader"])._loader.status(),
        "skill_gap": __import__("app.services.skill_gap_service", fromlist=["_loader"])._loader.status(),
        "ranking": __import__("app.services.ranking_service", fromlist=["_loader"])._loader.status(),
    }
    output = ROOT / "reports/backend_performance_v1.json"
    output.write_text(json.dumps({"schema_version": "1.0", "phase": "12L", "device": "cpu", "benchmark": benchmark, "limitations": ["Single local Windows process and fictional short inputs.", "Measurements are not production capacity guarantees.", "Inference remains synchronous inside FastAPI's sync endpoint threadpool; production requires worker/task-queue deployment for heavy workloads."]}, indent=2, default=str), encoding="utf-8")
    print(json.dumps({"benchmark_groups": list(benchmark), "output": str(output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
