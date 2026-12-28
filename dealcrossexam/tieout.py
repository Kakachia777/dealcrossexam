"""SEC EDGAR rescaling and deterministic three-statement GAAP tie-out checks."""

from __future__ import annotations

import gzip
import json
import os
import urllib.request
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

DEFAULT_SEC_CACHE = Path(__file__).resolve().parent.parent / "data" / "sec_fastenal_fy2025.json"


class TieOutError(AssertionError):
    """Raised loudly when any three-statement accounting identity fails."""


@dataclass(frozen=True)
class TieOutReport:
    entity_label: str
    scale_factor: str
    checks_passed: int
    ratios_max_drift: float
    checks: tuple[str, ...]


def download_sec_company_facts(cik: str, output_path: Path) -> Path:
    """Download SEC EDGAR Company Facts JSON using SEC_USER_AGENT from the environment."""
    user_agent = os.environ.get("SEC_USER_AGENT", "").strip()
    if not user_agent:
        raise RuntimeError(
            "Set the SEC_USER_AGENT environment variable before requesting data from SEC EDGAR."
        )
    padded = cik.zfill(10)
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{padded}.json"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": user_agent, "Accept-Encoding": "gzip"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
        if resp.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(raw)
    return output_path


def load_cached_statements(path: Path = DEFAULT_SEC_CACHE) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def rescale_statements(
    raw_data: dict[str, Any],
    *,
    scale_factor: Decimal = Decimal("0.0137"),
    year_shift: int = 1,
    masked_label: str = "De-Identified Industrial Distributor A",
) -> dict[str, Any]:
    """Rescale all monetary lines multiplicatively with exact Decimal arithmetic,
    shift reporting dates, and strip public identifiers."""
    scaled: dict[str, Any] = {
        "entity_label": masked_label,
        "scale_factor": str(scale_factor),
        "year_shift": year_shift,
        "currency": raw_data["currency"],
        "periods": {},
    }
    for period_key, period in raw_data["periods"].items():
        y_str, m_str, d_str = period["period_end"].split("-")
        shifted_end = f"{int(y_str) + year_shift}-{m_str}-{d_str}"
        scaled_values: dict[str, Decimal] = {}
        for field, val in period["values"].items():
            exact = Decimal(str(val)) * scale_factor
            # Keep integer dollars exact when divisible; otherwise keep exact Decimal cents.
            scaled_values[field] = exact.quantize(Decimal("0.01"))
        scaled["periods"][period_key] = {
            "period_end": shifted_end,
            "values": scaled_values,
        }
    return scaled


def _to_decimal_map(values: dict[str, Any]) -> dict[str, Decimal]:
    return {k: (v if isinstance(v, Decimal) else Decimal(str(v))) for k, v in values.items()}


def _assert_equal(label: str, lhs: Decimal, rhs: Decimal, checks: list[str]) -> None:
    diff = lhs - rhs
    if diff != Decimal("0"):
        raise TieOutError(
            f"TIE-OUT FAILED [{label}]: lhs={lhs} vs rhs={rhs} (delta={diff})"
        )
    checks.append(f"{label}: {lhs} == {rhs}")


def verify_three_statements(data: dict[str, Any]) -> tuple[str, ...]:
    """Verify all Income Statement, Balance Sheet, and Cash Flow tie-out identities."""
    checks: list[str] = []
    periods = data["periods"]

    for pkey in ("FY2024", "FY2025"):
        v = _to_decimal_map(periods[pkey]["values"])
        _assert_equal(f"{pkey} Gross Profit = Revenue - COGS", v["gross_profit"], v["revenue"] - v["cogs"], checks)
        _assert_equal(f"{pkey} Operating Income = Gross Profit - SG&A", v["operating_income"], v["gross_profit"] - v["sga"], checks)
        _assert_equal(
            f"{pkey} Pre-Tax = Operating + Int/Other Inc - Int Exp",
            v["pretax_income"],
            v["operating_income"] + v["interest_and_other_income"] - v["interest_expense"],
            checks,
        )
        _assert_equal(f"{pkey} Net Income = Pre-Tax - Tax", v["net_income"], v["pretax_income"] - v["income_tax"], checks)

        ca_sum = (
            v["cash"]
            + v["accounts_receivable"]
            + v["inventory"]
            + v["prepaid_taxes"]
            + v["other_current_assets"]
        )
        _assert_equal(f"{pkey} Current Assets sum", v["current_assets"], ca_sum, checks)

        nca_sum = v["ppe_net"] + v["lease_rou_asset"] + v["other_noncurrent_assets"]
        _assert_equal(f"{pkey} Noncurrent Assets sum", v["noncurrent_assets"], nca_sum, checks)
        _assert_equal(f"{pkey} Total Assets = Current + Noncurrent", v["total_assets"], v["current_assets"] + v["noncurrent_assets"], checks)

        cl_sum = (
            v["debt_current"]
            + v["accounts_payable"]
            + v["accrued_liabilities"]
            + v["lease_liability_current"]
            + v["accrued_income_taxes"]
        )
        _assert_equal(f"{pkey} Current Liabilities sum", v["current_liabilities"], cl_sum, checks)

        ncl_sum = (
            v["debt_noncurrent"]
            + v["lease_liability_noncurrent"]
            + v["deferred_tax_liabilities"]
            + v["other_noncurrent_liabilities"]
        )
        total_l_and_e = v["current_liabilities"] + ncl_sum + v["stockholders_equity"]
        _assert_equal(f"{pkey} Liabilities + Equity = Reported L&E", total_l_and_e, v["liabilities_and_equity"], checks)
        _assert_equal(f"{pkey} Assets = Liabilities + Equity", v["total_assets"], v["liabilities_and_equity"], checks)

        cf_sum = v["ocf"] + v["icf"] + v["fcf"] + v["fx_cash_effect"]
        _assert_equal(f"{pkey} Net Change in Cash = OCF + ICF + FCF + FX", v["net_change_in_cash"], cf_sum, checks)

    v24 = _to_decimal_map(periods["FY2024"]["values"])
    v25 = _to_decimal_map(periods["FY2025"]["values"])
    _assert_equal(
        "Cash Flow -> Balance Sheet roll-forward (FY24 Cash + FY25 Net Change = FY25 Cash)",
        v24["cash"] + v25["net_change_in_cash"],
        v25["cash"],
        checks,
    )
    return tuple(checks)


def compute_ratios(period_values: dict[str, Any]) -> dict[str, float]:
    v = {k: float(val) for k, val in period_values.items()}
    total_debt = v["debt_current"] + v["debt_noncurrent"]
    return {
        "gross_margin": v["gross_profit"] / v["revenue"],
        "operating_margin": v["operating_income"] / v["revenue"],
        "net_margin": v["net_income"] / v["revenue"],
        "current_ratio": v["current_assets"] / v["current_liabilities"],
        "debt_to_equity": total_debt / v["stockholders_equity"],
        "ocf_to_net_income": v["ocf"] / v["net_income"],
    }


def run_tieout_pipeline(
    cache_path: Path = DEFAULT_SEC_CACHE,
    scale_factor: Decimal = Decimal("0.0137"),
) -> tuple[TieOutReport, dict[str, Any]]:
    raw = load_cached_statements(cache_path)
    verify_three_statements(raw)

    scaled = rescale_statements(raw, scale_factor=scale_factor)
    checks = verify_three_statements(scaled)

    raw_ratios = compute_ratios(raw["periods"]["FY2025"]["values"])
    scaled_ratios = compute_ratios(scaled["periods"]["FY2025"]["values"])
    max_drift = max(abs(raw_ratios[k] - scaled_ratios[k]) for k in raw_ratios)
    if max_drift > 1e-9:
        raise TieOutError(f"Ratio invariance violated: max drift={max_drift}")

    report = TieOutReport(
        entity_label=scaled["entity_label"],
        scale_factor=str(scale_factor),
        checks_passed=len(checks),
        ratios_max_drift=max_drift,
        checks=checks,
    )
    return report, scaled


def tamper_copy(data: dict[str, Any], period: str, field: str, delta: int | Decimal) -> dict[str, Any]:
    broken = deepcopy(data)
    cur = broken["periods"][period]["values"][field]
    broken["periods"][period]["values"][field] = (
        cur + Decimal(str(delta)) if isinstance(cur, Decimal) else cur + int(delta)
    )
    return broken


def main() -> None:
    report, scaled = run_tieout_pipeline()
    fy25 = scaled["periods"]["FY2025"]["values"]
    print(f"SEC EDGAR source cached: Fastenal FY2024/FY2025 10-K (scale={report.scale_factor})")
    print(
        f"Rescaled FY2025 Revenue=${fy25['revenue']:,.2f} | "
        f"Assets=${fy25['total_assets']:,.2f} | Ending Cash=${fy25['cash']:,.2f}"
    )
    print(
        f"Tie-out checks passed: {report.checks_passed}/{report.checks_passed} | "
        f"Max ratio drift: {report.ratios_max_drift:.2e}"
    )

    broken = tamper_copy(scaled, "FY2025", "inventory", 1)
    try:
        verify_three_statements(broken)
    except TieOutError as exc:
        print(f"Tamper test (+$1 Inventory) failed loudly as expected: {exc}")
    else:
        raise RuntimeError("Tamper test failed to trigger TieOutError")


if __name__ == "__main__":
    main()
