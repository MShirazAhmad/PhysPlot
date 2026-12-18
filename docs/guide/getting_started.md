# Getting started

A ten-minute tour with the sample files in the repository's `test_data/` folder. You will open a file,
change a column, draw a plot, save it and repeat the same steps on a folder.

![PhysPlot at start-up](../_static/guide/01_start.png)

New to PhysPlot? Press **Start here** (bottom left). It asks a few plain questions and opens the right step.

## 1. Open a file

Press **1 File** in the sidebar and click **Open a data file**, then choose `test_data/sample_linear.csv`.
(PhysPlot picks the loader from the file; the other tiles open one kind of file each, a whole folder, or
each sheet of an Excel file as its own table.)

![The File gallery](../_static/guide/02_file_gallery.png)

The numbers fill the table, and the box under each column header (X, Y, Y Error, Group or Ignore) says
what that column is for. Change it by choosing another role.

## 2. Change a column

Press **2 Transform**. Pick a category, then a tile such as **Multiply by a value**, choose the column and
type the number, then **Apply**. The result is a new column; your original numbers are untouched.

![A transformation form](../_static/guide/05_transform_apply_form.png)

Missing the one you need? **＋ Create** opens the Transformation Builder, where you join steps as blocks and
save your own transformation. See [Transform](transform.md).

## 3. Plot

Press **3 Plot** and click a tile. The first category, *Suggested for your data*, only offers plots that fit
your columns. The plot appears on the right and follows the table while **Live** is on.

![A table and its plot](../_static/guide/03_table_and_plot.png)

Click a title or label in the figure to edit it, or press **Parts** for every setting. See [Plot](plot.md).

## 4. Save

**File ▸ Export…** (Ctrl+E) offers the table, all tables, the plot as a picture (format, size in inches,
DPI), the steps as a Python script, or everything to one folder. See [Files and tables](files_and_tables.md).

## 5. Do it again

Everything you did is recorded. Open **Steps and repeat** (bottom of the sidebar) to run the steps again,
change or turn off a step, undo, save them as a recipe, or run them on a whole folder of files with a
check-first run and a summary. See [Steps and repeat](steps_and_repeat.md).

![Steps and repeat](../_static/guide/13_steps_and_repeat.png)

## Which version am I running?

PhysPlot comes as Stable, Development or Test. **Help ▸ Update Channel** shows and changes it. See
[Install, versions and updates](install_and_update.md).
