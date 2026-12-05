"""Balanced fixed-effects factorial ANOVA, adapted from the supplied script."""
import pandas as pd
import numpy as np
from itertools import combinations
from math import prod
from scipy.stats import f


def balanced_anova(df, factors, Y):
    """Return the ANOVA table and design summary for a complete balanced design."""
    # 2. Identify factors and response variable
    factors = list(factors)
    K = len(factors)
    if not df.columns.is_unique or len(set(factors)) != K or Y in factors:
        raise ValueError("Select distinct factor and response columns.")
    if not 1 <= K <= 8 or not 1 <= len(df) <= 50_000:
        raise ValueError("Select 1–8 factors and provide 1–50,000 observations.")
    df = df[factors + [Y]].copy()
    if df.isna().any().any():
        raise ValueError("Missing values detected in selected columns.")
    if any(df[A].map(lambda v: isinstance(v, str) and not v.strip()).any() for A in factors):
        raise ValueError("Blank factor levels detected.")
    if not pd.api.types.is_numeric_dtype(df[Y]) or pd.api.types.is_bool_dtype(df[Y]):
        raise ValueError("The response must be numeric, not text or Boolean.")
    y = df[Y].astype(float)
    if not np.isfinite(y).all():
        raise ValueError("The response must contain finite numerical values.")
    df[Y] = y
    N = len(y)

    # 3. Calculate grand mean and factor levels
    GM = y.mean()
    levels = {A: df[A].nunique() for A in factors}
    n_cells = prod(levels.values())

    # 4. Check experimental design (QC)
    counts = df.groupby(factors, observed=True)[Y].count()
    if any(v < 2 for v in levels.values()):
        raise ValueError("Each factor must have at least two levels.")
    if len(counts) != n_cells or counts.nunique() != 1:
        raise ValueError(f"Design is not balanced and fully factorial. Observed cells: {len(counts)}; expected: {n_cells}; observed replication range: {counts.min()}–{counts.max()}.")
    n = int(counts.iloc[0])
    if n < 2:
        raise ValueError("Insufficient replication within cells (at least two required).")

    # 5. Generate all main effects and interactions
    terms = [term for k in range(1, K + 1) for term in combinations(factors, k)]

    # 6. Initialize dictionaries
    marginal_means = {}
    SS, DF, MS, F, P = {}, {}, {}, {}, {}

    # 7. Calculate SS, DF and MS for every effect
    for term in terms:
        marginal_means[term] = df.groupby(list(term), observed=True)[Y].mean()
        n_marginal = N / len(marginal_means[term])
        SS_cells = n_marginal * ((marginal_means[term] - GM)**2).sum()
        lower_SS = sum(SS[subterm] for k in range(1, len(term))
                       for subterm in combinations(term, k))
        SS[term] = SS_cells - lower_SS
        # Clip only tiny negative values from floating-point cancellation.
        if not np.isfinite(SS[term]):
            raise ValueError("Non-finite sum of squares; check response scale.")
        if SS[term] < 0:
            if abs(SS[term]) <= 1e-12 * max(abs(SS_cells), abs(lower_SS)):
                SS[term] = 0.0
            else:
                raise ValueError(f"Numerically invalid SS for {term}.")
        DF[term] = prod(levels[A] - 1 for A in term)
        MS[term] = SS[term] / DF[term]

    # 8. Total sum of squares
    SS_total = ((y - GM)**2).sum()
    DF_total = N - 1

    # 9. Within-cell sum of squares (Error SS)
    cell_means = df.groupby(factors, observed=True)[Y].transform("mean")
    SS_within = ((y - cell_means)**2).sum()
    DF_within = N - n_cells
    MS_within = SS_within / DF_within
    if not np.isfinite(MS_within) or MS_within <= 0 or not np.isfinite(SS_total):
        raise ValueError("Residual variance must be finite and positive; total SS must be finite.")

    # 10. Calculate F-statistics and p-values
    for term in terms:
        F[term] = MS[term] / MS_within
        if not np.isfinite(F[term]):
            raise ValueError("F-statistic exceeds numerical range; check response scale.")
        P[term] = f.sf(F[term], DF[term], DF_within)

    # 11. Construct ANOVA table
    anova = pd.DataFrame({
        "Source": [":".join(map(str, term)) for term in terms],
        "SS": [SS[term] for term in terms],
        "df": [DF[term] for term in terms],
        "MS": [MS[term] for term in terms],
        "F": [F[term] for term in terms],
        "p": [P[term] for term in terms]
    })

    # 12. Add residual and total rows; preserve numerical types
    anova.loc[len(anova)] = ["Error", SS_within, DF_within, MS_within, np.nan, np.nan]
    anova.loc[len(anova)] = ["Total", SS_total, DF_total, np.nan, np.nan, np.nan]
    anova["df"] = anova["df"].astype(int)

    # 14. Verify SS and DF decomposition before returning results
    if not np.isclose(SS_total, sum(SS.values()) + SS_within, rtol=1e-9, atol=0):
        raise ValueError("SS decomposition failed.")
    if DF_total != sum(DF.values()) + DF_within:
        raise ValueError("DF decomposition failed.")
    summary = {"N": N, "K": K, "levels": levels, "n_cells": n_cells, "n": n, "GM": GM}
    return anova, summary
