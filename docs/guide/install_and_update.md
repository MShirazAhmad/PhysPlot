# Install, versions and updates

PhysPlot comes in three versions. The install command asks which one you want, and you can change your
mind at any time from inside PhysPlot.

| Choice | Version | Branch | For |
|---|---|---|---|
| **1** (default) | **Stable** | `main` | Everyday use, teaching, lab work: tested releases |
| **2** | **Development** | `indevelopment` | The next release, updated often |
| **3** | **Test** | `test` | New work still being tried; may have rough edges |

## One command

**macOS**, in Terminal:

```bash
curl -fsSL https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/install_macos.sh | bash
```

**Windows**, in PowerShell (right-click the Start button ▸ **Terminal**):

```powershell
irm https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/install_windows.ps1 | iex
```

Either command asks the same question:

![The installer asks which version](../_static/guide/19_install_asks_version.png)

Press **Enter** for Stable, or type **2** or **3**. If PhysPlot is already installed, Enter keeps the
version you have. To skip the question (for scripts), set `PHYSPLOT_REF` to `main`, `indevelopment` or
`test` first. The installer needs nothing installed beforehand: it finds Python 3.12 to 3.14, or installs
Python 3.12 for you.

```{note}
The question appears once the installer from the version you ask for includes it. Until the newest
installer reaches `main`, take the command from the `test` branch (replace `main` with `test` in the
address).
```

Where it installs: macOS `~/.physplot` and `~/Applications/PhysPlot.app`; Windows
`%LOCALAPPDATA%\PhysPlot` and a **PhysPlot** shortcut in the Start menu. There is only ever one PhysPlot:
choosing another version replaces the one installed.

## Switching version inside PhysPlot

1. Open **Help ▸ Update Channel** and choose **Stable**, **Development** or **Test**. The tick shows
   the one you follow.

   ![Help, Update Channel](../_static/guide/20_update_channel_menu.png)

2. PhysPlot checks GitHub and, when that version differs from yours, offers the update:

   ![The update offer](../_static/guide/21_switch_update_dialog.png)

   **Install Update** closes PhysPlot, installs in a new window (a few minutes; your work is not
   saved for you, so save first) and reopens it. **Skip This Update** ignores that one version;
   **Later** asks again at the next check.

3. **Help ▸ Check for Updates…** checks at any time. **Check for Updates Automatically** (on by default)
   looks once a day and only speaks up when there is something new.

```{note}
A version only offers a channel it knows about. Stable and Development still contain the earlier code
with two channels, so from those two you cannot yet switch to Test inside PhysPlot; run the install
command and choose 3 instead. Once the Test channel reaches Stable and Development, every version can
switch to every other.
```

The install record (`install.json` beside the Python environment) names the version installed. If you
chose a channel before a later re-install, the installed version wins until you choose again.

## Windows setup program (no PowerShell)

Every push to the `test` branch also builds a single-file setup program,
`PhysPlot-<version>-test-Windows-Setup.exe`, on the repository's
[test-latest release](https://github.com/MShirazAhmad/PhysPlot/releases/tag/test-latest). It installs
**PhysPlot Test** into `Program Files\PhysPlot-test` beside any stable copy and starts on the Test
channel. Stable has its own setup program.

## Uninstall

```bash
curl -fsSL https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/uninstall_macos.sh | bash
```

```powershell
irm https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/main/scripts/uninstall_windows.ps1 | iex
```

Your files in `Documents/PhysPlot` are kept unless you ask for them to be removed.

## From source

```bash
git clone -b test https://github.com/MShirazAhmad/PhysPlot.git
cd PhysPlot
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m physplot_gui
```

## Reporting a problem

Use **Help ▸ Report Issues or Bugs** and say which version you run. `tests/ui_walkthrough.py` and
`tests/ui_walkthrough_menus.py` drive every feature of the window, and the repository's *Windows tests*
workflow runs the test suite on Windows for every push to `test`.
