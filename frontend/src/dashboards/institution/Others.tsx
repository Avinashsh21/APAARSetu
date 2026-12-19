import { useState } from "react";
import api, { download, errMsg } from "../../services/api";
import { useApi } from "../../hooks/useApi";
import { Async, Badge, Button, Card, DataTable, Input, PageHeader, Select, Stat, useToast, Notice } from "../../components/ui";
import { dt } from "../../utils/format";

export function Validation() {
  const toast = useToast(); const [sev, setSev] = useState("");
  const { data, loading, error, reload } = useApi("/institution/validation-results", sev ? { severity: sev } : {});
  return (
    <div className="space-y-4">
      <PageHeader title="Validation results" sub="Every flag explains the rule, reason, severity and recommended action" actions={<>
        <Select value={sev} onChange={setSev} options={["error", "warning", "info"]} all="All severities" />
        <Button variant="outline" onClick={() => download("/institution/reports", "validation_exceptions.csv", { type: "validation_exceptions" })}>Export</Button>
        <Button onClick={async () => { await api.post("/institution/validation/run"); toast("Validation re-run"); reload(); }}>Re-run validation</Button></>} />
      <Async loading={loading} error={error}>
        <DataTable rows={data?.results || []} empty="No validation issues. Nice." cols={[
          { key: "severity", label: "Severity", render: (r) => <Badge value={r.severity} /> }, { key: "rule", label: "Rule" }, { key: "category", label: "Category" },
          { key: "student_id", label: "Student", render: (r) => r.student_id ? `${r.student_id} · ${r.student_name}` : "Institution-level" },
          { key: "reason", label: "Reason" }, { key: "recommended_action", label: "Recommended action" }, { key: "detected_at", label: "Detected", render: (r) => dt(r.detected_at) }]} />
      </Async>
    </div>
  );
}

export function Submissions() {
  const toast = useToast(); const { data, loading, error, reload } = useApi("/institution/submissions"); const [busy, setBusy] = useState(false);
  const submit = async () => {
    setBusy(true);
    try { const { data: r } = await api.post("/institution/submissions"); toast(`${r.submitted} submitted, ${r.held_back} held back for errors`); reload(); } catch (e) { toast(errMsg(e), "err"); } finally { setBusy(false); }
  };
  return (
    <div className="space-y-4">
      <PageHeader title="Submissions to AICTE" actions={<Button busy={busy} onClick={submit} disabled={!data?.draft_records}>Submit {data?.draft_records ?? ""} draft records</Button>} />
      <Notice>Records are re-validated on submission. Records with error-level issues are held back and stay in draft until corrected.</Notice>
      <Async loading={loading} error={error}><div className="grid gap-3 md:grid-cols-4"><Stat title="Draft records" value={data?.draft_records} tone="amber" /></div>
        <DataTable rows={data?.submissions || []} empty="No submissions yet." cols={[{ key: "timestamp", label: "When", render: (r) => dt(r.timestamp) }, { key: "total", label: "Total" }, { key: "submitted", label: "Submitted" }, { key: "held_back", label: "Held back" }, { key: "status", label: "Status", render: (r) => <Badge value={r.status} /> }]} /></Async>
    </div>
  );
}

export function Corrections() {
  const toast = useToast(); const { data, loading, error, reload } = useApi("/institution/corrections"); const [note, setNote] = useState<Record<number, string>>({});
  const resolve = async (id: number, decision: string) => {
    try { await api.post(`/institution/corrections/${id}/resolve`, { decision, note: note[id] }); toast(`Request ${decision}`); reload(); } catch (e) { toast(errMsg(e), "err"); }
  };
  return (
    <div className="space-y-4"><PageHeader title="Student correction requests" sub="Students cannot edit admission data; they ask you to. If approved, update the record in Students." />
      <Async loading={loading} error={error}>
        <DataTable rows={data?.requests || []} empty="No correction requests." cols={[{ key: "student_name", label: "Student" }, { key: "field_name", label: "Field" }, { key: "requested_value", label: "Requested value" }, { key: "reason", label: "Reason" },
          { key: "status", label: "Status", render: (r) => <Badge value={r.status} /> },
          { key: "act", label: "Resolution", render: (r) => r.status !== "open" ? r.resolution_note : <div className="flex gap-1"><input placeholder="Note (required)" value={note[r.id] || ""} onChange={(e) => setNote({ ...note, [r.id]: e.target.value })} className="w-40 rounded border border-slate-300 px-2 text-sm" />
            <Button variant="ghost" onClick={() => resolve(r.id, "approved")}>Approve</Button><Button variant="ghost" onClick={() => resolve(r.id, "rejected")}>Reject</Button></div> }]} /></Async></div>
  );
}

export function Intake() {
  const toast = useToast(); const { data, loading, error, reload } = useApi("/institution/intake");
  const [f, setF] = useState({ academic_year: "2025-26", course: "", branch: "", approved_intake: "", supernumerary_seats: "0" });
  const save = async () => { try { await api.put("/institution/intake", f); toast("Intake saved & validation re-run"); reload(); } catch (e) { toast(errMsg(e), "err"); } };
  return (
    <div className="space-y-4"><PageHeader title="Approved intake" sub="Institution-level figures, stored once per programme and year (not repeated in every student row)" />
      <Card className="grid gap-3 md:grid-cols-6">
        <Input label="Academic year" value={f.academic_year} onChange={(e) => setF({ ...f, academic_year: e.target.value })} /><Input label="Course" value={f.course} onChange={(e) => setF({ ...f, course: e.target.value })} />
        <Input label="Branch" value={f.branch} onChange={(e) => setF({ ...f, branch: e.target.value })} /><Input label="Approved intake" type="number" value={f.approved_intake} onChange={(e) => setF({ ...f, approved_intake: e.target.value })} />
        <Input label="Supernumerary seats" type="number" value={f.supernumerary_seats} onChange={(e) => setF({ ...f, supernumerary_seats: e.target.value })} /><div className="flex items-end"><Button onClick={save}>Save</Button></div></Card>
      <Async loading={loading} error={error}><DataTable rows={data?.intake || []} cols={[{ key: "academic_year", label: "Year" }, { key: "course", label: "Course" }, { key: "branch", label: "Branch" }, { key: "approved_intake", label: "Approved intake" }, { key: "supernumerary_seats", label: "Supernumerary seats" }]} /></Async></div>
  );
}
