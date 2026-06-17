# Jal Drishti — UP Integrated Water Resource Assessment System

**Integrated Assessment of Surface Water and Groundwater Resources for Evaluating Regional Net Water Requirement and Water Availability Using Remote Sensing, GIS, and Hydrological Analysis**

**Study Area:** Uttar Pradesh, India (75 districts)

---

## What this is

A full-stack water resource assessment system for Uttar Pradesh that:

1. Implements the complete Section 9 methodology (rainfall analysis, SCS-CN runoff, WTF groundwater recharge, FAO-56 Penman-Monteith ET, five-sector water demand, net water balance) as a working FastAPI backend.
2. Adds an AI risk prediction layer (Random Forest, scikit-learn) that classifies any UP coordinate's groundwater risk in real time, with a transparent "why" explanation built from the model's own learned feature importances.
3. Adds a crop rotation advisory engine that computes a realistic, AI-driven crop rotation cycle (not a fixed template) balancing water sustainability against real Government of India MSP-based economics.
4. Presents everything through an interactive Leaflet map of UP, styled as a state → district drill-down dashboard, with a slide-in assessment panel per district (Overview / AI Risk / Crop Advisory / Cure Plan tabs).

## Architecture

```
backend/   FastAPI app (Python) — deploy to Render
frontend/  Static HTML/CSS/JS, Leaflet map — deploy to Netlify
```

The frontend calls the backend over HTTPS (CORS-enabled). No build step needed for the frontend — it's plain HTML/CSS/JS plus the Leaflet CDN.

## Honest data provenance (read this before presenting the project)

This project distinguishes between **verified** and **estimated** district data, surfaced directly in the API and UI rather than hidden:

- **24 districts** carry groundwater status sourced from documented CGWB-pattern reports researched during this project (the 9 officially over-exploited districts plus 15 with documented declining water-level trends).
- **51 districts** use the same regional hydrogeological logic (zone, dominant crop, proximity to known stress belts) but without an individually verified government source figure per district.

This is disclosed via the `data_confidence` field on every district record and in the AI model's own training metadata (`model_metadata.json`). The AI model's training also applies **sample weighting**: verified districts count 2x as much as estimated districts during training, so the model trusts confirmed ground truth more than estimates.

**Before presenting this project as final**, replace the 51 estimated districts with real figures from the CGWB Dynamic Groundwater Resource Assessment report for Uttar Pradesh (downloadable PDF, see `docs/DATA_SOURCING_GUIDE.md`). This single step will most improve both the credibility and the genuine accuracy of the system.

## Real-time data definition (as agreed during project design)

"Real-time" in this system means: **always using the latest officially published reading, recalculated live on every request** — not continuous sensor streaming (which doesn't exist at this granularity in India's current open-data infrastructure). Concretely:

- Climate data (rainfall, temperature, humidity, wind, solar radiation) is fetched fresh from NASA POWER and Open-Meteo on every AI risk prediction request.
- If live sources are unreachable, the system falls back to the district's documented baseline **and says so explicitly** in the API response (`live_rainfall_used`, `all_sources_live` fields) — it never silently presents stale data as live.
- The AI model itself runs inference fresh on every request; nothing is precomputed/cached per district.

## What still needs your input (per project plan)

These are the items flagged during the build that require you to source raw data (see the discussion log / `docs/DATA_SOURCING_GUIDE.md` for exact download links):

1. **CGWB Dynamic Groundwater Resource Assessment (UP)** — replaces the 51 estimated districts with real figures.
2. **CHIRPS raw rainfall rasters + UP boundary shapefile** — enables real IDW/Kriging rainfall interpolation instead of the current NASA POWER point-API baseline.
3. **SRTM DEM tiles** — enables real watershed delineation in QGIS instead of the OpenTopoData point-API baseline.
4. **Sentinel-2 raw imagery + SNAP** — enables genuine supervised land-cover classification (the real substitute for the paid ERDAS Imagine tool named in Section 8), replacing the current zone-based CN/soil-group lookup.

The system is fully functional today using free live-API baselines (clearly labeled as such); the above upgrades replace those baselines with genuine raw-data GIS/remote-sensing processing, which is the difference between "calling an API" and "doing remote sensing," as agreed during project design.

## Local development

### Backend
```bash
cd backend
pip install -r requirements.txt
python app/ml/train_model.py   # trains and saves the risk model (run once)
uvicorn app.main:app --reload --port 8000
```
Visit `http://localhost:8000/docs` for interactive API documentation.

### Frontend
Open `frontend/index.html` directly in a browser, or serve it:
```bash
cd frontend
python3 -m http.server 5500
```
The frontend auto-detects `localhost` and points to `http://localhost:8000/api/v1`.

## Deployment

### Backend → Render
1. Push this repo to GitHub.
2. On Render: New → Web Service → connect this repo.
3. Render will detect `render.yaml` automatically (root directory: `backend`).
4. After deploy, copy your Render URL (e.g. `https://up-water-resource-api.onrender.com`).

### Frontend → Netlify
1. Update `frontend/js/config.js`: replace the placeholder Render URL with your actual one.
2. On Netlify: New site from Git → connect this repo → publish directory `frontend`.
3. On Render, set the `FRONTEND_URL` environment variable to your Netlify domain (for CORS).

## API reference (key endpoints)

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/v1/districts` | GET | All 75 UP districts with baseline data |
| `/api/v1/districts/geojson` | GET | Same, as GeoJSON for map rendering |
| `/api/v1/runoff/scs-cn` | POST | SCS-CN runoff (Section 9 Step 2B) |
| `/api/v1/surface-water/availability` | POST | SWA = RF+RS+WS+PS (Step 2C) |
| `/api/v1/groundwater/recharge` | POST | WTF recharge method (Step 3B) |
| `/api/v1/groundwater/availability` | POST | GWA = Recharge-Extraction (Step 3C) |
| `/api/v1/et/penman-monteith` | POST | FAO-56 reference ET (Step 4A) |
| `/api/v1/demand/total` | POST | TWR = AWR+DWR+IWR+LWR+EWR (Step 4D) |
| `/api/v1/water-balance` | POST | NWB = TWA-TWR (Step 6) |
| `/api/v1/analyze/full` | POST | Full Section 9 pipeline chained |
| `/api/v1/predict/risk` | POST | AI risk prediction (any lat/lon) |
| `/api/v1/predict/risk/by-district/{name}` | GET | AI risk prediction (named district) |
| `/api/v1/crop/recommend` | POST | AI-driven crop rotation advisory |

Full interactive docs at `/docs` once running.

## Section 5 objective compliance

| Objective | Implementation |
|---|---|
| 1. Surface water availability | `services/surface_water.py` — rainfall analysis, SCS-CN, SWA |
| 2. Groundwater availability | `services/groundwater.py` — WTF recharge, GWA, depletion projection |
| 3. Sector-wise water requirement | `services/water_demand.py` — Agri/Domestic/Industrial/**Livestock**/Ecological |
| 4. GIS integration | `services/gis_spatial.py` + Leaflet frontend map |
| 5. Surplus/deficit identification | `services/water_balance.py` — NWB classification |
| 6. Sustainable management strategy | Severity-tied recommendations in `water_balance.py`, plus the crop/cure engines as additional features |

## Tech stack (Section 8 compliance)

| Section 8 tool | What we use | Why |
|---|---|---|
| ArcGIS / QGIS | QGIS (free, GPL) | Spatial overlay — see `docs/REMOTE_SENSING_PIPELINE.md` |
| Google Earth Engine | GEE free tier | Satellite imagery pulls at UP scale |
| ERDAS Imagine | **SNAP** (ESA, free) | Real image classification substitute |
| SWAT / HEC-HMS | SWAT (public domain) | Watershed rainfall-runoff modeling |
| MODFLOW | MODFLOW + FloPy | Groundwater flow simulation |
| Excel/R/Python | Python (this backend) | Implementation language |

## License / Author

Built for academic/research submission. GitHub: [Singh-ujj](https://github.com/Singh-ujj)
