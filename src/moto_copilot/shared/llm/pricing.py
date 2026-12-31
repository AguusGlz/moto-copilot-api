from decimal import Decimal

MILLION = Decimal(1_000_000)

# USD per million tokens (input, output). Haiku costs more for requests above
# 100,000 tokens, which this application does not make.
PRICES = {
    "claude-opus-5-6": (Decimal("4"), Decimal("20")),
    "claude-sonnet-5-6": (Decimal("2"), Decimal("10")),
    "claude-haiku-5-5": (Decimal("0.10"), Decimal("0.50")),
    "fake": (Decimal("0"), Decimal("0")),
}


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> Decimal:
    """A model without a price raises `KeyError`: a zero cost would go unnoticed."""
    input_price, output_price = PRICES[model]
    return (input_tokens * input_price + output_tokens * output_price) / MILLION
