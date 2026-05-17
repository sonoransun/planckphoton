import math

from planckphoton import constants as c


def test_planck_energy_value():
    assert math.isclose(c.PLANCK_ENERGY_J, 1.9561e9, rel_tol=1e-3)


def test_planck_energy_in_ev_near_known_value():
    # E_P ≈ 1.22e19 GeV = 1.22e28 eV
    assert math.isclose(c.PLANCK_ENERGY_EV, 1.22e28, rel_tol=2e-2)


def test_planck_length():
    assert math.isclose(c.PLANCK_LENGTH, 1.616255e-35, rel_tol=1e-3)


def test_planck_time():
    assert math.isclose(c.PLANCK_TIME, 5.391247e-44, rel_tol=1e-3)


def test_planck_mass():
    assert math.isclose(c.PLANCK_MASS, 2.176434e-8, rel_tol=1e-3)


def test_constants_are_positive():
    for name in ("C", "H", "HBAR", "G", "E_CHARGE", "K_B"):
        assert getattr(c, name) > 0, name
