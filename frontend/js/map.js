// ============================================================
// MAP — Leaflet-based UP district map with risk-track layer toggling
// ============================================================
const MapModule = (() => {
  let map = null;
  let markersLayer = null;
  let districtData = [];
  let activeLayer = "groundwater";
  let activeZones = new Set(["gangetic_plain", "western_belt", "bundelkhand", "terai"]);

  const STATUS_COLOR = {
    "Safe": "#2ea374",
    "Semi-Critical": "#e3a23c",
    "Critical": "#d9622b",
    "Over-Exploited": "#d23f4f",
  };

  function colorForDistrict(d) {
    if (activeLayer === "groundwater") {
      return STATUS_COLOR[d.cgwb_status] || "#6f7991";
    }
    if (activeLayer === "drought") {
      return d.drought_prone ? "#e3a23c" : "#2a3f63";
    }
    if (activeLayer === "flood") {
      return d.flood_prone ? "#4a9fd8" : "#2a3f63";
    }
    return "#6f7991";
  }

  function radiusForDistrict(d) {
    if (activeLayer === "groundwater") {
      // larger marker = higher extraction pressure
      return 6 + Math.min(10, d.extraction_pct / 15);
    }
    return 8;
  }

  function init() {
    map = L.map("map", {
      zoomControl: true,
      attributionControl: true,
    }).setView(CONFIG.UP_CENTER, CONFIG.UP_DEFAULT_ZOOM);

    L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_matter/{z}/{x}/{y}{r}.png", {
      attribution: '&copy; <a href="https://carto.com/attributions">CARTO</a> &copy; OpenStreetMap contributors',
      subdomains: "abcd",
      maxZoom: 19,
    }).addTo(map);

    markersLayer = L.layerGroup().addTo(map);

    return map;
  }

  function setDistricts(districts) {
    districtData = districts;
    render();
  }

  function render() {
    markersLayer.clearLayers();
    districtData
      .filter((d) => activeZones.has(d.zone))
      .forEach((d) => {
        const marker = L.circleMarker([d.lat, d.lon], {
          radius: radiusForDistrict(d),
          fillColor: colorForDistrict(d),
          color: "rgba(255,255,255,0.85)",
          weight: 1.5,
          fillOpacity: 0.85,
          className: "up-marker",
        });

        marker.bindTooltip(
          `<strong>${d.name}</strong><br>${d.cgwb_status} &middot; ${d.extraction_pct}% extraction`,
          { sticky: true }
        );

        marker.on("click", () => {
          if (window.PanelModule) window.PanelModule.open(d);
        });

        marker.addTo(markersLayer);
      });
  }

  function setLayer(layerName) {
    activeLayer = layerName;
    render();
  }

  function setZoneFilter(zones) {
    activeZones = new Set(zones);
    render();
  }

  function flyToDistrict(d) {
    map.flyTo([d.lat, d.lon], 9, { duration: 0.6 });
  }

  return { init, setDistricts, setLayer, setZoneFilter, flyToDistrict, getMap: () => map };
})();
