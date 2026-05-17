"""The Photon dataclass — canonicalized on energy in Joules."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import cached_property

from planckphoton import units
from planckphoton.constants import C, E_CHARGE, H, HBAR, PLANCK_ENERGY_J
from planckphoton.regimes import Regime, classify, is_quantum_gravity_relevant, is_trans_planckian


@dataclass(frozen=True)
class Photon:
    """A single photon characterized by its energy.

    The canonical state is ``energy_J`` (Joules). All other quantities are
    derived from it via standard SR/QM relations; for quantum-gravity-corrected
    quantities pass the photon through :class:`planckphoton.Engine`.
    """

    energy_J: float

    def __post_init__(self) -> None:
        if not math.isfinite(self.energy_J):
            raise ValueError(f"energy_J must be finite, got {self.energy_J}")
        if self.energy_J <= 0:
            raise ValueError(f"energy_J must be positive, got {self.energy_J}")

    # ---- constructors ------------------------------------------------------

    @classmethod
    def from_energy(cls, value: float, unit: str = "eV") -> "Photon":
        return cls(energy_J=units.parse_energy(f"{value} {unit}"))

    @classmethod
    def from_frequency(cls, frequency_Hz: float) -> "Photon":
        if frequency_Hz <= 0:
            raise ValueError(f"frequency must be positive, got {frequency_Hz}")
        return cls(energy_J=H * frequency_Hz)

    @classmethod
    def from_wavelength(cls, wavelength_m: float) -> "Photon":
        if wavelength_m <= 0:
            raise ValueError(f"wavelength must be positive, got {wavelength_m}")
        return cls(energy_J=H * C / wavelength_m)

    @classmethod
    def from_string(cls, spec: str) -> "Photon":
        return cls(energy_J=units.parse_energy(spec))

    # ---- standard derived quantities --------------------------------------

    @cached_property
    def frequency_Hz(self) -> float:
        return self.energy_J / H

    @cached_property
    def angular_frequency(self) -> float:
        return self.energy_J / HBAR

    @cached_property
    def wavelength_m(self) -> float:
        return H * C / self.energy_J

    @cached_property
    def wavenumber(self) -> float:
        return 2.0 * math.pi / self.wavelength_m

    @cached_property
    def momentum_kg_m_s(self) -> float:
        return self.energy_J / C

    @cached_property
    def relativistic_mass_kg(self) -> float:
        """Mass-equivalent E/c². Photons have zero rest mass; this is the
        inertial mass associated with the photon's energy."""
        return self.energy_J / C**2

    @cached_property
    def energy_eV(self) -> float:
        return self.energy_J / E_CHARGE

    @cached_property
    def energy_GeV(self) -> float:
        return self.energy_eV * 1e-9

    @cached_property
    def energy_in_planck_units(self) -> float:
        return self.energy_J / PLANCK_ENERGY_J

    @cached_property
    def regime(self) -> Regime:
        return classify(self.energy_J)

    @cached_property
    def is_trans_planckian(self) -> bool:
        return is_trans_planckian(self.energy_J)

    @cached_property
    def is_quantum_gravity_relevant(self) -> bool:
        return is_quantum_gravity_relevant(self.energy_J)

    # ---- presentation ------------------------------------------------------

    def _energy_human(self) -> str:
        eV = self.energy_eV
        for scale, suffix in (
            (1e21, "ZeV"),
            (1e18, "EeV"),
            (1e15, "PeV"),
            (1e12, "TeV"),
            (1e9, "GeV"),
            (1e6, "MeV"),
            (1e3, "keV"),
            (1, "eV"),
            (1e-3, "meV"),
        ):
            if eV >= scale:
                return f"{eV / scale:.6g} {suffix}"
        return f"{eV:.6g} eV"

    def __repr__(self) -> str:
        return f"Photon({self._energy_human()}, regime={self.regime})"
