import math

import pytest

from planckphoton import dispersion as d
from planckphoton.constants import C, PLANCK_ENERGY_J


def test_standard_relations():
    e = 1e-10  # tiny energy
    r = d.standard(e)
    assert math.isclose(r.momentum, e / C, rel_tol=1e-15)
    assert math.isclose(r.group_velocity, C, rel_tol=1e-15)


@pytest.mark.parametrize("model_name", ["liv-linear", "liv-quadratic"])
def test_qg_converges_to_standard_at_low_energy(model_name):
    model = d.get(model_name)
    e = 1e-10  # 27 orders below E_P
    std = d.standard(e)
    qg = model(e, xi=1)
    assert math.isclose(qg.momentum, std.momentum, rel_tol=1e-12)
    assert math.isclose(qg.wavelength, std.wavelength, rel_tol=1e-12)
    assert math.isclose(qg.group_velocity, std.group_velocity, rel_tol=1e-12)


def test_liv_linear_subluminal_with_positive_xi():
    e = 0.1 * PLANCK_ENERGY_J
    r = d.liv_linear(e, xi=+1)
    assert r.group_velocity < C


def test_liv_linear_superluminal_with_negative_xi():
    e = 0.1 * PLANCK_ENERGY_J
    r = d.liv_linear(e, xi=-1)
    assert r.group_velocity > C


def test_get_rejects_unknown():
    with pytest.raises(ValueError):
        d.get("not-a-model")


def test_available_lists_three_models():
    assert set(d.available()) == {"standard", "liv-linear", "liv-quadratic"}
