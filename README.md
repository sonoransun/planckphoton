# Planck Photon

Measuring the maximum energy-equivalent mass attainable for a single photon
near cosmic-ray energies, in a solitary energy wave.

![v_g/c diverges from 1 as energy approaches the Planck scale](assets/sweep_dispersion.svg)

## What it does

`planckphoton` is a small Python engine that takes a single photon — specified
by energy, frequency, or wavelength — and reports the full set of derived
physical characteristics across the entire observable energy range, from radio
waves up to and beyond the Planck energy (E_P ≈ 1.22 × 10¹⁹ GeV). It also
includes a photon-rocket simulator that combines the standard relativistic
rocket equation with Haug's Planck-scale velocity ceiling
([arXiv:1807.10280](https://arxiv.org/abs/1807.10280)).

**Why this exists.** The same kinematic identity that fixes a single photon's
momentum — `p = E/c` — controls the thrust of a photon rocket, the radiation
pressure on a laser-pushed sail, and the beaming of light from a relativistic
source. `planckphoton` is one numerical framework spanning all four, with
leading-order quantum-gravity corrections available where they apply. See
[BACKGROUND.md §1.5](BACKGROUND.md) for the scientific basis and §B–§D for
the force-shaping physics behind `PhotonRocket.thrust`.

```mermaid
flowchart LR
    P[planckphoton] --> A["Photon characterization<br/>Engine + dispersion"]
    P --> B["Photon rocket<br/>Haug 2018 v_max ceiling"]
    A --> A1[standard SR/QM]
    A --> A2["LIV-linear / -quadratic<br/>Amelino-Camelia"]
    B --> B1[Tsiolkovsky → rapidity]
    B --> B2[Sänger F = P/c]
    B --> B3["v_max = c·√(1 − (m/m_P)²)"]
```

The photon side supports two physics modes:

- **Standard** special-relativistic / quantum-mechanical relations:
  `E = hν`, `p = E/c`, `λ = hc/E`, relativistic mass-equivalent `E/c²`.
- **Quantum-gravity-corrected** dispersion relations near the Planck scale,
  both linear and quadratic, à la Amelino-Camelia.

```mermaid
flowchart LR
    E[energy_J] --> Q{dispersion model?}
    Q -- standard --> S["E² = p²c²<br/>v_g = c"]
    Q -- liv-linear --> L["E² = p²c²·(1 − ξ·E/E_P)"]
    Q -- liv-quadratic --> Z["E² = p²c²·(1 − ξ·(E/E_P)²)"]
    S --> R[DispersionResult<br/>momentum, wavelength, v_g]
    L --> R
    Z --> R
```

## Energy regimes

Photons get a regime label so callers can branch on "is this even in the
range where my model applies?". The boundaries (in eV) come straight from
[`regimes._BOUNDARIES`](src/planckphoton/regimes.py):

```mermaid
flowchart TB
    start([photon energy])
    start --> radio[radio<br/>0 – 10⁻³ eV]
    radio --> microwave[microwave<br/>10⁻³ – 1 eV]
    microwave --> optical[optical<br/>1 – 10² eV]
    optical --> xray[xray<br/>10² – 10⁵ eV]
    xray --> gamma[gamma<br/>10⁵ – 10⁸ eV]
    gamma --> vhe[vhe<br/>10⁸ – 10¹¹ eV]
    vhe --> uhe[uhe<br/>10¹¹ – 10¹⁹ eV]
    uhe --> tgzk[trans-gzk<br/>10¹⁹ – 0.01 E_P]
    tgzk --> planck[planck-scale<br/>0.01 E_P – E_P]
    planck --> tpla[trans-planckian<br/>≥ E_P]
```

## Architecture

The package is a thin numerical stack. Each layer depends only on layers
above it:

```mermaid
flowchart TB
    constants[constants.py<br/>SI + Planck units]
    units[units.py<br/>parse_energy / parse_mass / parse_velocity]
    photon[photon.py<br/>Photon dataclass]
    dispersion[dispersion.py<br/>standard / liv-linear / liv-quadratic]
    engine[engine.py<br/>Engine.measure / sweep / compare]
    rocket[rocket.py<br/>PhotonRocket / RocketState]
    cli[cli.py]
    plotting[plotting.py<br/>matplotlib, lazy]

    constants --> units
    constants --> photon
    constants --> dispersion
    constants --> rocket
    units --> photon
    units --> rocket
    photon --> engine
    dispersion --> engine
    engine --> cli
    rocket --> cli
    engine --> plotting
```

`Photon` is frozen and dispersion-agnostic; everything QG-aware comes out of
`Engine`. To add a new dispersion model, register a function in
`dispersion._REGISTRY` returning `DispersionResult`, and `Engine` picks it up
by name. `PhotonRocket` is independent of the dispersion machinery — it
implements the relativistic photon-rocket equation with Haug's Planck-scale
v_max ceiling always enforced (see the Rocket section below).

## Install

```bash
pip install -e ".[dev]"
```

## Library

```python
from planckphoton import Photon, Engine

p = Photon.from_energy(1e20, unit="eV")        # GZK-scale photon
print(p.regime)                                 # Regime.UHE
print(p.wavelength_m, p.momentum_kg_m_s)

eng = Engine(dispersion="liv-linear")
print(eng.measure(p))
print(eng.compare(Photon.from_string("0.5 E_P")))

from planckphoton import PhotonRocket
rocket = PhotonRocket.from_strings(initial_mass="1 kg", particle="proton")
state = rocket.burn_to_velocity(0.999 * 299_792_458)
print(state.lorentz_factor, state.mass_ratio, state.fuel_burned_kg)
```

## Photon rocket (Haug 2018)

`planckphoton.rocket` implements the photon-propulsion analysis of E.G. Haug,
[*The Ultimate Limits of the Relativistic Rocket Equation. The Planck Photon
Rocket*](https://arxiv.org/abs/1807.10280). Two pieces of physics are combined:

- **Standard relativistic photon-rocket equation** (exhaust at c):
  β = (1 − r²) / (1 + r²),   γ = (1 + r²) / (2 r),   with   r = m_f / m_0.
  Implemented through rapidity `η = ln(m₀/m_f)` for stability near β = 1.
- **Haug's maximum velocity** for any particle of rest mass m:
  v_max(m) = c · √(1 − (m / m_P)²) — *always enforced* as a ceiling.

Sänger's thrust `F = P/c` and specific impulse `I_sp = c/g₀ ≈ 3.057 × 10⁷ s`
are available as `PhotonRocket.thrust(P)` and `PhotonRocket.specific_impulse()`.

> **Note.** `thrust(P)` returns the θ = 0, perfect-absorption limit. For a
> non-collimated emitter, multiply by `(1 + cos θ)/2` (the beaming factor);
> for a perfect-reflection sail, multiply by 2. Once the source itself is
> moving relativistically, the lab-frame angular distribution is forward-
> peaked (the *headlight effect*); see the figure below.
> [BACKGROUND.md §B–§D](BACKGROUND.md) derives all three corrections.

![Relativistic headlight effect: rest-frame isotropic emission becomes forward-peaked in the lab frame as β rises](assets/relativistic_beaming.svg)

The Haug ceiling produces three signature behaviours:

| particle | v_max | fuel for v_max with payload = m |
| --- | --- | --- |
| electron (≪ m_P)        | ≈ c (deficit ≈ 1.5e-37 m/s) | needs ≈ 2 m_P of initial fuel |
| proton (≪ m_P)          | ≈ c (deficit ≈ 1.7e-31 m/s) | needs ≈ 2 m_P of initial fuel |
| **Planck-mass particle**| **0**                       | **0** — the paper's central "absurd but logical" result |

![1 kg electron rocket trajectory under 50 equal-rapidity burn steps](assets/rocket_trajectory.png)

![Haug v_max/c versus particle rest mass m/m_P, with named particles labeled](assets/haug_vmax_curve.svg)

### Named-particle catalog

The `--particle` flag (and `PhotonRocket.from_strings(particle=...)`) accepts
a name from this catalog, or any mass spec parsed by `parse_mass`
(`"0.511 MeV/c2"`, `"938 MeV"`, `"1.67e-27 kg"`, `"0.001 m_P"`, …).

| name | rest mass | mass-energy |
| --- | --- | --- |
| `electron` | 9.109 × 10⁻³¹ kg | 0.511 MeV |
| `muon`     | 1.884 × 10⁻²⁸ kg | 105.7 MeV |
| `tau`      | 3.168 × 10⁻²⁷ kg | 1.777 GeV |
| `proton`   | 1.673 × 10⁻²⁷ kg | 938.3 MeV |
| `neutron`  | 1.675 × 10⁻²⁷ kg | 939.6 MeV |
| `higgs`    | 2.231 × 10⁻²⁵ kg | 125.1 GeV |
| `top`      | 3.078 × 10⁻²⁵ kg | 172.8 GeV — heaviest known fundamental fermion |
| `planck`   | 2.176 × 10⁻⁸ kg  | 1.22 × 10¹⁹ GeV — special: v_max = 0, fuel = 0 |

```python
from planckphoton import PhotonRocket

# Burn to a target velocity; the Haug ceiling is enforced silently if it's not hit.
r = PhotonRocket.from_strings(initial_mass="1 kg", particle="proton")
state = r.burn_to_velocity(0.999 * 299_792_458)
# state.lorentz_factor  ≈ 22.4
# state.mass_ratio      ≈ 0.0224
# state.fuel_burned_kg  ≈ 0.978

# Sub-Planckian particles have v_max within float-epsilon of c; the burn
# reports β=1, γ=∞, and full fuel consumption.
PhotonRocket.from_strings(initial_mass="2 m_P", particle="electron").burn_to_max()

# A Planck-mass particle has v_max = 0; any positive target is clamped (warning).
import warnings; warnings.simplefilter("error")  # turn the warning into an error to see it
PhotonRocket.from_strings(initial_mass="2 m_P", particle="planck").burn_to_velocity(0.1)

# Per-step trajectory: 50 equal-rapidity steps from rest to 0.99 c.
states = r.trajectory(target_v_m_s=0.99 * 299_792_458, n_steps=50)
```

## CLI

```mermaid
flowchart LR
    P[planckphoton] --> M[measure<br/>--energy]
    P --> S[sweep<br/>--from --to --steps]
    P --> C[compare<br/>--energy --dispersion]
    P --> PL[plot<br/>--from --to --output]
    P --> R[rocket<br/>--initial-mass --particle<br/>--target-velocity / --to-max]
    M --> Mo[single Measurement<br/>table]
    S --> So[table / json / csv]
    C --> Co[std vs QG +<br/>relative deviations]
    PL --> PLo[PNG / PDF figure]
    R --> Ro[final RocketState<br/>or trajectory]
    R --> Rw[clamp warning<br/>to stderr if v &gt; v_max]
```

```bash
planckphoton measure --energy "1e20 eV"
planckphoton measure --energy "1 E_P" --dispersion liv-linear
planckphoton sweep --from "1 eV" --to "1 E_P" --steps 50 --log
planckphoton compare --energy "1e18 GeV" --dispersion liv-quadratic
planckphoton plot --from "1 eV" --to "1 E_P" --output sweep.png
planckphoton rocket --initial-mass "1 kg" --particle "proton" --target-velocity "0.999 c"
planckphoton rocket --initial-mass "2 m_P" --particle "electron" --to-max
planckphoton rocket --initial-mass "1 kg" --particle "electron" \
                    --target-velocity "0.99 c" --trajectory --steps 50 --format csv
planckphoton rocket --initial-mass "1 kg" --particle "0.511 MeV/c2" \
                    --target-mass-ratio 0.1 --format json
```

![Captured CLI session](assets/cli_demo.svg)

A few precomputed figures:

| Standard sweep | Standard vs LIV-linear |
| --- | --- |
| ![sweep](assets/sweep_standard.png) | ![compare](assets/compare_liv_linear.png) |

## Library API

Everything below is re-exported from `planckphoton` (see
[`src/planckphoton/__init__.py`](src/planckphoton/__init__.py)). Import as
`from planckphoton import ...`.

| Symbol | Module | What it is |
| --- | --- | --- |
| `Photon`              | photon  | Frozen dataclass; `from_energy`/`from_frequency`/`from_wavelength`/`from_string`; cached SR/QM properties. |
| `Engine`              | engine  | `measure(photon)`, `sweep(e_min_J, e_max_J, n)`, `compare(photon)`. Dispersion picked at construction. |
| `Measurement`         | engine  | Result of `Engine.measure`. `to_dict()` for JSON-friendly output. |
| `SweepResult`         | engine  | Vectorised `numpy` arrays + iteration that yields `Measurement` per step. |
| `Regime`              | regimes | Enum: `RADIO … TRANS_PLANCKIAN`. |
| `classify`            | regimes | `energy_J → Regime` (first-match table). |
| `is_trans_planckian`  | regimes | `energy_J ≥ E_P`. |
| `is_quantum_gravity_relevant` | regimes | `energy_J ≥ 10⁻⁶ · E_P`. |
| `PhotonRocket`        | rocket  | `burn_to_velocity`, `burn_to_max`, `trajectory`, `thrust`, `specific_impulse`. |
| `RocketState`         | rocket  | Frozen dataclass; `to_dict()` for JSON-friendly output. |
| `PARTICLE_MASSES`     | rocket  | Named-particle catalog (kg). |
| `parse_mass`          | units   | Forgiving mass parser (kg / g / `m_P` / mass-energy / particle name). |
| `parse_velocity`      | units   | Forgiving velocity parser (m/s, km/s, `c`-fractions). |
| `lorentz_factor`      | units   | `γ = 1/√(1−β²)`. |
| `rapidity`            | units   | `η = atanh(v/c)`. |
| `C, H, HBAR, G, E_CHARGE, K_B` | constants | SI constants from CODATA via scipy. |
| `PLANCK_LENGTH, PLANCK_TIME, PLANCK_MASS, PLANCK_ENERGY_J, PLANCK_ENERGY_EV, PLANCK_TEMPERATURE` | constants | Derived Planck units. |

## Tests

```bash
pytest -q
```

## See also

- [HISTORY.md](HISTORY.md) — the physics history behind each constant,
  function, and dispersion model in the package: Maxwell 1873 →
  Lebedev/Nichols & Hull 1899–1903 → Planck 1900 → Tsiolkovsky 1903 →
  Einstein 1905/1907/1917 → Compton 1923 → Sänger 1953 → Maiman 1960 →
  Forward 1962 / Marx 1966 → GZK 1966 → Amelino-Camelia 1998 → Fermi 2009 →
  Lubin/Starshot 2015–2016 → Haug 2018.
- [BACKGROUND.md](BACKGROUND.md) — derivations of the dispersion expansions,
  the photon-rocket equation (via rapidity), Haug's v_max bound, the
  Maxwell radiation-pressure identity and its degraded forms (beaming factor,
  sail obliquity, reflection), light sails and beamed-energy propulsion as
  the dual of the rocket, and the relativistic headlight effect — plus the
  float-precision notes that explain the engine's behaviour for sub-
  Planckian particles.
- [`assets/README.md`](assets/README.md) — every figure on this page is
  regenerated from the live code by `python scripts/build_assets.py`.
