# Steps and repeat (Advanced)

Everything you do (open a file, apply a transformation, draw a plot) is recorded as a **step**. The
steps can be shown, changed and run again. Press **Steps and repeat** under **Advanced** in the sidebar.

![Steps so far](../_static/new_ui/13_steps_and_repeat.png)

## Categories

* **Repeat**: *Run all steps again* on the current table, and *Do the same on a folder* (pick a folder of
  files: every file gets the same steps and its own result folder).
* **Recipes**: *Save these steps* as a recipe file, *Open a recipe* (it replaces the steps recorded now),
  *Forget all steps* (the table stays as it is).
* **Steps so far**: one numbered tile per recorded step. **Click** a tile to run again from that step;
  **right-click** it to run again or delete it.
* **Code**: *Edit the steps (blocks or code)*.

![Repeat](../_static/new_ui/14_repeat.png)

## Edit the steps: Blocks or Code

One window, with a switch at the top.

![Blocks mode](../_static/new_ui/15_edit_steps_blocks.png)

**Blocks** shows each step as a line. Choose one and press:

* **Change settings…** (or double-click) to edit that step's fields,
* **Move up** / **Move down** (a step that loads data stays first),
* **Delete**.

Moving, deleting or changing a step runs the steps again from there.

![Code mode](../_static/new_ui/16_edit_steps_code.png)

**Code** shows the same steps written as Python. Change the text and press **Use this code** to replace
the steps. Switching back to **Blocks** applies your edits first; if the code cannot be read, you get a
plain message and stay in Code.

## Running without the window

A saved recipe, or the script from *Export ▸ The steps as a Python script*, runs headless:

```bash
physplot run-workflow sequence.py --input data.csv --output outputs/run
```
