export const dt = (s?: string) => (s ? new Date(s + (s.endsWith("Z") ? "" : "Z")).toLocaleString() : "—");
export const label = (s?: string) => (s ? s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()) : "—");
export const PALETTE = ["#123B65", "#1976D2", "#13A89E", "#F59E0B", "#DC2626", "#7C3AED", "#64748B"];
