from decimal import Decimal

MILLION = Decimal(1_000_000)

# USD por millón de tokens (entrada, salida). Haiku cuesta más en pedidos de
# más de 100.000 tokens, que esta aplicación no hace.
PRICES = {
    "claude-opus-5-6": (Decimal("4"), Decimal("20")),
    "claude-sonnet-5-6": (Decimal("2"), Decimal("10")),
    "claude-haiku-5-5": (Decimal("0.10"), Decimal("0.50")),
    "fake": (Decimal("0"), Decimal("0")),
}


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> Decimal:
    """Un modelo sin precio lanza `KeyError`: un costo en cero pasaría inadvertido."""
    input_price, output_price = PRICES[model]
    return (input_tokens * input_price + output_tokens * output_price) / MILLION
