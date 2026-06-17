// ============================================================
// APP — initialization: loads districts, wires up controls
// ============================================================
window.PanelModule = PanelModule;
window.MapModule = MapModule;

let ALL_DISTRICTS = [];

async function checkAPIHealth() {
  const ok = await API.checkHealth();
  const dot = document.getElementById("api-dot");
  const text = document.getElementById("api-status-text");
  if (ok) {
    dot.classList.add("online");
    dot.classList.remove("offline");
    text.textContent = "Backend online";
  } else {
    dot.classList.add("offline");
    dot.classList.remove("online");
    text.textContent = "Backend unreachable — check API URL";
  }
}

async function loadDistricts() {
  try {
    const data = await API.getAllDistricts();
    ALL_DISTRICTS = data.districts;
    MapModule.setDistricts(ALL_DISTRICTS);

    const overExploited = ALL_DISTRICTS.filter((d) => d.cgwb_status === "Over-Exploited").length;
    document.getElementById("tb-overexploited").textContent = overExploited;
    document.getElementById("tb-verified").textContent = data.verified_count + "/" + data.total;
  } catch (e) {
    console.error("Failed to load districts:", e);
    document.getElementById("tb-overexploited").textContent = "—";
  }
}

function bindLayerToggles() {
  document.querySelectorAll(".layer-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".layer-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      MapModule.setLayer(btn.dataset.layer);
    });
  });
}

function bindZoneFilters() {
  const checkboxes = document.querySelectorAll(".zone-cb");
  checkboxes.forEach((cb) => {
    cb.addEventListener("change", () => {
      const active = Array.from(checkboxes).filter((c) => c.checked).map((c) => c.value);
      MapModule.setZoneFilter(active);
    });
  });
}

function bindSearch() {
  const input = document.getElementById("search-input");
  const resultsBox = document.getElementById("search-results");

  input.addEventListener("input", () => {
    const q = input.value.trim().toLowerCase();
    if (q.length < 2) {
      resultsBox.innerHTML = "";
      return;
    }
    const matches = ALL_DISTRICTS.filter((d) => d.name.toLowerCase().includes(q)).slice(0, 8);
    resultsBox.innerHTML = matches.map((d) =>
      `<div class="search-result-item" data-name="${d.name}">${d.name} <span style="color:var(--text-2)">— ${d.division}</span></div>`
    ).join("");

    resultsBox.querySelectorAll(".search-result-item").forEach((item) => {
      item.addEventListener("click", () => {
        const district = ALL_DISTRICTS.find((d) => d.name === item.dataset.name);
        if (district) {
          MapModule.flyToDistrict(district);
          PanelModule.open(district);
          resultsBox.innerHTML = "";
          input.value = "";
        }
      });
    });
  });
}

async function init() {
  MapModule.init();
  PanelModule.bindEvents();
  bindLayerToggles();
  bindZoneFilters();
  bindSearch();
  await checkAPIHealth();
  await loadDistricts();
}

document.addEventListener("DOMContentLoaded", init);
