"""
Pydantic request/response schemas for the UP Integrated Water Resource API.
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict


# ---------- Section 9 Step 2: Surface Water ----------
class RainfallAnalysisRequest(BaseModel):
    monthly_rainfall_mm: List[float] = Field(..., min_length=12, max_length=12)


class SCSCNRequest(BaseModel):
    rainfall_mm: float = Field(..., gt=0)
    curve_number: float = Field(..., gt=0, le=100)


class SurfaceWaterAvailabilityRequest(BaseModel):
    river_flow_MCM: float = 0
    reservoir_storage_MCM: float = 0
    wetland_storage_MCM: float = 0
    pond_storage_MCM: float = 0


# ---------- Section 9 Step 3: Groundwater ----------
class GroundwaterLevelRequest(BaseModel):
    pre_monsoon_level_m: float
    post_monsoon_level_m: float


class WTFRechargeRequest(BaseModel):
    specific_yield: float = Field(..., gt=0, le=1)
    water_level_rise_m: float
    area_km2: float = Field(..., gt=0)


class GroundwaterAvailabilityRequest(BaseModel):
    recharge_MCM: float
    extraction_MCM: float


# ---------- Section 9 Step 4: Water Demand ----------
class PenmanMonteithRequest(BaseModel):
    mean_temperature_C: float
    wind_speed_u2_ms: float = Field(..., ge=0)
    relative_humidity_pct: float = Field(..., ge=0, le=100)
    solar_radiation_MJm2day: float = Field(..., ge=0)
    altitude_m: float = 0


class CropETRequest(BaseModel):
    crop_coefficient_Kc: float = Field(..., gt=0)
    reference_ET_ETo_mm_day: float = Field(..., ge=0)
    growing_days: int = Field(..., gt=0)


class AgriDemandRequest(BaseModel):
    seasonal_ETc_mm: float = Field(..., ge=0)
    irrigation_area_ha: float = Field(..., gt=0)
    irrigation_efficiency: float = Field(0.70, gt=0, le=1)


class DomesticDemandRequest(BaseModel):
    population: int = Field(..., gt=0)
    lpcd: float = Field(135, gt=0)
    duration_days: int = 365


class IndustrialDemandRequest(BaseModel):
    num_workers: int = Field(..., ge=0)
    water_use_coefficient_lpd: float = 45
    duration_days: int = 300


class LivestockDemandRequest(BaseModel):
    animal_counts: Dict[str, int]
    duration_days: int = 365


class EcologicalDemandRequest(BaseModel):
    annual_river_flow_MCM: float = Field(..., ge=0)
    eflow_fraction: float = Field(0.10, ge=0, le=1)


class TotalDemandRequest(BaseModel):
    AWR_MCM: float = 0
    DWR_MCM: float = 0
    IWR_MCM: float = 0
    LWR_MCM: float = 0
    EWR_MCM: float = 0


# ---------- Section 9 Step 6: Water Balance ----------
class WaterBalanceRequest(BaseModel):
    SWA_MCM: float
    GWA_MCM: float
    TWR_MCM: float
    region_name: str = "Study Region"
    latitude: Optional[float] = None
    longitude: Optional[float] = None


# ---------- Full Integrated Analysis ----------
class FullAnalysisRequest(BaseModel):
    region_name: str = "Study Region"
    latitude: float
    longitude: float
    rainfall_mm: float = Field(..., gt=0)
    curve_number: float = Field(70, gt=0, le=100)
    catchment_area_km2: float = Field(..., gt=0)
    reservoir_storage_MCM: float = 0
    wetland_storage_MCM: float = 0
    pond_storage_MCM: float = 0
    specific_yield: float = Field(0.15, gt=0, le=1)
    water_level_rise_m: float = 2.0
    groundwater_area_km2: float = Field(..., gt=0)
    groundwater_extraction_MCM: float = Field(..., ge=0)
    mean_temperature_C: float = 28
    wind_speed_u2_ms: float = 2.0
    relative_humidity_pct: float = 65
    solar_radiation_MJm2day: float = 20
    altitude_m: float = 200
    crop_coefficient_Kc: float = 1.1
    growing_days: int = 120
    irrigation_area_ha: float = Field(..., gt=0)
    irrigation_efficiency: float = 0.70
    population: int = Field(..., gt=0)
    lpcd: float = 135
    num_workers: int = 0
    livestock_counts: Dict[str, int] = Field(default_factory=dict)
    annual_river_flow_MCM: float = 0
    eflow_fraction: float = 0.10


# ---------- AI Risk Prediction ----------
class RiskPredictionRequest(BaseModel):
    latitude: float
    longitude: float
    district_name: Optional[str] = None


# ---------- Crop Engine ----------
class CropRecommendationRequest(BaseModel):
    current_crop: str
    risk_classification: str
    model_confidence_pct: float = Field(..., ge=0, le=100)
    static_reserve_MCM: Optional[float] = None
    current_gwa_MCM: Optional[float] = None


# ---------- District / Taluk lookup ----------
class DistrictAssessmentRequest(BaseModel):
    district_name: str
