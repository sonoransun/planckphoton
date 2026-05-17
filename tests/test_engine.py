import math

import numpy as np

from planckphoton import Engine, Photon
from planckphoton.constants import C, E_CHARGE, PLANCK_ENERGY_J


def test_measure_standard_returns_p_equals_e_over_c():
    e = Engine(dispersion="standard")
    p = Photon.from_string("1 eV")
    m = e.measure(p)
    assert math.isclose(m.momentum_kg_m_s, p.energy_J / C, rel_tol=1e-15)
    assert math.isclose(m.group_velocity_m_s, C, rel_tol=1e-15)


def test_compare_negligible_at_low_energy():
    e = Engine(dispersion="liv-linear")
    p = Photon.from_string("1 eV")
    r = e.compare(p)
    assert abs(r["deviations"]["delta_p_over_p"]) < 1e-20
    assert abs(r["deviations"]["delta_vg_over_c"]) < 1e-20


def test_compare_deviation_grows_with_energy():
    e = Engine(dispersion="liv-linear")
    devs = []
    for energy_str in ("1 GeV", "1 PeV", "1e18 eV"):
        d = e.compare(Photon.from_string(energy_str))
        devs.append(abs(d["deviations"]["delta_p_over_p"]))
    assert devs[0] < devs[1] < devs[2]


def test_sweep_returns_strictly_increasing_energies():
    e = Engine()
    s = e.sweep(1.0 * E_CHARGE, 1e10 * E_CHARGE, n=25)
    assert len(s) == 25
    assert np.all(np.diff(s.energy_J) > 0)


def test_sweep_iteration_yields_measurements():
    e = Engine()
    s = e.sweep(1.0 * E_CHARGE, 1e6 * E_CHARGE, n=4)
    measurements = list(s)
    assert len(measurements) == 4
    assert all(m.dispersion_model == "standard" for m in measurements)


def test_sweep_planck_ratio_spans_expected_range():
    e = Engine()
    s = e.sweep(1e-3 * E_CHARGE, PLANCK_ENERGY_J, n=10)
    assert s.planck_ratio[0] < 1e-20
    assert math.isclose(s.planck_ratio[-1], 1.0, rel_tol=1e-12)


def test_engine_rejects_unknown_dispersion():
    import pytest

    with pytest.raises(ValueError):
        Engine(dispersion="nope")


def test_engine_rejects_bad_xi():
    import pytest

    with pytest.raises(ValueError):
        Engine(xi=0)
