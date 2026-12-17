"""Test setup shared by every test file.

Settings (``QSettings``: text size, high contrast, "first time" banner...) are kept in a throw-away
folder, so a test can never change the settings of the PhysPlot installed on this computer, and the
user's own settings never change a test.
"""

import tempfile

from PyQt6.QtCore import QSettings

_FOLDER = tempfile.mkdtemp(prefix="physplot_test_settings_")
QSettings.setDefaultFormat(QSettings.Format.IniFormat)
QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, _FOLDER)
