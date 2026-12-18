# Install the test build

The `test` branch is where new work is tried before it goes to `main`. It installs next to the stable
PhysPlot, in its own folder and with its own shortcut, so you can keep using both.

## Windows

In PowerShell:

```powershell
irm https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/test/scripts/install_windows_test.ps1 | iex
```

It installs into `%LOCALAPPDATA%\PhysPlot-test` and adds **PhysPlot (test)** to the Start menu. Run the
same command again to update. To remove it:

```powershell
irm https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/test/scripts/uninstall_windows_test.ps1 | iex
```

A single-file setup program is also built on every push to `test`:
`PhysPlot-<version>-test-Windows-Setup.exe`, on the repository's
[test-latest release](https://github.com/MShirazAhmad/PhysPlot/releases/tag/test-latest). It installs as
**PhysPlot Test** into `Program Files\PhysPlot-test` and does not replace the stable setup.

## macOS and from source

```bash
curl -fsSL https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/test/scripts/install_macos.sh | PHYSPLOT_REF=test bash
```

or, from a checkout:

```bash
git checkout test
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m physplot_gui
```

## Reporting a problem

Use **Help ▸ Report Issues or Bugs**, and say which build you ran (the About dialog shows it). The
walk-through scripts `tests/ui_walkthrough.py` and `tests/ui_walkthrough_menus.py` drive every feature
of the window and are the quickest way to check a change.

## Updating

In PhysPlot, open **Help ▸ Update Channel** and choose **Test (test)**. **Help ▸ Check for Updates…** then
compares your copy with the newest commit on the `test` branch and offers to install it. On Windows the
Test channel always uses the test installer, so it updates the `PhysPlot-test` folder and leaves a stable
PhysPlot alone.


## One command for every version

The standard install command (macOS `install_macos.sh`, Windows `install_windows.ps1`) asks which version
you want: **1 Stable (main, the default)**, **2 Development**, **3 Test**. Inside PhysPlot you can switch
later with **Help ▸ Update Channel** and then **Help ▸ Check for Updates…**; the switch replaces the
installed version in place, so there is only ever one PhysPlot to start.
