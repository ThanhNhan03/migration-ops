const API_BASE = window.MIGRATIONOPS_API_BASE || "http://127.0.0.1:8765/api";

async function request(path, options = {}) {
  let res;
  try {
    res = await fetch(API_BASE + path, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
  } catch (err) {
    throw new Error(
      "Cannot reach the MigrationOps backend at " +
        API_BASE +
        ". Is it running? (npm run backend)"
    );
  }
  const isJson = res.headers.get("content-type")?.includes("application/json");
  const body = isJson ? await res.json() : await res.text();
  if (!res.ok) {
    throw new Error((body && body.detail) || res.statusText);
  }
  return body;
}

export const api = {
  health: () => request("/health"),
  providers: () => request("/providers"),
  getState: () => request("/state"),
  reset: () => request("/reset", { method: "POST" }),
  runDiscovery: () => request("/discovery", { method: "POST" }),
  runConversion: (body) =>
    request("/conversion", { method: "POST", body: JSON.stringify(body) }),
  runValidation: () => request("/validation", { method: "POST" }),
  runReport: () => request("/report", { method: "POST" }),
};
