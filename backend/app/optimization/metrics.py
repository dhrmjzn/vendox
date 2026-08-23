"""Shared plan metrics."""

from __future__ import annotations


def gini(values: list[float]) -> float:
    """Inequality of a burden across people. 0.0 means everyone carries the same.

    Used on displacement distances so a plan that is cheap in total but brutal
    for a handful of vendors cannot present itself as simply "efficient".
    """
    n = len(values)
    if n == 0:
        return 0.0
    mean = sum(values) / n
    if mean == 0:
        return 0.0
    spread = sum(abs(a - b) for a in values for b in values)
    return round(spread / (2 * n * n * mean), 4)
