import axios from "axios";

// Tokens live in sessionStorage (cleared when the tab closes). Nothing sensitive is logged.
const api = axios.create({ baseURL: "/api" });
const KEY = "apaarsetu.session";

export const session = {
  get() { try { return JSON.parse(sessionStorage.getItem(KEY) || "null"); } catch { return null; } },
  set(v: any) { sessionStorage.setItem(KEY, JSON.stringify(v)); },
  clear() { sessionStorage.removeItem(KEY); },
};

api.interceptors.request.use((cfg) => {
  const s = session.get();
  if (s?.access_token) cfg.headers.Authorization = `Bearer ${s.access_token}`;
  return cfg;
});

let refreshing: Promise<string | null> | null = null;
api.interceptors.response.use(
  (r) => r,
  async (err) => {
    const orig = err.config;
    const s = session.get();
    if (err.response?.status === 401 && s?.refresh_token && !orig._retry && !orig.url.includes("/auth/")) {
      orig._retry = true;
      refreshing ||= axios.post("/api/auth/refresh", {}, { headers: { Authorization: `Bearer ${s.refresh_token}` } })
        .then((r) => { session.set({ ...s, access_token: r.data.access_token }); return r.data.access_token as string; })
        .catch(() => { session.clear(); window.location.href = "/"; return null; })
        .finally(() => { refreshing = null; });
      const t = await refreshing;
      if (t) { orig.headers.Authorization = `Bearer ${t}`; return api(orig); }
    }
    return Promise.reject(err);
  }
);

export const errMsg = (e: any) => e?.response?.data?.error || (e?.response?.data?.details || []).join("; ") || "Something went wrong. Please try again.";

export async function download(url: string, filename: string, params?: any) {
  const r = await api.get(url, { params, responseType: "blob" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(r.data); a.download = filename; a.click();
  URL.revokeObjectURL(a.href);
}

export default api;
