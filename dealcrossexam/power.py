"""Reproducible N=18 paired statistical power script (pure Python stdlib).

Recalculates minimum detectable effects (MDE) at 80% power, two-sided alpha=0.05,
for N=18 paired deals across:
1. Single-seed binary pass/fail (exact two-sided McNemar test).
2. 3-seed deal-mean binary pass/fail (deal-clustered paired sign-flip permutation).
3. Continuous paired metrics such as recall and valuation error (deal-clustered
   paired sign-flip permutation across cross-deal difference SDs).
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass


@dataclass(frozen=True)
class BinaryRow:
    regime: str
    delta_pp: float
    power_pct: float


@dataclass(frozen=True)
class ContinuousRow:
    sd_diff_pp: float
    mde_80_pp: float
    achieved_power_pct: float


def exact_mcnemar_power(n: int, p10: float, p01: float, alpha: float = 0.05) -> float:
    """Exact power of the two-sided exact McNemar / sign test over n paired deals."""
    p_tie = 1.0 - p10 - p01
    if p_tie < -1e-12:
        raise ValueError("p10 + p01 cannot exceed 1.0")
    p_tie = max(0.0, p_tie)

    fact_n = math.factorial(n)
    power = 0.0
    for k10 in range(n + 1):
        for k01 in range(n - k10 + 1):
            d = k10 + k01
            if d == 0:
                continue
            minor = min(k10, k01)
            p_val = min(
                1.0,
                2.0 * sum(math.comb(d, i) for i in range(minor + 1)) * (0.5**d),
            )
            if p_val <= alpha:
                k_tie = n - d
                multinom = fact_n / (
                    math.factorial(k10) * math.factorial(k01) * math.factorial(k_tie)
                )
                prob = multinom * (p10**k10) * (p01**k01) * (p_tie**k_tie)
                power += prob
    return power


def _paired_sign_flip_reject(
    diffs: list[float],
    sign_bank: list[tuple[int, ...]],
    alpha: float,
) -> bool:
    obs = abs(sum(diffs))
    if obs == 0.0:
        return False
    n_perm = len(sign_bank)
    max_ge = int(alpha * (n_perm + 1)) - 1
    ge = 0
    for signs in sign_bank:
        s = 0.0
        for d, sg in zip(diffs, signs):
            s += d if sg else -d
        if abs(s) >= obs - 1e-12:
            ge += 1
            if ge > max_ge:
                return False
    return True


def _make_sign_bank(n_deals: int, n_perm: int, rng: random.Random) -> list[tuple[int, ...]]:
    return [tuple(rng.getrandbits(1) for _ in range(n_deals)) for _ in range(n_perm)]


def _binomial_draw(k: int, p: float, rng: random.Random) -> int:
    hits = 0
    for _ in range(k):
        if rng.random() < p:
            hits += 1
    return hits


def simulate_k_seed_binary_power(
    *,
    n_deals: int = 18,
    k_seeds: int = 3,
    delta: float,
    tau: float,
    base_mean: float = 0.70,
    base_sd: float = 0.15,
    n_trials: int = 600,
    n_perm: int = 199,
    alpha: float = 0.05,
    seed: int = 2026,
) -> float:
    """Deal-clustered paired permutation power for binary outcomes averaged over k seeds."""
    rng = random.Random(seed)
    sign_bank = _make_sign_bank(n_deals, n_perm, rng)
    rejects = 0
    for _ in range(n_trials):
        diffs: list[float] = []
        for _d in range(n_deals):
            pb = min(0.95, max(0.05, rng.gauss(base_mean, base_sd)))
            d_i = rng.gauss(delta, tau)
            pc = min(0.98, max(0.02, pb - d_i))
            yb = _binomial_draw(k_seeds, pb, rng) / k_seeds
            yc = _binomial_draw(k_seeds, pc, rng) / k_seeds
            diffs.append(yb - yc)
        if _paired_sign_flip_reject(diffs, sign_bank, alpha):
            rejects += 1
    return rejects / n_trials


def simulate_continuous_power(
    *,
    n_deals: int = 18,
    delta: float,
    sd_diff: float,
    n_trials: int = 800,
    n_perm: int = 199,
    alpha: float = 0.05,
    seed: int = 2026,
) -> float:
    """Deal-clustered paired sign-flip permutation power for continuous paired differences."""
    rng = random.Random(seed)
    sign_bank = _make_sign_bank(n_deals, n_perm, rng)
    rejects = 0
    for _ in range(n_trials):
        diffs = [rng.gauss(delta, sd_diff) for _ in range(n_deals)]
        if _paired_sign_flip_reject(diffs, sign_bank, alpha):
            rejects += 1
    return rejects / n_trials


def compute_power_summary(
    n_deals: int = 18,
    n_trials: int = 600,
    n_perm: int = 199,
    seed: int = 2026,
) -> dict[str, object]:
    mcnemar_rows: list[BinaryRow] = []
    mcnemar_mde: dict[str, float] = {}
    for p01 in (0.00, 0.05):
        label = f"k=1 exact McNemar (p01={p01:.2f})"
        found_mde = None
        for d_int in range(20, 56):
            delta = d_int / 100.0
            if delta + p01 > 1.0:
                continue
            pw = exact_mcnemar_power(n_deals, delta + p01, p01)
            if d_int in (25, 30, 35, 40, 45, 50):
                mcnemar_rows.append(BinaryRow(label, float(d_int), round(pw * 100.0, 1)))
            if found_mde is None and pw >= 0.80:
                found_mde = float(d_int)
        mcnemar_mde[label] = found_mde if found_mde is not None else float("nan")

    k3_rows: list[BinaryRow] = []
    k3_mde: dict[str, float] = {}
    for tau in (0.10, 0.20, 0.30):
        label = f"k=3 deal-mean perm (tau={tau:.2f})"
        found_mde = None
        for d_int in range(25, 42):
            pw = simulate_k_seed_binary_power(
                n_deals=n_deals,
                k_seeds=3,
                delta=d_int / 100.0,
                tau=tau,
                n_trials=n_trials,
                n_perm=n_perm,
                seed=seed + int(tau * 100) + d_int,
            )
            if d_int in (25, 30, 35, 40):
                k3_rows.append(BinaryRow(label, float(d_int), round(pw * 100.0, 1)))
            if found_mde is None and pw >= 0.80:
                found_mde = float(d_int)
                break
        k3_mde[label] = found_mde if found_mde is not None else float("nan")

    cont_rows: list[ContinuousRow] = []
    for sd_int in (15, 20, 25, 30):
        for d_int in range(10, 28):
            pw = simulate_continuous_power(
                n_deals=n_deals,
                delta=d_int / 100.0,
                sd_diff=sd_int / 100.0,
                n_trials=n_trials,
                n_perm=n_perm,
                seed=seed + sd_int * 100 + d_int,
            )
            if pw >= 0.80:
                cont_rows.append(ContinuousRow(float(sd_int), float(d_int), round(pw * 100.0, 1)))
                break

    return {
        "n_deals": n_deals,
        "alpha": 0.05,
        "target_power": 0.80,
        "mcnemar_rows": mcnemar_rows,
        "mcnemar_mde_80_pp": mcnemar_mde,
        "k3_binary_rows": k3_rows,
        "k3_binary_mde_80_pp": k3_mde,
        "continuous_rows": cont_rows,
    }


def main() -> None:
    summary = compute_power_summary()
    print(f"Paired Power Analysis (N={summary['n_deals']} deals, two-sided alpha=0.05, target=80%)")
    print("\n1) Single-seed binary pass/fail (exact McNemar):")
    for k, v in summary["mcnemar_mde_80_pp"].items():  # type: ignore[union-attr]
        print(f"   {k}: 80% MDE = {v:.0f} pp")
    for r in summary["mcnemar_rows"]:  # type: ignore[union-attr]
        if r.delta_pp in (25.0, 30.0, 40.0, 50.0):
            print(f"   - {r.regime} @ {r.delta_pp:.0f} pp -> {r.power_pct:.1f}% power")

    print("\n2) 3-seed deal-mean binary pass/fail (deal-clustered paired permutation):")
    for k, v in summary["k3_binary_mde_80_pp"].items():  # type: ignore[union-attr]
        print(f"   {k}: 80% MDE = {v:.0f} pp")

    print("\n3) Continuous paired metrics (recall / valuation error, paired permutation):")
    for r in summary["continuous_rows"]:  # type: ignore[union-attr]
        print(
            f"   sd_diff = {r.sd_diff_pp:.0f} pp -> 80% MDE = {r.mde_80_pp:.0f} pp "
            f"(achieved {r.achieved_power_pct:.1f}%)"
        )


if __name__ == "__main__":
    main()
