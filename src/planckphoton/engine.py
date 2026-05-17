"""Measurement engine: single-photon, sweeps, and side-by-side comparisons."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterator

import numpy as np

from planckphoton import dispersion as _dispersion
from planckphoton.constants import C, E_CHARGE, H, PLANCK_ENERGY_J
from planckphoton.photon import Photon
from planckphoton.regimes import Regime, classify


@dataclass(frozen=True)
class Measurement:
    """Full characterization of a photon under a chosen dispersion model."""

    energy_J: float
    energy_eV: float
    frequency_Hz: float
    wavelength_m: float
    momentum_kg_m_s: float
    group_velocity_m_s: float
    relativistic_mass_kg: float
    planck_ratio: float
    regime: Regime
    dispersion_model: str

    def to_dict(self) -> dict:
        return {
            "energy_J": self.energy_J,
            "energy_eV": self.energy_eV,
            "frequency_Hz": self.frequency_Hz,
            "wavelength_m": self.wavelength_m,
            "momentum_kg_m_s": self.momentum_kg_m_s,
            "group_velocity_m_s": self.group_velocity_m_s,
            "relativistic_mass_kg": self.relativistic_mass_kg,
            "planck_ratio": self.planck_ratio,
            "regime": str(self.regime),
            "dispersion_model": self.dispersion_model,
        }


@dataclass(frozen=True)
class SweepResult:
    """Vectorized sweep result. Arrays share length and order by ``energy_J``."""

    energy_J: np.ndarray
    energy_eV: np.ndarray
    wavelength_m: np.ndarray
    momentum_kg_m_s: np.ndarray
    group_velocity_m_s: np.ndarray
    planck_ratio: np.ndarray
    dispersion_model: str
    regimes: tuple[Regime, ...] = field(default_factory=tuple)

    def __len__(self) -> int:
        return int(self.energy_J.size)

    def __iter__(self) -> Iterator[Measurement]:
        for i in range(len(self)):
            yield Measurement(
                energy_J=float(self.energy_J[i]),
                energy_eV=float(self.energy_eV[i]),
                frequency_Hz=float(self.energy_J[i] / H),
                wavelength_m=float(self.wavelength_m[i]),
                momentum_kg_m_s=float(self.momentum_kg_m_s[i]),
                group_velocity_m_s=float(self.group_velocity_m_s[i]),
                relativistic_mass_kg=float(self.energy_J[i] / C**2),
                planck_ratio=float(self.planck_ratio[i]),
                regime=self.regimes[i] if self.regimes else classify(float(self.energy_J[i])),
                dispersion_model=self.dispersion_model,
            )


class Engine:
    """Apply a chosen dispersion model to one photon, a sweep, or a comparison."""

    def __init__(self, dispersion: str = "standard", xi: int = 1) -> None:
        self._dispersion_name = dispersion
        self._dispersion_fn = _dispersion.get(dispersion)
        if xi not in (-1, 1):
            raise ValueError(f"xi must be +1 or -1, got {xi}")
        self._xi = xi

    @property
    def dispersion(self) -> str:
        return self._dispersion_name

    @property
    def xi(self) -> int:
        return self._xi

    # ---- single-photon measurement ----------------------------------------

    def measure(self, photon: Photon) -> Measurement:
        r = self._dispersion_fn(photon.energy_J, xi=self._xi)
        return Measurement(
            energy_J=photon.energy_J,
            energy_eV=photon.energy_eV,
            frequency_Hz=photon.frequency_Hz,
            wavelength_m=r.wavelength,
            momentum_kg_m_s=r.momentum,
            group_velocity_m_s=r.group_velocity,
            relativistic_mass_kg=photon.relativistic_mass_kg,
            planck_ratio=photon.energy_in_planck_units,
            regime=photon.regime,
            dispersion_model=r.model,
        )

    # ---- sweep -------------------------------------------------------------

    def sweep(self, e_min: float, e_max: float, n: int = 200, log: bool = True) -> SweepResult:
        if e_min <= 0 or e_max <= 0:
            raise ValueError("sweep endpoints must be positive (Joules)")
        if e_max <= e_min:
            raise ValueError("e_max must exceed e_min")
        if n < 2:
            raise ValueError("sweep needs at least 2 points")

        if log:
            energies = np.logspace(np.log10(e_min), np.log10(e_max), n)
        else:
            energies = np.linspace(e_min, e_max, n)

        wavelength = np.empty(n)
        momentum = np.empty(n)
        v_group = np.empty(n)
        regimes: list[Regime] = []
        for i, e in enumerate(energies):
            r = self._dispersion_fn(float(e), xi=self._xi)
            wavelength[i] = r.wavelength
            momentum[i] = r.momentum
            v_group[i] = r.group_velocity
            regimes.append(classify(float(e)))

        return SweepResult(
            energy_J=energies,
            energy_eV=energies / E_CHARGE,
            wavelength_m=wavelength,
            momentum_kg_m_s=momentum,
            group_velocity_m_s=v_group,
            planck_ratio=energies / PLANCK_ENERGY_J,
            dispersion_model=self._dispersion_name,
            regimes=tuple(regimes),
        )

    # ---- standard vs QG comparison ----------------------------------------

    def compare(self, photon: Photon) -> dict:
        """Return standard, current-model, and relative deviations."""
        std = _dispersion.standard(photon.energy_J)
        qg = self._dispersion_fn(photon.energy_J, xi=self._xi)
        return {
            "energy_J": photon.energy_J,
            "energy_eV": photon.energy_eV,
            "regime": str(photon.regime),
            "planck_ratio": photon.energy_in_planck_units,
            "standard": {
                "momentum": std.momentum,
                "wavelength": std.wavelength,
                "group_velocity": std.group_velocity,
            },
            self._dispersion_name: {
                "momentum": qg.momentum,
                "wavelength": qg.wavelength,
                "group_velocity": qg.group_velocity,
            },
            "deviations": {
                "delta_p_over_p": (qg.momentum - std.momentum) / std.momentum if std.momentum else 0.0,
                "delta_lambda_over_lambda": (qg.wavelength - std.wavelength) / std.wavelength
                if std.wavelength
                else 0.0,
                "delta_vg_over_c": (qg.group_velocity - std.group_velocity) / C,
            },
        }
