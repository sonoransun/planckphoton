# Background

Derivations for every relation `planckphoton` computes, organised so the
function names you see in the source code line up with equations you can
follow on paper. Where `HISTORY.md` traces *when* an idea entered physics,
this file traces *why* the code is shaped the way it is.

If you only want to use the package, the [README](README.md) is enough. Read
this if you're changing the physics layer (`dispersion.py`, `rocket.py`),
adding a new dispersion model, or trying to understand why the rocket
simulator does something that looks counterintuitive.

## 1. Units and conventions

Everything internal is SI. Joules for energy, kilograms for mass, metres per
second for velocity, Hertz for frequency. Conversion to and from human-
friendly units (eV, GeV, E_P, m_P, c-fractions, wavelengths, particle names)
happens only at the I/O boundary in `units.py`. This keeps every formula in
the engine free of unit-prefix bookkeeping.

Physical constants are sourced from `scipy.constants` (which tracks CODATA),
not hardcoded. The derived Planck units are computed once at import time
from the four constants `c, ℏ, G, k_B`:

| Quantity | Formula | Approximate value |
| --- | --- | --- |
| Planck length | `l_P = √(ℏ G / c³)` | 1.616 × 10⁻³⁵ m |
| Planck time   | `t_P = l_P / c`    | 5.391 × 10⁻⁴⁴ s |
| Planck mass   | `m_P = √(ℏ c / G)` | 2.176 × 10⁻⁸ kg |
| Planck energy | `E_P = m_P c²`     | 1.956 × 10⁹ J (= 1.22 × 10¹⁹ GeV) |
| Planck temperature | `T_P = E_P / k_B` | 1.417 × 10³² K |

The Planck energy is the natural cutoff for everything in the package. A
photon with `E ~ E_P` has a Compton wavelength of order `l_P`; below that
length the very notion of "a smooth spacetime in which to propagate" is
expected to break down.

## 1.5. Scientific basis — what the engine is for

`planckphoton` exists to answer two adjacent questions with the same
numerical machinery:

1. **What is a single photon's complete physical characterization** at any
   energy from radio to trans-Planckian — frequency, wavelength, momentum,
   relativistic mass-equivalent, regime label — including under leading-
   order quantum-gravity corrections? This is the [`Photon`](src/planckphoton/photon.py)
   + [`Engine`](src/planckphoton/engine.py) + [`dispersion`](src/planckphoton/dispersion.py)
   side of the package.
2. **What macroscopic forces does a directed population of such photons
   exert** — on the source (photon rocket), on an absorber (light sail), or
   on a target lit by an off-board beam (beamed-energy propulsion)? This is
   what [`PhotonRocket`](src/planckphoton/rocket.py) implements directly,
   and what §B–§D below derive for the cases the simulator doesn't yet
   model.

The first question is a calculator job; the second is a physics-history job
that the calculator inherits. The link between them is `p = E/c` — a single
relation that scales from one quantum at a time up to thrust on a starshot
sail. The same identity governs:

- the momentum of any single photon ([`Photon.momentum_kg_m_s`](src/planckphoton/photon.py));
- the thrust of a perfectly-collimated photon rocket
  ([`PhotonRocket.thrust`](src/planckphoton/rocket.py), §B.1);
- the radiation pressure on a sail intercepting a beam (§C);
- the kinematics of relativistic beaming when the source itself is moving
  near `c` (§D).

The intent of the package is to make each of these directly callable and
mutually consistent, so that "a 1 kg proton rocket at β=0.999" and "a 1 g
laser sail under 100 GW of illumination" can be compared on the same
footing, with the same constants and the same regime classifier.

## 2. The dispersion relation

For a photon in special relativity:

```
E² = (p c)² + (m c²)²        with m = 0
  ⇒ E = p c
  ⇒ p = E / c                ← Photon.momentum_kg_m_s
```

Frequency and wavelength follow from Planck and de Broglie:

```
E = h ν       ⇒ ν = E / h    ← Photon.frequency_Hz
λ = h c / E                  ← Photon.wavelength_m
ω = 2 π ν,    k = 2 π / λ    ← Photon.angular_frequency, Photon.wavenumber
```

For the standard dispersion the *group velocity* `v_g = ∂E/∂p` equals the
*phase velocity* `v_φ = E/p` equals `c`. That's what
[`dispersion.standard`](src/planckphoton/dispersion.py) returns: a flat
`v_g = c` across all energies.

## 3. Energy regimes

The regime ladder in [`regimes.py`](src/planckphoton/regimes.py) is a
first-match table. The boundaries are observational, not theoretical:

| Regime | Upper bound (eV) | What's above it |
| --- | --- | --- |
| radio       | 10⁻³ | thermal microwave / CMB |
| microwave   | 10⁰  | infrared and visible |
| optical     | 10²  | X-ray |
| xray        | 10⁵  | γ-ray |
| gamma       | 10⁸  | VHE gamma (CTA, HESS, MAGIC) |
| vhe         | 10¹¹ | UHE cosmic rays (Auger, TA) |
| uhe         | 10¹⁹ | trans-GZK region |
| trans-gzk   | 10⁻² · E_P | first whiff of QG corrections |
| planck-scale| E_P  | trans-Planckian |
| trans-planckian | ∞ | quantum-gravity regime, no controlled theory |

The "QG-relevance threshold" exposed by `is_quantum_gravity_relevant` sits
at `1e-6 · E_P` — six orders of magnitude below the Planck energy. The
choice is conservative: the leading-order Amelino-Camelia correction at
that energy is `~1 ppm`, which is right at the edge of what astrophysical
time-of-flight experiments could detect today.

## 4. Modified dispersion relations (Amelino-Camelia)

Quantum-gravity phenomenology adds a leading-order correction to `E² = p² c²`
parameterised by the Planck energy. There are two natural forms — linear and
quadratic in `E / E_P`:

```
linear      E² = p² c² · (1 − ξ E / E_P)
quadratic   E² = p² c² · (1 − ξ (E / E_P)²)
```

The sign convention here matches what's actually implemented: `ξ = +1` gives
*subluminal* photons, `ξ = −1` gives superluminal. (The literature uses both
conventions; check the source paper before comparing constants.)

### 4.1 Solving for the momentum

For either form, define the correction factor `F(E, E_P)`. Then

```
p² = E² / (c² F),    p = E / (c √F),    λ = h / p = h c √F / E.
```

That's the body of [`dispersion.liv_linear`](src/planckphoton/dispersion.py)
and [`dispersion.liv_quadratic`](src/planckphoton/dispersion.py). Both raise
`ValueError` if `F ≤ 0`, because at that point the leading-order expansion
itself has stopped being meaningful — clamping silently would be misleading.

### 4.2 Group velocity by implicit differentiation

`v_g = ∂E / ∂p`. We have `E = E(p)` implicitly through `E² = p² c² F(E)`. Take
total derivatives of both sides w.r.t. `p`:

```
2 E (dE/dp)  =  2 p c² F  +  p² c² (dF/dE) (dE/dp)
(2 E − p² c² dF/dE) (dE/dp)  =  2 p c² F
v_g = dE/dp = p c² F / (E − ½ p² c² dF/dE)
```

For the linear form `F = 1 − ξ E / E_P`, so `dF/dE = −ξ / E_P`:

```
v_g = p c² (1 − ξ E/E_P) / (E + p² c² ξ / (2 E_P))
```

For the quadratic form `F = 1 − ξ (E/E_P)²`, so `dF/dE = −2 ξ E / E_P²`:

```
v_g = p c² F / (E + p² c² ξ E / E_P²)
```

Both expressions appear verbatim in `dispersion.py`.

### 4.3 Why the engine raises instead of clamping

The leading-order expansion `E² ≈ p² c² · (1 ∓ ξ (E/E_P)^n)` is just the
first term of a series whose full form would come from a real quantum-
gravity theory. At `E ≳ E_P`, every subsequent term is the same size as the
first, so the truncated expansion is no more reliable than guessing.
Returning a finite number at that point would be a lie. The
`ValueError` we raise is more honest: "the model you asked for doesn't
apply here".

## 5. The relativistic rocket equation (photon exhaust)

Consider a rocket of rest mass `m` in its instantaneous rest frame. It emits
a small amount of energy `dE` in directed photons, losing rest mass
`dm = −dE / c²` and gaining momentum `dE / c` in the opposite direction. In
the rest frame the rocket's new velocity after the emission is

```
v' = dE / (m c) = −(c dm) / m
```

Boost back to the original observer's frame, accumulate over the burn, and
the addition law for velocities (or equivalently the additivity of
*rapidity* `η = atanh(v/c)`) gives

```
η = ln(m₀ / m_f)
v = c · tanh(η)
β = (1 − r²) / (1 + r²),    with    r = m_f / m₀
γ = (1 + r²) / (2 r)
```

The rapidity form is what
[`PhotonRocket.velocity_from_mass_ratio`](src/planckphoton/rocket.py) and
[`mass_ratio_for_velocity`](src/planckphoton/rocket.py) use internally:

```python
β = tanh(−ln r)            # forward map
r = exp(−atanh β)          # inverse map
```

Both maps stay well-conditioned for `r` down to ≈ 10⁻³⁰⁰ and for `β` up to
the largest float strictly below 1. The naive form `√((1−β)/(1+β))` loses
precision near β = 1, which matters for sub-Planckian particles whose Haug
ceiling is within float-epsilon of `c` — see §7 below.

In the non-relativistic limit `η ≪ 1`, `tanh(η) ≈ η`, and the relation
collapses to Tsiolkovsky's `Δv = c · ln(m₀ / m_f)` (with `v_e = c`).

### 5.1 Thrust and specific impulse

A rocket radiating optical power `P` ejects momentum at rate `P / c`, so
thrust is `F = P / c` — that's
[`PhotonRocket.thrust`](src/planckphoton/rocket.py). The corresponding
specific impulse is `I_sp = c / g₀ ≈ 3.057 × 10⁷ s` — the upper bound for
any propellant whose exhaust velocity is bounded by `c`. Both lines come
straight from Sänger 1953.

## 6. Haug's v_max hypothesis

Haug 2018 ([arXiv:1807.10280](https://arxiv.org/abs/1807.10280)) proposes a
Planck-scale ceiling on the maximum velocity any massive particle can attain.
The argument is geometric:

1. A particle of rest mass `m` has a reduced Compton wavelength
   `λ̄_C = ℏ / (m c)` — the smallest length scale at which it can be
   sensibly localized.
2. Quantum gravity expects no length to make sense below the Planck length
   `l_P = √(ℏ G / c³)`.
3. Demanding that `λ̄_C` of a fully-Lorentz-boosted particle stay ≥ `l_P`
   bounds its Lorentz factor, and therefore its velocity:

```
v_max(m) = c · √(1 − (m / m_P)²)
```

The two endpoints are striking:

- `m ≪ m_P` ⇒ `v_max → c` (within float-epsilon). The ceiling is, for any
  particle we've ever observed, indistinguishable from `c` itself.
- `m → m_P` ⇒ `v_max → 0`. A particle as heavy as the Planck mass can't
  be accelerated *at all*, because its Compton wavelength is already at
  the Planck length when it's at rest.

### 6.1 The "two Planck masses" corollary

Combine Haug's `v_max(m)` with the standard rocket equation
`r = √((1−β)/(1+β))` at `β = v_max / c`:

```
1 − β    1 − √(1 − μ²)
─────  = ────────────── ,    μ = m / m_P
1 + β    1 + √(1 − μ²)
```

For `μ ≪ 1`, expand to leading order: `√(1 − μ²) ≈ 1 − μ²/2`, so

```
r ≈ μ / 2,    ⇒    m₀ ≈ 2 · m_P · (m_f / m)
```

When the payload is *the single particle itself*, `m_f = m`, this collapses
to `m₀ ≈ 2 · m_P`: the paper's headline claim. The test
`test_two_planck_mass_initial_load_lands_at_haug_v_max` in
`tests/test_rocket.py` checks the relation directly.

### 6.2 Why the ceiling is structurally enforced

The Haug bound is *always* applied — no flag disables it. The reason is
structural: if you want to compare the standard relativistic rocket equation
with Haug's ceiling, you compare their *outputs*, not their *enforcement*.
Adding a `--no-haug` flag would let users silently produce numbers that the
paper says are unphysical. If the policy needs revisiting later, do it by
adding a *second* simulator class — don't weaken this one.

## 7. Float-precision notes

The Haug ceiling formula has `(m / m_P)²` in it, which for any sub-Planckian
particle is far below double-precision machine epsilon (`2.22 × 10⁻¹⁶`):

| Particle | `(m / m_P)²` | What float computes |
| --- | --- | --- |
| electron | ≈ 1.7 × 10⁻⁴⁵ | `1.0 − 1.7e-45 == 1.0` (exact) |
| proton   | ≈ 5.9 × 10⁻³⁹ | `1.0 − 5.9e-39 == 1.0` (exact) |
| top quark | ≈ 2.0 × 10⁻³⁴ | `1.0 − 2.0e-34 == 1.0` (exact) |
| Higgs (~125 GeV)    | ≈ 1.0 × 10⁻³⁴ | `1.0 − 1e-34 == 1.0` (exact) |
| 0.001 · m_P (synthetic) | 10⁻⁶ | representable, deficit ≈ 150 m/s |

So for any real subatomic particle, `haug_v_max == c` exactly in floating
point. The simulator handles this gracefully by routing the mass-ratio
calculation through rapidity:

```python
def _mass_ratio_from_beta(beta):
    if beta == 0.0:  return 1.0
    if beta >= 1.0:  return 0.0       # ← all fuel consumed
    return math.exp(-math.atanh(beta))
```

When `β = 1.0`, the engine reports `mass_ratio = 0`, `lorentz_factor = ∞`,
`rapidity = ∞`, `fuel_burned_kg = initial_mass_kg`. That's the limiting
physical answer: "to reach the speed of light you'd need all your fuel
and a little more". The corresponding test that the burn really is the
Haug ceiling needs a near-Planckian synthetic particle to be observable
(see `test_trajectory_caps_at_haug_ceiling`).

The round-trip `r → v → r` is similarly stable down to `r ≈ 10⁻²`; below
that, `(1 − β)` is below `10⁻⁸` and the back-conversion loses several
digits even with `atanh`. Tests parametrize over `r ∈ [0.01, 0.999]` for
that reason — not because the math is wrong below `r = 0.01`, but because
double precision isn't sharp enough to demonstrate it round-trip.

## B. Radiation pressure and force shaping

The §5 rocket equation took `F = P/c` as a given when deriving thrust.
That identity is older than the photon: it's Maxwell 1873, falling out of
the EM stress-energy tensor and confirmed experimentally by Lebedev,
Nichols & Hull in 1899–1903. This section derives it, then catalogues the
geometric factors that degrade it for any real-world emitter.

### B.1 From `p = E/c` to `F = P/c`

The energy density of a plane EM wave is `u = ε₀ E²` (with `E` the field
amplitude); the Poynting flux is `S = c · u`. The stress-energy tensor
implies that this radiation carries momentum density `u/c`, so a beam of
power `P` (carrying energy at rate `P`) carries momentum at rate `P/c`.
A perfectly absorbing target therefore experiences

```
F_abs = P / c                       (full absorption, normal incidence)
```

For a perfect reflector, the photon's momentum flips sign on reflection,
delivering twice the impulse to the mirror:

```
F_refl = 2 P / c                    (perfect reflection, normal incidence)
```

This is the macroscopic identity behind every line of the rocket section.
Crucially: it is the *perfectly collimated, perfectly absorbed/reflected*
limit. Real emitters and real sails fall short of it; the next two
subsections quantify how much.

### B.2 Beaming factor for non-collimated emission

A point emitter radiating isotropically into 4π steradians delivers zero
net thrust — every photon emitted in one direction is cancelled by another
emitted opposite. Useful thrust comes only from the *imbalance* between
forward and backward emission.

For an emitter producing uniform intensity into a forward cone of half-
angle `θ` (with zero intensity outside the cone), the net momentum carried
away per unit power is

```
F_eff / (P / c)  =  (1 + cos θ) / 2
```

derived by integrating `cos α` over the cone. The familiar special cases:

| half-angle θ | (1 + cos θ)/2 | regime |
| --- | --- | --- |
| 0° (perfectly collimated) | 1.000 | photon-rocket ideal |
| 15° | 0.983 | parabolic reflector |
| 45° | 0.854 | wide-beam optics |
| 90° (forward hemisphere) | 0.500 | flat radiator (Lambertian, normalised) |
| 180° (isotropic) | 0.000 | no net thrust |

[`PhotonRocket.thrust(P)`](src/planckphoton/rocket.py) reports the `θ = 0`
limit. Callers modelling a lossy thruster should multiply by
`(1 + cos θ) / 2` in their own code — the simulator deliberately doesn't
guess a beam geometry on the user's behalf.

### B.3 Sail obliquity and reflection

A flat sail of area `A` tilted at angle `α` to an incoming beam intercepts
a smaller cross-section `A · cos α` (foreshortening). The force from each
intercepted photon is normal to the sail (assuming specular reflection),
and only its component along the beam direction does useful work — another
`cos α` factor. The net thrust component along the beam is

```
F_sail = (2 P / c) · cos²α          (perfect-reflection sail, area A, tilt α)
```

The factor of 2 is from §B.1; the `cos²α` reflects the geometry. For a
sail held normal to the beam (`α = 0`) this collapses to the canonical
`F = 2P/c`. The full vector treatment — useful when designing a sail that
must both accelerate and steer — lives in any standard light-sail
reference; the scalar form above is enough for the rocket-vs-sail
comparison in §C.

## C. Light sails and beamed-energy propulsion

§5 derived the **on-board** photon propulsion case: the vehicle carries
its own fuel, converts it to directed radiation, and rides the recoil.
§B gives the identities needed for the **off-board** case, where the
photon source stays at home and the vehicle is a passive sail.

### C.1 The dual of the rocket

A sail is just `F = P/c` (or `2P/c` for reflection, §B.1) applied to an
absorber instead of an emitter. The mass-ratio bookkeeping inverts:

- Rocket: the vehicle's rest mass *decreases* with time as fuel is
  converted to radiation. Rapidity adds linearly with `ln(m₀/m_f)`.
- Sail: the sail's rest mass is *fixed*. What accumulates is delivered
  photon momentum `∫ (F/c) dt`. In the non-relativistic limit, the sail's
  velocity rises linearly with delivered energy.

For a perfectly absorbing sail of rest mass `m` illuminated by a beam
that has delivered total energy `E_beam` in the sail's instantaneous rest
frame, the rapidity added is

```
η = ln(1 + 2 E_beam / (m c²))       (perfect absorber, simplest case)
```

The relativistic generalisation handling reflection, Doppler losses (§D),
and accelerating sail dynamics is in Marx 1966.

### C.2 Forward and Marx — laser-pushed sails

Robert Forward's 1962 *Pluto — The Gateway to the Stars* proposed a
kilometre-scale lightsail driven by an Earth-launched laser, designed to
reach Pluto in a useful time. György Marx 1966 (*Nature* 211, 22) published
the relativistic version: a sail of area `A`, mass `m`, illuminated by
laser power `P` reaches the same `β = (1−r²)/(1+r²)` form §5 derives for
the rocket, with the mass ratio replaced by a delivered-momentum ratio.

Both papers assume perfect reflection (so `F = 2P/c`), normal incidence
(so `cos²α = 1`), and a beam that tracks the sail. Relaxing any of those
three assumptions multiplies the force by the factors in §B, which is
exactly the modelling step a `LightSail` class would encapsulate.

### C.3 Lubin and Breakthrough Starshot

Philip Lubin's *A Roadmap to Interstellar Flight*
([arXiv:1604.01356](https://arxiv.org/abs/1604.01356)) and the Breakthrough
Starshot initiative (April 2016) push the limit: 100 GW phased-array laser,
gram-scale sail, target `β ≈ 0.2` reached in minutes. Every number falls
straight out of the §B.1–§B.2 formulas; the simulator's
`PhotonRocket.thrust(P) = P/c` is the same identity Starshot multiplies
through with its 100 GW.

The dominant kinematic loss for any laser-sail design — limiting Starshot's
reachable `β` to ~0.2 with realistic mirror reflectivities — is the
Doppler redshift the moving sail sees, derived in §D below.

## D. Relativistic beaming (the headlight effect)

A moving photon source emits *forward*-peaked radiation in the lab frame,
even when emission is isotropic in its rest frame. This is the headlight
effect, and it changes the thrust-vs-fuel bookkeeping for any rocket
already moving relativistically — and the photon-momentum delivery for any
sail intercepting a beam from a stationary laser.

### D.1 The angular distribution transform

If a photon is emitted at polar angle `θ_rest` from the velocity direction
in the source's rest frame, the lab-frame angle obeys the *aberration*
formula:

```
cos θ_lab = (cos θ_rest + β) / (1 + β cos θ_rest)
```

For isotropic rest-frame emission `dN/dΩ_rest = N / (4π)`, the lab-frame
angular distribution is

```
dN/dΩ_lab  =  1 / [γ²(1 − β cos θ_lab)²] · N / (4π)
           =  D² / (4π) · N            with    D = 1 / [γ(1 − β cos θ_lab)]
```

where `D` is the relativistic Doppler factor. As `β → 1`, `D → ∞` in the
forward direction and `D → 0` backward; the emission collapses into a
forward cone of characteristic half-angle `~1/γ`. The figure
[`assets/relativistic_beaming.svg`](assets/relativistic_beaming.svg) shows
the lobes for `β ∈ {0, 0.5, 0.9, 0.99}`.

The *intensity* boost in the forward direction goes as `D⁴` (one factor of
`D²` from §D.1's angular focusing, another from the per-photon energy
boost and the rate of arrival).

### D.2 Implications for the simulator

- **On-board rocket already moving at β.** In the lab frame, the thrust
  per kg of fuel rises by a factor of `D` (just the momentum boost — not
  the `D⁴` intensity boost). The fuel consumption rate is suppressed by
  `γ`. The net effect is that the rapidity addition stays linear in
  fuel-fraction, which is exactly why
  [`PhotonRocket`](src/planckphoton/rocket.py)'s rapidity-based bookkeeping
  works in *any* inertial frame: the boost cancels out of `Δη` per Δm.
- **Off-board sail intercepting a beam.** The moving sail sees a Doppler-
  redshifted beam (factor `1/D`), so the absorbed momentum drops as the
  sail accelerates. This is the dominant kinematic loss for Starshot-style
  designs (§C.3) and is what limits reachable `β` to ~0.2 even with a
  perfect reflector — the photons themselves are getting tired in the
  sail's frame.

The simulator does *not* model the off-board sail case today. The physics
above is what a future `LightSail.illuminate(power_W, duration_s)` method
would have to integrate.

## 8. References

The years here line up with [HISTORY.md](HISTORY.md). The arXiv / journal
references below are what to cite when extending the engine.

- **Maxwell 1873** — *A Treatise on Electricity and Magnetism* §792 (Vol. II).
  Derives `P_rad = u/c` from the EM stress-energy tensor.
- **Bartoli 1876** — *Il calorico raggiante e il secondo principio di
  termodinamica.* Independent thermodynamic derivation.
- **Lebedev 1901** — *Untersuchungen über die Druckkräfte des Lichtes.*
  Ann. Phys. 6, 433.
- **Nichols & Hull 1903** — *The Pressure due to Radiation.* Phys. Rev. 17, 26.
- **Tsiolkovsky 1903** — *Investigation of outer space by jet devices.*
- **Einstein 1905a** — *On a heuristic point of view concerning the
  production and transformation of light.* Ann. Phys. 17, 132.
- **Einstein 1905b / 1907** — *Does the inertia of a body depend upon its
  energy-content?* Ann. Phys. 18, 639. Followed by his 1907 review
  introducing `E = mc²`.
- **Einstein 1917** — *Zur Quantentheorie der Strahlung.* Phys. Z. 18, 121.
  Introduces stimulated emission.
- **Compton 1923** — *A Quantum Theory of the Scattering of X-Rays by Light
  Elements.* Phys. Rev. 21, 483.
- **Sänger 1953** — *Zur Theorie der Photonenraketen.* (Theory of photon
  rockets.)
- **Maiman 1960** — *Stimulated Optical Radiation in Ruby.* Nature 187, 493.
- **Forward 1962** — *Pluto — The Gateway to the Stars.* Missiles and
  Rockets 10, 26.
- **Marx 1966** — *Interstellar Vehicle Propelled by Terrestrial Laser
  Beam.* Nature 211, 22.
- **Greisen 1966** / **Zatsepin & Kuzmin 1966** — independently predict the
  GZK cutoff. Phys. Rev. Lett. 16, 748; JETP Lett. 4, 78.
- **Amelino-Camelia, Ellis, Mavromatos, Nanopoulos, Sarkar 1998** — *Tests
  of quantum gravity from observations of γ-ray bursts.* Nature 393, 763.
  [arXiv:astro-ph/9712103](https://arxiv.org/abs/astro-ph/9712103).
- **Abdo et al. (Fermi GBM/LAT Collaborations) 2009** — *A limit on the
  variation of the speed of light arising from quantum gravity effects.*
  Nature 462, 331.
- **Lubin 2015** — *A Roadmap to Interstellar Flight.*
  [arXiv:1604.01356](https://arxiv.org/abs/1604.01356).
- **Breakthrough Starshot 2016** — initiative announcement,
  <https://breakthroughinitiatives.org/initiative/3>.
- **Haug 2018** — *The Ultimate Limits of the Relativistic Rocket
  Equation. The Planck Photon Rocket.*
  [arXiv:1807.10280](https://arxiv.org/abs/1807.10280).
