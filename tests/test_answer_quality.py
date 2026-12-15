from types import SimpleNamespace

from scripts.evaluate_answer_quality import check_answer


def answer(text="Có.\nA là B [1].", status="success"):
    claim = SimpleNamespace(text="A là B [1].", evidence_id="e1")
    citation = SimpleNamespace(reference=SimpleNamespace(evidence_id="e1"))
    return SimpleNamespace(
        text=text, status=status, claims=(claim,), citations=(citation,),
        qualifications=("Lưu ý thời gian.",), limitations=("Giới hạn dữ liệu.",),
    )


def test_answer_quality_rubric():
    case = {
        "expected_status": "success", "starts_with": "Có.",
        "must_contain": ["A là B"], "min_citations": 1,
        "claims_in_text": True, "has_number": False,
    }
    checks = check_answer(case, answer())
    assert all(checks.values()), checks

    bad = check_answer(case, answer("Có. Lưu ý thời gian. A là B [1]."))
    assert not bad["no_caveat_in_text"]
