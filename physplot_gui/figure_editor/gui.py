import re
import sys
import os
import importlib
import importlib.util
import inspect
from io import BytesIO
from copy import deepcopy

from PyQt6.QtWidgets import (
    QApplication,
    QWidget,
    QSplitter,
    QFileDialog,
    QVBoxLayout,
    QMainWindow,
    QMessageBox,
    QMenu,
    QTabWidget,
    QLabel,
    QSizePolicy,
)
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices, QIcon, QAction, QPixmap

from physplot_gui.figure_editor import (
    __version__,
    ICONS_DIR,
    CURRENT_DIR,
    APP_NAME,
    APP_ICON,
    DOCS_URL,
    ISSUES_URL,
)
from physplot_gui.figure_editor.dialogs.ff_dialogs import (
    NewPluginDialog,
    ExportFigureDialog,
    SaveWorkDialog,
    export_style,
)
from physplot_gui.figure_editor.figure_manager import FigureManager
from physplot_gui.figure_editor.preferences import Preferences, PreferencesDialog


#: PhysPlot: the guide shown above the figure before anything is clicked.
CLICK_GUIDE = (
    "<b>Tip:</b> <b>right-click</b> any part of the plot (a line, the title, an axis, the "
    "legend, the empty area) to change its colour, thickness, text and more. "
    "<b>Double-click</b> a title, axis name or legend entry to type new words. "
    "Where parts overlap, click the same spot again to reach the one underneath. "
    "Made a mistake? <b>Edit &gt; Undo</b> (Ctrl+Z)."
)


def missing_requirements(path) -> list[str]:
    """PhysPlot: requirement names in ``path`` that are not installed (no installing)."""
    from importlib import metadata

    missing = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            requirement = line.split("#", 1)[0].strip()
            if not requirement or requirement.startswith("-"):
                continue
            name = re.split(r"[<>=!~;\[\s]", requirement, maxsplit=1)[0]
            try:
                metadata.version(name)
            except metadata.PackageNotFoundError:
                missing.append(name)
    return missing


class MainWindow(QMainWindow):
    def __init__(self, splash, figure):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(APP_ICON))
        self.setMinimumSize(900, 600)

        self.splash = splash
        # PhysPlot: figure managers whose figure lives in PhysPlot (edited in place), so
        # closing them never asks to save.
        self.linked_managers = set()

        self.preferences = Preferences()
        # PhysPlot: no qdarktheme; the editor runs inside PhysPlot and uses its look.

        self.create_menus()
        self.init_ui(figure)

        self.show()
        if getattr(self, "plugin_errors", None):
            self.statusBar().showMessage(
                "Plugins that could not be loaded (left out of the menu): " + "; ".join(self.plugin_errors)
            )

    def create_menus(self):
        """Creates the menubar at the top of the main window."""
        self.splash.showMessage("Creating Menus...", Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignLeft)
        menubar = self.menuBar()

        file_menu = menubar.addMenu("File")

        new_action = QAction("New", self)
        new_action.setIcon(QIcon(os.path.join(ICONS_DIR, "new_icon.png")))
        new_action.setShortcut("Ctrl+N")
        new_action.triggered.connect(self.new_file)
        file_menu.addAction(new_action)

        open_action = QAction("Open...", self)
        open_action.setIcon(QIcon(os.path.join(ICONS_DIR, "open_icon.png")))
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.open_file)
        file_menu.addAction(open_action)

        self.open_recent_menu = QMenu("Open Recent", self)
        file_menu.addMenu(self.open_recent_menu)
        self.get_recent_files()

        save_action = QAction("Save", self)
        save_action.setIcon(QIcon(os.path.join(ICONS_DIR, "save_icon.png")))
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self.save_file)
        file_menu.addAction(save_action)

        save_as_action = QAction("Save As...", self)
        save_as_action.setIcon(QIcon(os.path.join(ICONS_DIR, "save_as_icon.png")))
        save_as_action.setShortcut("Ctrl+Shift+S")
        save_as_action.triggered.connect(self.save_as_file)
        file_menu.addAction(save_as_action)

        file_menu.addSeparator()

        export_action = QAction("Export Figure...", self)
        export_action.triggered.connect(self.export_figure)
        export_action.setIcon(QIcon(os.path.join(ICONS_DIR, "export_icon.png")))
        export_action.setShortcut("Ctrl+E")
        file_menu.addAction(export_action)

        export_for_menu = file_menu.addMenu("Export for...")
        export_for_menu.setToolTipsVisible(True)
        from .extras import EXPORT_TARGETS

        for target, (ending, _dpi, _width, helptext) in EXPORT_TARGETS.items():
            target_action = QAction(target, self)
            target_action.setToolTip(helptext)
            target_action.triggered.connect(lambda _c=False, t=target: self.export_for_target(t))
            export_for_menu.addAction(target_action)

        export_style_action = QAction("Export Style...", self)
        export_style_action.triggered.connect(self.export_style)
        export_style_action.setIcon(QIcon(os.path.join(ICONS_DIR, "save_as_icon.png")))
        export_style_action.setShortcut("Ctrl+Shift+E")
        file_menu.addAction(export_style_action)

        file_menu.addSeparator()

        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self.quit)
        quit_action.setIcon(QIcon(os.path.join(ICONS_DIR, "quit_icon.png")))
        quit_action.setShortcut("Ctrl+Q")
        file_menu.addAction(quit_action)

        edit_menu = menubar.addMenu("Edit")

        self.undo_action = QAction("Undo", self)
        self.undo_action.setShortcut("Ctrl+Z")
        self.undo_action.triggered.connect(lambda: self.fm.undo())
        edit_menu.addAction(self.undo_action)
        self.redo_action = QAction("Redo", self)
        self.redo_action.setShortcut("Ctrl+Shift+Z")
        self.redo_action.triggered.connect(lambda: self.fm.redo())
        edit_menu.addAction(self.redo_action)
        self.history_menu = edit_menu.addMenu("Go back to an earlier step")
        self.history_menu.aboutToShow.connect(self._fill_history_menu)
        edit_menu.addSeparator()
        edit_menu.aboutToShow.connect(self._update_undo_actions)

        open_plt_action = QAction("Open in Matplotlib", self)
        open_plt_action.triggered.connect(self.try_open_matplotlib)
        open_plt_action.setIcon(QIcon(os.path.join(ICONS_DIR, "open_icon.png")))
        edit_menu.addAction(open_plt_action)

        copy_figure_action = QAction("Copy Figure", self)
        copy_figure_action.triggered.connect(self.copy_figure)
        copy_figure_action.setIcon(QIcon(os.path.join(ICONS_DIR, "copy_icon.png")))
        copy_figure_action.setShortcut("Ctrl+C")
        edit_menu.addAction(copy_figure_action)

        delete_item_action = QAction("Delete Item", self)
        delete_item_action.triggered.connect(lambda: self.fm.delete_obj())
        delete_item_action.setIcon(QIcon(os.path.join(ICONS_DIR, "delete_icon.png")))
        delete_item_action.setShortcut("Del")
        edit_menu.addAction(delete_item_action)

        preferences_action = QAction("Preferences", self)
        preferences_action.triggered.connect(
            lambda: PreferencesDialog(self.preferences, self)
        )
        preferences_action.setIcon(
            QIcon(os.path.join(ICONS_DIR, "preferences_icon.png"))
        )
        edit_menu.addAction(preferences_action)

        self.plugin_menu = menubar.addMenu("Plugins")
        self.plugin_menu.setToolTipsVisible(True)

        self.load_plugins()
        self.plugin_menu.addSeparator()
        open_plugins_folder_action = QAction("Open Plugins Folder...", self)
        open_plugins_folder_action.triggered.connect(
            lambda: QDesktopServices.openUrl(
                QUrl.fromLocalFile(self.preferences.get("plugin_directory"))
            )
        )
        open_plugins_folder_action.setIcon(
            QIcon(os.path.join(ICONS_DIR, "folder_icon.png"))
        )
        self.plugin_menu.addAction(open_plugins_folder_action)
        reload_plugins_action = QAction("Reload Plugins", self)
        reload_plugins_action.triggered.connect(self.reload_plugins)
        reload_plugins_action.setIcon(
            QIcon(os.path.join(ICONS_DIR, "refresh_icon.png"))
        )
        self.plugin_menu.addAction(reload_plugins_action)
        plugins_documentation_action = QAction("Plugins Documentation", self)
        plugins_documentation_action.triggered.connect(
            lambda: QDesktopServices.openUrl(
                QUrl(DOCS_URL)
            )
        )
        plugins_documentation_action.setIcon(
            QIcon(os.path.join(ICONS_DIR, "documentation_icon.png"))
        )
        self.plugin_menu.addAction(plugins_documentation_action)
        new_plugin_action = QAction("New Plugin", self)
        new_plugin_action.triggered.connect(self.new_plugin)
        new_plugin_action.setIcon(QIcon(os.path.join(ICONS_DIR, "new_icon.png")))
        self.plugin_menu.addAction(new_plugin_action)

        help_menu = menubar.addMenu("Help")

        help_action = QAction("PhysPlot Documentation", self)
        help_action.triggered.connect(lambda: QDesktopServices.openUrl(QUrl(DOCS_URL)))
        help_action.setIcon(QIcon(os.path.join(ICONS_DIR, "documentation_icon.png")))
        help_menu.addAction(help_action)

        issue_action = QAction("Report an Issue", self)
        issue_action.triggered.connect(lambda: QDesktopServices.openUrl(QUrl(ISSUES_URL)))
        help_menu.addAction(issue_action)

        what_action = QAction("What does this do? (then click a part of the window)", self)
        what_action.setShortcut("Shift+F1")
        what_action.triggered.connect(self.enter_help_mode)
        help_menu.insertAction(help_action, what_action)
        help_menu.insertSeparator(help_action)

        # Toolbar with the most used actions.
        toolbar = self.addToolBar("Figure")
        toolbar.setMovable(False)
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        toolbar.addAction(export_action)
        toolbar.addAction(export_style_action)
        toolbar.addAction(copy_figure_action)

    def init_ui(self, figure):
        """Initializes the main window."""
        self.splash.showMessage("Initializing UI...", Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignLeft)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setContentsMargins(0, 0, 0, 0)

        self.fm = self._new_manager(figure)
        self.figure_managers = [self.fm]
        self.tab_widget = QTabWidget(tabsClosable=True)
        self.tab_widget.setDocumentMode(True)
        self.tab_widget.currentChanged.connect(self.change_tab)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)
        # PhysPlot: the click guide sits above the tabs and serves every plot tab.
        figure_widget = QWidget()
        figure_layout = QVBoxLayout(figure_widget)
        figure_layout.setContentsMargins(5, 0, 0, 0)
        # PhysPlot: a short guide to click selection above the figure. After a click it
        # names the selected part and, where parts overlap, its place in the cycle.
        self.click_guide = QLabel(CLICK_GUIDE)
        self.click_guide.setWordWrap(True)
        # A thin strip: never take height from the figure.
        self.click_guide.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        self.click_guide.setStyleSheet(
            "background: #eef4fd; color: #0f3a73; border: 1px solid #c9dcf5;"
            "border-radius: 4px; padding: 6px 10px;"
        )
        self.fm.selectionMessage.connect(self.show_click_guide)
        figure_layout.addWidget(self.click_guide, 0)
        self._add_first_time_banner(figure_layout)
        figure_layout.addWidget(self.tab_widget, 1)  # the figure takes all spare height
        self.tab_widget.addTab(self._tab_page(self.fm), "New Figure")

        self.fe = self.fm.fe
        self.pi = self.fm.pi

        self.left_splitter = QSplitter(Qt.Orientation.Vertical)
        self.left_splitter.setContentsMargins(0, 0, 5, 0)
        self.left_splitter.addWidget(self.fe)

        self.left_splitter.addWidget(self.pi)
        splitter.addWidget(self.left_splitter)
        splitter.addWidget(figure_widget)
        # PhysPlot: a side panel wide enough for property names and values, with more
        # room for the Property Inspector than for the tree.
        self.left_splitter.setMinimumWidth(320)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([400, 900])
        self.left_splitter.setSizes([260, 440])

        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        main_layout.addWidget(splitter)
        self.setCentralWidget(main_widget)

    def _new_manager(self, figure) -> FigureManager:
        """A FigureManager for ``figure`` wired to the status bar and the click guide."""
        manager = FigureManager(self.preferences, figure)
        manager.selectionMessage.connect(lambda text: self.statusBar().showMessage(text))
        manager.editError.connect(lambda text: self.statusBar().showMessage(text, 8000))
        if getattr(self, "click_guide", None) is not None:
            manager.selectionMessage.connect(self.show_click_guide)
        return manager

    def enter_help_mode(self) -> None:
        """PhysPlot: turn the pointer into a question mark; clicking a part explains it in words."""
        from PyQt6.QtWidgets import QWhatsThis

        from ..widgets.accessibility import copy_tooltips_to_help

        texts = [
            (self.fm.canvas, "The plot. Click a line, the title, an axis or the legend to select it and get a "
                             "small bar of choices. Right-click for the full list. Double-click a title or axis "
                             "name to type new words. Ctrl+Z takes back the last change."),
            (getattr(self.fm, "fe", None), "A list of every part of the plot. Click a name to select that part."),
            (getattr(self.fm, "pi", None), "Every detailed setting of the selected part. Most people only need "
                                           "the bar or the right-click menu instead."),
            (self.click_guide, "A reminder of how to change the plot. It also says what you have selected."),
            (self.fm.floating_bar, "Choices for the part you clicked. Press a name; More has the rest."),
        ]
        for widget, text in texts:
            if widget is not None and not widget.whatsThis():
                widget.setWhatsThis(text)
        copy_tooltips_to_help(self)
        QWhatsThis.enterWhatsThisMode()

    def _add_first_time_banner(self, layout) -> None:
        """PhysPlot: a three-line "how to start" box shown until the person presses *Got it*."""
        from PyQt6.QtCore import QSettings
        from PyQt6.QtWidgets import QHBoxLayout, QPushButton, QWidget

        settings = QSettings("PhysLab", "PhysPlot")
        self.first_time_banner = None
        if str(settings.value("tour/seen", "false")).lower() == "true":
            return
        banner = QWidget()
        row = QHBoxLayout(banner)
        row.setContentsMargins(6, 4, 6, 4)
        text = QLabel(
            "<b>First time here?</b> &nbsp; 1. <b>Click</b> any part of the plot (a line, the title, the legend). "
            "&nbsp; 2. Press what you want in the little bar that appears, or <b>right-click</b> for more. "
            "&nbsp; 3. Made a mistake? Press <b>Ctrl+Z</b>."
        )
        text.setWordWrap(True)
        gotit = QPushButton("Got it")

        def dismiss():
            settings.setValue("tour/seen", "true")
            banner.hide()

        gotit.clicked.connect(dismiss)
        row.addWidget(text, 1)
        row.addWidget(gotit, 0)
        banner.setStyleSheet("background:#fff7d6;border:1px solid #e0c46c;border-radius:6px;")
        layout.addWidget(banner, 0)
        self.first_time_banner = banner

    def _fill_history_menu(self) -> None:
        """List every edit made so far; choosing one takes the plot back to just after it."""
        history = self.fm.history
        self.history_menu.clear()
        labels = history.done_labels()
        start = self.history_menu.addAction("The plot as it was when opened")
        start.triggered.connect(lambda _c=False: history.go_back_to(0))
        for number, label in enumerate(labels, start=1):
            action = self.history_menu.addAction(f"{number}. {label}")
            action.triggered.connect(lambda _c=False, n=number: history.go_back_to(n))
        if not labels:
            start.setEnabled(False)

    def _update_undo_actions(self) -> None:
        """Name the edit Undo and Redo would act on, and grey them out when there is none."""
        history = self.fm.history
        self.undo_action.setText(f"Undo {history.undo_label}" if history.undo_label else "Undo")
        self.undo_action.setEnabled(history.undo_label is not None)
        self.redo_action.setText(f"Redo {history.redo_label}" if history.redo_label else "Redo")
        self.redo_action.setEnabled(history.redo_label is not None)

    def add_figure_tab(self, figure, title: str, linked: bool = True) -> FigureManager:
        """PhysPlot: show ``figure`` (edited in place) in a new tab and select it.

        PhysPlot opens every plot this way, so one Figure Editor window holds all plots,
        one tab each. ``linked`` figures live in PhysPlot: closing their tab never asks to
        save.
        """
        manager = self._new_manager(figure)
        self.figure_managers.append(manager)
        if linked:
            self.linked_managers.add(manager)
        self.tab_widget.addTab(self._tab_page(manager), title)
        self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
        return manager

    @staticmethod
    def _tab_page(manager) -> QWidget:
        """PhysPlot: a tab with Matplotlib's navigation toolbar (home, back/forward, pan,
        zoom, subplots, save) above the figure, as PhysPlot's old plot window had.

        While pan or zoom is on, clicks drive it instead of selecting parts.
        """
        from matplotlib.backends.backend_qtagg import NavigationToolbar2QT

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        manager.navigation_toolbar = NavigationToolbar2QT(manager.canvas, page)
        layout.addWidget(manager.navigation_toolbar, 0)
        layout.addWidget(manager.canvas, 1)
        return page

    def manager_for(self, figure) -> FigureManager | None:
        """PhysPlot: the tab's FigureManager that edits ``figure``, or None."""
        return next((manager for manager in self.figure_managers if manager.figure is figure), None)

    def new_file(self):
        new_fm = self._new_manager(None)
        self.figure_managers.append(new_fm)

        self.tab_widget.addTab(self._tab_page(new_fm), "New Figure")
        self.tab_widget.setCurrentIndex(self.tab_widget.count() - 1)
        new_fm.updateLabel.connect(
            lambda label: self.tab_widget.setTabText(
                self.tab_widget.currentIndex(), label
            )
        )

    def open_file(self):
        if not self.check_for_save(self.fm):
            return
        options = QFileDialog.Options()
        file_name, _ = QFileDialog.getOpenFileName(
            self, "Open File", "", "Figure Files (*.pkl)", options=options
        )
        if file_name:
            self.fm.file_name = file_name
            try:
                self.fm.load_figure(self.fm.file_name)
            except Exception as e:
                msgbox = QMessageBox()
                msgbox.setIcon(QMessageBox.Icon.Critical)
                msgbox.setWindowTitle("File Error")
                msgbox.setText("Failed to open file.")
                msgbox.setInformativeText(str(e))
                msgbox.exec()
                return
            tab_title = (
                self.fm.file_name.split("/")[-1]
                if self.fm.file_name is not None
                else "New Figure"
            )
            self.tab_widget.setTabText(self.tab_widget.currentIndex(), tab_title)

    def save_file(self):
        if self.fm.file_name is None:
            self.save_as_file()
        else:
            self.fm.save_figure(self.fm.file_name)
        self.update_recent_files()
        self.tab_widget.setTabText(
            self.tab_widget.currentIndex(),
            (
                self.fm.file_name.split("/")[-1]
                if self.fm.file_name is not None
                else "New Figure"
            ),
        )

    def save_as_file(self):
        options = QFileDialog.Options()
        file_name, _ = QFileDialog.getSaveFileName(
            self, "Save File", "", "Figure Files (*.pkl)", options=options
        )
        if file_name:
            self.fm.file_name = file_name
            self.fm.save_figure(self.fm.file_name)
        self.update_recent_files()

    def show_click_guide(self, message):
        """PhysPlot: show what a click selected, with the cycling hint where parts overlap."""
        if message.startswith(("Undone:", "Done again:", "Nothing to", "Result:")):
            self.click_guide.setText(f"<b>{message}</b><br>{CLICK_GUIDE}")
        elif re.search(r"\(\d+ of \d+, click again", message):
            self.click_guide.setText(
                f"<b>Selected:</b> {message}<br>"
                "Click the same spot again to move to the next part there; after the last "
                "part it starts again from the top. Click somewhere else to start over."
            )
        else:
            self.click_guide.setText(f"<b>Selected:</b> {message}<br>{CLICK_GUIDE}")

    def export_figure(self, start_name="figure"):
        """Export the figure: ask for the format (PNG, PDF, SVG ...), the size (width x height) and the file name."""
        ExportFigureDialog(self.fm.figure, self.preferences, self, start_name=start_name).exec()

    def export_for_target(self, target):
        """Save the figure sized and formatted for ``target`` (email, Word, slide, print, journal)."""
        from .extras import EXPORT_TARGETS, export_for

        ending = EXPORT_TARGETS[target][0]
        path, _ = QFileDialog.getSaveFileName(self, f"Save for {target.lower()}", f"figure.{ending}",
                                              f"{ending.upper()} (*.{ending})")
        if not path:
            return
        if not path.lower().endswith("." + ending):
            path += "." + ending
        try:
            self.statusBar().showMessage(export_for(self.fm.figure, target, path))
        except Exception as exc:
            QMessageBox.warning(self, "Could not save", f"The picture could not be saved: {exc}")

    def export_style(self):
        """Save only the figure's formatting as a PhysPlot template."""
        written = export_style(self.fm.figure, self)
        if written:
            self.statusBar().showMessage(f"Style saved: {written}")

    def load_plugins(self, reload=False):
        self.splash.showMessage("Loading Plugins...", Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignLeft)
        if reload:
            actions = self.plugin_menu.actions()
            total_actions = len(actions)
            actions_to_remove = actions[: total_actions - 3]

            for action in actions_to_remove:
                self.plugin_menu.removeAction(action)

        self.plugin_errors = []
        plugin_dir = self.preferences.get("plugin_directory")
        plugin_requirements_filepath = self.preferences.get("plugin_requirements")
        # PhysPlot: plugins run on PhysPlot's own Python and libraries. Nothing is
        # installed at run time (upstream ran "pip install -r" here on every start, which
        # could change the versions PhysPlot is tested with); a plugin whose requirement is
        # missing is reported instead.
        if plugin_requirements_filepath and os.path.exists(plugin_requirements_filepath):
            missing = missing_requirements(plugin_requirements_filepath)
            if missing:
                self.plugin_errors.append(
                    "plugin requirements not installed in PhysPlot's Python: " + ", ".join(missing)
                )

        # PhysPlot: built-in plugins come from ``plugin_dir``; PhysPlot's own plugins are
        # loaded in place from the folders in PHYSPLOT_FIGURE_EDITOR_PLUGIN_DIRS (a later
        # folder's file replaces an earlier one of the same name).
        plugin_files = {}
        if os.path.exists(plugin_dir):
            for file_name in os.listdir(plugin_dir):
                plugin_files[file_name] = None
        for extra_dir in os.environ.get("PHYSPLOT_FIGURE_EDITOR_PLUGIN_DIRS", "").split(os.pathsep):
            if extra_dir and os.path.isdir(extra_dir):
                for file_name in os.listdir(extra_dir):
                    if file_name.endswith(".py"):
                        plugin_files[file_name] = os.path.join(extra_dir, file_name)

        for file_name, file_path in sorted(plugin_files.items()):
            if file_name.endswith(".py") and file_name != "__init__.py":
                module_name = file_name[:-3]
                try:
                    full_name = f"physplot_gui.figure_editor.plugins.{module_name}"
                    if file_path is None:
                        module = importlib.import_module(full_name)
                    else:
                        spec = importlib.util.spec_from_file_location(full_name, file_path)
                        module = importlib.util.module_from_spec(spec)
                        sys.modules[full_name] = module
                        spec.loader.exec_module(module)
                    if reload and file_path is None:
                        module = importlib.reload(module)
                    classes = [
                        cls
                        for cls in inspect.getmembers(module, inspect.isclass)
                        if cls[1].__module__ == module.__name__
                    ]
                    for cls in classes:
                        cls = cls[1]
                        if isinstance(cls, type):
                            action = QAction(cls.name, self)
                            if hasattr(cls, "tooltip"):
                                action.setToolTip(cls.tooltip)
                            if hasattr(cls, "icon"):
                                action.setIcon(QIcon(cls.icon))
                            action.triggered.connect(
                                lambda _, obj=cls: self.run_plugin(obj)
                            )
                            if reload:
                                if hasattr(cls, "submenu"):
                                    submenu_exists = False
                                    for submenu in self.plugin_menu.actions():
                                        if submenu.text() == cls.submenu:
                                            submenu_exists = True
                                            break
                                    if not submenu_exists:
                                        submenu = self.plugin_menu.insertMenu(
                                            self.plugin_menu.actions()[
                                                len(self.plugin_menu.actions()) - 3
                                            ],
                                            QMenu(cls.submenu),
                                        )
                                        submenu.menu().addAction(action)
                                    else:
                                        submenu.menu().addAction(action)
                                else:
                                    self.plugin_menu.insertAction(
                                        self.plugin_menu.actions()[
                                            len(self.plugin_menu.actions()) - 3
                                        ],
                                        action,
                                    )
                            else:
                                if hasattr(cls, "submenu"):
                                    submenu_exists = False
                                    for submenu in self.plugin_menu.actions():
                                        if submenu.text() == cls.submenu:
                                            submenu_exists = True
                                            break
                                    if not submenu_exists:
                                        submenu = self.plugin_menu.addMenu(cls.submenu)
                                        submenu.setToolTipsVisible(True)
                                        submenu.addAction(action)
                                    else:
                                        submenu.menu().addAction(action)
                                else:
                                    self.plugin_menu.addAction(action)
                except Exception as e:
                    # PhysPlot: the editor still opens; the status bar names the plugin.
                    self.plugin_errors.append(f"{file_name}: {e}")

        if reload:
            self.plugin_menu.insertSeparator(
                self.plugin_menu.actions()[len(self.plugin_menu.actions()) - 3]
            )

    def run_plugin(self, plugin_class):
        selected_obj = self.fm.selected_obj
        if not selected_obj:
            self.statusBar().showMessage("Select a part of the figure first, then choose the command.")
            return
        if selected_obj:
            plugin = plugin_class()
            # PhysPlot: the editor runs inside PhysPlot, so an error in a plugin must not
            # escape (PyQt6 can abort the whole application on an unhandled exception).
            try:
                plugin.run(selected_obj)
                self.fm.canvas.draw()  # a plugin's change can fail only when drawn
            except Exception as exc:
                import traceback

                box = QMessageBox(self)
                box.setIcon(QMessageBox.Icon.Warning)
                box.setWindowTitle("Plugin Error")
                box.setText(f"The command \u201c{getattr(plugin_class, 'name', plugin_class.__name__)}\u201d failed.")
                box.setInformativeText(str(exc))
                box.setDetailedText(traceback.format_exc())
                box.exec()
                return
            self.fm.unsaved_changes = True
            self.fm.fe.build_tree(self.fm.figure, selected_obj)

    def reload_plugins(self):
        actions = self.plugin_menu.actions()
        total_actions = len(actions)
        actions_to_remove = actions[: total_actions - 4]

        for action in actions_to_remove:
            self.plugin_menu.removeAction(action)

        self.load_plugins(reload=True)

    def new_plugin(self):
        """Creates a new plugin file from the template and opens it in the default app."""
        template_filename = os.path.join(
            CURRENT_DIR, "resources/templates/plugin_template.py"
        )
        plugin_dir = self.preferences.get("plugin_directory")
        new_plugin_filename = os.path.join(plugin_dir, "new_plugin.py")
        with open(template_filename, "r") as template_file:
            template = template_file.read()
        with open(new_plugin_filename, "w") as new_plugin_file:
            new_plugin_file.write(template)
        self.reload_plugins()

        NewPluginDialog(new_plugin_filename, plugin_dir)

    def copy_figure(self):
        buf = BytesIO()
        self.fm.figure.savefig(buf, format="png")
        buf.seek(0)
        image = QPixmap()
        image.loadFromData(buf.getvalue(), "PNG")

        clipboard = QApplication.clipboard()
        clipboard.setPixmap(image)
        buf.close()

    def get_recent_files(self):
        self.open_recent_menu.clear()
        for file in self.preferences.get("recent_files"):
            action = QAction(file, self)
            action.triggered.connect(lambda _, file=file: self.open_recent_file(file))
            self.open_recent_menu.addAction(action)

    def open_recent_file(self, file):
        if not self.check_for_save(self.fm):
            return
        self.fm.file_name = file
        self.fm.load_figure(self.fm.file_name)
        tab_title = (
            self.fm.file_name.split("/")[-1]
            if self.fm.file_name is not None
            else "New Figure"
        )
        self.tab_widget.setTabText(self.tab_widget.currentIndex(), tab_title)

    def update_recent_files(self):
        recent_files = self.preferences.get("recent_files")
        if self.fm.file_name in recent_files:
            recent_files.remove(self.fm.file_name)
        else:
            if len(recent_files) >= 5:
                recent_files.pop()
        recent_files.insert(0, self.fm.file_name)
        self.preferences.set("recent_files", recent_files)
        self.get_recent_files()

        print(f"Updated recent files: {recent_files}")

    def change_tab(self, index):
        try:
            self.fm = self.figure_managers[index]
            self.fe = self.fm.fe
            self.pi = self.fm.pi
            if self.left_splitter.widget(0) is not self.fe:
                self.left_splitter.replaceWidget(0, self.fe)
            if self.left_splitter.widget(1) is not self.pi:
                self.left_splitter.replaceWidget(1, self.pi)
        except AttributeError:
            pass

    def close_tab(self, index):
        if not self.check_for_save(self.figure_managers[index]):
            return
        manager = self.figure_managers.pop(index)
        self.linked_managers.discard(manager)
        self.tab_widget.removeTab(index)
        if not self.figure_managers:  # PhysPlot: the last plot closed closes the window
            self.close()

    def quit(self):
        if not self.check_for_save(self.fm):
            return
        else:
            self.close()

    def closeEvent(self, event):
        for fm in self.figure_managers:
            if not self.check_for_save(fm):
                event.ignore()
                return
        event.accept()

    def check_for_save(self, fm):
        if fm in self.linked_managers:
            return True
        if fm.unsaved_changes:
            res = SaveWorkDialog(fm.file_name)
            if res == QMessageBox.StandardButton.Save:
                self.save_file()
            elif res == QMessageBox.StandardButton.Discard:
                pass
            elif res == QMessageBox.StandardButton.Cancel:
                return False
        return True
    
    def try_open_matplotlib(self):
        try:
            # import matplotlib.pyplot as plt
            # plt.show()
            figure = deepcopy(self.fm.figure)
            figure.show()
        except Exception as e:
            msgbox = QMessageBox()
            msgbox.setIcon(QMessageBox.Icon.Critical)
            msgbox.setWindowTitle("Matplotlib Error")
            msgbox.setText("Failed to open Matplotlib.")
            msgbox.setInformativeText(str(e))
            msgbox.exec()
