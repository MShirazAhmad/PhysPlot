Installation
============

Prerequisites
-------------

- Python 3.12, 3.13 or 3.14 (numpy 2.5 and scipy 1.18 need 3.12 or newer). The
  Figure Editor is built into PhysPlot.
- pip

Python 3.12 is the recommended default because the PyQt6 and scientific
dependency stack has reliable wheels on macOS and Windows. PhysPlot is not yet published on
PyPI; install it with the one-command installers below (macOS or Windows), the
Windows setup program, or from source.

Choosing a version
------------------

Both one-command installers ask which version you want: **1 Stable** (``main``, the default),
**2 Development** (``indevelopment``) or **3 Test** (``test``). You can switch later inside PhysPlot with
**Help ▸ Update Channel**. See :doc:`guide/install_and_update` for the details and screenshots.

macOS: one command
------------------

Open **Terminal** and paste:

.. code-block:: bash

   curl -fsSL https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/install_macos.sh | bash

The script:

- finds Python 3.12–3.14, or installs Python 3.12 with Homebrew (without
  Homebrew it asks you to install Python 3.12 from python.org first),
- downloads PhysPlot and installs it with its dependencies into ``~/.physplot``
  (about 170 MB to download and 550 MB on disk the first time; an update only
  fetches what changed),
- creates **PhysPlot.app** in ``~/Applications``.

Run the same command again to update. Set ``PHYSPLOT_REF`` to install another
branch or tag (``curl … | PHYSPLOT_REF=<ref> bash``).

To uninstall, quit PhysPlot and run:

.. code-block:: bash

   curl -fsSL https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/uninstall_macos.sh | bash

It removes PhysPlot, PhysPlot.app and its settings, and keeps your files in
``Documents/PhysPlot`` and Python. Put ``PHYSPLOT_REMOVE_USER_FILES=1`` and/or
``PHYSPLOT_REMOVE_PYTHON=1`` before ``bash`` to remove those too.

Windows: one command
--------------------

.. youtube:: fVADS4sBwEs
   :title: Install PhysPlot on Windows

Open **PowerShell** (right-click the Start button → **Terminal**) and paste:

.. code-block:: powershell

   irm https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/install_windows.ps1 | iex

The script finds Python 3.12–3.14 through the ``py`` launcher or ``PATH`` (or
installs Python 3.12 for your user, with ``winget`` or from python.org), downloads PhysPlot and installs it with its
dependencies into ``%LOCALAPPDATA%\PhysPlot`` (about 170 MB to download and
600 MB on disk the first time; pip lists each download as it goes), and adds a
**PhysPlot** shortcut to the Start menu. Close PhysPlot and run the same command
again to update; an update only fetches what changed.
Set ``$env:PHYSPLOT_REF`` first to install another branch or tag.

Test branch (Windows)
~~~~~~~~~~~~~~~~~~~~~

To try the newest ``test`` branch next to the stable PhysPlot (own folder
``%LOCALAPPDATA%\PhysPlot-test``, own **PhysPlot (test)** shortcut), run:

.. code-block:: powershell

   irm https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/test/scripts/install_windows_test.ps1 | iex

Run it again to update; remove it with ``uninstall_windows_test.ps1`` from the
same address. A GitHub Actions run also builds a single-file setup program
(``PhysPlot-<version>-test-Windows-Setup.exe``) on every push to ``test``; it
is on the run's Artifacts and on the ``test-latest`` pre-release.

To uninstall, close PhysPlot and run:

.. code-block:: powershell

   irm https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/uninstall_windows.ps1 | iex

It removes PhysPlot, its Start-menu shortcut, the *Open with* entries and its
settings, and keeps your files in ``Documents\PhysPlot`` and Python. Set
``$env:PHYSPLOT_REMOVE_USER_FILES = "1"`` and/or ``$env:PHYSPLOT_REMOVE_PYTHON = "1"``
first to remove those too (removing Python affects other programs that use it).

Install from source
-------------------

Clone the repository
~~~~~~~~~~~~~~~~~~~~

.. code-block:: bash

   git clone https://github.com/MShirazAhmad/PhysPlot.git
   cd PhysPlot

Create and activate a virtual environment
-----------------------------------------

Create the project virtual environment in ``.venv``. On macOS, use Python 3.12
when it is available:

.. code-block:: bash

   /opt/homebrew/bin/python3.12 -m venv .venv

Otherwise, use the default Python on your system:

.. code-block:: bash

   python -m venv .venv

On macOS/Linux:

.. code-block:: bash

   source .venv/bin/activate

On Windows (PowerShell):

.. code-block:: powershell

   .venv\Scripts\Activate.ps1

Install Python dependencies
---------------------------

For source development, install PhysPlot in editable mode with the development
extras:

.. code-block:: bash

   python -m pip install --upgrade pip
   python -m pip install -e ".[dev]"

If an environment only supports requirements files, install the runtime
dependencies first and then install the local package:

.. code-block:: bash

   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   python -m pip install -e .

Run PhysPlot
------------

From the project directory:

.. code-block:: bash

   .venv/bin/python -m physplot_gui

When the virtual environment is activated, the console entry point is also
available:

.. code-block:: bash

   physplot-gui

Equivalent entry points:

.. code-block:: bash

   python-physplot-gui
   python -m physplot_gui

Backend command-line entry point:

.. code-block:: bash

   physplot --version
   python-physplot --version
   physplot run-workflow workflow.py --input data.csv --output outputs/run
   physplot run-bulk workflow.py --input-folder data/ --output-folder outputs/batch

Keep the ``physplot/inc`` image assets with the source tree so the GUI can load
the official app icon, centered PhysPlot logo, and left-side LSF/PhysLab header
logos.

Build a Windows installer
-------------------------

Build the standalone Windows app from inside Windows, such as a Windows 11
Parallels VM. The installer build uses PyInstaller for the bundled app and
Inno Setup 6 for the final setup executable.

In Windows PowerShell:

.. code-block:: powershell

   scripts\build_windows_installer.ps1

The script creates:

.. code-block:: text

   dist\PhysPlot\PhysPlot.exe
   dist\installer\PhysPlot-<version>-Windows-Setup.exe

If Inno Setup is not installed, the script still builds the portable
``dist\PhysPlot`` app folder and prints a warning. To intentionally skip the
installer wrapper:

.. code-block:: powershell

   scripts\build_windows_installer.ps1 -SkipInstaller

Install Inno Setup 6 from https://jrsoftware.org/isinfo.php when you need the
single-file setup executable.

The installer places the application under ``Program Files\PhysPlot`` and
seeds an editable copy of the ``config`` tree in
``Documents\PhysPlot\config`` (existing user files are never overwritten).
PhysPlot loads data importers, transformations, plotter modules, plot types,
protocol modules, sequences, pipelines, templates, fit functions, and fit-style
presets from that folder at startup, so users can add, edit, or delete modules
there without recompiling or reinstalling. Choose *File > Open Config Folder*
to jump there and *File > Reload Config Modules* to re-scan while the app is
running.

Extension and template folders
------------------------------

Reusable modules live under ``config/``. The per-user copy in
``Documents/PhysPlot/config/`` (all platforms; override with
``PHYSPLOT_USER_DIR``) is searched first and a file with the same name there
overrides the bundled one:

.. code-block:: text

   config/data_importers/          file-loader plugins scanned at startup
   config/transformations/         transform-function plugins scanned at startup
   config/plotter_modules/         reusable custom plotter module definitions
   config/plot_types/              reusable plot-type/protocol metadata
   config/protocol_modules/        reusable protocol/workflow building blocks
   config/sequences/               complete reusable Sequence.py workflow files
   config/templates/               figure-template JSON files refreshed with Plot > Figure Template > Reload Templates
   config/figureforge_fit_styles/  LSQ fit-style presets, in Plot > Fit Line Style
   config/pipelines/               reusable transformation pipeline JSON files

See :doc:`extensions/modularity` for the full auto-loading map.
