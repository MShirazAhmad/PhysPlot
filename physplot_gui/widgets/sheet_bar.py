"""The table tabs under the spreadsheet, like sheets in Excel: Table1, Table2 ...

Click a tab to open that table; the **+** adds a new one; double-click a tab to rename it; right-click
for rename, duplicate, export and delete. The widget only shows and reports; the main window keeps the
tables (:meth:`MainWindow.new_sheet` and friends).
"""

from __future__ import annotations

from physplot.qt_compat import QtCore, QtGui, QtWidgets, Signal

STYLE = """
QFrame#SheetBar { background: #eef1f6; border: 1px solid #d8dde6; border-top: none;
                  border-bottom-left-radius: 8px; border-bottom-right-radius: 8px; }
QTabBar#SheetTabs { background: transparent; }
QTabBar#SheetTabs::tab { background: transparent; color: #475569; border: none; border-top: 2px solid transparent;
                         padding: 5px 16px; margin: 0 1px; min-width: 56px; font-weight: 600; }
QTabBar#SheetTabs::tab:hover { background: #e2e8f0; }
QTabBar#SheetTabs::tab:selected { background: #ffffff; color: #0b65d8; border-top: 2px solid #0b65d8;
                                  border-bottom-left-radius: 6px; border-bottom-right-radius: 6px; }
QToolButton#SheetAdd { background: transparent; border: 1px solid #cbd5e1; border-radius: 11px; color: #475569;
                       font-size: 15px; font-weight: 700; }
QToolButton#SheetAdd:hover { background: #0b65d8; border-color: #0b65d8; color: white; }
"""


class _Tabs(QtWidgets.QTabBar):
    rename_requested = Signal(int)

    def mouseDoubleClickEvent(self, event):  # noqa: N802 (Qt name)
        index = self.tabAt(event.position().toPoint())
        if index >= 0:
            self.rename_requested.emit(index)
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


class SheetBar(QtWidgets.QFrame):
    current_changed = Signal(int)
    add_requested = Signal()
    renamed = Signal(int, str)
    delete_requested = Signal(int)
    duplicate_requested = Signal(int)
    export_requested = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("SheetBar")
        self.setStyleSheet(STYLE)
        row = QtWidgets.QHBoxLayout(self)
        row.setContentsMargins(8, 0, 8, 0)
        row.setSpacing(6)
        self.tabs = _Tabs()
        self.tabs.setObjectName("SheetTabs")
        self.tabs.setShape(QtWidgets.QTabBar.Shape.RoundedSouth)
        self.tabs.setDrawBase(False)
        self.tabs.setExpanding(False)
        self.tabs.setMovable(True)
        self.tabs.setUsesScrollButtons(True)
        self.tabs.setElideMode(QtCore.Qt.TextElideMode.ElideRight)
        self.tabs.setContextMenuPolicy(QtCore.Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabs.currentChanged.connect(self.current_changed.emit)
        self.tabs.rename_requested.connect(self.start_rename)
        self.tabs.customContextMenuRequested.connect(self._menu)
        self.add_button = QtWidgets.QToolButton()
        self.add_button.setObjectName("SheetAdd")
        self.add_button.setText("+")
        self.add_button.setFixedSize(22, 22)
        self.add_button.setToolTip("Add a new table (Table2, Table3 ...)")
        self.add_button.clicked.connect(lambda _c=False: self.add_requested.emit())
        hint = QtWidgets.QLabel("double-click a tab to rename")
        hint.setStyleSheet("color:#94a3b8;font-size:11px;")
        row.addWidget(self.add_button)
        row.addWidget(self.tabs, 1)
        row.addWidget(hint)
        self.setFixedHeight(34)
        self._editor: QtWidgets.QLineEdit | None = None

    # model -----------------------------------------------------------------------------------------

    def names(self) -> list[str]:
        return [self.tabs.tabText(i) for i in range(self.tabs.count())]

    def add_tab(self, name: str) -> int:
        blocked = self.tabs.blockSignals(True)
        index = self.tabs.addTab(name)
        self.tabs.blockSignals(blocked)
        return index

    def remove_tab(self, index: int) -> None:
        blocked = self.tabs.blockSignals(True)
        self.tabs.removeTab(index)
        self.tabs.blockSignals(blocked)

    def set_current(self, index: int) -> None:
        blocked = self.tabs.blockSignals(True)
        self.tabs.setCurrentIndex(index)
        self.tabs.blockSignals(blocked)

    def set_name(self, index: int, name: str) -> None:
        self.tabs.setTabText(index, name)

    # renaming in place ---------------------------------------------------------------------------------

    def start_rename(self, index: int) -> None:
        self.finish_rename(commit=False)
        rect = self.tabs.tabRect(index)
        editor = QtWidgets.QLineEdit(self.tabs.tabText(index), self.tabs)
        editor.setGeometry(rect.adjusted(2, 3, -2, -3))
        editor.setStyleSheet("QLineEdit{background:white;border:1px solid #0b65d8;border-radius:5px;padding:0 6px;"
                             "font-weight:600;color:#0f172a;}")
        editor.selectAll()
        editor.returnPressed.connect(lambda: self.finish_rename(True, index))
        editor.installEventFilter(self)
        editor.show()
        editor.setFocus()
        self._editor = editor

    def eventFilter(self, watched, event):  # noqa: N802 (Qt name)
        if watched is self._editor:
            if event.type() == QtCore.QEvent.Type.KeyPress and event.key() == QtCore.Qt.Key.Key_Escape:
                self.finish_rename(commit=False)
                return True
            if event.type() == QtCore.QEvent.Type.FocusOut:
                QtCore.QTimer.singleShot(0, lambda: self.finish_rename(commit=False))
        return super().eventFilter(watched, event)

    def finish_rename(self, commit: bool, index: int = -1) -> None:
        editor, self._editor = self._editor, None
        if editor is None:
            return
        text = editor.text().strip()
        editor.hide()
        editor.deleteLater()
        if commit and text and index >= 0:
            self.renamed.emit(index, text)

    def _menu(self, point) -> None:
        index = self.tabs.tabAt(point)
        if index < 0:
            return
        menu = QtWidgets.QMenu(self.tabs)
        menu.addAction("Rename", lambda: self.start_rename(index))
        menu.addAction("Duplicate", lambda: self.duplicate_requested.emit(index))
        menu.addAction("Export this table…", lambda: self.export_requested.emit(index))
        menu.addSeparator()
        menu.addAction("Delete", lambda: self.delete_requested.emit(index))
        menu.exec(self.tabs.mapToGlobal(point))
