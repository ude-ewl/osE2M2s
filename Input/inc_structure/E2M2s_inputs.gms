*===============================================================================================
*  E2M2s_inputs.gms  -  ONE file that reads ALL input data of the model
*===============================================================================================
*  What this file does:
*    It declares every input set and input parameter of E2M2s and fills them with the
*    data files stored in  %PATH_IN_DATA%\inc_database\  ("Set ... .inc" / "Par ... .inc").
*    The model code (osE2M2s_v01.gms) only needs ONE line to load all inputs:
*        $include "%PATH_IN_DATA%\inc_structure\E2M2s_inputs.gms"
*
*  Naming rules used in this file:
*    b_name / bname  = raw data for ALL base years (index byear), read from the database
*    name            = the same data for the CURRENT simulation year, filled later in the
*                      simyear loop of the model code (declared here, no data yet)
*    name0           = value in the base year, scaled later in the model code
*
*  Tag [8760]:
*    Sets and parameters marked with [8760] are hourly (time labels 'MM-DD hh:mm') or monthly
*    data of the hourly version. Only the hours of the typical weeks are modelled: every hour
*    counts with its weight freq_time, the time series are read from the scaled files *_tw.inc
*    in inc_database (see section 1.2, typical weeks).
*
*-----------------------------------------------------------------------------------------------
*  TABLE OF CONTENTS
*-----------------------------------------------------------------------------------------------
*  1  SETS (all sets in one place)
*     1.1  Time sets ................................................... [8760]
*     1.2  Years
*     1.3  Energy products and helper sets
*     1.4  Regions (zones, heat regions, countries)
*     1.5  Fuels and power plants
*     1.6  Transmission grid (electricity and hydrogen)
*
*  2  TIME-DEPENDENT PARAMETERS ........................................... [8760]
*     2.1  Demand time series (electricity, heat, trade) ................... [8760]
*     2.2  Renewable feed-in profiles (wind, PV) ........................... [8760]
*     2.3  Hydro inflows ................................................... [8760]
*     2.4  E-mobility / V2G time series (plug-in, arrival, demand) ......... [8760]
*     2.5  Monthly parameters .............................................. [8760]
*
*  3  OTHER PARAMETERS (not time-dependent)
*     3.1  Costs and prices
*     3.2  CO2 (emission factors, caps)
*     3.3  Capacities and capacity limits
*     3.4  Technical plant data (efficiencies, PQ factors, minimum load)
*     3.5  Annual demand data (e-mobility totals)
*
*  Base years: only the simulation years 2030 ... 2050 (Set simYears.inc) are in the database.
*===============================================================================================


*###############################################################################################
*  1  SETS
*###############################################################################################

*-----------------------------------------------------------------------------------------------
*  1.1  Time sets                                                                    [8760]
*-----------------------------------------------------------------------------------------------
*  One full year with hourly resolution (8760 hours, no leap year).
*  Time labels 'MM-DD hh:mm' = start of the hour, the same for all base years:
*  '01-01 00:00' = 1 January 00:00-01:00 ... '12-31 23:00' = 31 December 23:00-24:00.
*  The order of the labels in Set Time.inc defines ord(time) = hour of the year (1 ... 8760).
*  Deterministic year: no scenario tree, so there is no node index.

Set time            "hours of the model year in chronological order"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set time.inc"
/;
alias (time, time1);

Set month           "calendar months"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set month.inc"
/;
alias (month, month1);

Set water_scen      "water (inflow) scenarios"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set water_scen.inc"
/;

*--- calendar data ---------------------------------------------------------------------------
Parameter month_days(month) "number of days per month"
/ Jan 31, Feb 28, Mar 31, Apr 30, May 31, Jun 30, Jul 31, Aug 31, Sep 30, Oct 31, Nov 30, Dec 31 /;

*--- mapping of each hour to its month ------------------------------------------------------
Parameter month_last_hour(month) "last hour of the year that belongs to a month";
month_last_hour(month) = 24 * sum(month1$(ord(month1) <= ord(month)), month_days(month1));

Set month_time(month, time)      "maps each hour of the year to its month";
month_time(month, time)$(ord(time) >  month_last_hour(month) - 24 * month_days(month)
                     and ord(time) <= month_last_hour(month)) = yes;

*--- hours included in the model run ---------------------------------------------------------
Set t_model(time) "hours of the typical weeks in the simulation year (set in the simyear loop)";

*-----------------------------------------------------------------------------------------------
*  1.2  Years
*-----------------------------------------------------------------------------------------------
Set byear           "all base years"
/
2000*2100
/;

Set simyear(byear)  "simulation years, solved one after another"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set simYears.inc"
/;

Parameter numyear(byear) "numerical value of a year";
* assumption: byear always starts with the year 2000
numyear(byear) = ord(byear) + 1999;

*--- typical weeks ---------------------------------------------------------------------------
* Created by Hourly_Input_Preparation\11_Typical_Week_Clustering (subfolder Output_Inc, copied to
* inc_database). The typical weeks are chosen separately for every simulation year. Every hour
* counts with its weight freq_time (number of weeks of the year it represents).
Set tw "typical weeks (tw = typical week, ex = extreme week)" / tw1*tw40, ex1*ex5 /;

Set b_tw_time(byear, tw, time)     "hours of each typical week per base year"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set tw_time.inc"
/;
Set tw_time(tw, time)              "hours of each typical week in the simulation year";

Parameter b_freq_time(byear, time)           "weight of an hour: number of weeks of the year its typical week represents"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par freq_time.inc"
/;
Parameter freq_time(time)                    "weight of an hour in the simulation year";

Parameter b_freq_month(byear, time, month)   "weight of an hour for the monthly hydro balance (sum per month = hours of the month)"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par freq_month.inc"
/;
Parameter freq_month(time, month)            "weight of an hour for the monthly hydro balance in the simulation year";

Set b_tw_map(byear, time, time1)   "hour of the year (time) -> hour of the typical week that represents it (time1)"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set tw_map.inc"
/;
Set tw_map(time, time1)            "hour of the year -> model hour in the simulation year (used for 8760 h outputs)";


*-----------------------------------------------------------------------------------------------
*  1.3  Energy products and helper sets
*-----------------------------------------------------------------------------------------------
Set product   "energy products"                 /electricity, heat, h2, methane/;
Set spill     "spill levels"                    /spill1, spill2/;


*-----------------------------------------------------------------------------------------------
*  1.4  Regions (zones, heat regions, countries)
*-----------------------------------------------------------------------------------------------
Set bregio          "all electricity and heat regions"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set bregio.inc"
/;

Set zone(bregio)    "model regions for electricity supply (bidding zones)"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set zone_ptdf.inc"
/;
alias (zone, zzone);

Set country         "model countries"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set countries.inc"
/;

Set heat_regio(bregio) "heat regions (assigned to zones by heatregio_in_zone)"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set heatregio.inc"
/;

Set heatregio_in_zone(heat_regio, zone)          "heat regions in a zone"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set heatregions_in_zone.inc"
/;

Set heatregio_in_country(heat_regio, country)    "heat regions in a country"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set HeatRegions - Country.inc"
/;

Set heat_regio_countries(heat_regio, country)    "heat regions in a country (same data as heatregio_in_country)"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set HeatRegions - Country.inc"
/;

Set zone_in_country(zone, country)               "zones in a country"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set Zone - Country.inc"
/;

Set heat_regio_co2_subset2(heat_regio)           "heat regions of one single country (CO2 subset 2)"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set heatregio_co2_subset2.inc"
/;

Set h2_import_zones(bregio)                      "zones that can import H2 from third countries"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set h2 import zones.inc"
/;


*-----------------------------------------------------------------------------------------------
*  1.5  Fuels and power plants
*-----------------------------------------------------------------------------------------------
Set primary_energy  "primary energies (fuels)"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set primaryenergy.inc"
/;

Set power_plant     "all plant types in the model (existing and new)"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set plant exist.inc"
$INCLUDE "%PATH_IN_DATA%\inc_database\Set plant new.inc"
/;

Set inv_plant(power_plant) "plant types available for investment"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set plant new.inc"
/;

Set fuel(power_plant, primary_energy) "fuel used by each plant type"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set plant_fuel new.inc"
$INCLUDE "%PATH_IN_DATA%\inc_database\Set plant_fuel exist.inc"
/;

Set plant_type      "groups of plant types"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set plant_type.inc"
/;

Set power_plant_type(power_plant, plant_type) "assigns plant types to plant groups"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set power_plant_type.inc"
/;

Set plant_type_wind(plant_type) "wind plant groups"
/
WIND_ON
WIND_OFF
/;

* inv_plant_regio is filled from b_inv_plant_regio in the simyear loop (may differ by year).
* inv_plant_regio2 is the same for all years and defines all allowed plant/region pairs.
Set inv_plant_regio(power_plant, heat_regio)          "investment options in the current simulation year";
Set b_inv_plant_regio(byear, power_plant, heat_regio) "investment options per region and base year"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set b_plant_heatregio New.inc"
/;

Set inv_plant_regio2(power_plant, heat_regio)         "investment options per region (all years)"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set plant_heatregio new.inc"
/;

Set exist_plant(power_plant, heat_regio)              "plant types located in each heat region"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set plant_heatregio new.inc"
$INCLUDE "%PATH_IN_DATA%\inc_database\Set Plant_HeatRegio Exist.inc"
/;


*-----------------------------------------------------------------------------------------------
*  1.6  Transmission grid (electricity and hydrogen)
*-----------------------------------------------------------------------------------------------
Set b_exist_line_CF(byear, zone, zzone)          "existing electricity lines (CF) per base year"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set line exist CF.inc"
/;
Set exist_line_CF(zone, zzone)                   "existing electricity lines (CF) in the simulation year";

Set b_exist_line_CF_h2(byear, zone, zzone)       "existing H2 pipelines (CF) per base year"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Set line exist CF H2.inc"
/;
Set exist_line_CF_h2(zone, zzone)                "existing H2 pipelines (CF) in the simulation year";


*###############################################################################################
*  2  TIME-DEPENDENT PARAMETERS                                                        [8760]
*###############################################################################################
*  All parameters in this section run over time (one value per hour) or month.

*-----------------------------------------------------------------------------------------------
*  2.1  Demand time series (electricity, heat, trade)                                  [8760]
*-----------------------------------------------------------------------------------------------
Parameter demand_Y(byear, time, bregio, product)          "demand for electricity and heat per base year"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par demand_tw.inc"
/;
Parameter demand(time, bregio, product)                   "demand in the simulation year (filled from demand_Y)";

Parameter b_demand_emob_fix(byear, time, bregio, product) "fixed e-mobility demand (uncontrolled charging) per base year"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par demand_emob_fix.inc"
/;
Parameter demand_emob_fix(time, bregio, product)          "fixed e-mobility demand in the simulation year";

Parameter ex_foreign_trade(byear, time, bregio, product)  "exogenous electricity trade with non-modelled countries"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par ex_foreign_trade.inc"
/;


*-----------------------------------------------------------------------------------------------
*  2.2  Renewable feed-in profiles (wind, PV)                                          [8760]
*-----------------------------------------------------------------------------------------------
*  Values are capacity factors (share of installed capacity).

Parameter b_wind_onshore(byear, bregio, time)   "onshore wind capacity factor"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par wind_onshore_tw.inc"
/;
Parameter wind_onshore(bregio, time);

Parameter b_wind_offshore(byear, bregio, time)  "offshore wind capacity factor"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par wind_offshore_tw.inc"
/;
Parameter wind_offshore(bregio, time);

Parameter b_PV(byear, bregio, time)             "PV capacity factor"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par PV_tw.inc"
/;
Parameter PV(bregio, time);


*-----------------------------------------------------------------------------------------------
*  2.3  Hydro inflows                                                                  [8760]
*-----------------------------------------------------------------------------------------------
Parameter b_inflow_run_river(byear, time, power_plant, bregio)     "maximum water inflow of run-of-river plants"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par b_inflow_run_river_tw.inc"
/;
Parameter inflow_run_river(time, power_plant, bregio);

Parameter b_inflow_annual_storage(byear, time, power_plant, bregio) "water inflow of (annual) hydro storage plants"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par inflow_annual_storage.inc"
/;
Parameter inflow_annual_storage(time, power_plant, bregio);

*-----------------------------------------------------------------------------------------------
*  2.4  E-mobility / V2G time series                                                   [8760]
*-----------------------------------------------------------------------------------------------
*  power_plant = e-mobility cluster. Values are shares of the cluster per hour.
*  "Leave" = car can no longer charge, "Arrive" = car can charge again.

Parameter b_iLeave(time, power_plant, byear)            "share of cars leaving per hour"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par iLeaveEmob.inc"
/;
Parameter iLeave(time, power_plant);

Parameter b_iArrive(time, power_plant, byear)           "share of cars arriving per hour"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par iArriveEmob.inc"
/;
Parameter iArrive(time, power_plant);

Parameter b_iLoadPoss(time, power_plant, byear)         "share of cars able to charge per hour"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par iLoadPossEmob.inc"
/;
Parameter iLoadPoss(time, power_plant);

Parameter b_idemand(time, power_plant, byear)           "share of the annual cluster demand per hour"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par iDemandEmob_tw.inc"
/;
Parameter idemand(time, power_plant);

* --- V2G plug-in probabilities (MCMC toolbox). Scenario is chosen in the model code (MB) ---
Parameter b_iLoadPluginProb_16(time, power_plant, byear)  "plug-in probability - Low V2G scenario (annual mean ~16 %)"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par iLoadPluginProb_16.inc"
/;

Parameter b_iLoadPluginProb_57(time, power_plant, byear)  "plug-in probability - Average V2G scenario (FfE 2023, annual mean ~57 %)"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par iLoadPluginProb_57.inc"
/;

Parameter b_iLoadPluginProb_season24(time, power_plant, byear)  "plug-in probability - Seasonal V2G scenario (monthly profiles, Ziras et al. 2024, annual mean ~24 %)"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par iLoadPluginProb_season24.inc"
/;

Parameter b_iLoadPluginProb_100(time, power_plant, byear) "plug-in probability - Full V2G scenario (annual mean 100 %)"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par iLoadPluginProb_100.inc"
/;
Parameter iLoadPluginProb(time, power_plant)              "plug-in probability of the chosen V2G scenario";

*-----------------------------------------------------------------------------------------------
*  2.5  Monthly parameters                                                             [8760]
*-----------------------------------------------------------------------------------------------
Parameter availability(power_plant, month)  "monthly availability of power plants"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par availability exist.inc"
$INCLUDE "%PATH_IN_DATA%\inc_database\Par availability new.inc"
/;

Parameter fl_ratio_max(bregio, month)       "maximum fill level ratio of hydro storages at the end of each month"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par fl_ratio_max.inc"
/;

Parameter fl_ratio_min(bregio, month)       "minimum fill level ratio of hydro storages at the end of each month"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par fl_ratio_min.inc"
/;

Parameter btrans_cap(zone, zzone, byear, month)    "electricity transmission capacity (NTC) per month"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par trans_cap_m.inc"
/;
Parameter trans_cap_m(zone, zzone, month)          "electricity transmission capacity in the simulation year";

Parameter btrans_cap_h2(zone, zzone, byear, month) "hydrogen transmission capacity per month"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par trans_cap_m H2.inc"
/;
Parameter trans_cap_m_h2(zone, zzone, month)       "hydrogen transmission capacity in the simulation year";

*###############################################################################################
*  3  OTHER PARAMETERS (not time-dependent)
*###############################################################################################

*-----------------------------------------------------------------------------------------------
*  3.1  Costs and prices
*-----------------------------------------------------------------------------------------------
Parameter ir(power_plant)                   "discount rate"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par ir.inc"
/;

Parameter gr_cost_inv                       "annual change rate of costs"
/
0.00
/;

Parameter cost_inv0(power_plant)            "investment cost in the base year"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par cost_inv new.inc"
$INCLUDE "%PATH_IN_DATA%\inc_database\Par cost_inv exist.inc"
/;
Parameter cost_inv(power_plant)             "investment cost in the simulation year";

Parameter cost_fix0(power_plant)            "fixed cost in the base year"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par cost_fix exist.inc"
$INCLUDE "%PATH_IN_DATA%\inc_database\Par cost_fix new.inc"
/;
Parameter cost_fix(power_plant)             "fixed cost in the simulation year";

Parameter cost_misc0(power_plant)           "miscellaneous (variable) cost in the base year"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par cost_misc exist.inc"
$INCLUDE "%PATH_IN_DATA%\inc_database\Par cost_misc new.inc"
/;
Parameter cost_misc(power_plant)            "miscellaneous (variable) cost in the simulation year";

Parameter cost_startup_abr0(power_plant)    "start-up wear (abrasion) cost in the base year"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par cost_startup_abr exist.inc"
$INCLUDE "%PATH_IN_DATA%\inc_database\Par cost_startup_abr new.inc"
/;
Parameter cost_startup_abr(power_plant)     "start-up wear (abrasion) cost in the simulation year";

Parameter cost_startup_fuel(power_plant)    "fuel use coefficient for start-ups"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par cost_startup_fuel exist.inc"
$INCLUDE "%PATH_IN_DATA%\inc_database\Par cost_startup_fuel new.inc"
/;

Parameter plant_degr_fct(byear, inv_plant)      "cost degression factor (investment plants)"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par plant_degr_fct.inc"
/;

Parameter plant_degr_fct2(byear, power_plant)   "cost degression factor (all plants)"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par plant_degr_fct.inc"
/;

Parameter b_fuel_price(byear, primary_energy, zone)           "fuel prices per base year"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par b_fuel_price.inc"
/;

Parameter b_fuel_price_doubleGAS(byear, primary_energy, zone) "fuel prices for the sensitivity with doubled gas prices"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par b_Fuel_Price_doubleGAS.inc"
/;

Parameter b_h2_costs_import(byear)          "H2 import cost per year"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par b_h2_costs_import.inc"
/;

Parameter cost_trans0(zone, zone)           "electricity transport cost between zones in the base year"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par trans_cost.inc"
/;
Parameter cost_trans(zone, zone)            "electricity transport cost in the simulation year";

Parameter cost_trans0_h2(zone, zone)        "H2 transport cost between zones in the base year"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par trans_cost H2.inc"
/;
Parameter cost_trans_h2(zone, zone)         "H2 transport cost in the simulation year";


*-----------------------------------------------------------------------------------------------
*  3.2  CO2 (emission factors, caps)
*-----------------------------------------------------------------------------------------------
Parameter co2factor(primary_energy)         "fuel specific CO2 emission factor [t_CO2/MWh]"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par co2factor.inc"
/;

Parameter bco2_bound(byear)                 "CO2 cap per year"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\par bco2_bound.inc"
/;
Parameter co2_bound                         "CO2 cap in the simulation year";

Parameter bco2_bound2(byear)                "second CO2 cap per year"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\par bco2_bound2.inc"
/;
Parameter co2_bound2                        "second CO2 cap in the simulation year";


*-----------------------------------------------------------------------------------------------
*  3.3  Capacities and capacity limits
*-----------------------------------------------------------------------------------------------
Parameter bcap_ref(power_plant, heat_regio, byear)           "installed capacity per region and year"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par cap_ref exist.inc"
/;

Parameter bcap_ref_50GWBAT(power_plant, heat_regio, byear)   "installed capacity with +50 GW extra batteries in Europe in 2030 (sensitivity)"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par cap_ref exist_50GWBAT.inc"
/;

Parameter bcap_ref_100GWBAT(power_plant, heat_regio, byear)  "installed capacity with +100 GW extra batteries in Europe in 2030 (sensitivity)"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par cap_ref exist_100GWBAT.inc"
/;

Parameter b_fill_level_max(byear, power_plant, bregio)       "maximum fill level of hydro storages"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par fill_level_max exist.inc"
/;
Parameter fill_level_max(power_plant, bregio)                "maximum fill level in the simulation year";

Parameter lifetime(power_plant)                              "technical lifetime of plants"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par lifetime new.inc"
$INCLUDE "%PATH_IN_DATA%\inc_database\Par lifetime exist.inc"
/;

Parameter bmax_cap(byear, primary_energy, zone)              "maximum capacity per fuel, year and zone"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par bmax_cap.inc"
/;

Parameter bmax_cap_wind(byear, plant_type, zone)             "maximum capacity per plant group, year and zone"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par bmax_cap_wind.inc"
/;

Parameter b_max_cap_imports(byear)                           "annual bound for H2 imports"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par bmax_cap_imports_h2.inc"
/;

Parameter b_max_cap_nuclear(byear, country)                  "maximum nuclear capacity per country"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par max_cap_nuclear.inc"
/;
Parameter max_cap_nuclear(country);


*-----------------------------------------------------------------------------------------------
*  3.4  Technical plant data (efficiencies, PQ factors, minimum load)
*-----------------------------------------------------------------------------------------------
Parameter fct_PQ_BP(power_plant)                 "PQ factor of back-pressure CHP = power / heat"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par fct_pq_bp exist.inc"
$INCLUDE "%PATH_IN_DATA%\inc_database\Par fct_pq_bp new.inc"
/;

Parameter fct_PQ_Extr(power_plant)               "PQ factor of extraction CHP = -power / heat"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par fct_pq_extr exist.inc"
$INCLUDE "%PATH_IN_DATA%\inc_database\Par fct_pq_extr new.inc"
/;

Parameter min_load_fct(power_plant, heat_regio)  "minimum load factor"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par min_load_fct exist.inc"
$INCLUDE "%PATH_IN_DATA%\inc_database\Par min_load_fct new.inc"
/;

Parameter eff_plant(power_plant, heat_regio)     "marginal efficiency of running plants"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par eff_plant exist.inc"
$INCLUDE "%PATH_IN_DATA%\inc_database\Par eff_plant new.inc"
/;

Parameter eff_plant_min(power_plant, heat_regio) "efficiency at minimum load"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par eff_plant_min exist.inc"
$INCLUDE "%PATH_IN_DATA%\inc_database\Par eff_plant_min new.inc"
/;

Parameter pump_eff(power_plant, heat_regio)      "efficiency of storages (pump, battery, ...)"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par pump_eff exist.inc"
$INCLUDE "%PATH_IN_DATA%\inc_database\Par pump_eff new.inc"
/;


*-----------------------------------------------------------------------------------------------
*  3.5  Annual demand data (e-mobility totals)
*-----------------------------------------------------------------------------------------------
Parameter b_demand_clusterEmob(byear, power_plant, heat_regio) "annual demand of each e-mobility cluster per heat region"
/
$INCLUDE "%PATH_IN_DATA%\inc_database\Par DemandClusterEmob.inc"
/;
Parameter demand_clusterEmob(power_plant, heat_regio);

*===============================================================================================
*  END OF INPUT FILE
*===============================================================================================
