# UI test on every file in `test_data/`

Made by `docs/test/run_ui_test.py` (headless Qt on macOS, PhysPlot window at 1600 x 980). Each file is imported with the loader `test_data/README.md` names and plotted by one click in the plot gallery; the folder series are bulk-run from Advanced Mode > Run Sequence. Pictures are in `screenshots/`.

**39 of 39 steps passed.**

| # | File | Loader | Rows | Cols | Roles after import | Plot clicked | Result | Table | Plot |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `AI_Examples/anneal_01.csv` | Auto Loader | 50 | 3 | Time (s): X, Sample: Group | basic: line | PASS | [table](screenshots/01_AI_Examples__anneal_01_csv_1_table.png) | [plot](screenshots/01_AI_Examples__anneal_01_csv_2_plot.png) |
| 2 | `AI_Examples/capacitor_discharge.csv` | Auto Loader | 21 | 2 | Time (s): X, Voltage (V): Y | basic: scatter_line | PASS | [table](screenshots/02_AI_Examples__capacitor_discharge_csv_1_table.png) | [plot](screenshots/02_AI_Examples__capacitor_discharge_csv_2_plot.png) |
| 3 | `AI_Examples/ftir_wavenumber.csv` | Auto Loader | 3 | 2 | - | basic: line | PASS | [table](screenshots/03_AI_Examples__ftir_wavenumber_csv_1_table.png) | [plot](screenshots/03_AI_Examples__ftir_wavenumber_csv_2_plot.png) |
| 4 | `AI_Examples/methylene_blue.uvs` | acme_uvvis_loader (example loader from config/data_importers/examples) | 6 | 3 | Wavelength (nm): X, Absorbance: Y, Absorbance SD: Y Error | basic: scatter_line | PASS | [table](screenshots/04_AI_Examples__methylene_blue_uvs_1_table.png) | [plot](screenshots/04_AI_Examples__methylene_blue_uvs_2_plot.png) |
| 5 | `AI_Examples/methylene_blue_single_scan.uvs` | acme_uvvis_loader (example loader from config/data_importers/examples) | 6 | 3 | Wavelength (nm): X, Absorbance: Y, Absorbance SD: Y Error | basic: scatter_line | PASS | [table](screenshots/05_AI_Examples__methylene_blue_single_scan_uvs_1_table.png) | [plot](screenshots/05_AI_Examples__methylene_blue_single_scan_uvs_2_plot.png) |
| 6 | `AI_Examples/resistance_films/film_01.csv` | Auto Loader | 16 | 2 | - | basic: line | PASS | [table](screenshots/06_AI_Examples__resistance_films__film_01_csv_1_table.png) | [plot](screenshots/06_AI_Examples__resistance_films__film_01_csv_2_plot.png) |
| 7 | `AI_Examples/resistance_films/film_02.csv` | Auto Loader | 16 | 2 | - | basic: line | PASS | [table](screenshots/07_AI_Examples__resistance_films__film_02_csv_1_table.png) | [plot](screenshots/07_AI_Examples__resistance_films__film_02_csv_2_plot.png) |
| 8 | `AI_Examples/uvvis_spectra/sample_A.csv` | Auto Loader | 101 | 2 | Wavelength (nm): X | basic: line | PASS | [table](screenshots/08_AI_Examples__uvvis_spectra__sample_A_csv_1_table.png) | [plot](screenshots/08_AI_Examples__uvvis_spectra__sample_A_csv_2_plot.png) |
| 9 | `AI_Examples/uvvis_spectra/sample_B.csv` | Auto Loader | 101 | 2 | Wavelength (nm): X | basic: line | PASS | [table](screenshots/09_AI_Examples__uvvis_spectra__sample_B_csv_1_table.png) | [plot](screenshots/09_AI_Examples__uvvis_spectra__sample_B_csv_2_plot.png) |
| 10 | `AI_Examples/uvvis_spectra/sample_C.csv` | Auto Loader | 101 | 2 | Wavelength (nm): X | basic: line | PASS | [table](screenshots/10_AI_Examples__uvvis_spectra__sample_C_csv_1_table.png) | [plot](screenshots/10_AI_Examples__uvvis_spectra__sample_C_csv_2_plot.png) |
| 11 | `AI_Examples/voltage_ramp.csv` | Auto Loader | 11 | 2 | Time (s): X, Voltage (V): Y | basic: scatter_line | PASS | [table](screenshots/11_AI_Examples__voltage_ramp_csv_1_table.png) | [plot](screenshots/11_AI_Examples__voltage_ramp_csv_2_plot.png) |
| 12 | `EDS/edax_map.csv` | Auto Loader | 128 | 101 | X/Y: X | basic: line | PASS | [table](screenshots/12_EDS__edax_map_csv_1_table.png) | [plot](screenshots/12_EDS__edax_map_csv_2_plot.png) |
| 13 | `EDS/eds_spectrum.msa` | Auto Loader | 4096 | 2 | Energy (eV): X, Intensity: Y | basic: line | PASS | [table](screenshots/13_EDS__eds_spectrum_msa_1_table.png) | [plot](screenshots/13_EDS__eds_spectrum_msa_2_plot.png) |
| 14 | `EDS/smartquant_spot.csv` | Auto Loader | 6 | 9 | Error %: Y Error | basic: bar_categorical | PASS | [table](screenshots/14_EDS__smartquant_spot_csv_1_table.png) | [plot](screenshots/14_EDS__smartquant_spot_csv_2_plot.png) |
| 15 | `FTIR/polystyrene_film.jdx` | Auto Loader | 1801 | 2 | Wavenumber (1/cm): X, Transmittance: Y | basic: line | PASS | [table](screenshots/15_FTIR__polystyrene_film_jdx_1_table.png) | [plot](screenshots/15_FTIR__polystyrene_film_jdx_2_plot.png) |
| 16 | `OES/spectrum_1.HRF` | Auto Loader | 1201 | 2 | Wavelength: X, Intensity: Y | basic: line | PASS | [table](screenshots/16_OES__spectrum_1_HRF_1_table.png) | [plot](screenshots/16_OES__spectrum_1_HRF_2_plot.png) |
| 17 | `OES/spectrum_2.HRF` | Auto Loader | 1201 | 2 | Wavelength: X, Intensity: Y | basic: line | PASS | [table](screenshots/17_OES__spectrum_2_HRF_1_table.png) | [plot](screenshots/17_OES__spectrum_2_HRF_2_plot.png) |
| 18 | `OES/spectrum_3.HRF` | Auto Loader | 1201 | 2 | Wavelength: X, Intensity: Y | basic: line | PASS | [table](screenshots/18_OES__spectrum_3_HRF_1_table.png) | [plot](screenshots/18_OES__spectrum_3_HRF_2_plot.png) |
| 19 | `OES.HRF` | OES HRF Loader | 1251 | 2 | Wavelength: X, Intensity: Y | basic: line | PASS | [table](screenshots/19_OES_HRF_1_table.png) | [plot](screenshots/19_OES_HRF_2_plot.png) |
| 20 | `Thermal/tga_calcium_oxalate.txt` | TA Instruments TGA/DSC Loader | 1740 | 6 | Temperature (°C): X, Weight (%): Y | basic: line | PASS | [table](screenshots/20_Thermal__tga_calcium_oxalate_txt_1_table.png) | [plot](screenshots/20_Thermal__tga_calcium_oxalate_txt_2_plot.png) |
| 21 | `XPS/phi_c1s_scan.csv` | Auto Loader | 201 | 12 | C1s Binding Energy (eV): X, C1s Intensity (counts): Y | basic: line | PASS | [table](screenshots/21_XPS__phi_c1s_scan_csv_1_table.png) | [plot](screenshots/21_XPS__phi_c1s_scan_csv_2_plot.png) |
| 22 | `XRD/anneal_series/tio2_400C.ras` | Auto Loader | 2501 | 2 | 2Theta: X, Intensity: Y | basic: line | PASS | [table](screenshots/22_XRD__anneal_series__tio2_400C_ras_1_table.png) | [plot](screenshots/22_XRD__anneal_series__tio2_400C_ras_2_plot.png) |
| 23 | `XRD/anneal_series/tio2_600C.ras` | Auto Loader | 2501 | 2 | 2Theta: X, Intensity: Y | basic: line | PASS | [table](screenshots/23_XRD__anneal_series__tio2_600C_ras_1_table.png) | [plot](screenshots/23_XRD__anneal_series__tio2_600C_ras_2_plot.png) |
| 24 | `XRD/anneal_series/tio2_800C.ras` | Auto Loader | 2501 | 2 | 2Theta: X, Intensity: Y | basic: line | PASS | [table](screenshots/24_XRD__anneal_series__tio2_800C_ras_1_table.png) | [plot](screenshots/24_XRD__anneal_series__tio2_800C_ras_2_plot.png) |
| 25 | `XRD/origin_peak_fit.csv` | Auto Loader | 5 | 15 | FWHM Standard Error: Y Error | basic: bar_categorical | PASS | [table](screenshots/25_XRD__origin_peak_fit_csv_1_table.png) | [plot](screenshots/25_XRD__origin_peak_fit_csv_2_plot.png) |
| 26 | `XRD/panalytical_export.csv` | Auto Loader | 5712 | 2 | Angle: X, Intensity: Y | basic: line | PASS | [table](screenshots/26_XRD__panalytical_export_csv_1_table.png) | [plot](screenshots/26_XRD__panalytical_export_csv_2_plot.png) |
| 27 | `XRD/quick_scan.xrdml` | Auto Loader | 238 | 2 | 2Theta: X, Intensity: Y | basic: line | PASS | [table](screenshots/27_XRD__quick_scan_xrdml_1_table.png) | [plot](screenshots/27_XRD__quick_scan_xrdml_2_plot.png) |
| 28 | `XRD/repeated_scans.xrdml` | Auto Loader | 3047 | 5 | 2Theta: X, Intensity (sum of 3 scans): Y | basic: line | PASS | [table](screenshots/28_XRD__repeated_scans_xrdml_1_table.png) | [plot](screenshots/28_XRD__repeated_scans_xrdml_2_plot.png) |
| 29 | `XRD/schema1.5_scan.XRDML` | Auto Loader | 6155 | 2 | 2Theta: X, Intensity: Y | basic: line | PASS | [table](screenshots/29_XRD__schema1_5_scan_XRDML_1_table.png) | [plot](screenshots/29_XRD__schema1_5_scan_XRDML_2_plot.png) |
| 30 | `XRD/smartlab_si_powder.ras` | Auto Loader | 3001 | 2 | 2Theta: X, Intensity: Y | basic: line | PASS | [table](screenshots/30_XRD__smartlab_si_powder_ras_1_table.png) | [plot](screenshots/30_XRD__smartlab_si_powder_ras_2_plot.png) |
| 31 | `XRD.csv` | Auto Loader | 5712 | 2 | Angle: X, Intensity: Y | basic: line | PASS | [table](screenshots/31_XRD_csv_1_table.png) | [plot](screenshots/31_XRD_csv_2_plot.png) |
| 32 | `batch/sample_001.csv` | Auto Loader | 3 | 4 | Time: X, Voltage: Y, Error: Y Error, Group: Group | basic: scatter_line | PASS | [table](screenshots/32_batch__sample_001_csv_1_table.png) | [plot](screenshots/32_batch__sample_001_csv_2_plot.png) |
| 33 | `batch/sample_002.csv` | Auto Loader | 3 | 4 | Time: X, Voltage: Y, Error: Y Error, Group: Group | basic: scatter_line | PASS | [table](screenshots/33_batch__sample_002_csv_1_table.png) | [plot](screenshots/33_batch__sample_002_csv_2_plot.png) |
| 34 | `sample_linear.csv` | Auto Loader | 4 | 4 | Time: X, Voltage: Y, Error: Y Error, Group: Group | basic: errorbar | PASS | [table](screenshots/34_sample_linear_csv_1_table.png) | [plot](screenshots/34_sample_linear_csv_2_plot.png) |
| 35 | `sample_nanoindentation.csv` | Nanoindentation Loader | 4 | 5 | Depth (nm): X, Load (mN): Y | nanoindentation: load_depth | PASS | [table](screenshots/35_sample_nanoindentation_csv_1_table.png) | [plot](screenshots/35_sample_nanoindentation_csv_2_plot.png) |
| 36 | `sine_wave.csv` | Auto Loader | 41 | 3 | x: X, sin_error: Y Error | basic: errorbar | PASS | [table](screenshots/36_sine_wave_csv_1_table.png) | [plot](screenshots/36_sine_wave_csv_2_plot.png) |
| 37 | `batch/ (bulk run)` | sequence recorded on batch/sample_001.csv | 2 |  | exported: sample_001, sample_002 | plot.png per file | PASS | [table](screenshots/37_bulk_batch_1_run_sequence.png) | [plot](screenshots/37_bulk_batch_2_first_output_plot.png) |
| 38 | `XRD/anneal_series/ (bulk run)` | sequence recorded on XRD/anneal_series/tio2_400C.ras | 3 |  | exported: tio2_400C, tio2_600C, tio2_800C | plot.png per file | PASS | [table](screenshots/38_bulk_XRD__anneal_series_1_run_sequence.png) | [plot](screenshots/38_bulk_XRD__anneal_series_2_first_output_plot.png) |
| 39 | `OES/ (bulk run)` | sequence recorded on OES/spectrum_1.HRF | 3 |  | exported: spectrum_1, spectrum_2, spectrum_3 | plot.png per file | PASS | [table](screenshots/39_bulk_OES_1_run_sequence.png) | [plot](screenshots/39_bulk_OES_2_first_output_plot.png) |

## Screenshots

### 1. `AI_Examples/anneal_01.csv` (PASS)

![AI_Examples/anneal_01.csv table](screenshots/01_AI_Examples__anneal_01_csv_1_table.png)

![AI_Examples/anneal_01.csv plot](screenshots/01_AI_Examples__anneal_01_csv_2_plot.png)

### 2. `AI_Examples/capacitor_discharge.csv` (PASS)

![AI_Examples/capacitor_discharge.csv table](screenshots/02_AI_Examples__capacitor_discharge_csv_1_table.png)

![AI_Examples/capacitor_discharge.csv plot](screenshots/02_AI_Examples__capacitor_discharge_csv_2_plot.png)

### 3. `AI_Examples/ftir_wavenumber.csv` (PASS)

![AI_Examples/ftir_wavenumber.csv table](screenshots/03_AI_Examples__ftir_wavenumber_csv_1_table.png)

![AI_Examples/ftir_wavenumber.csv plot](screenshots/03_AI_Examples__ftir_wavenumber_csv_2_plot.png)

### 4. `AI_Examples/methylene_blue.uvs` (PASS)

![AI_Examples/methylene_blue.uvs table](screenshots/04_AI_Examples__methylene_blue_uvs_1_table.png)

![AI_Examples/methylene_blue.uvs plot](screenshots/04_AI_Examples__methylene_blue_uvs_2_plot.png)

### 5. `AI_Examples/methylene_blue_single_scan.uvs` (PASS)

![AI_Examples/methylene_blue_single_scan.uvs table](screenshots/05_AI_Examples__methylene_blue_single_scan_uvs_1_table.png)

![AI_Examples/methylene_blue_single_scan.uvs plot](screenshots/05_AI_Examples__methylene_blue_single_scan_uvs_2_plot.png)

### 6. `AI_Examples/resistance_films/film_01.csv` (PASS)

![AI_Examples/resistance_films/film_01.csv table](screenshots/06_AI_Examples__resistance_films__film_01_csv_1_table.png)

![AI_Examples/resistance_films/film_01.csv plot](screenshots/06_AI_Examples__resistance_films__film_01_csv_2_plot.png)

### 7. `AI_Examples/resistance_films/film_02.csv` (PASS)

![AI_Examples/resistance_films/film_02.csv table](screenshots/07_AI_Examples__resistance_films__film_02_csv_1_table.png)

![AI_Examples/resistance_films/film_02.csv plot](screenshots/07_AI_Examples__resistance_films__film_02_csv_2_plot.png)

### 8. `AI_Examples/uvvis_spectra/sample_A.csv` (PASS)

![AI_Examples/uvvis_spectra/sample_A.csv table](screenshots/08_AI_Examples__uvvis_spectra__sample_A_csv_1_table.png)

![AI_Examples/uvvis_spectra/sample_A.csv plot](screenshots/08_AI_Examples__uvvis_spectra__sample_A_csv_2_plot.png)

### 9. `AI_Examples/uvvis_spectra/sample_B.csv` (PASS)

![AI_Examples/uvvis_spectra/sample_B.csv table](screenshots/09_AI_Examples__uvvis_spectra__sample_B_csv_1_table.png)

![AI_Examples/uvvis_spectra/sample_B.csv plot](screenshots/09_AI_Examples__uvvis_spectra__sample_B_csv_2_plot.png)

### 10. `AI_Examples/uvvis_spectra/sample_C.csv` (PASS)

![AI_Examples/uvvis_spectra/sample_C.csv table](screenshots/10_AI_Examples__uvvis_spectra__sample_C_csv_1_table.png)

![AI_Examples/uvvis_spectra/sample_C.csv plot](screenshots/10_AI_Examples__uvvis_spectra__sample_C_csv_2_plot.png)

### 11. `AI_Examples/voltage_ramp.csv` (PASS)

![AI_Examples/voltage_ramp.csv table](screenshots/11_AI_Examples__voltage_ramp_csv_1_table.png)

![AI_Examples/voltage_ramp.csv plot](screenshots/11_AI_Examples__voltage_ramp_csv_2_plot.png)

### 12. `EDS/edax_map.csv` (PASS)

![EDS/edax_map.csv table](screenshots/12_EDS__edax_map_csv_1_table.png)

![EDS/edax_map.csv plot](screenshots/12_EDS__edax_map_csv_2_plot.png)

### 13. `EDS/eds_spectrum.msa` (PASS)

![EDS/eds_spectrum.msa table](screenshots/13_EDS__eds_spectrum_msa_1_table.png)

![EDS/eds_spectrum.msa plot](screenshots/13_EDS__eds_spectrum_msa_2_plot.png)

### 14. `EDS/smartquant_spot.csv` (PASS)

![EDS/smartquant_spot.csv table](screenshots/14_EDS__smartquant_spot_csv_1_table.png)

![EDS/smartquant_spot.csv plot](screenshots/14_EDS__smartquant_spot_csv_2_plot.png)

### 15. `FTIR/polystyrene_film.jdx` (PASS)

![FTIR/polystyrene_film.jdx table](screenshots/15_FTIR__polystyrene_film_jdx_1_table.png)

![FTIR/polystyrene_film.jdx plot](screenshots/15_FTIR__polystyrene_film_jdx_2_plot.png)

### 16. `OES/spectrum_1.HRF` (PASS)

![OES/spectrum_1.HRF table](screenshots/16_OES__spectrum_1_HRF_1_table.png)

![OES/spectrum_1.HRF plot](screenshots/16_OES__spectrum_1_HRF_2_plot.png)

### 17. `OES/spectrum_2.HRF` (PASS)

![OES/spectrum_2.HRF table](screenshots/17_OES__spectrum_2_HRF_1_table.png)

![OES/spectrum_2.HRF plot](screenshots/17_OES__spectrum_2_HRF_2_plot.png)

### 18. `OES/spectrum_3.HRF` (PASS)

![OES/spectrum_3.HRF table](screenshots/18_OES__spectrum_3_HRF_1_table.png)

![OES/spectrum_3.HRF plot](screenshots/18_OES__spectrum_3_HRF_2_plot.png)

### 19. `OES.HRF` (PASS)

![OES.HRF table](screenshots/19_OES_HRF_1_table.png)

![OES.HRF plot](screenshots/19_OES_HRF_2_plot.png)

### 20. `Thermal/tga_calcium_oxalate.txt` (PASS)

![Thermal/tga_calcium_oxalate.txt table](screenshots/20_Thermal__tga_calcium_oxalate_txt_1_table.png)

![Thermal/tga_calcium_oxalate.txt plot](screenshots/20_Thermal__tga_calcium_oxalate_txt_2_plot.png)

### 21. `XPS/phi_c1s_scan.csv` (PASS)

![XPS/phi_c1s_scan.csv table](screenshots/21_XPS__phi_c1s_scan_csv_1_table.png)

![XPS/phi_c1s_scan.csv plot](screenshots/21_XPS__phi_c1s_scan_csv_2_plot.png)

### 22. `XRD/anneal_series/tio2_400C.ras` (PASS)

![XRD/anneal_series/tio2_400C.ras table](screenshots/22_XRD__anneal_series__tio2_400C_ras_1_table.png)

![XRD/anneal_series/tio2_400C.ras plot](screenshots/22_XRD__anneal_series__tio2_400C_ras_2_plot.png)

### 23. `XRD/anneal_series/tio2_600C.ras` (PASS)

![XRD/anneal_series/tio2_600C.ras table](screenshots/23_XRD__anneal_series__tio2_600C_ras_1_table.png)

![XRD/anneal_series/tio2_600C.ras plot](screenshots/23_XRD__anneal_series__tio2_600C_ras_2_plot.png)

### 24. `XRD/anneal_series/tio2_800C.ras` (PASS)

![XRD/anneal_series/tio2_800C.ras table](screenshots/24_XRD__anneal_series__tio2_800C_ras_1_table.png)

![XRD/anneal_series/tio2_800C.ras plot](screenshots/24_XRD__anneal_series__tio2_800C_ras_2_plot.png)

### 25. `XRD/origin_peak_fit.csv` (PASS)

![XRD/origin_peak_fit.csv table](screenshots/25_XRD__origin_peak_fit_csv_1_table.png)

![XRD/origin_peak_fit.csv plot](screenshots/25_XRD__origin_peak_fit_csv_2_plot.png)

### 26. `XRD/panalytical_export.csv` (PASS)

![XRD/panalytical_export.csv table](screenshots/26_XRD__panalytical_export_csv_1_table.png)

![XRD/panalytical_export.csv plot](screenshots/26_XRD__panalytical_export_csv_2_plot.png)

### 27. `XRD/quick_scan.xrdml` (PASS)

![XRD/quick_scan.xrdml table](screenshots/27_XRD__quick_scan_xrdml_1_table.png)

![XRD/quick_scan.xrdml plot](screenshots/27_XRD__quick_scan_xrdml_2_plot.png)

### 28. `XRD/repeated_scans.xrdml` (PASS)

![XRD/repeated_scans.xrdml table](screenshots/28_XRD__repeated_scans_xrdml_1_table.png)

![XRD/repeated_scans.xrdml plot](screenshots/28_XRD__repeated_scans_xrdml_2_plot.png)

### 29. `XRD/schema1.5_scan.XRDML` (PASS)

![XRD/schema1.5_scan.XRDML table](screenshots/29_XRD__schema1_5_scan_XRDML_1_table.png)

![XRD/schema1.5_scan.XRDML plot](screenshots/29_XRD__schema1_5_scan_XRDML_2_plot.png)

### 30. `XRD/smartlab_si_powder.ras` (PASS)

![XRD/smartlab_si_powder.ras table](screenshots/30_XRD__smartlab_si_powder_ras_1_table.png)

![XRD/smartlab_si_powder.ras plot](screenshots/30_XRD__smartlab_si_powder_ras_2_plot.png)

### 31. `XRD.csv` (PASS)

![XRD.csv table](screenshots/31_XRD_csv_1_table.png)

![XRD.csv plot](screenshots/31_XRD_csv_2_plot.png)

### 32. `batch/sample_001.csv` (PASS)

![batch/sample_001.csv table](screenshots/32_batch__sample_001_csv_1_table.png)

![batch/sample_001.csv plot](screenshots/32_batch__sample_001_csv_2_plot.png)

### 33. `batch/sample_002.csv` (PASS)

![batch/sample_002.csv table](screenshots/33_batch__sample_002_csv_1_table.png)

![batch/sample_002.csv plot](screenshots/33_batch__sample_002_csv_2_plot.png)

### 34. `sample_linear.csv` (PASS)

![sample_linear.csv table](screenshots/34_sample_linear_csv_1_table.png)

![sample_linear.csv plot](screenshots/34_sample_linear_csv_2_plot.png)

### 35. `sample_nanoindentation.csv` (PASS)

![sample_nanoindentation.csv table](screenshots/35_sample_nanoindentation_csv_1_table.png)

![sample_nanoindentation.csv plot](screenshots/35_sample_nanoindentation_csv_2_plot.png)

### 36. `sine_wave.csv` (PASS)

![sine_wave.csv table](screenshots/36_sine_wave_csv_1_table.png)

![sine_wave.csv plot](screenshots/36_sine_wave_csv_2_plot.png)

### 37. `batch/ (bulk run)` (PASS)

![batch/ (bulk run) table](screenshots/37_bulk_batch_1_run_sequence.png)

![batch/ (bulk run) plot](screenshots/37_bulk_batch_2_first_output_plot.png)

### 38. `XRD/anneal_series/ (bulk run)` (PASS)

![XRD/anneal_series/ (bulk run) table](screenshots/38_bulk_XRD__anneal_series_1_run_sequence.png)

![XRD/anneal_series/ (bulk run) plot](screenshots/38_bulk_XRD__anneal_series_2_first_output_plot.png)

### 39. `OES/ (bulk run)` (PASS)

![OES/ (bulk run) table](screenshots/39_bulk_OES_1_run_sequence.png)

![OES/ (bulk run) plot](screenshots/39_bulk_OES_2_first_output_plot.png)
