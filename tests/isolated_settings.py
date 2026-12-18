"""Keep QSettings out of the installed PhysPlot's real settings.

``QSettings.setDefaultFormat`` does not reach ``QSettings("PhysLab", "PhysPlot")`` on macOS (it
stays in the native preferences), so the class itself is replaced by one that always uses an INI
file in a throw-away folder. Import this module before anything from ``physplot_gui``.
"""
import tempfile

from PyQt6 import QtCore

_FOLDER = tempfile.mkdtemp(prefix="physplot_isolated_settings_")
_Original = QtCore.QSettings
_Original.setDefaultFormat(_Original.Format.IniFormat)
_Original.setPath(_Original.Format.IniFormat, _Original.Scope.UserScope, _FOLDER)


class IsolatedSettings(_Original):
    def __init__(self, *args):
        if len(args) == 2 and all(isinstance(a, str) for a in args):
            super().__init__(_Original.Format.IniFormat, _Original.Scope.UserScope, *args)
        else:
            super().__init__(*args)


QtCore.QSettings = IsolatedSettings
