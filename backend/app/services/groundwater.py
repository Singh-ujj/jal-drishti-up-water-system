"""
SECTION 9 METHODOLOGY — STEP 3: Groundwater Assessment
===========================================================
A. Groundwater Level Analysis: pre-monsoon, post-monsoon, fluctuation maps
B. Groundwater Recharge Estimation: Water Table Fluctuation (WTF) Method
       R = Sy x dh x A
C. Groundwater Availability: GWA = Recharge - Extraction
       Components: Dynamic groundwater resource, Static groundwater reserve
"""


# Specific yield (Sy) by aquifer/zone type — standard hydrogeology reference ranges.
# Alluvial (Gangetic Plain): sandy/silty alluvium, higher Sy (better storage release)
# Bundelkhand (hard rock/granite-gneiss): fractured rock, much lower Sy
SPECIFIC_YIELD_BY_ZONE = {
    "gangetic_plain": 0.15,      # typical alluvial aquifer Sy
    "western_belt": 0.14,        # alluvial but more compacted from heavy pumping history
    "bundelkhand": 0.03,         # hard rock fractured aquifer, much lower storage
    "terai": 0.18,               # coarse alluvium near Himalayan foothills, high Sy
}


def get_specific_yield(zone: str) -> float:
    return SPECIFIC_YIELD_BY_ZONE.get(zone, 0.12)


def groundwater_level_analysis(
    pre_monsoon_level_m: float,
    post_monsoon_level_m: float,
) -> dict:
    """
    Section 9 Step 3A. Depth values are typically reported as 'metres below
    ground level' (mbgl) — a SMALLER number means water is closer to the
    surface (healthier). Fluctuation = pre-monsoon minus post-monsoon depth;
    a POSITIVE fluctuation means the water table rose after monsoon recharge
    (good), negative means it fell further (concerning).
    """
    fluctuation_m = pre_monsoon_level_m - post_monsoon_level_m
    if fluctuation_m > 0:
        trend = "Rising (recharge exceeded depletion this cycle)"
    elif fluctuation_m < 0:
        trend = "Declining (depletion exceeded recharge this cycle)"
    else:
        trend = "Stable"

    return {
        "pre_monsoon_level_mbgl": round(pre_monsoon_level_m, 2),
        "post_monsoon_level_mbgl": round(post_monsoon_level_m, 2),
        "fluctuation_m": round(fluctuation_m, 2),
        "trend": trend,
    }


def wtf_recharge(specific_yield: float, water_level_rise_m: float, area_km2: float) -> dict:
    """
    Section 9 Step 3B, exact formula from document — Water Table Fluctuation method:
        R = Sy x dh x A
    Sy: specific yield (dimensionless, 0-1)
    dh: water level rise (m) during the recharge period (typically monsoon)
    A:  area (km^2), converted to m^2 for volume calc, result expressed in MCM.
    """
    if not (0 < specific_yield <= 1):
        raise ValueError("Specific yield must be between 0 and 1")

    area_m2 = area_km2 * 1_000_000
    recharge_m3 = specific_yield * water_level_rise_m * area_m2
    recharge_MCM = recharge_m3 / 1_000_000

    return {
        "specific_yield_Sy": specific_yield,
        "water_level_rise_delta_h_m": round(water_level_rise_m, 3),
        "area_km2": area_km2,
        "recharge_R_m3": round(recharge_m3, 1),
        "recharge_R_MCM": round(recharge_MCM, 4),
    }


def groundwater_availability(recharge_MCM: float, extraction_MCM: float) -> dict:
    """
    Section 9 Step 3C, exact formula from document:
        GWA = Recharge - Extraction
    Components noted in document: dynamic groundwater resource (annually
    renewable, what we compute here) vs static groundwater reserve (the
    deep, non-renewable buffer — tracked separately as "reserve_MCM" input
    when available, used by the 100-year depletion projection feature).
    """
    gwa = recharge_MCM - extraction_MCM
    stage_of_extraction_pct = (extraction_MCM / recharge_MCM * 100) if recharge_MCM > 0 else float("inf")

    if stage_of_extraction_pct < 70:
        status = "Safe"
    elif stage_of_extraction_pct < 90:
        status = "Semi-Critical"
    elif stage_of_extraction_pct <= 100:
        status = "Critical"
    else:
        status = "Over-Exploited"

    return {
        "recharge_MCM": round(recharge_MCM, 4),
        "extraction_MCM": round(extraction_MCM, 4),
        "groundwater_availability_GWA_MCM": round(gwa, 4),
        "stage_of_extraction_pct": round(stage_of_extraction_pct, 1) if stage_of_extraction_pct != float("inf") else None,
        "groundwater_status": status,
    }


def years_to_depletion(static_reserve_MCM: float, gwa_MCM: float) -> dict:
    """
    Additional feature support: projects years remaining at current net
    depletion rate. Only meaningful when GWA is negative (net depletion).
    If GWA >= 0, the aquifer is not depleting under current conditions.
    """
    if gwa_MCM >= 0:
        return {
            "depleting": False,
            "years_remaining": None,
            "message": "Groundwater is in surplus or balance at current extraction/recharge rates; no depletion countdown applies.",
        }
    annual_depletion = abs(gwa_MCM)
    years = static_reserve_MCM / annual_depletion if annual_depletion > 0 else float("inf")
    return {
        "depleting": True,
        "annual_net_depletion_MCM": round(annual_depletion, 4),
        "static_reserve_MCM": round(static_reserve_MCM, 2),
        "years_remaining": round(years, 1) if years != float("inf") else None,
        "message": f"At current rates, usable groundwater reserve is projected to be exhausted in approximately {round(years, 1)} years." if years != float("inf") else "Depletion rate too small to project meaningfully.",
    }
