# **Exploring Vehicle-to-Grid (V2G) Integration and Connecting Behavior in E2M2s**

This repository contains the model code, data and analysis scripts of the V2G study by **Bucksteeg et al. (2026) [DOI: ...]**, *Is it plugged in? How connecting behavior shapes the system value of vehicle-to-grid in Europe*. The study asks how often electric vehicles (EVs) are really plugged in and what this means for the European power system until 2050.

The <kbd>MCMC toolbox</kbd> turns survey, field trial and measured charger data into hourly plug-in probabilities. They enter the open-source energy system model osE2M2s (<kbd>GAMS</kbd>), which optimizes investment and dispatch for 2030 to 2050. The study compares four availability cases.

| Availability case | Annual mean plug-in probability | Data basis | Parameter in the model |
|---|---|---|---|
| Full | 100% | All EVs are always connected (reference) | `b_iLoadPluginProb_100` |
| Average | 57% | Field trial on bidirectional charging (FfE 2023) | `b_iLoadPluginProb_57` |
| Low | 16% | Survey of EV owners (n = 260) | `b_iLoadPluginProb_16` |
| Seasonal | 24% | Measured occupancy of 5,534 residential chargers in Denmark (Ziras et al. 2024) | `b_iLoadPluginProb_season24` |

## Contents
- [Folder layout](#folder-layout)
- [System requirements](#system-requirements)
- [Installation guide](#installation-guide)
- [Demo](#demo)
- [Instructions for use](#instructions-for-use)
- [MCMC toolbox](#mcmc-toolbox)
- [Home charging power and its sources](#home-charging-power-and-its-sources)
- [Reproducing the figures and tables](#reproducing-the-figures-and-tables)
- [Licence and citation](#licence-and-citation)

## Folder layout

```
├─ osE2M2s_v01.gms                          # Model file
├─ Input/
│  ├─ inc_structure/E2M2s_inputs.gms        # Reads all sets and parameters (one file with table of contents)
│  └─ Inc_database/                         # Input data of the model (.inc files)
├─ Hourly_Input_Preparation/                # Scripts for the hourly input data, one folder per step
│  ├─ 01_Time_Sets_and_Monthly_Data/
│  ├─ ...
│  ├─ 08_EV_Charging_Power/                 # Home charging power per market area
│  ├─ 10_MCMC_Plugin_Probabilities/         # MCMC toolbox (Jupyter notebook) with the survey data
│  └─ 11_Typical_Week_Clustering/           # Selection of the typical weeks
├─ Output/
│  ├─ GDX/                                  # Filled by the model run
│  ├─ MainResults_V2G_results_Hourly.xlsx   # Results of the four availability cases
│  └─ Sensitivities_V2G_results_hourly.xlsx # Results of the gas price and battery sensitivities
└─ Supplementary_Material/                  # Scripts and source data of all figures and tables
   ├─ Fig1_... to Fig8_...                  # Figures of the paper
   ├─ SuppFig01_... to SuppFig11_...        # Supplementary Figures
   ├─ SuppTable01_... to SuppTable03_...    # Supplementary Tables, SuppTable02 with the charging power sources
   └─ V2G_discharged_battery_share/         # Share of the battery capacity that the model uses for V2G
```

## System requirements

**Software**

| Software | Used for | Tested versions |
|---|---|---|
| Windows | All parts | Windows Server 2022 |
| <kbd>GAMS</kbd> with an LP solver | Model runs | GAMS 53.3.1 and 54.6.1 with <kbd>CPLEX</kbd> |
| <kbd>Python</kbd> | Input preparation, MCMC toolbox, figures | 3.12.3 |
| `numpy` | | 2.5.1 |
| `pandas` | | 2.2.3 and 3.0.5 |
| `matplotlib` (3.10 or higher) | | 3.11.1 |
| `scipy` | MCMC toolbox | 1.18.0 |
| `openpyxl` | Reading the data | 3.1.5 |
| `geopandas` | Map in Figure 4 | 1.2.0 |
| <kbd>Jupyter</kbd> | MCMC toolbox | `ipykernel` 7.3.0 |
| <kbd>Excel</kbd> or another spreadsheet program | Viewing results and source data | Microsoft 365 (version 16) |

GAMS and CPLEX need a licence. Other LP solvers should work but were not tested. The include paths are written for Windows and have to be adapted on case-sensitive file systems. The font Arial is used in the figures and is replaced automatically if it is not installed.

**Hardware**

The Python parts run on a normal desktop computer. The model is a large linear program and was solved on a workstation with 12 cores (Intel Xeon w5-2455X) and 128 GB of RAM. We recommend a similar hardware configuration.

## Installation guide

1. Clone the branch of this study (about 1.3 GB):

   ```text
   git clone --branch Paper-V2G --single-branch https://github.com/ude-ewl/osE2M2s.git
   ```

2. Install the Python packages:

   ```text
   pip install numpy pandas matplotlib scipy openpyxl geopandas jupyter
   ```

3. Install <kbd>GAMS</kbd> with a <kbd>CPLEX</kbd> licence. This is only needed for model runs.

The installation takes about 1 to 2 hours on a normal desktop computer, most of it for GAMS.

## Demo

Run any figure script to test the Python installation. This takes a few seconds, for example for Figure 1:

```text
python Supplementary_Material/Fig1_plug_in_profiles/Fig1_plug_in_profiles.py
```

A window opens and shows Figure 1 of the paper.

To start the model, open <kbd>osE2M2s_v01.gms</kbd> in GAMS Studio and run it, or use the command line in the main folder:

```text
gams osE2M2s_v01.gms
```

For a short test of about 20 to 25 minutes, keep only 2030 active in <kbd>Input/Inc_database/Set simYears.inc</kbd> by adding a `*` in front of the other years. With the preset case, the log then reports an optimal solution with an objective value of about 418.7 billion EUR.

The paths to <kbd>Input/</kbd> and <kbd>Output/</kbd> do not have to be adapted. GAMS finds both folders automatically through the first two commands of the model file:

```gams
$SETGLOBAL PATH_IN_DATA %system.fp%Input
$SETGLOBAL PATH_OUT %system.fp%Output
```

## Instructions for use

### Choose the availability case and the sensitivity
All model changes for this study are marked with `For V2G (MB)` in the code. The code is preset to full availability without sensitivities. To switch, add or remove the `*` at the beginning of **lines 1213 to 1228** in <kbd>osE2M2s_v01.gms</kbd>. Only one line of each block may be active.

```gams
*    iLoadPluginProb(time, power_plant)    = b_iLoadPluginProb_16(time, power_plant, simyear);
*    iLoadPluginProb(time, power_plant)    = b_iLoadPluginProb_57(time, power_plant, simyear);
*    iLoadPluginProb(time, power_plant)    = b_iLoadPluginProb_season24(time, power_plant, simyear);
    iLoadPluginProb(time, power_plant)    = b_iLoadPluginProb_100(time, power_plant, simyear);
[...]
    fuel_price(primary_energy,zone)= b_fuel_price(simyear, primary_energy, zone)*(1+gr_cost_inv)**(numyear(simyear)-2010);
*    fuel_price(primary_energy,zone)= b_fuel_price_doubleGAS(simyear, primary_energy, zone)*(1+gr_cost_inv)**(numyear(simyear)-2010);

    cap_ref(exist_plant(power_plant, heat_regio)) = bcap_ref(power_plant, heat_regio, simyear);
*    cap_ref(exist_plant(power_plant, heat_regio)) = bcap_ref_50GWBAT(power_plant, heat_regio, simyear);
*    cap_ref(exist_plant(power_plant, heat_regio)) = bcap_ref_100GWBAT(power_plant, heat_regio, simyear);
```

| Sensitivity | Line to activate |
|---|---|
| Doubled gas price | `b_fuel_price_doubleGAS` |
| +50 GW battery storage (70 GW in 2030) | `bcap_ref_50GWBAT` |
| +100 GW battery storage (120 GW in 2030) | `bcap_ref_100GWBAT` |

### Reproduce the model results
The model is solved in a recursive-dynamic way. The years from 2030 to 2050 are optimized one after another, and the investments of each year are carried over to the next. Every year is represented by six typical weeks and three extreme weeks in hourly resolution.

One case takes about 2 days and creates the file <kbd>Output/GDX/E2M2s_simyear.gdx</kbd> (about 4 GB). Rename it after each run because the next run overwrites it. The number of CPU threads is set at the beginning of the model file (`threads 12`).

### Create the hourly input data
The original version of the model uses typical days. This study moves to typical weeks in hourly resolution to represent V2G in more detail. The scripts in <kbd>Hourly_Input_Preparation/</kbd> convert the input data accordingly. All files that the model needs are already in <kbd>Input/Inc_database/</kbd>, so this step is optional. Each folder contains a script, its input data (<kbd>Input/</kbd>) and its result (<kbd>Output_Inc/</kbd>).

| Step | Creates | External data |
|---|---|---|
| 01 | Time sets, plant availability and transmission capacities | |
| 02 | Hydro inflows and reservoir limits | |
| 03 | Wind and PV profiles | PECD 2023.2 and TYNDP 2024 (ENTSO-E) |
| 04 | Electricity demand | Hourly load 2012 (ENTSO-E) |
| 05 | Heat demand | When2Heat (Open Power System Data) |
| 06 | Hydrogen demand | |
| 07 | Driving profiles of the EV clusters | TYNDP 2024 (ENTSO-E) |
| 08 | Charging and discharging power of the EVs | See [Home charging power and its sources](#home-charging-power-and-its-sources) |
| 09 | Battery capacity of the EVs | |
| 10 | Plug-in probabilities ([MCMC toolbox](#mcmc-toolbox)) | Survey, FfE (2023), Ziras et al. (2024) |
| 11 | Typical weeks and scaled time series (Figure 8) | Results of steps 02 to 08 |

The wind, PV, electricity and heat profiles use the weather year 2012. All scripts together take about two minutes. Run step 11 last because it reads the results of the earlier steps.

To use your own data, replace the files in the folder <kbd>Input/</kbd> of a step and run its script. After changes in steps 02 to 08, also run step 11. Then copy the new files to <kbd>Input/Inc_database/</kbd> if a file with the same name exists there.

## MCMC toolbox
The toolbox is the notebook <kbd>Hourly_Input_Preparation/10_MCMC_Plugin_Probabilities/Run_MCMC_modul.ipynb</kbd>. Open it in Jupyter and run it from top to bottom. The notebook
- cleans and filters the EV survey data (<kbd>raw_data_surveyV2G.csv</kbd>, variables explained in <kbd>codebook_surveyV2G.xlsx</kbd>),
- estimates hourly transition matrices between the states connected and disconnected (method in Figure 7),
- simulates the plug-in behavior of a large EV fleet and compares it with the survey,
- writes the plug-in probabilities of all four availability cases to <kbd>Output_Inc/</kbd>,
- shows Figure 1, Supplementary Figures 1 to 4 and the statistics of Supplementary Table 1.

The fleet size is preset to `n_vehicles = 100_000` for a quick run of less than a minute. Supplementary Figure 3 uses the full EV fleet of 2035. To reproduce it exactly, activate the line `n_vehicles = 101_300_000` in step 11 of the notebook, which needs much more memory. The input data of the model do not depend on the fleet size.

## Home charging power and its sources
The maximum home charging and discharging power differs between countries. The research behind the assumed values is documented for all 34 market areas in

<kbd>Supplementary_Material/SuppTable02_home_charging_power/SupplementaryData_SuppTable02_home_charging_power.xlsx</kbd>

The first sheet lists the group, the power from 2030 to 2050 (kW), the rationale and the source with its link. The second sheet explains how the groups were formed. Supplementary Table 2 of the paper is a summary by group. Step 08 of the input preparation brings the values into the model.

## Reproducing the figures and tables
Each figure folder in <kbd>Supplementary_Material/</kbd> contains one Python script and its source data (<kbd>SourceData_....xlsx</kbd>). The script shows the figure in its real size and does not save it. The size on the screen can be changed with `figure.dpi`. Figure 6 and Supplementary Figure 10 take two to four minutes because of their large data sets.

| Folder | Content |
|---|---|
| `Fig1_plug_in_profiles` | Hourly plug-in probabilities of the availability cases |
| `Fig2_generation` | Electricity generation, storage and charging |
| `Fig3_peak_hour_generation` | Generation in the summer and winter peak hour |
| `Fig4_cross_border_capacity` | Benefits of additional cross-border capacity |
| `Fig5_system_costs` | System costs and added value per EV |
| `Fig6_electricity_prices` | Electricity prices |
| `Fig7_MCMC_scheme` | Scheme of the MCMC approach (no data) |
| `Fig8_typical_weeks` | Selection of the typical weeks |
| `SuppFig01_survey_responses` | Battery capacity, battery sharing and price premium |
| `SuppFig02_flexibility_preferences` | Flexibility preferences of EV owners |
| `SuppFig03_MCMC_validation` | Validation of the Markov-chain model |
| `SuppFig04_monthly_plug_in_profiles` | Monthly profiles of the seasonal case |
| `SuppFig05_capacities` | Installed capacities |
| `SuppFig06_system_costs_gas_price` | System costs with doubled gas prices |
| `SuppFig07_generation_gas_price` | Generation with doubled gas prices |
| `SuppFig08_CO2_costs` | CO<sub>2</sub> costs and CO<sub>2</sub> prices |
| `SuppFig09_generation_battery` | Generation with more battery storage |
| `SuppFig10_electricity_prices_battery` | Electricity prices with more battery storage |
| `SuppFig11_system_costs_battery` | System costs with more battery storage |
| `SuppTable01_survey_statistics` | Survey values and descriptive statistics |
| `SuppTable02_home_charging_power` | Home charging power per market area with sources |
| `SuppTable03_curtailment` | Curtailment of wind and PV |
| `V2G_discharged_battery_share` | Model data and calculation of the discharged share of the battery capacity |

## Licence and citation
The contents of this repository are available under the MIT license, see the [LICENSE](https://github.com/ude-ewl/osE2M2s/blob/main/LICENSE) file in the main branch. Third-party input data remain under the licences of their providers.

If you use this code or data in academic work, please cite the model and, once it is published, the corresponding paper.

- **the paper:** Bucksteeg, M., Delic, M., Chen, H. & Poier, S. (2026). Is it plugged in? How connecting behavior shapes the system value of vehicle-to-grid in Europe. [DOI: ...]
- **the model:** Weber, C. & Bucksteeg, M. (2025). osE2M2s. https://doi.org/10.5281/zenodo.14864389