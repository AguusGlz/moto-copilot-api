from decimal import Decimal

import pytest

from moto_copilot.shared.llm.pricing import cost_usd


def test_cost_adds_input_and_output() -> None:
    assert cost_usd("claude-opus-5-6", 1_000_000, 1_000_000) == Decimal("24")


def test_unknown_model_is_an_error() -> None:
    with pytest.raises(KeyError):
        cost_usd("otro", 1, 1)
