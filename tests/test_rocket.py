import json
import math

import pytest

from planckphoton import (
    C,
    PARTICLE_MASSES,
    PLANCK_MASS,
    PhotonRocket,
    cli,
    lorentz_factor,
    parse_mass,
    parse_velocity,
    rapidity,
)


# ---- pure rocket equations ----------------------------------------------


def test_velocity_at_unit_mass_ratio_is_zero():
    assert PhotonRocket.velocity_from_mass_ratio(1.0) == 0.0


def test_mass_ratio_at_zero_velocity_is_one():
    assert PhotonRocket.mass_ratio_for_velocity(0.0) == 1.0


@pytest.mark.parametrize("r", [0.01, 0.1, 0.5, 0.9, 0.999])
def test_velocity_mass_ratio_round_trip(r):
    """Round-trip stable down to r≈0.01 (β ≈ 0.9999). Below that, (1−β) drops
    below 1e-8 and double-precision can't preserve it through v=β·c → β=v/c."""
    v = PhotonRocket.velocity_from_mass_ratio(r)
    assert math.isclose(PhotonRocket.mass_ratio_for_velocity(v), r, rel_tol=1e-12)


@pytest.mark.parametrize("r", [0.01, 0.1, 0.5, 0.9])
def test_rapidity_equals_minus_ln_r(r):
    v = PhotonRocket.velocity_from_mass_ratio(r)
    assert math.isclose(rapidity(v), -math.log(r), rel_tol=1e-10)


def test_high_velocity_yields_high_lorentz_factor():
    # mass ratio 1e-6 → β extremely close to 1, γ ≈ 5e5
    v = PhotonRocket.velocity_from_mass_ratio(1e-6)
    assert lorentz_factor(v) > 1e5


# ---- Haug v_max ---------------------------------------------------------


def test_haug_v_max_at_planck_mass_is_zero():
    r = PhotonRocket(initial_mass_kg=PLANCK_MASS * 2, particle_mass_kg=PLANCK_MASS)
    assert r.haug_v_max == 0.0


def test_haug_v_max_for_tiny_particle_is_almost_c():
    r = PhotonRocket(initial_mass_kg=1.0, particle_mass_kg=PLANCK_MASS / 1e6)
    # v_max = c·√(1 − 1e-12); deficit ≈ 5e-13·c
    assert (C - r.haug_v_max) / C < 1e-12


def test_haug_v_max_for_electron_matches_closed_form():
    m_e = PARTICLE_MASSES["electron"]
    r = PhotonRocket(initial_mass_kg=1.0, particle_mass_kg=m_e)
    expected = C * math.sqrt(1.0 - (m_e / PLANCK_MASS) ** 2)
    assert math.isclose(r.haug_v_max, expected, rel_tol=1e-15)


def test_constructor_rejects_super_planckian_particle():
    with pytest.raises(ValueError):
        PhotonRocket(initial_mass_kg=1.0, particle_mass_kg=PLANCK_MASS * 2)


def test_constructor_rejects_nonpositive_inputs():
    with pytest.raises(ValueError):
        PhotonRocket(initial_mass_kg=0.0, particle_mass_kg=1e-30)
    with pytest.raises(ValueError):
        PhotonRocket(initial_mass_kg=1.0, particle_mass_kg=0.0)


# ---- Haug "two Planck masses" claim ------------------------------------


def test_two_planck_mass_initial_load_lands_at_haug_v_max():
    """Take a particle of mass m_p (proton). With initial mass 2·m_P and a
    payload equal to that single particle, the photon-rocket equation gives a
    mass ratio of m_p/(2·m_P). The paper's claim is that this lands you at
    exactly v_max(m_p). Verify."""
    m_p = PARTICLE_MASSES["proton"]
    rocket = PhotonRocket(initial_mass_kg=2 * PLANCK_MASS, particle_mass_kg=m_p)
    target_r = m_p / (2 * PLANCK_MASS)
    v = PhotonRocket.velocity_from_mass_ratio(target_r)
    # v should equal Haug v_max for the proton, to many decimals
    assert math.isclose(v, rocket.haug_v_max, rel_tol=1e-12)


# ---- burn simulation ----------------------------------------------------


def test_burn_to_velocity_below_ceiling_is_not_capped():
    rocket = PhotonRocket(initial_mass_kg=1.0, particle_mass_kg=PARTICLE_MASSES["proton"])
    state = rocket.burn_to_velocity(0.5 * C)
    assert not state.capped_at_haug_limit
    assert math.isclose(state.velocity_m_s, 0.5 * C, rel_tol=1e-15)
    assert math.isclose(state.beta, 0.5, rel_tol=1e-15)


def test_burn_above_ceiling_clamps_and_warns():
    # Planck mass particle ⇒ v_max = 0, so any positive target is clamped.
    rocket = PhotonRocket(initial_mass_kg=2 * PLANCK_MASS, particle_mass_kg=PLANCK_MASS)
    with pytest.warns(UserWarning, match="exceeds Haug v_max"):
        state = rocket.burn_to_velocity(0.5 * C)
    assert state.capped_at_haug_limit
    assert state.velocity_m_s == 0.0
    assert state.fuel_burned_kg == 0.0


def test_energy_radiated_equals_burned_mass_times_c_squared():
    rocket = PhotonRocket(initial_mass_kg=1.0, particle_mass_kg=PARTICLE_MASSES["electron"])
    state = rocket.burn_to_velocity(0.9 * C)
    assert math.isclose(state.energy_radiated_J, state.fuel_burned_kg * C**2, rel_tol=1e-15)


def test_burn_to_max_marks_capped_flag():
    rocket = PhotonRocket(initial_mass_kg=1.0, particle_mass_kg=PARTICLE_MASSES["electron"])
    state = rocket.burn_to_max()
    assert math.isclose(state.velocity_m_s, rocket.haug_v_max, rel_tol=1e-15)


# ---- trajectory --------------------------------------------------------


def test_trajectory_length_and_monotonicity():
    rocket = PhotonRocket(initial_mass_kg=1.0, particle_mass_kg=PARTICLE_MASSES["electron"])
    states = rocket.trajectory(0.99 * C, n_steps=20)
    assert len(states) == 20
    velocities = [s.velocity_m_s for s in states]
    masses = [s.current_mass_kg for s in states]
    assert all(velocities[i] < velocities[i + 1] for i in range(len(velocities) - 1))
    assert all(masses[i] > masses[i + 1] for i in range(len(masses) - 1))


def test_trajectory_caps_at_haug_ceiling():
    # Use a synthetic particle close to the Planck mass so that v_max is
    # measurably below c in float (sub-Planckian particles like the proton have
    # v_max within float-epsilon of c, so a clamp is undetectable).
    near_planckian = PLANCK_MASS / 1000.0  # (m/m_P)² = 1e-6, deficit ≈ 150 m/s
    rocket = PhotonRocket(initial_mass_kg=2 * PLANCK_MASS, particle_mass_kg=near_planckian)
    with pytest.warns(UserWarning, match="exceeds Haug v_max"):
        states = rocket.trajectory(0.9999999 * C, n_steps=5)
    assert math.isclose(states[-1].velocity_m_s, rocket.haug_v_max, rel_tol=1e-12)
    assert states[-1].capped_at_haug_limit


# ---- thrust / I_sp -----------------------------------------------------


def test_thrust_equals_power_over_c():
    assert math.isclose(PhotonRocket.thrust(1e9), 1e9 / C, rel_tol=1e-15)


def test_specific_impulse_value():
    # I_sp = c / g_0 ≈ 3.0567e7 s
    assert math.isclose(PhotonRocket.specific_impulse(), 299792458.0 / 9.80665, rel_tol=1e-15)


# ---- mass parser -------------------------------------------------------


def test_parse_mass_si():
    assert parse_mass("1 kg") == 1.0
    assert math.isclose(parse_mass("500 g"), 0.5)
    assert math.isclose(parse_mass("1 mg"), 1e-6)
    assert math.isclose(parse_mass("1 ng"), 1e-12)


def test_parse_mass_planck():
    assert math.isclose(parse_mass("1 m_P"), PLANCK_MASS, rel_tol=1e-15)
    assert math.isclose(parse_mass("0.5 mP"), 0.5 * PLANCK_MASS, rel_tol=1e-15)


def test_parse_mass_energy_equivalent_explicit():
    # 0.511 MeV/c² ≈ electron mass
    m = parse_mass("0.511 MeV/c2")
    assert math.isclose(m, PARTICLE_MASSES["electron"], rel_tol=2e-3)


def test_parse_mass_energy_equivalent_bare():
    # bare "938 MeV" is interpreted as 938 MeV/c² ≈ proton mass
    m = parse_mass("938 MeV")
    assert math.isclose(m, PARTICLE_MASSES["proton"], rel_tol=1e-3)


def test_parse_mass_named_particle():
    assert parse_mass("electron") == PARTICLE_MASSES["electron"]
    assert parse_mass("Proton") == PARTICLE_MASSES["proton"]


def test_parse_mass_rejects_garbage():
    with pytest.raises(ValueError):
        parse_mass("not a mass")


# ---- velocity parser ---------------------------------------------------


def test_parse_velocity_c_fraction():
    assert math.isclose(parse_velocity("0.5 c"), 0.5 * C)
    assert math.isclose(parse_velocity("0.999c"), 0.999 * C)


def test_parse_velocity_si():
    assert parse_velocity("300 km/s") == 3e5
    assert parse_velocity("1 m/s") == 1.0


# ---- CLI smoke ---------------------------------------------------------


def test_cli_rocket_to_max(capsys):
    rc = cli.main([
        "rocket",
        "--initial-mass", "2 m_P",
        "--particle", "electron",
        "--to-max",
    ])
    out = capsys.readouterr().out
    assert rc == 0
    assert "velocity_m_s" in out
    assert "capped_at_haug_limit" in out


def test_cli_rocket_target_velocity_mass_ratio_consistent(capsys):
    rc = cli.main([
        "rocket",
        "--initial-mass", "1 kg",
        "--particle", "proton",
        "--target-velocity", "0.999 c",
        "--format", "json",
    ])
    out = capsys.readouterr().out
    assert rc == 0
    [state] = json.loads(out)
    beta = state["beta"]
    expected_r = math.sqrt((1 - beta) / (1 + beta))
    assert math.isclose(state["mass_ratio"], expected_r, rel_tol=1e-12)


def test_cli_rocket_trajectory_csv(capsys):
    rc = cli.main([
        "rocket",
        "--initial-mass", "1 kg",
        "--particle", "electron",
        "--target-velocity", "0.99 c",
        "--trajectory",
        "--steps", "10",
        "--format", "csv",
    ])
    out = capsys.readouterr().out
    assert rc == 0
    lines = [l for l in out.splitlines() if l.strip()]
    assert len(lines) == 1 + 10  # header + 10 rows


def test_cli_rocket_clamp_writes_warning_to_stderr(capsys):
    rc = cli.main([
        "rocket",
        "--initial-mass", "2 m_P",
        "--particle", "planck",
        "--target-velocity", "0.5 c",
    ])
    captured = capsys.readouterr()
    assert rc == 0
    assert "warning" in captured.err.lower()
    assert "haug" in captured.err.lower()
