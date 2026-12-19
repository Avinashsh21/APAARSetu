import { useState } from "react";
import { useApi } from "../../hooks/useApi";
import { Async, PageHeader, Select, Stat, Notice } from "../../components/ui";
import { BarBox, PieBox } from "../../components/charts";
import { label } from "../../utils/format";

const obj = (o: any) => Object.entries(o || {}).map(([k, v]) => ({ name: label(k), value: v as number }));

export default function Overview() {
  const [year, setYear] = useState("");
  const { data: d, loading, error } = useApi("/institution/dashboard", year ? { academic_year: year } : {});
  const prof = useApi("/institution/profile").data;
  return (
    <div className="space-y-5">
      <PageHeader title="Institution Dashboard" sub={prof ? `${prof.name} · ${prof.aicte_id} · ${prof.state}` : ""} actions={d && <Select value={year} onChange={setYear} options={d.academic_years} all="All academic years" />} />
      <Async loading={loading} error={error}>{d && <>
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
          <Stat title="Approved intake" value={d.approved_intake} /><Stat title="Total enrolment" value={d.total_enrolment} tone="teal" />
          <Stat title="Available seats" value={d.available_seats} sub="intake − counted enrolment" tone={d.available_seats < 0 ? "red" : "green"} /><Stat title="Supernumerary seats" value={d.supernumerary_seats} />
          <Stat title="NRI admissions" value={d.nri} /><Stat title="OCI students" value={d.oci} /><Stat title="Foreign nationals" value={d.foreign_nationals} />
          <Stat title="Duplicate matches" value={d.duplicates} tone={d.duplicates ? "amber" : "green"} /><Stat title="Validation errors" value={d.validation_errors} tone={d.validation_errors ? "red" : "green"} />
          <Stat title="Validation warnings" value={d.validation_warnings} tone="amber" /></div>
        {d.available_seats < 0 && <Notice tone="amber">Admissions exceed approved intake in at least one programme. See Validation for the explanation and recommended action.</Notice>}
        <div className="grid gap-4 lg:grid-cols-2">
          <BarBox title="Approved intake vs enrolment (by programme)" data={d.programmes.map((p: any) => ({ name: `${p.programme} ${p.year}`, approved: p.approved, enrolled: p.enrolled }))} keys={["approved", "enrolled"]} names={["Approved intake", "Counted enrolment"]} />
          <PieBox title="APAAR verification status" data={obj(d.verification)} />
          <PieBox title="Admission categories" data={obj(d.categories)} /><PieBox title="Submission status" data={obj(d.submissions)} />
        </div></>}
      </Async>
    </div>
  );
}
