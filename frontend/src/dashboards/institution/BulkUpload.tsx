import { useState } from "react";
import { Download, UploadCloud } from "lucide-react";
import api, { download, errMsg } from "../../services/api";
import { Badge, Button, Card, DataTable, ErrorBox, Notice, PageHeader, Stat, useToast } from "../../components/ui";

export default function BulkUpload() {
  const toast = useToast();
  const [file, setFile] = useState<File | null>(null); const [res, setRes] = useState<any>(null); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const send = async (commit: boolean) => {
    if (!file) return; setBusy(true); setErr("");
    const fd = new FormData(); fd.append("file", file); fd.append("commit", String(commit));
    try { const { data } = await api.post("/institution/students/bulk-upload", fd); setRes(data); if (commit) toast(`${data.summary.imported_records} records imported`); }
    catch (e: any) { setRes(null); setErr(errMsg(e) + (e.response?.data?.missing_columns ? ` — missing: ${e.response.data.missing_columns.join(", ")}` : "")); } finally { setBusy(false); }
  };
  const s = res?.summary;
  return (
    <div className="space-y-4">
      <PageHeader title="Bulk upload" sub="CSV or Excel (.xlsx), max 5 MB / 2000 rows" actions={<Button variant="outline" onClick={() => download("/institution/bulk-upload/template", "apaarsetu_student_template.csv")}><Download size={16} /> CSV template</Button>} />
      <Card className="space-y-3">
        <label className="flex cursor-pointer flex-col items-center gap-2 rounded-lg border-2 border-dashed border-slate-300 p-8 text-slate-500 hover:border-brand">
          <UploadCloud /> {file ? file.name : "Choose a .csv or .xlsx file"}
          <input type="file" accept=".csv,.xlsx" className="hidden" onChange={(e) => { setFile(e.target.files?.[0] || null); setRes(null); }} /></label>
        <div className="flex gap-2"><Button disabled={!file} busy={busy} onClick={() => send(false)}>Preview &amp; validate</Button>
          <Button variant="primary" disabled={!file || !s || s.valid_records === 0 || s.imported_records > 0} busy={busy} onClick={() => send(true)}>Import {s ? s.valid_records : ""} valid records</Button></div>
        <Notice>Nothing is saved until you click Import. Invalid and duplicate rows are listed below with reasons — they are never silently discarded.</Notice>
        {err && <ErrorBox msg={err} />}
      </Card>
      {s && <>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-6">
          <Stat title="Total rows" value={s.total_rows} /><Stat title="Valid" value={s.valid_records} tone="green" /><Stat title="Invalid" value={s.invalid_records} tone="red" />
          <Stat title="Duplicate" value={s.duplicate_records} tone="amber" /><Stat title="Imported" value={s.imported_records} tone="teal" /><Stat title="Rejected" value={s.rejected_records} tone="red" /></div>
        <DataTable rows={res.rows} cols={[{ key: "row", label: "Row" }, { key: "student_id", label: "Student ID" }, { key: "name", label: "Name" },
          { key: "status", label: "Status", render: (r) => <Badge value={r.status} /> }, { key: "errors", label: "Errors", render: (r) => r.errors.length ? <ul className="list-disc pl-4 text-xs text-red-700">{r.errors.map((x: string, i: number) => <li key={i}>{x}</li>)}</ul> : "—" }]} /></>}
    </div>
  );
}
