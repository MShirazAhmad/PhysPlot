"""The *Do the same on a folder* window: pick files, check them first, run, read what happened to each."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from physplot.bulk import list_input_files, run_folder_report, write_report
from physplot.qt_compat import QtCore, QtWidgets

OK_TEXT = "Done"


class FolderRunDialog(QtWidgets.QDialog):
    """Run the recorded steps on every chosen file of a folder, one result folder per file."""

    def __init__(self, window, parent=None):
        super().__init__(parent or window)
        self.window_ = window
        self.setWindowTitle("Do the same on a folder")
        self.resize(720, 640)
        self._cancel = False
        self._running = False
        self.report: list[dict] = []
        layout = QtWidgets.QVBoxLayout(self)

        intro = QtWidgets.QLabel(
            "Every file you tick gets the steps recorded so far (the first step that opens a file is replaced "
            "by that file). Each file's results go into their own folder.")
        intro.setWordWrap(True)
        layout.addWidget(intro)

        form = QtWidgets.QGridLayout()
        self.input_edit = QtWidgets.QLineEdit()
        self.input_edit.setPlaceholderText("Folder with the files to process")
        self.output_edit = QtWidgets.QLineEdit()
        self.output_edit.setPlaceholderText("Folder where the results go")
        self.input_browse = QtWidgets.QPushButton("Choose…")
        self.output_browse = QtWidgets.QPushButton("Choose…")
        form.addWidget(QtWidgets.QLabel("Files from"), 0, 0)
        form.addWidget(self.input_edit, 0, 1)
        form.addWidget(self.input_browse, 0, 2)
        form.addWidget(QtWidgets.QLabel("Results to"), 1, 0)
        form.addWidget(self.output_edit, 1, 1)
        form.addWidget(self.output_browse, 1, 2)
        layout.addLayout(form)
        self.input_browse.clicked.connect(self._browse_input)
        self.output_browse.clicked.connect(self._browse_output)
        self.input_edit.editingFinished.connect(self.refresh_files)

        row = QtWidgets.QHBoxLayout()
        row.addWidget(QtWidgets.QLabel("Files"))
        self.all_button = QtWidgets.QPushButton("Tick all")
        self.none_button = QtWidgets.QPushButton("Tick none")
        row.addStretch(1)
        row.addWidget(self.all_button)
        row.addWidget(self.none_button)
        layout.addLayout(row)
        self.files = QtWidgets.QListWidget()
        self.files.itemChanged.connect(lambda _i: self._enable())
        layout.addWidget(self.files, 1)
        self.all_button.clicked.connect(lambda: self._tick_all(True))
        self.none_button.clicked.connect(lambda: self._tick_all(False))

        self.keep_going = QtWidgets.QCheckBox("Keep going when a file fails (a list at the end says which and why)")
        self.keep_going.setChecked(True)
        layout.addWidget(self.keep_going)

        buttons = QtWidgets.QHBoxLayout()
        self.check_button = QtWidgets.QPushButton("Check first (writes nothing)")
        self.run_button = QtWidgets.QPushButton("Run")
        self.cancel_button = QtWidgets.QPushButton("Stop")
        self.open_button = QtWidgets.QPushButton("Open results folder")
        self.close_button = QtWidgets.QPushButton("Close")
        self.check_button.setToolTip("Run the steps on each ticked file without saving anything, to find files that would fail.")
        self.run_button.setToolTip("Run the steps on each ticked file and save the results.")
        self.cancel_button.setToolTip("Stop after the file being processed.")
        for button in (self.check_button, self.run_button, self.cancel_button, self.open_button):
            buttons.addWidget(button)
        buttons.addStretch(1)
        buttons.addWidget(self.close_button)
        layout.addLayout(buttons)
        self.check_button.clicked.connect(lambda: self.run(dry=True))
        self.run_button.clicked.connect(lambda: self.run(dry=False))
        self.cancel_button.clicked.connect(self._stop)
        self.open_button.clicked.connect(self.open_results)
        self.close_button.clicked.connect(self.close)

        self.progress = QtWidgets.QProgressBar()
        self.progress.setTextVisible(True)
        layout.addWidget(self.progress)
        self.summary = QtWidgets.QLabel("")
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.results = QtWidgets.QListWidget()
        self.results.setMaximumHeight(150)
        layout.addWidget(self.results)
        self._enable()

    # -- fields -------------------------------------------------------------
    def steps(self) -> list:
        return list(self.window_.state.pp.workflow)

    def set_folders(self, source: str, target: str | None = None) -> None:
        self.input_edit.setText(str(source))
        if target:
            self.output_edit.setText(str(target))
        self.refresh_files()

    def _browse_input(self) -> None:
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, "Folder with the files to process")
        if folder:
            self.set_folders(folder, self.output_edit.text() or str(Path(folder) / "PhysPlot results"))

    def _browse_output(self) -> None:
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, "Folder where the results go (one folder per file)")
        if folder:
            self.output_edit.setText(folder)
            self._enable()

    def refresh_files(self) -> None:
        self.files.clear()
        folder = Path(self.input_edit.text().strip())
        if folder.is_dir():
            try:
                found = list_input_files(self.steps(), folder)
            except Exception as exc:
                self.summary.setText(f"Could not read the folder: {exc}")
                found = []
            for path in found:
                item = QtWidgets.QListWidgetItem(path.name)
                item.setData(QtCore.Qt.ItemDataRole.UserRole, str(path))
                item.setFlags(item.flags() | QtCore.Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(QtCore.Qt.CheckState.Checked)
                self.files.addItem(item)
            self.summary.setText(f"{len(found)} matching file(s) found." if found else
                                 "No file in this folder matches the file type of the first step.")
        self._enable()

    def _tick_all(self, on: bool) -> None:
        state = QtCore.Qt.CheckState.Checked if on else QtCore.Qt.CheckState.Unchecked
        for index in range(self.files.count()):
            self.files.item(index).setCheckState(state)

    def chosen_files(self) -> list[Path]:
        return [Path(self.files.item(i).data(QtCore.Qt.ItemDataRole.UserRole)) for i in range(self.files.count())
                if self.files.item(i).checkState() == QtCore.Qt.CheckState.Checked]

    def _enable(self) -> None:
        have_steps = bool(self.steps())
        ready = have_steps and bool(self.chosen_files()) and not self._running
        self.check_button.setEnabled(ready)
        self.run_button.setEnabled(ready and bool(self.output_edit.text().strip()))
        self.cancel_button.setEnabled(self._running)
        self.open_button.setEnabled(bool(self.report) and any(r.get("output") for r in self.report))
        if not have_steps:
            self.summary.setText("There are no recorded steps yet. Open a file and do something to it first.")

    # -- running ------------------------------------------------------------
    def _stop(self) -> None:
        self._cancel = True

    def run(self, dry: bool = False) -> list[dict]:
        files = self.chosen_files()
        if not files or not self.steps():
            return []
        out = None if dry else self.output_edit.text().strip()
        self._cancel = False
        self._running = True
        self.report = []
        self.results.clear()
        self.progress.setRange(0, len(files))
        self.progress.setValue(0)
        self._enable()

        def progress(index, total, path):
            self.progress.setValue(index)
            self.progress.setFormat(f"{index + 1} of {total}: {path.name}")
            QtWidgets.QApplication.processEvents()
            return not self._cancel

        try:
            self.report = run_folder_report(
                self.steps(), self.input_edit.text().strip(), out, files=files,
                stop_on_error=not self.keep_going.isChecked(), progress=progress)
        finally:
            self._running = False
        self.progress.setValue(len(files))
        self.progress.setFormat("")
        self._show_report(dry)
        if out and self.report:
            try:
                write_report(self.report, out)
            except OSError:
                pass
        self._enable()
        return self.report

    def _show_report(self, dry: bool) -> None:
        counts = {"ok": 0, "failed": 0, "cancelled": 0}
        self.results.clear()
        for row in self.report:
            counts[row["status"]] += 1
            name = Path(row["file"]).name
            if row["status"] == "ok":
                text = f"{name}: {'would work' if dry else OK_TEXT}"
            elif row["status"] == "failed":
                text = f"{name}: failed. {row['error'].splitlines()[0] if row['error'] else ''}"
            else:
                text = f"{name}: not run (stopped)"
            self.results.addItem(text)
        verb = "Check finished" if dry else "Finished"
        parts = [f"{counts['ok']} {'would work' if dry else 'done'}"]
        if counts["failed"]:
            parts.append(f"{counts['failed']} failed")
        if counts["cancelled"]:
            parts.append(f"{counts['cancelled']} not run")
        extra = "" if dry else " A list of all files is saved as run_summary.csv in the results folder."
        self.summary.setText(f"{verb}: " + ", ".join(parts) + "." + extra)
        self.window_.status.set_message(f"Folder run: {', '.join(parts)}")

    def open_results(self) -> None:
        folder = self.output_edit.text().strip()
        if not folder or not Path(folder).is_dir():
            return
        if sys.platform == "darwin":
            subprocess.Popen(["open", folder])
        elif os.name == "nt":
            os.startfile(folder)  # type: ignore[attr-defined]
        else:
            subprocess.Popen(["xdg-open", folder])
