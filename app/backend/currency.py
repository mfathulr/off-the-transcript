"""Deterministic reference exchange rates and BDT conversion for screening inputs."""

from __future__ import annotations

from typing import Literal

SupportedCurrency = Literal["BDT", "IDR", "USD", "EUR", "GBP", "MYR", "SGD", "INR"]

CURRENCY_TO_BDT_RATES: dict[str, float] = {
    "BDT": 1.0,
    "IDR": 0.0073,
    "USD": 119.5,
    "EUR": 126.0,
    "GBP": 151.0,
    "MYR": 27.0,
    "SGD": 89.0,
    "INR": 1.41,
}

CURRENCY_LABELS: dict[str, str] = {
    "BDT": "BDT · Bangladeshi Taka",
    "IDR": "IDR · Indonesian Rupiah",
    "USD": "USD · US Dollar",
    "EUR": "EUR · Euro",
    "GBP": "GBP · British Pound",
    "MYR": "MYR · Malaysian Ringgit",
    "SGD": "SGD · Singapore Dollar",
    "INR": "INR · Indian Rupee",
}

MAX_COST_BDT = 100000.0


def convert_living_cost_to_bdt(amount: float, currency: str = "BDT") -> tuple[float, float]:
    """Convert a monthly living cost value from a supported currency into BDT."""
    code = str(currency or "BDT").strip().upper()
    if code not in CURRENCY_TO_BDT_RATES:
        supported = ", ".join(CURRENCY_TO_BDT_RATES)
        raise ValueError(f"Unsupported currency '{currency}'. Supported currencies: {supported}.")
    rate = CURRENCY_TO_BDT_RATES[code]
    return round(float(amount) * rate, 2), rate


def list_supported_currencies() -> list[dict[str, object]]:
    """Return supported currency metadata and fixed reference conversion rates to BDT."""
    return [
        {
            "code": code,
            "label": CURRENCY_LABELS[code],
            "rate_to_bdt": rate,
        }
        for code, rate in CURRENCY_TO_BDT_RATES.items()
    ]
