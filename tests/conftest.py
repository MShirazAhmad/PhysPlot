"""Test setup shared by every test file.

Settings (``QSettings``: text size, high contrast, "first time" banner...) are kept in a throw-away
folder, so a test can never change the settings of the PhysPlot installed on this computer, and the
user's own settings never change a test.
"""

import isolated_settings  # noqa: F401  (must come before anything from physplot_gui)
