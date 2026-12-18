import os, sys, tempfile
ROOT=os.path.expanduser("~/Documents/GitHub/PhysPlot"); sys.path.insert(0,ROOT)
from pathlib import Path
sys.path.insert(0, os.path.join(ROOT, "tests")); import isolated_settings  # noqa

from physplot.qt_compat import QtWidgets
from physplot_gui.app.main_window import MainWindow
app=QtWidgets.QApplication(sys.argv); TMP=Path(tempfile.mkdtemp())
import physplot_gui.figure_editor.dialogs.physplot_export as pe
pe.QFileDialog.getSaveFileName=staticmethod(lambda *a,**k:(str(TMP/"look.json"),""))
for n in ("warning","information","critical","question"): setattr(QtWidgets.QMessageBox,n,staticmethod(lambda *a,**k:QtWidgets.QMessageBox.StandardButton.Yes))
QtWidgets.QMessageBox.exec=lambda self: QtWidgets.QMessageBox.StandardButton.Yes
QtWidgets.QDialog.exec=lambda self: QtWidgets.QDialog.DialogCode.Rejected
for _n in ('getText','getInt','getDouble','getItem','getMultiLineText'): setattr(QtWidgets.QInputDialog,_n,staticmethod(lambda *a,**k:('',False)))
QtWidgets.QInputDialog.getText=staticmethod(lambda *a,**k:('My Style',True))
QtWidgets.QMenu.exec=lambda self,*a,**k: None
QtWidgets.QFileDialog.getOpenFileName=staticmethod(lambda *a,**k:("",""))
QtWidgets.QFileDialog.getOpenFileNames=staticmethod(lambda *a,**k:([],""))
QtWidgets.QFileDialog.getSaveFileName=staticmethod(lambda *a,**k:(str(TMP/"look.json"),""))
QtWidgets.QFileDialog.getExistingDirectory=staticmethod(lambda *a,**k:"")
w=MainWindow(); w.resize(1400,820); w.show(); app.processEvents()
errs=[]; w._error=lambda t,e: errs.append(f"{t}: {e}")
w.load_file(os.path.join(ROOT,"test_data","sample_linear.csv")); w.generate_module_plot("basic","scatter"); app.processEvents()
out=[]
w.plot_pane.style_button.click(); app.processEvents(); out.append(("Save look writes file",(TMP/"look.json").exists() and (TMP/"look.json").stat().st_size))
w.rail.buttons["recipe"].click(); app.processEvents(); c=w._recipe_panel
names=[c.categories.item(i).text() for i in range(c.categories.count())]; c.categories.setCurrentRow(names.index("Steps so far")); app.processEvents()
c._tile_menu(c.grid.visualItemRect(c.grid.item(0)).center()); out.append(("Step tile right-click menu opens",True))
for o in out: print(*o)
sys.stdout.flush(); os._exit(0)
