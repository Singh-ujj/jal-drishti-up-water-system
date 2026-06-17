# Build Plan — UP Integrated Water Resource System

## Status: IN PROGRESS

### Phase 1: Foundation Data
- [x] 75 UP district dataset (coords, zone, CGWB baseline, data confidence labels)
- [ ] Taluk/tehsil-level sub-division for at least pilot districts
- [ ] UP district GeoJSON boundaries for map rendering

### Phase 2: Section 9 Methodology (7 steps) → Backend Services
- [ ] Step 1: Data collection & preprocessing service (NASA POWER, Open-Meteo, CHIRPS fetch)
- [ ] Step 2: Surface Water Assessment (rainfall analysis, SCS-CN runoff, SWA)
- [ ] Step 3: Groundwater Assessment (WTF recharge, GWA, aquifer zone logic)
- [ ] Step 4: Water Requirement Estimation (AWR, DWR, IWR, Livestock, EWR)
- [ ] Step 5: (merged into water balance) — TWA, TWR aggregation
- [ ] Step 6: Net Water Balance (NWB, surplus/deficit classification)
- [ ] Step 7: GIS-Based Spatial Analysis (thematic layer generation, weighted overlay)

### Phase 3: Additional AI Features
- [ ] Weighted risk scoring engine (groundwater/drought/flood, 3-track)
- [ ] Training data construction (CGWB-pattern + climate + crop data)
- [ ] Random Forest model training + serialization
- [ ] Risk prediction API endpoint with "why" explanation
- [ ] Crop recommendation + rotation engine
- [ ] 100-year depletion projection calculator

### Phase 4: Frontend
- [ ] Leaflet-based UP map (state → district drill-down)
- [ ] District click → popup with full assessment + AI prediction + crop advice
- [ ] Layer toggle (groundwater/drought/flood/rainfall)
- [ ] Dashboard pages for each core module

### Phase 5: Deployment
- [ ] FastAPI backend → Render config (render.yaml, requirements.txt)
- [ ] Frontend → Netlify config (netlify.toml)
- [ ] CORS, environment variables, production settings
- [ ] GitHub repo structure for Singh-ujj profile
- [ ] README with full methodology documentation
