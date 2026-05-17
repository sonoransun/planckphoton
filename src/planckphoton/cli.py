"""Command-line interface for the Planck Photon engine."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from typing import Sequence

from planckphoton import dispersion as _dispersion
from planckphoton import units
from planckphoton.engine import Engine
from planckphoton.photon import Photon


def _add_dispersion_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--dispersion",
        choices=_dispersion.available(),
        default="standard",
        help="dispersion model to apply (default: standard)",
    )
    parser.add_argument(
        "--xi",
        type=int,
        choices=(-1, 1),
        default=1,
        help="sign of the QG correction (default: +1, subluminal)",
    )


def _format_measure(m) -> str:
    d = m.to_dict()
    width = max(len(k) for k in d)
    lines = []
    for k, v in d.items():
        if isinstance(v, float):
            lines.append(f"  {k:<{width}}  {v:.10g}")
        else:
            lines.append(f"  {k:<{width}}  {v}")
    return "Photon measurement\n" + "\n".join(lines)


def _cmd_measure(args: argparse.Namespace) -> int:
    photon = Photon.from_string(args.energy)
    engine = Engine(dispersion=args.dispersion, xi=args.xi)
    m = engine.measure(photon)
    print(_format_measure(m))
    return 0


def _cmd_sweep(args: argparse.Namespace) -> int:
    e_min = units.parse_energy(args.energy_from)
    e_max = units.parse_energy(args.energy_to)
    engine = Engine(dispersion=args.dispersion, xi=args.xi)
    sweep = engine.sweep(e_min, e_max, n=args.steps, log=args.log)

    rows = [m.to_dict() for m in sweep]
    if args.format == "json":
        print(json.dumps(rows, indent=2))
    elif args.format == "csv":
        writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    else:
        header = f"{'energy_eV':>14} {'wavelength_m':>14} {'momentum':>14} {'v_g/c':>14} {'regime':>14}"
        print(header)
        for row in rows:
            print(
                f"{row['energy_eV']:>14.4e} "
                f"{row['wavelength_m']:>14.4e} "
                f"{row['momentum_kg_m_s']:>14.4e} "
                f"{row['group_velocity_m_s'] / 299792458.0:>14.6f} "
                f"{row['regime']:>14}"
            )
    return 0


def _cmd_compare(args: argparse.Namespace) -> int:
    photon = Photon.from_string(args.energy)
    engine = Engine(dispersion=args.dispersion, xi=args.xi)
    result = engine.compare(photon)
    print(json.dumps(result, indent=2, default=str))
    return 0


def _cmd_plot(args: argparse.Namespace) -> int:
    try:
        from planckphoton import plotting
    except ImportError as e:
        print(f"plot subcommand requires matplotlib: {e}", file=sys.stderr)
        return 2

    e_min = units.parse_energy(args.energy_from)
    e_max = units.parse_energy(args.energy_to)
    engine = Engine(dispersion=args.dispersion, xi=args.xi)

    if args.compare:
        fig = plotting.plot_compare(engine, e_min, e_max, n=args.steps)
    else:
        sweep = engine.sweep(e_min, e_max, n=args.steps, log=True)
        fig = plotting.plot_sweep(sweep)

    fig.savefig(args.output, dpi=120)
    print(f"wrote {args.output}")
    return 0


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="planckphoton",
        description="Characterize a single photon at extreme — up to Planck — energies.",
    )
    sub = p.add_subparsers(dest="command", required=True)

    pm = sub.add_parser("measure", help="characterize a single photon")
    pm.add_argument("--energy", required=True, help='energy spec, e.g. "1e20 eV", "500 nm", "1 E_P"')
    _add_dispersion_arg(pm)
    pm.set_defaults(func=_cmd_measure)

    ps = sub.add_parser("sweep", help="sweep across an energy range")
    ps.add_argument("--from", dest="energy_from", required=True, help='lower energy, e.g. "1 eV"')
    ps.add_argument("--to", dest="energy_to", required=True, help='upper energy, e.g. "1 E_P"')
    ps.add_argument("--steps", type=int, default=50)
    ps.add_argument("--log", action=argparse.BooleanOptionalAction, default=True)
    ps.add_argument("--format", choices=("table", "json", "csv"), default="table")
    _add_dispersion_arg(ps)
    ps.set_defaults(func=_cmd_sweep)

    pc = sub.add_parser("compare", help="compare standard vs a QG dispersion at one energy")
    pc.add_argument("--energy", required=True)
    _add_dispersion_arg(pc)
    pc.set_defaults(func=_cmd_compare)

    pp = sub.add_parser("plot", help="render a sweep plot to a file")
    pp.add_argument("--from", dest="energy_from", required=True)
    pp.add_argument("--to", dest="energy_to", required=True)
    pp.add_argument("--steps", type=int, default=200)
    pp.add_argument("--output", required=True, help="path to write the PNG/PDF")
    pp.add_argument("--compare", action="store_true", help="overlay standard vs the chosen dispersion")
    _add_dispersion_arg(pp)
    pp.set_defaults(func=_cmd_plot)

    return p


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
