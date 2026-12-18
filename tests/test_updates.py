import json
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from physplot_gui.app import updates


def _fake_latest(sha):
    return lambda channel: {"sha": sha, "date": "2026-09-28T10:00:00Z", "message": f"Newest on {channel}\n\nbody"}


def test_channels_are_the_three_branches():
    assert [ref for ref, _, _ in updates.CHANNELS] == ["main", "indevelopment", "test"]
    assert updates.CHANNEL_LABELS["main"] == "Stable" and updates.CHANNEL_LABELS["test"] == "Test"


def test_update_detection_from_install_record(tmp_path, monkeypatch):
    monkeypatch.setattr(updates, "install_dir", lambda: tmp_path)
    (tmp_path / "install.json").write_text(json.dumps({"ref": "indevelopment", "commit": "abc1234def"}))
    assert updates.installed_channel() == "indevelopment"

    same = updates.check_for_update(fetch=_fake_latest("abc1234def"))
    assert same.channel == "indevelopment" and not same.available and same.installed_by_installer

    newer = updates.check_for_update(fetch=_fake_latest("fff9999aaa"))
    assert newer.available and newer.latest_message.startswith("Newest on indevelopment")

    # Switching channel always offers the other branch.
    other = updates.check_for_update("main", fetch=_fake_latest("abc1234def"))
    assert other.available


def test_source_checkout_is_compared_by_git_commit(tmp_path, monkeypatch):
    monkeypatch.setattr(updates, "install_dir", lambda: tmp_path)  # no install.json
    monkeypatch.setattr(updates, "source_checkout_commit", lambda: "1234567abc")
    info = updates.check_for_update("indevelopment", fetch=_fake_latest("1234567abc"))
    assert not info.available and not info.installed_by_installer


def test_daily_check_and_installer_commands():
    assert updates.check_due(None)
    assert not updates.check_due(1000.0, now=1000.0 + 3600)
    assert updates.check_due(1000.0, now=1000.0 + 2 * 24 * 3600)
    mac = updates.installer_command("main", platform="darwin")
    assert "PHYSPLOT_REF=main" in mac[-1] and "PhysPlot/main/scripts/install_macos.sh" in mac[-1]
    assert "PHYSPLOT_RELAUNCH=1" in mac[-1]
    win = updates.installer_command("indevelopment", platform="win32")
    assert win[0] == "powershell" and "PHYSPLOT_REF='indevelopment'" in win[-1]
    assert "indevelopment/scripts/install_windows.ps1" in win[-1]


def test_help_menu_update_flow(tmp_path, monkeypatch):
    pytest.importorskip("PyQt6")
    from physplot.qt_compat import QtCore, QtWidgets
    from physplot_gui.app.main_window import MainWindow

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    stored = {}
    monkeypatch.setattr(QtCore.QSettings, "value", lambda self, key, default=None: stored.get(key, default))
    monkeypatch.setattr(QtCore.QSettings, "setValue", lambda self, key, value: stored.__setitem__(key, value))
    monkeypatch.setattr(updates, "install_dir", lambda: tmp_path)
    (tmp_path / "install.json").write_text(json.dumps({"ref": "main", "commit": "aaaaaaa1"}))
    window = MainWindow()
    titles = [a.text() for a in window.help_menu.actions()]
    assert "Check for Updates…" in titles and "Check for Updates Automatically" in titles
    assert window.auto_update_action.isChecked()
    assert window.update_channel() == "main"

    # An update is offered with Install / Skip / Later; Install launches the installer.
    launched = []
    monkeypatch.setattr(updates, "launch_installer", launched.append)
    monkeypatch.setattr(QtWidgets.QApplication, "quit", lambda *a: None)
    shown = []

    def fake_exec(box):
        shown.append((box.text(), [b.text() for b in box.buttons()]))
        box._clicked = next(b for b in box.buttons() if b.text() == "Install Update")

    monkeypatch.setattr(QtWidgets.QMessageBox, "exec", fake_exec)
    monkeypatch.setattr(QtWidgets.QMessageBox, "clickedButton", lambda box: box._clicked)
    info = updates.check_for_update(fetch=_fake_latest("bbbbbbb2"))
    window._update_check_finished(info, manual=False)
    assert "Stable (main)" in shown[0][0]
    assert {"Install Update", "Skip This Update", "Later"} <= set(shown[0][1])
    assert launched == ["main"]
    assert stored["updates/last_check"] > 0

    # Choosing a channel saves it.
    monkeypatch.setattr(window, "check_for_updates", lambda manual=True: None)
    window.set_update_channel("indevelopment")
    assert window.update_channel() == "indevelopment"
    window.set_update_channel("test")
    assert window.update_channel() == "test"
    menu = next(a for a in window.help_menu.actions() if a.text() == "Update Channel").menu()
    assert [a.text() for a in menu.actions()] == ["Stable (main)", "Development (indevelopment)", "Test (test)"]
    window.close()
    app.processEvents()


def test_install_from_local_checkout_is_treated_as_a_checkout(tmp_path, monkeypatch):
    monkeypatch.setattr(updates, "install_dir", lambda: tmp_path)
    (tmp_path / "install.json").write_text(json.dumps({"ref": "indevelopment", "commit": None, "local_source": True}))
    monkeypatch.setattr(updates, "source_checkout_commit", lambda: "7777777abc")
    info = updates.check_for_update("indevelopment", fetch=_fake_latest("7777777abc"))
    assert not info.available and not info.installed_by_installer


def test_retired_bleedingedge_install_falls_back_to_stable(tmp_path, monkeypatch):
    monkeypatch.setattr(updates, "install_dir", lambda: tmp_path)
    (tmp_path / "install.json").write_text(json.dumps({"ref": "bleedingedge", "commit": "abc1234def"}))

    assert updates.installed_channel() == "main"
    assert updates.check_for_update(fetch=_fake_latest("abc1234def")).available  # a different branch: offer it


def test_test_channel(tmp_path, monkeypatch):
    monkeypatch.setattr(updates, "install_dir", lambda: tmp_path)
    (tmp_path / "install.json").write_text(json.dumps({"ref": "test", "commit": "abc1234def"}))
    assert updates.installed_channel() == "test"
    assert not updates.check_for_update(fetch=_fake_latest("abc1234def")).available
    assert updates.check_for_update(fetch=_fake_latest("fff9999aaa")).available
    win = updates.installer_command("test", platform="win32")[-1]
    assert "PHYSPLOT_REF='test'" in win and "PhysPlot/test/scripts/install_windows.ps1" in win  # same installer, in place
    mac = updates.installer_command("test", platform="darwin")[-1]
    assert "PHYSPLOT_REF=test" in mac and "PhysPlot/test/scripts/install_macos.sh" in mac
    # the other channels still use the normal Windows script
    assert "indevelopment/scripts/install_windows.ps1" in updates.installer_command("indevelopment", platform="win32")[-1]


def test_packaged_test_build_follows_the_test_channel(tmp_path, monkeypatch):
    monkeypatch.setattr(updates, "install_dir", lambda: tmp_path / "none")  # no install.json
    exe = tmp_path / "PhysPlot.exe"
    monkeypatch.setattr(updates.sys, "frozen", True, raising=False)
    monkeypatch.setattr(updates.sys, "executable", str(exe))
    assert updates.installed_channel() == "main"  # no channel.txt: stable
    (tmp_path / "channel.txt").write_text("test")
    assert updates.built_channel() == "test" and updates.installed_channel() == "test"
    (tmp_path / "channel.txt").write_text("nonsense")
    assert updates.installed_channel() == "main"


def test_a_channel_chosen_before_the_install_does_not_override_it(tmp_path, monkeypatch):
    import time

    pytest.importorskip("PyQt6")
    from physplot.qt_compat import QtCore, QtWidgets
    from physplot_gui.app.main_window import MainWindow

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    stored = {}
    monkeypatch.setattr(QtCore.QSettings, "value", lambda self, key, default=None: stored.get(key, default))
    monkeypatch.setattr(QtCore.QSettings, "setValue", lambda self, key, value: stored.__setitem__(key, value))
    monkeypatch.setattr(updates, "install_dir", lambda: tmp_path)
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - 3600))
    (tmp_path / "install.json").write_text(json.dumps({"ref": "test", "commit": "abc1234def", "installed_at": stamp}))
    window = MainWindow()
    stored["updates/channel"] = "indevelopment"          # chosen in another copy ...
    stored["updates/channel_set"] = time.time() - 86400   # ... a day ago, before this install
    assert window.update_channel() == "test"
    monkeypatch.setattr(window, "check_for_updates", lambda manual=True: None)
    window.set_update_channel("indevelopment")              # chosen now: wins
    assert window.update_channel() == "indevelopment"
    window.close()
    app.processEvents()
