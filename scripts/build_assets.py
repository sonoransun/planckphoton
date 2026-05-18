"""Regenerate everything in assets/ from the live package code.

Run from the repo root:
    python scripts/build_assets.py

Produces:
    assets/sweep_dispersion.svg   — animated SVG, v_g/c vs energy for standard vs liv-linear
    assets/cli_demo.svg           — animated SVG of a captured CLI session
    assets/sweep_standard.png     — three-panel sweep figure
    assets/compare_liv_linear.png — standard vs liv-linear overlay
    assets/regime_ladder.mmd      — canonical mermaid for the regime ladder (mirrored in README.md)
    assets/rocket_trajectory.png  — three-panel β / γ / mass-ratio for an electron rocket burn
    assets/haug_vmax_curve.svg    — log-x curve of Haug v_max/c versus m / m_P
    assets/relativistic_beaming.svg — polar plot of the headlight effect for several β

All assets are reproducible; rerunning the script should leave git clean.
"""

from __future__ import annotations

import contextlib
import io
import math
import sys
from html import escape
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from planckphoton import cli  # noqa: E402
from planckphoton.constants import C, E_CHARGE, PLANCK_ENERGY_J, PLANCK_MASS  # noqa: E402
from planckphoton.engine import Engine  # noqa: E402
from planckphoton.photon import Photon  # noqa: E402
from planckphoton.regimes import _BOUNDARIES, Regime  # noqa: E402
from planckphoton.rocket import PARTICLE_MASSES, PhotonRocket  # noqa: E402

ASSETS = REPO_ROOT / "assets"


# ---------------------------------------------------------------------------
# Animated SVG #1: dispersion sweep
# ---------------------------------------------------------------------------


def build_sweep_dispersion_svg(path: Path) -> None:
    """A static log-x plot of v_g/c, with two animated markers tracing the
    standard (constant 1) and LIV-linear (dipping below 1 near E_P) curves."""
    e_min = 1e12 * E_CHARGE          # 1 TeV
    e_max = 0.9 * PLANCK_ENERGY_J    # stay safely below the LIV-linear pole
    n = 80
    energies = np.logspace(np.log10(e_min), np.log10(e_max), n)

    eng_std = Engine("standard")
    eng_liv = Engine("liv-linear")
    std_vg = np.array([eng_std.measure(Photon(energy_J=float(e))).group_velocity_m_s for e in energies]) / C
    liv_vg = np.array([eng_liv.measure(Photon(energy_J=float(e))).group_velocity_m_s for e in energies]) / C

    W, H = 760, 380
    pad_l, pad_r, pad_t, pad_b = 80, 30, 50, 50
    plot_w = W - pad_l - pad_r
    plot_h = H - pad_t - pad_b

    log_e = np.log10(energies / PLANCK_ENERGY_J)
    x_min, x_max = float(log_e.min()), float(log_e.max())
    y_min = float(min(liv_vg.min(), 0.0))
    y_max = 1.02

    def xpos(le: float) -> float:
        return pad_l + (le - x_min) / (x_max - x_min) * plot_w

    def ypos(v: float) -> float:
        return pad_t + (1.0 - (v - y_min) / (y_max - y_min)) * plot_h

    std_poly = " ".join(f"{xpos(le):.2f},{ypos(v):.3f}" for le, v in zip(log_e, std_vg))
    liv_poly = " ".join(f"{xpos(le):.2f},{ypos(v):.3f}" for le, v in zip(log_e, liv_vg))

    cx_vals = ";".join(f"{xpos(le):.2f}" for le in log_e)
    std_cy = ";".join(f"{ypos(v):.3f}" for v in std_vg)
    liv_cy = ";".join(f"{ypos(v):.3f}" for v in liv_vg)

    grid_lines = []
    for le in (-12, -9, -6, -3, 0):
        if x_min <= le <= x_max:
            x = xpos(le)
            grid_lines.append(
                f'<line x1="{x:.1f}" y1="{pad_t}" x2="{x:.1f}" y2="{H - pad_b}" '
                f'stroke="#30363d" stroke-width="0.5"/>'
            )
            grid_lines.append(
                f'<text x="{x:.1f}" y="{H - pad_b + 16}" fill="#8b949e" font-size="11" '
                f'text-anchor="middle">10^{le}</text>'
            )
    for v in (0.0, 0.25, 0.5, 0.75, 1.0):
        if y_min <= v <= y_max:
            y = ypos(v)
            grid_lines.append(
                f'<line x1="{pad_l}" y1="{y:.1f}" x2="{W - pad_r}" y2="{y:.1f}" '
                f'stroke="#30363d" stroke-width="0.5"/>'
            )
            grid_lines.append(
                f'<text x="{pad_l - 8}" y="{y + 4:.1f}" fill="#8b949e" font-size="11" '
                f'text-anchor="end">{v:.2f}</text>'
            )

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="ui-monospace, SFMono-Regular, monospace">
  <rect width="100%" height="100%" fill="#0d1117"/>
  <text x="{W / 2}" y="26" fill="#c9d1d9" font-size="15" text-anchor="middle">
    Group velocity v_g / c as energy approaches the Planck scale
  </text>
  <text x="{W / 2}" y="{H - 14}" fill="#8b949e" font-size="12" text-anchor="middle">
    log₁₀(E / E_P)
  </text>
  <g transform="translate(20 {H / 2}) rotate(-90)">
    <text fill="#8b949e" font-size="12" text-anchor="middle">v_g / c</text>
  </g>
  {''.join(grid_lines)}
  <polyline points="{std_poly}" fill="none" stroke="#58a6ff" stroke-width="1.8"/>
  <polyline points="{liv_poly}" fill="none" stroke="#f85149" stroke-width="1.8" stroke-dasharray="5,3"/>
  <circle r="6" fill="#58a6ff" stroke="#0d1117" stroke-width="1">
    <animate attributeName="cx" values="{cx_vals}" dur="8s" repeatCount="indefinite"/>
    <animate attributeName="cy" values="{std_cy}" dur="8s" repeatCount="indefinite"/>
  </circle>
  <circle r="6" fill="#f85149" stroke="#0d1117" stroke-width="1">
    <animate attributeName="cx" values="{cx_vals}" dur="8s" repeatCount="indefinite"/>
    <animate attributeName="cy" values="{liv_cy}" dur="8s" repeatCount="indefinite"/>
  </circle>
  <g font-size="12">
    <rect x="{W - pad_r - 180}" y="{pad_t + 8}" width="170" height="44"
          fill="#161b22" stroke="#30363d" rx="4"/>
    <circle cx="{W - pad_r - 168}" cy="{pad_t + 22}" r="4" fill="#58a6ff"/>
    <text x="{W - pad_r - 158}" y="{pad_t + 26}" fill="#c9d1d9">standard  (v_g = c)</text>
    <circle cx="{W - pad_r - 168}" cy="{pad_t + 40}" r="4" fill="#f85149"/>
    <text x="{W - pad_r - 158}" y="{pad_t + 44}" fill="#c9d1d9">liv-linear (ξ = +1)</text>
  </g>
</svg>
"""
    path.write_text(svg)


# ---------------------------------------------------------------------------
# Animated SVG #2: CLI demo
# ---------------------------------------------------------------------------


CLI_COMMANDS: list[list[str]] = [
    ["measure", "--energy", "1e18 eV"],
    ["sweep", "--from", "1 eV", "--to", "1 GeV", "--steps", "4"],
    ["compare", "--energy", "0.5 E_P", "--dispersion", "liv-quadratic"],
    ["rocket", "--initial-mass", "1 kg", "--particle", "proton", "--target-velocity", "0.99 c"],
]


def _run_cli(argv: list[str]) -> str:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cli.main(argv)
    return buf.getvalue().rstrip("\n")


def build_cli_demo_svg(path: Path) -> None:
    """A terminal-styled SVG with the real captured output of three CLI
    invocations, revealed line-by-line on a repeating loop."""
    sessions: list[tuple[str, list[str]]] = []
    for argv in CLI_COMMANDS:
        prompt = "$ planckphoton " + " ".join(_q(a) for a in argv)
        output = _run_cli(argv)
        lines = output.splitlines()
        if len(lines) > 12:                            # keep the SVG small
            lines = lines[:11] + [f"... ({len(lines) - 11} more lines)"]
        sessions.append((prompt, lines))

    line_h = 16
    pad_x, pad_t = 20, 36
    all_lines: list[tuple[str, str]] = []              # (text, css_class)
    for prompt, output_lines in sessions:
        all_lines.append((prompt, "prompt"))
        for ln in output_lines:
            all_lines.append((ln, "out"))
        all_lines.append(("", "out"))                  # blank separator

    W = 820
    H = pad_t + line_h * len(all_lines) + 20

    # Reveal schedule: 0.25 s per line, 1.5 s pause before loop, total dur
    per_line = 0.25
    pause = 1.5
    total = per_line * len(all_lines) + pause

    text_els = []
    for i, (txt, cls) in enumerate(all_lines):
        y = pad_t + i * line_h
        reveal_t = i * per_line
        # opacity: 0 until reveal, 1 after, hold through end of cycle
        kt0 = max(0.0, (reveal_t - 0.01) / total)
        kt1 = min(1.0, reveal_t / total)
        fill = {"prompt": "#7ee787", "out": "#c9d1d9"}[cls]
        text_els.append(
            f'  <text x="{pad_x}" y="{y}" fill="{fill}" opacity="0">'
            f'{escape(txt) or " "}'
            f'<animate attributeName="opacity" '
            f'values="0;0;1;1;0" keyTimes="0;{kt0:.4f};{kt1:.4f};0.97;1" '
            f'dur="{total:.2f}s" repeatCount="indefinite"/>'
            f'</text>'
        )

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"
     font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="13">
  <rect width="100%" height="100%" fill="#0d1117" rx="8"/>
  <g>
    <circle cx="18" cy="18" r="6" fill="#ff5f56"/>
    <circle cx="38" cy="18" r="6" fill="#ffbd2e"/>
    <circle cx="58" cy="18" r="6" fill="#27c93f"/>
    <text x="{W / 2}" y="22" fill="#8b949e" font-size="11" text-anchor="middle">
      planckphoton — interactive session
    </text>
  </g>
{chr(10).join(text_els)}
</svg>
"""
    path.write_text(svg)


def _q(arg: str) -> str:
    return f'"{arg}"' if any(c.isspace() for c in arg) else arg


# ---------------------------------------------------------------------------
# Static PNGs
# ---------------------------------------------------------------------------


def build_static_pngs(sweep_path: Path, compare_path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    from planckphoton import plotting

    eng = Engine("standard")
    sweep = eng.sweep(1.0 * E_CHARGE, 1e20 * E_CHARGE, n=200, log=True)
    fig = plotting.plot_sweep(sweep)
    fig.savefig(sweep_path, dpi=120)

    eng_liv = Engine("liv-linear")
    fig2 = plotting.plot_compare(eng_liv, 1e6 * E_CHARGE, 0.5 * PLANCK_ENERGY_J, n=200)
    fig2.savefig(compare_path, dpi=120)

    import matplotlib.pyplot as plt

    plt.close("all")


# ---------------------------------------------------------------------------
# Photon-rocket trajectory PNG
# ---------------------------------------------------------------------------


def build_rocket_trajectory_png(path: Path) -> None:
    """Three-panel figure: β, γ, mass ratio across an electron rocket's burn.

    The simulator discretises in equal rapidity steps, so γ rises roughly
    exponentially and the mass ratio falls exponentially with step number.
    The Haug ceiling for an electron sits within float-epsilon of c, so the
    final step's `capped_at_haug_limit` is reported in the title.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rocket = PhotonRocket.from_strings(initial_mass="1 kg", particle="electron")
    states = rocket.trajectory(target_v_m_s=0.9999 * C, n_steps=50)

    steps = np.arange(1, len(states) + 1)
    beta = np.array([s.beta for s in states])
    gamma = np.array([s.lorentz_factor for s in states])
    ratio = np.array([s.mass_ratio for s in states])

    fig, axes = plt.subplots(3, 1, figsize=(8, 9), sharex=True)

    axes[0].plot(steps, beta, marker="o", ms=3, lw=1.2, color="#58a6ff")
    axes[0].axhline(1.0, color="grey", ls=":", lw=0.8, label="c")
    axes[0].set_ylabel("β = v/c")
    axes[0].set_ylim(0, 1.05)
    axes[0].grid(True, ls=":", alpha=0.5)
    axes[0].legend(loc="lower right", fontsize="small")

    axes[1].plot(steps, gamma, marker="o", ms=3, lw=1.2, color="#f85149")
    axes[1].set_yscale("log")
    axes[1].set_ylabel("γ = 1/√(1−β²)")
    axes[1].grid(True, which="both", ls=":", alpha=0.5)

    axes[2].plot(steps, ratio, marker="o", ms=3, lw=1.2, color="#7ee787")
    axes[2].set_yscale("log")
    axes[2].set_ylabel("mass ratio m_f / m₀")
    axes[2].set_xlabel("step (equal Δη)")
    axes[2].grid(True, which="both", ls=":", alpha=0.5)

    capped = " (clamped at Haug v_max)" if states[-1].capped_at_haug_limit else ""
    fig.suptitle(
        f"1 kg electron rocket → 0.9999 c in 50 equal-rapidity steps{capped}",
        fontsize=12,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(path, dpi=120)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Haug v_max curve (pure-SVG, no matplotlib dependency)
# ---------------------------------------------------------------------------


def build_haug_vmax_curve_svg(path: Path) -> None:
    """log-x curve of v_max/c versus m/m_P with labelled named-particle dots."""
    n = 200
    log_lo, log_hi = -8.0, 0.0  # m/m_P range from 1e-8 to 1
    log_ratios = np.linspace(log_lo, log_hi, n)
    ratios = np.power(10.0, log_ratios)
    vmax_over_c = np.sqrt(np.clip(1.0 - ratios * ratios, 0.0, 1.0))

    W, H = 760, 380
    pad_l, pad_r, pad_t, pad_b = 80, 30, 50, 50
    plot_w = W - pad_l - pad_r
    plot_h = H - pad_t - pad_b

    x_min, x_max = log_lo, log_hi
    y_min, y_max = 0.0, 1.05

    def xpos(le: float) -> float:
        return pad_l + (le - x_min) / (x_max - x_min) * plot_w

    def ypos(v: float) -> float:
        return pad_t + (1.0 - (v - y_min) / (y_max - y_min)) * plot_h

    curve = " ".join(f"{xpos(le):.2f},{ypos(v):.3f}" for le, v in zip(log_ratios, vmax_over_c))

    # Grid + axes
    grid_lines = []
    for le in (-8, -6, -4, -2, 0):
        if x_min <= le <= x_max:
            x = xpos(le)
            grid_lines.append(
                f'<line x1="{x:.1f}" y1="{pad_t}" x2="{x:.1f}" y2="{H - pad_b}" '
                f'stroke="#30363d" stroke-width="0.5"/>'
            )
            grid_lines.append(
                f'<text x="{x:.1f}" y="{H - pad_b + 16}" fill="#8b949e" font-size="11" '
                f'text-anchor="middle">10^{le}</text>'
            )
    for v in (0.0, 0.25, 0.5, 0.75, 1.0):
        if y_min <= v <= y_max:
            y = ypos(v)
            grid_lines.append(
                f'<line x1="{pad_l}" y1="{y:.1f}" x2="{W - pad_r}" y2="{y:.1f}" '
                f'stroke="#30363d" stroke-width="0.5"/>'
            )
            grid_lines.append(
                f'<text x="{pad_l - 8}" y="{y + 4:.1f}" fill="#8b949e" font-size="11" '
                f'text-anchor="end">{v:.2f}</text>'
            )

    # Labelled particle dots — those whose ratio falls inside our plot range
    particle_dots = []
    for name in ("electron", "muon", "proton", "tau", "higgs", "top", "planck"):
        m = PARTICLE_MASSES[name]
        ratio = m / PLANCK_MASS
        if ratio < 10 ** log_lo:
            continue
        le = math.log10(ratio)
        v = math.sqrt(max(0.0, 1.0 - ratio * ratio))
        x = xpos(le)
        y = ypos(v)
        particle_dots.append(
            f'<circle cx="{x:.1f}" cy="{y:.2f}" r="4" fill="#d2a8ff" stroke="#0d1117" '
            f'stroke-width="1"/>'
        )
        # Place label above the dot, except for `planck` which is at the bottom-right
        if name == "planck":
            label_x, label_y, anchor = x - 6, y - 6, "end"
        else:
            label_x, label_y, anchor = x, y - 8, "middle"
        particle_dots.append(
            f'<text x="{label_x:.1f}" y="{label_y:.1f}" fill="#d2a8ff" font-size="10" '
            f'text-anchor="{anchor}">{name}</text>'
        )

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="ui-monospace, SFMono-Regular, monospace">
  <rect width="100%" height="100%" fill="#0d1117"/>
  <text x="{W / 2}" y="26" fill="#c9d1d9" font-size="15" text-anchor="middle">
    Haug v_max / c   versus particle rest mass   m / m_P
  </text>
  <text x="{W / 2}" y="{H - 14}" fill="#8b949e" font-size="12" text-anchor="middle">
    log₁₀(m / m_P)
  </text>
  <g transform="translate(20 {H / 2}) rotate(-90)">
    <text fill="#8b949e" font-size="12" text-anchor="middle">v_max / c</text>
  </g>
  {''.join(grid_lines)}
  <polyline points="{curve}" fill="none" stroke="#58a6ff" stroke-width="1.8"/>
  {''.join(particle_dots)}
</svg>
"""
    path.write_text(svg)


# ---------------------------------------------------------------------------
# Relativistic beaming / headlight-effect polar plot (pure-SVG)
# ---------------------------------------------------------------------------


def build_relativistic_beaming_svg(path: Path) -> None:
    """Polar plot of dN/dΩ_lab(θ) for β ∈ {0, 0.5, 0.9, 0.99}.

    Each curve is normalised to its own peak so all four are visually
    comparable. The β = 0 curve is a unit circle (isotropic); as β rises
    the lobes squeeze into a forward cone of characteristic half-angle 1/γ.
    """
    n_pts = 361
    thetas = np.linspace(0.0, 2.0 * np.pi, n_pts)
    betas = [0.0, 0.5, 0.9, 0.99]
    colors = ["#7ee787", "#58a6ff", "#f85149", "#d2a8ff"]

    W, H = 760, 380
    cx, cy = W / 2.0, H / 2.0 + 10.0
    max_r = 130.0

    curves: list[str] = []
    for beta, color in zip(betas, colors):
        gamma = 1.0 / math.sqrt(max(1e-30, 1.0 - beta * beta))
        intensity = 1.0 / (gamma * gamma * (1.0 - beta * np.cos(thetas)) ** 2)
        intensity_norm = intensity / intensity.max()
        xs = cx + max_r * intensity_norm * np.cos(thetas)
        # SVG y axis grows downward; flip so θ = π/2 is "up" on screen
        ys = cy - max_r * intensity_norm * np.sin(thetas)
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
        curves.append(
            f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="1.6"/>'
        )

    legend_items: list[str] = []
    for i, (beta, color) in enumerate(zip(betas, colors)):
        y_off = 50 + i * 18
        legend_items.append(
            f'<circle cx="{W - 110}" cy="{y_off - 4}" r="4" fill="{color}"/>'
        )
        legend_items.append(
            f'<text x="{W - 100}" y="{y_off}" fill="#c9d1d9" font-size="11">β = {beta}</text>'
        )

    origin_marker = (
        f'<circle cx="{cx}" cy="{cy}" r="3" fill="#8b949e"/>'
        f'<line x1="{cx - max_r - 30}" y1="{cy}" x2="{cx + max_r + 30}" y2="{cy}" '
        f'stroke="#30363d" stroke-width="0.5" stroke-dasharray="3,3"/>'
        f'<line x1="{cx}" y1="{cy - max_r - 20}" x2="{cx}" y2="{cy + max_r + 20}" '
        f'stroke="#30363d" stroke-width="0.5" stroke-dasharray="3,3"/>'
    )

    arrow = (
        f'<defs><marker id="arr" markerWidth="8" markerHeight="8" refX="6" refY="4" '
        f'orient="auto"><path d="M0,0 L6,4 L0,8" fill="#8b949e"/></marker></defs>'
        f'<line x1="{cx}" y1="{cy}" x2="{cx + max_r + 40}" y2="{cy}" '
        f'stroke="#8b949e" stroke-width="1" marker-end="url(#arr)"/>'
        f'<text x="{cx + max_r + 48}" y="{cy + 4}" fill="#8b949e" font-size="11">v (forward)</text>'
    )

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="ui-monospace, SFMono-Regular, monospace">
  <rect width="100%" height="100%" fill="#0d1117"/>
  <text x="{W / 2}" y="22" fill="#c9d1d9" font-size="14" text-anchor="middle">
    Relativistic headlight effect — lab-frame angular distribution of rest-frame isotropic emission
  </text>
  <text x="{W / 2}" y="{H - 12}" fill="#8b949e" font-size="11" text-anchor="middle">
    each curve normalised to its own peak; forward direction along v
  </text>
  {origin_marker}
  {arrow}
  {''.join(curves)}
  {''.join(legend_items)}
</svg>
"""
    path.write_text(svg)


# ---------------------------------------------------------------------------
# Regime ladder mermaid (canonical source — mirrored verbatim in README.md)
# ---------------------------------------------------------------------------


def build_regime_ladder_mermaid(path: Path) -> str:
    lines = ["flowchart TB"]
    prev = "start([photon energy])"
    lines.append(f"    {prev}")
    last_upper = 0.0
    nodes: list[tuple[str, Regime, float, float]] = []
    for upper, regime in _BOUNDARIES:
        nodes.append((regime.value, regime, last_upper, upper))
        last_upper = upper
    nodes.append((Regime.TRANS_PLANCKIAN.value, Regime.TRANS_PLANCKIAN, last_upper, float("inf")))

    def _fmt(joules: float) -> str:
        if joules == 0:
            return "0"
        if joules == float("inf"):
            return "∞"
        ev = joules / E_CHARGE
        return f"{ev:.0e} eV"

    prev_id = "start"
    for i, (name, _r, lo, hi) in enumerate(nodes):
        node_id = f"r{i}"
        label = f"{name}<br/>{_fmt(lo)} – {_fmt(hi)}"
        lines.append(f"    {node_id}[{label}]")
        lines.append(f"    {prev_id} --> {node_id}")
        prev_id = node_id

    block = "\n".join(lines) + "\n"
    path.write_text(block)
    return block


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main() -> int:
    ASSETS.mkdir(exist_ok=True)
    build_sweep_dispersion_svg(ASSETS / "sweep_dispersion.svg")
    build_cli_demo_svg(ASSETS / "cli_demo.svg")
    build_static_pngs(ASSETS / "sweep_standard.png", ASSETS / "compare_liv_linear.png")
    build_regime_ladder_mermaid(ASSETS / "regime_ladder.mmd")
    build_rocket_trajectory_png(ASSETS / "rocket_trajectory.png")
    build_haug_vmax_curve_svg(ASSETS / "haug_vmax_curve.svg")
    build_relativistic_beaming_svg(ASSETS / "relativistic_beaming.svg")
    print("wrote:")
    for p in sorted(ASSETS.glob("*")):
        if p.name == "README.md":
            continue
        print(f"  {p.relative_to(REPO_ROOT)}  ({p.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
