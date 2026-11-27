from scripts.study import choice, fraction, review_route, summarize


def unit(a, b, gold):
    return {
        "route": review_route(a, b),
        "factual_correct": a == gold,
        "conversational_correct": b == gold,
    }


def test_review_does_not_certify_agreement():
    rows = [unit(1, 1, 2), unit(2, 1, 2), unit(2, 2, 2), unit(1, 2, 1)]
    result = summarize(rows)
    assert result["stable_wrong"] == 1
    assert result["errors_routed"] == 2
    assert result["retained_accuracy"] == 0.5
    assert result["coverage"] == 0.5


def test_missing_or_invalid_choice_is_not_agreement():
    assert review_route(None, None) == "unresolved"
    assert review_route(1, None) == "unresolved"
    assert choice("nan") is None
    assert choice("3") is None
    assert choice("1.0") == 1
    assert choice("{chosen_answer:1}") is None


def test_no_retained_answer_is_undefined():
    result = summarize([unit(1, 2, 1)])
    assert result["retained_accuracy"] is None
    assert fraction(0, 0) is None
