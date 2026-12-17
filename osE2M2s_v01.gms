* osE2M2s: Version 1.0
* Date: 17.12.2026
$SETGLOBAL PATH_IN_DATA %system.fp%Input
$SETGLOBAL PATH_OUT %system.fp%Output

Option LP = cplex;
Option iterlim = 10000000;
Option reslim = 150000000;
*---------------------------- For V2G (MB) --------------------------------------------
* threads are set in the CPLEX option file below
*---------------------------- For V2G (MB) --------------------------------------------
Option LIMROW=0, LIMCOL=0, SOLPRINT=off, sysout = off;
$ONEMPTY

*---------------------------- For V2G (MB) --------------------------------------------
* CPLEX settings for the larger hourly LP
$onecho > cplex.o26
lpmethod 4
aggind 0
solutiontype 2
barepcomp 1.0e-06
datacheck 2
threads 12
predual -1
$offecho
*---------------------------- For V2G (MB) --------------------------------------------

*---------------- Switch for h2 demand --------------------------------------------------
* Yearly h2 demand vs demand per time segment
$SetGlobal h2_yearly YES

*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: only the typical weeks of every simyear are modelled, every hour is weighted with freq_time
* (number of weeks it represents, see section 1.2 of E2M2s_inputs.gms)
*---------------------------- For V2G (MB) --------------------------------------------

*@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@ SETS @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@

*---------------------------- For V2G (MB) --------------------------------------------
* all input sets and parameters are read from one file (replaces the include files of the base version)
*---------------------- Read all input sets and parameters (one file) --------------------------
$include "%PATH_IN_DATA%\inc_structure\E2M2s_inputs.gms";
*---------------------------- For V2G (MB) --------------------------------------------
display simyear;

*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: time sets of the hours replace the node sets of the typical days (index node removed in the whole model)
*---- calculated Sets relating to Time
Set month_succ(month, month1)  "month1 follows month (Dec -> Jan)";
month_succ(month, month++1) = yes;

* t_model, time_succ, month_model, freq_time and freq_month are set in the simyear loop
Set time_succ(time, time1)     "time1 follows time inside a typical week (cycle)";
Set month_model(month)         "months with model hours (typical weeks: all months)";
Scalar tw_first "first hour of a typical week (hour of the year)"
       tw_last  "last hour of a typical week (hour of the year)";
Scalar spill_pen "penalty per MWh of water spilled (v_spill_ror) or added (v_spill_ror2) in annual hydro storages [EUR/MWh]" /1000/;
Parameter spill_w(time) "weight of the spill of an hour in the hydro balance (sum of freq_month)";
Parameter inflow_month(power_plant, bregio, month) "water inflow of annual hydro storages per month [MWh]"
          inflow_scale(power_plant, bregio)        "typical weeks: factor of the monthly inflows to the real annual inflow";
*-----------------------------------------------------------------------------------------------
*---------------------------- For V2G (MB) --------------------------------------------

*@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@ PARAMETERS @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@

*---------------------------- For V2G (MB) --------------------------------------------
* include files of the base version removed (see E2M2s_inputs.gms above); unused scalars angle_limit and resfkt_heat removed
* ------------------------- Scalars for reserve-------------------------------------------------
*---------------------------- For V2G (MB) --------------------------------------------
scalar spin_fctPos "Proportion of the production of each zone which is considered for spinning (primary and secondary) pos reserve --> FCR+ and aFRR+" /0.0337/;
scalar spin_fctNeg "Proportion of the production of each zone which is considered for spinning (primary and secondary) neg reserve --> FCR- and aFRR-" /0.0311/;
scalar res_fct_MRLpos "Proportion of peak load which is considered for pos tertiary reserve --> mFRR+" /0.0214/;
scalar res_fct_MRLNeg "Proportion of peak load which is considered for neg tertiary reserve --> mFRR-" /0.0208/;
*-----------------------------------------------------------------------------------------------

* ------------------------- Scalar for storage--------------------------------------------------
scalar fullload_discharge "fullload_discharge represents the ratio of storage capacity and power (duration of discharge at full load)" /3/;

*----------------------------- Calculated parameters -------------------------------------------
Parameters
        fuel_price(primary_energy,zone)   "container fo fuel prices during the simulation process"
*---------------------------- For V2G (MB) --------------------------------------------
* new parameter cost_opr_dmin (see eq_var_cost_opr); unused fuel_price_m removed
        cost_opr(time, power_plant,bregio) "specific operating costs of existing plants when started up, will be calculated later"
        cost_opr_min(time, power_plant,bregio) "specific operating costs of existing plants at minimum load, will be calculated later"
        cost_opr_dmin(time, power_plant,bregio) "cost_opr_min - cost_opr, differences below 1e-6 EUR/MWh set to 0 (avoids tiny LP coefficients)"
*---------------------------- For V2G (MB) --------------------------------------------
        cost_CO2(time, power_plant,bregio)
        cost_CO2_min(time, power_plant,bregio)
        cost_startup(time, power_plant, bregio) "specific startup cost"
        co2emis(power_plant, heat_regio)    "co2 emission factor at normal performance"
        co2emis_min(power_plant, heat_regio)   "co2 emission factor at minimal performance"
        max_cap(primary_energy,zone) "maximum capacity"
        max_cap_wind(plant_type, zone) "maximale Kapazitaet depending on wind tech"
        max_cap_imports "upper or lower bound for h2 imports"
*---------------------------- For V2G (MB) --------------------------------------------
* unused parameters removed
        cap_ref(power_plant, heat_regio)     "container for adapted power plant capacities"
        cap_n_sunk(power_plant, heat_regio)   "container for new power plant capacity during the simulation process, for the purpose of caculating sunk costs"
*---------------------------- For V2G (MB) --------------------------------------------
        annuity(power_plant)        "annuity of the invested plants"
        h2_costs_import    "container for h2 import costs"
;

*Calculation of annuity factors for each technology using exponential discounting
annuity(power_plant) = ir(power_plant)/(1-(1+ir(power_plant))**(-lifetime(power_plant)));

*---------------------------- Parameters for output --------------------------------------------
Parameters
        out_cap(simyear, power_plant, bregio)
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed; unused out_cap_infeasible removed
        out_cap_new(simyear, power_plant, zone)
        out_cap_onl(simyear, time, power_plant, bregio)
        out_cap_startup(simyear, time, time1, power_plant, bregio)
*---------------------------- For V2G (MB) --------------------------------------------
        out_co2emissions(zone,simyear)  "total CO2 emission from all power plants"
        out_co2_price(simyear)  "co2 prices"
        out_co2_price2(simyear)  "co2 prices specific Country from co2_bound2"
        out_demand(simyear, time, zone, product)
        out_demand_y(simyear, zone, product)
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed; new outputs out_cap_price, out_freq_time, out_spill_y and out_spill_cost
* hourly outputs are values of the model hours (annual values: multiply with out_freq_time), prices cover all 8760 hours
        out_el_price(simyear, time, zone)  "electricity prices of every hour of the year (typical weeks: price of the representing hour) [EUR/MWh]"
        out_fill_level_h_exp(simyear, time, power_plant, bregio)
        out_heat_price(simyear, time, heat_regio)  "heat prices of every hour of the year (typical weeks: price of the representing hour) [EUR/MWh]"
        out_cap_price(simyear, country)  "capacity price = shadow value of eq_reserve_cap (secure capacity >= max electricity demand) [EUR/MW/a]"
        out_freq_time(simyear, time)  "weight of an hour (number of weeks it represents)"
$ifi '%h2_yearly%' == Yes       out_h2_price(simyear, zone)  "hydrogen prices"
$ifi NOT '%h2_yearly%' == Yes   out_h2_price(simyear, time, zone)  "hydrogen prices"
        out_production(simyear, time, power_plant, bregio, product)
        out_production_y(simyear, power_plant, bregio, product) "yearly production per power plant and product"
        out_tcost(simyear)   "total costs"
        out_transpo(simyear, time, zone, zzone) "transport of energy between zones"
        out_transpo_y(simyear, zone, zzone) "calculated yearly transport of energy between zones"
        out_transpo_h2(simyear, time, zone, zzone) "transport of h2 between zones"
        out_transpo_h2_y(simyear, zone, zzone) "calculated yearly transport of h2 between zones"
        out_v_pump(simyear, time, power_plant, zone) "pumping/charging power of each power_plant in zone"
        out_v_pump_y(simyear, power_plant, zone) "yearly pumping/charging power of each power_plant in zone"
        out_v_pump_reserve(simyear, time, power_plant, zone)
        out_v_cur(simyear, time, power_plant, bregio)     "output of variable v_curtailment"
        out_v_cur_y(simyear, power_plant, bregio)               "yearly output of variable v_curtailment"
        out_cur_cost(simyear)                                   "total curtailment costs"
        out_spill_y(simyear, power_plant, bregio)               "water spilled (+ added) in annual hydro storages [MWh/a]"
        out_spill_cost(simyear)                                 "penalty costs of spilled / added water (included in out_tcost) [EUR]"
*---------------------------- For V2G (MB) --------------------------------------------
        out_var_cost_opr(simyear,time,power_plant,heat_regio)
        out_var_cost_startup(simyear,time,power_plant,heat_regio)
        out_var_cost_trans(simyear,time,zone,zzone)
        out_var_cost_trans_h2(simyear,time,zone,zzone)
        out_var_cost_co2(simyear,time,power_plant,heat_regio)
        out_fix_cost_irr(simyear,power_plant,heat_regio)
        out_fix_cost_sunk(simyear,power_plant,heat_regio)
        out_fix_cost_rev(simyear,power_plant,heat_regio)
        out_total_cost_reg(simyear, power_plant,heat_regio)
        out_demand_max(simyear, bregio, product) "output parameter to safe max demands per demand group"
        cap_exist(simyear, power_plant, bregio)
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed
        val_spill(simyear, time,spill, power_plant, bregio)
*---------------------------- For V2G (MB) --------------------------------------------
        out_h2_import_costs(simyear)                    "output parameter for total h2 import costs"
        out_v_import_h2_y(simyear, zone)                "output parameter for yearly h2 imports"

*---------------------------- For V2G (MB) --------------------------------------------
* new output: shadow value of the transmission limits (eq_transpo_CF)
out_trans_shadow(simyear, zone, zzone) "Shadow value of the electricity transmission restriction “eq_transpo_CF” [€/MW]"
*---------------------------- For V2G (MB) --------------------------------------------

*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed
$ifi NOT '%h2_yearly%' == Yes   out_v_import_h2(simyear, time, zone)      "output parameter for h2 imports"
*---------------------------- For V2G (MB) --------------------------------------------
;

*@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@ VARIABLES @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
Free Variables
         total_cost      "to be minimized total cost over the current simulated period (simyear)"
*---------------------------- For V2G (MB) --------------------------------------------
* unused variables removed
         var_cost_opr
         var_cost_startup
         var_cost_trans
         var_cost_trans_h2
         var_fix_cost_irr
         var_fix_cost_rev
*---------------------------- For V2G (MB) --------------------------------------------
         v_cur_cost      "total costs of curtailment"
         v_h2_cost       "total costs of h2 import"
;
Positive Variables
         v_fix_cost_sunk
         v_cap_new(power_plant,heat_regio)       "to be invested new capacities for electricity regarding plant type and region"
         v_cap(power_plant, heat_regio)         "installed capacities of existing plants"
         v_cap_heat(power_plant, heat_regio)
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed; unused v_fill_level_heat and v_fuelusage removed
         v_production(time, power_plant, heat_regio, product)    "production of all power plants in one region and hour"
         v_production_energy(time, power_plant, heat_regio) "energy supply of a power plant in one region and hour including electricity and heat"
         v_cap_onl(time, power_plant, heat_regio)  "capacities kept online for electricity production"
         v_cap_startup(time, time1, power_plant, heat_regio) "capacities started up at the transition from one hour to the next"
         v_transpo(time, zone, zzone) "power transport from zone to zzone"
         v_transpo_h2(time, zone, zzone) "h2 transport from zone to zzone"
         v_pump(time, power_plant, heat_regio) "used pumping capacity for the electricity storage"
         v_pump_standing_neg(time, power_plant, bregio) "charging/pumping capacity reserved for (negative) standing reserve"
         v_pump_standing_pos(time, power_plant, bregio) "charging/pumping capacity reserved for (positive) standing reserve"
         v_fill_level_mon(water_scen, month, power_plant, heat_regio) "monthly fill level of the annual storages"
         v_fill_level_h(time, power_plant, heat_regio) "hourly fill level of IGELECSTORAGE storages (daily storages like pumpstorage or e-mobility)"
         v_spill_ror(time, power_plant,heat_regio) "penalty for spill for RES"
         v_spill_ror2(time, power_plant,heat_regio) "penalty for spill for RES"
         v_demand_max(bregio,product) "highest electricity demand in each region (fixed and flexible demand)"
         v_curtailment(time, power_plant, heat_regio)      "curtailment of fluctuating renewable energy sources"
$ifi '%h2_yearly%' == Yes        v_import_h2(zone)   "import of hydrogen"
$ifi NOT '%h2_yearly%' == Yes        v_import_h2(time, zone)   "import of hydrogen"
*---------------------------- For V2G (MB) --------------------------------------------
;

*@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@ EQUATIONS @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
equations
*-------------------------------- Objective function and cost terms -------------------------------------------
         eq_total_cost           "objective function - describes the total cost over the modelling period - to be minimized"
         eq_var_cost_opr         "variable operation costs"
         eq_var_cost_startup     "variable startup costs"
         eq_var_cost_trans       "variable power transmission costs"
         eq_var_cost_trans_h2    "variable h2 transmission costs"
*---------------------------- For V2G (MB) --------------------------------------------
* unused equation eq_var_cost_co2 removed
*---------------------------- For V2G (MB) --------------------------------------------
         eq_fix_cost_irr         "irreversible fixed costs incurred in the first year"
         eq_fix_cost_sunk        "irreversible fixed costs attributed to the remained lifetime except the first year"
         eq_fix_cost_rev         "reversible fixed costs dependent on the installed capacity"       
*-----------------------------------------------------------------------------------------------
*------------------------------------ Restrictions ---------------------------------------------
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed; equations that are not used in the model removed,
* the '=e= 0' equations are replaced by fixed variables (see before the solve)
         eq_supply(time, month, power_plant, heat_regio) "power supply based on monthly availability"
         eq_supply_heat(time, month, power_plant, heat_regio)
         eq_supply_backpressure(time, power_plant, heat_regio) "Power supply constraints for IGBACKPR CHPs"
         eq_demand_heatpump(time, power_plant, heat_regio) "Power demand constraint for heatpumps (IGHEATPUMP)"
         eq_demand_pth2(time, power_plant, heat_regio) "Power-demand constraint for hydrogen"
         eq_demand_ptm(time, power_plant, heat_regio) "Power-demand constraint for methane"
         eq_supply_extraction_2(time, power_plant, heat_regio)   "Powr supplyconstraints for IGEXTRACTION CHPs"
         eq_supply_energy_total(time, power_plant, heat_regio) "total energy supplied by a CHP, converted to the equivalent electricity supply"
         eq_supply_wind_onshore(time, month, power_plant, heat_regio) "onshore wind power supply based on the natural wind availability and capacity availability"
         eq_supply_wind_offshore(time, month, power_plant, heat_regio) "offshore wind power supply based on the natural wind availability and capacity availability"
         eq_supply_PV(time, month, power_plant, heat_regio) "SUN power supply based on the natural radiation availability and capacity availability"
         eq_cap(power_plant, heat_regio) "capacity restriction"
         eq_cap_max(primary_energy, zone) "maximum exogenous capacity per fuel and zone"
         eq_cap_max_wind(plant_type, zone)
         eq_demand_el(time, zone) "demand balance for power"
         eq_demand_heat(time, heat_regio) "demand balance for heat"
$ifi '%h2_yearly%' == Yes         eq_demand_h2(zone) "demand balance for hydrogen"
$ifi NOT '%h2_yearly%' == Yes     eq_demand_h2(time, zone) "demand balance for hydrogen"
         eq_transpo_CF(time, zone, zzone) "restriction for transmission capacities"
         eq_transpo_CF_h2(time, zone, zzone) "restriction for h2 transmission capacities"
         eq_MaxChargePower(time, month, power_plant, heat_regio) "capacity restriction for pumping energy"
         eq_MaxChargePower_Sim(time,month) "max simultaneous capacity restriction for charging of EV"
         eq_MaxChargePower_ptg(time,month,power_plant, heat_regio) "capacity restriction for pumping of electrolysers"
         eq_pump_standing_pos(time,power_plant, heat_regio) "pumped power could either be used for standing or spinning pos reserve --> this equations ensures separation"
         eq_supply_river(time, power_plant, heat_regio) "capacity restriction for HYDR_ROR plants"
         eq_resvr_annual(water_scen, month, month1, power_plant, heat_regio) "formation of reservoir level for annual storages"
         eq_resvr_daily(time, time1, power_plant, heat_regio) "formation of reservoir level for IGELECSTORAGE (daily storages like pumpstorage or emob)"
         eq_resvrmax_annual(water_scen, month, power_plant, heat_regio) "maximum reservoir level of annual storages"
         eq_resvrmin_annual(water_scen, month, power_plant, heat_regio) "minimum reservoir level of annual storages"
         eq_MaxVolume(time, power_plant, heat_regio) "upper bound for loading (pumping) energy into storage through (available) storage volume (IGELECSTORAGE)"
         eq_prod_plant_ub(time, power_plant, heat_regio) "upper bound for the production of power plants except chp IGEXTRACTION plants"
         eq_prod_plant_ub2(time, power_plant, heat_regio) "upper bound for the production of chp IGEXTRACTION plants"
         eq_prod_plant_ub3(time, power_plant, heat_regio) "upper bound for the production of heatboilers"
         eq_prod_plant_ub5(time, power_plant, heat_regio) "bound for electricity production of PTG"
         eq_BanVehicle2Grid(time, power_plant, heat_regio) "if used than v_production (discharging to grid) from E-mob is denied"
         eq_MaxDischargePower(time, month, power_plant, heat_regio) "*bound for electricity production from daily storages (IGELECSTORAGE, especially E-mobility)"
         eq_prod_plant_lb(time, power_plant, heat_regio) "lower bound for the production of power plants except chp IGEXTRACTION plants"
         eq_prod_plant_ub_VRE(time, power_plant, heat_regio) "constraint for wind and pv power production"
         eq_cap_startup(time, time1, power_plant, heat_regio) "calculation of startup capacity"
         eq_reserve_cap_spinningPos(time, month, zone)  "incremental spinning reserve capacity (primary and secondary)"
         eq_reserve_cap_spinningNeg(time, month, zone)  "decremental spinning reserve capacity (primary and secondary)"
         eq_reserve_cap(country)
         eq_reserve_cap_standingPos(time, month, country) "incremental standing reserve capacity (tertiary)"
         eq_reserve_cap_standingNeg(time, month, country) "incremental standing reserve capacity (tertiary)"
         eq_prod_nucl(time, country)
         eq_co2_bound "for overall model region (e.g. Europe)"
         eq_co2_bound2 "for country specific co2 bound (e.g. Germany)"
         eq_cap_nucl(time, time1, month, power_plant, heat_regio) "Zwingt Nuclear und Lignite innerhalb eines Monats zu konster Production"
         eq_cap_coal(time, time1, power_plant, heat_regio)
         eq_max_demand_el(zone,time) "equation determining the max electricity demand of each zone"            
         eq_MaxVolumeBATT(time, power_plant, heat_regio) "upper bound for loading (pumping) energy into storage through (available) storage volume (BATT_STO)"
         eq_cur_cost     "total cost of curtailment"
         eq_cost_import_h2       "total cost of h2 import"
*---------------------------- For V2G (MB) --------------------------------------------
         eq_max_import
*-----------------------------------------------------------------------------------------------
;

*------------------------------------- Objective function --------------------------------------
eq_total_cost ..
         total_cost =e= var_cost_opr + var_cost_startup + var_fix_cost_irr + v_fix_cost_sunk + var_fix_cost_rev  + var_cost_trans + var_cost_trans_h2 + v_cur_cost + v_h2_cost
;

eq_var_cost_opr..
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: sum over the model hours weighted with freq_time (replaces prob_node * hour_resolution * freq_time)
         var_cost_opr =e= sum((time)$t_model(time), freq_time(time) * (
*---------------------------- For V2G (MB) --------------------------------------------
                                 (
* Differentiation between operating costs of power plants without CHP extraction-condensing

                                        sum(exist_plant(power_plant, heat_regio)$((not power_plant_type(power_plant,'IGEXTRACTION'))
                                         and (not power_plant_type(power_plant,'IGHEATBOILER')) and (min_load_fct(power_plant,heat_regio)<1)
                                         and (not power_plant_type(power_plant,'IGHEATPUMP'))),
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed; same costs written with cost_opr_dmin = cost_opr_min - cost_opr (avoids tiny LP coefficients)
                                                 cost_opr(time, exist_plant) * v_production(time, exist_plant,'electricity')
                                                 + cost_opr_dmin(time, exist_plant)*(v_cap_onl(time, exist_plant)-v_production(time, exist_plant,'electricity'))*min_load_fct(power_plant,heat_regio)/(1-min_load_fct(power_plant,heat_regio))
*---------------------------- For V2G (MB) --------------------------------------------

                                         )
                                         +
                                         sum(exist_plant(power_plant, heat_regio)$((not power_plant_type(power_plant,'IGEXTRACTION'))
                                          and (not power_plant_type(power_plant,'IGHEATBOILER')) and (min_load_fct(power_plant,heat_regio)=1)
                                         and (not power_plant_type(power_plant,'IGHEATPUMP'))),
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed
                                                 cost_opr(time, exist_plant) * v_production(time, exist_plant,'electricity')
*---------------------------- For V2G (MB) --------------------------------------------
                                         )
                                         +

* and with CHP extraction-condensing plants
                                        sum(exist_plant(power_plant, heat_regio)$(power_plant_type(power_plant,'IGEXTRACTION') and (min_load_fct(power_plant,heat_regio)<1)),
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed; same costs written with cost_opr_dmin
* spill penalty per MWh of water (spill_pen, weighted with spill_w) instead of 100000 per unit of the spill variable
                                                 cost_opr(time, exist_plant) * v_production_energy(time, exist_plant)
                                                 + cost_opr_dmin(time, exist_plant)*(v_cap_onl(time, exist_plant)-v_production_energy(time, exist_plant))*min_load_fct(power_plant,heat_regio)/(1-min_load_fct(power_plant,heat_regio))

                                         )
                                         +
                                         sum(exist_plant(power_plant, heat_regio)$(power_plant_type(power_plant,'IGEXTRACTION') and (min_load_fct(power_plant,heat_regio)=1)),
                                                 cost_opr(time, exist_plant) * v_production_energy(time, exist_plant)
                                         )
* and heat boilers
                                         +
                                         sum(exist_plant(power_plant, heat_regio)$(power_plant_type(power_plant,'IGHEATBOILER') and not power_plant_type(power_plant,'IGHEATPUMP')),
                                                 cost_opr(time, exist_plant) * v_production(time, exist_plant,'heat')
                                         )
                                         )
                                 )
* end of sum part one
                                 +
*penalty terms for spill for RES ----
                                 spill_w(time) * spill_pen * (
                                 sum(exist_plant,v_spill_ror(time, exist_plant))
                                 +
                                 sum(exist_plant(power_plant, heat_regio),v_spill_ror2(time, exist_plant)))
*---------------------------- For V2G (MB) --------------------------------------------
                         )
;
*end of var_cost_opr

eq_var_cost_startup..
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: startups between succeeding hours (time_succ), weighted with freq_time
         var_cost_startup =e= sum((time,time1,exist_plant(power_plant, heat_regio))$(time_succ(time, time1)$ (not power_plant_type(power_plant, 'WIND'))$(cost_startup(time, exist_plant)>0)),
                                  freq_time(time) * v_cap_startup(time, time1, exist_plant)*cost_startup(time, exist_plant)
*---------------------------- For V2G (MB) --------------------------------------------
                              )
;

eq_var_cost_trans..
         var_cost_trans =e=
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed, weighted with freq_time
                            sum((time,exist_line_CF(zone, zzone))$t_model(time),
                                 freq_time(time) * v_transpo(time, zone, zzone)*cost_trans(zone,zzone)
*---------------------------- For V2G (MB) --------------------------------------------
                            )
;

eq_var_cost_trans_h2..
         var_cost_trans_h2 =e=
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed, weighted with freq_time
                            sum((time,exist_line_CF_h2(zone, zzone))$t_model(time),
                                 freq_time(time) * v_transpo_h2(time, zone, zzone)*cost_trans_h2(zone,zzone)
                            )
;
*---------------------------- For V2G (MB) --------------------------------------------

*Note: inv_plant_regio has been described in the loop via b_inv_plant_regio and is (or can be) different depending on simyear.
*In contrast, inv_plant_regio2 is constant (for each power plant and heat region) independently of simyear.
eq_fix_cost_irr..
         var_fix_cost_irr =e= sum((inv_plant_regio(inv_plant,heat_regio)), annuity(inv_plant)*cost_inv(inv_plant)*1000*v_cap_new(inv_plant_regio))
;

eq_fix_cost_sunk..
         v_fix_cost_sunk =e= sum((inv_plant_regio2(inv_plant,heat_regio)), annuity(inv_plant)*cost_inv(inv_plant)*1000*cap_n_sunk(inv_plant_regio2))
                         + sum((exist_plant(power_plant,heat_regio)), annuity(power_plant)*cost_inv(power_plant)*1000*cap_ref(exist_plant))
;

eq_fix_cost_rev..
         var_fix_cost_rev =e= sum(exist_plant(power_plant,heat_regio), cost_fix(power_plant)*1000*v_cap(exist_plant))
;

*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed, weighted with freq_time
eq_cur_cost..   v_cur_cost =e= sum((time)$t_model(time), freq_time(time) *
                                    (
                                    sum(exist_plant(power_plant,heat_regio),
                                        v_curtailment(time, exist_plant) * 50)));

$ifi '%h2_yearly%' == Yes       eq_cost_import_h2..  v_h2_cost =e= sum(zone,
$ifi '%h2_yearly%' == Yes                               v_import_h2(zone) * h2_costs_import);

$ifi NOT '%h2_yearly%' == Yes   eq_cost_import_h2..     v_h2_cost =e= sum((time)$t_model(time), freq_time(time) *
$ifi NOT '%h2_yearly%' == Yes                                    (
$ifi NOT '%h2_yearly%' == Yes                                       sum(zone, v_import_h2(time, zone) * h2_costs_import)));
*---------------------------- For V2G (MB) --------------------------------------------

*-----------------------------------------------------------------------------------------------

*--------------------------------   Restrictions -----------------------------------------------
*Power supply must be subject to the plant capacities as well as its availability, wind power production will be described seperately
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed
eq_supply(time, month, exist_plant(power_plant, heat_regio))$
*excluded Combi-Tech
                 (t_model(time) and month_time(month,time) and not power_plant_type(power_plant, 'WIND') and not power_plant_type(power_plant, 'SUN'))..
         v_cap_onl(time, exist_plant) =l= v_cap(exist_plant) * availability(power_plant, month)
;

*Wind power supply is furthermore restricted by the natural wind availability and the wind power is always preferred according to the feed-in principle
eq_supply_wind_onshore(time, month, exist_plant(power_plant, heat_regio))$
                 (t_model(time) and month_time(month, time) and (power_plant_type(power_plant, 'WIND_ON')) and not power_plant_type(power_plant, 'crc_wind_ons'))..
         v_cap_onl(time, exist_plant) =e= wind_onshore(heat_regio,time) * v_cap(exist_plant) * availability(power_plant, month) - v_curtailment(time, exist_plant)
;
eq_supply_wind_offshore(time, month, exist_plant(power_plant, heat_regio))$
                 (t_model(time) and month_time(month, time) and (power_plant_type(power_plant, 'WIND_OFF')) and not power_plant_type(power_plant, 'crc_wind_offs'))..
         v_cap_onl(time, exist_plant) =e= wind_offshore(heat_regio,time) * v_cap(exist_plant) * availability(power_plant, month) - v_curtailment(time, exist_plant)
;
eq_supply_PV(time, month, exist_plant(power_plant, heat_regio))$
                 (t_model(time) and month_time(month, time) and (power_plant_type(power_plant, 'SUN')) and not power_plant_type(power_plant, 'crc_solar'))..
         v_cap_onl(time, exist_plant) =e= PV(heat_regio,time) * v_cap(exist_plant) * availability(power_plant, month) - v_curtailment(time, exist_plant)
;

eq_supply_heat(time, month, exist_plant(power_plant, heat_regio))$(t_model(time) and month_time(month,time) and power_plant_type(power_plant, 'heat'))..
         v_production(time, exist_plant, 'heat') =l= v_cap_heat(exist_plant) * availability(power_plant, month)
;
eq_supply_backpressure(time, exist_plant(power_plant, heat_regio))$(t_model(time) and power_plant_type(power_plant, 'IGBACKPR'))..
         v_production(time, exist_plant, 'electricity') =e= v_production(time, exist_plant, 'heat') * fct_PQ_BP(power_plant)
;

*since demand is modelled in MWh_el it is sufficient to use -1. However, v_production is positve variable --> make it equal and use - 1 on other points
eq_demand_heatpump(time, exist_plant(power_plant, heat_regio))$(t_model(time) and power_plant_type(power_plant, 'IGHEATPUMP'))..
         v_production(time, exist_plant, 'electricity') =e= v_production(time, exist_plant, 'heat') / eff_plant(power_plant,heat_regio)
;

*pth2-production restriction
eq_demand_pth2(time, exist_plant(power_plant, heat_regio))$(t_model(time) and (power_plant_type(power_plant, 'PTH2')))..
         v_production(time, exist_plant, 'h2') =e= v_pump(time, exist_plant) * pump_eff(exist_plant)
;

*ptm-production restriction 
eq_demand_ptm(time, exist_plant(power_plant, heat_regio))$(t_model(time) and power_plant_type(power_plant, 'PTM'))..
         v_production(time, exist_plant, 'methane') =e= v_pump(time, exist_plant) * pump_eff(exist_plant)
;
*End new implementation

eq_supply_extraction_2(time, exist_plant(power_plant, heat_regio))$(t_model(time) and power_plant_type(power_plant, 'IGEXTRACTION'))..
         v_production(time, exist_plant, 'electricity') =g= v_production(time, exist_plant, 'heat') * fct_PQ_BP(power_plant)
;

*Total energy supply of a power plant includin electricity and heat
eq_supply_energy_total(time, exist_plant(power_plant, heat_regio))$(t_model(time) and power_plant_type(power_plant, 'IGEXTRACTION'))..
         v_production_energy(time, exist_plant) =e= v_production(time, exist_plant, 'electricity') +  v_production(time, exist_plant, 'heat') * fct_PQ_Extr(power_plant)
*---------------------------- For V2G (MB) --------------------------------------------
;

*Power plant capacity less or equal the installed capacity in the reference year plus invested capacity during the simulated periods
eq_cap(exist_plant(power_plant, heat_regio))..
         v_cap(exist_plant) =e= cap_ref(exist_plant) + v_cap_new(exist_plant)$inv_plant_regio(power_plant,heat_regio) + cap_n_sunk(exist_plant)$inv_plant_regio2(power_plant,heat_regio);
;

*equation for exogenous maximum capacity restriction per primary energy and zone
*---------------------------- For V2G (MB) --------------------------------------------
* only rows with a real limit: bMax_Cap uses 1e13 as placeholder for 'no limit', these rows spoil the scaling of the LP
eq_cap_max(primary_energy, zone)$(max_cap(primary_energy, zone) < 1e12)..
*---------------------------- For V2G (MB) --------------------------------------------
         sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio,zone) AND fuel(power_plant, primary_energy)), v_cap(exist_plant)) =l= max_cap(primary_energy, zone);
;

*equation for exogenous maximum capacity restriction per wind technology
eq_cap_max_wind(plant_type_wind(plant_type), zone)..
         sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio,zone) AND (power_plant_type(power_plant, plant_type_wind))),
            v_cap(exist_plant)) =l= max_cap_wind(plant_type_wind, zone)
;

*Power and heat production must meet the demand at any time under consideration of the pumping energy and power exchange among the considered regions
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed, annual sums weighted with freq_time; unused eq_import_constraint removed
eq_demand_el(time, zone)$(t_model(time))..
         demand(time, zone,'electricity')
                 + demand_emob_fix(time, zone, 'electricity')
        +sum(exist_line_CF(zone, zzone), v_transpo(time, exist_line_CF))
        +sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio,zone) and power_plant_type(power_plant, 'IGELECSTORAGE')) ,
                 v_pump(time, exist_plant))
        +sum((heat_regio,exist_plant(power_plant, heat_regio)) $(heatregio_in_zone(heat_regio,zone) and power_plant_type(power_plant,'IGHEATPUMP')),
                 v_production(time, exist_plant, 'electricity'))
        +sum((heat_regio,exist_plant(power_plant, heat_regio)) $(heatregio_in_zone(heat_regio,zone) and power_plant_type(power_plant,'IGPTG')),
                 v_pump(time, exist_plant))
       =e=
         sum((heat_regio,exist_plant(power_plant, heat_regio))$(heatregio_in_zone(heat_regio,zone)
                                                         and (not power_plant_type(power_plant,'IGHEATBOILER')) and (not power_plant_type(power_plant,'IGHEATPUMP'))
                                                         and (not power_plant_type(power_plant,'IGPTG'))),
                 v_production(time, exist_plant, 'electricity'))

        + sum(exist_line_CF(zzone, zone), v_transpo(time, exist_line_CF))
;

*Note: heat pumps have their own heat_regio (in the data), so that the demand is separate and can only be covered by hp.
eq_demand_heat(time, heat_regio)$t_model(time)..
     demand(time, heat_regio, 'heat')
     =e= sum(exist_plant(power_plant, heat_regio)$
                 (power_plant_type(power_plant, 'chp') or power_plant_type(power_plant, 'IGHEATBOILER')or power_plant_type(power_plant, 'IGHEATPUMP')),
                 v_production(time, exist_plant, 'heat'))
;

*H2 demand on a yearly basis
$ifi '%h2_yearly%' == Yes       eq_demand_h2(zone)..
$ifi '%h2_yearly%' == Yes            sum(t_model, freq_time(t_model) * demand(t_model, zone, 'h2'))
$ifi '%h2_yearly%' == Yes            +
$ifi '%h2_yearly%' == Yes            sum((time)$t_model(time), freq_time(time) *
$ifi '%h2_yearly%' == Yes               sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio, zone) AND fuel(power_plant, 'HYDROGEN')),
$ifi '%h2_yearly%' == Yes                   v_production(time, exist_plant, 'electricity') / eff_plant(power_plant, heat_regio)))
$ifi '%h2_yearly%' == Yes               +
$ifi '%h2_yearly%' == Yes            sum((time)$t_model(time), freq_time(time) *
$ifi '%h2_yearly%' == Yes               sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio, zone) AND power_plant_type(power_plant, 'IGHEATBOILER') AND fuel(power_plant, 'HYDROGEN')),
$ifi '%h2_yearly%' == Yes                   v_production(time, exist_plant, 'heat') / eff_plant(power_plant, heat_regio)))
*H2 demand of H2 storages
*$ifi '%h2_yearly%' == Yes          + sum((node,time)$node_time(node, time), prob_node(node) * hour_resolution(time) * freq_time(time) *
*$ifi '%h2_yearly%' == Yes            sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio, zone) AND power_plant_type(power_plant,'H2_STO')), v_pump_h2(node, time, exist_plant)))
$ifi '%h2_yearly%' == Yes            + sum((time)$t_model(time), freq_time(time) * sum(exist_line_CF_h2(zone, zzone), v_transpo_h2(time, exist_line_CF_h2)))
$ifi '%h2_yearly%' == Yes            =e=
*added combi-tech     
$ifi '%h2_yearly%' == Yes            sum((time)$t_model(time), freq_time(time) *
$ifi '%h2_yearly%' == Yes               sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio, zone) AND (power_plant_type(power_plant, 'PTH2'))),  
$ifi '%h2_yearly%' == Yes                   v_production(time, exist_plant, 'h2')))
*H2 demand of H2 storages
*$ifi '%h2_yearly%' == Yes         + sum((node,time)$node_time(node, time), prob_node(node) * hour_resolution(time) * freq_time(time) *
*$ifi '%h2_yearly%' == Yes            sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio, zone) AND power_plant_type(power_plant,'H2_STO')), v_production(node, time, exist_plant, 'h2')))
$ifi '%h2_yearly%' == Yes              + sum((time)$t_model(time), freq_time(time) * sum(exist_line_CF_h2(zzone, zone), v_transpo_h2(time, exist_line_CF_h2)))
$ifi '%h2_yearly%' == Yes                        + v_import_h2(zone)$h2_import_zones(zone)
$ifi '%h2_yearly%' == Yes       ;
*---------------------------- For V2G (MB) --------------------------------------------


$ifi '%h2_yearly%' == Yes eq_max_import..
*---------------------------- For V2G (MB) --------------------------------------------
*If h2_yearly = Yes, sum yearly H2 imports across designated import zones and enforce a lower bound of max_cap_imports (note: =G= sets a minimum; use =L= for an upper cap)
*We added this especially for the double gas price sensitivity to prevent the model from offsetting higher gas costs via unconstrained H2 imports, keeping the shock comparable across runs
$ifi '%h2_yearly%' == Yes   sum(zone$h2_import_zones(zone), v_import_h2(zone)) =G= max_cap_imports;
*---------------------------- For V2G (MB) --------------------------------------------

*H2 demand on a time segment basis
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed; unused eq_import_constraint removed
$ifi NOT '%h2_yearly%' == Yes       eq_demand_h2(time, zone)$(t_model(time))..
$ifi NOT '%h2_yearly%' == Yes        demand(time, zone, 'h2') + sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio, zone) AND fuel(power_plant, 'HYDROGEN')),
$ifi NOT '%h2_yearly%' == Yes               v_production(time, exist_plant, 'electricity') / eff_plant(power_plant, heat_regio))
$ifi NOT '%h2_yearly%' == Yes        + sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio, zone) AND power_plant_type(power_plant, 'IGHEATBOILER') AND fuel(power_plant, 'HYDROGEN')),
$ifi NOT '%h2_yearly%' == Yes               v_production(time, exist_plant, 'heat') / eff_plant(power_plant, heat_regio))
*H2 demand of H2 storages
*$ifi NOT '%h2_yearly%' == Yes       + sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio, zone) AND power_plant_type(power_plant,'H2_STO')), v_pump_h2(node, time, exist_plant))
$ifi NOT '%h2_yearly%' == Yes         + sum(exist_line_CF_h2(zone, zzone), v_transpo_h2(time, exist_line_CF_h2))
$ifi NOT '%h2_yearly%' == Yes        =e=
*added combi-tech     
$ifi NOT '%h2_yearly%' == Yes           sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio, zone) AND (power_plant_type(power_plant, 'PTH2'))),
$ifi NOT '%h2_yearly%' == Yes                   v_production(time, exist_plant, 'h2'))
*H2 demand of H2 storages
*$ifi NOT '%h2_yearly%' == Yes     + sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio, zone) AND power_plant_type(power_plant,'H2_STO')), v_production(node, time, exist_plant, 'h2'))
$ifi NOT '%h2_yearly%' == Yes          + sum(exist_line_CF_h2(zzone, zone), v_transpo_h2(time, exist_line_CF_h2)) + v_import_h2(time, zone)$h2_import_zones(zone)
$ifi NOT '%h2_yearly%' == Yes   ;


$ifi NOT '%h2_yearly%' == Yes eq_max_import..
$ifi NOT '%h2_yearly%' == Yes   sum((time,zone)$(t_model(time) AND h2_import_zones(zone)), freq_time(time) * v_import_h2(time, zone)) =L= max_cap_imports;

*power transmission may not exceed the capacity of existing transmission lines
eq_transpo_CF(time, zone,zzone) $(exist_line_CF(zone, zzone) $t_model(time))..
         v_transpo(time, zone, zzone) =l= sum(month$month_time(month,time),trans_cap_m(zone, zzone, month))
;

*h2 transmission may not exceed the capacity of existing transmission lines
eq_transpo_CF_h2(time, zone,zzone) $(exist_line_CF_h2(zone, zzone) $t_model(time))..
         v_transpo_h2(time, zone, zzone) =l= sum(month$month_time(month,time), trans_cap_m_h2(zone, zzone, month))
;

*production of HYDR_ROR plants may not exceed the maximmal possible water inflow
eq_supply_river(time, exist_plant(power_plant, heat_regio))$(t_model(time) and power_plant_type(power_plant, 'HYDR_ROR'))..
         v_production(time, exist_plant, 'electricity') =l= inflow_run_river(time, exist_plant)
*---------------------------- For V2G (MB) --------------------------------------------
;

*fill level of annual storages at the end of a month results from the fill level at the end of the
*month before plus water inflow in the hydro storages in the calculated month and minus the production by the hydro storages (+ and - some slackvars)
* --> be aware that this is the only HYDR_RES limitation regarding v_production
eq_resvr_annual(water_scen, month, month1, exist_plant(power_plant, heat_regio))$(month_succ(month1, month) and power_plant_type(power_plant, 'HYDR_RES'))..
        v_fill_level_mon(water_scen, month, exist_plant)
                 =e= v_fill_level_mon(water_scen, month1, exist_plant)
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: monthly hydro balance with the hour weights freq_month and the monthly inflow inflow_month (see simyear loop);
* fill level limits only for months with model hours
                   +     sum((time)$(t_model(time) and freq_month(time, month)), freq_month(time, month) *
                                 (- v_production(time, exist_plant, 'electricity')
                                 - v_spill_ror(time, exist_plant) + v_spill_ror2(time, exist_plant))
                            )
                   + inflow_month(exist_plant, month)
;

*fill level of annaul storages may not exceed their maximum of possible reservoir level dependent on months
eq_resvrmax_annual(water_scen, month, exist_plant(power_plant, heat_regio))$(power_plant_type(power_plant, 'HYDR_RES') and month_model(month))..
         v_fill_level_mon(water_scen, month, exist_plant) =l= fl_ratio_max(heat_regio,month) * fill_level_max(exist_plant)
;

*minimum reservoir level of annual storages depending on months
eq_resvrmin_annual(water_scen, month, exist_plant(power_plant, heat_regio))$(power_plant_type(power_plant, 'HYDR_RES') and month_model(month))..
         v_fill_level_mon(water_scen, month, exist_plant) =g= fl_ratio_min(heat_regio,month)*fill_level_max(exist_plant)
*---------------------------- For V2G (MB) --------------------------------------------
;

*relation between the storage fill level (for HYDR_RS water reservoir level) in every two succeeding hours
*for e-mobility leaving and arriving cars of pool are assumed to leave and arrive with average storage level
*of last timestep and the demand of drives occure when arriving --> proxy --> demand could be more or less through
* leave and arrive term
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: storage balance between succeeding hours (time_succ, cycle within every typical week), index node removed;
* inactive H2 storage equations removed
eq_resvr_daily(time,time1, exist_plant(power_plant, heat_regio))$(time_succ(time1, time)
                 and power_plant_type(power_plant, 'IGELECSTORAGE'))..
         v_fill_level_h(time, exist_plant)
                 =e= v_fill_level_h(time1, exist_plant)
                     + (v_pump(time, exist_plant)*pump_eff(power_plant,heat_regio)
                     - v_production(time, exist_plant,'electricity')
                     + (iArrive(time, power_plant) - iLeave(time, power_plant)) * fill_level_max(exist_plant)
                     - idemand(time,power_plant) * demand_clusterEmob(exist_plant)
                 )
;


*maximum reservoir level of IGELECSTORAGE (daily) storages for each hour and node may not exceed the maximum of possible fill level
eq_MaxVolume(time, exist_plant(power_plant, heat_regio))$(t_model(time) and power_plant_type(power_plant, 'IGELECSTORAGE') and not power_plant_type(power_plant, 'BATT_STO'))..
          v_fill_level_h(time, exist_plant) =l= fill_level_max(exist_plant) * iLoadPoss(time, power_plant);
          
*fullload_discharge represents the ratio of storage capacity and power (duration of discharge at full load)
eq_MaxVolumeBATT(time, exist_plant(power_plant, heat_regio))$(t_model(time) and power_plant_type(power_plant, 'BATT_STO'))..
         v_fill_level_h(time, exist_plant) =l= v_cap(exist_plant) * fullload_discharge * iLoadPoss(time, power_plant);


*used pumping capacity and reserved pumping capacity (for standing reserve) may not exceed the maximal possible pumping capacity of storages in timestep (for HYDR_PS iLoadPoss == 1)
*use v_cap instead of v_cap_online here since v_cap_online is used in order to have a value between installed, avail capacity and v_production separating standing in spinning on the production side but not on the pumping side
eq_MaxChargePower(time,month, exist_plant(power_plant, heat_regio))$(t_model(time) and month_time(month, time) and power_plant_type(power_plant, 'IGELECSTORAGE'))..
         v_pump(time, exist_plant) + v_pump_standing_neg(time,exist_plant) =l= 
*                                                                                               pump_cap_fct(exist_plant,time)
                                                                                                v_cap(exist_plant) * availability(power_plant, month) * iLoadPoss(time, power_plant)
*---------------------------- For V2G (MB) --------------------------------------------

*---------------------------- For V2G (MB) --------------------------------------------
*Ensures that the maximum charging power of EV-type storages is limited not only by the share of vehicles present in the node (iLoadPoss) but also by the empirical plug-in probability, so only the plugged-in fraction can actually charge
        * iLoadPluginProb(time, power_plant);
*---------------------------- For V2G (MB) --------------------------------------------

*restriction for simultaneous EV-charging (smart charging); currently hardcoded with 0.1
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed
eq_MaxChargePower_Sim(time,month)$(t_model(time) and month_time(month, time))..

        sum(exist_plant(power_plant, heat_regio)$(power_plant_type(power_plant, 'IGELECSTORAGE')
    and not power_plant_type(power_plant, 'BATT_STO') and not power_plant_type(power_plant, 'HYDR_PS')),
    v_pump(time, exist_plant) + v_pump_standing_neg(time,exist_plant))
*---------------------------- For V2G (MB) --------------------------------------------

    =l= sum(exist_plant(power_plant, heat_regio)$(power_plant_type(power_plant, 'IGELECSTORAGE')
    and not power_plant_type(power_plant, 'BATT_STO') and not power_plant_type(power_plant, 'HYDR_PS')),
*---------------------------- For V2G (MB) --------------------------------------------
*The simultaneous charging constraint is no longer a fixed 10% of installed EV charging capacity but is proportional to the empirically derived plug-in probability, so the aggregate charging cap follows the observed availability patterns over the day
   v_cap(exist_plant) * iLoadPluginProb(time, power_plant));
* 0.1
*---------------------------- For V2G (MB) --------------------------------------------

*MaxChargePower for IGPTG
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed; eq_pump_onlyPump equations replaced by fixed variables (see before the solve); inactive H2 storage equations removed
eq_MaxChargePower_ptg(time, month, exist_plant(power_plant, heat_regio))$(t_model(time) and month_time(month, time) and power_plant_type(power_plant, 'IGPTG'))..
         v_pump(time, exist_plant) + v_pump_standing_neg(time,exist_plant) =l= v_cap(exist_plant) * availability(power_plant, month);


* v_pump could either be used for standing pos reserve or for spinning pos reserve. v_pump_standing_pos seperates both proportions
eq_pump_standing_pos(time,exist_plant(power_plant, heat_regio))$(t_model(time) and power_plant_type(power_plant, 'IGELECSTORAGE'))..
         v_pump_standing_pos(time,exist_plant) =l= v_pump(time, exist_plant);


eq_MaxDischargePower(time,month, exist_plant(power_plant, heat_regio))$
                 (t_model(time) and month_time(month,time) and power_plant_type(power_plant, 'IGELECSTORAGE'))..
         v_cap_onl(time, exist_plant) =l= v_cap(exist_plant) * availability(power_plant, month) * iLoadPoss(time,power_plant)
*---------------------------- For V2G (MB) --------------------------------------------

*---------------------------- For V2G (MB) --------------------------------------------
*Ensures that only the plugged-in share of the EV fleet can discharge into the grid; discharge capacity is scaled by both location (iLoadPoss) and plug-in probability, reflecting that vehicles not connected to a charger cannot provide V2G power         
        * iLoadPluginProb(time, power_plant);
*---------------------------- For V2G (MB) --------------------------------------------

*upper bound for power production
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed; eq_prod_plant_ub4 replaced by fixed variables (see before the solve)
eq_prod_plant_ub(time, exist_plant(power_plant, heat_regio))$(t_model(time)
         and (not power_plant_type(power_plant, 'IGEXTRACTION')) and (not power_plant_type(power_plant, 'IGHEATBOILER')) and (not power_plant_type(power_plant, 'IGHEATPUMP'))
         and (not power_plant_type(power_plant, 'WIND')) and (not power_plant_type(power_plant, 'SUN')))..
         v_production(time, exist_plant,'electricity') =l= v_cap_onl(time, exist_plant);

*upper bound for power and heat production for chp IGEXTRACTION plants
eq_prod_plant_ub2(time, exist_plant(power_plant, heat_regio))$(t_model(time) and (power_plant_type(power_plant, 'IGEXTRACTION')))..
         v_production_energy(time, exist_plant) =l= v_cap_onl(time, exist_plant);

*upper bound for heat production from heat boilers
eq_prod_plant_ub3(time, exist_plant(power_plant, heat_regio))$(t_model(time) and
                                                                 (power_plant_type(power_plant, 'IGHEATBOILER') or power_plant_type(power_plant, 'IGHEATPUMP')))..
         v_production(time, exist_plant,'heat') =l= v_cap_onl(time, exist_plant);


*bound for electricity production from PTG
eq_prod_plant_ub5(time, exist_plant(power_plant, heat_regio))$(t_model(time) and ((power_plant_type(power_plant, 'PTH2') OR power_plant_type(power_plant, 'PTM'))
* New Implementation for H2-Paper: No electricity production from H2_STO
*       OR power_plant_type(power_plant, 'H2_STO')
        ))..
         v_production(time, exist_plant,'electricity') =e= 0;

*if this equation is active ( is removed) e-mobility could not discharge into grid (to satisfy demand)
 eq_BanVehicle2Grid(time, exist_plant(power_plant, heat_regio))$(t_model(time)
                         and (power_plant_type(power_plant, 'IGELECSTORAGE') and (not power_plant_type(power_plant, 'HYDR_PS')) and (not power_plant_type(power_plant, 'BATT_STO'))))..
         v_production(time, exist_plant,'electricity') =e= 0;

*lower bound for the power and heat production of all power plants
eq_prod_plant_lb(time, exist_plant(power_plant, heat_regio))$(t_model(time)
         and (not power_plant_type(power_plant, 'IGHEATBOILER'))and (not power_plant_type(power_plant, 'IGHEATPUMP'))
         and (not power_plant_type(power_plant, 'WIND')) and (not power_plant_type(power_plant, 'SUN')) and (not power_plant_type(power_plant, 'IGPTG')))..
         v_production(time, exist_plant,'electricity') =g= min_load_fct(power_plant,heat_regio)*v_cap_onl(time, exist_plant)
;

*special constraint for wind power production which should always equal the capacity kept online (feed in condition)
eq_prod_plant_ub_VRE(time, exist_plant(power_plant, heat_regio))$(t_model(time) and (power_plant_type(power_plant, 'WIND') or power_plant_type(power_plant, 'SUN')))..
         v_production(time, exist_plant, 'electricity') =e= v_cap_onl(time, exist_plant);
*---------------------------- For V2G (MB) --------------------------------------------
*cap_ref(exist_plant) *availability(power_plant, month)
;

*capacity started up between two nodes equals the differece of the capacities kept online in these two nodes
*v_cap_startup: capacities started up at the transition from a node the next one --> =g= is okay, since model tries to reduce this capacity automatically!
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed; startup equation only for plants with startup costs (no effect for the others)
eq_cap_startup(time, time1, exist_plant(power_plant, heat_regio))$(time_succ(time, time1)and (not power_plant_type(Power_plant,'WIND'))and (not power_plant_type(Power_plant,'SUN'))
                 and (cost_startup(time, exist_plant) > 0))..
         v_cap_startup(time, time1, exist_plant) =g= v_cap_onl(time1, exist_plant)-v_cap_onl(time, exist_plant)
;

*incremental spinning reserve: capacity kept online should at least equal the production plus the spinning reserve in addtion
*(v_cap_online - v_production) +  --> wieviel kann hochgefahren werden + wieviel kann laden reduziert werden
eq_reserve_cap_spinningPos(time, month, zone)$(t_model(time) and month_time(month, time))..
         sum(exist_plant(power_plant, heat_regio)$(power_plant_type(power_plant, 'spinning') and heatregio_in_zone(heat_regio, zone)
                                                 and (not power_plant_type(power_plant,'NoReserveCapGroup'))),
                 v_cap_onl(time, exist_plant)-v_production(time, exist_plant,'electricity')
                                 + v_pump(time, exist_plant) - v_pump_standing_pos(time, exist_plant))
                 =g= spin_fctPos * sum(exist_plant(power_plant, heat_regio) $heatregio_in_zone(heat_regio,zone),v_production(time, exist_plant,'electricity'));

*decremental spinning reserve: capacity kept online should at least equal the production plus the spinning reserve in addtion
*(v_production - minProduction) + (v_cap_onl_charge_connected - v_pump - v_pump_standing_neg) --> wieviel kann runtergefahren werden + wieviel kann laden erh�ht werden
eq_reserve_cap_spinningNeg(time,month,  zone)$(t_model(time) and month_time(month, time))..
         sum(exist_plant(power_plant, heat_regio)$(power_plant_type(power_plant, 'spinning') and heatregio_in_zone(heat_regio, zone)
                                                 and (not power_plant_type(power_plant,'NoReserveCapGroup'))),
                 (v_production(time, exist_plant,'electricity')- min_load_fct(power_plant,heat_regio)* v_cap_onl(time, exist_plant))
*---------------------------- For V2G (MB) --------------------------------------------
         +              (v_cap(exist_plant)
*                                               * pump_cap_fct(exist_plant,time)

*---------------------------- For V2G (MB) --------------------------------------------
*By multiplying with the introduced parameter, the model only counts the share of EV batteries that is actually plugged in as available for decremental spinning reserve (i.e. increasing charging when frequency is high)
                       * iLoadPoss(time, power_plant)
*---------------------------- For V2G (MB) --------------------------------------------

*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed
                                                * iLoadPoss(time, power_plant)* availability(power_plant, month) - v_pump(time, exist_plant) - v_pump_standing_neg(time,exist_plant)))
                 =g= spin_fctNeg * sum(exist_plant(power_plant, heat_regio) $heatregio_in_zone(heat_regio,zone),v_production(time, exist_plant,'electricity'));

*incremental standing reserve --> roughly: only fast startable plants; e.g. no nuclear, coal or lignite   --> positive tertiary reserve
*(v_cap - v_cap_online) + v_pump_standing_pos --> wieviel kann hochgefahren werden + wieviel kann laden reduziert werden
eq_reserve_cap_standingPos(time,month, country)$(t_model(time)and month_time(month, time))..
*               Differenzierung nicht IGELECSTORAGE (wegen iLoadPoss) und v_pump_standing_pos
         sum(exist_plant(power_plant, heat_regio)$(heatregio_in_country(heat_regio, country) and power_plant_type(power_plant, 'standing')
                                                 and (not power_plant_type(power_plant,'NoReserveCapGroup')) and (not power_plant_type(power_plant,'IGELECSTORAGE'))),
                 v_cap(exist_plant)*availability(power_plant, month)-v_cap_onl(time, exist_plant))
*---------------------------- For V2G (MB) --------------------------------------------
*               Differenzierung IGELECSTORAGE (wegen iLoadPoss) und v_pump_standing_pos
                +sum(exist_plant(power_plant, heat_regio)$(heatregio_in_country(heat_regio, country) and power_plant_type(power_plant, 'standing')
                                                 and (not power_plant_type(power_plant,'NoReserveCapGroup')) and power_plant_type(power_plant,'IGELECSTORAGE')),
                                                 
*---------------------------- For V2G (MB) --------------------------------------------
*Ensures that only the plugged-in share of the EV fleet contributes to positive standing reserve (model no longer assumes that all parked vehicles can instantly ramp up their discharge power)
               iLoadPluginProb(time, power_plant) *
*---------------------------- For V2G (MB) --------------------------------------------

*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed
                 v_cap(exist_plant)*availability(power_plant, month)* iLoadPoss(time, power_plant) - v_cap_onl(time, exist_plant)
                                 +v_pump_standing_pos(time, exist_plant))
                                  =g= sum(zone_in_country(zone, country), res_fct_MRLpos * v_demand_max(zone, 'electricity'));

*decremental standing reserve --> charging storage (v_pump_standing_neg) could relax restriction if increaseds
*since v_pump_standing_neg is coupled to the pump capacity via the pump_cap_fct by v_pump, it can only make a contribution for techs with pump_cap_fct > 0 --> no restriction to IGELECSTORAGE necessary.
eq_reserve_cap_standingNeg(time,month, country)$(t_model(time) and month_time(month, time))..
         sum(exist_plant(power_plant, heat_regio)$(heatregio_in_country(heat_regio, country) and power_plant_type(power_plant, 'standing')
                                                                                             and (not power_plant_type(power_plant,'NoReserveCapGroup'))),
                 min_load_fct(power_plant,heat_regio)* v_cap_onl(time, exist_plant)
                                 +  v_pump_standing_neg(time, exist_plant))
*---------------------------- For V2G (MB) --------------------------------------------
                =g= sum(zone_in_country(zone, country), res_fct_MRLneg * v_demand_max(zone, 'electricity'));

*equation to ensure a adequate level of installed capacity to maintain security of supply
eq_reserve_cap(country)..
         sum(exist_plant(power_plant, heat_regio)$(heatregio_in_country(heat_regio, country)
                         and (not power_plant_type(power_plant,'NoReserveCapGroup'))
                         and (not power_plant_type(power_plant,'IGELECSTORAGE')$(not power_plant_type(power_plant,'HYDR_PS')))),
                 v_cap(exist_plant) * sum(month, availability(power_plant, month)) / card(month))
         + sum(exist_plant(power_plant, heat_regio)$(heatregio_in_country(heat_regio, country)
                         and power_plant_type(power_plant,'BATT_STO')),
                 v_cap(exist_plant) * 0.5 * sum(month, availability(power_plant, month)) / card(month))
         + sum(exist_plant(power_plant, heat_regio)$(heatregio_in_country(heat_regio, country)
                         and power_plant_type(power_plant,'HYDR_ROR')),
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed; unused equations eq_reserve_cap_heat, eq_prod_wind_off and eq_min_gen removed;
* CO2 cap: sum over the model hours weighted with freq_time
                 smin((time)$t_model(time),inflow_run_river(time, exist_plant)))
                + sum(exist_plant(power_plant, heat_regio)$(heatregio_in_country(heat_regio, country)
                         and power_plant_type(power_plant,'HYDR_RES')),
                 smin((time)$t_model(time),inflow_annual_storage(time, exist_plant)))
         + sum(exist_plant(power_plant, heat_regio)$(heatregio_in_country(heat_regio, country)
                         and (power_plant_type(power_plant,'WIND_ON'))),
                 v_cap(exist_plant) * (sum(month, availability(power_plant, month)) / card(month)) * smin((time)$t_model(time),wind_onshore(heat_regio,time)))
         + sum(exist_plant(power_plant, heat_regio)$(heatregio_in_country(heat_regio, country)
                         and (power_plant_type(power_plant,'WIND_OFF'))),
                 v_cap(exist_plant) * (sum(month, availability(power_plant, month)) / card(month)) * smin((time)$t_model(time),wind_offshore(heat_regio,time)))
         + sum(exist_plant(power_plant, heat_regio)$(heatregio_in_country(heat_regio, country)
                         and (power_plant_type(power_plant,'SUN'))),
                 v_cap(exist_plant) * (sum(month, availability(power_plant, month)) / card(month)) * smin((time)$t_model(time),PV(heat_regio,time)))
                =g= sum(zone_in_country(zone, country),v_demand_max(zone, 'electricity'));


eq_cap_nucl(time, time1, month, exist_plant(power_plant, heat_regio))
                 $(time_succ(time, time1)
                         and (power_plant_type(power_plant,'nuclear')or power_plant_type(power_plant,'lignite') )
                         and month_time(month,time1) and month_time(month,time))..
         v_cap_onl(time1, exist_plant)$month_time(month,time1) =e= v_cap_onl(time, exist_plant)$month_time(month,time);

eq_cap_coal(time, time1, exist_plant(power_plant, heat_regio))
                 $(power_plant_type(power_plant,'coal') and time_succ(time, time1))..
         v_cap_onl(time1, exist_plant) =e= v_cap_onl(time, exist_plant);

*upper bound nuclear production
eq_prod_nucl(time, country)$(t_model(time) )..
         sum(exist_plant(power_plant, heat_regio)$(heat_regio_countries(heat_regio,country) and (power_plant_type(power_plant,'nuclear'))),
         v_production(time, exist_plant,'electricity')) =l= max_cap_nuclear(country);
         


*country specific co2 bound
eq_co2_bound..
co2_bound + co2_bound2
                                        =g= sum((time)$t_model(time), freq_time(time) *
*---------------------------- For V2G (MB) --------------------------------------------
                                         (
                                         sum(exist_plant(power_plant, heat_regio)$((not power_plant_type(power_plant,'IGEXTRACTION'))
                                         and (not power_plant_type(power_plant,'IGHEATBOILER')) and (min_load_fct(power_plant,heat_regio)<1)
                                         and (not power_plant_type(power_plant,'IGHEATPUMP')) and (not power_plant_type(power_plant,'IGPTG'))),
                                                 co2emis(power_plant, heat_regio)* (
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed
                                                                   (v_production(time, exist_plant,'electricity')-v_cap_onl(time, exist_plant))*min_load_fct(power_plant,heat_regio)/(1-min_load_fct(power_plant,heat_regio))
                                                                   +
                                                                   v_production(time, exist_plant,'electricity')
                                                                   )
                                                 +
                                                co2emis_min(power_plant, heat_regio)*(v_cap_onl(time, exist_plant)-v_production(time, exist_plant,'electricity'))*min_load_fct(power_plant,heat_regio)/(1-min_load_fct(power_plant,heat_regio))
*---------------------------- For V2G (MB) --------------------------------------------
                                            )
                                         +
                                         sum(exist_plant(power_plant, heat_regio)$((not power_plant_type(power_plant,'IGEXTRACTION'))
                                          and (not power_plant_type(power_plant,'IGHEATBOILER')) and (min_load_fct(power_plant,heat_regio)=1)
                                         and (not power_plant_type(power_plant,'IGHEATPUMP')) and (not power_plant_type(power_plant,'IGPTG'))),
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed
                                                 co2emis(power_plant, heat_regio) * v_production(time, exist_plant,'electricity')
                                            )
                                         +
                                         sum(exist_plant(power_plant, heat_regio)$(power_plant_type(power_plant,'IGEXTRACTION') and (min_load_fct(power_plant,heat_regio)<1)),
                                                  co2emis(power_plant, heat_regio) * (
                                                                   (v_production_energy(time, exist_plant)-v_cap_onl(time, exist_plant))*min_load_fct(power_plant,heat_regio)/(1-min_load_fct(power_plant,heat_regio))
                                                                   +
                                                                   v_production_energy(time, exist_plant)
                                                                               )
                                                 +
                                                 co2emis_min(power_plant, heat_regio) * (v_cap_onl(time, exist_plant)-v_production_energy(time, exist_plant))*min_load_fct(power_plant,heat_regio)/(1-min_load_fct(power_plant,heat_regio))
                                            )
                                         +
                                         sum(exist_plant(power_plant, heat_regio)$(power_plant_type(power_plant,'IGEXTRACTION') and (min_load_fct(power_plant,heat_regio)=1)),
                                                 co2emis(power_plant, heat_regio) * v_production_energy(time, exist_plant)
                                            )
                                         +
                                         sum(exist_plant(power_plant, heat_regio)$(power_plant_type(power_plant,'IGHEATBOILER')and (not power_plant_type(power_plant,'IGHEATPUMP')) and (not power_plant_type(power_plant,'IGPTG'))),
                                                 co2emis(power_plant, heat_regio) * v_production(time, exist_plant,'heat')
*---------------------------- For V2G (MB) --------------------------------------------
                                            )
                                         )
                                );

eq_co2_bound2..
co2_bound2
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: sum over the model hours weighted with freq_time
                                        =g= sum((time)$t_model(time), freq_time(time) *
*---------------------------- For V2G (MB) --------------------------------------------
                                         (
                                         sum(exist_plant(power_plant, heat_regio_co2_subset2)$((not power_plant_type(power_plant,'IGEXTRACTION'))
                                         and (not power_plant_type(power_plant,'IGHEATBOILER')) and (min_load_fct(power_plant,heat_regio_co2_subset2)<1)
                                         and (not power_plant_type(power_plant,'IGHEATPUMP')) and (not power_plant_type(power_plant,'IGPTG'))),
                                                 co2emis(power_plant, heat_regio_co2_subset2)* (
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed
                                                                   (v_production(time, exist_plant,'electricity')-v_cap_onl(time, exist_plant))*min_load_fct(power_plant,heat_regio_co2_subset2)/(1-min_load_fct(power_plant,heat_regio_co2_subset2))
                                                                   +
                                                                   v_production(time, exist_plant,'electricity')
                                                                   )
                                                 +
                                                co2emis_min(power_plant, heat_regio_co2_subset2)*(v_cap_onl(time, exist_plant)-v_production(time, exist_plant,'electricity'))*min_load_fct(power_plant,heat_regio_co2_subset2)/(1-min_load_fct(power_plant,heat_regio_co2_subset2))
*---------------------------- For V2G (MB) --------------------------------------------
                                            )
                                         +
                                         sum(exist_plant(power_plant, heat_regio_co2_subset2)$((not power_plant_type(power_plant,'IGEXTRACTION'))
                                          and (not power_plant_type(power_plant,'IGHEATBOILER')) and (min_load_fct(power_plant,heat_regio_co2_subset2)=1)
                                         and (not power_plant_type(power_plant,'IGHEATPUMP')) and (not power_plant_type(power_plant,'IGPTG'))),
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed
                                                 co2emis(power_plant, heat_regio_co2_subset2) * v_production(time, exist_plant,'electricity')
                                            )
                                         +
                                         sum(exist_plant(power_plant, heat_regio_co2_subset2)$(power_plant_type(power_plant,'IGEXTRACTION') and (min_load_fct(power_plant,heat_regio_co2_subset2)<1)),
                                                  co2emis(power_plant, heat_regio_co2_subset2) * (
                                                                   (v_production_energy(time, exist_plant)-v_cap_onl(time, exist_plant))*min_load_fct(power_plant,heat_regio_co2_subset2)/(1-min_load_fct(power_plant,heat_regio_co2_subset2))
                                                                   +
                                                                   v_production_energy(time, exist_plant)
                                                                               )
                                                 +
                                                 co2emis_min(power_plant, heat_regio_co2_subset2) * (v_cap_onl(time, exist_plant)-v_production_energy(time, exist_plant))*min_load_fct(power_plant,heat_regio_co2_subset2)/(1-min_load_fct(power_plant,heat_regio_co2_subset2))
                                            )
                                         +
                                         sum(exist_plant(power_plant, heat_regio_co2_subset2)$(power_plant_type(power_plant,'IGEXTRACTION') and (min_load_fct(power_plant,heat_regio_co2_subset2)=1)),
                                                 co2emis(power_plant, heat_regio_co2_subset2) * v_production_energy(time, exist_plant)
                                            )
                                         +
                                         sum(exist_plant(power_plant, heat_regio_co2_subset2)$(power_plant_type(power_plant,'IGHEATBOILER')and (not power_plant_type(power_plant,'IGHEATPUMP')) and (not power_plant_type(power_plant,'IGPTG'))),
                                                 co2emis(power_plant, heat_regio_co2_subset2) * v_production(time, exist_plant,'heat')
                                            )
                                         )
                                );

eq_max_demand_el(zone,time)$(t_model(time))..
        v_demand_max(zone, 'electricity') =g= demand(time, zone, 'electricity') + demand_emob_fix(time, zone, 'electricity')
        +sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio,zone) and power_plant_type(power_plant, 'IGELECSTORAGE') and not power_plant_type(power_plant, 'BATT_STO') and not power_plant_type(power_plant, 'HYDR_PS')) ,
                 v_pump(time, exist_plant))
         +sum((heat_regio,exist_plant(power_plant, heat_regio)) $(heatregio_in_zone(heat_regio,zone) and power_plant_type(power_plant,'IGHEATPUMP')),
                 v_production(time, exist_plant, 'electricity'))
*---------------------------- For V2G (MB) --------------------------------------------

;

*@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@ MODEL @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
*static model
model plp_static
*/all/;
/
eq_total_cost
eq_var_cost_opr
eq_var_cost_startup
eq_var_cost_trans
eq_var_cost_trans_h2
*eq_var_cost_co2
eq_fix_cost_irr
eq_fix_cost_sunk
eq_fix_cost_rev

eq_cur_cost
eq_cost_import_h2

eq_supply
eq_supply_heat
eq_supply_backpressure

eq_demand_el
eq_demand_heat
eq_demand_h2
eq_demand_heatpump
eq_demand_pth2
eq_demand_ptm
eq_max_demand_el   

eq_supply_extraction_2
eq_supply_energy_total
eq_supply_wind_onshore
eq_supply_wind_offshore
eq_supply_PV

eq_cap
eq_cap_max
eq_cap_max_wind
eq_cap_startup

eq_transpo_CF
eq_transpo_CF_h2

eq_MaxChargePower
eq_MaxChargePower_Sim
eq_MaxChargePower_ptg
eq_MaxDischargePower
eq_MaxVolumeBATT

eq_pump_standing_pos
eq_supply_river
eq_resvr_annual
eq_resvr_daily
eq_resvrmax_annual
eq_resvrmin_annual
eq_MaxVolume

eq_prod_plant_ub
eq_prod_plant_ub2
eq_prod_plant_ub3
*---------------------------- For V2G (MB) --------------------------------------------
* eq_prod_plant_ub4 replaced by fixed variables (see before the solve)
*---------------------------- For V2G (MB) --------------------------------------------
eq_prod_plant_ub5
eq_prod_plant_ub_VRE
eq_prod_plant_lb

*---------------------------- For V2G (MB) --------------------------------------------
*For V2G scenarios, this constraint must be deactivated; otherwise vehicle batteries can only charge (unidirectional) but not discharge to the grid
*eq_BanVehicle2Grid
*---------------------------- For V2G (MB) --------------------------------------------

eq_reserve_cap_spinningPos
eq_reserve_cap_spinningNeg
eq_reserve_cap_standingPos
eq_reserve_cap_standingNeg

*eq_reserve_cap_heat
eq_reserve_cap

*---------------------------- For V2G (MB) --------------------------------------------
* eq_pump_onlyPump equations replaced by fixed variables (see before the solve)
*---------------------------- For V2G (MB) --------------------------------------------

eq_prod_nucl
eq_cap_nucl
eq_cap_coal

eq_co2_bound
eq_co2_bound2
 
* H2 storage equations
*eq_resvr_daily_h2
*eq_MaxVolumeH2
*eq_MaxChargeH2
*eq_MaxDischargeH2
*eq_pump_onlyPumpH2

*eq_import_constraint
*---------------------------- For V2G (MB) --------------------------------------------
*Uncomment (activate) eq_max_import to enforce the hydrogen import constraint in this run
eq_max_import
*---------------------------- For V2G (MB) --------------------------------------------
*eq_min_gen
/;
plp_static.optfile = 26;
*---------------------------- For V2G (MB) --------------------------------------------
* fixed variables are not passed to the solver
plp_static.holdfixed = 1;
*---------------------------- For V2G (MB) --------------------------------------------

*@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@ MODELLING @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
*======================================================================================================================
*======================================================================================================================
*-------------------- successive optimisation for each modelling period ------------------------
*======================================================================================================================
*======================================================================================================================
*---------------------------- For V2G (MB) --------------------------------------------
* unused parameters cap_n and cap_n_sunk_heat removed
cap_n_sunk(exist_plant(power_plant, heat_regio))=0;
*---------------------------- For V2G (MB) --------------------------------------------

loop (simyear,
*======================================================================================================================
*========part 1) filling parameters for specific year and calculation of endogenous parameters=========================
*======================================================================================================================
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: model hours, weights and storage cycle of the simulated year (typical weeks)
*---- model hours and weights of the simulated year -------------------------------------------
*     typical weeks: hours and weights from build_typical_weeks.py
      tw_time(tw, time) = b_tw_time(simyear, tw, time);
      freq_time(time)             = b_freq_time(simyear, time);
      freq_month(time, month)     = b_freq_month(simyear, time, month);
      t_model(time)               = yes$freq_time(time);
*     every hour of the year -> hour of the typical week that represents it (8760 h outputs)
      tw_map(time, time1) = b_tw_map(simyear, time, time1);
*     storage cycle inside every typical week: hour -> next hour of the same week, last hour -> first hour
      time_succ(time, time1) = no;
      time_succ(time, time+1)$sum(tw$(tw_time(tw, time) and tw_time(tw, time+1)), 1) = yes;
      loop(tw$sum(time$tw_time(tw, time), 1),
          tw_first = smin(time$tw_time(tw, time), ord(time));
          tw_last  = smax(time$tw_time(tw, time), ord(time));
          loop(time$(ord(time) = tw_last),
              time_succ(time, time1)$(ord(time1) = tw_first) = yes;
          );
      );
*     months with model hours (typical weeks: all months)
      month_model(month) = yes$sum(time$freq_month(time, month), 1);
*     weight of the spill of an hour in the hydro balance (penalty per MWh of water)
      spill_w(time) = sum(month, freq_month(time, month));
*---------------------------- For V2G (MB) --------------------------------------------

*assignment of input parameters for the simulated year

*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed, node probabilities removed; fuel_price is set in the scenario block below
      wind_onshore(bregio,time) = b_wind_onshore(simyear,bregio,time);
      wind_offshore(bregio,time) = b_wind_offshore(simyear,bregio,time);
      PV(bregio,time) = b_PV(simyear,bregio,time);
*---------------------------- For V2G (MB) --------------------------------------------
      
      cost_inv(power_plant)= cost_inv0(power_plant)*(1+gr_cost_inv)**(numyear(simyear) - 2010);
      cost_inv(inv_plant)$power_plant_type(inv_plant,'crc_biomass') = cost_inv0(inv_plant) * plant_degr_fct(simyear,inv_plant) * (1 + gr_cost_inv)**(numyear(simyear) - 2010);
      cost_inv(inv_plant)$power_plant_type(inv_plant,'crc_solar') = cost_inv0(inv_plant) * plant_degr_fct(simyear,inv_plant) * (1 + gr_cost_inv)**(numyear(simyear) - 2010);
      cost_inv(inv_plant)$power_plant_type(inv_plant,'crc_wind_offs') = cost_inv0(inv_plant) * plant_degr_fct(simyear,inv_plant) * (1 + gr_cost_inv)**(numyear(simyear) - 2010);
      cost_inv(inv_plant)$power_plant_type(inv_plant,'crc_wind_ons') = cost_inv0(inv_plant) * plant_degr_fct(simyear,inv_plant) * (1 + gr_cost_inv)**(numyear(simyear) - 2010);
      
      cost_fix(power_plant) = cost_fix0(power_plant) *(1+gr_cost_inv)**(numyear(simyear)-2010);
      cost_fix(power_plant)$power_plant_type(power_plant,'crc_biomass') = cost_fix0(power_plant) * plant_degr_fct2(simyear,power_plant) * (1 + gr_cost_inv)**(numyear(simyear) - 2010);
      cost_fix(power_plant)$power_plant_type(power_plant,'crc_solar') = cost_fix0(power_plant) * plant_degr_fct2(simyear,power_plant) * (1 + gr_cost_inv)**(numyear(simyear) - 2010);
      cost_fix(power_plant)$power_plant_type(power_plant,'crc_wind_offs') = cost_fix0(power_plant) * plant_degr_fct2(simyear,power_plant) * (1 + gr_cost_inv)**(numyear(simyear) - 2010);
      cost_fix(power_plant)$power_plant_type(power_plant,'crc_wind_ons') = cost_fix0(power_plant) * plant_degr_fct2(simyear,power_plant) * (1 + gr_cost_inv)**(numyear(simyear) - 2010);

      cost_startup_abr(power_plant) = cost_startup_abr0(power_plant) *(1+gr_cost_inv)**(numyear(simyear)-2010);
      cost_misc(power_plant) = cost_misc0(power_plant) *(1+gr_cost_inv)**(numyear(simyear)-2010);
      cost_trans(zone,zzone) = cost_trans0(zone,zzone) * (1+gr_cost_inv)**(numyear(simyear)-2010);
      cost_trans_h2(zone,zzone) = cost_trans0_h2(zone,zzone) * (1+gr_cost_inv)**(numyear(simyear)-2010);

      inv_plant_regio(power_plant, heat_regio) = b_inv_plant_regio(simyear, power_plant, heat_regio);
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed; monthly inflow of the annual hydro storages for eq_resvr_annual
      inflow_run_river(time, power_plant, bregio) = b_inflow_run_river(simyear, time, power_plant, bregio);
      inflow_annual_storage(time, power_plant, bregio) = b_inflow_annual_storage(simyear, time, power_plant, bregio);
*     monthly inflow of annual hydro storages: inflow of the typical-week hours weighted with freq_month
*     (same weights as the production in eq_resvr_annual) and scaled to the annual inflow
      inflow_month(power_plant, bregio, month) = 0;
      inflow_scale(power_plant, bregio) = 0;
      inflow_month(exist_plant(power_plant, heat_regio), month)$power_plant_type(power_plant, 'HYDR_RES')
            = sum(time$(t_model(time) and freq_month(time, month)), freq_month(time, month) * inflow_annual_storage(time, exist_plant));
      inflow_scale(exist_plant(power_plant, heat_regio))$(power_plant_type(power_plant, 'HYDR_RES')
                                                         and sum(month, inflow_month(exist_plant, month)) > 0)
            = sum(time, inflow_annual_storage(time, exist_plant)) / sum(month, inflow_month(exist_plant, month));
      inflow_month(exist_plant(power_plant, heat_regio), month)$power_plant_type(power_plant, 'HYDR_RES')
            = inflow_month(exist_plant, month) * inflow_scale(exist_plant);
*---------------------------- For V2G (MB) --------------------------------------------
      fill_level_max(exist_plant) = b_fill_level_max(simyear,exist_plant);

      max_cap(primary_energy, zone) = bmax_cap(simyear,primary_energy, zone);
      max_cap_wind(plant_type, zone) = bmax_cap_wind(simyear,plant_type, zone);
      h2_costs_import = b_h2_costs_import(simyear);
      max_cap_imports = b_max_cap_imports(simyear);

*---------------------------- For V2G (MB) --------------------------------------------
* unused parameters heat_dem_max and max_cap_wind_off removed
      max_cap_nuclear(country) = b_max_cap_nuclear(simyear, country);
*---------------------------- For V2G (MB) --------------------------------------------
      exist_line_CF(zone, zzone) = b_exist_line_CF(simyear,zone, zzone);
      exist_line_CF_h2(zone, zzone) = b_exist_line_CF_h2(simyear,zone, zzone);

      co2_bound =bco2_bound(simyear);  
      co2_bound2 =bco2_bound2(simyear);
*---------------------------- For V2G (MB) --------------------------------------------
* unused parameters co2_cost and co2_capture_fct removed
*---------------------------- For V2G (MB) --------------------------------------------

*e-mobility information
      demand_clusterEmob(power_plant,heat_regio) = b_demand_clusterEmob(simyear,power_plant,heat_regio);
      iLeave(time, power_plant)       = b_iLeave(time, power_plant, simyear);
      iArrive(time, power_plant)      = b_iArrive(time, power_plant, simyear);
      idemand(time,power_plant)       = b_idemand(time, power_plant, simyear);
      iLoadPoss(time, power_plant)    = b_iLoadPoss(time, power_plant, simyear);
      
*---------------------------- For V2G (MB) --------------------------------------------
* unused iLoadSimultaneity removed
*These parameters hold the empirically estimated plug-in probabilities for the LOW (annual mean 16%), AVG (FfE, annual mean 57%), SEASONAL (monthly profiles, annual mean 24%) and FULL (annual mean 100%) V2G scenarios and are used to scale the technically available charging and discharging power of vehicle batteries; the number in the scenario name is the annual mean plug-in probability in %
*To run one of these scenarios, activate its assignment below (remove the "*" at the beginning of the line) and deactivate the others (set a "*"); only one assignment can be active at a time.

*    iLoadPluginProb(time, power_plant)    = b_iLoadPluginProb_16(time, power_plant, simyear);
*    iLoadPluginProb(time, power_plant)    = b_iLoadPluginProb_57(time, power_plant, simyear);
*    iLoadPluginProb(time, power_plant)    = b_iLoadPluginProb_season24(time, power_plant, simyear);
    iLoadPluginProb(time, power_plant)    = b_iLoadPluginProb_100(time, power_plant, simyear);

*---------------------------- For V2G (MB) --------------------------------------------
*Use the assignments below to run gas-price and battery-capacity sensitivities on top of a chosen plug-in-probability scenario: for a pure gas-price sensitivity, deactivate the reference fuel-price assignment and activate the doubled-gas-price line while keeping the reference bcap_ref active and all battery-capacity sensitivity lines commented
*Battery-capacity sensitivities are obtained by deactivating the reference bcap_ref assignment and activating exactly one of the +50 GW or +100 GW battery-capacity lines; in this case b_fuel_price (without suffix) will usually remain active, but it can be replaced by b_fuel_price_doubleGAS if a combined gas-price-and-battery sensitivity is desired
*If no sensitivity is required, keep only the first assignments based on b_fuel_price and bcap_ref (without any suffix) active and leave all sensitivity lines commented out, so that the model uses the reference fuel prices and reference installed capacities

    fuel_price(primary_energy,zone)= b_fuel_price(simyear, primary_energy, zone)*(1+gr_cost_inv)**(numyear(simyear)-2010);
*    fuel_price(primary_energy,zone)= b_fuel_price_doubleGAS(simyear, primary_energy, zone)*(1+gr_cost_inv)**(numyear(simyear)-2010);
    
    cap_ref(exist_plant(power_plant, heat_regio)) = bcap_ref(power_plant, heat_regio, simyear);
*    cap_ref(exist_plant(power_plant, heat_regio)) = bcap_ref_50GWBAT(power_plant, heat_regio, simyear);
*    cap_ref(exist_plant(power_plant, heat_regio)) = bcap_ref_100GWBAT(power_plant, heat_regio, simyear);
*---------------------------- For V2G (MB) --------------------------------------------

*---------------------------- For V2G (MB) --------------------------------------------
* a capacity limit must not be lower than the capacity that is already fixed (cap_ref + earlier investments),
* otherwise the LP is infeasible
     max_cap_wind(plant_type_wind, zone) = max(max_cap_wind(plant_type_wind, zone),
           sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio, zone) and power_plant_type(power_plant, plant_type_wind)),
               cap_ref(exist_plant) + cap_n_sunk(exist_plant)$inv_plant_regio2(power_plant, heat_regio)));
     max_cap(primary_energy, zone) = max(max_cap(primary_energy, zone),
           sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio, zone) and fuel(power_plant, primary_energy)),
               cap_ref(exist_plant) + cap_n_sunk(exist_plant)$inv_plant_regio2(power_plant, heat_regio)));
*---------------------------- For V2G (MB) --------------------------------------------

*calculate demand of each zone as internal demand of each zone plus trade balance with zones not included; i.e. foreign zones
      demand(time,zone,'electricity')= demand_Y(simyear,time,zone,'electricity')+ ex_foreign_trade(simyear,time,zone,'electricity');
      demand(time,heat_regio,'heat')= demand_Y(simyear,time,heat_regio,'heat') + ex_foreign_trade(simyear,time,heat_regio,'heat');
      demand(time,zone,'h2')= demand_Y(simyear,time,zone,'h2')+ ex_foreign_trade(simyear,time,zone,'h2');
      demand_emob_fix(time,zone,product) = b_demand_emob_fix(simyear, time,zone,product);

*calculation of operating costs including fuel costs and miscellaneous costs
         loop (exist_plant(power_plant, heat_regio),
         if( (eff_plant(power_plant,heat_regio)$exist_plant(power_plant, heat_regio)) = 0,
           display "display eff_plant if zero", power_plant,heat_regio;
         ););

      cost_opr(time, exist_plant(power_plant, heat_regio))
         = cost_misc(power_plant)
         + sum(primary_energy$(fuel(power_plant, primary_energy)$exist_plant(power_plant, heat_regio)),
                 sum((zone)$(heatregio_in_zone(heat_regio,zone)), fuel_price(primary_energy,zone))/eff_plant(power_plant,heat_regio));

      cost_opr_min(time, exist_plant(power_plant, heat_regio))
         = cost_misc(power_plant)
         + sum(primary_energy$fuel(power_plant, primary_energy),
                 sum((zone) $(heatregio_in_zone(heat_regio,zone) and (fuel_price(primary_energy,zone)>0)),
                 fuel_price(primary_energy,zone))/eff_plant_min(power_plant,heat_regio));


      cost_opr(time, exist_plant(power_plant, heat_regio))$(exist_plant(power_plant, heat_regio)
                                                         and power_plant_type(power_plant,'crc_biomass'))
         = (cost_misc(power_plant)
           + sum(primary_energy$(fuel(power_plant, primary_energy)$exist_plant(power_plant, heat_regio)),
                 sum((zone)$(heatregio_in_zone(heat_regio,zone)), fuel_price(primary_energy,zone))/eff_plant(power_plant,heat_regio)));

      cost_opr_min(time, exist_plant(power_plant, heat_regio))$(exist_plant(power_plant, heat_regio)
                                                         and power_plant_type(power_plant,'crc_biomass'))
         = (cost_misc(power_plant)
           + sum(primary_energy$fuel(power_plant, primary_energy),
                 sum((zone) $(heatregio_in_zone(heat_regio,zone) and (fuel_price(primary_energy,zone)>0)),
                 fuel_price(primary_energy,zone))/eff_plant_min(power_plant,heat_regio)));

*---------------------------- For V2G (MB) --------------------------------------------
* cost_opr_dmin = cost_opr_min - cost_opr, rounding noise below 1e-6 set to 0 (see eq_var_cost_opr)
      cost_opr_dmin(time, exist_plant) = cost_opr_min(time, exist_plant) - cost_opr(time, exist_plant);
      cost_opr_dmin(time, exist_plant)$(abs(cost_opr_dmin(time, exist_plant)) < 1e-6) = 0;
*---------------------------- For V2G (MB) --------------------------------------------

* calculation of variable startup costs including fuel costs for the startup process and costs for abrasion
      cost_startup(time, exist_plant(power_plant, heat_regio))
                 = cost_startup_abr(power_plant)
                   + cost_startup_fuel(power_plant)*sum((zone,primary_energy)$(fuel(power_plant, primary_energy) and heatregio_in_zone(heat_regio,zone)), fuel_price(primary_energy,zone));

      co2emis(exist_plant(power_plant, heat_regio))
                 = sum((primary_energy)$fuel(power_plant,primary_energy),co2factor(primary_energy)/eff_plant(power_plant, heat_regio));

      co2emis_min(exist_plant(power_plant, heat_regio))
                 = sum((primary_energy)$fuel(power_plant,primary_energy),co2factor(primary_energy)/eff_plant_min(power_plant, heat_regio));

*        adding exogeneously defined capacity change to the usable capacities before modelling for the present period


*---------------------------- For V2G (MB) --------------------------------------------
* cap_ref is set in the scenario block above; unused cap_ref_heat, cap_res_wat and cap_regr_fct removed
      trans_cap_m(zone, zzone, month) = btrans_cap(zone, zzone, simyear, month);
      trans_cap_m_h2(zone, zzone, month) = btrans_cap_h2(zone, zzone, simyear, month);
*---------------------------- For V2G (MB) --------------------------------------------


*======================================================================================================================
*=============Part 2)  ========OPTIMIZATION FOR ACTUAL SIMYEAR IS DONE HERE ===========================================
*======================================================================================================================
*------- execution of the simulation process ---Optimization of the model using linear optimization solve----------
*---------------------------- For V2G (MB) --------------------------------------------
* variables that must be zero are fixed (replaces the '=e= 0' equations)
      v_pump.fx(time, exist_plant(power_plant, heat_regio))$(t_model(time)
               and not power_plant_type(power_plant, 'IGELECSTORAGE') and not power_plant_type(power_plant, 'IGPTG')) = 0;
      v_pump_standing_pos.fx(time, exist_plant(power_plant, heat_regio))$(t_model(time)
               and not power_plant_type(power_plant, 'IGELECSTORAGE')) = 0;
      v_pump_standing_neg.fx(time, exist_plant(power_plant, heat_regio))$(t_model(time)
               and not power_plant_type(power_plant, 'IGELECSTORAGE')) = 0;
      v_production.fx(time, exist_plant(power_plant, heat_regio), 'electricity')$(t_model(time)
               and power_plant_type(power_plant, 'IGHEATBOILER') and not power_plant_type(power_plant, 'IGHEATPUMP')) = 0;

      solve plp_static usingf lp minimizing total_cost;
      Option Bratio=1;
*---------------------------- For V2G (MB) --------------------------------------------

*======================================================================================================================
*============Part 3) ==============execution after solve to update the values==========================================
*======================================================================================================================

*        adding endogeneously decided capacity investment to the installed capacities in the next period
*---------------------------- For V2G (MB) --------------------------------------------
* unused parameters cap_n and cap_n_sunk_heat removed
      cap_n_sunk(exist_plant(power_plant, heat_regio)) = cap_n_sunk(exist_plant)+v_cap_new.l(exist_plant);
*---------------------------- For V2G (MB) --------------------------------------------

*======================================================================================================================
*============Part 4) ==============calculation for output==============================================================
*======================================================================================================================

      out_tcost(simyear) = total_cost.l;

* calculation of prices as marginal cost of electricity or heat demand
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: prices = marginal / freq_time of the representing model hour, written for all 8760 hours (tw_map);
* new outputs out_freq_time and out_cap_price; index node removed
      out_freq_time(simyear, time)$t_model(time) = freq_time(time);
      out_el_price(simyear,time,zone) = sum(time1$tw_map(time,time1), (eq_demand_el.m(time1,zone))*(-1) / freq_time(time1));
      out_heat_price(simyear,time,heat_regio) = sum(time1$tw_map(time,time1), (eq_demand_heat.m(time1,heat_regio))*(-1) / freq_time(time1));

      out_cap_price(simyear,country) = eq_reserve_cap.m(country);

* calculation of h2 price as marginal of h2 demand
$ifi '%h2_yearly%' == Yes      out_h2_price(simyear,zone) = eq_demand_h2.m(zone);
$ifi NOT '%h2_yearly%' == Yes  out_h2_price(simyear, time, zone)$t_model(time) = eq_demand_h2.m(time, zone) / freq_time(time);

      out_var_cost_opr(simyear,time,exist_plant(power_plant,heat_regio)) = ((
* Differentiation between operating costs of power plants without CHP extraction-condensing
                                                      (
                                                      cost_opr(time, exist_plant)* (

                                                      (v_production.l(time, exist_plant,'electricity')-v_cap_onl.l(time, exist_plant))*min_load_fct(exist_plant)/(1-min_load_fct(exist_plant))
                                                      +

                                                      v_production.l(time, exist_plant,'electricity')
                                                      )
                                                      +

                                                      cost_opr_min(time, exist_plant)*(v_cap_onl.l(time, exist_plant)-v_production.l(time, exist_plant,'electricity'))*min_load_fct(exist_plant)/(1-min_load_fct(exist_plant))
*---------------------------- For V2G (MB) --------------------------------------------

                                                      )$((not power_plant_type(power_plant,'IGEXTRACTION'))
                                                      and (not power_plant_type(power_plant,'IGHEATBOILER')) and (not power_plant_type(power_plant,'IGHEATPUMP')) and (min_load_fct(exist_plant)<1))
                                                      +
                                                      (
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed
                                                      cost_opr(time, exist_plant) * v_production.l(time, exist_plant,'electricity')
*---------------------------- For V2G (MB) --------------------------------------------
                                                      )$((not power_plant_type(power_plant,'IGEXTRACTION'))
                                                      and (not power_plant_type(power_plant,'IGHEATBOILER'))and (not power_plant_type(power_plant,'IGHEATPUMP')) and (min_load_fct(power_plant,heat_regio)=1))
                                                      +
* and with CHP extraction-condensing plants
                                                      (
                                                                              cost_opr(time, exist_plant)* (

*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed; spill penalties are reported in out_spill_cost
                                                                              (v_production_energy.l(time, exist_plant)-v_cap_onl.l(time, exist_plant))*min_load_fct(exist_plant)/(1-min_load_fct(exist_plant))
                                                                              +

                                                                              v_production_energy.l(time, exist_plant)
                                                                              )
                                                                              +

                                                                              cost_opr_min(time, exist_plant)*(v_cap_onl.l(time, exist_plant)-v_production_energy.l(time, exist_plant))*min_load_fct(exist_plant)/(1-min_load_fct(exist_plant))

                                                      )$(power_plant_type(power_plant,'IGEXTRACTION') and (min_load_fct(exist_plant)<1))
                                                      +
                                                      (
                                                                        cost_opr(time, exist_plant) * v_production_energy.l(time, exist_plant)
                                                      )$(power_plant_type(power_plant,'IGEXTRACTION') and (min_load_fct(exist_plant)=1))
                                                      +
* and heat boilers
                                                      (
                                                                        cost_opr(time, exist_plant) * v_production.l(time, exist_plant,'heat')
                                                      )$(power_plant_type(power_plant,'IGHEATBOILER') and (not power_plant_type(power_plant,'IGHEATPUMP')))
                              ))$t_model(time)
      ;


      out_var_cost_startup(simyear,time,exist_plant) = sum((time1)$(time_succ(time, time1)$(cost_startup(time, exist_plant)>0)),
      v_cap_startup.l(time, time1, exist_plant)*cost_startup(time, exist_plant)
      )
      ;

      out_var_cost_trans(simyear,time,exist_line_CF(zone, zzone)) =
      (v_transpo.l(time, zone, zzone)*cost_trans(zone,zzone))$t_model(time);

      out_var_cost_trans_h2(simyear,time,exist_line_CF_h2(zone, zzone)) =
      (v_transpo_h2.l(time, zone, zzone)*cost_trans_h2(zone,zzone))$t_model(time);
*---------------------------- For V2G (MB) --------------------------------------------

*    Prod el / Wirkungsgrad(Auslastung) * rohstoffabh�ngiger Emissionsfaktor
      cost_CO2(time, exist_plant(power_plant, heat_regio))
                 = sum(primary_energy$fuel(power_plant, primary_energy), co2factor(primary_energy) * eq_co2_bound.m / eff_plant(power_plant, heat_regio));

      cost_CO2_min(time, exist_plant(power_plant, heat_regio))
                 = sum(primary_energy$fuel(power_plant, primary_energy), co2factor(primary_energy) * eq_co2_bound.m / eff_plant_min(power_plant, heat_regio));


*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed
      out_var_cost_co2(simyear,time,exist_plant(power_plant,heat_regio)) = ((
* Differentiation between operating costs of power plants without CHP extraction-condensing
                                                      (
                                                      cost_CO2(time, exist_plant)* (

                                                      (v_production.l(time, exist_plant,'electricity')-v_cap_onl.l(time, exist_plant))*min_load_fct(exist_plant)/(1-min_load_fct(exist_plant))
                                                      +

                                                      v_production.l(time, exist_plant,'electricity')
                                                      )
                                                      +

                                                      cost_CO2_min(time, exist_plant)*(v_cap_onl.l(time, exist_plant)-v_production.l(time, exist_plant,'electricity'))*min_load_fct(exist_plant)/(1-min_load_fct(exist_plant))
*---------------------------- For V2G (MB) --------------------------------------------

                                                      )$((not power_plant_type(power_plant,'IGEXTRACTION'))
                              and (not power_plant_type(power_plant,'IGHEATBOILER')) and (not power_plant_type(power_plant,'IGHEATPUMP')) and (min_load_fct(exist_plant)<1))
                              +
                                                      (
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed
                                                      cost_CO2(time, exist_plant) * v_production.l(time, exist_plant,'electricity')
*---------------------------- For V2G (MB) --------------------------------------------
                                                      )$((not power_plant_type(power_plant,'IGEXTRACTION'))
                              and (not power_plant_type(power_plant,'IGHEATBOILER')) and (not power_plant_type(power_plant,'IGHEATPUMP')) and (min_load_fct(exist_plant)=1))
                              +
* and with CHP extraction-condensing plants
                                                      (
                                                      cost_CO2(time, exist_plant)* (

*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed
                                                      (v_production_energy.l(time, exist_plant)-v_cap_onl.l(time, exist_plant))*min_load_fct(exist_plant)/(1-min_load_fct(exist_plant))
                                                      +

                                                      v_production_energy.l(time, exist_plant)
                                                      )
                                                      +

                                                      cost_CO2_min(time, exist_plant)*(v_cap_onl.l(time, exist_plant)-v_production_energy.l(time, exist_plant))*min_load_fct(exist_plant)/(1-min_load_fct(exist_plant))

                                                      )$(power_plant_type(power_plant,'IGEXTRACTION') and (min_load_fct(exist_plant)<1))
                              +
                                                      (
                                                      cost_CO2(time, exist_plant) * v_production_energy.l(time, exist_plant)
                                                      )$(power_plant_type(power_plant,'IGEXTRACTION') and (min_load_fct(exist_plant)=1))
                              +
*and heat boilers
                                                      (
                                                      cost_CO2(time, exist_plant) * v_production.l(time, exist_plant,'heat')
                                                      )$(power_plant_type(power_plant,'IGHEATBOILER') and (not power_plant_type(power_plant,'IGHEATPUMP')))
                              ))$t_model(time)
*---------------------------- For V2G (MB) --------------------------------------------
      ;

      out_fix_cost_irr(simyear,power_plant,heat_regio)$inv_plant_regio2(power_plant,heat_regio) = annuity(power_plant)*cost_inv(power_plant)*1000* v_cap_new.l(power_plant,heat_regio)
      ;

*since cap_n_sunk was increased after solving already one needs to reduce it here again by v_cap_new.l
      out_fix_cost_sunk(simyear,exist_plant(power_plant, heat_regio)) = annuity(power_plant) * cost_inv(power_plant) * 1000 * (cap_n_sunk(exist_plant) - v_cap_new.l(exist_plant) + cap_ref(exist_plant))
      ;
      
      out_fix_cost_rev(simyear,exist_plant(power_plant, heat_regio)) = cost_fix(power_plant) * 1000 * v_cap.l(exist_plant)
      ;

*calculation of CO2 emissions
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed, weighted with freq_time
      out_co2emissions(zone, simyear) = sum((time)$t_model(time), freq_time(time) * 
                  (
                          sum(exist_plant(power_plant, heat_regio)$((not power_plant_type(power_plant,'IGEXTRACTION')) and (heatregio_in_zone(heat_regio,zone))
                          and (not power_plant_type(power_plant,'IGHEATBOILER')) and (not power_plant_type(power_plant,'IGHEATPUMP')) and (min_load_fct(power_plant,heat_regio)<1)),
                           co2emis(power_plant, heat_regio)* (
                          (v_production.l(time, exist_plant,'electricity')-v_cap_onl.l(time, exist_plant))*min_load_fct(power_plant,heat_regio)/(1-min_load_fct(power_plant,heat_regio))
                          +
                          v_production.l(time, exist_plant,'electricity')
                          )
                          +
                          co2emis_min(power_plant, heat_regio)*(v_cap_onl.l(time, exist_plant)-v_production.l(time, exist_plant,'electricity'))*min_load_fct(power_plant,heat_regio)/(1-min_load_fct(power_plant,heat_regio))
*---------------------------- For V2G (MB) --------------------------------------------

                          )
                          +
                          sum(exist_plant(power_plant, heat_regio)$((not power_plant_type(power_plant,'IGEXTRACTION'))and (heatregio_in_zone(heat_regio,zone))
                          and (not power_plant_type(power_plant,'IGHEATBOILER')) and (not power_plant_type(power_plant,'IGHEATPUMP')) and (min_load_fct(power_plant,heat_regio)=1)),
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed
                           co2emis(power_plant, heat_regio) * v_production.l(time, exist_plant,'electricity')
                          )
                          +
                          sum(exist_plant(power_plant, heat_regio)$(power_plant_type(power_plant,'IGEXTRACTION') and (min_load_fct(power_plant,heat_regio)<1) and (heatregio_in_zone(heat_regio,zone))),
                           co2emis(power_plant, heat_regio) * (
                          (v_production_energy.l(time, exist_plant)-v_cap_onl.l(time, exist_plant))*min_load_fct(power_plant,heat_regio)/(1-min_load_fct(power_plant,heat_regio))
                          +
                          v_production_energy.l(time, exist_plant)
                          )
                          +
                           co2emis_min(power_plant, heat_regio) * (v_cap_onl.l(time, exist_plant)-v_production_energy.l(time, exist_plant))*min_load_fct(power_plant,heat_regio)/(1-min_load_fct(power_plant,heat_regio))
                          )
                          +
                          sum(exist_plant(power_plant, heat_regio)$(power_plant_type(power_plant,'IGEXTRACTION') and (min_load_fct(power_plant,heat_regio)=1) and (heatregio_in_zone(heat_regio,zone))),
                           co2emis(power_plant, heat_regio) * v_production_energy.l(time, exist_plant)
                          )
                          +
                          sum(exist_plant(power_plant, heat_regio)$(power_plant_type(power_plant,'IGHEATBOILER') and (not power_plant_type(power_plant,'IGHEATPUMP')) and (heatregio_in_zone(heat_regio,zone))),
                          co2emis(power_plant, heat_regio) * v_production.l(time, exist_plant,'heat')
*---------------------------- For V2G (MB) --------------------------------------------
                          )
                  )
      );

* calculation of total electrictiy and heat production in a region per time step and year
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed, annual values weighted with freq_time
      out_production(simyear,time, power_plant, zone, product)= sum(heat_regio$heatregio_in_zone(heat_regio, zone), v_production.l(time, power_plant, heat_regio, product));

      out_production_y(simyear, power_plant, zone, product) = sum((time)$t_model(time), freq_time(time) * 
                                                                sum(heat_regio$heatregio_in_zone(heat_regio, zone), v_production.l(time, power_plant, heat_regio, product)));

*        calculation of total online capacity in a region
                out_cap_onl(simyear, time, exist_plant) = v_cap_onl.l(time, exist_plant);
*---------------------------- For V2G (MB) --------------------------------------------

*        calculation of prices as marginal cost of co2 bound
      out_co2_price(simyear) = eq_co2_bound.m;
      out_co2_price2(simyear) = eq_co2_bound2.m;

*               startup capacity
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed; new outputs out_spill_y and out_spill_cost (spilled water in MWh and its penalty costs)
      out_cap_startup(simyear, time, time1, exist_plant) = v_cap_startup.l(time, time1, exist_plant);

      val_spill(simyear, time,"spill1", exist_plant) = v_spill_ror.l(time, exist_plant);
      val_spill(simyear, time,"spill2", exist_plant) = v_spill_ror2.l(time, exist_plant);

      out_spill_y(simyear, exist_plant) = sum(time$t_model(time), spill_w(time) * (v_spill_ror.l(time, exist_plant) + v_spill_ror2.l(time, exist_plant)));
      out_spill_cost(simyear) = spill_pen * sum(exist_plant, out_spill_y(simyear, exist_plant));

      out_total_cost_reg(simyear, exist_plant) = sum(time$t_model(time), freq_time(time) * (out_var_cost_opr(simyear,time,exist_plant) + out_var_cost_startup(simyear,time,exist_plant))) + spill_pen * out_spill_y(simyear, exist_plant) + out_fix_cost_irr(simyear,exist_plant) + out_fix_cost_sunk(simyear,exist_plant) + out_fix_cost_rev(simyear,exist_plant)
*---------------------------- For V2G (MB) --------------------------------------------
      ;

      out_cap_new(simyear, power_plant, zone)=
      sum(heat_regio$heatregio_in_zone(heat_regio, zone), v_cap_new.l(power_plant, heat_regio));

      out_cap(simyear, power_plant, zone)=
      sum(heat_regio$heatregio_in_zone(heat_regio, zone), v_cap.l(power_plant, heat_regio));

      cap_exist(simyear, power_plant, zone)=
      sum(heat_regio$heatregio_in_zone(heat_regio, zone), cap_ref(power_plant, heat_regio) + cap_n_sunk(power_plant, heat_regio)$inv_plant_regio2(power_plant,heat_regio));

*     write out transport information
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed, annual values weighted with freq_time; demand only for the model hours
        out_transpo(simyear, time, zone, zzone) =  v_transpo.l(time, zone, zzone)$exist_line_CF(zone, zzone);

*     yearly transport information
        out_transpo_y(simyear, zone, zzone) = sum((time)$t_model(time), freq_time(time) * v_transpo.l(time, zone, zzone)$exist_line_CF(zone, zzone));

*     write out h2 transport information
        out_transpo_h2(simyear, time, zone, zzone) =  v_transpo_h2.l(time, zone, zzone)$exist_line_CF_h2(zone, zzone);

*     yearly h2 transport information
        out_transpo_h2_y(simyear, zone, zzone) = sum((time)$t_model(time), freq_time(time) * v_transpo_h2.l(time, zone, zzone)$exist_line_CF_h2(zone, zzone));

*      remember all pumping information per zone for gdx output use
       out_v_pump(simyear, time, power_plant, zone)=
       sum(heat_regio$heatregio_in_zone(heat_regio, zone), v_pump.l(time, power_plant, heat_regio) );

       out_v_pump_y(simyear, power_plant, zone) = sum((time)$t_model(time), freq_time(time) * 
       sum(heat_regio$heatregio_in_zone(heat_regio, zone), v_pump.l(time, power_plant, heat_regio)));

       out_v_pump_reserve(simyear, time, power_plant, zone)=
       sum(heat_regio$heatregio_in_zone(heat_regio, zone), v_pump_standing_neg.l(time, power_plant, heat_regio));

*       remember curtailment
        out_v_cur(simyear, time, power_plant, zone) =
        sum(heat_regio$heatregio_in_zone(heat_regio, zone), v_curtailment.l(time, power_plant, heat_regio));

        out_v_cur_y(simyear, power_plant, zone) = sum((time)$t_model(time), freq_time(time) * 
        sum(heat_regio$heatregio_in_zone(heat_regio, zone), v_curtailment.l(time, power_plant, heat_regio)));

        out_cur_cost(simyear) = v_cur_cost.l;

*       remember demand
        out_demand(simyear, time, zone, product)$t_model(time) = demand(time,zone, product) + demand_emob_fix(time, zone, product);
        out_demand(simyear, time, zone, 'heat')$t_model(time) = sum(heat_regio$heatregio_in_zone(heat_regio, zone), demand(time, heat_regio, 'heat'));

*       remember yearly demand
        out_demand_y(simyear, zone, product) = sum(time$t_model(time), freq_time(time) * (demand(time, zone, product) + demand_emob_fix(time, zone, product)));
        out_demand_y(simyear, zone, 'electricity') = sum(time$t_model(time), freq_time(time) * (demand(time, zone, 'electricity') + demand_emob_fix(time, zone, 'electricity')))
                                        + sum((time)$t_model(time), freq_time(time) * 
                                          sum(exist_plant(power_plant, heat_regio)$heatregio_in_zone(heat_regio, zone), v_pump.l(time, power_plant, heat_regio)))
                                        + sum((time)$t_model(time), freq_time(time) * 
                                          sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio, zone) AND power_plant_type(power_plant,'IGHEATPUMP')), v_production.l(time, power_plant, heat_regio, 'electricity')));

        out_demand_y(simyear, zone, 'h2') = sum(t_model, freq_time(t_model) * demand(t_model, zone, 'h2'))
                               + sum((time)$t_model(time), freq_time(time) * 
                                sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio, zone) AND fuel(power_plant, 'HYDROGEN')),
                                v_production.l(time, exist_plant, 'electricity') / eff_plant(power_plant, heat_regio)))
                                + sum((time)$t_model(time), freq_time(time) * 
                                sum(exist_plant(power_plant, heat_regio)$(heatregio_in_zone(heat_regio, zone) AND power_plant_type(power_plant,'IGHEATBOILER') AND fuel(power_plant, 'HYDROGEN')),
                                v_production.l(time, exist_plant, 'heat') / eff_plant(power_plant, heat_regio)));

        out_demand_y(simyear, zone, 'heat') = sum(time$t_model(time), freq_time(time) * sum(heat_regio$heatregio_in_zone(heat_regio, zone), demand(time, heat_regio, 'heat')));
*---------------------------- For V2G (MB) --------------------------------------------

*       remember h2 imports
        out_h2_import_costs(simyear) = v_h2_cost.l;

$ifi '%h2_yearly%' == Yes        out_v_import_h2_y(simyear, zone) = v_import_h2.l(zone);
*---------------------------- For V2G (MB) --------------------------------------------
* hourly model: index node removed
$ifi NOT '%h2_yearly%' == Yes    out_v_import_h2(simyear, time, zone) = v_import_h2.l(time, zone);
$ifi NOT '%h2_yearly%' == Yes    out_v_import_h2_y(simyear, zone) = sum((time)$t_model(time), freq_time(time) *
$ifi NOT '%h2_yearly%' == Yes    v_import_h2.l(time, zone));

*       estimated fill level
        out_fill_level_h_exp(simyear, time, exist_plant) = (v_fill_level_h.l(time, exist_plant))$t_model(time);
*---------------------------- For V2G (MB) --------------------------------------------

        out_demand_max(simyear, bregio, product) = v_demand_max.l(bregio,product);

*---------------------------- For V2G (MB) --------------------------------------------
*Export routine for transmission congestion costs: aggregates shadow values of eq_transpo_CF over all model hours
*(the marginals already contain the weights freq_time, so the sum is the annual value)
out_trans_shadow(simyear, zone, zzone)$exist_line_CF(zone, zzone) =
    sum((time)$t_model(time),
        eq_transpo_CF.m(time,zone,zzone));
*---------------------------- For V2G (MB) --------------------------------------------

*------------------------ Writing modelling results in GDX file ----------------
          
        execute_unload "%PATH_OUT%\GDX\E2M2s_simyear.gdx";
    
*---------------------------------------------------------------------------------------------------------------------------------------
*------------------------- Reset variable of new capacity ------------------------------------------------------------------------------
*---------------------------------------------------------------------------------------------------------------------------------------

        v_cap_new.l(power_plant, heat_regio)=0;

*---------------------------------------------------------------------------------------------------------------------------------------
);
*---------------------------------------------------------------------------------------------------------------------------------------
*------------End of simyear loop -> start new loop over next simyear--------------------------------------------------------------------
*---------------------------------------------------------------------------------------------------------------------------------------