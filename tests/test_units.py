import math

import pytest

from planckphoton import constants as c
from planckphoton import units


def test_parse_joule():
    assert units.parse_energy("3.14 J") == 3.14


def test_parse_ev_and_prefixes():
    assert math.isclose(units.parse_energy("1 eV"), c.E_CHARGE)
    assert math.isclose(units.parse_energy("1 keV"), 1e3 * c.E_CHARGE)
    assert math.isclose(units.parse_energy("1 GeV"), 1e9 * c.E_CHARGE)
    assert math.isclose(units.parse_energy("1e20 eV"), 1e20 * c.E_CHARGE)


def test_parse_planck_units():
    assert math.isclose(units.parse_energy("1 E_P"), c.PLANCK_ENERGY_J)
    assert math.isclose(units.parse_energy("0.5 Ep"), 0.5 * c.PLANCK_ENERGY_J)


def test_parse_wavelength_round_trip():
    e = units.parse_energy("500 nm")
    # E·λ = h·c
    assert math.isclose(e * 500e-9, c.H * c.C, rel_tol=1e-12)


def test_parse_frequency():
    e = units.parse_energy("1.5 THz")
    assert math.isclose(e, c.H * 1.5e12, rel_tol=1e-12)


@pytest.mark.parametrize("bad", ["", "abc", "5 xyz", "1 zV"])
def test_parse_rejects_bad(bad):
    with pytest.raises((ValueError, TypeError)):
        units.parse_energy(bad)


def test_to_and_from_planck_energy_round_trip():
    j = 1.23e8
    assert math.isclose(units.from_planck_energy(units.to_planck_energy(j)), j, rel_tol=1e-15)
