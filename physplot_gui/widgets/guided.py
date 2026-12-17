"""*Help me calculate* and *Help me draw a plot*: one question per screen, for someone with no computer skills.

Both open as a panel beside the table (not a separate window). Each screen has a question in
plain words, a few big buttons, and **Back** / **Next**. Nothing
is changed until the last screen (*Do it* / *Draw it*), which first says in one sentence what will
happen. After a calculation the new column is in the list, so *Do another calculation* chains one
calculation onto the next (the same as wiring boxes in the Pipeline Builder, without the boxes).
The engines are the ones behind the galleries; this file is only the conversation.
"""

from __future__ import annotations

import pandas as pd

from physplot.core.multi_transforms import MultiTransform, all_multi_transforms
from physplot.qt_compat import QtCore, QtGui, QtWidgets
from physplot_gui.widgets.plot_chooser import availability
from physplot_gui.widgets.start_here import suggest_plots
from physplot_gui.widgets.plot_gallery import plot_type_icon
from physplot_gui.widgets.side_panel import SidePanel
from physplot_gui.widgets.transform_chooser import FRIENDLY, VALUE_OPERATIONS, numeric_columns, preview_single

GOALS = {
    "one": ("Change the numbers in one column", "For example multiply, divide, take the log or square them."),
    "two": ("Combine two columns into a new one", "For example add them, subtract them or divide one by the other."),
    "more": ("Something else", "Slopes, areas under a curve, angles and other special calculations."),
}


class ChoiceButton(QtWidgets.QPushButton):
    """A big answer button whose text wraps to the panel's width (a plain button would widen the panel)."""

    PAD_X, PAD_Y = 10, 7

    def __init__(self, text: str):
        super().__init__(text)
        policy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored, QtWidgets.QSizePolicy.Policy.Preferred)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def _text_rect(self, width: int) -> QtCore.QRect:
        left = self.PAD_X + (self.iconSize().width() + 8 if not self.icon().isNull() else 0)
        return QtCore.QRect(left, self.PAD_Y, max(40, width - left - self.PAD_X), 10000)

    def hasHeightForWidth(self) -> bool:  # noqa: N802 (Qt name)
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802 (Qt name)
        flags = int(QtCore.Qt.TextFlag.TextWordWrap)
        text = self.fontMetrics().boundingRect(self._text_rect(width), flags, self.text()).height()
        icon = self.iconSize().height() if not self.icon().isNull() else 0
        return max(36, text, icon) + 2 * self.PAD_Y

    def sizeHint(self) -> QtCore.QSize:  # noqa: N802 (Qt name)
        width = max(200, self.width())
        return QtCore.QSize(200, self.heightForWidth(width))

    def minimumSizeHint(self) -> QtCore.QSize:  # noqa: N802 (Qt name)
        return QtCore.QSize(80, 36)

    def paintEvent(self, event):  # noqa: N802 (Qt name)
        option = QtWidgets.QStyleOptionButton()
        self.initStyleOption(option)
        option.text = ""
        option.icon = QtGui.QIcon()
        painter = QtWidgets.QStylePainter(self)
        painter.drawControl(QtWidgets.QStyle.ControlElement.CE_PushButton, option)
        if not self.icon().isNull():
            size = self.iconSize()
            pixmap = self.icon().pixmap(size)
            painter.drawPixmap(self.PAD_X, (self.height() - size.height()) // 2, pixmap)
        rect = self._text_rect(self.width())
        rect.setHeight(self.height() - 2 * self.PAD_Y)
        painter.setPen(self.palette().color(QtGui.QPalette.ColorRole.ButtonText if self.isEnabled()
                                            else QtGui.QPalette.ColorRole.PlaceholderText))
        painter.drawText(rect, int(QtCore.Qt.TextFlag.TextWordWrap | QtCore.Qt.AlignmentFlag.AlignVCenter
                                   | QtCore.Qt.AlignmentFlag.AlignLeft), self.text())


def choice_button(text: str, sub: str = "") -> QtWidgets.QPushButton:
    button = ChoiceButton(f"{text}\n{sub}" if sub else text)
    button.setProperty("choice", True)
    button.setCheckable(True)
    return button


class GuidedDialog(SidePanel):
    """Shared frame: step counter, question, body, Back and Next. Subclasses define the screens.

    A panel in the main window's side area (right of the table), in the app's own look.
    """

    def __init__(self, window, title: str, parent=None):
        super().__init__(window, title, parent)
        outer = self.body
        self.step_label = QtWidgets.QLabel()
        self.step_label.setObjectName("Muted")
        self.header_row.insertWidget(1, self.step_label)
        self.heading = QtWidgets.QLabel()
        self.heading.setObjectName("Heading")
        self.heading.setWordWrap(True)
        outer.addWidget(self.heading)
        self.scroll = QtWidgets.QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer.addWidget(self.scroll, 1)
        self.problem = QtWidgets.QLabel()
        self.problem.setObjectName("Problem")
        self.problem.setWordWrap(True)
        outer.addWidget(self.problem)
        row = QtWidgets.QHBoxLayout()
        self.back_button = QtWidgets.QPushButton("Back")
        self.next_button = QtWidgets.QPushButton("Next")
        self.next_button.setProperty("primary", True)
        self.next_button.setDefault(True)
        row.addWidget(self.back_button)
        row.addStretch(1)
        row.addWidget(self.next_button)
        outer.addLayout(row)
        self.back_button.clicked.connect(self.back)
        self.next_button.clicked.connect(self.forward)
        self.history: list = []
        self.current = None
        self._on_next = None

    # frame ----------------------------------------------------------------------------------

    def show_screen(self, builder, number: int, total: int, heading: str, next_text: str = "Next",
                    can_go_on: bool = True, remember: bool = True) -> QtWidgets.QVBoxLayout:
        """Start a new screen; returns its (empty) layout for the subclass to fill."""
        if remember and self.current is not None and self.current is not builder:
            self.history.append(self.current)
        self.current = builder
        self.step_label.setText(f"Step {number} of {total}")
        self.heading.setText(heading)
        self.problem.setText("")
        body = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(body)
        layout.setContentsMargins(0, 0, 4, 0)
        layout.setSpacing(6)
        self.scroll.setWidget(body)
        self.next_button.setText(next_text)
        self.next_button.setEnabled(can_go_on)
        self.back_button.setVisible(bool(self.history))
        return layout

    def back(self) -> None:
        if self.history:
            self.current = None
            self.history.pop()()

    def forward(self) -> None:
        if self._on_next is not None:
            self._on_next()

    def explain(self, text: str, layout) -> None:
        label = QtWidgets.QLabel(text)
        label.setWordWrap(True)
        layout.addWidget(label)

    def choices(self, layout, items, on_pick) -> list[QtWidgets.QPushButton]:
        """Big buttons where exactly one stays pressed; ``items`` are (key, text, sub)."""
        group = QtWidgets.QButtonGroup(self)
        group.setExclusive(True)
        buttons = []
        for key, text, sub in items:
            button = choice_button(text, sub)
            group.addButton(button)
            button.clicked.connect(lambda _c=False, k=key: on_pick(k))
            layout.addWidget(button)
            buttons.append(button)
        layout.addStretch(1)
        return buttons


class CalculateGuide(GuidedDialog):
    """Help me calculate: what, which one, which columns, check, done."""

    def __init__(self, window, parent=None):
        super().__init__(window, "Help me calculate", parent)
        self.goal = None
        self.choice = None  # a dict: kind single|multi, label, ...
        self.columns = numeric_columns(window.state.dataframe)
        self.added: list[str] = []
        self._columns: list[str] = []
        self._number = None
        self.s_goal()

    # operations the guide can offer ------------------------------------------------------------

    def operations(self, goal: str) -> list[dict]:
        panel = self.window_._simple_panel()
        found = []
        if goal == "one":
            for index in range(panel.function.count()):
                label = panel.function.itemText(index)
                entry = panel.function.itemData(index) or {}
                key = entry.get("function_name", label) if isinstance(entry, dict) else label
                tip = str(panel.function.itemData(index, QtCore.Qt.ItemDataRole.ToolTipRole) or "")
                found.append({"kind": "single", "index": index, "key": key,
                              "label": FRIENDLY.get(label, FRIENDLY.get(key, label)), "sub": tip.split("\n")[0],
                              "entry": entry if isinstance(entry, dict) else {"function_name": key}})
            return found
        for spec in all_multi_transforms():
            two_in = len(spec.inputs) == 2 and len(spec.outputs) == 1 and spec.category == "Arithmetic"
            if (goal == "two") == two_in:
                found.append({"kind": "multi", "spec": spec, "key": spec.name, "label": spec.label, "sub": spec.help})
        return found

    # screens ----------------------------------------------------------------------------------

    def s_goal(self) -> None:
        layout = self.show_screen(self.s_goal, 1, 5, "What do you want to do?", can_go_on=False)
        self.explain("Pick the one that sounds closest. You can come back and choose again.", layout)
        needed = 2
        items = [(k, t, s if (k != "two" or len(self.columns) >= needed) else "This needs two columns of numbers.")
                 for k, (t, s) in GOALS.items()]

        def pick(key):
            self.goal = key
            self.next_button.setEnabled(True)

        buttons = self.choices(layout, items, pick)
        if len(self.columns) < needed:
            buttons[1].setEnabled(False)
        if not self.columns:
            self.problem.setText("There are no columns of numbers yet. Close this panel and add your data first.")
        self._on_next = self.s_which

    def s_which(self) -> None:
        layout = self.show_screen(self.s_which, 2, 5, "Which one?", can_go_on=False)
        ops = self.operations(self.goal)

        def pick(index):
            self.choice = ops[index]
            self.next_button.setEnabled(True)

        self.choices(layout, [(i, o["label"], o["sub"]) for i, o in enumerate(ops)], pick)
        self._on_next = self.s_columns

    def s_columns(self) -> None:
        layout = self.show_screen(self.s_columns, 3, 5, "Which columns?")
        self.inputs: list[QtWidgets.QComboBox] = []
        self.checks: list[QtWidgets.QCheckBox] = []
        self.value = None
        start = self.window_._selected_column_name()
        order = ([start] if start in self.columns else []) + [c for c in self.columns if c != start]
        if self.choice["kind"] == "multi":
            spec: MultiTransform = self.choice["spec"]
            for position, label in enumerate(spec.inputs):
                self.explain(f"Which column is the {label[0].lower() + label[1:]}?", layout)
                combo = QtWidgets.QComboBox()
                combo.addItems(self.columns)
                combo.setCurrentText(order[position % len(order)] if len(order) > position else order[0])
                self.inputs.append(combo)
                layout.addWidget(combo)
        else:
            self.explain("Tick every column you want to change.", layout)
            for name in self.columns:
                box = QtWidgets.QCheckBox(name)
                box.setChecked(name == start)
                self.checks.append(box)
                layout.addWidget(box)
            if self.choice["key"] in VALUE_OPERATIONS:
                self.explain("Which number?", layout)
                self.value = QtWidgets.QDoubleSpinBox()
                self.value.setRange(-1e12, 1e12)
                self.value.setDecimals(6)
                self.value.setValue(VALUE_OPERATIONS[self.choice["key"]])
                layout.addWidget(self.value)
        layout.addStretch(1)
        self._on_next = self.check_columns

    def chosen_columns(self) -> list[str]:
        """The columns answered on screen 3 (read from the widgets while that screen is up, then kept)."""
        if self.current == self.s_columns:
            if self.choice["kind"] == "multi":
                self._columns = [c.currentText() for c in self.inputs]
            else:
                self._columns = [b.text() for b in self.checks if b.isChecked()]
            self._number = self.value.value() if self.value is not None else None
        return list(self._columns)

    def check_columns(self) -> None:
        chosen = self.chosen_columns()
        if not chosen:
            self.problem.setText("Tick at least one column.")
        elif self.choice["kind"] == "multi" and len(set(chosen)) < len(chosen) and len(chosen) > 1:
            self.problem.setText("Please pick two different columns.")
        else:
            self.s_check()

    def default_names(self) -> list[str]:
        chosen = self.chosen_columns()
        if self.choice["kind"] == "multi":
            spec = self.choice["spec"]
            symbol = {"sum_columns": "+", "difference_columns": "−", "product_columns": "×", "ratio_columns": "÷"}.get(spec.name)
            if symbol:
                names = [f"{chosen[0]} {symbol} {chosen[1]}"]
            else:
                names = [f"{out} ({chosen[0]})" for out in spec.outputs]
        else:
            names = [f"{c} ({self.choice['label'].lower()})" for c in chosen]
        return [self.window_.unique_column_name(n) for n in names]

    def sentence(self) -> str:
        chosen = self.chosen_columns()
        label = self.choice["label"]
        if self.choice["kind"] == "multi":
            from physplot.core.formulas import render

            spec = self.choice["spec"]
            maths = render(spec.name, [(c, True) for c in chosen], None, spec.label, 0, False, spec.outputs)[0]
            return f"I will work out “{label}” from {' and '.join(chosen)}.\n\nIn maths: {maths}"
        number = f" ({self._number:g})" if self._number is not None else ""
        return f"I will apply “{label}”{number} to {', '.join(chosen)}."

    def s_check(self) -> None:
        layout = self.show_screen(self.s_check, 4, 5, "Does this look right?", next_text="Do it")
        self.explain(self.sentence(), layout)
        self.outputs: list[QtWidgets.QLineEdit] = []
        spec = self.choice.get("spec")
        names = self.default_names()
        for position, name in enumerate(names):
            if self.choice["kind"] == "multi" and len(spec.outputs) > 1:
                self.explain(f"What should the new column “{spec.outputs[position]}” be called?", layout)
            else:
                self.explain("What should the new column be called?", layout)
            edit = QtWidgets.QLineEdit(name)
            self.outputs.append(edit)
            layout.addWidget(edit)
        self.explain("The first rows would become:", layout)
        layout.addWidget(self.preview_table())
        layout.addStretch(1)
        self._on_next = self.do_it

    def preview_table(self) -> QtWidgets.QTableWidget:
        frame = self.window_.state.dataframe
        rows, heads, columns = 3, [], []
        try:
            if self.choice["kind"] == "multi":
                import numpy as np

                chosen = self.chosen_columns()
                arrays = [pd.to_numeric(frame[c], errors="coerce").to_numpy(dtype=float)[:rows] for c in chosen]
                results = self.choice["spec"].function(*arrays)
                heads = chosen + ["New"] * len(results)
                columns = [list(a) for a in arrays] + [list(np.asarray(r)[:rows]) for r in results]
            else:
                value = self._number if self._number is not None else 0.0
                for column in self.chosen_columns()[:2]:
                    heads += [column, "New"]
                    columns += [list(pd.to_numeric(frame[column], errors="coerce").head(rows)),
                                list(preview_single(self.choice["entry"], frame[column], value).head(rows))]
        except Exception as exc:
            self.problem.setText(f"This cannot be worked out yet: {exc}")
            self.next_button.setEnabled(False)
        table = QtWidgets.QTableWidget(rows, len(heads))
        table.setHorizontalHeaderLabels(heads)
        table.setMaximumHeight(140)
        table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        for c, values in enumerate(columns):
            for r, v in enumerate(values):
                table.setItem(r, c, QtWidgets.QTableWidgetItem(f"{v:.6g}"))
        return table

    def do_it(self) -> None:
        names = [e.text().strip() for e in self.outputs]  # still on the check screen here
        existing = {str(c) for c in self.window_.state.dataframe.columns}
        if any(not n for n in names) or len(set(names)) < len(names):
            self.problem.setText("Please give every new column its own name.")
            return
        if any(n in existing for n in names):
            self.problem.setText("A column with that name already exists. Please choose another name.")
            return
        before = set(existing)
        if self.choice["kind"] == "multi":
            self.window_.apply_multi_transform(self.chosen_columns(), self.choice["spec"].name, names)
        else:
            value = self._number
            for column, name in zip(self.chosen_columns(), names):
                self.window_.transform_selected_column(self.choice["index"], column, value=value, output=name)
        self.added = [str(c) for c in self.window_.state.dataframe.columns if str(c) not in before]
        if not self.added:
            self.problem.setText("That did not work. Nothing was changed; please check the message in the status bar.")
            return
        self.columns = numeric_columns(self.window_.state.dataframe)
        self.history = []
        self.s_done()

    def s_done(self) -> None:
        layout = self.show_screen(self.s_done, 5, 5, "Done!", next_text="Finish", remember=False)
        self.explain(f"I added: {', '.join(self.added)}. You will find it at the right end of your table.", layout)
        again = choice_button("Do another calculation", "The new column is in the list, so you can use it straight away.")
        again.setCheckable(False)
        again.clicked.connect(self.restart)
        plot = choice_button("Draw a plot", "Show the numbers as a picture.")
        plot.setCheckable(False)
        plot.clicked.connect(self.to_plot)
        layout.addWidget(again)
        layout.addWidget(plot)
        layout.addStretch(1)
        self.back_button.setVisible(False)
        self._on_next = self.accept

    def restart(self) -> None:
        self.current = None
        self.history = []
        self.goal = self.choice = None
        self.s_goal()

    def to_plot(self) -> None:
        self.accept()
        self.window_.show_plot_guide()


class PlotGuide(GuidedDialog):
    """Help me draw a plot: what to show, which columns, check, drawn."""

    def __init__(self, window, parent=None):
        super().__init__(window, "Help me draw a plot", parent)
        self.frame = window.state.dataframe
        self.picked = None
        self.answers: dict[str, str] = {}
        self.roles: dict[str, QtWidgets.QComboBox] = {}
        self.s_what()

    def s_what(self) -> None:
        layout = self.show_screen(self.s_what, 1, 3, "What do you want to show?", can_go_on=False)
        suggestions = suggest_plots(self.frame)
        if not suggestions:
            self.explain("I could not find numbers to plot. Add your data first, then try again.", layout)
            return
        self.explain("Pick the picture that fits best.", layout)
        group = QtWidgets.QButtonGroup(self)
        for plotter_id, plot_type, title, why in suggestions:
            button = choice_button(title, why)
            button.setIcon(plot_type_icon(plotter_id, plot_type))
            button.setIconSize(QtCore.QSize(48, 36))
            group.addButton(button)
            button.clicked.connect(lambda _c=False, p=plotter_id, t=plot_type, ti=title: self.pick(p, t, ti))
            layout.addWidget(button)
        more = choice_button("Show me every kind of plot", "Opens the full list of plots.")
        more.setCheckable(False)
        more.clicked.connect(self.every_kind)
        layout.addWidget(more)
        layout.addStretch(1)
        self._on_next = self.s_columns

    def pick(self, plotter_id: str, plot_type: str, title: str) -> None:
        self.picked = (plotter_id, plot_type, title)
        self.next_button.setEnabled(True)

    def every_kind(self) -> None:
        self.accept()
        self.window_.show_plot_chooser()

    def roles_needed(self) -> list[str]:
        info = self.window_._plot_type_roles(self.picked[0], self.picked[1])
        return [r for r in (info["roles"] if info else ("X", "Y")) if r in ("X", "Y", "Y2", "Z", "U", "V", "W")]

    ASK = {"X": "Which column goes across the bottom?", "Y": "Which column goes up the side?",
           "Y2": "Which column goes up the second side?", "Z": "Which column gives the colour or height?"}

    def s_columns(self) -> None:
        needed = self.roles_needed()
        numbers = numeric_columns(self.frame)
        ok, why = availability(self.window_._plot_type_roles(self.picked[0], self.picked[1]), self.frame)
        layout = self.show_screen(self.s_columns, 2, 3, "Which columns?")
        if not ok:
            self.explain(f"This picture cannot be drawn with your data: {why}.", layout)
            self.next_button.setEnabled(False)
            return
        self.roles = {}
        for position, role in enumerate(needed):
            self.explain(self.ASK.get(role, f"Which column is {role}?"), layout)
            combo = QtWidgets.QComboBox()
            combo.addItems(numbers)
            combo.setCurrentText(numbers[position % len(numbers)])
            self.roles[role] = combo
            layout.addWidget(combo)
        layout.addStretch(1)
        self._on_next = self.check_columns

    def check_columns(self) -> None:
        self.answers = {r: c.currentText() for r, c in self.roles.items()}
        chosen = list(self.answers.values())
        if len(set(chosen)) < len(chosen):
            self.problem.setText("Please pick a different column for each question.")
        else:
            self.s_check()

    def sentence(self) -> str:
        parts = {"X": "across the bottom", "Y": "up the side", "Y2": "up the second side", "Z": "as colour or height"}
        used = [f"{c} {parts.get(r, 'as ' + r)}" for r, c in self.answers.items()]
        return f"I will draw “{self.picked[2]}” with " + (", ".join(used) if used else "your data") + "."

    def s_check(self) -> None:
        layout = self.show_screen(self.s_check, 3, 3, "Does this look right?", next_text="Draw it")
        self.explain(self.sentence(), layout)
        self.explain("The picture opens in its own window. You can change it there by right-clicking.", layout)
        layout.addStretch(1)
        self._on_next = self.draw

    def draw(self) -> None:
        for role, column in self.answers.items():
            self.window_.set_column_role(column, role)
        plotter_id, plot_type, _title = self.picked
        panel = self.window_._simple_panel()
        self.accept()
        panel._gallery_plot_chosen(plotter_id, plot_type)
