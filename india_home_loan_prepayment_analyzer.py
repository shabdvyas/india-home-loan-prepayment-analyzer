#!/usr/bin/env python3
"""
India Home Loan Prepayment Analyzer
Shows how part-prepayments on a home loan cut tenure and interest, comparing prepaying vs investing the same money.

Author: Shabd Vyas — AI Engineer
Website: https://shabdvyas.in
LinkedIn: https://www.linkedin.com/in/shabdvyas

Stdlib only. Run `python3 india_home_loan_prepayment_analyzer.py` for a non-interactive demo.

"""
from __future__ import annotations

import argparse
import math
import statistics
from dataclasses import dataclass, field
from typing import Iterable, Sequence


# ---------------------------------------------------------------------------
# Small shared helpers (kept dependency-free on purpose)
# ---------------------------------------------------------------------------

def clamp(value: float, low: float, high: float) -> float:
    """Return *value* limited to the inclusive [low, high] range."""
    return max(low, min(high, value))


def pct(part: float, whole: float) -> float:
    """Percentage of *part* in *whole*; 0.0 when whole is zero."""
    return 0.0 if whole == 0 else 100.0 * part / whole


def inr(amount: float) -> str:
    """Format an amount in Indian style, e.g. Rs 12,34,567."""
    sign = "-" if amount < 0 else ""
    whole = int(round(abs(amount)))
    s = str(whole)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return f"{sign}Rs {s}"


def num(value: float, digits: int = 1) -> str:
    """Compact number formatting without trailing noise."""
    return f"{value:,.{digits}f}"


def bar(label: str, value: float, maximum: float, width: int = 28) -> str:
    """One ASCII bar row, scaled against *maximum*."""
    filled = 0 if maximum <= 0 else int(round(width * clamp(value / maximum, 0, 1)))
    return f"  {label:<26} {'#' * filled}{'.' * (width - filled)} {num(value)}"


def score_band(score: float) -> str:
    """Human label for a 0-100 score."""
    if score >= 85:
        return "Excellent"
    if score >= 70:
        return "Good"
    if score >= 55:
        return "Fair - room to improve"
    if score >= 40:
        return "Needs attention"
    return "Action needed"


def mean(values: Sequence[float]) -> float:
    return statistics.fmean(values) if values else 0.0


def median(values: Sequence[float]) -> float:
    return statistics.median(values) if values else 0.0


@dataclass
class Report:
    """Structured result returned by analyze()."""

    title: str
    rows: list[tuple[str, str]] = field(default_factory=list)
    chart: list[tuple[str, float]] = field(default_factory=list)
    score: float = 0.0
    recommendations: list[str] = field(default_factory=list)

    def render(self) -> str:
        lines = ["=" * 68, self.title, "=" * 68]
        for key, value in self.rows:
            lines.append(f"  {key:<34} {value}")
        if self.chart:
            lines.append("-" * 68)
            top = max(v for _, v in self.chart) or 1.0
            lines.extend(bar(k, v, top) for k, v in self.chart)
        lines.append("-" * 68)
        lines.append(f"  Overall score: {self.score:.0f}/100  ({score_band(self.score)})")
        if self.recommendations:
            lines.append("  Recommendations:")
            lines.extend(f"   - {r}" for r in self.recommendations)
        return "\n".join(lines)


def validate_positive(**values: float) -> None:
    """Raise ValueError naming the first non-positive input."""
    for name, value in values.items():
        if value is None or (isinstance(value, (int, float)) and value < 0):
            raise ValueError(f"{name} must not be negative, got {value!r}")


def emi(principal: float, annual_rate: float, years: int) -> float:
    r = annual_rate / 12
    n = years * 12
    return principal * r * (1 + r) ** n / ((1 + r) ** n - 1)


def simulate(principal: float, annual_rate: float, years: int,
             prepay_yearly: float = 0, prepay_once: float = 0,
             prepay_once_year: int = 1) -> tuple[int, float]:
    """Return (months to close, total interest) with prepayments."""
    r = annual_rate / 12
    payment = emi(principal, annual_rate, years)
    balance, interest, months = principal, 0.0, 0
    while balance > 0 and months < years * 12 + 12:
        months += 1
        month_interest = balance * r
        interest += month_interest
        balance -= payment - month_interest
        if months % 12 == 0:
            extra = prepay_yearly
            if months // 12 == prepay_once_year:
                extra += prepay_once
            balance -= extra
    return months, interest


def analyze(principal: float = 5000000, rate_pct: float = 8.5, years: int = 20,
            prepay_yearly: float = 100000, invest_return_pct: float = 11) -> Report:
    """Compare no prepayment vs yearly part-prepayment."""
    validate_positive(principal=principal)
    rate = rate_pct / 100
    base_months, base_interest = simulate(principal, rate, years)
    new_months, new_interest = simulate(principal, rate, years, prepay_yearly)
    saved = base_interest - new_interest
    # What the same yearly amount could grow to if invested instead.
    r = invest_return_pct / 100
    invest_fv = sum(prepay_yearly * (1 + r) ** (years - y)
                    for y in range(1, years + 1))
    rows = [("Loan amount", inr(principal)), ("EMI", inr(emi(principal, rate, years))),
            ("Original tenure", f"{base_months // 12}y {base_months % 12}m"),
            ("Original total interest", inr(base_interest)),
            (f"With {inr(prepay_yearly)}/year prepay",
             f"closes in {new_months // 12}y {new_months % 12}m"),
            ("Interest after prepayment", inr(new_interest)),
            ("Interest saved", inr(saved)),
            ("Same money invested instead", f"~{inr(invest_fv)} at {invest_return_pct}%")]
    chart = [("Interest: no prepay", base_interest),
             ("Interest: with prepay", new_interest)]
    score = clamp(pct(saved, base_interest) * 2, 0, 100)
    recs = ["Prepaying early saves the most interest (balance is highest then).",
            "Keep 6 months of expenses as emergency fund before prepaying.",
            "Check your loan for prepayment charges (floating-rate home loans usually have none)."]
    if invest_return_pct > rate_pct + 2:
        recs.append("Expected investment return is well above loan rate - investing may win, with market risk.")
    return Report("Home loan prepayment analysis", rows, chart, score, recs)


def demo_reports() -> list[Report]:
    return [analyze(),
            analyze(principal=8000000, rate_pct=9.0, years=25, prepay_yearly=200000),
            analyze(principal=3000000, rate_pct=8.0, years=15, prepay_yearly=50000)]

def demo() -> None:
    """Run built-in example scenarios (no keyboard input needed)."""
    print("India Home Loan Prepayment Analyzer - demo scenarios\n")
    for report in demo_reports():
        print(report.render())
        print()


def main() -> None:
    parser = argparse.ArgumentParser(description="Shows how part-prepayments on a home loan cut tenure and interest, comparing prepaying vs investing the same money.")
    parser.add_argument("--demo", action="store_true",
                        help="run the built-in demo (this is also the default)")
    parser.parse_args()
    demo()


if __name__ == "__main__":
    main()
