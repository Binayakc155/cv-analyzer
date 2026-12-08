from app.services.skill_gap_service import analyze_skill_gap, generate_roadmap, validate_roadmap_graph


def test_actual_offline_skill_gap_models_and_categories():
    result = analyze_skill_gap("Experienced Python developer. Learning React.", "Python is mandatory. React is preferred. Docker is optional.")
    assert result["prototype_only"] is True
    assert result["qualified"] is False
    assert result["review_required"] is True
    assert "model_provenance" in result
    assert isinstance(result["skills"], list)


def test_graph_and_confirmed_gap_only_roadmap():
    graph = validate_roadmap_graph()
    assert graph["cycle_free"] is True
    assert graph["skill_count"] == 18
    gap = {"skills": [{"skill_id": "x", "canonical_name": "FastAPI", "priority": "mandatory", "claim_status": "aspirational", "result": "development_gap", "jd_evidence": [], "resume_evidence": []}], "jd_review_candidates": [], "resume_review_candidates": []}
    roadmap = generate_roadmap(gap, [{"skill_key": "x", "canonical_name": "FastAPI", "decision": "confirm_learning_need"}])
    assert roadmap["confirmed_learning_needs"] == ["FastAPI"]
    assert any(item["skill"] == "FastAPI" for item in roadmap["learning_sequence"])
    assert all(item["progress_status"] == "not_started" for item in roadmap["learning_sequence"])
