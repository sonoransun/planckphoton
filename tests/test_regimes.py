import pytest

from planckphoton import regimes
from planckphoton.constants import E_CHARGE, PLANCK_ENERGY_J
from planckphoton.regimes import Regime


@pytest.mark.parametrize(
    "energy_eV, expected",
    [
        (1e-6, Regime.RADIO),
        (1e-2, Regime.MICROWAVE),
        (2.5, Regime.OPTICAL),         # 500 nm visible
        (1e4, Regime.XRAY),
        (1e7, Regime.GAMMA),
        (1e10, Regime.VHE),
        (1e15, Regime.UHE),            # below GZK
        (5e18, Regime.UHE),            # below UHE upper bound of 1e19 eV
        (1e20, Regime.TRANS_GZK),      # above UHE upper bound, well below Planck
    ],
)
def test_classify_low_energy_bands(energy_eV, expected):
    assert regimes.classify(energy_eV * E_CHARGE) == expected


def test_trans_planckian_boundary_inclusive():
    assert regimes.classify(PLANCK_ENERGY_J) == Regime.TRANS_PLANCKIAN
    assert regimes.classify(PLANCK_ENERGY_J * 2) == Regime.TRANS_PLANCKIAN


def test_trans_planckian_flag():
    assert not regimes.is_trans_planckian(PLANCK_ENERGY_J * 0.999)
    assert regimes.is_trans_planckian(PLANCK_ENERGY_J)


def test_quantum_gravity_relevance_threshold():
    assert not regimes.is_quantum_gravity_relevant(PLANCK_ENERGY_J * 1e-7)
    assert regimes.is_quantum_gravity_relevant(PLANCK_ENERGY_J * 1e-6)


def test_planck_scale_band():
    # between 1% and 100% of E_P
    assert regimes.classify(0.5 * PLANCK_ENERGY_J) == Regime.PLANCK_SCALE


def test_negative_energy_rejected():
    with pytest.raises(ValueError):
        regimes.classify(-1.0)
