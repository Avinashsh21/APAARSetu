import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Plus, Search, FileText, Pencil, Download } from "lucide-react";
import api, { download, errMsg } from "../../services/api";
import { useApi } from "../../hooks/useApi";
import { Async, Badge, Button, Card, DataTable, ErrorBox, Input, Modal, PageHeader, Select, useToast } from "../../components/ui";

const schema = z.object({
  full_name: z.string().min(2, "Name required"), dob: z.string().min(1, "Date of birth required"),
  apaar_id: z.string().regex(/^\d{12}$/, "APAAR ID must be exactly 12 digits"), student_id: z.string().min(1, "Student ID required"),
  course: z.string().min(1, "Required"), branch: z.string().min(1, "Required"), academic_year: z.string().regex(/^20\d{2}-\d{2}$/, "Use format 2025-26"),
  admission_year: z.coerce.number().int().min(1990).max(2100), semester: z.coerce.number().int().min(1).max(12).optional(),
  admission_date: z.string().optional(), admission_category: z.string(), gender: z.string().optional(), email: z.string().email("Invalid email").optional().or(z.literal("")),
  mobile: z.string().regex(/^(\d{10})?$/, "10 digits").optional(), nri_category: z.string().optional(), enrollment_status: z.string().optional(),
  oci_status: z.boolean().optional(), fn_status: z.boolean().optional(),
});
const CATS = ["General", "NRI", "OCI", "Foreign National", "Supernumerary"];

export default function Students() {
  const toast = useToast();
  const [q, setQ] = useState(""); const [f, setF] = useState({ course: "", branch: "", admission_category: "", academic_year: "", validation_status: "" });
  const params = { q: q || undefined, ...Object.fromEntries(Object.entries(f).filter(([, v]) => v)) };
  const { data, loading, error, reload } = useApi("/institution/students", params);
  const dash = useApi("/institution/dashboard").data;
  const [edit, setEdit] = useState<any>(null);   // null closed, {} new, {id} edit
  const [detail, setDetail] = useState<any>(null);
  const open = async (r: any) => { try { setDetail((await api.get(`/institution/students/${r.id}`)).data); } catch (e) { toast(errMsg(e), "err"); } };

  return (
    <div className="space-y-4">
      <PageHeader title="Students" sub="Records submitted by your institution" actions={<>
        <Button variant="outline" onClick={() => download("/institution/reports", "apaar_verification_status.csv", { type: "apaar_verification_status" }).catch((e) => toast(errMsg(e), "err"))}><Download size={16} /> Report</Button>
        <Button onClick={() => setEdit({})}><Plus size={16} /> Add student</Button></>} />
      <Card className="grid gap-3 md:grid-cols-6">
        <label className="relative md:col-span-2"><Search size={16} className="absolute left-3 top-9 text-slate-400" /><span className="mb-1 block text-sm font-medium text-slate-700">Search APAAR ID / Student ID / name</span>
          <input value={q} onChange={(e) => setQ(e.target.value)} className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm" /></label>
        <Select label="Course" value={f.course} onChange={(v) => setF({ ...f, course: v })} options={data?.filters.courses || []} all="All" />
        <Select label="Department" value={f.branch} onChange={(v) => setF({ ...f, branch: v })} options={data?.filters.branches || []} all="All" />
        <Select label="Category" value={f.admission_category} onChange={(v) => setF({ ...f, admission_category: v })} options={CATS} all="All" />
        <Select label="Academic year" value={f.academic_year} onChange={(v) => setF({ ...f, academic_year: v })} options={dash?.academic_years || []} all="All" />
      </Card>
      <Async loading={loading} error={error}>
        <p className="text-xs text-slate-500">{data?.total} records</p>
        <DataTable rows={data?.students || []} cols={[
          { key: "full_name", label: "Name" }, { key: "apaar_masked", label: "APAAR ID", render: (r) => <code>{r.apaar_masked || <Badge value="missing" tone="red" />}</code> },
          { key: "student_id", label: "Student ID" }, { key: "course", label: "Course", render: (r) => `${r.course} · ${r.branch}` }, { key: "academic_year", label: "Year" }, { key: "admission_category", label: "Category" },
          { key: "verification_status", label: "Verification", render: (r) => <Badge value={r.verification_status} /> }, { key: "validation_status", label: "Validation", render: (r) => <Badge value={r.validation_status} /> },
          { key: "submission_status", label: "Submission", render: (r) => <Badge value={r.submission_status} /> },
          { key: "act", label: "", render: (r) => <div className="flex gap-1"><Button variant="ghost" onClick={() => open(r)}>Details</Button>
            <Button variant="ghost" title="Generate demo certificate" onClick={() => download(`/institution/students/${r.id}/certificate`, `certificate-DEMO-${r.student_id}.pdf`).then(() => toast("Demo certificate generated")).catch((e) => toast(errMsg(e), "err"))}><FileText size={14} /></Button></div> }]} />
      </Async>
      {edit && <StudentForm initial={edit} onClose={() => setEdit(null)} onSaved={() => { setEdit(null); reload(); }} />}
      {detail && (
        <Modal title={`${detail.full_name} — validation panel`} onClose={() => setDetail(null)}>
          <div className="space-y-3 text-sm">
            <div className="grid grid-cols-2 gap-1"><span className="text-slate-500">APAAR (masked)</span><code>{detail.apaar_masked || "—"}</code><span className="text-slate-500">Student ID</span><span>{detail.student_id}</span><span className="text-slate-500">DOB</span><span>{detail.dob}</span></div>
            <Button variant="outline" onClick={() => { setEdit(detail); setDetail(null); }}><Pencil size={14} /> Edit</Button>
            <h3 className="font-bold text-navy">Why was this record flagged?</h3>
            {detail.issues.length === 0 && <p className="text-emerald-700">No validation issues.</p>}
            {detail.issues.map((i: any, k: number) => (
              <div key={k} className="rounded-lg border border-slate-200 p-3"><div className="flex items-center gap-2"><Badge value={i.severity} /><b>{i.rule}</b><span className="text-xs text-slate-500">{i.category}</span></div>
                <p className="mt-1">{i.reason}</p><p className="text-xs text-slate-600"><b>Recommended action:</b> {i.recommended_action}</p></div>))}
          </div>
        </Modal>)}
    </div>
  );
}

function StudentForm({ initial, onClose, onSaved }: { initial: any; onClose: () => void; onSaved: () => void }) {
  const toast = useToast(); const isEdit = !!initial.id; const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const f = useForm({ resolver: zodResolver(schema), defaultValues: { admission_category: "General", enrollment_status: "Active", semester: 1, ...initial } as any });
  const e = f.formState.errors as any;
  const submit = f.handleSubmit(async (v) => {
    setBusy(true); setErr("");
    try { isEdit ? await api.put(`/institution/students/${initial.id}`, v) : await api.post("/institution/students", v); toast(isEdit ? "Student updated" : "Student added"); onSaved(); }
    catch (x) { setErr(errMsg(x)); } finally { setBusy(false); }
  });
  const T = (name: string, lab: string, extra: any = {}) => <Input label={lab} {...f.register(name)} error={e[name]?.message} {...extra} />;
  return (
    <Modal title={isEdit ? "Update student" : "Add student"} onClose={onClose}>
      <form onSubmit={submit} className="space-y-3" noValidate>
        {err && <ErrorBox msg={err} />}
        <div className="grid gap-3 md:grid-cols-2">
          {T("full_name", "Full name")}{T("dob", "Date of birth", { type: "date" })}{T("apaar_id", "APAAR ID (12 digits)", { inputMode: "numeric" })}{T("student_id", "Student ID")}
          {T("course", "Course")}{T("branch", "Branch / department")}{T("academic_year", "Academic year", { placeholder: "2025-26" })}{T("admission_year", "Admission year", { type: "number" })}
          {T("semester", "Semester", { type: "number" })}{T("admission_date", "Admission date", { type: "date" })}{T("email", "Email")}{T("mobile", "Mobile")}
          <label className="text-sm"><span className="mb-1 block font-medium text-slate-700">Admission category</span><select {...f.register("admission_category")} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">{CATS.map((c) => <option key={c}>{c}</option>)}</select></label>
          <label className="text-sm"><span className="mb-1 block font-medium text-slate-700">Gender</span><select {...f.register("gender")} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"><option value="">—</option><option>Male</option><option>Female</option><option>Other</option></select></label>
          {T("nri_category", "NRI category")}
          <label className="text-sm"><span className="mb-1 block font-medium text-slate-700">Enrollment status</span><select {...f.register("enrollment_status")} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"><option>Active</option><option>Withdrawn</option><option>Graduated</option></select></label>
        </div>
        <div className="flex gap-6 text-sm"><label className="flex items-center gap-2"><input type="checkbox" {...f.register("oci_status")} /> OCI status</label><label className="flex items-center gap-2"><input type="checkbox" {...f.register("fn_status")} /> Foreign national status</label></div>
        <p className="text-xs text-slate-500">Approved intake and supernumerary seats are managed per programme under “Approved Intake”, not per student.</p>
        <div className="flex gap-2"><Button type="submit" busy={busy}>{isEdit ? "Save changes" : "Add student"}</Button><Button type="button" variant="outline" onClick={onClose}>Cancel</Button></div>
      </form>
    </Modal>
  );
}
