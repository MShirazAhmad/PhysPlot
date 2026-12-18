# The new window (test branch)

This part of the manual describes the redesigned PhysPlot window that is on the `test` branch.
It replaces the older Simple Mode / Advanced Mode layout with **one window** that works the same
way for everybody: a sidebar of three steps on the left, a spreadsheet in the middle and the plot
on the right.

```{toctree}
:maxdepth: 1

overview
files_and_tables
transform
plot
steps_and_repeat
install_test
```

| Page | What it covers |
|---|---|
| [The window at a glance](overview) | Sidebar, table, plot area, galleries, hover hints |
| [Files and tables](files_and_tables) | Opening files, several tables, exporting |
| [Transform](transform.md) | The Transformation Gallery, applying, your own transformations |
| [Plot](plot.md) | The Plot Gallery and the plot's own buttons |
| [Steps and repeat](steps_and_repeat) | The recorded steps, editing them as blocks or code, repeating on a folder |
| [Install the test build](install_test) | Windows and macOS one-command installs of the test branch |

```{note}
The pages under *User Interface Reference* and the video tutorials still show the earlier
layout (a mode switcher at the top right and panels along the bottom). The steps are the same;
only where the buttons are has changed. Screenshots on these pages are made by
`scripts/make_docs_screenshots.py`, so they can be refreshed after any change to the window.
```
