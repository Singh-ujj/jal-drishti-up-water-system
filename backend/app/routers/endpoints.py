"""
API Routes — UP Integrated Surface & Groundwater Assessment System
=========================================================================
Implements every Section 9 methodology step as a callable endpoint, plus
the additional AI feature endpoints (risk prediction, crop engine) and the
district lookup / full integrated analysis endpoints that power the
frontend map.
"""
from fastapi import APIRouter, HTTPException
from typing import Optional

from app.models import schemas
from app.services import surface_water, groundwater, water_demand, water_balance, gis_spatial
from app.services import risk_engine, crop_engine, data_collection
from app.data.up_districts import (
    UP_DISTRICTS, get_district_by_name, get_all_district_names, get_verified_count
)

router = APIRouter(prefix="/api/v1")


# ============== SECTION 9 STEP 2: SURFACE WATER ==============

@router.post("/surface-water/rainfall-analysis")
def rainfall_analysis_endpoint(req: schemas.RainfallAnalysisRequest):
    try:
        return surface_water.rainfall_analysis(req.monthly_rainfall_mm)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/runoff/scs-cn")
def scs_cn_endpoint(req: schemas.SCSCNRequest):
    try:
        return surface_water.scs_cn_runoff(req.rainfall_mm, req.curve_number)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/surface-water/availability")
def surface_water_availability_endpoint(req: schemas.SurfaceWaterAvailabilityRequest):
    return surface_water.surface_water_availability(
        req.river_flow_MCM, req.reservoir_storage_MCM, req.wetland_storage_MCM, req.pond_storage_MCM
    )


# ============== SECTION 9 STEP 3: GROUNDWATER ==============

@router.post("/groundwater/level-analysis")
def groundwater_level_endpoint(req: schemas.GroundwaterLevelRequest):
    return groundwater.groundwater_level_analysis(req.pre_monsoon_level_m, req.post_monsoon_level_m)


@router.post("/groundwater/recharge")
def groundwater_recharge_endpoint(req: schemas.WTFRechargeRequest):
    try:
        return groundwater.wtf_recharge(req.specific_yield, req.water_level_rise_m, req.area_km2)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/groundwater/availability")
def groundwater_availability_endpoint(req: schemas.GroundwaterAvailabilityRequest):
    return groundwater.groundwater_availability(req.recharge_MCM, req.extraction_MCM)


# ============== SECTION 9 STEP 4: WATER DEMAND ==============

@router.post("/et/penman-monteith")
def penman_monteith_endpoint(req: schemas.PenmanMonteithRequest):
    return water_demand.penman_monteith_eto(
        req.mean_temperature_C, req.wind_speed_u2_ms, req.relative_humidity_pct,
        req.solar_radiation_MJm2day, req.altitude_m
    )


@router.post("/et/crop")
def crop_et_endpoint(req: schemas.CropETRequest):
    return water_demand.crop_et(req.crop_coefficient_Kc, req.reference_ET_ETo_mm_day, req.growing_days)


@router.post("/demand/agricultural")
def agri_demand_endpoint(req: schemas.AgriDemandRequest):
    try:
        return water_demand.agricultural_water_requirement(
            req.seasonal_ETc_mm, req.irrigation_area_ha, req.irrigation_efficiency
        )
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/demand/domestic")
def domestic_demand_endpoint(req: schemas.DomesticDemandRequest):
    return water_demand.domestic_water_requirement(req.population, req.lpcd, req.duration_days)


@router.post("/demand/industrial")
def industrial_demand_endpoint(req: schemas.IndustrialDemandRequest):
    return water_demand.industrial_water_requirement(
        req.num_workers, req.water_use_coefficient_lpd, req.duration_days
    )


@router.post("/demand/livestock")
def livestock_demand_endpoint(req: schemas.LivestockDemandRequest):
    return water_demand.livestock_water_requirement(req.animal_counts, req.duration_days)


@router.post("/demand/ecological")
def ecological_demand_endpoint(req: schemas.EcologicalDemandRequest):
    try:
        return water_demand.ecological_water_requirement(req.annual_river_flow_MCM, req.eflow_fraction)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/demand/total")
def total_demand_endpoint(req: schemas.TotalDemandRequest):
    return water_demand.total_water_requirement(
        req.AWR_MCM, req.DWR_MCM, req.IWR_MCM, req.LWR_MCM, req.EWR_MCM
    )


# ============== SECTION 9 STEP 6: WATER BALANCE ==============

@router.post("/water-balance")
def water_balance_endpoint(req: schemas.WaterBalanceRequest):
    return water_balance.net_water_balance(
        req.SWA_MCM, req.GWA_MCM, req.TWR_MCM, req.region_name, req.latitude, req.longitude
    )


# ============== FULL INTEGRATED ANALYSIS (all Section 9 steps chained) ==============

@router.post("/analyze/full")
def full_analysis_endpoint(req: schemas.FullAnalysisRequest):
    """
    Chains every Section 9 methodology step (2 through 6) into one response,
    matching the project's "Integrated Assessment" title requirement.
    """
    zone = "gangetic_plain"
    district = None
    # try to match a known UP district by proximity for zone-aware CN/Sy defaults
    for d in UP_DISTRICTS:
        if abs(d["lat"] - req.latitude) < 0.15 and abs(d["lon"] - req.longitude) < 0.15:
            district = d
            zone = d["zone"].value
            break

    cn = req.curve_number or surface_water.estimate_curve_number(zone)
    runoff = surface_water.scs_cn_runoff(req.rainfall_mm, cn)
    runoff_vol_MCM = surface_water.runoff_volume_MCM(runoff["runoff_Q_mm"], req.catchment_area_km2)

    swa = surface_water.surface_water_availability(
        runoff_vol_MCM, req.reservoir_storage_MCM, req.wetland_storage_MCM, req.pond_storage_MCM
    )

    sy = req.specific_yield or groundwater.get_specific_yield(zone)
    recharge = groundwater.wtf_recharge(sy, req.water_level_rise_m, req.groundwater_area_km2)
    gwa = groundwater.groundwater_availability(recharge["recharge_R_MCM"], req.groundwater_extraction_MCM)

    eto = water_demand.penman_monteith_eto(
        req.mean_temperature_C, req.wind_speed_u2_ms, req.relative_humidity_pct,
        req.solar_radiation_MJm2day, req.altitude_m
    )
    etc = water_demand.crop_et(req.crop_coefficient_Kc, eto["reference_ET_ETo_mm_per_day"], req.growing_days)
    awr = water_demand.agricultural_water_requirement(
        etc["seasonal_crop_ET_mm"], req.irrigation_area_ha, req.irrigation_efficiency
    )
    dwr = water_demand.domestic_water_requirement(req.population, req.lpcd)
    iwr = water_demand.industrial_water_requirement(req.num_workers)
    lwr = water_demand.livestock_water_requirement(req.livestock_counts or {})
    ewr = water_demand.ecological_water_requirement(req.annual_river_flow_MCM, req.eflow_fraction)
    twr = water_demand.total_water_requirement(
        awr["agricultural_water_requirement_AWR_MCM"],
        dwr["domestic_water_requirement_DWR_MCM"],
        iwr["industrial_water_requirement_IWR_MCM"],
        lwr["livestock_water_requirement_LWR_MCM"],
        ewr["ecological_water_requirement_EWR_MCM"],
    )

    nwb = water_balance.net_water_balance(
        swa["surface_water_availability_SWA_MCM"],
        gwa["groundwater_availability_GWA_MCM"],
        twr["total_water_requirement_TWR_MCM"],
        req.region_name, req.latitude, req.longitude,
    )

    return {
        "region": req.region_name,
        "matched_district": district["name"] if district else None,
        "zone_used": zone,
        "runoff": runoff,
        "runoff_volume_MCM": runoff_vol_MCM,
        "surface_water": swa,
        "gw_recharge": recharge,
        "gw_availability": gwa,
        "penman_monteith": eto,
        "crop_et": etc,
        "agri_demand": awr,
        "domestic_demand": dwr,
        "industrial_demand": iwr,
        "livestock_demand": lwr,
        "ecological_demand": ewr,
        "total_demand": twr,
        "water_balance": nwb,
        "summary": {
            "surface_water_availability_SWA_MCM": swa["surface_water_availability_SWA_MCM"],
            "groundwater_availability_GWA_MCM": gwa["groundwater_availability_GWA_MCM"],
            "total_water_availability_TWA_MCM": nwb["total_water_availability_TWA_MCM"],
            "total_water_requirement_TWR_MCM": nwb["total_water_requirement_TWR_MCM"],
            "net_water_balance_NWB_MCM": nwb["net_water_balance_NWB_MCM"],
            "water_status": nwb["water_status"],
            "recommendation": nwb["recommendation"],
        },
    }


# ============== ADDITIONAL FEATURE: AI RISK PREDICTION ==============

@router.post("/predict/risk")
async def predict_risk_endpoint(req: schemas.RiskPredictionRequest):
    try:
        return await risk_engine.predict_risk(req.latitude, req.longitude, req.district_name)
    except Exception as e:
        raise HTTPException(500, f"Risk prediction failed: {str(e)}")


@router.get("/predict/risk/by-district/{district_name}")
async def predict_risk_by_district(district_name: str):
    district = get_district_by_name(district_name)
    if not district:
        raise HTTPException(404, f"District '{district_name}' not found in UP dataset")
    try:
        return await risk_engine.predict_risk(district["lat"], district["lon"], district_name)
    except Exception as e:
        raise HTTPException(500, f"Risk prediction failed: {str(e)}")


# ============== ADDITIONAL FEATURE: CROP ENGINE ==============

@router.post("/crop/recommend")
def crop_recommend_endpoint(req: schemas.CropRecommendationRequest):
    return crop_engine.recommend_crop_rotation(
        req.current_crop, req.risk_classification, req.model_confidence_pct,
        req.static_reserve_MCM, req.current_gwa_MCM
    )


# ============== DISTRICT DATA / MAP SUPPORT ==============

@router.get("/districts")
def list_districts():
    return {
        "total": len(UP_DISTRICTS),
        "verified_count": get_verified_count(),
        "estimated_count": len(UP_DISTRICTS) - get_verified_count(),
        "districts": [
            {
                "name": d["name"], "lat": d["lat"], "lon": d["lon"],
                "zone": d["zone"].value, "cgwb_status": d["cgwb_status"].value,
                "extraction_pct": d["extraction_pct"], "dominant_crop": d["dominant_crop"],
                "flood_prone": d["flood_prone"], "drought_prone": d["drought_prone"],
                "data_confidence": d["data_confidence"].value, "division": d["division"],
            }
            for d in UP_DISTRICTS
        ],
    }


@router.get("/districts/geojson")
def districts_geojson():
    """GeoJSON FeatureCollection of all 75 districts, for direct Leaflet map rendering."""
    features = []
    for d in UP_DISTRICTS:
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [d["lon"], d["lat"]]},
            "properties": {
                "name": d["name"], "zone": d["zone"].value,
                "cgwb_status": d["cgwb_status"].value, "extraction_pct": d["extraction_pct"],
                "dominant_crop": d["dominant_crop"], "flood_prone": d["flood_prone"],
                "drought_prone": d["drought_prone"], "data_confidence": d["data_confidence"].value,
                "division": d["division"],
            },
        })
    return {"type": "FeatureCollection", "features": features}


@router.get("/districts/{district_name}")
def get_district(district_name: str):
    district = get_district_by_name(district_name)
    if not district:
        raise HTTPException(404, f"District '{district_name}' not found")
    return {
        "name": district["name"], "lat": district["lat"], "lon": district["lon"],
        "zone": district["zone"].value, "cgwb_status": district["cgwb_status"].value,
        "extraction_pct": district["extraction_pct"], "dominant_crop": district["dominant_crop"],
        "flood_prone": district["flood_prone"], "drought_prone": district["drought_prone"],
        "data_confidence": district["data_confidence"].value, "division": district["division"],
    }


@router.get("/live-data")
async def live_data_endpoint(lat: float, lon: float):
    """Direct access to Step 1 live data collection, for debugging/transparency."""
    return await data_collection.collect_all_live_data(lat, lon)
