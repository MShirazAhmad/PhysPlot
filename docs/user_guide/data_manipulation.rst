Data Manipulation
=================

For a full step-by-step flow, see :ref:`GUI Walkthrough — Custom Mathematical Function System <gui-custom-mathematical-function-system>`.

Transformation panel
--------------------

.. youtube:: 8iVsJG8xUQ0
   :title: Transformations

Use Simple Mode's **2. Mathematical Transformation** panel to compute values
from one column and write them to another. Every transformation, whether built
in or a plugin, is recorded as a protocol step. It replays with
**Apply This Sequence**, from an exported ``Sequence.py``, from the command line,
and in bulk runs.

.. image:: ../_static/gui_walkthrough/walk_04_transform_configured.png
   :alt: Mathematical Transformation panel
   :width: 700px

The pictures on this page show the earlier layout, with a **Function** menu and a
``+`` offset box.

Controls
--------

- **Input**: the source column. It is set to the **Y** column whenever new data
  loads; your own choice is kept while you work.
- **Output** (on the same row): a new column name, or an existing column to overwrite.
- **Operation buttons**: one button per transformation, all in view at once
  (**copy**, **÷ max**, **× value**, **+ value**, **− value**, **÷ value**, **ln**,
  **log₁₀**, **− first**, then the plugins such as **x²**, **eˣ** and **XRD bkg**).
  Hover over a button for its full name and a description.
- **Value box** (under the buttons): its label follows the operation. **Factor:**
  for multiply, **Divisor:** for divide, **Value:** for add and subtract, and
  **then add:** for the rest, where it is added to the result
  (``transform(values) × multiplier + offset``).
- **Apply**: runs the transformation and records the step.

Available functions
-------------------

Built-in transforms:

- ``identity`` (button **copy**), ``multiply``, ``add``, ``subtract``, ``divide``
  (multiply and divide use the number in the value box)
- ``normalize_max``: divide by the column's largest absolute value
- ``log`` (natural logarithm), ``log10``
- ``subtract first value``: subtract the column's first value, a single
  constant. This is *not* a background fit; use ``XRD: Baseline Remove`` for that.
  Sequences record it as ``baseline_subtract``.

Plugins from ``config/transformations/``:

- ``x``, ``x^2``, ``x^3``, ``1/x``, ``log10(x)``, ``ln(x)``, ``e^x``
- ``cos(x)``, ``sin(x)``, ``tan(x)``, ``arccos(x)``, ``arcsin(x)``, ``arctan(x)``
- ``XRD: Baseline Remove``: fits a smooth background under the peaks
  (asymmetric least squares) and subtracts it. It works on any spectrum.

.. image:: ../_static/gui_walkthrough/walk_03_function_menu.png
   :alt: Function menu (earlier layout)
   :width: 700px

Add your own functions as ``.py`` files under ``config/transformations/``, then
choose **File > Reload Config Modules**. See :doc:`../extensions/functions`.
