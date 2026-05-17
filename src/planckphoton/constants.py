"""Physical constants in SI units, sourced from CODATA via scipy.constants.

Planck units are derived once at import time. Keep these as module-level floats
so downstream math stays cheap and pure.
"""

from __future__ import annotations

import math

from scipy import constants as _sc

C: float = _sc.c
H: float = _sc.h
HBAR: float = _sc.hbar
G: float = _sc.G
E_CHARGE: float = _sc.e
K_B: float = _sc.k

PLANCK_LENGTH: float = math.sqrt(HBAR * G / C**3)
PLANCK_TIME: float = PLANCK_LENGTH / C
PLANCK_MASS: float = math.sqrt(HBAR * C / G)
PLANCK_ENERGY_J: float = PLANCK_MASS * C**2
PLANCK_ENERGY_EV: float = PLANCK_ENERGY_J / E_CHARGE
PLANCK_TEMPERATURE: float = PLANCK_ENERGY_J / K_B

GZK_CUTOFF_EV: float = 5.0e19
GZK_CUTOFF_J: float = GZK_CUTOFF_EV * E_CHARGE
