# Planck Photon

Measuring the maximum energy-equivalent mass attainable for a single photon
near cosmic-ray energies, in a solitary energy wave.

![v_g/c diverges from 1 as energy approaches the Planck scale](assets/sweep_dispersion.svg)

## What it does

`planckphoton` is a small Python engine that takes a single photon — specified
by energy, frequency, or wavelength — and reports the full set of derived
physical characteristics across the entire observable energy range, from radio
waves up to and beyond the Planck energy (E_P ≈ 1.22 × 10¹⁹ GeV).

It supports two physics modes:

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
    units[units.py<br/>parse_energy]
    photon[photon.py<br/>Photon dataclass]
    dispersion[dispersion.py<br/>standard / liv-linear / liv-quadratic]
    engine[engine.py<br/>Engine.measure / sweep / compare]
    cli[cli.py]
    plotting[plotting.py<br/>matplotlib, lazy]

    constants --> units
    constants --> photon
    constants --> dispersion
    units --> photon
    photon --> engine
    dispersion --> engine
    engine --> cli
    engine --> plotting
```

`Photon` is frozen and dispersion-agnostic; everything QG-aware comes out of
`Engine`. To add a new dispersion model, register a function in
`dispersion._REGISTRY` returning `DispersionResult`, and `Engine` picks it up
by name.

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
```

## CLI

```mermaid
flowchart LR
    P[planckphoton] --> M[measure<br/>--energy]
    P --> S[sweep<br/>--from --to --steps]
    P --> C[compare<br/>--energy --dispersion]
    P --> PL[plot<br/>--from --to --output]
    M --> Mo[single Measurement<br/>table]
    S --> So[table / json / csv]
    C --> Co[std vs QG +<br/>relative deviations]
    PL --> PLo[PNG / PDF figure]
```

```bash
planckphoton measure --energy "1e20 eV"
planckphoton measure --energy "1 E_P" --dispersion liv-linear
planckphoton sweep --from "1 eV" --to "1 E_P" --steps 50 --log
planckphoton compare --energy "1e18 GeV" --dispersion liv-quadratic
planckphoton plot --from "1 eV" --to "1 E_P" --output sweep.png
```

![Captured CLI session](assets/cli_demo.svg)

A few precomputed figures:

| Standard sweep | Standard vs LIV-linear |
| --- | --- |
| ![sweep](assets/sweep_standard.png) | ![compare](assets/compare_liv_linear.png) |

## Tests

```bash
pytest -q
```

## See also

- [HISTORY.md](HISTORY.md) — the physics history behind each constant,
  function, and dispersion model in the package.
