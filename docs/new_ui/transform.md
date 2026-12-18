# 2 Transform

A transformation turns columns into new columns. The original columns are never changed; results are
added as new columns next to them and the step is recorded.

![The Transformation Gallery](../_static/new_ui/04_transform_gallery.png)

## Categories

The sidebar lists the categories under **2 Transform**: Arithmetic, Powers and logs, Trigonometry,
Rounding, Totals & extremes, Calculus, Coordinates, Scaling & cleaning, Special numbers, **XRD**
(baseline removal, noise removal, peak fitting, lattice parameter) and **My transformations**.
Names are written for people ("Multiply by a value", "Square root"); where a mathematical (NumPy) name
exists, it is in the tile's hint.

## Apply a transformation

1. Click a tile. The gallery is replaced by a small form.
2. Tick the column or columns, and type a value if the tile needs one.
3. The **preview** shows the first rows of the result before anything is added.
4. Press **Apply**. **← Gallery** goes back without applying.

![Apply form](../_static/new_ui/05_transform_apply_form.png)

![After Apply](../_static/new_ui/06_transform_applied.png)

Some tiles take **two columns** (add two columns, divide one by the other, the slope of y against x,
y ÷ area under y) and some give **two columns** (radius and angle to x and y). The form asks for each
input by name and names the outputs.

## My transformations: create, edit, delete

**My transformations** holds the ones you build yourself. Under the tiles there are three buttons:

![My transformations with Create, Edit and Delete](../_static/new_ui/07_my_transformations.png)

* **＋ Create** (or the *Create a transformation* tile) opens the **Transformation Builder**.
* **Edit** opens the selected transformation in its own window; its inputs and outputs stay as defined
  and you change the blocks between them, then press *Save changes*.
* **Delete** removes the selected one after asking. Transformations that use it as a block will stop
  working.

Right-clicking one of your transformations offers the same Edit and Delete.

## The Transformation Builder

![The Transformation Builder](../_static/new_ui/08_transformation_builder.png)

A window of its own where blocks are joined into a calculation, like a diagram.

* The **library** on the left lists sources (your columns, a number), every mathematical block by
  category, and your saved transformations. Double-click a block (or select it and press Enter) to add it.
* Join a block's output to the next block's input. The line under the diagram writes the calculation as
  a formula (**Copy**, **LaTeX**).
* The **Code** line takes the same thing as text, for example `plot(x, normalize(y))`; **Apply code**
  builds the blocks from it.
* **Save as my transformation…** stores it under *My transformations*, and it then behaves like any
  built-in tile, including as a block inside a new transformation.
* **Run** applies the diagram to the current table.
