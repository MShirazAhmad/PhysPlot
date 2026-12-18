# Files and tables

## 1 File: open and export

Press **1 File**. The gallery groups its tiles under **Open**, **Text & sheets**, **Instrument files**,
**Image analysis**, **Other formats** and **Export**.

![The File gallery](../_static/new_ui/02_file_gallery.png)

* **Open** tiles: *Open a data file* (PhysPlot picks the right loader from the file), *Open into a new
  table*, *Open a whole folder*, and *Tables from an Excel file* (each sheet becomes its own table).
* One tile per file type. CSV, text, Excel and XML tiles show your computer's own icon for that file
  type. Instrument tiles (for example Panalytical XRDML, Rigaku RAS, EDAX, PHI XPS, TA Instruments)
  read the instrument's export directly.
* The first open file fills the table, sets roles from the file's own column names where it can, and
  records the step so it can be repeated later.

![A table and its plot](../_static/new_ui/03_table_and_plot.png)

## Several tables

Like a spreadsheet, you can keep several tables open. The tabs are under the table:

![Table tabs](../_static/new_ui/10_tables.png)

* **+** adds an empty table. **Double-click** a tab to rename it.
* Right-click a tab to duplicate, export or delete that table.
* Transform and Plot always work on the table whose tab is selected.

## Export

**File ▸ Export…** (Ctrl+E), or the *Export* tiles in the File gallery, opens one window with five
plain choices:

![The Export window](../_static/new_ui/11_export_window.png)

| Choice | Result |
|---|---|
| This table as a file | CSV, text or Excel file of the selected table |
| All tables in one Excel file | One workbook, one sheet per table |
| The plot as a picture | Opens the figure exporter (below) |
| The steps as a Python script | The recorded steps, ready to run again headless |
| Everything to a folder | Table, column list, plot picture and script in one folder |

A choice that cannot work yet is greyed out and says why.

### Saving the plot as a picture

![Plot export dialog](../_static/new_ui/12_export_plot_dialog.png)

Choose the format (PNG, PDF, SVG, EPS and more), the **width and height in inches** and, for picture
formats, the resolution (DPI). DPI is disabled for PDF, SVG and EPS because they are not made of
pixels. A transparent background and *open after saving* are options. The file name is suggested from
the table name (for example `Table1_plot.png`).
