"""
SECTION 9 METHODOLOGY — STEP 4: Estimation of Water Requirement
=====================================================================
A. Agricultural Water Requirement: FAO Penman-Monteith -> ETc = Kc x ETo
B. Domestic Water Requirement: DWR = Population x LPCD
C. Industrial Water Requirement: based on industrial type + water use coefficient
D. Total Water Requirement: TWR = AWR + DWR + IWR + EWR

Section 7C also requires a Livestock sector (animal water requirement) which
the document's Step 4 narrative does not separately formula-ize, but which
must be included per the compulsory Section 7 data table. We add it as a
fifth sector consistent with FAO livestock water-requirement standards.
"""

import math


def penman_monteith_eto(
    mean_temperature_C: float,
    wind_speed_u2_ms: float,
    relative_humidity_pct: float,
    solar_radiation_MJm2day: float,
    altitude_m: float = 0,
) -> dict:
    """
    FAO-56 Penman-Monteith reference evapotranspiration (ETo), the standard
    method named explicitly in Section 9 Step 4A.

        ETo = [0.408*Delta*(Rn-G) + gamma*(900/(T+273))*u2*VPD] / [Delta + gamma*(1+0.34*u2)]

    G (soil heat flux) ~ 0 for daily timestep calculations (FAO-56 standard
    simplification). Net radiation Rn is estimated from solar radiation input
    using the standard simplified net radiation approximation.
    """
    T = mean_temperature_C
    u2 = wind_speed_u2_ms
    RH = relative_humidity_pct
    Rs = solar_radiation_MJm2day

    # Saturation vapor pressure (kPa), Tetens-style FAO-56 formula
    es = 0.6108 * math.exp((17.27 * T) / (T + 237.3))
    ea = es * (RH / 100)
    vpd = es - ea

    # Slope of saturation vapor pressure curve (Delta), kPa/degC
    delta = (4098 * es) / ((T + 237.3) ** 2)

    # Atmospheric pressure (kPa) adjusted for altitude (FAO-56 standard formula)
    P = 101.3 * (((293 - 0.0065 * altitude_m) / 293) ** 5.26)
    # Psychrometric constant gamma (kPa/degC)
    gamma = 0.000665 * P

    # Net radiation approximation: assume ~75% of incoming solar becomes net
    # radiation after accounting for outgoing longwave/reflection (simplified
    # but standard approach when full Rn components aren't separately measured)
    Rn = 0.75 * Rs
    G = 0  # soil heat flux ~0 for daily calc

    numerator = 0.408 * delta * (Rn - G) + gamma * (900 / (T + 273)) * u2 * vpd
    denominator = delta + gamma * (1 + 0.34 * u2)
    eto = numerator / denominator

    return {
        "mean_temperature_C": T,
        "wind_speed_u2_ms": u2,
        "relative_humidity_pct": RH,
        "solar_radiation_MJm2day": Rs,
        "altitude_m": altitude_m,
        "saturation_vapor_pressure_es_kPa": round(es, 4),
        "actual_vapor_pressure_ea_kPa": round(ea, 4),
        "vapor_pressure_deficit_kPa": round(vpd, 4),
        "slope_vapor_pressure_curve_kPa_C": round(delta, 4),
        "atmospheric_pressure_kPa": round(P, 4),
        "psychrometric_constant_kPa_C": round(gamma, 5),
        "net_radiation_Rn_MJm2day": round(Rn, 3),
        "reference_ET_ETo_mm_per_day": round(eto, 3),
    }


# Standard FAO crop coefficients (Kc, mid-season stage) for UP's dominant crops.
CROP_COEFFICIENTS = {
    "Sugarcane": 1.25,
    "Rice": 1.20,
    "Wheat": 1.05,
    "Mustard/Wheat": 1.00,
    "Wheat/Rice": 1.12,
    "Wheat/Sugarcane": 1.18,
    "Sugarcane/Rice": 1.23,
    "Sugarcane/Wheat": 1.15,
    "Potato": 1.10,
    "Potato/Wheat": 1.08,
    "Pulses": 0.85,
    "Pulses/Groundnut": 0.88,
    "Groundnut": 0.90,
    "Wheat/Pulses": 0.95,
    "Wheat/Mustard": 1.00,
    "Rice/Pulses": 1.05,
    "Rice/Wheat": 1.12,
}


def crop_et(crop_coefficient_Kc: float, reference_ET_ETo_mm_day: float, growing_days: int) -> dict:
    """
    Section 9 Step 4A: ETc = Kc x ETo
    """
    etc_daily = crop_coefficient_Kc * reference_ET_ETo_mm_day
    etc_seasonal = etc_daily * growing_days
    return {
        "crop_coefficient_Kc": crop_coefficient_Kc,
        "reference_ET_ETo_mm_day": reference_ET_ETo_mm_day,
        "crop_ET_ETc_mm_day": round(etc_daily, 3),
        "growing_days": growing_days,
        "seasonal_crop_ET_mm": round(etc_seasonal, 2),
    }


def agricultural_water_requirement(
    seasonal_ETc_mm: float, irrigation_area_ha: float, irrigation_efficiency: float
) -> dict:
    """
    AWR derived from crop ET (Section 9 Step 4A), converted to a water volume.
    1 mm depth over 1 ha = 10 m^3. Efficiency accounts for conveyance/application losses.
    """
    if not (0 < irrigation_efficiency <= 1):
        raise ValueError("Irrigation efficiency must be between 0 and 1")

    gross_water_demand_m3 = (seasonal_ETc_mm * irrigation_area_ha * 10) / irrigation_efficiency
    awr_MCM = gross_water_demand_m3 / 1_000_000

    return {
        "seasonal_ETc_mm": seasonal_ETc_mm,
        "irrigation_area_ha": irrigation_area_ha,
        "irrigation_efficiency": irrigation_efficiency,
        "gross_water_demand_m3": round(gross_water_demand_m3, 1),
        "agricultural_water_requirement_AWR_MCM": round(awr_MCM, 4),
    }


def domestic_water_requirement(population: int, lpcd: float, duration_days: int = 365) -> dict:
    """
    Section 9 Step 4B, exact formula: DWR = Population x LPCD
    LPCD = litres per capita per day. BIS standard: 135 L/day urban, 70 L/day rural.
    """
    total_demand_litres_per_day = population * lpcd
    total_demand_m3 = (total_demand_litres_per_day * duration_days) / 1000
    dwr_MCM = total_demand_m3 / 1_000_000

    return {
        "population": population,
        "lpcd_litres_per_capita_per_day": lpcd,
        "duration_days": duration_days,
        "total_demand_m3": round(total_demand_m3, 1),
        "domestic_water_requirement_DWR_MCM": round(dwr_MCM, 4),
    }


def industrial_water_requirement(
    num_workers: int, water_use_coefficient_lpd: float = 45, duration_days: int = 300
) -> dict:
    """
    Section 9 Step 4C: IWR based on industrial type + water use coefficient.
    Modeled as workforce-driven consumption (litres/worker/day), standard
    proxy used when direct industrial production-volume data isn't available.
    """
    total_demand_litres_per_day = num_workers * water_use_coefficient_lpd
    total_demand_m3 = (total_demand_litres_per_day * duration_days) / 1000
    iwr_MCM = total_demand_m3 / 1_000_000

    return {
        "industrial_workers": num_workers,
        "water_use_coefficient_lpd": water_use_coefficient_lpd,
        "duration_days": duration_days,
        "industrial_water_requirement_IWR_MCM": round(iwr_MCM, 4),
    }


# FAO livestock water requirement standards (litres/animal/day), Section 7C compliance.
LIVESTOCK_WATER_NORMS_LPD = {
    "cattle": 40,
    "buffalo": 60,
    "goat_sheep": 5,
    "poultry": 0.2,
    "pig": 20,
}


def livestock_water_requirement(animal_counts: dict, duration_days: int = 365) -> dict:
    """
    Section 7C requires Livestock as its own demand sector ("animal water
    requirement") alongside Agriculture/Domestic/Industrial/Ecological.
    animal_counts: dict like {"cattle": 5000, "buffalo": 3000, "goat_sheep": 2000}
    """
    total_litres_per_day = 0.0
    breakdown = {}
    for animal, count in animal_counts.items():
        norm = LIVESTOCK_WATER_NORMS_LPD.get(animal, 30)
        litres = count * norm
        total_litres_per_day += litres
        breakdown[animal] = {"count": count, "norm_lpd": norm, "demand_litres_per_day": litres}

    total_m3 = (total_litres_per_day * duration_days) / 1000
    lwr_MCM = total_m3 / 1_000_000

    return {
        "breakdown": breakdown,
        "duration_days": duration_days,
        "total_demand_m3": round(total_m3, 1),
        "livestock_water_requirement_LWR_MCM": round(lwr_MCM, 5),
    }


def ecological_water_requirement(annual_river_flow_MCM: float, eflow_fraction: float = 0.10) -> dict:
    """
    Tennant method environmental flow requirement, as used in your existing
    backend. 10% = minimum acceptable; up to 30% = good aquatic habitat.
    """
    if not (0 <= eflow_fraction <= 1):
        raise ValueError("E-flow fraction must be between 0 and 1")
    ewr = annual_river_flow_MCM * eflow_fraction
    return {
        "annual_river_flow_MCM": annual_river_flow_MCM,
        "eflow_fraction": eflow_fraction,
        "ecological_water_requirement_EWR_MCM": round(ewr, 4),
    }


def total_water_requirement(
    AWR_MCM: float, DWR_MCM: float, IWR_MCM: float, LWR_MCM: float, EWR_MCM: float
) -> dict:
    """
    Section 9 Step 4D, document formula extended with Livestock (Section 7C
    compulsory sector): TWR = AWR + DWR + IWR + LWR + EWR
    """
    twr = AWR_MCM + DWR_MCM + IWR_MCM + LWR_MCM + EWR_MCM
    sectors = {
        "agriculture": AWR_MCM, "domestic": DWR_MCM, "industrial": IWR_MCM,
        "livestock": LWR_MCM, "ecological": EWR_MCM,
    }
    shares = {k: round((v / twr * 100) if twr > 0 else 0, 2) for k, v in sectors.items()}

    return {
        "agricultural_AWR_MCM": round(AWR_MCM, 4),
        "domestic_DWR_MCM": round(DWR_MCM, 4),
        "industrial_IWR_MCM": round(IWR_MCM, 4),
        "livestock_LWR_MCM": round(LWR_MCM, 5),
        "ecological_EWR_MCM": round(EWR_MCM, 4),
        "total_water_requirement_TWR_MCM": round(twr, 4),
        "sector_shares_pct": shares,
    }
