# Getting Started

## Install

### macOS: one command

Open **Terminal** and paste:

```bash
curl -fsSL https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/install_macos.sh | bash
```

This does three things:

1. **Python.** Finds Python 3.12–3.14 on your Mac. If there is none, it installs
   Python 3.12 with Homebrew; without Homebrew, it asks you to install Python 3.12
   from [python.org](https://www.python.org/downloads/macos/) and run the command again.
2. **PhysPlot.** Downloads PhysPlot and installs it with its dependencies into
   `~/.physplot`. The first install downloads about 170 MB (mostly Qt and SciPy) and
   takes about 550 MB on disk; an update only fetches what changed.
3. **App.** Creates **PhysPlot.app** in `~/Applications`, with the PhysPlot icon.

Then open PhysPlot from Spotlight (⌘ Space, type *PhysPlot*), Launchpad or
`~/Applications`.

- **Update:** run the same command again.
- **Uninstall:** quit PhysPlot, then run
  `curl -fsSL https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/uninstall_macos.sh | bash`.
  Your files in `Documents/PhysPlot/` and Python are kept; put
  `PHYSPLOT_REMOVE_USER_FILES=1` and/or `PHYSPLOT_REMOVE_PYTHON=1` before `bash` to
  remove them too.
- **Command line:** the install also provides `~/.physplot/venv/bin/physplot` (see
  [Bulk Runs and Headless Use](Bulk-Runs-and-Headless)).
- **A specific version:** the command installs `main` (Stable). For another branch
  or tag put `PHYSPLOT_REF=<branch or tag>` before `bash`, for example
  `… | PHYSPLOT_REF=indevelopment bash` (Development).

### Windows: one command

**Video:** [Install PhysPlot on Windows](https://youtu.be/fVADS4sBwEs) (2:10) · [all videos](Video-Tutorials)

[![Install PhysPlot on Windows](https://i.ytimg.com/vi/fVADS4sBwEs/mqdefault.jpg)](https://youtu.be/fVADS4sBwEs)

Open **PowerShell** (right-click the Start button → **Terminal**) and paste:

```powershell
irm https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/install_windows.ps1 | iex
```

This does the same three things as on macOS:

1. **Python.** Finds Python 3.12–3.14 (through the `py` launcher or `PATH`). If there
   is none, it installs Python 3.12 for your user only, with `winget` or, without
   `winget`, from [python.org](https://www.python.org/downloads/windows/). No
   administrator rights or prompts are needed. On Windows on ARM it uses the x64
   build of Python.
2. **PhysPlot.** Downloads PhysPlot and installs it with its dependencies into
   `%LOCALAPPDATA%\PhysPlot`. The first install downloads about 170 MB and takes
   about 600 MB on disk; pip lists each download as it goes.
3. **Shortcut.** Adds **PhysPlot** to the Start menu, with the PhysPlot icon.

- **Update:** close PhysPlot, then run the same command again.
- **Uninstall:** close PhysPlot, then run
  `irm https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/uninstall_windows.ps1 | iex`.
  Your files in `Documents\PhysPlot\` and Python are kept; run
  `$env:PHYSPLOT_REMOVE_USER_FILES = "1"` and/or `$env:PHYSPLOT_REMOVE_PYTHON = "1"`
  first to remove them too.
- **A specific version:** run `$env:PHYSPLOT_REF = "<branch or tag>"` first.

A classic setup program (`PhysPlot-<version>-Windows-Setup.exe`) can also be built with
`scripts/build_windows_installer.ps1`; it additionally copies the sample data to
`Documents\PhysPlot\test_data`.

### From source (any system)

PhysPlot needs Python 3.12–3.14. numpy 2.5 and scipy 1.18 need 3.12 or newer; PhysPlot is
tested up to 3.14.

```bash
git clone https://github.com/MShirazAhmad/PhysPlot.git
cd PhysPlot
python3.12 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
```

Install in editable mode (`-e`) so the bundled `config/` folder (transformations,
loaders, templates) is found. PhysPlot is not yet published on PyPI.

## Launch

Open **PhysPlot.app** (macOS) or the Start-menu shortcut (Windows). From a source
checkout, run `physplot-gui` or `python -m physplot_gui`.

The first start creates your editable settings folder, `Documents/PhysPlot/config/`.
Anything you put there (loaders, transformations, templates, plotter modules) overrides
the bundled copy with the same file name.

## A tour of the window

**Video:** [The PhysPlot Window](https://youtu.be/JhQnXwG3moY) (0:18) · [all videos](Video-Tutorials)

[![The PhysPlot Window](https://i.ytimg.com/vi/JhQnXwG3moY/mqdefault.jpg)](https://youtu.be/JhQnXwG3moY)

The window below has an XRD scan loaded (`test_data/XRD/schema1.5_scan.XRDML`).

![PhysPlot window with numbered regions](images/getting-started/start_01_window_tour.png)

1. **Mode switcher.** **Simple** shows the three everyday panels. **Advanced** shows
   the protocol builder (**Build Protocol**) and bulk runs (**Run Sequence**).
2. **Column headers.** Each header shows the column number and name (`1: 2Theta`),
   with a units row under it (`Current (\mu A)` shows *Current* over *μA*).
   Double-click a header to rename the column, or its units row to set the unit.
   Right-click it to rename, set the unit, copy, paste or delete the column.
3. **Role row.** Each column's dropdown sets its role: `Ignore`, `X`, `Y`,
   `X Error`, `Y Error`, `Y2`, `Z`, `U`, `V`, `W`, `Group`, `Label`, `Batch Key` or `Fit Weight`. Loaders
   suggest roles. Here `2Theta` is X and `Intensity` is Y.
4. **Data cells.** Values can be edited, pasted (⌘V / Ctrl+V) or cleared.
   Right-click a row number to copy, paste or delete rows. Every edit is recorded
   in the protocol.
5. **1. Data Importer.** Pick a **Data Loader** (keep **Auto Loader** for most files),
   then **Import Data**. **Export Data** saves the table, its column metadata and the
   protocol to a folder.
6. **2. Mathematical Transformation.** Makes a new column from an existing one
   (see the [GUI Walkthrough](GUI-Walkthrough#3-transform-a-column)).
7. **3. Plotter Module.** A gallery of plot pictures: click one to draw that plot.
   Also an optional least-squares fit (then **Generate Plot** redraws). Style templates
   are in **Plot → Figure Template**.
8. **Status bar.** Shows the last action or error (hover for the full text) and the
   row count, column count and file name.

### Menus

| Menu | Items |
| --- | --- |
| **File** | Import Data…, Import Folder…, Export Data…, Open Config Folder, Reload Config Modules |
| **Protocol** | Import Sequence.py…, Export Sequence.py…, Apply This Sequence (Ctrl+R), Copy Sequence Code, Clear Sequence, Insert Protocol Module |
| **View** | Simple Mode (Ctrl+1), Advanced Mode (Ctrl+2) |
| **Plot** | Generate Plot (Ctrl+G), Update Integrated Preview, Figure Template, Fit Line Style |
| **Help** | Documentation, GitHub Repository, Report Issues or Bugs, About PhysPlot |

**Reload Config Modules** re-scans `config/` without restarting, so a new loader or
transformation file shows up straight away. **Import Folder…** currently only selects
a folder. To process every file in a folder, use
[Run Sequence](Bulk-Runs-and-Headless).

### Small screens

The window can be as narrow as about 910 px. When it is narrower than the three
Simple Mode panels, the panel row scrolls sideways instead of pushing the window
off-screen:

![Simple Mode on a narrow window with a horizontal scrollbar](images/getting-started/start_02_narrow_window.png)

1. **Scrollbar.** Drag it (or scroll sideways) to reach the Plotter Module controls.

## Next

Follow the **[GUI Walkthrough](GUI-Walkthrough)** for a complete session.
