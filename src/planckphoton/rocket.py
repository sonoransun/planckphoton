"""Photon-rocket simulator (Haug 2018, arXiv:1807.10280).

Implements two pieces of physics:

1.  The standard relativistic photon-rocket equation. Exhaust velocity is c,
    so for an initial rest mass m₀ shed down to a final rest mass m_f the
    rocket frame attains

        β = (1 − r²) / (1 + r²),    γ = (1 + r²) / (2 r),    r = m_f / m₀.

    Equivalent rapidity form: η = ln(m₀ / m_f), v = c · tanh(η).

2.  Haug's maximum-velocity hypothesis, which the paper combines with the
    above to derive the *ultimate* limit of a photon rocket:

        v_max(m) = c · √(1 − (m / m_P)²)

    where m is the rest mass of the heaviest subatomic particle carried by
    the rocket. This module always enforces v_max as a ceiling: any burn that
    would exceed it is clamped, and a UserWarning is raised.
"""

from __future__ import annotations

import math
import warnings
from dataclasses import asdict, dataclass

from planckphoton import units as _units
from planckphoton.constants import C, PLANCK_MASS

G_STANDARD = 9.80665  # m/s² (used only by specific_impulse)

# Reduced Compton wavelengths and rest masses for the heaviest particle the
# rocket carries. Values are CODATA / PDG, kg. Names are lowercase.
PARTICLE_MASSES: dict[str, float] = {
    "electron": 9.1093837015e-31,
    "muon": 1.883531627e-28,
    "tau": 3.16754e-27,
    "proton": 1.67262192369e-27,
    "neutron": 1.67492749804e-27,
    "higgs": 2.2305e-25,   # ~125 GeV/c²
    "top": 3.0784e-25,     # ~173 GeV/c² — heaviest known fundamental fermion
    "planck": PLANCK_MASS, # special: v_max = 0, fuel required = 0
}


@dataclass(frozen=True)
class RocketState:
    """One instant in the burn history of a photon rocket."""

    initial_mass_kg: float
    current_mass_kg: float
    velocity_m_s: float
    beta: float
    lorentz_factor: float
    rapidity: float
    mass_ratio: float            # m_f / m_0
    fuel_burned_kg: float
    energy_radiated_J: float     # perfect efficiency: m_burned · c²
    haug_v_max_m_s: float
    capped_at_haug_limit: bool

    def to_dict(self) -> dict:
        return asdict(self)


def _beta_from_mass_ratio(r: float) -> float:
    """β from m_f/m_0 via the rapidity form η = −ln(r); v = c·tanh(η).

    Numerically stable for r down to ~1e-300; β never exceeds 1 in floating point.
    """
    if r <= 0 or r > 1:
        raise ValueError(f"mass ratio must satisfy 0 < r ≤ 1, got {r}")
    eta = -math.log(r)
    return math.tanh(eta)


def _mass_ratio_from_beta(beta: float) -> float:
    """m_f/m_0 from β via η = atanh(β); r = exp(−η). β=1 returns 0 (all fuel)."""
    if beta < 0:
        raise ValueError(f"β must be non-negative for a forward-burning rocket, got {beta}")
    if beta == 0.0:
        return 1.0
    if beta >= 1.0:
        return 0.0
    eta = math.atanh(beta)
    return math.exp(-eta)


class PhotonRocket:
    """Ideal photon rocket carrying a heaviest-particle of rest mass ``particle_mass_kg``.

    The Haug v_max for that particle is computed once at construction and
    enforced as a hard ceiling on every burn the rocket performs.
    """

    def __init__(self, initial_mass_kg: float, particle_mass_kg: float):
        if initial_mass_kg <= 0:
            raise ValueError(f"initial_mass_kg must be positive, got {initial_mass_kg}")
        if particle_mass_kg <= 0:
            raise ValueError(f"particle_mass_kg must be positive, got {particle_mass_kg}")
        if particle_mass_kg > PLANCK_MASS:
            raise ValueError(
                f"particle_mass_kg ({particle_mass_kg}) exceeds the Planck mass "
                f"({PLANCK_MASS}); Haug's v_max becomes imaginary"
            )
        self.initial_mass_kg = float(initial_mass_kg)
        self.particle_mass_kg = float(particle_mass_kg)
        ratio = particle_mass_kg / PLANCK_MASS
        self._haug_v_max = C * math.sqrt(max(0.0, 1.0 - ratio * ratio))

    # ---- constructors ----------------------------------------------------

    @classmethod
    def from_strings(cls, initial_mass: str, particle: str) -> "PhotonRocket":
        return cls(
            initial_mass_kg=_units.parse_mass(initial_mass),
            particle_mass_kg=_units.parse_mass(particle),
        )

    # ---- properties ------------------------------------------------------

    @property
    def haug_v_max(self) -> float:
        return self._haug_v_max

    # ---- pure rocket equations ------------------------------------------

    @staticmethod
    def velocity_from_mass_ratio(r: float) -> float:
        """β·c = c · (1 − r²) / (1 + r²)."""
        return C * _beta_from_mass_ratio(r)

    @staticmethod
    def mass_ratio_for_velocity(v_m_s: float) -> float:
        """r = √((1 − β) / (1 + β))."""
        return _mass_ratio_from_beta(v_m_s / C)

    def fuel_required_for_velocity(self, v_m_s: float, payload_kg: float) -> float:
        """Initial fuel mass needed so that the *payload* reaches v_m_s.

        Returns the *fuel-only* mass — i.e. m_0_total = payload + fuel.
        Enforces the Haug ceiling: requesting v > v_max raises ValueError
        (use :meth:`burn_to_velocity` for the clamping behaviour).
        """
        if v_m_s > self._haug_v_max + 1e-12 * C:
            raise ValueError(
                f"target velocity {v_m_s} m/s exceeds Haug v_max "
                f"({self._haug_v_max} m/s) for this particle"
            )
        r = self.mass_ratio_for_velocity(min(v_m_s, self._haug_v_max))
        return payload_kg * (1.0 / r - 1.0)

    # ---- burn simulation -------------------------------------------------

    def burn_to_velocity(self, target_v_m_s: float, *, warn: bool = True) -> RocketState:
        """Burn fuel to reach ``target_v_m_s``, clamped to the Haug ceiling."""
        if target_v_m_s < 0:
            raise ValueError(f"target velocity must be non-negative, got {target_v_m_s}")
        capped = False
        v = target_v_m_s
        if v > self._haug_v_max:
            capped = True
            if warn:
                warnings.warn(
                    f"target velocity {target_v_m_s:.6g} m/s exceeds Haug v_max "
                    f"({self._haug_v_max:.6g} m/s); clamping",
                    UserWarning,
                    stacklevel=2,
                )
            v = self._haug_v_max

        beta = v / C
        r = _mass_ratio_from_beta(beta)
        m_final = self.initial_mass_kg * r
        fuel = self.initial_mass_kg - m_final
        if beta >= 1.0:
            # Sub-Planckian particles have v_max that rounds to c in float.
            # Report β=1, γ=∞, η=∞, r=0: physically, "all fuel consumed".
            gamma = math.inf
            eta = math.inf
        else:
            gamma = _units.lorentz_factor(v)
            eta = _units.rapidity(v)

        return RocketState(
            initial_mass_kg=self.initial_mass_kg,
            current_mass_kg=m_final,
            velocity_m_s=v,
            beta=beta,
            lorentz_factor=gamma,
            rapidity=eta,
            mass_ratio=r,
            fuel_burned_kg=fuel,
            energy_radiated_J=fuel * C**2,
            haug_v_max_m_s=self._haug_v_max,
            capped_at_haug_limit=capped,
        )

    def burn_to_max(self) -> RocketState:
        """Burn straight to the Haug ceiling for this particle."""
        return self.burn_to_velocity(self._haug_v_max, warn=False)

    def trajectory(self, target_v_m_s: float, n_steps: int = 50) -> list[RocketState]:
        """Discretise the burn into ``n_steps`` equal increments of rapidity.

        Equal rapidity steps mean the fuel fraction burned per step is constant
        — the most natural progression for a relativistic rocket.
        """
        if n_steps < 1:
            raise ValueError(f"n_steps must be >= 1, got {n_steps}")
        v_target = min(target_v_m_s, self._haug_v_max)
        capped_overall = target_v_m_s > self._haug_v_max
        if capped_overall:
            warnings.warn(
                f"target velocity {target_v_m_s:.6g} m/s exceeds Haug v_max "
                f"({self._haug_v_max:.6g} m/s); clamping",
                UserWarning,
                stacklevel=2,
            )
        eta_final = _units.rapidity(v_target) if v_target < C else math.inf

        states: list[RocketState] = []
        for i in range(1, n_steps + 1):
            eta_i = eta_final * i / n_steps
            v_i = _units.velocity_from_rapidity(eta_i)
            state = self.burn_to_velocity(v_i, warn=False)
            if i == n_steps and capped_overall:
                state = RocketState(**{**state.to_dict(), "capped_at_haug_limit": True})
            states.append(state)
        return states

    # ---- diagnostics -----------------------------------------------------

    @staticmethod
    def thrust(radiated_power_W: float) -> float:
        """Photon-rocket thrust from radiated power: F = P / c."""
        if radiated_power_W < 0:
            raise ValueError(f"radiated_power_W must be non-negative, got {radiated_power_W}")
        return radiated_power_W / C

    @staticmethod
    def specific_impulse() -> float:
        """I_sp = c / g₀ ≈ 3.057 × 10⁷ s — the photon-rocket ceiling for I_sp."""
        return C / G_STANDARD
