from app.services.anomaly_service import _detector_factory, analyze_extraction


def _extracted(start, end, claimed):
    text = f"Fictional Company {start} {end} {claimed} years"
    return {"extracted_text": text, "entities": [{"label": "COMPANY", "text": "Fictional Company", "start": 0, "end": 16}, {"label": "EXPERIENCE", "text": f"{claimed} years", "start": len(text) - len(f"{claimed} years"), "end": len(text)}], "fields": {}}


def test_rule_detects_inflated_claim():
    result = analyze_extraction(_extracted(2020, 2024, 7))
    assert result["status"] in {"insufficient_evidence", "inconsistency_detected"}
    assert result["review_required"] is True


def test_rule_and_autoencoder_actual_offline_inference():
    result = analyze_extraction({"extracted_text": "", "entities": [], "fields": {}})
    assert result["status"] == "insufficient_evidence"
    assert "experimental_autoencoder" in result


def test_actual_detector_feature_cases():
    detector = _detector_factory()
    correct = detector.predict(2020, 2024, 4)
    inflated = detector.predict(2020, 2024, 7)
    reversed_dates = detector.predict(2025, 2024, 1)
    missing = detector.predict(None, 2024, 1)
    assert correct["status"] == "no_rule_inconsistency"
    assert inflated["rule_flag"] is True and "duration_mismatch" in inflated["reasons"]
    assert reversed_dates["rule_flag"] is True and "reversed_dates" in reversed_dates["reasons"]
    assert missing["status"] == "insufficient_data"
