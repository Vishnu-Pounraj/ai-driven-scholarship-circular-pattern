const BASE_URL = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

export function getToken() {
  return localStorage.getItem("sp_token");
}

export function setToken(token) {
  if (token) {
    localStorage.setItem("sp_token", token);
  } else {
    localStorage.removeItem("sp_token");
  }
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = { ...(options.headers || {}) };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData) && options.body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(data.detail || `Request failed (${res.status})`);
    err.status = res.status;
    throw err;
  }
  return data;
}

export const api = {
  health: () => request("/api/health"),

  // Auth
  register: (payload) =>
    request("/api/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload) =>
    request("/api/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  me: () => request("/api/auth/me"),

  // Profile
  getProfile: () => request("/api/profile"),
  updateProfile: (payload) =>
    request("/api/profile", { method: "PUT", body: JSON.stringify(payload) }),

  // Scholarships
  listScholarships: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") qs.set(k, String(v));
    });
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request(`/api/scholarships${suffix}`);
  },
  getScholarship: (id) => request(`/api/scholarships/${id}`),

  // Circulars
  listCirculars: () => request("/api/circulars"),
  uploadCircularPdf: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/api/circulars/upload", { method: "POST", body: form });
  },
  parseCircularUrl: (payload) =>
    request("/api/circulars/url", { method: "POST", body: JSON.stringify(payload) }),
  parseCircularText: (payload) =>
    request("/api/circulars/text", { method: "POST", body: JSON.stringify(payload) }),

  // Applications & Checklists
  listApplications: () => request("/api/applications"),
  saveApplication: (payload) =>
    request("/api/applications", { method: "POST", body: JSON.stringify(payload) }),
  updateApplication: (id, payload) =>
    request(`/api/applications/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  deleteApplication: (id) => request(`/api/applications/${id}`, { method: "DELETE" }),
  toggleChecklist: (appId, docId, isReady) =>
    request(`/api/applications/${appId}/checklist/${docId}`, {
      method: "PATCH",
      body: JSON.stringify({ is_ready: isReady }),
    }),

  // Notifications
  listNotifications: () => request("/api/notifications"),
  scanDeadlines: () => request("/api/notifications/scan-deadlines", { method: "POST" }),
  markNotificationRead: (id) =>
    request(`/api/notifications/${id}/read`, { method: "PATCH" }),
  markAllNotificationsRead: () =>
    request("/api/notifications/read-all", { method: "POST" }),

  // Admin
  adminReviewQueue: () => request("/api/admin/review-queue"),
  adminUpdateScholarship: (id, payload) =>
    request(`/api/admin/scholarships/${id}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  adminDeleteScholarship: (id) =>
    request(`/api/admin/scholarships/${id}`, { method: "DELETE" }),
};
