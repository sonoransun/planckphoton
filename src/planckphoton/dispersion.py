"""Dispersion relations: standard SR and quantum-gravity-corrected variants.

Each relation is a callable ``f(energy_J, xi=+1) -> DispersionResult``.
The returned dataclass holds momentum, wavelength, and group velocity.

The QG corrections follow the leading-order Amelino-Camelia parameterization:
    standard       E^2 = p^2 c^2
    LIV linear     E^2 = p^2 c^2 * (1 - xi * E / E_P)
    LIV quadratic  E^2 = p^2 c^2 * (1 - xi * (E / E_P)^2)

The minus sign is a convention: with xi=+1 photons are *subluminal* (v_g < c) and
with xi=-1 they are *superluminal*. These are leading-order phenomenological
models, not derived from a full quantum-gravity theory — they exist to flag
where standard predictions break down, not to replace them. At E ≳ E_P the
leading-order expansion itself becomes invalid; this module raises ValueError
if the correction factor goes non-positive.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

from planckphoton.constants import C, H, PLANCK_ENERGY_J


@dataclass(frozen=True)
class DispersionResult:
    momentum: float
    wavelength: float
    group_velocity: float
    model: str


def standard(energy_J: float, xi: int = 1) -> DispersionResult:
    p = energy_J / C
    wavelength = H * C / energy_J if energy_J > 0 else math.inf
    return DispersionResult(momentum=p, wavelength=wavelength, group_velocity=C, model="standard")


def liv_linear(energy_J: float, xi: int = 1) -> DispersionResult:
    """E^2 = p^2 c^2 (1 - xi E/E_P).

    Solve for p, then compute v_g = dE/dp implicitly:
        2E dE = 2 p c^2 (1 - xi E/E_P) dp - p^2 c^2 (xi/E_P) dE
      => dE/dp = p c^2 (1 - xi E/E_P) / (E + p^2 c^2 xi / (2 E_P))
    """
    if energy_J <= 0:
        return DispersionResult(0.0, math.inf, C, "liv-linear")
    factor = 1.0 - xi * energy_J / PLANCK_ENERGY_J
    if factor <= 0:
        raise ValueError(
            "LIV-linear correction drove dispersion non-physical "
            f"(factor={factor:.3g}); leading-order expansion is invalid at E >= E_P/xi"
        )
    p_sq = energy_J**2 / (C**2 * factor)
    p = math.sqrt(p_sq)
    wavelength = H / p
    denom = energy_J + p_sq * C**2 * xi / (2.0 * PLANCK_ENERGY_J)
    v_g = p * C**2 * factor / denom
    return DispersionResult(momentum=p, wavelength=wavelength, group_velocity=v_g, model="liv-linear")


def liv_quadratic(energy_J: float, xi: int = 1) -> DispersionResult:
    """E^2 = p^2 c^2 (1 - xi (E/E_P)^2)."""
    if energy_J <= 0:
        return DispersionResult(0.0, math.inf, C, "liv-quadratic")
    ratio = energy_J / PLANCK_ENERGY_J
    factor = 1.0 - xi * ratio**2
    if factor <= 0:
        raise ValueError(
            "LIV-quadratic correction drove dispersion non-physical "
            f"(factor={factor:.3g}); leading-order expansion is invalid"
        )
    p_sq = energy_J**2 / (C**2 * factor)
    p = math.sqrt(p_sq)
    wavelength = H / p
    # dE/dp from 2E dE = 2 p c^2 factor dp - p^2 c^2 (2 xi E / E_P^2) dE
    denom = energy_J + p_sq * C**2 * xi * energy_J / (PLANCK_ENERGY_J**2)
    v_g = p * C**2 * factor / denom
    return DispersionResult(momentum=p, wavelength=wavelength, group_velocity=v_g, model="liv-quadratic")


_REGISTRY: dict[str, Callable[..., DispersionResult]] = {
    "standard": standard,
    "liv-linear": liv_linear,
    "liv-quadratic": liv_quadratic,
}


def get(name: str) -> Callable[..., DispersionResult]:
    try:
        return _REGISTRY[name]
    except KeyError as e:
        raise ValueError(
            f"unknown dispersion model {name!r}; choose from {sorted(_REGISTRY)}"
        ) from e


def available() -> list[str]:
    return sorted(_REGISTRY)
