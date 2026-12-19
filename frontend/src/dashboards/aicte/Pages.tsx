import { useState } from "react";
import api, { download, errMsg } from "../../services/api";
import { useApi } from "../../hooks/useApi";
import { Async, Badge, Button, Card, DataTable, Input, Modal, PageHeader, Select, useToast, Notice } from "../../components/ui";
import { dt, label } from "../../utils/format";

const ask = (msg: string) => window.prompt(msg)?.trim() || "";

export function Institutions() {
  const toast = useToast(); const { data, loading, error, reload } = useApi("/aicte/institutions");
  const act = async (id: number, action: string, needReason = false) => {
    const reason = needReason ? ask(`Reason to ${action} (required):`) : "";
    if (needReason && !reason) return;
    try { await api.post(`/aicte/institutions/${id}/${action}`, { reason }); toast(`Institution ${action} done`); reload(); } catch (e) { toast(errMsg(e), "err"); }
  };
  return (
    <div className="space-y-4"><PageHeader title="Institution management" sub="Approve registrations, suspend/reactivate, flag discrepancies" />
      <Async loading={loading} error={error}>
        <DataTable rows={data?.institutions || []} cols={[
          { key: "name", label: "Institution", render: (r) => <div><b>{r.name}</b><div className="text-xs text-slate-500">{r.aicte_id} · {r.district}, {r.state}</div></div> }, { key: "inst_type", label: "Type" },
          { key: "approval_status", label: "Approval", render: (r) => <div className="flex flex-col gap-1"><Badge value={r.approval_status} />{!r.is_active && <Badge value="suspended" tone="red" />}{r.flagged && <Badge value="flagged" tone="amber" />}</div> },
          { key: "students", label: "Students" }, { key: "approved_intake", label: "Approved intake" }, { key: "pending_submission", label: "Draft records" },
          { key: "act", label: "Actions", render: (r) => <div className="flex flex-wrap gap-1">
            {r.approval_status !== "approved" && <Button variant="ghost" onClick={() => act(r.id, "approve")}>Approve</Button>}
            {r.approval_status === "pending" && <Button variant="ghost" onClick={() => act(r.id, "reject", true)}>Reject</Button>}
            {r.approval_status === "approved" && (r.is_active ? <Button variant="ghost" onClick={() => act(r.id, "suspend", true)}>Suspend</Button> : <Button variant="ghost" onClick={() => act(r.id, "reactivate")}>Reactivate</Button>)}
            {r.approval_status === "approved" && (r.flagged ? <Button variant="ghost" onClick={() => act(r.id, "unflag")}>Unflag</Button> : <Button variant="ghost" onClick={() => act(r.id, "flag", true)}>Flag</Button>)}
            <Button variant="ghost" onClick={() => download("/aicte/reports", `institution_${r.id}_enrolment.csv`, { type: "intake_vs_enrolment", institution_id: r.id })}>Report</Button></div> }]} /></Async></div>
  );
}

export function Monitoring() {
  const [q, setQ] = useState(""); const [vs, setVs] = useState(""); const [sel, setSel] = useState<any>(null);
  const opts = useApi("/aicte/filters").data;
  const { data, loading, error } = useApi("/aicte/students", { q: q || undefined, verification_status: vs || undefined });
  const open = async (id: number) => setSel((await api.get(`/aicte/students/${id}`)).data);
  return (
    <div className="space-y-4"><PageHeader title="Student record monitoring" sub="APAAR IDs are masked; opening a record is audit-logged" />
      <Card className="grid gap-3 md:grid-cols-3"><Input label="Search name / student ID / APAAR ID" value={q} onChange={(e) => setQ(e.target.value)} />
        <Select label="Verification status" value={vs} onChange={setVs} options={opts?.verification_statuses || []} all="All" /></Card>
      <Async loading={loading} error={error}>
        <p className="text-xs text-slate-500">{data?.total} records</p>
        <DataTable rows={data?.students || []} cols={[{ key: "full_name", label: "Student" }, { key: "apaar_masked", label: "APAAR ID", render: (r) => <code>{r.apaar_masked || "missing"}</code> }, { key: "student_id", label: "Student ID" }, { key: "institution", label: "Institution" },
          { key: "course", label: "Course" }, { key: "academic_year", label: "Year" }, { key: "admission_category", label: "Category" }, { key: "verification_status", label: "Verification", render: (r) => <Badge value={r.verification_status} /> },
          { key: "validation_status", label: "Validation", render: (r) => <Badge value={r.validation_status} /> }, { key: "updated_at", label: "Updated", render: (r) => dt(r.updated_at) },
          { key: "o", label: "", render: (r) => <Button variant="ghost" onClick={() => open(r.id)}>Inspect</Button> }]} /></Async>
      {sel && <Modal title={`${sel.full_name} — ${sel.student_id}`} onClose={() => setSel(null)}><div className="space-y-3 text-sm">
        <h3 className="font-bold text-navy">Validation findings</h3>{sel.issues.length ? sel.issues.map((i: any, k: number) => <div key={k} className="rounded border p-2"><Badge value={i.severity} /> <b>{i.rule}</b> — {i.reason}<div className="text-xs text-slate-500">Action: {i.recommended_action}</div></div>) : <p>None</p>}
        <h3 className="font-bold text-navy">Review history</h3>{sel.reviews.map((r: any, k: number) => <div key={k}>{dt(r.timestamp)} · <Badge value={r.status} /> {r.reason}</div>)}
        <h3 className="font-bold text-navy">Audit trail</h3>{sel.audit.map((a: any, k: number) => <div key={k} className="text-xs">{dt(a.timestamp)} · {a.role} · {a.action} {a.detail}</div>)}</div></Modal>}
    </div>
  );
}

export function Queue() {
  const toast = useToast(); const [status, setStatus] = useState("");
  const { data, loading, error, reload } = useApi("/aicte/verification/queue", status ? { status } : {});
  const [target, setTarget] = useState<any>(null); const [ns, setNs] = useState("verified_demo"); const [reason, setReason] = useState("");
  const submit = async () => {
    try { await api.post("/aicte/verification/review", { record_id: target.id, status: ns, reason }); toast("Status updated and audit-logged"); setTarget(null); setReason(""); reload(); } catch (e) { toast(errMsg(e), "err"); }
  };
  return (
    <div className="space-y-4"><PageHeader title="Verification queue" sub="Every status change records user, role, timestamp, action and reason" actions={<Select value={status} onChange={setStatus} options={data?.statuses || []} all="Not yet verified" />} />
      <Notice>“Verified in Demo” is not official APAAR verification — the adapter is a mock and is not connected to the official APAAR database.</Notice>
      <Async loading={loading} error={error}>
        <DataTable rows={data?.queue || []} empty="Queue is empty." cols={[{ key: "full_name", label: "Student" }, { key: "apaar_masked", label: "APAAR ID", render: (r) => <code>{r.apaar_masked || "missing"}</code> }, { key: "institution", label: "Institution" },
          { key: "verification_status", label: "Status", render: (r) => <Badge value={r.verification_status} /> }, { key: "validation_status", label: "Validation", render: (r) => <Badge value={r.validation_status} /> },
          { key: "a", label: "", render: (r) => <Button variant="ghost" onClick={() => { setTarget(r); setNs("verified_demo"); }}>Review</Button> }]} /></Async>
      {target && <Modal title={`Review: ${target.full_name}`} onClose={() => setTarget(null)}><div className="space-y-3">
        <Select label="New status" value={ns} onChange={setNs} options={data.statuses} /><Input label="Reason (required)" value={reason} onChange={(e) => setReason(e.target.value)} />
        <Button disabled={!reason.trim()} onClick={submit}>Save decision</Button></div></Modal>}
    </div>
  );
}

export function Duplicates() {
  const toast = useToast(); const { data, loading, error, reload } = useApi("/aicte/duplicate-records");
  const review = async (id: number, status: string) => {
    const reason = ask(`Reason for marking '${status}' (required):`); if (!reason) return;
    try { await api.post(`/aicte/duplicate-records/${id}/review`, { status, reason }); toast("Review recorded — records are never auto-merged"); reload(); } catch (e) { toast(errMsg(e), "err"); }
  };
  const side = (s: any) => <div className="text-xs"><b>{s.name}</b><div>{s.institution}</div><div>{s.student_id} · <code>{s.apaar || "no APAAR"}</code> · DOB {s.dob || "—"}</div></div>;
  return (
    <div className="space-y-4"><PageHeader title="Duplicate records" sub="Suspected matches await human review; nothing is merged automatically" />
      <Async loading={loading} error={error}>
        <DataTable rows={data?.duplicates || []} empty="No duplicates." cols={[{ key: "match_type", label: "Match type", render: (r) => label(r.match_type) }, { key: "confidence", label: "Confidence", render: (r) => `${Math.round(r.confidence * 100)}%` },
          { key: "a", label: "Record A", render: (r) => side(r.a) }, { key: "b", label: "Record B", render: (r) => side(r.b) }, { key: "status", label: "Status", render: (r) => <><Badge value={r.status} />{r.review_note && <div className="text-xs">{r.review_note}</div>}</> },
          { key: "act", label: "", render: (r) => r.status === "open" && <div className="flex gap-1"><Button variant="ghost" onClick={() => review(r.id, "confirmed")}>Confirm</Button><Button variant="ghost" onClick={() => review(r.id, "dismissed")}>Dismiss</Button></div> }]} /></Async></div>
  );
}

export function Anomalies() {
  const toast = useToast(); const { data, loading, error, reload } = useApi("/aicte/anomalies");
  const run = async () => { await api.post("/aicte/anomalies/run"); toast("Detection re-run"); reload(); };
  const review = async (id: number, review_status: string) => {
    const note = ask("Review note (required):"); if (!note) return;
    try { await api.post(`/aicte/anomalies/${id}/review`, { review_status, note }); toast("Review saved"); reload(); } catch (e) { toast(errMsg(e), "err"); }
  };
  return (
    <div className="space-y-4"><PageHeader title="Anomaly alerts" sub="Transparent rule-based checks. Alerts are prompts for human review — not findings of fraud or violation." actions={<Button variant="outline" onClick={run}>Re-run detection</Button>} />
      <Async loading={loading} error={error}>
        <DataTable rows={data?.anomalies || []} empty="No anomalies detected." cols={[{ key: "anomaly_type", label: "Type", render: (r) => label(r.anomaly_type) }, { key: "institution", label: "Institution" }, { key: "academic_year", label: "Year" },
          { key: "severity", label: "Severity", render: (r) => <Badge value={r.severity} /> }, { key: "explanation", label: "Explanation" }, { key: "review_status", label: "Review", render: (r) => <><Badge value={r.review_status} />{r.review_note && <div className="text-xs">{r.review_note}</div>}</> },
          { key: "act", label: "", render: (r) => <div className="flex flex-col gap-1"><Button variant="ghost" onClick={() => review(r.id, "under_review")}>Under review</Button><Button variant="ghost" onClick={() => review(r.id, "explained")}>Explained</Button><Button variant="ghost" onClick={() => review(r.id, "escalated")}>Escalate</Button></div> }]} /></Async></div>
  );
}

const REPORTS = ["institution_enrolment", "intake_vs_enrolment", "apaar_verification_status", "duplicate_records", "missing_apaar_ids", "category_statistics", "validation_exceptions", "submission_status"];
export function Reports() {
  const toast = useToast(); const [fmt, setFmt] = useState("csv");
  return (
    <div className="space-y-4"><PageHeader title="Reports" sub="Downloads are audit-logged. APAAR IDs are masked in every report." actions={<Select value={fmt} onChange={setFmt} options={["csv", "xlsx"]} />} />
      <div className="grid gap-3 md:grid-cols-4">{REPORTS.map((r) => <Card key={r}><div className="mb-2 font-semibold text-navy">{label(r)}</div>
        <Button variant="outline" onClick={() => download("/aicte/reports", `${r}.${fmt}`, { type: r, format: fmt }).catch((e) => toast(errMsg(e), "err"))}>Download .{fmt}</Button></Card>)}</div></div>
  );
}

export function AuditLogs() {
  const [a, setA] = useState(""); const { data, loading, error } = useApi("/aicte/audit-logs", a ? { action: a } : {});
  return (
    <div className="space-y-4"><PageHeader title="Audit logs" sub="Immutable record of sensitive actions" actions={<Input label="Filter action" value={a} onChange={(e) => setA(e.target.value.toUpperCase())} placeholder="e.g. CONSENT" />} />
      <Async loading={loading} error={error}><DataTable rows={data?.logs || []} cols={[{ key: "timestamp", label: "When", render: (r) => dt(r.timestamp) }, { key: "role", label: "Role" }, { key: "user_id", label: "User" }, { key: "action", label: "Action" }, { key: "entity", label: "Entity", render: (r) => r.entity ? `${r.entity} #${r.entity_id}` : "—" }, { key: "detail", label: "Detail" }, { key: "ip", label: "IP" }]} /></Async></div>
  );
}
