# Data Sourcing Guide — Replacing Estimated Data with Real Section 7/8 Sources

This guide lists exactly where to get the raw data that upgrades this project
from "live-API baseline" to genuine remote-sensing/GIS analysis, as discussed
during project design. Each item links to the real, free, official source.

## 1. CGWB Dynamic Groundwater Resource Assessment (Uttar Pradesh)
**Fixes:** the 51 "estimated" districts in `backend/app/data/up_districts.py`
**Where:** https://cgwb.gov.in/en/document-category/ground-water-year-book
**What to do:** Download the latest UP-specific PDF report. It contains a
district-wise table with recharge, extraction, and CGWB category (Safe /
Semi-Critical / Critical / Over-Exploited) for every district. Update the
`UP_DISTRICTS` list with real `extraction_pct` and `cgwb_status` values, and
move those districts from `_VERIFIED_DISTRICTS` set entries... actually they
already need to be ADDED to that set once sourced.
**Then:** re-run `python app/ml/train_model.py` to retrain on the improved data.

## 2. CHIRPS Rainfall (raw gridded rasters)
**Fixes:** rainfall_stress_score currently uses a 4-bucket zone proxy
**Where:** https://data.chc.ucsb.edu/products/CHIRPS-2.0/ (direct file server, no signup)
**Format:** `.tif.gz` monthly/annual global rasters
**What to do:** Download for your date range, clip to UP boundary (see #5),
then run IDW or Kriging interpolation in QGIS to get per-taluk rainfall values.

## 3. UP Administrative Boundary (district/taluk shapefile)
**Needed for:** clipping CHIRPS rasters, taluk-level map polygons (currently
the map uses district center points only, not actual taluk boundary shapes)
**Where:** https://github.com/datameet/maps (DataMeet open India geo data)
**Alternative:** https://www.diva-gis.org/gdata (select India, state level)

## 4. SRTM DEM (raw elevation tiles)
**Fixes:** currently using OpenTopoData point-API (works, but not real GIS processing)
**Where:** https://dwtkns.com/srtm30m/ (simple tile picker, no login) or
https://earthexplorer.usgs.gov/ (official USGS source, free signup)
**What to do:** Download tiles covering UP's bounding box (lat 23.8-30.4N,
lon 77.0-84.6E), use QGIS for watershed delineation, slope, drainage density.

## 5. Sentinel-2 Imagery (for SNAP classification)
**Fixes:** replaces the zone-based CN/soil-group lookup table with real
classified land cover per taluk
**Where:** https://browser.dataspace.copernicus.eu/ (official Copernicus
Data Space Ecosystem, free signup)
**What to do:** Search UP coordinates + date range, download L2A scenes,
process in SNAP (compute NDVI/NDWI, run supervised classification per the
project's confirmed ERDAS substitute plan).

## 6. CWC River Discharge / NRSC Reservoir & Wetland data
**Used for:** surface water and flood risk tracks (not yet built — groundwater
risk track is complete; drought and flood tracks are the next build phase)
**Where:** India-WRIS (https://indiawris.gov.in) for historical data up to ~2020;
fresher data requires the telemetry/rating-curve workaround discussed during
project research (cite: published academic methodology, not an official API).

## Priority order
1. CGWB report — highest impact, no GIS skills needed, just PDF reading.
2. UP boundary shapefile — unlocks everything else (needed for clipping).
3. CHIRPS rainfall — second-highest impact on model accuracy.
4. SRTM DEM — needed for watershed delineation, flood elevation factor.
5. Sentinel-2 + SNAP — most time-intensive, highest "remote sensing" credibility gain.
6. CWC/NRSC — only needed once you build the drought/flood risk tracks.
