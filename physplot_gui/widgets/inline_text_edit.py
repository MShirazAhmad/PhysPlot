"""Edit a plot's titles, axis labels and legend entries in place.

Attach :class:`InlineTextEditor` to a Matplotlib Qt canvas. Double-clicking a title, an
axis label or a legend entry opens a small text box over it; **Enter** (or clicking
elsewhere) keeps the new text, **Esc** cancels. Double-clicking the empty space where a
missing title or axis label would go adds one. Matplotlib mathtext such as
``$\\mu$A`` or ``Temperature ($^\\circ$C)`` works as usual.
"""

from __future__ import annotations

from physplot.qt_compat import QtCore, QtWidgets, Signal

#: How far (in pixels) outside an axes a double-click still reaches its empty label.
MARGIN = 42


def _visible(text) -> bool:
    return bool(text.get_visible() and text.get_text().strip())


class _LineEdit(QtWidgets.QLineEdit):
    """Line edit that reports Esc and focus loss."""

    cancelled = Signal()
    finished = Signal()

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt name)
        if event.key() == QtCore.Qt.Key.Key_Escape:
            self.cancelled.emit()
            return
        super().keyPressEvent(event)

    def focusOutEvent(self, event) -> None:  # noqa: N802 (Qt name)
        super().focusOutEvent(event)
        self.finished.emit()


class InlineTextEditor(QtCore.QObject):
    """Double-click editing of titles, axis labels and legend texts on ``canvas``."""

    def __init__(self, canvas, on_change=None, on_error=None):
        super().__init__(canvas)
        self.canvas = canvas
        #: ``on_change(text, new_text)`` after a kept edit (the main window records it).
        self.on_change = on_change
        #: ``on_error(message)`` when Matplotlib cannot draw the typed text.
        self.on_error = on_error
        self._editor = None
        self._target = None
        #: ``(old drawn text, old source text)`` of the last kept edit, so it can be undone.
        self.last_change: tuple[str, str | None] = ("", None)
        self._cid = canvas.mpl_connect("button_press_event", self._on_press)

    # --- finding what was double-clicked ------------------------------------------------

    def text_at(self, x: float, y: float):
        """Return the Matplotlib ``Text`` at display position ``(x, y)``, or ``None``.

        Visible texts are hit-tested first (titles, axis labels, legend entries, figure
        texts). Otherwise the empty slot above (title), below (x label) or left of
        (y label) an axes within :data:`MARGIN` pixels is returned.
        """
        figure = self.canvas.figure
        renderer = self.canvas.get_renderer()
        candidates = []
        suptitle = getattr(figure, "_suptitle", None)
        if suptitle is not None:
            candidates.append(suptitle)
        for ax in figure.axes:
            candidates += [ax.title, getattr(ax, "_left_title", None), getattr(ax, "_right_title", None)]
            candidates += [ax.xaxis.label, ax.yaxis.label]
            if hasattr(ax, "zaxis"):
                candidates.append(ax.zaxis.label)
            legend = ax.get_legend()
            if legend is not None and legend.get_visible():
                candidates += list(legend.get_texts())
        legend = getattr(figure, "legends", None) or []
        for figure_legend in legend:
            candidates += list(figure_legend.get_texts())
        for text in candidates:
            if text is None or not _visible(text):
                continue
            box = text.get_window_extent(renderer).expanded(1.0, 1.0).padded(4)
            if box.contains(x, y):
                return text
        # Empty slots around an axes (only for 2D axes that have none of their own text).
        for ax in figure.axes:
            if hasattr(ax, "zaxis") or not ax.get_visible() or ax.name == "polar":
                continue
            box = ax.get_window_extent(renderer)
            if box.x0 <= x <= box.x1 and box.y1 < y <= box.y1 + MARGIN and not _visible(ax.title):
                return ax.title
            if box.x0 <= x <= box.x1 and box.y0 - MARGIN <= y < box.y0 and not _visible(ax.xaxis.label):
                return ax.xaxis.label
            if box.x0 - MARGIN <= x < box.x0 and box.y0 <= y <= box.y1 and not _visible(ax.yaxis.label):
                return ax.yaxis.label
        return None

    # --- editing --------------------------------------------------------------------------

    def _on_press(self, event) -> None:
        if not getattr(event, "dblclick", False) or event.button != 1:
            return
        # Matplotlib keeps one callback list per figure, shared by every canvas that shows
        # it (the Figure Editor too): react only to clicks on this window's canvas.
        if getattr(event, "canvas", self.canvas) is not self.canvas:
            return
        toolbar = getattr(self.canvas, "toolbar", None)
        if toolbar is not None and getattr(toolbar, "mode", ""):
            return  # pan or zoom is on
        text = self.text_at(event.x, event.y)
        if text is not None:
            self.edit(text, event.x, event.y)

    def edit(self, text, x: float | None = None, y: float | None = None) -> QtWidgets.QLineEdit:
        """Open a text box over ``text`` (a Matplotlib ``Text``) and return it."""
        self.cancel()
        renderer = self.canvas.get_renderer()
        ratio = getattr(self.canvas, "device_pixel_ratio", 1) or 1
        height = self.canvas.figure.bbox.height
        if _visible(text):
            box = text.get_window_extent(renderer)
            cx, cy = (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2
        else:
            cx, cy = x or 0.0, y or 0.0
        editor = _LineEdit(self.canvas)
        # Show the text as written ("Current (\\mu A)"), not the mathtext made from it.
        editor.setText(getattr(text, "_physplot_source", None) or text.get_text())
        editor.setToolTip("Enter keeps the text, Esc cancels. Mathtext such as $\\mu$A works.")
        width = max(160, editor.fontMetrics().horizontalAdvance(text.get_text()) + 40)
        editor.resize(width, editor.sizeHint().height())
        qx = int(cx / ratio - width / 2)
        qy = int((height - cy) / ratio - editor.height() / 2)
        qx = max(0, min(qx, self.canvas.width() - width))
        qy = max(0, min(qy, self.canvas.height() - editor.height()))
        editor.move(qx, qy)
        editor.returnPressed.connect(self.commit)
        editor.finished.connect(self.commit)
        editor.cancelled.connect(self.cancel)
        self._editor, self._target = editor, text
        editor.show()
        editor.setFocus()
        editor.selectAll()
        return editor

    def commit(self) -> None:
        """Keep the typed text and redraw."""
        editor, target = self._editor, self._target
        if editor is None or target is None:
            return
        self._editor = self._target = None
        typed = editor.text()
        editor.hide()
        editor.deleteLater()
        shown_before = getattr(target, "_physplot_source", None) or target.get_text()
        if typed == shown_before:
            return
        from physplot.core.units import label_mathtext

        old_text, old_source = target.get_text(), getattr(target, "_physplot_source", None)
        new_text = label_mathtext(typed)
        target.set_text(new_text)
        target._physplot_source = typed if new_text != typed else None
        try:
            # Half-typed mathtext ("$x^$") is accepted by set_text and fails only when
            # drawn; check now so the plot never stays broken.
            self.canvas.draw()
        except Exception as exc:
            target.set_text(old_text)
            target._physplot_source = old_source
            self.canvas.draw()
            if self.on_error:
                self.on_error(f"Text not changed: {' '.join(str(exc).split())[:160]}")
            return
        if not target.get_visible():
            target.set_visible(True)
        self._sync_legend_handle(target, typed, old_source or old_text)
        self.last_change = (old_text, old_source)
        self.canvas.draw_idle()
        if self.on_change:
            self.on_change(target, typed)

    def cancel(self) -> None:
        """Close the text box without changing the plot."""
        editor = self._editor
        self._editor = self._target = None
        if editor is not None:
            editor.hide()
            editor.deleteLater()

    def _sync_legend_handle(self, target, new_label: str, old_label: str) -> None:
        """Give the plotted artist the new legend label too, so a redrawn legend keeps it.

        The artist is found by its old label (what the legend entry said before), not by
        position, so legends drawn with their own handle order are handled correctly.
        """
        for ax in self.canvas.figure.axes:
            legend = ax.get_legend()
            if legend is None or target not in list(legend.get_texts()):
                continue
            for artist in ax.get_children():
                if getattr(artist, "get_label", None) and artist.get_label() == old_label:
                    artist.set_label(new_label)
                    return
            return
