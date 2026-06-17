"""
SECTION 9 METHODOLOGY — STEP 6: Net Water Requirement Analysis
=====================================================================
Net Water Balance:
    NWB = TWA - TWR
    NWB > 0 -> Water Surplus
    NWB < 0 -> Water Deficit

TWA (Total Water Availability) = SWA + GWA, combining Step 2 (surface) and
Step 3 (groundwater) outputs — this is the literal "integration" step that
the project title requires.
"""


def total_water_availability(SWA_MCM: float, GWA_MCM: float) -> dict:
    """TWA = SWA + GWA — the surface+groundwater integration point."""
    twa = SWA_MCM + GWA_MCM
    return {
        "surface_water_availability_SWA_MCM": round(SWA_MCM, 4),
        "groundwater_availability_GWA_MCM": round(GWA_MCM, 4),
        "total_water_availability_TWA_MCM": round(twa, 4),
    }


def net_water_balance(
    SWA_MCM: float,
    GWA_MCM: float,
    TWR_MCM: float,
    region_name: str = "Study Region",
    latitude: float = None,
    longitude: float = None,
) -> dict:
    """
    Section 9 Step 6, exact formula from document:
        NWB = TWA - TWR
        NWB > 0 -> Surplus, NWB < 0 -> Deficit
    """
    twa = SWA_MCM + GWA_MCM
    nwb = twa - TWR_MCM

    if nwb > 0:
        status = "SURPLUS"
        # Severity-tied recommendation (Section 5, Objective 6 compliance)
        if nwb > TWR_MCM * 0.5:
            recommendation = (
                f"{region_name} shows a strong water surplus. Prioritize this zone for "
                "groundwater recharge structures (check dams, percolation tanks) to bank "
                "the surplus for future deficit years, and consider it a candidate source "
                "region for inter-basin transfer to nearby deficit zones."
            )
        else:
            recommendation = (
                f"{region_name} is in surplus but with a modest margin. Maintain current "
                "extraction discipline; monitor seasonally as the margin could narrow under "
                "a below-average monsoon."
            )
    elif nwb < 0:
        status = "DEFICIT"
        deficit_severity = abs(nwb) / TWR_MCM if TWR_MCM > 0 else 1.0
        if deficit_severity > 0.5:
            recommendation = (
                f"{region_name} faces a severe water deficit (>50% of demand unmet by "
                "current availability). Immediate intervention required: mandatory crop "
                "diversification away from water-intensive crops, groundwater extraction "
                "regulation, and priority access to inter-basin/canal water transfer."
            )
        elif deficit_severity > 0.2:
            recommendation = (
                f"{region_name} shows a moderate deficit. Recommend phased crop rotation "
                "to reduce peak-season demand, expansion of micro-irrigation (drip/sprinkler) "
                "to cut agricultural withdrawal, and artificial recharge structures."
            )
        else:
            recommendation = (
                f"{region_name} shows a mild deficit. Targeted efficiency improvements "
                "(irrigation scheduling, reducing conveyance losses) may be sufficient to "
                "close the gap without major structural intervention."
            )
    else:
        status = "BALANCED"
        recommendation = (
            f"{region_name} is exactly at balance. Any reduction in rainfall or increase in "
            "demand will tip this region into deficit — treat as an early-warning zone for "
            "monitoring."
        )

    return {
        "region": region_name,
        "latitude": latitude,
        "longitude": longitude,
        "surface_water_availability_SWA_MCM": round(SWA_MCM, 4),
        "groundwater_availability_GWA_MCM": round(GWA_MCM, 4),
        "total_water_availability_TWA_MCM": round(twa, 4),
        "total_water_requirement_TWR_MCM": round(TWR_MCM, 4),
        "net_water_balance_NWB_MCM": round(nwb, 4),
        "water_status": status,
        "recommendation": recommendation,
    }
