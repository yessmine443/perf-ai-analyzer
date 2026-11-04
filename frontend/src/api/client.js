const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8001";

async function request(path, options = {}) {
  const headers = options.body ? { "Content-Type": "application/json" } : {};
  const res = await fetch(`${API_URL}${path}`, { ...options, headers });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`HTTP ${res.status} sur ${path} : ${detail}`);
  }
  return res.json();
}

export const api = {
  health: () => request("/api/health"),
  listProducts: (page = 1, size = 12) =>
    request(`/api/products?page=${page}&size=${size}`),
  getProduct: (id) => request(`/api/products/${id}`),
  search: (q) => request(`/api/search?q=${encodeURIComponent(q)}`),
  createOrder: (order) =>
    request("/api/orders", { method: "POST", body: JSON.stringify(order) }),
  salesReport: () => request("/api/reports/sales"),
};