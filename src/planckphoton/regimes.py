"""Energy-regime classification for photons."""

from __future__ import annotations

from enum import Enum

from planckphoton.constants import E_CHARGE, PLANCK_ENERGY_J


class Regime(str, Enum):
    RADIO = "radio"
    MICROWAVE = "microwave"
    OPTICAL = "optical"
    XRAY = "xray"
    GAMMA = "gamma"
    VHE = "vhe"
    UHE = "uhe"
    TRANS_GZK = "trans-gzk"
    PLANCK_SCALE = "planck-scale"
    TRANS_PLANCKIAN = "trans-planckian"

    def __str__(self) -> str:
        return self.value


def _ev(x: float) -> float:
    return x * E_CHARGE


# (strict_upper_bound_in_joules, regime). First match wins.
_BOUNDARIES: list[tuple[float, Regime]] = [
    (_ev(1e-3), Regime.RADIO),
    (_ev(1.0), Regime.MICROWAVE),
    (_ev(1e2), Regime.OPTICAL),
    (_ev(1e5), Regime.XRAY),
    (_ev(1e8), Regime.GAMMA),
    (_ev(1e11), Regime.VHE),
    (_ev(1e19), Regime.UHE),
    (0.01 * PLANCK_ENERGY_J, Regime.TRANS_GZK),
    (PLANCK_ENERGY_J, Regime.PLANCK_SCALE),
]


def classify(energy_J: float) -> Regime:
    """Return the regime label for a photon at ``energy_J`` Joules."""
    if energy_J < 0:
        raise ValueError(f"energy must be non-negative, got {energy_J}")
    for upper, regime in _BOUNDARIES:
        if energy_J < upper:
            return regime
    return Regime.TRANS_PLANCKIAN


def is_trans_planckian(energy_J: float) -> bool:
    return energy_J >= PLANCK_ENERGY_J


def is_quantum_gravity_relevant(energy_J: float) -> bool:
    """True once QG corrections at the part-per-million level matter."""
    return energy_J >= 1e-6 * PLANCK_ENERGY_J
