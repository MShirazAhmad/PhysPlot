# 3 Plot

Press **3 Plot** to open the **Plot Gallery**.

![The Plot Gallery](../_static/new_ui/09_plot_gallery.png)

Categories run from basic (line, scatter, bar) through statistics, fits and instrument plots. The first
category, *Suggested for your data*, offers the plots that fit the roles you gave your columns. Click a
tile to draw that plot from the selected table.

![Scatter plot of a table](../_static/new_ui/03_table_and_plot.png)

## The plot buttons

| Button | What it does |
|---|---|
| **Live** | The plot follows the table: change a number and the plot redraws |
| **Bigger plot** | Hides the panels below so the plot gets the window's height |
| **Pop out** | Moves the plot into its own window; close it to dock it back |
| **Parts** | Shows the list of the plot's parts (axes, lines, text) and all their settings |
| **Copy** | Copies the figure as a picture |
| **Menu ▾** | The plot window's menus: File, Edit, plugins, Help |
| **Save plot…** | Opens the figure exporter (format, size in inches, DPI) |
| **Save look…** | Saves only the look of the plot (fonts, colours, sizes) as a template for other plots |
| **?** | Short reminder of the above |

Each plot you draw gets its own tab above the figure, so earlier plots stay available.

## Editing the plot

Click a title, label or tick label in the figure to change it in place, or use **Parts** for every
setting. The axis labels and tick numbers stay inside the picture however narrow the plot area is.

## An example: an XRD scan

Open `test_data/XRD/schema1.5_scan.XRDML` with the Panalytical XRDML tile, then draw a line plot:

![An XRD scan](../_static/new_ui/17_xrd_example.png)

The XRD category in **2 Transform** then removes the baseline, removes noise, fits peaks and
calculates the lattice parameter, each as a recorded step.
