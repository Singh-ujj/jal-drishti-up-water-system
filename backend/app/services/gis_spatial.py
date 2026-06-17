"""
SECTION 9 METHODOLOGY — STEP 7: GIS-Based Spatial Analysis
=================================================================
Generate thematic maps:
    - Rainfall map, Runoff map, Groundwater recharge map,
      Water demand map, Water availability map, Water deficit/surplus map
Overlay analysis:
    - Weighted overlay
    - Multi-criteria analysis (AHP-style)

This module produces GeoJSON FeatureCollections (the standard interchange
format between our Python backend, QGIS, and the Leaflet frontend map) for
each thematic layer, and implements the weighted overlay logic that combines
multiple factor layers into the groundwater/drought/flood risk scores used
by the additional AI feature layer.

The factor weights below are the AHP-derived weights established during the
project's research/discussion phase, split by geological zone (Gangetic
Plain vs Bundelkhand) since the relative importance of each factor genuinely
differs between alluvial and hard-rock terrain (confirmed in project research:
extraction rate and rainfall dominate in alluvial zones; geology/lithology
and slope matter much more in hard-rock Bundelkhand).
"""

from enum import Enum


class RiskTrack(str, Enum):
    GROUNDWATER = "groundwater"
    DROUGHT = "drought"
    FLOOD = "flood"


# AHP-derived factor weights per risk track, split by zone.
# Each set of weights sums to 1.0. Direction: for groundwater & drought,
# HIGHER factor score = HIGHER risk (worse). For flood, same convention.
# Factor scores themselves (0-100) are computed by the AI risk engine from
# live + baseline inputs; these weights say how much each factor counts.

GROUNDWATER_RISK_WEIGHTS = {
    "gangetic_plain": {
        "extraction_rate": 0.30, "rainfall_deficit": 0.20, "geology": 0.10,
        "land_use_intensity": 0.15, "water_level_trend": 0.15, "cropping_pattern": 0.10,
    },
    "bundelkhand": {
        "extraction_rate": 0.20, "rainfall_deficit": 0.25, "geology": 0.25,
        "land_use_intensity": 0.08, "water_level_trend": 0.12, "cropping_pattern": 0.10,
    },
    "western_belt": {
        "extraction_rate": 0.32, "rainfall_deficit": 0.15, "geology": 0.08,
        "land_use_intensity": 0.15, "water_level_trend": 0.15, "cropping_pattern": 0.15,
    },
    "terai": {
        "extraction_rate": 0.18, "rainfall_deficit": 0.20, "geology": 0.12,
        "land_use_intensity": 0.15, "water_level_trend": 0.20, "cropping_pattern": 0.15,
    },
}

DROUGHT_RISK_WEIGHTS = {
    # rainfall_deficit dominates per Indo-Gangetic Plain research; runoff/soil
    # secondary; relevant mainly for Bundelkhand + low-rainfall western belt.
    "default": {
        "rainfall_deficit": 0.40, "runoff_efficiency": 0.20, "soil_infiltration": 0.15,
        "geology": 0.15, "land_use_intensity": 0.10,
    }
}

FLOOD_RISK_WEIGHTS = {
    # Per project research: rainfall intensity dominant in middle Indo-Gangetic
    # Plain; elevation + river distance + historical frequency next.
    "default": {
        "rainfall_intensity": 0.30, "distance_from_river": 0.20, "elevation": 0.20,
        "historical_frequency": 0.15, "drainage_density": 0.08, "land_use": 0.07,
    }
}


def get_groundwater_weights(zone: str) -> dict:
    return GROUNDWATER_RISK_WEIGHTS.get(zone, GROUNDWATER_RISK_WEIGHTS["gangetic_plain"])


def weighted_overlay_score(factor_scores: dict, weights: dict) -> float:
    """
    Core multi-criteria weighted overlay calculation (Section 9 Step 7).
    factor_scores: dict of {factor_name: score_0_to_100}
    weights: dict of {factor_name: weight} summing to 1.0
    Returns a single composite risk score (0-100).
    """
    total_weight = sum(weights.values())
    if abs(total_weight - 1.0) > 0.01:
        # Normalize defensively if weights don't sum to exactly 1
        weights = {k: v / total_weight for k, v in weights.items()}

    score = 0.0
    for factor, weight in weights.items():
        factor_value = factor_scores.get(factor, 50)  # neutral default if missing
        score += factor_value * weight
    return round(score, 2)


def classify_risk_score(score: float) -> str:
    """Maps a 0-100 composite risk score to a CGWB-style 4-tier classification."""
    if score < 40:
        return "Safe"
    elif score < 65:
        return "Semi-Critical"
    elif score < 85:
        return "Critical"
    else:
        return "Over-Exploited"


def make_geojson_point_feature(lat: float, lon: float, properties: dict) -> dict:
    """
    Builds a single GeoJSON Point Feature — the standard unit for our
    thematic map layers (rainfall map, runoff map, recharge map, deficit/
    surplus map), consumable directly by QGIS and by Leaflet on the frontend.
    """
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [lon, lat]},
        "properties": properties,
    }


def build_thematic_layer(district_results: list[dict], layer_name: str, value_key: str) -> dict:
    """
    Builds one named thematic GeoJSON FeatureCollection (e.g. "rainfall_map",
    "runoff_map", "groundwater_recharge_map", "water_deficit_surplus_map")
    from a list of per-district/per-taluk computed results.

    district_results: list of dicts, each containing at least
        {"name", "lat", "lon", value_key: <number>, ...other properties}
    """
    features = []
    for d in district_results:
        props = {
            "name": d.get("name"),
            "layer": layer_name,
            "value": d.get(value_key),
        }
        # carry through any classification/status fields for symbology
        for extra_key in ("status", "zone", "data_confidence"):
            if extra_key in d:
                props[extra_key] = d[extra_key]
        features.append(make_geojson_point_feature(d["lat"], d["lon"], props))

    return {
        "type": "FeatureCollection",
        "layer_name": layer_name,
        "value_field": value_key,
        "features": features,
    }


def build_all_thematic_maps(district_results: list[dict]) -> dict:
    """
    Section 9 Step 7 deliverable: generates all required thematic maps in one
    call, matching Section 11 (Expected Results) and Section 17 (Suggested
    Research Output Maps) — rainfall map, runoff map, groundwater recharge
    map, water demand map, water availability map, water deficit/surplus map.
    """
    return {
        "rainfall_map": build_thematic_layer(district_results, "rainfall_distribution", "rainfall_mm"),
        "runoff_map": build_thematic_layer(district_results, "runoff", "runoff_mm"),
        "groundwater_recharge_map": build_thematic_layer(district_results, "groundwater_recharge", "recharge_MCM"),
        "water_demand_map": build_thematic_layer(district_results, "water_demand", "twr_MCM"),
        "water_availability_map": build_thematic_layer(district_results, "water_availability", "twa_MCM"),
        "water_deficit_surplus_map": build_thematic_layer(district_results, "deficit_surplus", "nwb_MCM"),
    }
