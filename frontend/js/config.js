// ============================================================
// CONFIG — set this to your deployed Render backend URL once live.
// During local development, point to localhost:8000.
// ============================================================
const CONFIG = {
  // IMPORTANT: replace with your actual Render URL after deployment, e.g.
  // "https://up-water-resource-api.onrender.com/api/v1"
  API_BASE: (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1")
    ? "http://localhost:8000/api/v1"
    : "https://jal-drishti-up-water-system.onrender.com/api/v1",

  HEALTH_URL: (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1")
    ? "http://localhost:8000/health"
    : "https://jal-drishti-up-water-system.onrender.com/health",

  UP_CENTER: [27.0, 80.5],
  UP_DEFAULT_ZOOM: 6.6,
};
