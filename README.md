# PhysPlot

<p align="center">
  <img src="physplot/inc/PhysPlotWide1.png" alt="PhysPlot logo" width="420">
</p>

## Overview

PhysPlot is a scientific plotting and workflow automation application for researchers, engineers, and students who require fast, reproducible, publication-quality figures without relying on large commercial software packages.

Originally conceived in 2019 following a suggestion from **Dr. Muhammad Sabieh Anwar**, PhysPlot has evolved into a modular scientific plotting platform supporting graphical workflows, reusable plotting protocols, and automated batch processing.

The workflow is intentionally simple:

```text
Load Data
      ↓
Assign Column Roles
      ↓
Apply Transformations
      ↓
Generate Publication-Quality Plot
      ↓
Save Workflow
      ↓
Reuse or Run in Bulk
```

---

# Features

- Scientific plotting desktop application built with PyQt
- Publication-quality figure generation
- Spreadsheet-style data editor
- CSV, TXT, Excel, Nanoindentation, and DataFrame support
- Dynamic data loaders
- Dynamic mathematical transformation modules
- Modular plotting architecture
- Figure templates
- Reusable workflow protocols (recipes) with undo, turn-off and a Blocks / Code editor
- Automated batch processing of a folder, with a check-first run and a results summary
- Headless command-line execution
- Python API
- 84 Matplotlib plot types in gallery categories, with column roles that follow the plot type
- Built-in Figure Editor: click any part of a figure to restyle it, export in any format
- Open data files straight from Finder or Explorer (right-click > Open With > PhysPlot)
- Plugin-friendly architecture

---

# Video Tutorials

Short live recordings of PhysPlot, one per feature. Click a thumbnail to watch it on
YouTube. The same videos play inside the matching pages of the
[documentation](https://physplot.readthedocs.io/en/latest/ui/videos.html).

**[PhysPlot Basics](https://www.youtube.com/playlist?list=PLPkYnHekjU24)**: Simple Mode,
from typing data to curve fitting. It starts with
**[0. Install PhysPlot on Windows](https://youtu.be/fVADS4sBwEs)** (2:10), from a fresh Windows 11 to PhysPlot
in the Start menu.

<table>
  <tr>
    <td align="center" width="25%"><a href="https://youtu.be/JhQnXwG3moY"><img src="https://i.ytimg.com/vi/JhQnXwG3moY/mqdefault.jpg" alt="The PhysPlot Window" width="200"></a><br><sub><b>1. The PhysPlot Window</b> · 0:18</sub></td>
    <td align="center" width="25%"><a href="https://youtu.be/Is0FpUS9vv8"><img src="https://i.ytimg.com/vi/Is0FpUS9vv8/mqdefault.jpg" alt="Entering Values" width="200"></a><br><sub><b>2. Entering Values</b> · 0:21</sub></td>
    <td align="center" width="25%"><a href="https://youtu.be/PvGC_4iodYI"><img src="https://i.ytimg.com/vi/PvGC_4iodYI/mqdefault.jpg" alt="Column Roles" width="200"></a><br><sub><b>3. Column Roles</b> · 0:11</sub></td>
    <td align="center" width="25%"><a href="https://youtu.be/DbsN_NGNpCM"><img src="https://i.ytimg.com/vi/DbsN_NGNpCM/mqdefault.jpg" alt="Generating Plots" width="200"></a><br><sub><b>4. Generating Plots</b> · 0:19</sub></td>
  </tr>
  <tr>
    <td align="center" width="25%"><a href="https://youtu.be/4KBA064UiQc"><img src="https://i.ytimg.com/vi/4KBA064UiQc/mqdefault.jpg" alt="Error Bars" width="200"></a><br><sub><b>5. Error Bars</b> · 0:24</sub></td>
    <td align="center" width="25%"><a href="https://youtu.be/SnhtG1Fdh4Y"><img src="https://i.ytimg.com/vi/SnhtG1Fdh4Y/mqdefault.jpg" alt="Curve Fitting" width="200"></a><br><sub><b>6. Curve Fitting</b> · 0:23</sub></td>
    <td align="center" width="25%"><a href="https://youtu.be/AzZ-AloPkW0"><img src="https://i.ytimg.com/vi/AzZ-AloPkW0/mqdefault.jpg" alt="Importing Data" width="200"></a><br><sub><b>7. Importing Data</b> · 0:16</sub></td>
    <td align="center" width="25%"><a href="https://youtu.be/8iVsJG8xUQ0"><img src="https://i.ytimg.com/vi/8iVsJG8xUQ0/mqdefault.jpg" alt="Transformations" width="200"></a><br><sub><b>8. Transformations</b> · 0:31</sub></td>
  </tr>
</table>

**[PhysPlot Advanced](https://www.youtube.com/playlist?list=PLelbbYnCXEdU)**: recorded
protocols, `Sequence.py` files, bulk runs, and writing your own file loaders and plotter
modules.

<table>
  <tr>
    <td align="center" width="25%"><a href="https://youtu.be/I5nPKIvLaWk"><img src="https://i.ytimg.com/vi/I5nPKIvLaWk/mqdefault.jpg" alt="Recorded Protocol" width="200"></a><br><sub><b>1. Recorded Protocol</b> · 0:17</sub></td>
    <td align="center" width="25%"><a href="https://youtu.be/l1zGnY109j4"><img src="https://i.ytimg.com/vi/l1zGnY109j4/mqdefault.jpg" alt="Saving a Sequence" width="200"></a><br><sub><b>2. Saving a Sequence</b> · 0:12</sub></td>
    <td align="center" width="25%"><a href="https://youtu.be/XzgZrVX2wkM"><img src="https://i.ytimg.com/vi/XzgZrVX2wkM/mqdefault.jpg" alt="Bulk Processing" width="200"></a><br><sub><b>3. Bulk Processing</b> · 0:21</sub></td>
    <td align="center" width="25%"><a href="https://youtu.be/M_ypJWTtSnY"><img src="https://i.ytimg.com/vi/M_ypJWTtSnY/mqdefault.jpg" alt="How to Create a New File Loader" width="200"></a><br><sub><b>4. New File Loader</b> · 1:52</sub></td>
  </tr>
  <tr>
    <td align="center" width="25%"><a href="https://youtu.be/AHWbQDqHvQ0"><img src="https://i.ytimg.com/vi/AHWbQDqHvQ0/mqdefault.jpg" alt="How to Create a Plotter Module" width="200"></a><br><sub><b>5. New Plotter Module</b> · 2:01</sub></td>
    <td align="center" width="25%"><a href="https://youtu.be/9Waw3iNOO1s"><img src="https://i.ytimg.com/vi/9Waw3iNOO1s/mqdefault.jpg" alt="Bulk Processing OES Spectra" width="200"></a><br><sub><b>6. Bulk OES Spectra</b> · 1:21</sub></td>
  </tr>
</table>

---

# Branches

PhysPlot is developed on three branches. Pick the one that matches how much change you
want:

| Branch | Channel | Purpose | Who it is for | Documentation |
| --- | --- | --- | --- | --- |
| [`main`](https://github.com/MShirazAhmad/PhysPlot/tree/main) | **Stable** | Tested releases. Changes arrive here only after they have been used on `indevelopment`. | Everyday use, teaching, lab work. | [main](https://physplot.readthedocs.io/en/main/) |
| [`indevelopment`](https://github.com/MShirazAhmad/PhysPlot/tree/indevelopment) | **Development** | The next release. New work is finished and reviewed here; it is the repository's default branch and builds the default documentation. | Trying new features before a release; contributors. | [latest](https://physplot.readthedocs.io/en/latest/) (default) |
| [`test`](https://github.com/MShirazAhmad/PhysPlot/tree/test) | **Test** | Where new work happens first (the new table-first UI, Steps and repeat). Unfinished edges are possible. A Windows test installer is built from it (pre-release `test-latest`). | The maintainer and early testers. | [docs/new_ui](docs/new_ui/index.md) |

Changes flow `test` → `indevelopment` → `main`.

**Install a particular branch.** The one-command installers below install `main`
(Stable). For another branch, set `PHYSPLOT_REF`, for example on macOS:

```bash
curl -fsSL https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/install_macos.sh | PHYSPLOT_REF=indevelopment bash
```

and on Windows (PowerShell):

```powershell
$env:PHYSPLOT_REF='indevelopment'; irm https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/install_windows.ps1 | iex
```

`indevelopment` is the Development branch and `test` the Test branch. From source, check
out the branch with `git clone -b <branch> https://github.com/MShirazAhmad/PhysPlot.git`.

---

# Installation

One command per system, and it **asks which version you want**:

| Choice | Version | Branch |
| --- | --- | --- |
| **1** (default, just press Enter) | Stable: tested releases | `main` |
| **2** | Development: the next release, updated often | `indevelopment` |
| **3** | Test: new work still being tried | `test` |

You can switch version at any time, after installing, inside PhysPlot: **Help ▸ Update Channel**
(Stable, Development or Test), then **Help ▸ Check for Updates…** to install the newest one.
Running the install command again also asks again (Enter keeps the version you have).
To skip the question, set `PHYSPLOT_REF` to `main`, `indevelopment` or `test` first.

## Option 1 — macOS: one command (Recommended on Mac)

Open **Terminal** and paste:

```bash
curl -fsSL https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/install_macos.sh | bash
```

The script finds Python 3.12–3.14 (or installs Python 3.12 with Homebrew), installs
PhysPlot and its dependencies into `~/.physplot`, and creates **PhysPlot.app** in
`~/Applications`. Run it again to update. To uninstall, quit PhysPlot and run:

```bash
curl -fsSL https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/uninstall_macos.sh | bash
```

It removes PhysPlot, PhysPlot.app and its settings, and keeps your files in
`~/Documents/PhysPlot` and Python. Put `PHYSPLOT_REMOVE_USER_FILES=1` and/or
`PHYSPLOT_REMOVE_PYTHON=1` before `bash` to remove those too (Homebrew's Python is kept
while other formulae need it).

---

## Option 2 — Windows: one command

Open **PowerShell** (right-click the Start button → **Terminal**) and paste:

```powershell
irm https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/install_windows.ps1 | iex
```

Nothing needs to be installed first. The script finds Python 3.12–3.14, or installs
Python 3.12 for you (with `winget`, or from python.org), installs PhysPlot and its
dependencies into `%LOCALAPPDATA%\PhysPlot`, and adds a **PhysPlot** Start-menu
shortcut. Close PhysPlot and run it again to update.

To uninstall, close PhysPlot and run:

```powershell
irm https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/uninstall_windows.ps1 | iex
```

It removes PhysPlot, its Start-menu shortcut, the *Open with* entries and its settings,
and keeps your files in `Documents\PhysPlot` and Python. Run
`$env:PHYSPLOT_REMOVE_USER_FILES = "1"` and/or `$env:PHYSPLOT_REMOVE_PYTHON = "1"`
first to remove those too (removing Python affects other programs that use it).

<a href="https://youtu.be/fVADS4sBwEs"><img src="https://i.ytimg.com/vi/fVADS4sBwEs/mqdefault.jpg" alt="Install PhysPlot on Windows" width="320"></a><br>
<sub><b>Video:</b> <a href="https://youtu.be/fVADS4sBwEs">Install PhysPlot on Windows</a> (2:10), on a fresh Windows 11 with no Python.</sub>

A classic setup program can be built with `scripts/build_windows_installer.ps1`; when a
release on the [Releases page](https://github.com/MShirazAhmad/PhysPlot/releases)
includes `PhysPlot-<version>-Windows-Setup.exe`, you can download that instead.

---

## Option 3 — Run from Source

Clone the repository:

```bash
git clone https://github.com/MShirazAhmad/PhysPlot.git
cd PhysPlot
```

Create a virtual environment:

```bash
/opt/homebrew/opt/python@3.12/bin/python3.12 -m venv .venv
source .venv/bin/activate
```

Verify Python:

```bash
python --version
```

Expected output:

```text
Python 3.12.x
```

Upgrade pip and install the project requirements:

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Launch PhysPlot:

```bash
.venv/bin/python -m physplot_gui
```

When the virtual environment is activated, the console entry point is also
available:

```bash
physplot-gui
```

---

# Tested Environment

PhysPlot has been tested with:

| Component | Version |
|------------|---------|
| Python | 3.12.x (Homebrew) |
| Operating System | macOS (Apple Silicon) |

The package metadata in **pyproject.toml** is the source of truth for runtime
and development dependencies. **requirements.txt** mirrors the runtime
dependencies for environments that require requirements-file installs.

---

# Documentation

Complete project documentation is available online.

- Documentation
  https://physplot.readthedocs.io/

- Video tutorials (YouTube playlists)
  [PhysPlot Basics](https://www.youtube.com/playlist?list=PLPkYnHekjU24) ·
  [PhysPlot Advanced](https://www.youtube.com/playlist?list=PLelbbYnCXEdU)

- GitHub Repository
  https://github.com/MShirazAhmad/PhysPlot

- Issue Tracker
  https://github.com/MShirazAhmad/PhysPlot/issues

Additional project documentation:

- Maintainer Project Guide
- Contributing Guide
- Trademark and Branding

---

# GUI Workflow

The graphical interface follows a table-first workflow.

The window has a left sidebar with three steps (**1 File**, **2 Transform**, **3 Plot**) and an always-visible
**Advanced: Steps and repeat** group. Each opens a gallery of tiles beside the table; the plot sits on the right.

![The table and plot](docs/_static/new_ui/03_table_and_plot.png)

1. **File**: import a file, export a table or a figure.
2. **Transform**: pick a mathematical transformation, or build, edit and save your own.
3. **Plot**: pick a plot type from the gallery; the plot updates live.

![Plot gallery](docs/_static/new_ui/09_plot_gallery.png)

### Steps and repeat

Every action is recorded as a step. Steps and repeat lets you re-run, change, save and reuse them.

![Steps and repeat](docs/_static/new_ui/13_steps_and_repeat.png)

- **Run all steps again**, or run again from any one step (click a numbered tile).
- **Edit the steps** in one window with a **Blocks / Code** switch: change a step's settings, move, delete,
  **turn a step off and on** without deleting it, and **undo** the last 20 changes.
- **Save and open recipes**: keep a set of steps as a Python file and reuse it later.
- **Do the same on a folder**: tick the files, **Check first** (writes nothing) to see which would fail and why,
  then **Run**. A failing file does not stop the rest, **Stop** ends the run, and a `run_summary.csv` lists every
  file's result.

![Edit steps, Blocks mode](docs/_static/new_ui/15_edit_steps_blocks.png)
![Folder run window](docs/_static/new_ui/18_folder_run.png)

Full guide with all screenshots: [docs/new_ui/steps_and_repeat.md](docs/new_ui/steps_and_repeat.md).

---

# Python API

PhysPlot can also be used directly from Python.

```python
from physplot import PhysPlot

pp = PhysPlot()

pp.load("data.csv")
pp.set_roles(
    x="Time",
    y="Voltage"
)

fig = pp.plot_with_module(
    "basic",
    "scatter"
)
```

---

# Command-Line Examples

Show version:

```bash
physplot --version
```

Run a workflow:

```bash
physplot run-workflow workflow.py \
    --input data.csv \
    --output outputs/run
```

Run batch processing:

```bash
physplot run-bulk workflow.py \
    --input-folder data \
    --output-folder outputs/batch
```

---

# Supported Data Sources

- CSV
- TXT
- Microsoft Excel
- Nanoindentation datasets
- Pandas DataFrames

---

# License

PhysPlot source code is licensed under the **PolyForm Noncommercial License 1.0.0**.

You may:

- Study the source code
- Fork the repository
- Modify the software for noncommercial purposes
- Submit improvements through pull requests

Commercial use requires prior written permission from the project originator.

Documentation, tutorials, screenshots, and educational material are licensed under the **Creative Commons Attribution–NonCommercial 4.0 International (CC BY-NC 4.0)** unless otherwise noted.

The **PhysPlot** name, logo, application icon, GUI branding, and visual identity remain reserved by the project originator. Modified versions must not be represented as official PhysPlot releases.

For contribution policies and branding guidelines, see:

- `CONTRIBUTING.md`
- `TRADEMARK.md`
