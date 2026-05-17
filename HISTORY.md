# History

`planckphoton` is small, but every relation it computes traces back to a specific
moment in physics. This page is the narrative behind the code — what each
constant, function, and dispersion model is doing there.

```mermaid
timeline
    title From light quanta to Planck-scale dispersion
    1900 : Planck quantization — E = hν
    1905 : Einstein photoelectric effect — light as particle
    1923 : Compton scattering — p = E/c for the photon
    1947 : QED radiative corrections (Lamb, Bethe)
    1966 : Greisen / Zatsepin–Kuzmin — GZK cutoff ≈ 5×10¹⁹ eV
    1998 : Amelino-Camelia — leading-order LIV dispersion near E_P
    2009 : Fermi GBM / GRB 090510 — linear-LIV constraint at sub-Planck level
```

## 1900 — Planck quantization

Max Planck fits the blackbody spectrum by quantizing radiation: `E = hν`.
That single relation is the constructor at
[`Photon.from_frequency`](src/planckphoton/photon.py) and the inverse of
`Photon.frequency_Hz`. Joule's constant `h` lives in
[`constants.H`](src/planckphoton/constants.py), sourced from
`scipy.constants` so it tracks the latest CODATA value.

## 1905 — Einstein, photons as particles

Einstein's photoelectric paper turns Planck's bookkeeping device into a real
quantum of light. Conceptually this is why `Photon` is a single object with a
definite energy, not a field amplitude.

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

## Where this leaves the engine

The package is a small calculator, not a theory. It exists so that:

1. Any photon energy from radio to trans-Planckian gets the same uniform
   set of derived quantities ([`Engine.measure`](src/planckphoton/engine.py)).
2. A sweep across that range is one call ([`Engine.sweep`](src/planckphoton/engine.py)).
3. The deviation between standard SR and a chosen QG phenomenology is
   one call ([`Engine.compare`](src/planckphoton/engine.py)).

The history above is why the third call exists at all.
