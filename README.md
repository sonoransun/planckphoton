# Planck Photon

Measuring the maximum energy mass attainable for a single photon nearing cosmic ray energies in a solitary energy wave.

## What it does

`planckphoton` is a small Python engine that takes a single photon — specified by energy, frequency, or wavelength — and reports the full set of derived physical characteristics across the entire observable energy range, from radio waves up to and beyond the Planck energy (E_P ≈ 1.22 × 10¹⁹ GeV).

It supports two physics modes:

- **Standard** special-relativistic / quantum-mechanical relations: `E = hν`, `p = E/c`, `λ = hc/E`, relativistic mass-equivalent `E/c²`.
- **Quantum-gravity-corrected** dispersion relations near the Planck scale — both linear (`E² ≈ p²c² (1 + ξ·E/E_P)`) and quadratic (`E² ≈ p²c² (1 + ξ·(E/E_P)²)`) modifications, à la Amelino-Camelia.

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
print(eng.compare(Photon.from_string("1 E_P")))
```

## CLI

```bash
planckphoton measure --energy "1e20 eV"
planckphoton measure --energy "1 E_P" --dispersion liv-linear
planckphoton sweep --from "1 eV" --to "1 E_P" --steps 50 --log
planckphoton compare --energy "1e18 GeV" --dispersion liv-quadratic
planckphoton plot --from "1 eV" --to "1 E_P" --output sweep.png
```

## Tests

```bash
pytest -q
```
