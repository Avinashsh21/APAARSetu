import { useState } from "react";
import { Navigate } from "react-router-dom";
import { Eye, EyeOff, Download, ShieldCheck } from "lucide-react";
import api, { download, errMsg } from "../../services/api";
import { useApi } from "../../hooks/useApi";
import { Async, Badge, Button, Card, DataTable, Input, Notice, PageHeader, Select, useToast } from "../../components/ui";
import { dt, label } from "../../utils/format";

const FIELDS = ["full_name", "date_of_birth", "course", "branch", "academic_year", "admission_category", "semester", "other"];

export default function StudentHome() {
  const toast = useToast();
  const P = useApi("/student/profile"), H = useApi("/student/verification-history"), C = useApi("/student/consent"),
    A = useApi("/student/access-history"), N = useApi("/student/notifications"), R = useApi("/student/correction-requests");
  const [full, setFull] = useState<string | null>(null);
  const [cr, setCr] = useState({ record_id: "", field_name: "course", requested_value: "", reason: "" });
  const reloadAll = () => [P, H, C, A, N, R].forEach((x) => x.reload());

  const p = P.data;
  if (p && !p.onboarded && p.consent_status !== "declined") return <Navigate to="/student/onboarding" replace />;

  const reveal = async () => {
    if (full) return setFull(null);
    try { setFull((await api.get("/student/apaar")).data.apaar_id); setTimeout(() => setFull(null), 15000); } catch (e) { toast(errMsg(e), "err"); }
  };
  const consent = async (action: string) => { try { await api.post("/student/consent", { action }); toast(`Consent ${action}ed`); reloadAll(); } catch (e) { toast(errMsg(e), "err"); } };
  const sendCorrection = async () => {
    try { await api.post("/student/correction-request", { ...cr, record_id: Number(cr.record_id || p.record?.id) }); toast("Correction request sent to your institution"); setCr({ ...cr, requested_value: "", reason: "" }); R.reload(); }
    catch (e) { toast(errMsg(e), "err"); }
  };
  const granted = p?.consent_status === "granted";

  return (
    <Async loading={P.loading} error={P.error}>
      {p && <div className="space-y-5">
        <PageHeader title={`Welcome, ${p.name}`} sub="Your APAAR-linked academic identity" actions={
          granted && p.onboarded ? <Button variant="outline" onClick={() => download("/student/summary.pdf", "student-record-summary-DEMO.pdf").catch((e) => toast(errMsg(e), "err"))}><Download size={16} /> Download record summary</Button> : undefined} />
        {!p.onboarded && <Notice tone="amber">APAAR-dependent features are off because consent was declined or not completed. <Button variant="ghost" onClick={() => consent("grant")}>Give consent</Button> then re-run <a href="/student/onboarding" className="underline">APAAR linking</a>.</Notice>}

        <div className="grid gap-4 md:grid-cols-3">
          <Card>
            <div className="text-xs font-semibold uppercase text-slate-500">Profile completion</div>
            <div className="mt-2 h-3 rounded-full bg-slate-200"><div className="h-3 rounded-full bg-teal" style={{ width: `${p.profile_completion}%` }} /></div>
            <div className="mt-1 text-sm font-semibold text-navy">{p.profile_completion}%</div>
          </Card>
          <Card className="md:col-span-2 !bg-navy !text-white">
            <div className="flex items-center justify-between"><div className="text-xs font-semibold uppercase text-blue-200">APAAR ID</div>
              {p.onboarded && <button onClick={reveal} className="flex items-center gap-1 text-xs text-blue-200 hover:text-white">{full ? <EyeOff size={14} /> : <Eye size={14} />} {full ? "Hide" : "Reveal (logged)"}</button>}</div>
            <div className="mt-1 font-mono text-2xl tracking-widest">{p.onboarded ? (full || p.apaar_masked) : "Not linked"}</div>
            <div className="mt-2 flex items-center gap-2 text-sm"><ShieldCheck size={16} /> {p.onboarded ? p.apaar_status_label : "Pending Verification"}</div>
            <div className="mt-1 text-xs text-blue-200">{p.demo_notice}</div>
          </Card>
        </div>

        {p.onboarded && p.record && <div className="grid gap-4 md:grid-cols-2">
          <Card><h2 className="mb-2 font-bold text-navy">Institution</h2>
            <dl className="grid grid-cols-2 gap-y-1 text-sm"><dt className="text-slate-500">Name</dt><dd>{p.record.institution}</dd><dt className="text-slate-500">Institution ID</dt><dd>{p.record.institution_id}</dd><dt className="text-slate-500">Student ID</dt><dd>{p.record.student_id}</dd><dt className="text-slate-500">Enrollment</dt><dd><Badge value={p.record.enrollment_status} /></dd></dl></Card>
          <Card><h2 className="mb-2 font-bold text-navy">Academic information</h2>
            <dl className="grid grid-cols-2 gap-y-1 text-sm"><dt className="text-slate-500">Course</dt><dd>{p.record.course}</dd><dt className="text-slate-500">Branch</dt><dd>{p.record.branch}</dd><dt className="text-slate-500">Academic year</dt><dd>{p.record.academic_year}</dd><dt className="text-slate-500">Admission year</dt><dd>{p.record.admission_year}</dd><dt className="text-slate-500">Semester</dt><dd>{p.record.semester}</dd><dt className="text-slate-500">Record status</dt><dd><Badge value={p.record.verification_status} /></dd></dl></Card>
        </div>}

        <Card><h2 className="mb-2 font-bold text-navy">Verification history</h2>
          <DataTable cols={[{ key: "timestamp", label: "When", render: (r) => dt(r.timestamp) }, { key: "kind", label: "Type", render: (r) => label(r.kind) }, { key: "status", label: "Status", render: (r) => <Badge value={r.status} /> }, { key: "reason", label: "Note" }]} rows={H.data?.history || []} empty="No verification activity yet." /></Card>

        <div className="grid gap-4 md:grid-cols-2">
          <Card className="space-y-2"><h2 className="font-bold text-navy">Consent management</h2>
            <div className="text-sm">Current: <Badge value={p.consent_status === "none" ? "pending" : p.consent_status} /> {p.consent_version && <span className="text-xs text-slate-500">version {p.consent_version}</span>}</div>
            <div className="flex gap-2">{granted ? <Button variant="danger" onClick={() => consent("withdraw")}>Withdraw consent</Button> : <Button onClick={() => consent("grant")}>Give consent</Button>}</div>
            <DataTable cols={[{ key: "timestamp", label: "When", render: (r) => dt(r.timestamp) }, { key: "status", label: "Action", render: (r) => <Badge value={r.status} /> }, { key: "version", label: "v" }]} rows={C.data?.history || []} /></Card>
          <Card><h2 className="mb-2 font-bold text-navy">Who accessed my record</h2>
            <DataTable cols={[{ key: "timestamp", label: "When", render: (r) => dt(r.timestamp) }, { key: "by_role", label: "Role", render: (r) => label(r.by_role) }, { key: "action", label: "Action", render: (r) => label(r.action) }]} rows={A.data?.history || []} empty="No access by others recorded." /></Card>
        </div>

        {p.onboarded && <Card className="space-y-3"><h2 className="font-bold text-navy">Request a correction</h2>
          <p className="text-sm text-slate-500">Admission and enrolment data is controlled by your institution. Send a request and they will review it.</p>
          <div className="grid gap-3 md:grid-cols-3">
            <Select label="Record" value={cr.record_id || String(p.record?.id)} onChange={(v) => setCr({ ...cr, record_id: v })} options={p.records.map((r: any) => String(r.id))} />
            <Select label="Field" value={cr.field_name} onChange={(v) => setCr({ ...cr, field_name: v })} options={FIELDS} />
            <Input label="Correct value" value={cr.requested_value} onChange={(e) => setCr({ ...cr, requested_value: e.target.value })} /></div>
          <Input label="Reason" value={cr.reason} onChange={(e) => setCr({ ...cr, reason: e.target.value })} />
          <Button onClick={sendCorrection} disabled={!cr.requested_value}>Submit request</Button>
          <DataTable cols={[{ key: "timestamp", label: "When", render: (r) => dt(r.timestamp) }, { key: "field_name", label: "Field", render: (r) => label(r.field_name) }, { key: "requested_value", label: "Requested" }, { key: "status", label: "Status", render: (r) => <Badge value={r.status} /> }, { key: "resolution_note", label: "Institution note" }]} rows={R.data?.requests || []} empty="No requests yet." /></Card>}

        <Card><h2 className="mb-2 font-bold text-navy">Notifications</h2>
          {(N.data?.notifications || []).map((n: any) => <div key={n.id} className="border-b border-slate-100 py-2 text-sm"><b>{n.title}</b> — {n.body}<div className="text-xs text-slate-400">{dt(n.timestamp)}</div></div>)}
          {!(N.data?.notifications || []).length && <div className="text-sm text-slate-400">No notifications</div>}</Card>
      </div>}
    </Async>
  );
}
