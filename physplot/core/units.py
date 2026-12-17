"""Write units the mathematical way: Greek letters, superscripts and subscripts.

A unit is the text in brackets at the end of a column name, for example ``Current (\\mu A)``
or ``Wavenumber (cm^-1)`` (see :func:`physplot.core.metadata.parse_column_label`). It may use
the LaTeX spellings people already know:

* Greek letters: ``\\mu``, ``\\Omega``, ``\\alpha`` ... (``ohm`` also gives Ω);
* symbols: ``\\circ`` or ``\\degree`` (°), ``\\AA`` (Å), ``\\cdot`` (·), ``\\times`` (×),
  ``\\pm`` (±), ``\\%``;
* powers and indices: ``^2``, ``^-1``, ``^{-1/2}``, ``_0``, ``_{max}``.

:func:`unit_html` turns that into rich text for the table's units row and
:func:`label_mathtext` into Matplotlib mathtext for axis labels, so ``cm^-1`` shows as
cm⁻¹ in both places. Text without any of these codes is returned unchanged.
"""

from __future__ import annotations

import html
import re

MODULE_ID = "physplot.core.units"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-12-09-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"

GREEK = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "varepsilon": "ε",
    "zeta": "ζ", "eta": "η", "theta": "θ", "vartheta": "ϑ", "iota": "ι", "kappa": "κ",
    "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ", "pi": "π", "rho": "ρ", "sigma": "σ",
    "tau": "τ", "upsilon": "υ", "phi": "φ", "varphi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω",
    "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ", "Pi": "Π",
    "Sigma": "Σ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
}
SYMBOLS = {
    "circ": "°", "degree": "°", "AA": "Å", "cdot": "·", "times": "×", "pm": "±",
    "%": "%", "hbar": "ħ", "infty": "∞", "partial": "∂",
}
_NAMES = "|".join(sorted([*GREEK, *SYMBOLS], key=len, reverse=True)).replace("%", "%")
# A known command and the one space after it (``\\mu A`` → μA), as in LaTeX. Only known
# names count, longest first, so ``$\\mu$A`` (written as \\muA once $ is dropped) still
# finds \\mu.
_COMMAND_RE = re.compile(rf"\\({_NAMES}) ?")
# ``^`` anywhere; ``_`` only after a one-letter symbol (T_0, V_{max}), so a name such as
# ``run_1`` is not turned into a subscript.
_SCRIPT_RE = re.compile(r"(\^|(?:(?<=^[A-Za-zα-ωΑ-Ω])|(?<=[^A-Za-z0-9α-ωΑ-Ω][A-Za-zα-ωΑ-Ω])|(?<=\{\}))_)(\{[^{}]*\}|-?[0-9]+(?:/[0-9]+)?|[A-Za-z+\-])")
# ``^\\circ`` / ``^{\\circ}`` is the LaTeX way to write a degree sign; it means ``\\circ`` here.
_DEGREE_POWER_RE = re.compile(r"\^\s*\{?\s*\\(?:circ|degree)\s*\}?")
_OHM_RE = re.compile(r"\bohms?\b", re.IGNORECASE)
# Plain-keyboard spellings found in data files, rewritten to the codes above (tester feedback:
# units shown "mathematically with proper Greek symbols"): ``deg``/``degC`` → °/°C, a ``u``
# micro prefix before an SI unit (``um``, ``uA``, ``us``) → μ, ``kOhm`` → kΩ, ``Angstrom`` → Å.
_ASCII_RULES = [
    (re.compile(r"(?<![A-Za-z])deg(?:rees?)?(?=[CFK]?(?![A-Za-z]))"), r"\\circ "),
    (re.compile(r"(?<![A-Za-z])u(?=(?:m|s|A|V|W|F|H|L|N|g|J|C|T|K|M|Pa|Hz|mol|l|Ω)(?![A-Za-z]))"), r"\\mu "),
    (re.compile(r"(?<![A-Za-z])([kMGmμ]?)(?i:ohms?)(?![A-Za-z])"), r"\1\\Omega "),
    (re.compile(r"(?<![A-Za-z])(?i:angstroms?)(?![A-Za-z])"), r"\\AA "),
]


def _ascii_codes(unit: str) -> str:
    """Rewrite plain spellings (``deg``, ``um``, ``kOhm``, ``Angstrom``) as unit codes."""
    text = str(unit)
    if "$" in text:
        return text
    for pattern, replacement in _ASCII_RULES:
        text = pattern.sub(replacement, text)
    return text.rstrip()


_CODES_RE = re.compile(rf"\\({_NAMES})|\^|(?:(?<=^[A-Za-zα-ωΑ-Ω])|(?<=[^A-Za-z0-9α-ωΑ-Ω][A-Za-zα-ωΑ-Ω])|(?<=\{{\}}))_|\bohms?\b", re.IGNORECASE)


def has_unit_codes(unit: str | None) -> bool:
    """True when ``unit`` uses a Greek letter, symbol, power or index code."""
    return bool(unit) and bool(_CODES_RE.search(_ascii_codes(str(unit))))


def _plain(unit: str) -> str:
    """Replace the letter and symbol codes by their characters (powers untouched)."""
    unit = _DEGREE_POWER_RE.sub(r"\\circ", _ascii_codes(str(unit)).replace("$", ""))
    unit = _OHM_RE.sub("Ω", unit)

    def command(match: re.Match) -> str:
        name = match.group(1)
        found = GREEK.get(name) or SYMBOLS.get(name)
        return found if found else match.group(0)

    return _COMMAND_RE.sub(command, unit)


def unit_html(unit: str | None) -> str:
    """Rich text for a unit: ``cm^-1`` becomes ``cm<sup>-1</sup>``, ``\\mu A`` becomes ``μA``.

    A space after a letter code is dropped (``\\mu A`` → μA), as in LaTeX.
    """
    if not unit:
        return ""
    text = _plain(str(unit))
    parts, last = [], 0
    for match in _SCRIPT_RE.finditer(text):
        parts.append(html.escape(text[last:match.start()]))
        tag = "sup" if match.group(1) == "^" else "sub"
        body = match.group(2)
        if body.startswith("{") and body.endswith("}"):
            body = body[1:-1]
        parts.append(f"<{tag}>{html.escape(body.replace('-', '−'))}</{tag}>")
        last = match.end()
    parts.append(html.escape(text[last:]))
    return "".join(parts)


def unit_mathtext(unit: str) -> str:
    """Matplotlib mathtext for a unit, upright like normal text: ``$\\mathregular{cm^{-1}}$``.

    Returns ``unit`` unchanged when it has no codes or Matplotlib cannot parse the result.
    """
    if not has_unit_codes(unit):
        return unit
    text = _DEGREE_POWER_RE.sub(r"\\circ", _ascii_codes(str(unit)).replace("$", ""))
    text = _COMMAND_RE.sub(lambda m: f"\\{m.group(1)}{{}}", text)
    text = _OHM_RE.sub(r"\\Omega", text)
    text = text.replace("\\degree{}", "^{\\circ}").replace("\\circ{}", "^{\\circ}").replace("\\degree", "^{\\circ}")
    text = _SCRIPT_RE.sub(lambda m: f"{m.group(1)}{{{m.group(2).strip('{}')}}}", text)
    text = text.replace(" ", "\\ ").replace("%", "\\%").replace("\\\\%", "\\%")
    candidate = f"$\\mathregular{{{text}}}$"
    try:
        from matplotlib.mathtext import MathTextParser

        MathTextParser("path").parse(candidate)
    except Exception:
        return unit
    return candidate


def label_mathtext(label: str) -> str:
    """Rewrite every bracketed unit in a label as mathtext.

    ``Current (\\mu A)`` becomes ``Current ($\\mathregular{\\mu{}A}$)``, and a title such as
    ``Current (\\mu A) vs time (s)`` gets the same treatment for each bracket. Labels that
    already contain ``$`` (the user wrote mathtext) and brackets without codes are left alone.
    """
    label = str(label)
    if "$" in label:
        return label

    def bracket(match: re.Match) -> str:
        unit = match.group(2)
        if not has_unit_codes(unit):
            return match.group(0)
        return f"{match.group(1)}{unit_mathtext(unit)}{match.group(3)}"

    return re.sub(r"([\(\[])([^\(\)\[\]]+)([\)\]])", bracket, label)


def _format_text(text) -> None:
    """Format one Matplotlib ``Text`` in place, keeping what was written for later editing."""
    source = text.get_text()
    new = label_mathtext(source)
    if new != source:
        text._physplot_source = source
        text.set_text(new)


def format_figure_units(figure) -> None:
    """Show the units in every axis label, title and legend entry of ``figure`` the mathematical way.

    The text as written (``Current (\\mu A)``) is kept on the ``Text`` object as
    ``_physplot_source``, so the plot window's in-place editor shows that, not the mathtext.
    """
    texts = [getattr(figure, "_suptitle", None)]
    for legend in getattr(figure, "legends", []) or []:
        texts += list(legend.get_texts())
    for ax in getattr(figure, "axes", []):
        texts += [ax.title, getattr(ax, "_left_title", None), getattr(ax, "_right_title", None)]
        texts += [ax.xaxis.label, ax.yaxis.label] + ([ax.zaxis.label] if hasattr(ax, "zaxis") else [])
        legend = ax.get_legend()
        if legend is not None:
            texts += list(legend.get_texts())
    for text in texts:
        if text is not None and text.get_text():
            _format_text(text)


#: Text parts a plot step's ``text`` setting can replace: ``"<axes index>.<part>"`` or
#: ``"suptitle"``, for example ``{"0.title": "Run 3", "0.ylabel": "Current (\\mu A)"}``.
TEXT_PARTS = ("title", "xlabel", "ylabel", "zlabel")


def text_key(figure, text) -> str | None:
    """The ``text`` setting key of a Matplotlib ``Text`` in ``figure``, or ``None``."""
    if text is getattr(figure, "_suptitle", None):
        return "suptitle"
    for index, ax in enumerate(figure.axes):
        parts = {"title": ax.title, "xlabel": ax.xaxis.label, "ylabel": ax.yaxis.label}
        if hasattr(ax, "zaxis"):
            parts["zlabel"] = ax.zaxis.label
        for part, candidate in parts.items():
            if candidate is text:
                return f"{index}.{part}"
    return None


def apply_text_overrides(figure, overrides: dict | None) -> None:
    """Set the titles and axis labels named in ``overrides`` (units formatted as usual)."""
    for key, value in (overrides or {}).items():
        value = label_mathtext(str(value))
        if key == "suptitle":
            figure.suptitle(value)
            continue
        index, _, part = str(key).partition(".")
        try:
            ax = figure.axes[int(index)]
        except (ValueError, IndexError):
            continue
        if part == "title":
            ax.set_title(value)
        elif part == "xlabel":
            ax.set_xlabel(value)
        elif part == "ylabel":
            ax.set_ylabel(value)
        elif part == "zlabel" and hasattr(ax, "set_zlabel"):
            ax.set_zlabel(value)
