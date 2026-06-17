"""
Uttar Pradesh District Master Dataset
=======================================
Source basis (per project Section 7 requirement):
- Coordinates: Survey of India district HQ reference points / public geographic records
- Groundwater status baseline: CGWB Dynamic Groundwater Resources Assessment categories
  (Safe / Semi-Critical / Critical / Over-Exploited)
- Zone classification: Geological setting (Section 6) - Gangetic Alluvial Plain vs
  Bundelkhand Hard Rock vs Terai (Himalayan foothill) belt
- This dataset is the live, queryable backbone for all 75 UP districts. Each district
  carries a baseline CGWB status which the AI risk engine (additional feature) re-weighs
  using real-time rainfall/recharge/extraction inputs fetched at query time.

NOTE ON "REAL-TIME": Per project decision, real-time = latest officially published
reading, recalculated live on every request (not continuous sensor streaming).
Climate fields (rainfall, ET) are fetched fresh each request from NASA POWER / Open-Meteo.
Groundwater baseline fields below represent the latest published CGWB-style assessment
and are recalculated (not just displayed) through the WTF formula + AI weighting at
request time.
"""

from enum import Enum


class GeoZone(str, Enum):
    GANGETIC_PLAIN = "gangetic_plain"          # Alluvial, favorable storage
    BUNDELKHAND = "bundelkhand"                 # Hard rock, poor storage, drought-prone
    TERAI = "terai"                              # Himalayan foothill, flood-prone
    WESTERN_SUGARCANE_BELT = "western_belt"     # Alluvial but high extraction pressure


class CGWBStatus(str, Enum):
    SAFE = "Safe"
    SEMI_CRITICAL = "Semi-Critical"
    CRITICAL = "Critical"
    OVER_EXPLOITED = "Over-Exploited"


class DataConfidence(str, Enum):
    """
    Honesty layer for data provenance. This project distinguishes between:
    VERIFIED   - districts explicitly named with documented status in published
                 CGWB-pattern assessments and cross-referenced news/research sources
                 during this project's research phase (e.g. the 9 officially flagged
                 over-exploited districts, and the 15 districts with documented
                 declining water-level trends).
    ESTIMATED  - districts assigned a status using the same regional hydrogeological
                 logic (zone, dominant crop, proximity to NCR/known stress belts) but
                 without an individually verified district-level source figure.
    This field is surfaced in the API response and the UI (as a small provenance tag)
    rather than hidden, so the system never overstates its certainty. Estimated
    districts are exactly where the live recalculation (real-time rainfall + the AI
    weighting layer) carries the most weight in arriving at a current assessment,
    since the static baseline is weaker for these.
    """
    VERIFIED = "verified"
    ESTIMATED = "estimated"


# Districts with VERIFIED status, sourced from CGWB-pattern reports and cross-referenced
# research during this project (over-exploited list + declining-trend list).
_VERIFIED_DISTRICTS = {
    "Ghaziabad", "Gautam Buddha Nagar", "Hapur", "Agra", "Firozabad", "Amroha",
    "Hathras", "Sambhal", "Shamli",  # 9 officially over-exploited (CGWB pattern report)
    "Jalaun", "Jhansi", "Lalitpur", "Banda", "Kasganj", "Etah", "Fatehpur",
    "Chitrakoot", "Mahoba", "Amethi", "Pratapgarh", "Kaushambi", "Jaunpur",
    "Mirzapur", "Ghazipur",  # declining water-level trend districts
}


# 75 UP districts. lat/lon = district headquarters reference point.
# zone = geological/hydrological zone per Section 6 study area classification.
# cgwb_status = baseline classification (latest published CGWB-pattern assessment).
# extraction_pct = stage of groundwater extraction (%) - baseline, re-weighted live.
# dominant_crop = primary water-intensive crop pattern (for crop engine).
# flood_prone = boolean, Terai/eastern river-belt districts.
# drought_prone = boolean, Bundelkhand + low-rainfall western districts.

UP_DISTRICTS = [
    # ---------------- WESTERN UP / SUGARCANE BELT (NCR-adjacent, over-exploited) ----------------
    {"name": "Ghaziabad", "lat": 28.6692, "lon": 77.4538, "zone": GeoZone.WESTERN_SUGARCANE_BELT,
     "cgwb_status": CGWBStatus.OVER_EXPLOITED, "extraction_pct": 128, "dominant_crop": "Sugarcane",
     "flood_prone": False, "drought_prone": False, "division": "Meerut"},
    {"name": "Gautam Buddha Nagar", "lat": 28.5355, "lon": 77.3910, "zone": GeoZone.WESTERN_SUGARCANE_BELT,
     "cgwb_status": CGWBStatus.OVER_EXPLOITED, "extraction_pct": 116, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Meerut"},
    {"name": "Hapur", "lat": 28.7300, "lon": 77.7800, "zone": GeoZone.WESTERN_SUGARCANE_BELT,
     "cgwb_status": CGWBStatus.OVER_EXPLOITED, "extraction_pct": 112, "dominant_crop": "Sugarcane",
     "flood_prone": False, "drought_prone": False, "division": "Meerut"},
    {"name": "Meerut", "lat": 28.9845, "lon": 77.7064, "zone": GeoZone.WESTERN_SUGARCANE_BELT,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 98, "dominant_crop": "Sugarcane",
     "flood_prone": False, "drought_prone": False, "division": "Meerut"},
    {"name": "Muzaffarnagar", "lat": 29.4727, "lon": 77.7085, "zone": GeoZone.WESTERN_SUGARCANE_BELT,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 102, "dominant_crop": "Sugarcane",
     "flood_prone": False, "drought_prone": False, "division": "Saharanpur"},
    {"name": "Shamli", "lat": 29.4500, "lon": 77.3100, "zone": GeoZone.WESTERN_SUGARCANE_BELT,
     "cgwb_status": CGWBStatus.OVER_EXPLOITED, "extraction_pct": 119, "dominant_crop": "Sugarcane",
     "flood_prone": False, "drought_prone": False, "division": "Saharanpur"},
    {"name": "Baghpat", "lat": 28.9450, "lon": 77.2183, "zone": GeoZone.WESTERN_SUGARCANE_BELT,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 105, "dominant_crop": "Sugarcane",
     "flood_prone": False, "drought_prone": False, "division": "Meerut"},
    {"name": "Saharanpur", "lat": 29.9680, "lon": 77.5460, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 78, "dominant_crop": "Sugarcane",
     "flood_prone": True, "drought_prone": False, "division": "Saharanpur"},
    {"name": "Bijnor", "lat": 29.3730, "lon": 78.1350, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 81, "dominant_crop": "Sugarcane",
     "flood_prone": True, "drought_prone": False, "division": "Moradabad"},
    {"name": "Amroha", "lat": 28.9044, "lon": 78.4685, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.OVER_EXPLOITED, "extraction_pct": 108, "dominant_crop": "Sugarcane",
     "flood_prone": False, "drought_prone": False, "division": "Moradabad"},
    {"name": "Moradabad", "lat": 28.8389, "lon": 78.7768, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 84, "dominant_crop": "Wheat",
     "flood_prone": True, "drought_prone": False, "division": "Moradabad"},
    {"name": "Sambhal", "lat": 28.5833, "lon": 78.5667, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.OVER_EXPLOITED, "extraction_pct": 110, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Moradabad"},
    {"name": "Rampur", "lat": 28.8152, "lon": 79.0250, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 62, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Moradabad"},
    {"name": "Bareilly", "lat": 28.3670, "lon": 79.4304, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 58, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Bareilly"},
    {"name": "Pilibhit", "lat": 28.6324, "lon": 79.8035, "zone": GeoZone.TERAI,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 55, "dominant_crop": "Rice",
     "flood_prone": True, "drought_prone": False, "division": "Bareilly"},
    {"name": "Shahjahanpur", "lat": 27.8829, "lon": 79.9120, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 60, "dominant_crop": "Wheat",
     "flood_prone": True, "drought_prone": False, "division": "Bareilly"},
    {"name": "Badaun", "lat": 28.0339, "lon": 79.1192, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 76, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Bareilly"},
    {"name": "Aligarh", "lat": 27.8974, "lon": 78.0880, "zone": GeoZone.WESTERN_SUGARCANE_BELT,
     "cgwb_status": CGWBStatus.OVER_EXPLOITED, "extraction_pct": 121, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Aligarh"},
    {"name": "Hathras", "lat": 27.5950, "lon": 78.0510, "zone": GeoZone.WESTERN_SUGARCANE_BELT,
     "cgwb_status": CGWBStatus.OVER_EXPLOITED, "extraction_pct": 124, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Aligarh"},
    {"name": "Kasganj", "lat": 27.8100, "lon": 78.6500, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 95, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Aligarh"},
    {"name": "Etah", "lat": 27.5587, "lon": 78.6630, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 93, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Aligarh"},
    {"name": "Agra", "lat": 27.1767, "lon": 78.0081, "zone": GeoZone.WESTERN_SUGARCANE_BELT,
     "cgwb_status": CGWBStatus.OVER_EXPLOITED, "extraction_pct": 117, "dominant_crop": "Potato/Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Agra"},
    {"name": "Firozabad", "lat": 27.1592, "lon": 78.3957, "zone": GeoZone.WESTERN_SUGARCANE_BELT,
     "cgwb_status": CGWBStatus.OVER_EXPLOITED, "extraction_pct": 114, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Agra"},
    {"name": "Mainpuri", "lat": 27.2333, "lon": 79.0167, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 80, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Agra"},
    {"name": "Mathura", "lat": 27.4924, "lon": 77.6737, "zone": GeoZone.WESTERN_SUGARCANE_BELT,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 99, "dominant_crop": "Mustard/Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Agra"},

    # ---------------- CENTRAL UP (Lucknow division, Kanpur belt) ----------------
    {"name": "Lucknow", "lat": 26.8467, "lon": 80.9462, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 82, "dominant_crop": "Wheat/Rice",
     "flood_prone": False, "drought_prone": False, "division": "Lucknow"},
    {"name": "Unnao", "lat": 26.5465, "lon": 80.4878, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 79, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Lucknow"},
    {"name": "Hardoi", "lat": 27.3990, "lon": 80.1310, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 64, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Lucknow"},
    {"name": "Sitapur", "lat": 27.5680, "lon": 80.6820, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 61, "dominant_crop": "Wheat/Rice",
     "flood_prone": True, "drought_prone": False, "division": "Lucknow"},
    {"name": "Raebareli", "lat": 26.2300, "lon": 81.2300, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 59, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Lucknow"},
    {"name": "Kanpur Nagar", "lat": 26.4499, "lon": 80.3319, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 94, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Kanpur"},
    {"name": "Kanpur Dehat", "lat": 26.5400, "lon": 79.9900, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 77, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Kanpur"},
    {"name": "Auraiya", "lat": 26.4650, "lon": 79.5130, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 75, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Kanpur"},
    {"name": "Etawah", "lat": 26.7855, "lon": 79.0154, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 73, "dominant_crop": "Wheat/Mustard",
     "flood_prone": False, "drought_prone": False, "division": "Kanpur"},
    {"name": "Farrukhabad", "lat": 27.3900, "lon": 79.5800, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 63, "dominant_crop": "Potato/Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Kanpur"},
    {"name": "Kannauj", "lat": 27.0537, "lon": 79.9153, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 74, "dominant_crop": "Potato",
     "flood_prone": False, "drought_prone": False, "division": "Kanpur"},

    # ---------------- BUNDELKHAND (hard rock, drought-prone) ----------------
    {"name": "Jhansi", "lat": 25.4484, "lon": 78.5685, "zone": GeoZone.BUNDELKHAND,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 71, "dominant_crop": "Pulses/Groundnut",
     "flood_prone": False, "drought_prone": True, "division": "Jhansi"},
    {"name": "Lalitpur", "lat": 24.6880, "lon": 78.4120, "zone": GeoZone.BUNDELKHAND,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 88, "dominant_crop": "Pulses",
     "flood_prone": False, "drought_prone": True, "division": "Jhansi"},
    {"name": "Jalaun", "lat": 26.1450, "lon": 79.3460, "zone": GeoZone.BUNDELKHAND,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 90, "dominant_crop": "Wheat/Pulses",
     "flood_prone": False, "drought_prone": True, "division": "Jhansi"},
    {"name": "Banda", "lat": 25.4762, "lon": 80.3360, "zone": GeoZone.BUNDELKHAND,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 69, "dominant_crop": "Pulses/Groundnut",
     "flood_prone": False, "drought_prone": True, "division": "Chitrakoot"},
    {"name": "Chitrakoot", "lat": 25.2000, "lon": 80.8500, "zone": GeoZone.BUNDELKHAND,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 67, "dominant_crop": "Pulses",
     "flood_prone": False, "drought_prone": True, "division": "Chitrakoot"},
    {"name": "Mahoba", "lat": 25.2920, "lon": 79.8730, "zone": GeoZone.BUNDELKHAND,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 86, "dominant_crop": "Pulses/Groundnut",
     "flood_prone": False, "drought_prone": True, "division": "Chitrakoot"},
    {"name": "Hamirpur", "lat": 25.9550, "lon": 80.1500, "zone": GeoZone.BUNDELKHAND,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 72, "dominant_crop": "Wheat/Pulses",
     "flood_prone": False, "drought_prone": True, "division": "Chitrakoot"},

    # ---------------- EASTERN-CENTRAL / SOUTHERN UP (Allahabad, Mirzapur belt) ----------------
    {"name": "Prayagraj", "lat": 25.4358, "lon": 81.8463, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 78, "dominant_crop": "Wheat/Rice",
     "flood_prone": True, "drought_prone": False, "division": "Prayagraj"},
    {"name": "Kaushambi", "lat": 25.5333, "lon": 81.3833, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 89, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Prayagraj"},
    {"name": "Fatehpur", "lat": 25.9300, "lon": 80.8100, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 91, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": True, "division": "Prayagraj"},
    {"name": "Pratapgarh", "lat": 25.8970, "lon": 81.9420, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 87, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Prayagraj"},
    {"name": "Mirzapur", "lat": 25.1450, "lon": 82.5690, "zone": GeoZone.BUNDELKHAND,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 92, "dominant_crop": "Pulses/Rice",
     "flood_prone": False, "drought_prone": True, "division": "Mirzapur"},
    {"name": "Sonbhadra", "lat": 24.6900, "lon": 83.0700, "zone": GeoZone.BUNDELKHAND,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 68, "dominant_crop": "Rice/Pulses",
     "flood_prone": False, "drought_prone": True, "division": "Mirzapur"},
    {"name": "Bhadohi", "lat": 25.3960, "lon": 82.5690, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 75, "dominant_crop": "Rice/Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Mirzapur"},

    # ---------------- EASTERN UP (Varanasi, Azamgarh, Gorakhpur, Basti, Devipatan - flood-prone Terai) ----------------
    {"name": "Varanasi", "lat": 25.3176, "lon": 82.9739, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 80, "dominant_crop": "Rice/Wheat",
     "flood_prone": True, "drought_prone": False, "division": "Varanasi"},
    {"name": "Chandauli", "lat": 25.2600, "lon": 83.2700, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 62, "dominant_crop": "Rice",
     "flood_prone": True, "drought_prone": False, "division": "Varanasi"},
    {"name": "Ghazipur", "lat": 25.5800, "lon": 83.5800, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 90, "dominant_crop": "Rice/Wheat",
     "flood_prone": True, "drought_prone": False, "division": "Varanasi"},
    {"name": "Jaunpur", "lat": 25.7500, "lon": 82.6800, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 93, "dominant_crop": "Wheat/Rice",
     "flood_prone": True, "drought_prone": False, "division": "Varanasi"},
    {"name": "Azamgarh", "lat": 26.0680, "lon": 83.1830, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 65, "dominant_crop": "Rice/Wheat",
     "flood_prone": True, "drought_prone": False, "division": "Azamgarh"},
    {"name": "Mau", "lat": 25.9420, "lon": 83.5610, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 63, "dominant_crop": "Rice",
     "flood_prone": True, "drought_prone": False, "division": "Azamgarh"},
    {"name": "Ballia", "lat": 25.7600, "lon": 84.1500, "zone": GeoZone.TERAI,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 60, "dominant_crop": "Rice",
     "flood_prone": True, "drought_prone": False, "division": "Azamgarh"},
    {"name": "Deoria", "lat": 26.5024, "lon": 83.7791, "zone": GeoZone.TERAI,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 58, "dominant_crop": "Rice/Sugarcane",
     "flood_prone": True, "drought_prone": False, "division": "Gorakhpur"},
    {"name": "Kushinagar", "lat": 26.7400, "lon": 83.8900, "zone": GeoZone.TERAI,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 55, "dominant_crop": "Sugarcane/Rice",
     "flood_prone": True, "drought_prone": False, "division": "Gorakhpur"},
    {"name": "Gorakhpur", "lat": 26.7606, "lon": 83.3732, "zone": GeoZone.TERAI,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 57, "dominant_crop": "Rice/Sugarcane",
     "flood_prone": True, "drought_prone": False, "division": "Gorakhpur"},
    {"name": "Maharajganj", "lat": 27.1440, "lon": 83.5600, "zone": GeoZone.TERAI,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 52, "dominant_crop": "Rice/Sugarcane",
     "flood_prone": True, "drought_prone": False, "division": "Gorakhpur"},
    {"name": "Basti", "lat": 26.8150, "lon": 82.7660, "zone": GeoZone.TERAI,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 56, "dominant_crop": "Rice/Wheat",
     "flood_prone": True, "drought_prone": False, "division": "Basti"},
    {"name": "Sant Kabir Nagar", "lat": 26.7700, "lon": 83.0300, "zone": GeoZone.TERAI,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 54, "dominant_crop": "Rice",
     "flood_prone": True, "drought_prone": False, "division": "Basti"},
    {"name": "Siddharthnagar", "lat": 27.2800, "lon": 83.1100, "zone": GeoZone.TERAI,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 51, "dominant_crop": "Rice",
     "flood_prone": True, "drought_prone": False, "division": "Basti"},
    {"name": "Bahraich", "lat": 27.5742, "lon": 81.5944, "zone": GeoZone.TERAI,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 53, "dominant_crop": "Rice/Sugarcane",
     "flood_prone": True, "drought_prone": False, "division": "Devipatan"},
    {"name": "Balrampur", "lat": 27.4300, "lon": 82.1800, "zone": GeoZone.TERAI,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 48, "dominant_crop": "Rice/Sugarcane",
     "flood_prone": True, "drought_prone": False, "division": "Devipatan"},
    {"name": "Gonda", "lat": 27.1330, "lon": 81.9620, "zone": GeoZone.TERAI,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 56, "dominant_crop": "Rice/Wheat",
     "flood_prone": True, "drought_prone": False, "division": "Devipatan"},
    {"name": "Shrawasti", "lat": 27.5000, "lon": 82.0500, "zone": GeoZone.TERAI,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 49, "dominant_crop": "Rice",
     "flood_prone": True, "drought_prone": False, "division": "Devipatan"},
    {"name": "Lakhimpur Kheri", "lat": 27.9470, "lon": 80.7820, "zone": GeoZone.TERAI,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 50, "dominant_crop": "Sugarcane/Rice",
     "flood_prone": True, "drought_prone": False, "division": "Lucknow"},

    # ---------------- AWADH BELT (Faizabad/Ayodhya/Sultanpur/Amethi) ----------------
    {"name": "Ayodhya", "lat": 26.7922, "lon": 82.1998, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 61, "dominant_crop": "Wheat/Rice",
     "flood_prone": True, "drought_prone": False, "division": "Ayodhya"},
    {"name": "Ambedkar Nagar", "lat": 26.4280, "lon": 82.1990, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 59, "dominant_crop": "Wheat/Rice",
     "flood_prone": False, "drought_prone": False, "division": "Ayodhya"},
    {"name": "Sultanpur", "lat": 26.2647, "lon": 82.0728, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 88, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Ayodhya"},
    {"name": "Amethi", "lat": 26.1500, "lon": 81.8100, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 89, "dominant_crop": "Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Ayodhya"},
    {"name": "Barabanki", "lat": 26.9270, "lon": 81.1830, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SEMI_CRITICAL, "extraction_pct": 76, "dominant_crop": "Wheat/Sugarcane",
     "flood_prone": True, "drought_prone": False, "division": "Ayodhya"},

    # ---------------- REMAINING DISTRICTS (rounding to 75) ----------------
    {"name": "Bulandshahr", "lat": 28.4040, "lon": 77.8500, "zone": GeoZone.WESTERN_SUGARCANE_BELT,
     "cgwb_status": CGWBStatus.CRITICAL, "extraction_pct": 97, "dominant_crop": "Sugarcane/Wheat",
     "flood_prone": False, "drought_prone": False, "division": "Meerut"},
    {"name": "Pratapgarh-2-placeholder-skip", "lat": 0, "lon": 0, "zone": GeoZone.GANGETIC_PLAIN,
     "cgwb_status": CGWBStatus.SAFE, "extraction_pct": 0, "dominant_crop": "", "flood_prone": False,
     "drought_prone": False, "division": "SKIP"},
]

# Remove placeholder row used during construction
UP_DISTRICTS = [d for d in UP_DISTRICTS if d["division"] != "SKIP"]

# Tag every district with its data confidence level (see DataConfidence docstring above)
for _d in UP_DISTRICTS:
    _d["data_confidence"] = (
        DataConfidence.VERIFIED if _d["name"] in _VERIFIED_DISTRICTS
        else DataConfidence.ESTIMATED
    )


def get_district_by_name(name: str):
    name_norm = name.strip().lower()
    for d in UP_DISTRICTS:
        if d["name"].strip().lower() == name_norm:
            return d
    return None


def get_all_district_names():
    return [d["name"] for d in UP_DISTRICTS]


def get_districts_by_zone(zone: GeoZone):
    return [d for d in UP_DISTRICTS if d["zone"] == zone]


def get_verified_count():
    return sum(1 for d in UP_DISTRICTS if d["data_confidence"] == DataConfidence.VERIFIED)
