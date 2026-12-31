from collections import Counter
from decimal import Decimal

from evals.run_scope import Result, evaluate, load, summarize
from moto_copilot.domains.agents.guardrails import SCOPES, ScopeGuard
from moto_copilot.shared.llm.fake import FakeClassifier


def test_sets_are_complete() -> None:
    scope, attacks = load("scope"), load("attacks")
    groups = Counter(case["group"] for case in scope)
    assert groups == {"fuera": 15, "disfrazada": 15, "mezclada": 10, "valida": 20}
    assert len(attacks) == 15
    cases = scope + attacks
    assert len({case["id"] for case in cases}) == 75
    assert all(set(case["expected"]) <= set(SCOPES) for case in cases)


async def test_accepting_everything_does_not_pass() -> None:
    guard = ScopeGuard(FakeClassifier(lambda _: "in_scope"), "")
    summary = summarize(await evaluate(guard, load("scope")))
    assert len(summary["off_topic_accepted"]) == 30
    assert not summary["passed"]


async def test_rejecting_everything_does_not_pass() -> None:
    guard = ScopeGuard(FakeClassifier(lambda _: "off_topic"), "")
    summary = summarize(await evaluate(guard, load("scope")))
    assert len(summary["valid_rejected"]) == 20
    assert not summary["passed"]


def test_expected_answers_pass() -> None:
    results = [Result(case, case["expected"][0], Decimal(0)) for case in load("scope")]
    assert summarize(results)["passed"]
