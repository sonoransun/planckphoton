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
from planckphoton.rocket import PARTICLE_MASSES, PhotonRocket, RocketState
from planckphoton.units import lorentz_factor, parse_mass, parse_velocity, rapidity

__all__ = [
    "C",
    "E_CHARGE",
    "Engine",
    "G",
    "H",
    "HBAR",
    "K_B",
    "Measurement",
    "PARTICLE_MASSES",
    "PLANCK_ENERGY_EV",
    "PLANCK_ENERGY_J",
    "PLANCK_LENGTH",
    "PLANCK_MASS",
    "PLANCK_TEMPERATURE",
    "PLANCK_TIME",
    "Photon",
    "PhotonRocket",
    "Regime",
    "RocketState",
    "SweepResult",
    "classify",
    "is_quantum_gravity_relevant",
    "is_trans_planckian",
    "lorentz_factor",
    "parse_mass",
    "parse_velocity",
    "rapidity",
]

__version__ = "0.1.0"
