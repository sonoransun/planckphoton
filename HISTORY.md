# History

`planckphoton` is small, but every relation it computes traces back to a specific
moment in physics. This page is the narrative behind the code — what each
constant, function, and dispersion model is doing there.

```mermaid
timeline
    title From radiation pressure to the Planck photon rocket
    1873 : Maxwell predicts radiation pressure (P_rad = u/c)
    1899 : Lebedev / Nichols & Hull measure it (1901, 1903)
    1900 : Planck quantization — E = hν
    1903 : Tsiolkovsky rocket equation — Δv = v_e · ln(m₀/m_f)
    1905 : Einstein photoelectric effect — light as particle
    1907 : Einstein E = mc² — rest energy of mass
    1917 : Einstein stimulated emission — basis of coherent beams
    1923 : Compton scattering — p = E/c for the photon
    1947 : QED radiative corrections (Lamb, Bethe)
    1953 : Sänger — photon-propulsion proposal (F = P/c)
    1960 : Maiman — first working laser
    1962 : Forward proposes laser-pushed interstellar sail
    1966 : Marx — terrestrial laser → space vehicle (Nature)
    1966 : Greisen / Zatsepin–Kuzmin — GZK cutoff ≈ 5×10¹⁹ eV
    1998 : Amelino-Camelia — leading-order LIV dispersion near E_P
    2009 : Fermi GBM / GRB 090510 — linear-LIV constraint at sub-Planck level
    2016 : Breakthrough Starshot / Lubin roadmap — beamed-energy propulsion
    2018 : Haug — Planck photon rocket, v_max = c·√(1 − (m/m_P)²)
```

## 1873 — Maxwell predicts radiation pressure

In *A Treatise on Electricity and Magnetism* §792, James Clerk Maxwell shows
that the electromagnetic stress-energy tensor implies a pressure
`P_rad = u/c` exerted by light on any surface it strikes — energy density
per `c`. Adolfo Bartoli derives the same result thermodynamically three
years later, ruling out a perpetual-motion paradox in the process. This is
the macroscopic identity behind
[`PhotonRocket.thrust`](src/planckphoton/rocket.py): a beam carrying power
`P` carries momentum at rate `P/c`, whether you bookkeep it as photons or
as fields. See [BACKGROUND.md §B](BACKGROUND.md) for the derivation and the
factor-of-2 difference between absorption and reflection.

## 1899–1903 — Lebedev, Nichols & Hull measure it

Pyotr Lebedev (Moscow, 1899–1901) and Ernest Nichols & Gordon Hull
(Dartmouth, 1901–1903) independently confirm Maxwell's prediction with
torsion-pendulum experiments suspending small mirrors in evacuated chambers.
Numerical agreement with `P_rad = u/c` turns radiation pressure from a
theoretical curiosity into the engineering basis every later propulsion
scheme assumes. The factor-of-2 difference between perfectly absorbed and
perfectly reflected radiation — central to light-sail design — is
established by these same experiments.

## 1900 — Planck quantization

Max Planck fits the blackbody spectrum by quantizing radiation: `E = hν`.
That single relation is the constructor at
[`Photon.from_frequency`](src/planckphoton/photon.py) and the inverse of
`Photon.frequency_Hz`. Joule's constant `h` lives in
[`constants.H`](src/planckphoton/constants.py), sourced from
`scipy.constants` so it tracks the latest CODATA value.

## 1903 — Tsiolkovsky rocket equation

Konstantin Tsiolkovsky writes down the non-relativistic ideal rocket equation
`Δv = v_e · ln(m₀ / m_f)`. The 20th-century space program runs on it. Its
relativistic extension with exhaust velocity `v_e = c` is exactly the
photon-rocket relation
[`PhotonRocket.velocity_from_mass_ratio`](src/planckphoton/rocket.py): rapidity
`η = ln(m₀ / m_f)` accumulates linearly with each Δm of fuel, then
`v = c · tanh(η)`. In the non-relativistic limit (`η ≪ 1`) `tanh(η) ≈ η` and
the rapidity form collapses straight back to Tsiolkovsky's equation. The
inverse [`mass_ratio_for_velocity`](src/planckphoton/rocket.py) inverts it
through `atanh` for numerical stability near β = 1.

## 1905 — Einstein, photons as particles

Einstein's photoelectric paper turns Planck's bookkeeping device into a real
quantum of light. Conceptually this is why `Photon` is a single object with a
definite energy, not a field amplitude.

Two years later, [Einstein 1907] introduces `E = mc²` — rest energy of any
mass. That identity is what licenses two pieces of the engine:

1. The `relativistic_mass_kg = energy_J / c²` cached on every
   [`Photon`](src/planckphoton/photon.py) — the inertial-mass equivalent of
   the photon's energy.
2. The `energy_radiated_J = fuel_burned_kg · c²` accounting on every
   [`RocketState`](src/planckphoton/rocket.py): every kg of fuel converted to
   directed radiation carries away exactly its rest energy.

## 1917 — Einstein and stimulated emission

In *Zur Quantentheorie der Strahlung* Einstein introduces *stimulated
emission* alongside absorption and spontaneous emission, deriving the A and
B coefficients that bear his name. Stimulated emission is what makes
*coherent* photon beams physically possible. Every subsequent paper in the
propulsion literature — Sänger 1953, Forward 1962, Marx 1966, Lubin 2015 —
implicitly assumes a coherent stimulated-emission source for the directed
photon flux. Without this paper, the simulator's "perfect photon thruster"
abstraction has no physical implementation.

## 1923 — Compton scattering

Compton measures the photon's momentum: `p = E/c`. That's
[`Photon.momentum_kg_m_s`](src/planckphoton/photon.py) and the `momentum`
field of `DispersionResult` returned by
[`dispersion.standard`](src/planckphoton/dispersion.py). Massless,
luminal, and exact — for all energies where special relativity is the right
theory.

## 1947 — Radiative corrections, the first hint of new scales

The Lamb shift and Bethe's calculation force everyone to take seriously the
idea that "vacuum" has structure. This is the conceptual seed for treating
spacetime itself as quantum at small enough distances — i.e. for caring about
the Planck length, [`constants.PLANCK_LENGTH`](src/planckphoton/constants.py).

## 1953 — Sänger and photon propulsion

Eugen Sänger publishes the first serious analysis of a *photon* rocket: a
vehicle that converts mass directly into directed radiation. Two relations
come out of his work and bound everything every subsequent paper says about
the topic:

- Thrust `F = P / c` — radiated power divided by the speed of light. This is
  [`PhotonRocket.thrust`](src/planckphoton/rocket.py).
- Specific impulse `I_sp = c / g₀ ≈ 3.057 × 10⁷ s` — the photon-rocket
  ceiling. Nothing chemical comes within five orders of magnitude. That's
  [`PhotonRocket.specific_impulse`](src/planckphoton/rocket.py).

Sänger's analysis is special-relativistic and assumes 100% mass-to-radiation
conversion. The simulator inherits both assumptions; see `BACKGROUND.md` for
how to relax them.

## 1960 → 1962 → 1966 — From Maiman's laser to laser-pushed sails

Theodore Maiman fires the first working laser (ruby, 1960), turning
Einstein's stimulated-emission process into a routine source of coherent
directed photons. Two years later Robert Forward publishes "Pluto — The
Gateway to the Stars" (*Missiles and Rockets* 10, 26), proposing a kilometre-
scale lightsail driven by an Earth-launched laser. György Marx then publishes
the relativistic version in *Nature* (211, 22, 1966): *Interstellar Vehicle
Propelled by Terrestrial Laser Beam.*

This is the **dual of Sänger's rocket**: same `F = P/c` Maxwell identity,
but the photon source stays at home and the vehicle becomes a passive
absorber/reflector. The same rapidity-additive mass-ratio mathematics
applies, with "mass ratio" replaced by "delivered photon momentum / sail
rest mass". The simulator currently models only the on-board (rocket) case
in [`PhotonRocket`](src/planckphoton/rocket.py); see
[BACKGROUND.md §C](BACKGROUND.md) for the off-board (sail) derivation.

## 1966 — The GZK cutoff

Greisen, Zatsepin and Kuzmin independently predict that ultra-high-energy
cosmic rays should interact with the cosmic microwave background at energies
above ~5×10¹⁹ eV, depleting the spectrum. The threshold is hardcoded as
[`constants.GZK_CUTOFF_EV`](src/planckphoton/constants.py), and the
[`Regime.TRANS_GZK`](src/planckphoton/regimes.py) label flags photons sitting
above that line — eight orders of magnitude shy of the Planck energy but
already in "exotic" territory.

## 1998 — Amelino-Camelia and quantum-gravity phenomenology

Giovanni Amelino-Camelia and collaborators write down leading-order modified
dispersion relations meant as *phenomenology*, not as derivations from any
specific quantum-gravity theory:

- `E² = p²c² · (1 − ξ·E/E_P)`        — linear modification
- `E² = p²c² · (1 − ξ·(E/E_P)²)`     — quadratic modification

`ξ = ±1` chooses subluminal vs superluminal corrections. Both relations live
in [`dispersion.liv_linear`](src/planckphoton/dispersion.py) and
[`dispersion.liv_quadratic`](src/planckphoton/dispersion.py). They are
deliberately written to **raise** when the leading-order factor becomes
non-positive: at `E ≳ E_P` the expansion itself stops being meaningful, and
returning a finite number there would be misleading.

## 2009 — Observational pressure

Fermi GBM observes GRB 090510 — a short gamma-ray burst with a 31 GeV photon
arriving within ~0.86 s of the trigger. That bounds the *linear* LIV scale
above `E_P` itself, ruling out the simplest version of the linear correction
at energies the burst probes. The quadratic correction survives, which is
why [`liv-quadratic`](src/planckphoton/dispersion.py) is the more
interesting model to compare against today.

`planckphoton compare --energy "0.5 E_P" --dispersion liv-quadratic` is the
one-line way to see how big the deviation from the standard prediction would
need to be at that scale.

## 2015–2016 — Lubin's roadmap and Breakthrough Starshot

Philip Lubin's *A Roadmap to Interstellar Flight*
([arXiv:1604.01356](https://arxiv.org/abs/1604.01356)) argues that beamed
energy is the only physically allowed path to a fraction-of-c probe. In
April 2016 the Breakthrough Starshot initiative formalises the target:
gram-scale lightsail, 100 GW Earth-based phased-array laser, target β ≈ 0.2
reached in minutes of acceleration. Every number falls straight out of the
Maxwell-pressure identity combined with the relativistic rocket equation
under the substitutions in [BACKGROUND.md §C](BACKGROUND.md).

The simulator's `PhotonRocket.thrust(P) = P/c` is the same identity Starshot
multiplies through with its 100 GW. A symmetric `LightSail` class would
reproduce Starshot's β trajectory exactly; it's out of scope today, but the
physics is fully derived in [BACKGROUND.md](BACKGROUND.md).

## 2018 — Haug and the Planck photon rocket

Espen Gaarder Haug ([arXiv:1807.10280](https://arxiv.org/abs/1807.10280))
combines Tsiolkovsky's rocket equation (in its relativistic photon-rocket
form) with a Planck-scale ceiling on what any massive particle's maximum
velocity can be:

`v_max(m) = c · √(1 − (m / m_P)²)`

The argument is geometric: a particle of mass `m` can't be localized below
its reduced Compton wavelength `λ̄_C = ℏ / (m c)`, and that wavelength can't
shrink below the Planck length `l_P`. Equating the two gives the formula
above. The signature consequences live in the simulator:

- For `m → m_P`, `v_max → 0`. The catalog entry
  [`PARTICLE_MASSES["planck"]`](src/planckphoton/rocket.py) makes this
  directly testable: a Planck-mass particle needs *zero* fuel to reach its
  maximum velocity, because its maximum velocity is zero.
- For `m ≪ m_P`, `v_max` is within float-epsilon of `c`. Reaching it requires
  on the order of `2 · m_P` of initial fuel — Haug's "two Planck masses"
  result, which the engine reproduces exactly to floating-point precision.
- The Haug bound is structurally enforced. Every burn that would exceed it
  is silently clamped, with a `UserWarning` so callers can opt into a hard
  error via `warnings.simplefilter("error")`. The clamp lives in
  [`PhotonRocket.burn_to_velocity`](src/planckphoton/rocket.py), and the
  ceiling itself in [`PhotonRocket.haug_v_max`](src/planckphoton/rocket.py).

`planckphoton rocket --initial-mass "2 m_P" --particle "planck" --target-velocity "0.5 c"`
is the one-line way to see all three behaviours at once: the warning fires,
the velocity is clamped to 0, and the reported fuel burn is 0 kg.

## Where this leaves the engine

The package is a small calculator, not a theory. It exists so that:

1. Any photon energy from radio to trans-Planckian gets the same uniform
   set of derived quantities ([`Engine.measure`](src/planckphoton/engine.py)).
2. A sweep across that range is one call ([`Engine.sweep`](src/planckphoton/engine.py)).
3. The deviation between standard SR and a chosen QG phenomenology is
   one call ([`Engine.compare`](src/planckphoton/engine.py)).
4. A photon-propulsion burn — with the Tsiolkovsky-via-rapidity equation
   running underneath and the Haug ceiling on top — is one call
   ([`PhotonRocket.burn_to_velocity`](src/planckphoton/rocket.py)).

`PhotonRocket` is the on-board variant of the photon-propulsion lineage
(Sänger → Haug). A symmetric `LightSail` class — the off-board variant
(Maxwell → Forward → Marx → Lubin → Starshot) — is out of scope today, but
the physics in [BACKGROUND.md §B–§C](BACKGROUND.md) derives the radiation-
pressure side in full, so adding one would be a small refactor.

Every figure embedded in this file and in `README.md` is regenerated from
the live code by `python scripts/build_assets.py`. The history above is
the only part of the docs that isn't a side effect of running the engine.
