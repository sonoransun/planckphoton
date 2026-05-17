"""Energy / length / mass / velocity unit conversions and forgiving string parsers.

All conversion helpers operate on plain floats. The parsers are the single
entry point for human-written quantity strings (used by the CLI, the rocket
module, and `Photon.from_string`).
"""

from __future__ import annotations

import math
import re

from planckphoton.constants import C, E_CHARGE, H, PLANCK_ENERGY_J, PLANCK_MASS

_EV_PREFIXES: dict[str, float] = {
    "": 1.0,
    "m": 1e-3,
    "k": 1e3,
    "M": 1e6,
    "G": 1e9,
    "T": 1e12,
    "P": 1e15,
    "E": 1e18,
    "Z": 1e21,
}

_LENGTH_UNITS: dict[str, float] = {
    "m": 1.0,
    "cm": 1e-2,
    "mm": 1e-3,
    "um": 1e-6,
    "µm": 1e-6,
    "nm": 1e-9,
    "pm": 1e-12,
    "fm": 1e-15,
    "am": 1e-18,
}


def ev_to_joule(x: float) -> float:
    return x * E_CHARGE


def joule_to_ev(x: float) -> float:
    return x / E_CHARGE


def gev_to_joule(x: float) -> float:
    return x * 1e9 * E_CHARGE


def joule_to_gev(x: float) -> float:
    return x / (1e9 * E_CHARGE)


def to_planck_energy(joules: float) -> float:
    """Return energy as a dimensionless multiple of the Planck energy."""
    return joules / PLANCK_ENERGY_J


def from_planck_energy(ratio: float) -> float:
    """Inverse of :func:`to_planck_energy` — return energy in Joules."""
    return ratio * PLANCK_ENERGY_J


_NUM_RE = r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?"
_TOKEN_RE = re.compile(rf"^\s*(?P<value>{_NUM_RE})\s*(?P<unit>.*?)\s*$")


def parse_energy(s: str) -> float:
    """Parse a human-written energy or wavelength string and return Joules.

    Accepted forms (case-sensitive on the prefix):
        "3.14 J"                       — Joules
        "1 eV", "500 keV", "1e20 eV"   — electron-volts with SI prefix
        "1.22e19 GeV"                  — giga-electron-volts (etc.)
        "1 E_P", "0.01 Ep"             — multiples of the Planck energy
        "500 nm", "1.616e-35 m"        — wavelengths (converted via E = hc/λ)
        "1.5 THz"                      — frequencies (converted via E = hν)
    """
    if not isinstance(s, str):
        raise TypeError(f"parse_energy expected a str, got {type(s).__name__}")
    match = _TOKEN_RE.match(s)
    if not match:
        raise ValueError(f"could not parse energy string: {s!r}")
    value = float(match.group("value"))
    unit = match.group("unit")

    if unit in ("J", "joule", "joules"):
        return value
    if unit in ("E_P", "Ep", "EP", "E_planck"):
        return from_planck_energy(value)
    if unit.endswith("eV"):
        prefix = unit[:-2]
        if prefix not in _EV_PREFIXES:
            raise ValueError(f"unknown eV prefix in {s!r}")
        return ev_to_joule(value * _EV_PREFIXES[prefix])
    if unit in _LENGTH_UNITS:
        wavelength_m = value * _LENGTH_UNITS[unit]
        if wavelength_m <= 0:
            raise ValueError(f"wavelength must be positive, got {wavelength_m}")
        return H * C / wavelength_m
    if unit.endswith("Hz"):
        prefix = unit[:-2]
        if prefix not in _EV_PREFIXES:
            raise ValueError(f"unknown Hz prefix in {s!r}")
        return H * value * _EV_PREFIXES[prefix]

    raise ValueError(f"unknown unit {unit!r} in {s!r}")


# ---- mass --------------------------------------------------------------

_MASS_UNITS: dict[str, float] = {
    "kg": 1.0,
    "g": 1e-3,
    "mg": 1e-6,
    "ug": 1e-9,
    "µg": 1e-9,
    "ng": 1e-12,
}


def parse_mass(s: str) -> float:
    """Parse a human-written mass string and return kilograms.

    Accepted forms:
        "1 kg", "500 g", "1 mg", "1 ug", "1 ng"   — SI units
        "1 m_P", "0.5 mP"                          — multiples of the Planck mass
        "0.511 MeV/c2", "938 MeV/c^2", "1 GeV/c2"  — explicit mass-energy
        bare energy strings ("0.511 MeV", "1 GeV") — interpreted as E/c²
        named particles ("electron", "proton", ...) — via the rocket catalog

    The named-particle lookup is resolved through `planckphoton.rocket.PARTICLE_MASSES`;
    importing it lazily avoids a circular dependency.
    """
    if not isinstance(s, str):
        raise TypeError(f"parse_mass expected a str, got {type(s).__name__}")
    stripped = s.strip()
    if not stripped:
        raise ValueError("empty mass string")

    # Named particle? (lazy import to avoid circular dependency)
    if stripped.isalpha():
        from planckphoton.rocket import PARTICLE_MASSES  # noqa: PLC0415

        key = stripped.lower()
        if key not in PARTICLE_MASSES:
            raise ValueError(
                f"unknown particle {stripped!r}; choose from {sorted(PARTICLE_MASSES)}"
            )
        return PARTICLE_MASSES[key]

    match = _TOKEN_RE.match(stripped)
    if not match:
        raise ValueError(f"could not parse mass string: {s!r}")
    value = float(match.group("value"))
    unit = match.group("unit")

    if unit in _MASS_UNITS:
        return value * _MASS_UNITS[unit]
    if unit in ("m_P", "mP", "MP", "m_planck"):
        return value * PLANCK_MASS
    if unit.endswith("/c2") or unit.endswith("/c^2"):
        energy_unit = unit[: -len("/c2")] if unit.endswith("/c2") else unit[: -len("/c^2")]
        return parse_energy(f"{value} {energy_unit}") / C**2
    # Bare energy spec → mass equivalent via E/c²
    try:
        return parse_energy(s) / C**2
    except ValueError as e:
        raise ValueError(f"could not parse mass string: {s!r}") from e


# ---- velocity ----------------------------------------------------------

_VELOCITY_UNITS: dict[str, float] = {
    "m/s": 1.0,
    "km/s": 1e3,
    "cm/s": 1e-2,
    "mm/s": 1e-3,
}


def parse_velocity(s: str) -> float:
    """Parse a human-written velocity string and return metres per second.

    Accepted forms:
        "1 m/s", "300 km/s", "1 cm/s", "1 mm/s"
        "0.99 c", "0.5c"                          — fractions of c
    """
    if not isinstance(s, str):
        raise TypeError(f"parse_velocity expected a str, got {type(s).__name__}")
    match = _TOKEN_RE.match(s)
    if not match:
        raise ValueError(f"could not parse velocity string: {s!r}")
    value = float(match.group("value"))
    unit = match.group("unit")

    if unit in _VELOCITY_UNITS:
        return value * _VELOCITY_UNITS[unit]
    if unit == "c":
        return value * C
    raise ValueError(f"unknown velocity unit {unit!r} in {s!r}")


# ---- kinematic helpers -------------------------------------------------


def lorentz_factor(v_m_s: float) -> float:
    """γ = 1/√(1 − β²). Raises ValueError if |v| ≥ c."""
    beta = v_m_s / C
    if beta * beta >= 1.0:
        raise ValueError(f"velocity must satisfy |v| < c, got v/c = {beta}")
    return 1.0 / math.sqrt(1.0 - beta * beta)


def rapidity(v_m_s: float) -> float:
    """η = atanh(v/c). Raises ValueError if |v| ≥ c."""
    beta = v_m_s / C
    if beta * beta >= 1.0:
        raise ValueError(f"velocity must satisfy |v| < c, got v/c = {beta}")
    return math.atanh(beta)


def velocity_from_rapidity(eta: float) -> float:
    """Inverse of :func:`rapidity` — v = c·tanh(η)."""
    return C * math.tanh(eta)
