# Remove the TEST install made by scripts/install_windows_test.ps1 (the stable PhysPlot is untouched).
#
#   irm https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/test/scripts/uninstall_windows_test.ps1 | iex
& {
    $env:PHYSPLOT_HOME = Join-Path $env:LOCALAPPDATA 'PhysPlot-test'
    $env:PHYSPLOT_SHORTCUT = 'PhysPlot (test)'
    irm https://raw.githubusercontent.com/MShirazAhmad/PhysPlot/test/scripts/uninstall_windows.ps1 | iex
}
