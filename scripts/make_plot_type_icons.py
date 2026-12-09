"""Render the plot-type icons shown in Simple Mode's plot gallery.

Run from the repository root after adding or changing a plot type::

    python scripts/make_plot_type_icons.py

Each plot type of every built-in plotter is drawn on small demo data, with ticks,
labels, titles and legends removed, and saved as
``physplot_gui/style/plot_icons/<plotter_id>__<plot_type>.png`` (128 x 96 px, shown at
64 x 48). A plot type that cannot be drawn on the demo data gets no icon; the gallery
then shows a plain placeholder with the type's name.
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from physplot import PhysPlot  # noqa: E402
from physplot.plotting_modules.registry import PlotterRegistry  # noqa: E402

OUT = ROOT / "physplot_gui" / "style" / "plot_icons"
SKIP_PLOTTERS = {"nanoindentation", "oliver_pharr"}
ROLES = dict(x="x", y="y", y2="y2", z="z", u="u", v="v", w="w", xerr="xerr", yerr="yerr", group="group", label="label")


def demo_frame() -> pd.DataFrame:
    rng = np.random.default_rng(1)
    gx, gy = np.meshgrid(np.linspace(-2, 2, 12), np.linspace(-2, 2, 10))
    x, y = gx.ravel(), gy.ravel()
    return pd.DataFrame(
        {
            "x": x,
            "y": np.sin(x) + 0.4 * y,
            "y2": np.cos(x),
            "z": np.exp(-(x**2 + y**2)),
            "u": -y,
            "v": x,
            "w": np.ones_like(x) * 0.5,
            "xerr": np.full_like(x, 0.05),
            "yerr": np.full_like(x, 0.15),
            "group": np.where(x > 0, "right", "left"),
            "label": [f"p{i}" for i in range(len(x))],
        }
    )


def simple_frame() -> pd.DataFrame:
    x = np.linspace(1, 6, 6)
    return pd.DataFrame(
        {
            "x": np.concatenate([x, x]),
            "y": np.concatenate([x * 0.8 + 1, np.sqrt(x) * 2]),
            "yerr": np.full(12, 0.3),
            "xerr": np.full(12, 0.1),
            "group": ["A"] * 6 + ["B"] * 6,
        }
    )


def frame_for(plotter_id: str, plot_type: str) -> tuple[pd.DataFrame, dict]:
    df = demo_frame()
    if plotter_id != "basic":
        return simple_frame(), dict(x="x", y="y", xerr="xerr", yerr="yerr", group="group")
    if plot_type in ("pie", "donut", "nested_pie", "radar", "bar_categorical"):
        df = df.head(5).assign(y=[1, 2, 3, 4, 5])
    if plot_type == "sankey":
        df = df.head(4).assign(y=[3.0, -1.0, -1.0, -1.0])
    if plot_type == "voxels":
        df = df.head(8).assign(x=[0, 1, 0, 1, 0, 1, 0, 1], y=[0, 0, 1, 1, 0, 0, 1, 1], z=[0, 0, 0, 0, 1, 1, 1, 1])
    if plot_type in ("scatter", "line", "scatter_line", "step", "stem", "bar", "barh", "vlines", "errorbar"):
        df = simple_frame().head(6).assign(y2=np.arange(6.0), z=np.arange(6.0), u=0.0, v=0.0, w=0.0, label=list("abcdef"))
    return df, ROLES


def strip(figure) -> None:
    figure.suptitle("")
    for ax in figure.axes:
        ax.set_title("")
        ax.set_xlabel("")
        ax.set_ylabel("")
        if hasattr(ax, "set_zlabel"):
            ax.set_zlabel("")
            ax.set_zticklabels([])
        ax.set_xticklabels([])
        ax.set_yticklabels([])
        ax.tick_params(length=0)
        legend = ax.get_legend()
        if legend is not None:
            legend.remove()
    for text in list(figure.texts):
        text.set_visible(False)


def render(plotter_id: str, plot_type: str) -> bool:
    df, roles = frame_for(plotter_id, plot_type)
    pp = PhysPlot()
    pp.load(df, loader="dataframe", dataset_name="icon")
    pp.set_roles(**{k: v for k, v in roles.items() if v in df.columns})
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        figure = pp.plot_with_module(plotter_id, plot_type)
        figure.set_size_inches(1.6, 1.2)
        strip(figure)
        try:
            figure.tight_layout(pad=0.15)
        except Exception:
            pass
        figure.savefig(OUT / f"{plotter_id}__{plot_type}.png", dpi=80)
    plt.close(figure)
    return True


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    registry = PlotterRegistry.default()
    made, failed = 0, []
    for plotter in registry.list_plotters(None):
        # Example and instrument plotters (nanoindentation, Oliver-Pharr) need their own
        # data; the gallery shows them with a placeholder.
        if plotter.plotter_id.startswith("example") or plotter.plotter_id in SKIP_PLOTTERS:
            continue
        for plot_type in plotter.supported_plot_types:
            try:
                render(plotter.plotter_id, plot_type)
                made += 1
            except Exception as exc:  # no icon: the gallery shows a placeholder
                failed.append(f"{plotter.plotter_id}:{plot_type} ({type(exc).__name__}: {exc})")
                plt.close("all")
    print(f"{made} icons written to {OUT}")
    for line in failed:
        print("no icon:", line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
