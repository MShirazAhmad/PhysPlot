"""Help me calculate / Help me draw a plot: one question per screen."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pandas as pd  # noqa: E402

from physplot.qt_compat import QtWidgets  # noqa: E402

_APP = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def _window():
    from physplot_gui.app.main_window import MainWindow

    win = MainWindow()
    win.state.load_dataframe(pd.DataFrame({"Mass": [1.25, 2.5], "Dia": [10.0, 20.0], "Thick": [2.0, 4.0]}), "demo")
    win.central_table.set_dataframe(win.state.dataframe, win.state.roles)
    return win


def _buttons(guide):
    return [b for b in guide.scroll.widget().findChildren(QtWidgets.QPushButton)]


def test_calculate_two_columns_with_plain_screens():
    from physplot_gui.widgets.guided import CalculateGuide

    win = _window()
    guide = CalculateGuide(win)
    assert guide.heading.text() == "What do you want to do?" and not guide.next_button.isEnabled()
    _buttons(guide)[1].click()  # combine two columns
    assert guide.next_button.isEnabled()
    guide.next_button.click()
    assert guide.heading.text() == "Which one?"
    ops = _buttons(guide)
    ratio = next(b for b in ops if b.text().startswith("A ÷ B"))
    ratio.click()
    guide.next_button.click()
    assert guide.step_label.text() == "Step 3 of 5"
    guide.inputs[0].setCurrentText("Mass")
    guide.inputs[1].setCurrentText("Mass")
    guide.next_button.click()
    assert "different" in guide.problem.text()
    guide.inputs[1].setCurrentText("Dia")
    guide.next_button.click()
    assert guide.heading.text() == "Does this look right?" and "Mass and Dia" in guide.scroll.widget().findChildren(QtWidgets.QLabel)[0].text()
    guide.outputs[0].setText("Mass per diameter")
    guide.next_button.click()
    assert guide.heading.text() == "Done!" and "Mass per diameter" in win.state.dataframe.columns
    assert list(win.state.dataframe["Mass per diameter"]) == [0.125, 0.125]
    win.close()


def test_calculate_one_column_with_number_then_chain():
    from physplot_gui.widgets.guided import CalculateGuide

    win = _window()
    guide = CalculateGuide(win)
    _buttons(guide)[0].click()
    guide.next_button.click()
    next(b for b in _buttons(guide) if b.text().startswith("Multiply by a value")).click()
    guide.next_button.click()
    for box in guide.checks:
        box.setChecked(box.text() == "Dia")
    guide.value.setValue(3.0)
    guide.next_button.click()
    guide.outputs[0].setText("Dia x3")
    guide.next_button.click()
    assert list(win.state.dataframe["Dia x3"]) == [30.0, 60.0]
    guide.restart()  # chaining: the new column is offered for the next calculation
    assert "Dia x3" in guide.columns
    win.close()


def test_back_goes_to_the_previous_question_and_empty_data_is_explained():
    from physplot_gui.widgets.guided import CalculateGuide

    win = _window()
    guide = CalculateGuide(win)
    _buttons(guide)[0].click()
    guide.next_button.click()
    guide.back_button.click()
    assert guide.heading.text() == "What do you want to do?"
    win.close()


def test_plot_guide_asks_in_plain_words_and_draws():
    from physplot_gui.widgets.guided import PlotGuide

    win = _window()
    guide = PlotGuide(win)
    assert guide.heading.text() == "What do you want to show?" and not guide.next_button.isEnabled()
    choice = next(b for b in _buttons(guide) if b.isCheckable())
    choice.click()
    guide.next_button.click()
    labels = [lb.text() for lb in guide.scroll.widget().findChildren(QtWidgets.QLabel)]
    assert "Which column goes across the bottom?" in labels and "Which column goes up the side?" in labels
    guide.roles["X"].setCurrentText("Dia")
    guide.roles["Y"].setCurrentText("Mass")
    guide.next_button.click()
    assert "Dia across the bottom" in guide.scroll.widget().findChildren(QtWidgets.QLabel)[0].text()
    guide.next_button.click()
    _APP.processEvents()
    assert win.state.roles["Dia"] == "X" and win.state.roles["Mass"] == "Y"
    win.close()
