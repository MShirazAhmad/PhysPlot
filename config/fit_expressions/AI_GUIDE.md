# Curve Fits: guide for AI assistants

> **PhysPlot users:** attach this file to a chat with any AI assistant (ChatGPT, Claude, Gemini, Copilot, ...), together with the model equation you want to fit and, if you can, a few rows of your X and Y data. The assistant replies with the three entries to type: **Fit Function**, **Params** and **Initial**. There is nothing to save and nothing to restart. Step-by-step help: https://physplot.readthedocs.io/en/latest/extensions/ai_assistant.html

## Your task

Turn the user's model into the entries of PhysPlot's least-squares fit. Fitting needs no file:

- In Simple Mode, panel **3. Plotter Module**, the user chooses **Basic Plotter**, ticks **LSQ fit**,
  types the model in **Fit Function** (for example `a*x + b`) and the parameter names and starting
  values in **Params / Initial**, then clicks **Generate Plot**. The fit is saved in the protocol
  sequence and replays in bulk runs.
- The Figure Editor's **Fitting → Add Fit Function** takes the same entries for a figure that is
  already open.

## Ask the user first

If the request does not already say, ask for the missing items in one short message.

1. The model equation, and what x and y are, with units.
2. The meaning of each fit parameter, and any that must stay positive (such as a lifetime).
3. Rough starting values for the parameters, or a few rows of their X and Y data so you can estimate them.

## Rules

- `x` is the X column. Write powers with `**`, never `^`.
- Available names: `exp`, `log` (natural), `log10`, `sqrt`, `abs`, `sin`, `cos`, `tan`, `arcsin`,
  `arccos`, `arctan`, `sinh`, `cosh`, `tanh` and `np` (write `np.pi`, not `pi`).
- Parameter names must not be `x`, `np` or one of those names.
- **Params** and **Initial** are comma-separated lists of the same length, in the same order.
- Choose starting values that are physically sensible and close to the data, for example an
  amplitude near the range of y and a time constant near a third of the x range. A poor start can
  give a flat or wrong curve without any error.
- The fit has no bounds. Write the model so that the natural parameter is positive (for example
  `exp(-x/tau)` with `tau > 0`) and start it on the right side of zero.
- A polynomial is simply a typed expression, for example `a*x**2 + b*x + c`.

## Complete working example

The user asked: "Fit capacitor discharge voltage against time. It decays exponentially towards a
small offset."

- **Fit Function:** `A*exp(-x/tau) + C`
- **Params:** `A,tau,C`
- **Initial:** `5,2,0.1`

## Reply format

```
Reply with:
1. The model in one line, with what A, tau, C and so on mean.
2. The three entries: Fit Function, Params, Initial.
3. Two or three short sentences: anything the user should check, such as the sign or unit of a parameter.
If the user reports an error, send the three corrected entries again.
```

## How the user tests it

Import the data, set the X and Y roles in the dropdowns above the table, and in Simple Mode panel
**3. Plotter Module** choose **Basic Plotter**, tick **LSQ fit**, enter the three entries and press
**Generate Plot**. The fitted line is labelled `LSQ fit: <expression> (A=..., tau=..., C=...)`.
Check that the values make physical sense.

## If PhysPlot shows an error

The user pastes the message. Find the cause below and send corrected entries.

| The user sees | Cause and fix |
| --- | --- |
| *Plot failed*: `LSQ initial guesses must match the parameter list.` | **Params** and **Initial** have different lengths. |
| *Plot failed*: `Not enough numeric points for the requested LSQ fit.` | Fewer rows with numbers in both X and Y than there are parameters. |
| *Plot failed*: `No column has role 'X'.` (or `'Y'`) | Set the X and Y roles in the dropdowns above the table. |
| *Plot failed*: `name 'pi' is not defined` (or another name) | The expression uses a name that is not available. Use `np.pi`, `np.<function>` or the names listed in Rules. |
| *Plot failed*: `ufunc 'bitwise_xor' not supported ...` | The expression uses `^`. Use `**` for powers. |
| `Optimal parameters not found: ...` | The fit did not converge. Give better starting values. |
| A flat or clearly wrong fitted line | Starting values are far off, or a parameter has the wrong sign. |
