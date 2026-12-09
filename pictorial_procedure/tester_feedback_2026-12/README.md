# Tester feedback, December 2026: what changed, with screenshots

Answers to the tester's document *Suggestions for the PhysPlot* (10 points). Every picture
here was taken from the real PhysPlot window, driven by `make_screenshots.py` in this
folder (clicks, typing and dialogs as a user would do them, on the files in `test_data/`).
Re-make them with:

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python pictorial_procedure/tester_feedback_2026-12/make_screenshots.py
```

The pictures are rendered headless on macOS; fonts and window frames differ slightly from
Windows.

| # | Suggestion | What changed | Screenshots |
|---|---|---|---|
| 1 | Clickable plot icons instead of the *Plotter Module* / *Plot Type* dropdowns; draw without pressing *Generate Plot* | Panel 3 has a **plot gallery**: tabs (Lines & bars, Statistics, Images & contours, Pie & polar, 3D, Specialty, Presets, then one tab per other plotter such as Overlay Plotter) of plot pictures. A click fills in the column roles and draws the plot at once. *Generate Plot* stays, to redraw after changing the fit. | `01a`, `01b`, `01c1`–`01c3`, `01d` |
| 2 | Set up groups (overlay_by_group / overlay_by_dataset) in a separate panel, not in the sheet | New **Group Setup** window (the **Groups…** button; it also opens by itself when a by-group plot is clicked and no groups exist). Group by a column that holds names, or by row ranges ("Run 1: rows 1–3, Run 2: rows 4–end"). Recorded as one *Set Groups* step that replays. | `02a`, `02b`, `02c`, `02d` |
| 3 | Units in a row under each column header, written mathematically with Greek symbols | The table header has a **units row**. The unit is the bracketed end of the column name: `\mu A` → μA, `cm^-1` → cm⁻¹, `\Omega` → Ω, `\circ C` → °C, `T_0` → T₀. Double-click the units row (or right-click › *Set Unit…*) to set it. Plot axes, titles and legends use the same formatting. | `03a`, `03b`, `03c` |
| 4 | Show all mathematical operations at once | The *Function* dropdown is now **one button per operation**, all visible. The value box says what it is for (*Factor:*, *Divisor:*, *Value:*, *then add:*). Multiply and divide now really use the typed factor (before, Simple Mode always used 1.0). | `04a`, `04b` |
| 5 | Edit axis labels and titles directly in the plot window | Plots now open in the **Figure Editor**, one tab per plot. **Double-click** a title, axis label or legend entry to edit it in place (Enter keeps, Esc cancels). Invalid mathtext is refused instead of breaking the plot. Edited titles and labels are saved in the plot's protocol step, so they replay. A single click still selects the part for the Property Inspector. | `05a`, `05b`, `05c` |
| 6 | Remove *Fit Style* (its two options looked the same) | Confirmed: the only preset had exactly the default values. Removed from the panel; presets saved in `config/figureforge_fit_styles` are applied from **Plot › Fit Line Style**. | `06_07a`, `06_07c` |
| 7 | Remove the *Template* dropdown (only None and Publication Style) | Removed from the panel; templates (including ones saved from the Figure Editor) are chosen from **Plot › Figure Template**. | `06_07a`, `06_07b` |
| 8 | Advanced features hard to understand | Each Advanced tab starts with a plain-language guide line ("Your recipe…", "Same steps, many files…") and tab tooltips. The workflow itself is unchanged: a deeper redesign needs the tester to say what was confusing. | `08a`, `08b` |
| 9 | Bug: error and crash when editing the figure in Advanced mode | Reproduced: selecting a tick row (or the legend frame) in the Figure Editor raised an error inside a Qt slot, which makes PyQt6 end the program ("Not Responding" on Windows). Fixed; values Matplotlib refuses are reported in the editor's status bar and the old value is kept. PhysPlot now also shows an error box for any unexpected error instead of closing. Plots now open straight in the Figure Editor (no *Advanced Styling…* step). | `09a`, `09b` |
| 10 | Installation takes about an hour | Not reproduced (the owner's Windows video shows about 2 minutes). Changes: `requirements.txt` no longer pulls in ~260 MB of unused packages (a second Qt); the installers skip pre-compiling every library file (16 s → 5 s for pip on a Mac), prefer ready-made packages, refuse free-threaded Python, and show download progress instead of looking frozen. | (no screenshot) |

## Tests

`test_results.txt` holds the run made when these pictures were taken. Besides the existing
suite, three test files cover this work:

- `tests/test_all_modules_new_ui.py` drives every module through the new GUI: every data
  loader (6 built-in, 6 plugins) on 27 sample files with all their offered plotters, every
  plotter and plot type (98) by a gallery click, group plots after Group Setup, all 23
  transformation buttons with their results checked and a headless replay, and Reload /
  mode switching.
- `tests/test_tester_feedback_ui.py` covers units, the units row, the gallery, in-place
  editing (bad mathtext refused, edits recorded and replayed, Figure Editor double-clicks
  ignored), operation buttons and factor 0, Group Setup, the Plot-menu template and fit
  styles, and unique placeholder names after deleting a column.
- `tests/test_figure_editor_robustness.py` covers the Figure Editor crash.

## Known limits

- Legend entries edited in a plot tab change on screen only; titles and axis labels are
  recorded.
- Rare unit spellings stay raw on the plot (nested brackets such as `(\mu A (rms))`,
  `a^b^c`).
- Nothing here was run on Windows; the install time there was not measured.
