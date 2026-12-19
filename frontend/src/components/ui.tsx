import { createContext, useContext, useState, ReactNode, ButtonHTMLAttributes, forwardRef, InputHTMLAttributes } from "react";
import { Loader2, X, CheckCircle2, AlertTriangle, Inbox } from "lucide-react";
import { label } from "../utils/format";

/* ---------- toasts ---------- */
const ToastCtx = createContext<(m: string, t?: "ok" | "err") => void>(() => {});
export const useToast = () => useContext(ToastCtx);
export function ToastProvider({ children }: { children: ReactNode }) {
  const [t, setT] = useState<{ m: string; t: "ok" | "err" } | null>(null);
  const push = (m: string, type: "ok" | "err" = "ok") => { setT({ m, t: type }); setTimeout(() => setT(null), 4000); };
  return (
    <ToastCtx.Provider value={push}>
      {children}
      {t && (
        <div role="status" className={`fixed bottom-5 right-5 z-50 flex max-w-sm items-center gap-2 rounded-lg px-4 py-3 text-sm text-white shadow-lg ${t.t === "ok" ? "bg-emerald-600" : "bg-red-600"}`}>
          {t.t === "ok" ? <CheckCircle2 size={18} /> : <AlertTriangle size={18} />} {t.m}
        </div>
      )}
    </ToastCtx.Provider>
  );
}

/* ---------- basics ---------- */
export const Card = ({ children, className = "" }: { children: ReactNode; className?: string }) => (
  <div className={`rounded-xl border border-slate-200 bg-white p-5 shadow-sm ${className}`}>{children}</div>
);

type BtnProps = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "outline" | "danger" | "ghost"; busy?: boolean };
export const Button = ({ variant = "primary", busy, children, className = "", ...p }: BtnProps) => {
  const v = { primary: "bg-brand text-white hover:bg-blue-700", outline: "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50",
    danger: "bg-red-600 text-white hover:bg-red-700", ghost: "text-brand hover:bg-blue-50" }[variant];
  return (
    <button {...p} disabled={p.disabled || busy} className={`inline-flex items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold transition disabled:opacity-50 ${v} ${className}`}>
      {busy && <Loader2 className="animate-spin" size={16} />}{children}
    </button>
  );
};

const TONES: Record<string, string> = {
  green: "bg-emerald-50 text-emerald-700 ring-emerald-200", amber: "bg-amber-50 text-amber-700 ring-amber-200",
  red: "bg-red-50 text-red-700 ring-red-200", blue: "bg-blue-50 text-blue-700 ring-blue-200", slate: "bg-slate-100 text-slate-600 ring-slate-200",
};
const MAP: Record<string, string> = {
  verified_demo: "green", valid: "green", submitted: "green", approved: "green", granted: "green", resolved: "green", Active: "green", confirmed: "red", explained: "green",
  pending: "amber", warning: "amber", manual_review: "amber", duplicate_suspected: "amber", open: "amber", medium: "amber", under_review: "blue", low: "blue", info: "blue",
  rejected: "red", needs_correction: "red", failed: "red", error: "red", high: "red", declined: "red", withdrawn: "red", escalated: "red",
  draft: "slate", unchecked: "slate", dismissed: "slate",
};
export const Badge = ({ value, tone }: { value?: string | null; tone?: string }) => (
  <span className={`inline-block whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ${TONES[tone || MAP[value || ""] || "slate"]}`}>{label(value || "")}</span>
);

export const Stat = ({ title, value, sub, tone = "navy" }: { title: string; value: ReactNode; sub?: string; tone?: "navy" | "teal" | "amber" | "red" | "green" }) => {
  const c = { navy: "text-navy", teal: "text-teal", amber: "text-amber-600", red: "text-red-600", green: "text-emerald-600" }[tone];
  return (
    <Card className="!p-4">
      <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{title}</div>
      <div className={`mt-1 text-2xl font-bold ${c}`}>{value}</div>
      {sub && <div className="mt-0.5 text-xs text-slate-500">{sub}</div>}
    </Card>
  );
};

export const Spinner = () => <div className="flex justify-center p-10 text-brand"><Loader2 className="animate-spin" /></div>;
export const Empty = ({ text = "Nothing to show yet." }: { text?: string }) => (
  <div className="flex flex-col items-center gap-2 p-8 text-slate-400"><Inbox /> <span className="text-sm">{text}</span></div>
);
export const ErrorBox = ({ msg }: { msg: string }) => (
  <div role="alert" className="flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700"><AlertTriangle size={16} />{msg}</div>
);
export function Async({ loading, error, children }: { loading: boolean; error: string; children: ReactNode }) {
  if (loading) return <Spinner />;
  if (error) return <ErrorBox msg={error} />;
  return <>{children}</>;
}
export const PageHeader = ({ title, sub, actions }: { title: string; sub?: string; actions?: ReactNode }) => (
  <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
    <div><h1 className="text-2xl font-bold text-navy">{title}</h1>{sub && <p className="text-sm text-slate-500">{sub}</p>}</div>
    <div className="flex gap-2">{actions}</div>
  </div>
);

export const Input = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement> & { label: string; error?: string }>(
  ({ label: l, error, ...p }, ref) => (
    <label className="block text-sm">
      <span className="mb-1 block font-medium text-slate-700">{l}</span>
      <input ref={ref} {...p} aria-invalid={!!error} className={`w-full rounded-lg border px-3 py-2 text-sm focus:border-brand focus:outline-none ${error ? "border-red-400" : "border-slate-300"}`} />
      {error && <span className="mt-1 block text-xs text-red-600">{error}</span>}
    </label>
  )
);

export const Select = ({ label: l, value, onChange, options, all }: { label?: string; value: string; onChange: (v: string) => void; options: string[]; all?: string }) => (
  <label className="block text-sm">
    {l && <span className="mb-1 block font-medium text-slate-700">{l}</span>}
    <select value={value} onChange={(e) => onChange(e.target.value)} className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm">
      {all !== undefined && <option value="">{all}</option>}
      {options.map((o) => <option key={o} value={o}>{label(o) === o ? o : o}</option>)}
    </select>
  </label>
);

export function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  return (
    <div className="fixed inset-0 z-40 flex items-center justify-center bg-slate-900/50 p-4" role="dialog" aria-modal="true" aria-label={title}>
      <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-xl bg-white p-6 shadow-xl">
        <div className="mb-4 flex items-center justify-between"><h2 className="text-lg font-bold text-navy">{title}</h2>
          <button onClick={onClose} aria-label="Close" className="rounded p-1 hover:bg-slate-100"><X size={18} /></button></div>
        {children}
      </div>
    </div>
  );
}

export interface Col { key: string; label: string; render?: (row: any) => ReactNode }
export function DataTable({ cols, rows, empty }: { cols: Col[]; rows: any[]; empty?: string }) {
  if (!rows?.length) return <Empty text={empty} />;
  return (
    <div className="overflow-x-auto rounded-lg border border-slate-200">
      <table className="w-full text-left text-sm">
        <thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr>{cols.map((c) => <th key={c.key} className="px-3 py-2 font-semibold">{c.label}</th>)}</tr></thead>
        <tbody>{rows.map((r, i) => (
          <tr key={r.id ?? i} className="border-t border-slate-100 hover:bg-slate-50">
            {cols.map((c) => <td key={c.key} className="px-3 py-2 align-top">{c.render ? c.render(r) : (r[c.key] ?? "—")}</td>)}
          </tr>))}</tbody>
      </table>
    </div>
  );
}

export const Notice = ({ children, tone = "blue" }: { children: ReactNode; tone?: "blue" | "amber" }) => (
  <div className={`rounded-lg border p-3 text-sm ${tone === "blue" ? "border-blue-200 bg-blue-50 text-blue-800" : "border-amber-200 bg-amber-50 text-amber-800"}`}>{children}</div>
);
