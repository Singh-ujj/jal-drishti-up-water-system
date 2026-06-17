// ============================================================
// API CLIENT — thin wrapper around fetch calls to the FastAPI backend
// ============================================================
const API = {
  async get(path) {
    const r = await fetch(CONFIG.API_BASE + path);
    if (!r.ok) throw new Error(`API error ${r.status}: ${await r.text()}`);
    return r.json();
  },

  async post(path, body) {
    const r = await fetch(CONFIG.API_BASE + path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!r.ok) {
      const errBody = await r.json().catch(() => ({ detail: `HTTP ${r.status}` }));
      throw new Error(errBody.detail || `API error ${r.status}`);
    }
    return r.json();
  },

  async checkHealth() {
    try {
      const r = await fetch(CONFIG.HEALTH_URL);
      return r.ok;
    } catch (e) {
      return false;
    }
  },

  getAllDistricts() { return this.get("/districts"); },
  getDistrictsGeoJSON() { return this.get("/districts/geojson"); },
  getDistrict(name) { return this.get(`/districts/${encodeURIComponent(name)}`); },

  runWaterBalance(payload) { return this.post("/water-balance", payload); },
  runFullAnalysis(payload) { return this.post("/analyze/full", payload); },
  predictRisk(payload) { return this.post("/predict/risk", payload); },
  predictRiskByDistrict(name) { return this.get(`/predict/risk/by-district/${encodeURIComponent(name)}`); },
  recommendCrop(payload) { return this.post("/crop/recommend", payload); },
};
