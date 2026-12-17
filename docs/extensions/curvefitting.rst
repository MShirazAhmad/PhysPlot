Curve Fitting
=============

Type the Model
--------------

Fitting in PhysPlot needs no file. Type the model instead:

- **Simple Mode**, panel **3. Plotter Module**: choose **Basic Plotter**, tick **LSQ
  fit**, type the model in **Fit Function** (for example ``a*x + b``) and the parameter
  names and starting values in **Params / Initial**, then click **Generate Plot**. The
  fit is saved in the protocol sequence, so it replays in bulk runs.
- **Figure Editor → Fitting → Add Fit Function** takes the same entries for a figure
  that is already open.

Expression syntax: ``x`` is the X column; write powers with ``**`` (never ``^``); the
names ``exp``, ``log`` (natural), ``log10``, ``sqrt``, ``abs``, ``sin``, ``cos``,
``tan``, ``arcsin``, ``arccos``, ``arctan``, ``sinh``, ``cosh``, ``tanh`` and ``np``
are available (write ``np.pi``, not ``pi``). **Params** and **Initial** are
comma-separated lists of the same length, for example ``A,tau,C`` and ``5,2,0``.

Let an AI Assistant Set Up a Fit
--------------------------------

If you know the physics but not the syntax, an AI assistant can turn your model into
the entries above. Attach the guide file `config/fit_expressions/AI_GUIDE.md
<https://github.com/MShirazAhmad/PhysPlot/blob/indevelopment/config/fit_expressions/AI_GUIDE.md>`_
(click **Download raw file** on that page) to a new chat with ChatGPT, Claude, Gemini,
Copilot or another assistant, add a few rows of your X and Y data if you can, and
describe the model, for example:

.. code-block:: text

   I measure the voltage of a discharging capacitor against time in seconds. It decays
   exponentially towards a small offset: V = A*exp(-t/tau) + C. Please make a curve-fit
   model for it. Typical values are A about 5 V, tau about 2 s and C about 0.1 V.
   Also tell me what to type in LSQ fit.

The reply gives the **Fit Function**, **Params** and **Initial** entries. If PhysPlot shows a *Plot failed* message, paste it
into the chat for a corrected version. :doc:`ai_assistant` explains the method for
every kind of module.
