from physplot_gui.widgets.plain_errors import explain


def test_common_errors_get_plain_sentences():
    what, advice = explain(FileNotFoundError("[Errno 2] No such file or directory: 'a.csv'"))
    assert "could not be found" in what and "Import" in advice
    assert "words or symbols" in explain(ValueError("could not convert string to float: 'abc'"))[0]
    assert "not allowed" in explain(PermissionError("denied"))[0]
    what, advice = explain(RuntimeError("something odd"))
    assert "unchanged" in advice and what
    assert explain("a plain string")[0]
