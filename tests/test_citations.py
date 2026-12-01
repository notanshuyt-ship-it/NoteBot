from backend.core.evidence_validator import validate_and_ground_answer


def test_evidence_validator_strips_hallucinated_citations_and_preserves_conflicts():
    evidence_map = {
        "E1": {
            "document_id": "d1",
            "document_name": "Notes_A.pdf",
            "page_number": 3,
            "section_heading": "Boiling Point",
            "content": "Source A states the boiling point is 100 degrees Celsius.",
            "score": 0.9,
        },
        "E2": {
            "document_id": "d2",
            "document_name": "Notes_B.pdf",
            "page_number": 7,
            "section_heading": "Boiling Point",
            "content": "Source B states the boiling point is 95 degrees Celsius at high altitude.",
            "score": 0.85,
        },
    }

    raw = "Notes_A states 100 C [E1], while Notes_B states 95 C [E2]. Fabricated [E99]."
    res = validate_and_ground_answer(raw, evidence_map, strict_mode=True)
    assert "[E99]" not in res["answer"]
    assert len(res["sources"]) == 2
    assert {s["document_name"] for s in res["sources"]} == {"Notes_A.pdf", "Notes_B.pdf"}
