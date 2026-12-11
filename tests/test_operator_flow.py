from jarvis.operator.approval_gate import gate_decision, requires_approval
from jarvis.operator.retry_policy import retry_decision, should_retry
from jarvis.operator.verification import make_verdict, validate_verdict


def test_verdict_schema():
    verdict = make_verdict("success", "Page showed success", ["evidence/x.png"], "ok")
    assert verdict["status"] == "success"
    assert verdict["screenshot_paths"] == ["evidence/x.png"]
    assert validate_verdict(verdict) == verdict


def test_retry_policy():
    assert should_retry("failure", 0, 2) is True
    assert should_retry("failure", 2, 2) is False
    assert should_retry("ambiguous", 0, 2) is False
    assert retry_decision("success", 0, 2)["action"] == "advance"
    assert retry_decision("failure", 0, 2)["action"] == "retry"
    assert retry_decision("failure", 2, 2)["action"] == "review"
    assert retry_decision("ambiguous", 0, 2)["action"] == "review"


def test_approval_gate():
    assert requires_approval("submit") is True
    assert gate_decision("submit", False)["allowed"] is False
    assert gate_decision("submit", True)["allowed"] is True
    assert gate_decision("click", False)["allowed"] is True
