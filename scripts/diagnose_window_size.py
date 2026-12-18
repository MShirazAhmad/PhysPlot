"""Print which parts of the main window set its minimum size (used by the Windows CI run)."""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from physplot.qt_compat import QtWidgets
from physplot_gui.app.main_window import MainWindow

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
w = MainWindow()
w._set_panels_wanted(True)
w.show()
app.processEvents()
print("window minimumSizeHint", w.minimumSizeHint(), "minimumSize", w.minimumSize(), "font", app.font().family(), app.font().pointSizeF())
rows = []
for child in w.findChildren(QtWidgets.QWidget):
    hint = child.minimumSizeHint()
    if hint.width() > 500 and child.isVisible():
        rows.append((hint.width(), type(child).__name__, child.objectName()))
for width, name, obj in sorted(rows, reverse=True)[:15]:
    print(width, name, obj)
sys.stdout.flush()
os._exit(0)
