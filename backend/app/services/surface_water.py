"""
SECTION 9 METHODOLOGY — STEP 2: Surface Water Assessment
============================================================
A. Rainfall Analysis: annual/seasonal rainfall, variability
B. Runoff Estimation: SCS-CN method, Q = (P - 0.2S)^2 / (P + 0.8S)
C. Surface Water Availability: SWA = RF + RS + WS + PS

CN (Curve Number) is derived from Soil + LULC per the document. Since live
NBSS&LUP and Bhuvan LULC programmatic access is restricted (see project research
notes), CN is computed here using a documented lookup-table approach driven by
our zone classification (Section 6) + dominant land use pattern — the same
logic SWAT itself uses internally (CN tables keyed by hydrologic soil group +
land cover), rather than an arbitrary guess.
"""

import math


# Standard SCS-CN lookup logic (USDA-NRCS hydrologic soil group x land cover table).
# Hydrologic Soil Groups: A (sandy, high infiltration) -> D (clay, low infiltration)
# UP's Gangetic alluvial plain is predominantly soil group B/C; Bundelkhand hard-rock
# terrain behaves more like group C/D due to shallow soil over bedrock.
CN_TABLE = {
    # (land_cover, hydrologic_soil_group): CN value (average moisture condition II)
    ("cropland_irrigated", "B"): 78,
    ("cropland_irrigated", "C"): 85,
    ("cropland_rainfed", "B"): 70,
    ("cropland_rainfed", "C"): 79,
    ("built_up", "B"): 85,
    ("built_up", "C"): 90,
    ("forest", "B"): 55,
    ("forest", "C"): 70,
    ("fallow_barren", "B"): 76,
    ("fallow_barren", "C"): 84,
    ("water_wetland", "B"): 0,    # no runoff generated from open water itself
    ("water_wetland", "C"): 0,
}


def estimate_hydrologic_soil_group(zone: str) -> str:
    """
    Maps our Section 6 geological zone classification to a hydrologic soil group.
    Gangetic alluvial plain -> Group B (moderate infiltration, deep alluvium)
    Bundelkhand hard rock    -> Group C (shallow soil over bedrock, slower infiltration)
    Terai (foothill, fine silty soil, high water table) -> Group C
    """
    mapping = {
        "gangetic_plain": "B",
        "western_belt": "B",
        "bundelkhand": "C",
        "terai": "C",
    }
    return mapping.get(zone, "B")


def estimate_curve_number(zone: str, land_cover: str = "cropland_irrigated") -> float:
    """
    Derives CN from zone (-> soil group) + land cover, per Section 9 Step 2B
    instruction: "CN values derived from Soil + LULC".
    """
    hsg = estimate_hydrologic_soil_group(zone)
    return CN_TABLE.get((land_cover, hsg), 75)  # 75 = reasonable cropland default


def scs_cn_runoff(rainfall_mm: float, curve_number: float) -> dict:
    """
    SCS-CN Method (Section 9 Step 2B, exact formula from the document):
        Q = (P - 0.2S)^2 / (P + 0.8S)
        S = (25400 / CN) - 254
    Q = 0 when P <= 0.2S (no runoff below initial abstraction threshold).
    """
    if curve_number <= 0 or curve_number > 100:
        raise ValueError("Curve number must be between 1 and 100")

    S = (25400 / curve_number) - 254
    Ia = 0.2 * S  # initial abstraction

    if rainfall_mm <= Ia:
        Q = 0.0
        note = "No runoff generated: rainfall below initial abstraction threshold."
    else:
        Q = ((rainfall_mm - Ia) ** 2) / (rainfall_mm + 0.8 * S)
        note = "Runoff estimated via SCS-CN method (USDA-NRCS)."

    return {
        "rainfall_P_mm": round(rainfall_mm, 2),
        "curve_number_CN": curve_number,
        "potential_retention_S_mm": round(S, 2),
        "initial_abstraction_Ia_mm": round(Ia, 2),
        "runoff_Q_mm": round(Q, 3),
        "note": note,
    }


def rainfall_analysis(monthly_rainfall_mm: list[float]) -> dict:
    """
    Section 9 Step 2A: Annual rainfall, seasonal rainfall, rainfall variability.
    monthly_rainfall_mm: list of 12 values (Jan..Dec), in mm.
    Monsoon season for UP = June-September (indices 5-8, 0-indexed).
    """
    if len(monthly_rainfall_mm) != 12:
        raise ValueError("Expected 12 monthly rainfall values")

    annual = sum(monthly_rainfall_mm)
    monsoon = sum(monthly_rainfall_mm[5:9])  # Jun, Jul, Aug, Sep
    non_monsoon = annual - monsoon
    mean = annual / 12
    variance = sum((x - mean) ** 2 for x in monthly_rainfall_mm) / 12
    std_dev = math.sqrt(variance)
    cv_pct = (std_dev / mean * 100) if mean > 0 else 0  # coefficient of variation

    return {
        "annual_rainfall_mm": round(annual, 1),
        "monsoon_rainfall_mm": round(monsoon, 1),
        "non_monsoon_rainfall_mm": round(non_monsoon, 1),
        "monsoon_share_pct": round((monsoon / annual * 100) if annual > 0 else 0, 1),
        "monthly_mean_mm": round(mean, 1),
        "monthly_std_dev_mm": round(std_dev, 1),
        "coefficient_of_variation_pct": round(cv_pct, 1),
        "variability_class": (
            "High variability" if cv_pct > 30 else
            "Moderate variability" if cv_pct > 15 else
            "Low variability"
        ),
    }


def surface_water_availability(
    river_flow_MCM: float,
    reservoir_storage_MCM: float,
    wetland_storage_MCM: float,
    pond_storage_MCM: float,
) -> dict:
    """
    Section 9 Step 2C, exact formula from document:
        SWA = RF + RS + WS + PS
    """
    swa = river_flow_MCM + reservoir_storage_MCM + wetland_storage_MCM + pond_storage_MCM
    return {
        "river_flow_RF_MCM": round(river_flow_MCM, 3),
        "reservoir_storage_RS_MCM": round(reservoir_storage_MCM, 3),
        "wetland_storage_WS_MCM": round(wetland_storage_MCM, 3),
        "pond_storage_PS_MCM": round(pond_storage_MCM, 3),
        "surface_water_availability_SWA_MCM": round(swa, 3),
    }


def runoff_volume_MCM(runoff_mm: float, catchment_area_km2: float) -> float:
    """
    Converts SCS-CN runoff depth (mm) over a catchment area (km^2) into a
    volume in MCM, so it can feed into the river-flow component of SWA.
    1 mm over 1 km^2 = 1000 m^3 = 0.001 MCM
    """
    volume_MCM = runoff_mm * catchment_area_km2 * 0.001
    return round(volume_MCM, 4)
