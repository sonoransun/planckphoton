"""Planck-scale single-photon characterization engine."""

from planckphoton.constants import (
    C,
    E_CHARGE,
    G,
    H,
    HBAR,
    K_B,
    PLANCK_ENERGY_EV,
    PLANCK_ENERGY_J,
    PLANCK_LENGTH,
    PLANCK_MASS,
    PLANCK_TEMPERATURE,
    PLANCK_TIME,
)
from planckphoton.engine import Engine, Measurement, SweepResult
from planckphoton.photon import Photon
from planckphoton.regimes import Regime, classify, is_quantum_gravity_relevant, is_trans_planckian

__all__ = [
    "C",
    "E_CHARGE",
    "Engine",
    "G",
    "H",
    "HBAR",
    "K_B",
    "Measurement",
    "PLANCK_ENERGY_EV",
    "PLANCK_ENERGY_J",
    "PLANCK_LENGTH",
    "PLANCK_MASS",
    "PLANCK_TEMPERATURE",
    "PLANCK_TIME",
    "Photon",
    "Regime",
    "SweepResult",
    "classify",
    "is_quantum_gravity_relevant",
    "is_trans_planckian",
]

__version__ = "0.1.0"
