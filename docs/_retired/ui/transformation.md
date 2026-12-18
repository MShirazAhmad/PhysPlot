<!-- Generated from wiki/UI-Mathematical-Transformation.md by scripts/sync_wiki_to_docs.py. Edit the wiki page. -->

# Mathematical Transformation

[UI Reference](index.md) › Simple Mode › 2. Mathematical Transformation

The second Simple Mode panel computes a new column from an existing one, or
overwrites a column in place. Every transformation is recorded in the protocol and
replays everywhere: Apply This Sequence, exported `Sequence.py` files, the command line
and bulk runs.

![Mathematical Transformation panel](../../wiki/images/ui/ui_transformation.png)

*The picture shows the earlier layout, with a Function menu and a "+" offset box; the list below describes the current panel.*

1. **Input.** The column to transform, shown as `N: name` (or `Column N` for an
   unnamed column).
   - When new data loads, Input switches to the **Y** column, because that is what is
     usually transformed.
   - Once you choose a column yourself, the choice is kept while you work, including
     after new output columns appear.
2. **Output.** Where the result goes (on the same row as Input).
   - **Type a new name** (for example `Intensity_bg`) to add a new column.
   - **Pick an existing column** to overwrite it; picking the Input column transforms
     it in place.
   - **Leave it empty** to create a new column named `<input>_<function>`, for
     example `Intensity_log10`.
3. **Operation buttons.** One button per transformation, all in view at once (see
   [Functions](#functions)): **copy**, **÷ max**, **× value**, **+ value**, **− value**,
   **÷ value**, **ln**, **log₁₀**, **− first**, then the plugin functions (**x²**,
   **eˣ**, **sin(x)**, **XRD bkg**, …). Click one to choose it; it stays highlighted.
   Hover over a button to read its full name and description.
4. **Value box.** Under the buttons. Its label says what the number does for the
   chosen operation:
   - **Factor:** for **× value** (multiply). The column is multiplied by it.
   - **Divisor:** for **÷ value** (divide). The column is divided by it.
   - **Value:** for **+ value** and **− value** (add, subtract).
   - **then add:** for every other operation: a number added to the result. Leave `0`
     for nothing added.

   Switching to multiply or divide puts `1` in an empty (or `0`) box; switching back
   puts `0` in place of `1`. Text that isn't a number counts as `0`. A factor of `0`
   gives a column of zeros; a divisor of `0` is refused with a status-bar message.
5. **Apply.** Runs the transformation. The table updates, the status bar shows
   *"Transformation applied"*, and a *Transform* row is added to Build Protocol.

The Input menu lists every column, including empty default columns:

![Input column menu](../../wiki/images/ui/ui_input_menu.png)

**Video:** [Transformations](https://youtu.be/8iVsJG8xUQ0) (0:31) · [all videos](videos.md)

```{youtube} 8iVsJG8xUQ0
:title: Transformations
```

## Functions

![Function menu](../../wiki/images/walkthrough/walk_03_function_menu.png)

*The picture shows the earlier Function menu; the same entries are now buttons, in the same order.*

Built-in functions come first. In the protocol, the recorded name is shown in
`code font`.

| Button | Full name (tooltip) | Recorded as | Result |
| --- | --- | --- | --- |
| copy | identity | `multiply` (factor 1) | Copies the column, then adds the value. |
| ÷ max | normalize_max | `normalize_max` | Divides by the column's largest absolute value (the result lies in −1…1). |
| × value | multiply | `multiply` | Multiplies by the number in **Factor:**. |
| + value | add | `add` | Adds the number in **Value:**. |
| − value | subtract | `subtract` | Subtracts the number in **Value:**. |
| ÷ value | divide | `divide` | Divides by the number in **Divisor:**. |
| ln | log | `log` | Natural logarithm (ln). |
| log₁₀ | log10 | `log10` | Base-10 logarithm. |
| − first | subtract first value | `baseline_subtract` | Subtracts the column's first value, a single constant. **Not** a background fit. |

Plugin functions follow, from `config/transformations/`. The recorded name is the file
name.

| Button | Recorded as | Result |
| --- | --- | --- |
| x | `01_identity` | Unchanged values. |
| x², x³ | `02_square`, `03_cube` | Powers. |
| 1/x | `04_reciprocal` | Reciprocal. |
| log₁₀(x), ln(x) | `05_log10`, `06_log` | Logarithms. |
| eˣ | `07_exponential` | Exponential. |
| cos(x), sin(x), tan(x) | `08_cos`, `09_sin`, `10_tan` | Trigonometric (radians). |
| arccos(x), arcsin(x), arctan(x) | `11_arccos`, `12_arcsin`, `13_arctan` | Inverse trigonometric. |
| XRD bkg (XRD: Baseline Remove) | `14_xrd_baseline_remove` | Fits a smooth background under the peaks (asymmetric least squares) and subtracts it. Works on any spectrum. |

For plugin functions, the **then add:** number is applied as `transform(values) ×
multiplier + offset`, with multiplier 1 in Simple Mode. For built-in functions other
than add/subtract, a non-zero **then add:** number is recorded as a separate *add* step.

Your own functions from `Documents/PhysPlot/config/transformations/` appear as new buttons after
**File → Reload Config Modules**. See [Extending PhysPlot](../extensions/index.rst).

**Add a function with an AI assistant:** attach
[transformations/AI_GUIDE.md](https://github.com/MShirazAhmad/PhysPlot/blob/indevelopment/config/transformations/AI_GUIDE.md) to ChatGPT, Claude, Gemini
or Copilot, give the formula with units and two or three example values, and save the
reply in `Documents/PhysPlot/config/transformations/`. Step by step:
[Build Modules with an AI Assistant](../extensions/ai_assistant.md#transformations).

## Things to know

- **Blank and text cells** in the Input are treated as missing values: the result has
  a blank there, never a made-up number.
- **An Input with no numbers at all** gives the message *"Column '…' does not contain
  numeric values for transformation."* and records nothing.
- **An empty table:** pressing Apply only shows *"Enter or import data before applying
  a transformation"* in the status bar.
- **A plugin error** opens a *Transformation failed* dialog that names the plugin file.
  Nothing is recorded.
- **Undo** a transformation by deleting its row in [Build Protocol](build_protocol.md).
  The rest of the protocol replays without it.
