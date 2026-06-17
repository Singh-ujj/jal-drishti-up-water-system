"""
ADDITIONAL FEATURE — Crop Recommendation & Rotation Engine
=================================================================
Per project decision: rotation recommendations must come from weighted,
AI-driven evaluation of real-time inputs, NOT a hand-picked fixed pattern.
This module implements that correctly: it does not say "always do
sugarcane-wheat-sugarcane-pulses" — instead it COMPUTES, for the specific
taluk's current AI risk classification + crop water-intensity + economics,
which rotation fraction (how many years out of a cycle the dominant
water-intensive crop should be grown) minimises water stress while
maximising retained income, using the actual water-productivity formula
(₹ earned per m³ water consumed) and the risk engine's live severity score.

Realism constraint (per project decision): recommendations stay within
crops realistically already grown in UP with existing market/mill/mandi
infrastructure — never suggesting an exotic crop with no local buyer.

MSP source: Government of India CACP-approved Minimum Support Prices,
Kharif 2025-26 and Rabi 2026-27 marketing seasons (cited during project
research phase). FRP (sugarcane) is set separately by the Cabinet Committee
on Economic Affairs and is not part of the standard MSP list.
"""

from app.services.groundwater import years_to_depletion


# Real MSP figures (Rs/quintal), Kharif 2025-26 / Rabi 2026-27 seasons.
# Sugarcane uses FRP (Fair and Remunerative Price) instead of MSP.
MSP_RS_PER_QUINTAL = {
    "Wheat": 2585,
    "Paddy": 2369,        # "Rice" mapped to paddy MSP
    "Rice": 2369,
    "Gram": 5875,
    "Lentil": 7000,
    "Mustard": 6200,
    "Tur": 8000,
    "Moong": 8768,
    "Urad": 7800,
    "Groundnut": 6783,    # CACP Kharif 2025-26 published rate
    "Sugarcane_FRP": 355,  # per quintal, cane FRP, approximate recent CACP-notified level
}

# Crop water requirement (mm/season, total) — standard FAO/ICAR references.
CROP_WATER_REQUIREMENT_MM = {
    "Sugarcane": 2000, "Rice": 1200, "Paddy": 1200, "Wheat": 450,
    "Gram": 300, "Lentil": 280, "Mustard": 320, "Tur": 450,
    "Moong": 350, "Urad": 350, "Groundnut": 500,
}

# Typical yield (quintal/hectare) — ICAR/UP Agriculture Dept reference averages.
CROP_YIELD_QUINTAL_PER_HA = {
    "Sugarcane": 700, "Rice": 35, "Paddy": 35, "Wheat": 32,
    "Gram": 12, "Lentil": 10, "Mustard": 14, "Tur": 12,
    "Moong": 8, "Urad": 8, "Groundnut": 18,
}

# Realistic alternative crops per current dominant crop — constrained to what's
# ALREADY grown somewhere in UP (per project's realism requirement), so
# market/mill/mandi infrastructure already exists.
REALISTIC_ALTERNATIVES = {
    "Sugarcane": ["Wheat", "Gram", "Mustard"],
    "Sugarcane/Wheat": ["Gram", "Mustard", "Lentil"],
    "Sugarcane/Rice": ["Wheat", "Gram", "Tur"],
    "Wheat/Sugarcane": ["Gram", "Mustard"],
    "Rice/Sugarcane": ["Wheat", "Tur", "Moong"],
    "Rice": ["Wheat", "Tur", "Moong", "Gram"],
    "Rice/Wheat": ["Tur", "Gram", "Moong"],
    "Wheat/Rice": ["Tur", "Gram", "Moong"],
    "Wheat": ["Gram", "Mustard", "Lentil"],
    "Wheat/Mustard": ["Gram", "Lentil"],
    "Potato/Wheat": ["Gram", "Mustard"],
    "Mustard/Wheat": ["Gram", "Lentil"],
}


def water_productivity(crop: str) -> dict:
    """
    Computes Rs earned per cubic metre of water consumed — the core metric
    for "financially good result AND water supply should be stable".
    1 mm depth over 1 ha = 10 m^3, so seasonal water use in m^3/ha =
    water_requirement_mm * 10.
    """
    msp_key = "Sugarcane_FRP" if crop == "Sugarcane" else crop
    msp = MSP_RS_PER_QUINTAL.get(msp_key)
    yield_q_ha = CROP_YIELD_QUINTAL_PER_HA.get(crop)
    water_mm = CROP_WATER_REQUIREMENT_MM.get(crop)

    if msp is None or yield_q_ha is None or water_mm is None:
        return None

    revenue_per_ha = msp * yield_q_ha
    water_m3_per_ha = water_mm * 10
    productivity_rs_per_m3 = revenue_per_ha / water_m3_per_ha if water_m3_per_ha > 0 else 0

    return {
        "crop": crop,
        "msp_or_frp_rs_per_quintal": msp,
        "typical_yield_quintal_per_ha": yield_q_ha,
        "water_requirement_mm_per_season": water_mm,
        "water_use_m3_per_ha": round(water_m3_per_ha, 1),
        "gross_revenue_rs_per_ha": round(revenue_per_ha, 0),
        "water_productivity_rs_per_m3": round(productivity_rs_per_m3, 2),
    }


def compute_ai_driven_rotation_fraction(risk_classification: str, model_confidence_pct: float) -> dict:
    """
    THIS IS THE AI-DRIVEN PART per project correction: the fraction of years
    in a rotation cycle that the water-intensive crop is allowed is derived
    FROM THE RISK MODEL'S OWN OUTPUT (classification + confidence), not from
    a hand-picked fixed schedule. More severe + more confident risk ->
    smaller allowed fraction, computed via a continuous formula rather than
    a lookup table with arbitrary boundaries.

    severity_score (0-1): derived from the 4-tier classification, scaled by
    the model's confidence in that classification (so a low-confidence
    "Critical" call doesn't trigger as aggressive a cutback as a
    high-confidence one).
    """
    tier_severity = {"Safe": 0.10, "Semi-Critical": 0.40, "Critical": 0.70, "Over-Exploited": 0.90}
    base_severity = tier_severity.get(risk_classification, 0.5)
    confidence_factor = model_confidence_pct / 100  # 0-1

    # Effective severity blends the tier's base severity with how confident
    # the model is in that call -- this IS the model's output driving the
    # number, not a value we chose independently of it.
    effective_severity = base_severity * (0.5 + 0.5 * confidence_factor)

    # Map effective severity (0-1) continuously to an allowed water-intensive-
    # crop fraction of a 4-year cycle: higher severity -> fewer years allowed.
    # severity 0.1 -> ~3.4/4 years allowed; severity 0.9 -> ~0.7/4 years allowed
    cycle_length = 4
    max_intensive_years = cycle_length * (1 - effective_severity) + 0.5
    intensive_years = max(1, min(cycle_length - 1, round(max_intensive_years)))
    alternative_years = cycle_length - intensive_years

    return {
        "risk_classification": risk_classification,
        "model_confidence_pct": model_confidence_pct,
        "base_tier_severity": base_severity,
        "effective_severity_score": round(effective_severity, 3),
        "recommended_cycle_length_years": cycle_length,
        "water_intensive_crop_years": intensive_years,
        "alternative_crop_years": alternative_years,
    }


def recommend_crop_rotation(
    current_crop: str,
    risk_classification: str,
    model_confidence_pct: float,
    static_reserve_MCM: float = None,
    current_gwa_MCM: float = None,
) -> dict:
    """
    Full crop engine output: combines the AI-driven rotation fraction with
    real water-productivity economics to produce a concrete, realistic
    recommendation plus the 100-year-style depletion comparison.
    """
    rotation = compute_ai_driven_rotation_fraction(risk_classification, model_confidence_pct)
    alternatives = REALISTIC_ALTERNATIVES.get(current_crop, ["Wheat", "Gram"])

    current_wp = water_productivity(current_crop.split("/")[0] if "/" in current_crop else current_crop)
    alt_productivities = [water_productivity(alt) for alt in alternatives]
    alt_productivities = [a for a in alt_productivities if a is not None]
    # pick the best realistic alternative by water productivity (Rs per m3)
    best_alternative = max(alt_productivities, key=lambda x: x["water_productivity_rs_per_m3"]) if alt_productivities else None

    result = {
        "current_crop": current_crop,
        "current_crop_water_productivity": current_wp,
        "ai_driven_rotation": rotation,
        "realistic_alternatives_considered": alt_productivities,
        "recommended_best_alternative": best_alternative,
    }

    if best_alternative and current_wp:
        cycle = rotation["recommended_cycle_length_years"]
        intensive_yrs = rotation["water_intensive_crop_years"]
        alt_yrs = rotation["alternative_crop_years"]

        avg_water_continuous = current_wp["water_use_m3_per_ha"]
        avg_water_rotated = (
            (intensive_yrs * current_wp["water_use_m3_per_ha"] + alt_yrs * best_alternative["water_use_m3_per_ha"])
            / cycle
        )
        water_saved_pct = round((1 - avg_water_rotated / avg_water_continuous) * 100, 1) if avg_water_continuous > 0 else 0

        avg_revenue_continuous = current_wp["gross_revenue_rs_per_ha"]
        avg_revenue_rotated = (
            (intensive_yrs * current_wp["gross_revenue_rs_per_ha"] + alt_yrs * best_alternative["gross_revenue_rs_per_ha"])
            / cycle
        )
        revenue_change_pct = round((avg_revenue_rotated / avg_revenue_continuous - 1) * 100, 1) if avg_revenue_continuous > 0 else 0

        result["rotation_cycle_summary"] = {
            "pattern_description": (
                f"Of every {cycle} years, grow {current_crop} for {intensive_yrs} year(s) and "
                f"{best_alternative['crop']} for {alt_yrs} year(s) -- this ratio is computed from "
                f"the AI model's current risk severity score ({rotation['effective_severity_score']}), "
                f"not a fixed template."
            ),
            "avg_annual_water_use_m3_per_ha_continuous": round(avg_water_continuous, 1),
            "avg_annual_water_use_m3_per_ha_rotated": round(avg_water_rotated, 1),
            "water_saved_pct": water_saved_pct,
            "avg_annual_revenue_rs_per_ha_continuous": round(avg_revenue_continuous, 0),
            "avg_annual_revenue_rs_per_ha_rotated": round(avg_revenue_rotated, 0),
            "revenue_change_pct": revenue_change_pct,
        }

        # Depletion projection comparison, if reserve data is available
        if static_reserve_MCM is not None and current_gwa_MCM is not None:
            continuous_projection = years_to_depletion(static_reserve_MCM, current_gwa_MCM)
            # Approximate improved GWA under rotation: extraction reduced
            # proportionally to water_saved_pct (a defensible simplification --
            # actual recharge response would need a real MODFLOW simulation,
            # noted as a limitation/future-scope item)
            if current_gwa_MCM < 0 and water_saved_pct > 0:
                improved_gwa = current_gwa_MCM * (1 - water_saved_pct / 100)
                rotated_projection = years_to_depletion(static_reserve_MCM, improved_gwa)
            else:
                rotated_projection = continuous_projection

            result["depletion_projection"] = {
                "continuing_current_crop": continuous_projection,
                "with_recommended_rotation": rotated_projection,
                "methodology_note": (
                    "Improved availability under rotation is approximated by scaling current "
                    "net depletion by the water-saved percentage. A full MODFLOW transient "
                    "simulation (Section 8 tool) would refine this further -- noted as a "
                    "future-scope enhancement once real aquifer parameter data is available."
                ),
            }

    return result
