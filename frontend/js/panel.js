// ============================================================
// PANEL — district assessment slide-in, with Overview / AI Risk /
// Crop Advisory / Cure Plan tabs
// ============================================================
const PanelModule = (() => {
  let currentDistrict = null;
  let latestRiskResult = null;

  const STATUS_TO_RISK_CLASS = {
    "Safe": "risk-safe", "Semi-Critical": "risk-semi",
    "Critical": "risk-critical", "Over-Exploited": "risk-over",
  };

  function el(id) { return document.getElementById(id); }

  function open(district) {
    currentDistrict = district;
    latestRiskResult = null;

    el("overlay").classList.remove("hidden");
    el("assessment-panel").classList.remove("hidden");

    el("ap-zone-tag").textContent = formatZone(district.zone);
    el("ap-district-name").textContent = district.name;
    el("ap-division").textContent = `${district.division} Division`;

    el("ov-status").textContent = district.cgwb_status;
    el("ov-extraction").textContent = district.extraction_pct + "%";
    el("ov-crop").textContent = district.dominant_crop;
    el("ov-confidence").textContent = district.data_confidence === "verified" ? "Verified (CGWB)" : "Estimated";

    const flags = [];
    if (district.flood_prone) flags.push('<span class="ap-flag flag-flood">Flood-prone belt</span>');
    if (district.drought_prone) flags.push('<span class="ap-flag flag-drought">Drought-prone belt</span>');
    el("ov-flags").innerHTML = flags.join("");

    el("balance-results").classList.add("hidden");
    el("balance-results").innerHTML = "";
    el("ai-content").innerHTML = "";
    el("crop-content").innerHTML = "";
    el("cure-content").innerHTML = '<p class="ap-help">Run AI risk prediction first to generate a cure plan.</p>';

    switchTab("overview");
  }

  function close() {
    el("overlay").classList.add("hidden");
    el("assessment-panel").classList.add("hidden");
  }

  function formatZone(zone) {
    const map = {
      gangetic_plain: "Gangetic Alluvial Plain",
      western_belt: "Western Sugarcane Belt",
      bundelkhand: "Bundelkhand (Hard Rock)",
      terai: "Terai (Flood Belt)",
    };
    return map[zone] || zone;
  }

  function switchTab(tabName) {
    document.querySelectorAll(".ap-tab").forEach((t) => t.classList.remove("active"));
    document.querySelectorAll(".ap-tabpanel").forEach((p) => p.classList.remove("active"));
    document.querySelector(`.ap-tab[data-tab="${tabName}"]`).classList.add("active");
    el(`tab-${tabName}`).classList.add("active");
  }

  async function runWaterBalance() {
    if (!currentDistrict) return;
    const btn = el("run-balance-btn");
    btn.disabled = true;
    btn.textContent = "Running…";

    try {
      // Approximate Section 9 inputs from district baseline data, since this
      // is a quick district-level demo run (full taluk-level run uses the
      // Full Analysis form with real local survey inputs).
      const swaEstimate = 80 + (100 - currentDistrict.extraction_pct) * 0.5;
      const gwaEstimate = (100 - currentDistrict.extraction_pct) * 0.6;
      const twrEstimate = currentDistrict.extraction_pct * 0.9;

      const result = await API.runWaterBalance({
        SWA_MCM: Math.max(swaEstimate, 10),
        GWA_MCM: gwaEstimate,
        TWR_MCM: Math.max(twrEstimate, 10),
        region_name: currentDistrict.name,
        latitude: currentDistrict.lat,
        longitude: currentDistrict.lon,
      });

      renderBalanceResults(result);
    } catch (e) {
      el("balance-results").innerHTML = `<p style="color:var(--crimson);font-size:12.5px">${e.message}</p>`;
      el("balance-results").classList.remove("hidden");
    }
    btn.disabled = false;
    btn.textContent = "Run full assessment";
  }

  function renderBalanceResults(r) {
    const bannerClass = r.water_status === "SURPLUS" ? "banner-surplus" : r.water_status === "DEFICIT" ? "banner-deficit" : "banner-balanced";
    el("balance-results").innerHTML = `
      <table class="kv-table">
        <tr><td class="kv-k">Surface Water (SWA)</td><td class="kv-v">${r.surface_water_availability_SWA_MCM} MCM</td></tr>
        <tr><td class="kv-k">Groundwater (GWA)</td><td class="kv-v">${r.groundwater_availability_GWA_MCM} MCM</td></tr>
        <tr><td class="kv-k">Total Availability (TWA)</td><td class="kv-v">${r.total_water_availability_TWA_MCM} MCM</td></tr>
        <tr><td class="kv-k">Total Requirement (TWR)</td><td class="kv-v">${r.total_water_requirement_TWR_MCM} MCM</td></tr>
        <tr><td class="kv-k" style="font-weight:700;color:var(--text-0)">Net Balance (NWB)</td><td class="kv-v">${r.net_water_balance_NWB_MCM} MCM</td></tr>
      </table>
      <div class="status-banner ${bannerClass}">
        <div>
          <div class="banner-title">${r.water_status}</div>
          <div class="banner-desc">${r.recommendation}</div>
        </div>
      </div>
      <p style="font-size:10.5px;color:var(--text-2);margin-top:10px">Note: district-level demo inputs derived from baseline extraction rate. Use the Full Analysis form for survey-grade taluk inputs.</p>
    `;
    el("balance-results").classList.remove("hidden");
  }

  async function runAIRisk() {
    if (!currentDistrict) return;
    el("ai-loading").classList.remove("hidden");
    el("ai-content").innerHTML = "";
    el("run-ai-btn").disabled = true;

    try {
      const result = await API.predictRiskByDistrict(currentDistrict.name);
      latestRiskResult = result;
      renderAIResult(result);
    } catch (e) {
      el("ai-content").innerHTML = `<p style="color:var(--crimson);font-size:12.5px">${e.message}</p>`;
    }
    el("ai-loading").classList.add("hidden");
    el("run-ai-btn").disabled = false;
  }

  function renderAIResult(r) {
    const riskClass = STATUS_TO_RISK_CLASS[r.risk_classification] || "risk-semi";
    const liveOk = r.live_data_sources && r.live_data_sources.all_sources_live;

    let factorsHtml = r.why_top_factors.map((f) => `
      <div class="factor-item">
        <div class="factor-name">${f.description}</div>
        <div class="factor-desc">Model-learned importance: ${(f.model_learned_importance * 100).toFixed(1)}%</div>
        <div class="factor-bar-track"><div class="factor-bar-fill" style="width:${Math.min(100, f.contribution_score * 150)}%"></div></div>
      </div>
    `).join("");

    el("ai-content").innerHTML = `
      <div class="risk-badge ${riskClass}">${r.risk_classification} &middot; ${r.model_confidence_pct}% confidence</div>
      <div class="confidence-bar-wrap">
        <div class="confidence-bar-track"><div class="confidence-bar-fill" style="width:${r.model_confidence_pct}%"></div></div>
        <div class="confidence-label">Model class probabilities: ${Object.entries(r.class_probabilities).map(([k,v]) => `${k} ${v}%`).join(" · ")}</div>
      </div>
      <div class="ap-subtitle">Why this classification</div>
      ${factorsHtml}
      <div class="data-source-note ${liveOk ? "live" : "fallback"}">
        ${liveOk
          ? "Live climate data successfully fetched from NASA POWER / Open-Meteo for this exact coordinate at request time."
          : "Live data sources were unreachable at request time; the model used the district's baseline feature values instead. Recalculation will retry live sources on next query."}
      </div>
      <p style="font-size:10.5px;color:var(--text-2);margin-top:10px">Model: ${r.model_metadata_summary.model_type} &middot; trained on ${r.model_metadata_summary.training_rows} UP districts (${r.model_metadata_summary.verified_rows} CGWB-verified, ${r.model_metadata_summary.estimated_rows} estimated) &middot; cross-val accuracy ${(r.model_metadata_summary.cross_val_accuracy*100).toFixed(1)}%</p>
    `;

    renderCurePlan(r);
  }

  function renderCurePlan(r) {
    if (!r.cure_recommendations || r.cure_recommendations.length === 0) {
      el("cure-content").innerHTML = '<p class="ap-help">No specific interventions flagged — this area shows healthy indicators.</p>';
      return;
    }
    el("cure-content").innerHTML = r.cure_recommendations.map((c, i) => `
      <div class="cure-item">
        <div class="cure-num">${i + 1}</div>
        <div class="cure-text">${c}</div>
      </div>
    `).join("");
  }

  async function runCropAdvisory() {
    if (!currentDistrict) return;
    if (!latestRiskResult) {
      el("crop-content").innerHTML = '<p style="color:var(--amber);font-size:12.5px">Run AI Risk Prediction first (see the AI Risk tab) -- the crop advisory uses the model\'s live risk severity score.</p>';
      return;
    }

    el("run-crop-btn").disabled = true;
    el("run-crop-btn").textContent = "Computing…";

    try {
      const result = await API.recommendCrop({
        current_crop: currentDistrict.dominant_crop.split("/")[0],
        risk_classification: latestRiskResult.risk_classification,
        model_confidence_pct: latestRiskResult.model_confidence_pct,
        static_reserve_MCM: 500,
        current_gwa_MCM: -(currentDistrict.extraction_pct - 100) * 0.3,
      });
      renderCropResult(result);
    } catch (e) {
      el("crop-content").innerHTML = `<p style="color:var(--crimson);font-size:12.5px">${e.message}</p>`;
    }
    el("run-crop-btn").disabled = false;
    el("run-crop-btn").textContent = "Generate crop advisory";
  }

  function renderCropResult(r) {
    if (!r.rotation_cycle_summary) {
      el("crop-content").innerHTML = '<p class="ap-help">Could not compute a realistic alternative for this crop pattern.</p>';
      return;
    }
    const rc = r.rotation_cycle_summary;
    const revenueClass = rc.revenue_change_pct >= 0 ? "positive" : "negative";

    let depletionHtml = "";
    if (r.depletion_projection) {
      const dp = r.depletion_projection;
      depletionHtml = `
        <div class="crop-card">
          <div class="crop-card-title">100-year groundwater outlook</div>
          <div class="crop-stat-row"><span class="crop-stat-k">Continuing current crop</span><span class="crop-stat-v">${dp.continuing_current_crop.years_remaining ?? "—"} years remaining</span></div>
          <div class="crop-stat-row"><span class="crop-stat-k">With recommended rotation</span><span class="crop-stat-v positive">${dp.with_recommended_rotation.years_remaining ?? "—"} years remaining</span></div>
        </div>
      `;
    }

    el("crop-content").innerHTML = `
      <div class="crop-card">
        <div class="crop-card-title">AI-computed rotation (severity score: ${r.ai_driven_rotation.effective_severity_score})</div>
        <div class="crop-pattern">${rc.pattern_description}</div>
        <div class="crop-stat-row"><span class="crop-stat-k">Water saved</span><span class="crop-stat-v positive">${rc.water_saved_pct}%</span></div>
        <div class="crop-stat-row"><span class="crop-stat-k">Avg. revenue change</span><span class="crop-stat-v ${revenueClass}">${rc.revenue_change_pct}%</span></div>
        <div class="crop-stat-row"><span class="crop-stat-k">Best alternative crop</span><span class="crop-stat-v">${r.recommended_best_alternative.crop}</span></div>
      </div>
      ${depletionHtml}
      ${rc.revenue_change_pct < -25 ? `<div class="tradeoff-warning">This rotation significantly reduces income because the alternative crop's market value is much lower than the current water-intensive crop. In practice, this level of cutback is only realistic with policy support (subsidy, MSP incentive, or procurement guarantee) -- presented here as the honest water-vs-income tradeoff, not a guaranteed-acceptable recommendation.</div>` : ""}
      <p style="font-size:10.5px;color:var(--text-2);margin-top:10px">MSP/FRP source: Government of India CACP-approved rates, 2025-26/2026-27 marketing seasons.</p>
    `;
  }

  function bindEvents() {
    el("close-panel").addEventListener("click", close);
    el("overlay").addEventListener("click", close);
    document.querySelectorAll(".ap-tab").forEach((tab) => {
      tab.addEventListener("click", () => switchTab(tab.dataset.tab));
    });
    el("run-balance-btn").addEventListener("click", runWaterBalance);
    el("run-ai-btn").addEventListener("click", runAIRisk);
    el("run-crop-btn").addEventListener("click", runCropAdvisory);
  }

  return { open, close, bindEvents };
})();
