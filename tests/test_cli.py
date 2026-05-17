import json

import pytest

from planckphoton import cli


def test_measure_outputs_regime(capsys):
    rc = cli.main(["measure", "--energy", "1e18 eV"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "uhe" in out
    assert "energy_eV" in out


def test_measure_with_liv_linear(capsys):
    # 0.5 E_P keeps the leading-order linear correction in its valid range
    rc = cli.main(["measure", "--energy", "0.5 E_P", "--dispersion", "liv-linear"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "liv-linear" in out
    assert "planck-scale" in out


def test_sweep_table_format(capsys):
    rc = cli.main([
        "sweep",
        "--from", "1 eV",
        "--to", "1 keV",
        "--steps", "5",
    ])
    out = capsys.readouterr().out
    assert rc == 0
    lines = [l for l in out.splitlines() if l.strip()]
    # 1 header + 5 rows
    assert len(lines) == 6


def test_sweep_json_format(capsys):
    rc = cli.main([
        "sweep",
        "--from", "1 eV",
        "--to", "1 keV",
        "--steps", "3",
        "--format", "json",
    ])
    out = capsys.readouterr().out
    assert rc == 0
    parsed = json.loads(out)
    assert len(parsed) == 3
    assert "wavelength_m" in parsed[0]


def test_compare_outputs_deviations(capsys):
    rc = cli.main(["compare", "--energy", "1e18 GeV", "--dispersion", "liv-linear"])
    out = capsys.readouterr().out
    assert rc == 0
    parsed = json.loads(out)
    assert "deviations" in parsed
    assert "delta_p_over_p" in parsed["deviations"]


def test_unknown_subcommand_errors(capsys):
    with pytest.raises(SystemExit):
        cli.main(["wat"])


def test_plot_subcommand_writes_file(tmp_path, capsys):
    out_path = tmp_path / "sweep.png"
    rc = cli.main([
        "plot",
        "--from", "1 eV",
        "--to", "1 GeV",
        "--steps", "20",
        "--output", str(out_path),
    ])
    assert rc == 0
    assert out_path.exists() and out_path.stat().st_size > 0
