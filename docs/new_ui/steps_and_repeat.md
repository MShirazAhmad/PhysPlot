# Steps and repeat (Advanced)

Everything you do (open a file, apply a transformation, draw a plot) is recorded as a **step**. The
steps can be shown, changed and run again. Press **Steps and repeat** under **Advanced** in the sidebar.

![Steps so far](../_static/new_ui/13_steps_and_repeat.png)

## Categories

* **Repeat**: *Run all steps again* on the current table, and *Do the same on a folder*.
* **Recipes**: *Save these steps* as a recipe file, *Open a recipe* (it replaces the steps recorded now),
  *Undo the last change*, and *Forget all steps* (the table stays as it is).
* **Steps so far**: one numbered tile per recorded step, named by what it does and to which column
  (for example "2. multiply Time"); the hint has the full text. **Click** a tile to run again from that
  step; **right-click** it to run again or delete it.
* **Code**: *Edit the steps (blocks or code)*.

![Repeat](../_static/new_ui/14_repeat.png)

Tiles that cannot work yet (nothing recorded, nothing to undo) are greyed out, and their hint says why.

## Edit the steps: Blocks or Code

One window, with a switch at the top.

![Blocks mode](../_static/new_ui/15_edit_steps_blocks.png)

**Blocks** shows each step as a line, with the column or file it works on. Choose one and press:

* **Change settings…** (or double-click) to edit that step. Numbers such as the factor of "Multiply by a
  value" have their own boxes.
* **Move up** / **Move down** (a step that loads data stays first).
* **Turn off** / **Turn on**: skip a step without deleting it. A turned-off step is struck through, and the
  steps run as if it were not there until you turn it on again.
* **Delete**.
* **Undo**: puts the steps back as they were before the last change. The last twenty changes are kept per
  table. Delete, move, change settings, turn off/on, code, open a recipe and *Forget all steps* can all be
  undone.

Every change runs the steps again from that point, so the table and the plot always match the list.

![Code mode](../_static/new_ui/16_edit_steps_code.png)

**Code** shows the same steps written as Python. Change the text and press **Use this code** to replace
the steps. Switching back to **Blocks** applies your edits first; if the code cannot be read, you get a
plain message, the steps stay as they were and you stay in Code.

## Do the same on a folder

![Folder run window](../_static/new_ui/18_folder_run.png)

1. Choose the folder with the files and a folder for the results. The list shows the files that match the
   file type of the first step; untick any you do not want.
2. **Check first (writes nothing)** runs the steps on each ticked file without saving, and says which would
   work and which would fail and why (for example "Unknown column 'Time'. Available columns: x, y").
3. **Run** processes the ticked files. Each file's results go into their own folder inside the results
   folder, and a list of every file with its outcome is saved as `run_summary.csv`.
4. A file that fails does not stop the others (untick *Keep going when a file fails* to stop at the first
   failure). **Stop** ends the run after the file being processed; files not reached are listed as "not run".
5. **Open results folder** shows the outputs.

## Running without the window

A saved recipe, or the script from *Export ▸ The steps as a Python script*, runs headless:

```bash
physplot run-workflow sequence.py --input data.csv --output outputs/run
```
