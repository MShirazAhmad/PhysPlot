# Transformations

Mathematical Transformation functions shown in Simple Mode. Each file defines
`transform(values)` operating on a NumPy array or pandas Series and returning
the transformed values. Optional `DISPLAY_NAME` sets the menu label. Files are
sorted by name, so keep the `NN_` prefix if ordering matters.

Applying one records a replayable `TransformColumnStep` whose `function_name`
is the file stem (for example `"02_square"`), so saved sequences, exported
`Sequence.py` files and bulk runs resolve it from this folder headlessly.
Renaming a file breaks sequences that reference the old name.

To have an AI assistant write a transformation for you, attach `AI_GUIDE.md` from
this folder to the chat and give the formula with two or three example values.


## Gallery category

A plugin appears in the Transformation Gallery under a category named after its field. Give it with
`CATEGORY = "XRD"`, or write the display name as `"XRD: Peak Fit"`: the word before the colon becomes the
category and the tile shows only `Peak Fit`. A plugin with neither stays under *Plugins*.
