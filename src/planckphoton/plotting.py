"""Matplotlib helpers (lazy import — only loaded when plotting is requested)."""

from __future__ import annotations

from typing import Iterable

import numpy as np

from planckphoton.constants import C
from planckphoton.engine import Engine, SweepResult


def plot_sweep(
    sweep: SweepResult,
    quantities: Iterable[str] = ("wavelength_m", "momentum_kg_m_s", "group_velocity_m_s"),
    log_x: bool = True,
    log_y: bool = True,
    ax=None,
):
    """Plot one or more sweep quantities versus energy. Returns the Figure."""
    import matplotlib.pyplot as plt  # noqa: PLC0415

    quantities = list(quantities)
    if ax is None:
        fig, axes = plt.subplots(len(quantities), 1, figsize=(8, 3 * len(quantities)), sharex=True)
        if len(quantities) == 1:
            axes = [axes]
    else:
        fig = ax.figure
        axes = [ax] * len(quantities)

    for axis, q in zip(axes, quantities):
        y = getattr(sweep, q)
        axis.plot(sweep.energy_eV, y, label=f"{q} ({sweep.dispersion_model})")
        if log_x:
            axis.set_xscale("log")
        # group velocity sits very near c — log Y would compress everything to 0
        if log_y and q != "group_velocity_m_s" and np.all(y > 0):
            axis.set_yscale("log")
        axis.set_ylabel(q)
        axis.grid(True, which="both", ls=":", alpha=0.5)
        axis.legend(loc="best", fontsize="small")

    axes[-1].set_xlabel("energy (eV)")
    fig.tight_layout()
    return fig


def plot_compare(engine: Engine, e_min_J: float, e_max_J: float, n: int = 200):
    """Overlay standard vs the engine's dispersion model across an energy sweep."""
    import matplotlib.pyplot as plt  # noqa: PLC0415

    std_engine = Engine(dispersion="standard")
    std_sweep = std_engine.sweep(e_min_J, e_max_J, n=n, log=True)
    qg_sweep = engine.sweep(e_min_J, e_max_J, n=n, log=True)

    fig, axes = plt.subplots(3, 1, figsize=(8, 9), sharex=True)
    quantities = [
        ("wavelength_m", "wavelength (m)", True),
        ("momentum_kg_m_s", "momentum (kg·m/s)", True),
        ("group_velocity_m_s", "group velocity (m/s)", False),
    ]
    for axis, (attr, label, log_y) in zip(axes, quantities):
        axis.plot(std_sweep.energy_eV, getattr(std_sweep, attr), label="standard", lw=1.2)
        axis.plot(qg_sweep.energy_eV, getattr(qg_sweep, attr), label=engine.dispersion, ls="--", lw=1.2)
        axis.set_xscale("log")
        if log_y and np.all(getattr(std_sweep, attr) > 0):
            axis.set_yscale("log")
        else:
            axis.axhline(C, color="grey", ls=":", lw=0.8, label="c")
        axis.set_ylabel(label)
        axis.grid(True, which="both", ls=":", alpha=0.5)
        axis.legend(loc="best", fontsize="small")

    axes[-1].set_xlabel("energy (eV)")
    fig.tight_layout()
    return fig
