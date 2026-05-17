import math

import pytest

from planckphoton import Photon, Regime


def test_500_nm_photon_energy():
    p = Photon.from_wavelength(500e-9)
    assert math.isclose(p.energy_eV, 2.4796, rel_tol=1e-3)
    assert p.regime == Regime.OPTICAL


def test_1_eV_photon_wavelength_round_trip():
    p = Photon.from_energy(1.0, "eV")
    # E[eV] * λ[nm] = hc/e ≈ 1239.841984 eV·nm
    assert math.isclose(p.wavelength_m * 1e9, 1239.841984, rel_tol=1e-4)


def test_from_string_round_trip():
    p = Photon.from_string("1e20 eV")
    assert math.isclose(p.energy_eV, 1e20, rel_tol=1e-12)


def test_planck_energy_photon_flagged_trans_planckian():
    p = Photon.from_string("1 E_P")
    assert p.is_trans_planckian
    assert p.regime == Regime.TRANS_PLANCKIAN
    assert math.isclose(p.energy_in_planck_units, 1.0, rel_tol=1e-12)


def test_frequency_construction():
    p = Photon.from_frequency(1e15)
    assert math.isclose(p.frequency_Hz, 1e15, rel_tol=1e-12)


def test_relativistic_mass_equivalence():
    p = Photon.from_string("1 GeV")
    # 1 GeV/c^2 ≈ 1.783e-27 kg
    assert math.isclose(p.relativistic_mass_kg, 1.7826619e-27, rel_tol=1e-4)


def test_photon_rejects_nonpositive_energy():
    with pytest.raises(ValueError):
        Photon(energy_J=0.0)
    with pytest.raises(ValueError):
        Photon(energy_J=-1.0)


def test_repr_contains_regime():
    p = Photon.from_string("1e18 eV")
    assert "uhe" in repr(p).lower()
