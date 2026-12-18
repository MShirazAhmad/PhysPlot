# Install the TEST branch of PhysPlot next to the stable one (own folder, own Start menu entry).
#
#   irm https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/test/scripts/install_windows_test.ps1 | iex
#
# Installs into %LOCALAPPDATA%\PhysPlot-test with a "PhysPlot (test)" shortcut, so the
# stable PhysPlot stays as it is. Run the same command again to update to the newest test
# build. Remove it with scripts/uninstall_windows_test.ps1 (same address, test branch).
& {
    try {
        $env:PHYSPLOT_REF = 'test'
        $env:PHYSPLOT_HOME = Join-Path $env:LOCALAPPDATA 'PhysPlot-test'
        $env:PHYSPLOT_SHORTCUT = 'PhysPlot (test)'
        irm https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/test/scripts/install_windows.ps1 | iex
    } finally {
        # Do not leave the settings behind: a later install in this window would silently reuse them.
        Remove-Item Env:PHYSPLOT_REF, Env:PHYSPLOT_HOME, Env:PHYSPLOT_SHORTCUT -ErrorAction SilentlyContinue
    }
}
