import { useState } from "react";
import { useApi } from "../../hooks/useApi";
import { Async, PageHeader, Select, Stat, Card } from "../../components/ui";
import { BarBox, PieBox, LineBox } from "../../components/charts";

export default function Overview() {
  const [f, setF] = useState<Record<string, string>>({});
  const params = Object.fromEntries(Object.entries(f).filter(([, v]) => v));
  const opts = useApi("/aicte/filters").data;
  const { data: d, loading, error } = useApi("/aicte/dashboard", params);
  const set = (k: string) => (v: string) => setF({ ...f, [k]: v });
  const c = d?.cards, ch = d?.charts;
  return (
    <div className="space-y-5">
      <PageHeader title="AICTE Dashboard" sub="National view of APAAR-linked student data (synthetic demo data)" />
      {opts && <Card className="grid gap-3 md:grid-cols-4 lg:grid-cols-7">
        <Select label="State" value={f.state || ""} onChange={set("state")} options={opts.states} all="All" />
        <Select label="District" value={f.district || ""} onChange={set("district")} options={opts.districts} all="All" />
        <Select label="Institution type" value={f.inst_type || ""} onChange={set("inst_type")} options={opts.inst_types} all="All" />
        <label className="block text-sm"><span className="mb-1 block font-medium text-slate-700">Institution</span>
          <select value={f.institution_id || ""} onChange={(e) => set("institution_id")(e.target.value)} className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"><option value="">All</option>{opts.institutions.map((i: any) => <option key={i.id} value={i.id}>{i.name}</option>)}</select></label>
        <Select label="Academic year" value={f.academic_year || ""} onChange={set("academic_year")} options={opts.academic_years} all="All" />
        <Select label="Course" value={f.course || ""} onChange={set("course")} options={opts.courses} all="All" />
        <Select label="Verification" value={f.verification_status || ""} onChange={set("verification_status")} options={opts.verification_statuses} all="All" /></Card>}
      <Async loading={loading} error={error}>{d && <>
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <Stat title="Registered institutions" value={c.registered_institutions} sub={`${c.approved_institutions} approved`} /><Stat title="Registered students" value={c.total_students} tone="teal" />
          <Stat title="APAAR-linked students" value={c.apaar_linked} sub="valid 12-digit format" tone="teal" /><Stat title="Pending verification" value={c.pending_verification} tone="amber" />
          <Stat title="Verified (demo) records" value={c.verified_demo} tone="green" /><Stat title="Duplicates flagged" value={c.duplicates_flagged} tone="amber" />
          <Stat title="Intake discrepancies" value={c.intake_discrepancies} sub="institutions" tone="red" /><Stat title="Pending submissions" value={c.pending_submissions} sub="institutions with draft records" tone="amber" /></div>
        <div className="grid gap-4 lg:grid-cols-2">
          <BarBox title="State-wise student enrolment" data={ch.state_enrolment} /><BarBox title="Institution-wise admissions" data={ch.institution_admissions} />
          <BarBox title="Approved intake vs actual enrolment" data={ch.intake_vs_enrolment.map((x: any) => ({ name: x.institution.split(" ").slice(0, 2).join(" "), approved: x.approved, enrolled: x.enrolled }))} keys={["approved", "enrolled"]} names={["Approved intake", "Counted enrolment"]} />
          <PieBox title="APAAR verification status" data={ch.verification} /><PieBox title="Category-wise admissions" data={ch.categories} />
          <LineBox title="Monthly admission trend" data={ch.monthly} /><BarBox title="Validation issues by category" data={ch.issues} /></div></>}
      </Async>
    </div>
  );
}
