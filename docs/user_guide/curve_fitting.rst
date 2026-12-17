Curve Fitting
=============

For a full step-by-step flow, see :ref:`GUI Walkthrough — Adding Fit Functions in the Figure Editor <gui-curve-fitting-and-fit-labels>`.

.. youtube:: SnhtG1Fdh4Y
   :title: Curve Fitting

Modern Figure Editor fitting
----------------------------

Click **Generate Plot**; the plot opens in the Figure Editor. Select an axes, line, or scatter series (click it on the figure) and
choose **Figure Editor > Fitting > Add Fit Function**.

The fit dialog accepts a Python-style expression and parameter guesses. Examples:

- ``a*x + b``
- ``a*x**2 + b*x + c``
- ``a*np.exp(b*x) + c``

The fitted curve is added to the figure as a normal Matplotlib line, so it can
be styled in the Property Inspector and saved into a reusable template with
**Figure Editor > PhysPlot > Save as Template**.

Simple Mode LSQ fit
-------------------

In Simple Mode, panel **3. Plotter Module**, tick **LSQ fit** (Basic Plotter), type the model in
**Fit Function** and the parameter names and starting values in **Params / Initial**, then click
**Generate Plot**. The fit is saved in the protocol sequence and replays in bulk runs. The
**Fit Line** controls set its label, line style, width and legend entry.

.. image:: ../_static/gui_walkthrough/walk_06_plotter_module.png
   :alt: Curve fitting controls
   :width: 700px
