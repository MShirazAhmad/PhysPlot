PhysPlot: Advanced Plotting Made Simple
=======================================

.. image:: _static/PhysPlotWide.png
   :alt: PhysPlot logo
   :align: center
   :width: 620px

PhysPlot is a scientific plotting and workflow automation application with a
spreadsheet-first PyQt6 graphical interface. It supports importing,
transforming, plotting, fitting, templating figure appearance, exporting
datasets, and replaying saved protocol sequences in headless workflows.

Install with one command (it asks Stable, Development or Test; details in :doc:`guide/install_and_update`):

.. code-block:: bash

   curl -fsSL https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/install_macos.sh | bash

Video tutorials
---------------

Short live recordings, one per feature, are on YouTube in two playlists:
`PhysPlot Basics <https://www.youtube.com/playlist?list=PLPkYnHekjU24>`_
and `PhysPlot Advanced <https://www.youtube.com/playlist?list=PLelbbYnCXEdU>`_
(protocols, bulk runs, writing file loaders and plotter modules). The videos were recorded on the
earlier layout (a Simple / Advanced switcher); the steps are the same, only where the buttons are has
changed, as described in :doc:`guide/index`.

.. youtube:: PLPkYnHekjU24
   :playlist:
   :title: PhysPlot Basics playlist

Main Features
-------------

- Spreadsheet-first data entry and import with explicit column-role dropdowns.
- Instrument exports load directly: Malvern Panalytical ``.xrdml`` and CSV,
  EDAX EDS maps and SmartQuant tables, EMSA ``.msa`` spectra, PHI XPS scans,
  Rigaku ``.ras`` scans, TA Instruments TGA/DSC exports, JCAMP-DX spectra, and plain
  CSV/TXT/Excel tables.
- Replayable protocol sequences: every import, transformation (including plugin
  functions such as ``XRD: Baseline Remove``), role change, and plot is recorded
  and can be replayed, exported as Python, and run over whole folders.
- One window for everybody: a three-step sidebar (File, Transform, Plot) with galleries, tabs for
  several tables, one Export window, and **Steps and repeat** with Blocks / Code editing, undo, turning
  steps off, and check-first folder runs; see :doc:`guide/index`.
- Figure Editor-based editing for Basic Plotter output.
- Reusable figure templates saved from **Figure Editor > PhysPlot > Save as Template**
  and selected from **Plot > Figure Template**.
- Custom fit functions through **Figure Editor > Fitting > Add Fit Function**, or a
  least-squares fit from the Plotter Module.
- Backend API and ``physplot`` command line for headless use, notebooks, and bulk workflows.
- Native **Help** menu links for documentation, GitHub, issue reporting, and
  the About dialog.

Build Modules with an AI Assistant
----------------------------------

PhysPlot is extended with small files: a loader for a new instrument, a
transformation, a plotter, a sequence, a figure template and more. You do not need
to write them yourself. Every kind of module has a guide file written for AI
assistants: attach it with a sample of your data to ChatGPT, Claude, Gemini or
Copilot, describe what you need, and save the finished file in
``Documents/PhysPlot/config/<folder>/`` (**File → Open Config Folder**), then choose
**File → Reload Config Modules**.

- :doc:`extensions/ai_assistant`: the steps, which guide to use, and an example
  request for every kind of module.
- :doc:`extensions/ai_examples`: the tested example of every kind, with sample data
  and the resulting plots.
- :doc:`extensions/index`: each kind of module explained, for writing one by hand.

Project links
-------------

- `PhysPlot documentation home <https://physplot.readthedocs.io/>`_
- `PhysPlot repository <https://github.com/MShirazAhmad/PhysPlot>`_
- `Feature requests and bug reports <https://github.com/MShirazAhmad/PhysPlot/issues>`_

.. toctree::
   :maxdepth: 2
   :caption: Manual

   guide/index
   installation

.. toctree::
   :maxdepth: 1
   :caption: Build Modules with AI

   extensions/ai_assistant
   extensions/ai_examples

.. toctree::
   :maxdepth: 2
   :caption: Extend and Reference

   extensions/index
   api/index
   reference/classes
   CODEX_PROJECT_GUIDE
