#!/usr/bin/env python3
"""Speckle filtering for Sentinel-1 dB patches (no scipy dependency)."""
import numpy as np


def _box(a, k):
    """NaN-aware box mean via summed-area table."""
    m = np.isfinite(a)
    v = np.where(m, a, 0.0)
    w = m.astype(np.float64)
    pad = k // 2
    h, wd = a.shape

    def cs(x):
        return np.pad(x.cumsum(0).cumsum(1), ((1, 0), (1, 0)))

    V, W = cs(v.astype(np.float64)), cs(w)
    i0 = np.clip(np.arange(h) - pad, 0, h)
    i1 = np.clip(np.arange(h) + pad + 1, 0, h)
    j0 = np.clip(np.arange(wd) - pad, 0, wd)
    j1 = np.clip(np.arange(wd) + pad + 1, 0, wd)
    S = V[np.ix_(i1, j1)] - V[np.ix_(i0, j1)] - V[np.ix_(i1, j0)] + V[np.ix_(i0, j0)]
    N = W[np.ix_(i1, j1)] - W[np.ix_(i0, j1)] - W[np.ix_(i1, j0)] + W[np.ix_(i0, j0)]
    mean = np.divide(S, N, out=np.full_like(S, np.nan), where=N > 0)
    sq = cs((v ** 2).astype(np.float64))
    S2 = sq[np.ix_(i1, j1)] - sq[np.ix_(i0, j1)] - sq[np.ix_(i1, j0)] + sq[np.ix_(i0, j0)]
    m2 = np.divide(S2, N, out=np.full_like(S2, np.nan), where=N > 0)
    var = np.maximum(m2 - mean ** 2, 0.0)
    return mean, var


def lee_db(db, size=7, cu=0.60, passes=2):
    """Lee speckle filter on a dB image, applied in linear power.

    cu is the coefficient of variation of the speckle (0.52 single-look
    intensity for 1 look; ~0.6 works well on GRDH DN^2 products).
    Two passes are used because one pass leaves visible residual speckle on
    homogeneous vegetation.
    """
    p = np.power(10.0, np.asarray(db, np.float32) / 10.0)
    for _ in range(passes):
        mean, var = _box(p, size)
        ratio = (cu ** 2) * (mean ** 2)
        k = np.clip(1.0 - np.divide(ratio, np.maximum(var, 1e-12)), 0.0, 1.0)
        p = np.where(np.isfinite(p), mean + k * (p - mean), np.nan)
    return (10.0 * np.log10(np.clip(p, 1e-12, None))).astype(np.float32)