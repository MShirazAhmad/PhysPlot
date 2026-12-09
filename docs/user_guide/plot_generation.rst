Plot Generation
===============

For a full step-by-step flow, see :ref:`GUI Walkthrough — Generating and Formatting a Plot <gui-generating-and-formatting-plot>`.

Requirements
------------

To generate a standard plot, assign at least one **X** column and one **Y**
column. Some specialized plotter modules also use optional roles such as
**X Error**, **Y Error**, **Group**, or **Label**.

Generate plot flow
------------------

.. youtube:: DbsN_NGNpCM
   :title: Generating Plots

.. youtube:: 4KBA064UiQc
   :title: Error Bars

1. Optionally choose a saved figure template in **Plot > Figure Template**.
2. Optionally enable **LSQ fit** and enter a fit function, parameter names,
   and initial guesses.
3. In Simple Mode's **Plotter Module** panel, click a picture in the plot
   gallery. The tabs hold the Basic Plotter's categories (**Lines & bars**,
   **Statistics**, **Images & contours**, **Pie & polar**, **3D**, **Specialty**,
   **Presets**), then one tab per other plotter. The click fills in the column
   roles the plot type needs and draws the plot at once. For plot types that use
   the **Group** role, **Groups…** opens Group Setup (it also opens by itself when
   no column has the Group role yet).
4. **Generate Plot** draws the selected plot again, for example after changing
   the fit.
5. The plot opens in a PhysPlot plot window with zoom, pan and save. Double-click
   a title, axis label or legend entry to edit it in place (**Enter** keeps,
   **Esc** cancels). Click **Advanced Styling…** in its toolbar to open the same
   figure in the Figure Editor.

Units written in brackets at the end of a column name (``Current (\mu A)``) show
the mathematical way on axis labels and titles (*Current (μA)*), as in the
table's units row.

Least-squares fitted line
-------------------------

.. youtube:: SnhtG1Fdh4Y
   :title: Curve Fitting

The **Plotter Module** panel can overlay a least-squares fitted line while the
plot is generated. Enable **LSQ fit** and provide:

- **Fit Function**: an expression in ``x``, for example ``a*x + b`` or
  ``a*np.exp(b*x) + c``.
- **Params**: comma-separated parameter names, for example ``a,b``.
- **Initial**: comma-separated starting guesses matching the parameter list,
  for example ``1,0``.
- **Fit Line**: optional curve label, line style, line width, and legend
  display. **Plot > Fit Line Style** fills these fields from a preset in
  ``config/figureforge_fit_styles/``.

The fit uses the columns assigned as **X** and **Y**. The fitted line is stored
in the generated figure, and the fit configuration is saved in the
``PlotModuleStep`` so exported sequences and bulk runs can replay it.

Built-in plotter modules
------------------------

- **Basic Plotter**: 84 plot types in the Matplotlib gallery's categories (Lines,
  bars and markers; Statistics; Images, contours and fields; Pie and polar charts; 3D
  plotting; Specialty plots), from ``scatter`` and ``line`` to ``contourf``,
  ``plot_surface`` and ``radar``. Each category is a tab of the plot gallery;
  after a click the table's role menus offer only the roles the plot type uses (X, Y,
  Y2, Z, U, V, W, errors, Group, Label), and the click fills them in. See the *Plotter Module* UI reference for
  the full list.
- **Histogram Plotter**: ``histogram``, ``density_histogram``
- **Scatter Plotter**: ``scatter``
- **Line Plotter**: ``line``
- **Error Bar Plotter**: ``x_y_errorbar``, ``y_errorbar``
- **Overlay Plotter**: ``overlay_by_group``, ``overlay_by_dataset``
- **Subplot Grid Plotter**: ``subplots_by_group``, ``subplots_by_dataset``
- **Nanoindentation Plotter**: ``load_depth``, ``hardness_depth``,
  ``modulus_depth``, ``stiffness_depth``, ``contact_depth``
- **Oliver-Pharr Plotter**: ``load_depth_with_unloading_fit``,
  ``unloading_fit``, ``contact_stiffness_fit``, ``area_function``,
  ``hardness_summary``, ``modulus_summary``

When a plot is generated, the selected plotter, plot type, and configuration
are stored as a ``PlotModuleStep`` in the protocol sequence. Bulk runs replay
that recorded step instead of using a separate bulk plotting choice.

Figure Editor
-------------

Click **Advanced Styling…** in any plot window to open the Figure Editor with the generated Matplotlib figure and lets you inspect and edit the figure tree. It draws:

- Main data series
- Optional error bars (if **X Error** or **Y Error** columns are assigned)
- Title and axis labels
- Legend entries and titles
- Optional fit overlays added through **Figure Editor > Fitting > Add Fit Function**

Use **Figure Editor > PhysPlot > Save as Template** to save the current appearance. Back in the main window, choose **Plot > Figure Template > Reload Templates** and select the saved template before generating another plot.

.. image:: ../_static/gui_walkthrough/walk_10_figure_editor.png
   :alt: Plot generation and output window
   :width: 700px
