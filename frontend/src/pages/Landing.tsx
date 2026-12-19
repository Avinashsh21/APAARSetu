import { Link } from "react-router-dom";
import { GraduationCap, Building2, Landmark, ShieldCheck, Upload, ScanSearch, BarChart3, BadgeCheck, Lock, FileSearch, Mail } from "lucide-react";
import { Button } from "../components/ui";

const PORTALS = [
  { role: "student", icon: GraduationCap, title: "Student Portal", text: "Access and manage your APAAR-linked academic identity.", cta: "Student Login" },
  { role: "institution", icon: Building2, title: "Institution Portal", text: "Manage student records, admissions, enrolments, and verification.", cta: "Institution Login" },
  { role: "aicte", icon: Landmark, title: "AICTE Administration", text: "Monitor institutions, student data, admission compliance, and verification.", cta: "AICTE Login" },
];
const STEPS = [
  { icon: Upload, t: "Institution uploads", d: "Student-level data is submitted using APAAR ID after admissions close." },
  { icon: ScanSearch, t: "Automated validation", d: "Format, duplicate, intake and consistency checks explain every flag." },
  { icon: BadgeCheck, t: "Verification", d: "Consent-based demo verification via a clearly labelled mock adapter." },
  { icon: BarChart3, t: "Monitoring & analytics", d: "AICTE tracks enrolment, anomalies and compliance in real time." },
];

export default function Landing() {
  return (
    <div>
      <nav className="sticky top-0 z-30 flex items-center justify-between bg-navy px-5 py-3 text-white">
        <div className="flex items-center gap-2 font-bold"><GraduationCap /> APAARSetu</div>
        <div className="hidden gap-5 text-sm md:flex">
          {["about", "how", "security", "contact"].map((s) => <a key={s} href={`#${s}`} className="capitalize hover:text-teal">{s === "how" ? "How it works" : s}</a>)}
          <Link to="/verify" className="hover:text-teal">Verify a record</Link>
        </div>
        <span className="rounded-full bg-teal/20 px-3 py-1 text-xs font-semibold text-teal">SIH 2026</span>
      </nav>

      <header className="bg-navy px-5 pb-20 pt-14 text-center text-white">
        <h1 className="text-4xl font-bold md:text-5xl">APAARSetu</h1>
        <p className="mx-auto mt-3 max-w-2xl text-lg text-blue-100">Connecting Academic Identities. Enabling Trust. Empowering Digital Education.</p>
        <p className="mx-auto mt-4 max-w-2xl text-sm text-blue-200">A secure, interoperable platform for AICTE-approved institutions to submit, validate and verify student records linked to APAAR ID.</p>
        <h2 className="mt-10 text-xl font-semibold">Welcome to APAARSetu — select your portal to continue</h2>
      </header>

      <section className="mx-auto -mt-12 grid max-w-5xl gap-5 px-5 md:grid-cols-3">
        {PORTALS.map((p) => (
          <div key={p.role} className="flex flex-col items-center rounded-xl border border-slate-200 bg-white p-6 text-center shadow-md">
            <div className="rounded-full bg-blue-50 p-4 text-navy"><p.icon size={32} /></div>
            <h3 className="mt-3 text-lg font-bold text-navy">{p.title}</h3>
            <p className="mt-1 flex-1 text-sm text-slate-600">{p.text}</p>
            <Link to={`/login/${p.role}`} className="mt-4 w-full"><Button className="w-full">{p.cta}</Button></Link>
          </div>))}
      </section>

      <section id="about" className="mx-auto max-w-4xl px-5 py-16">
        <h2 className="text-2xl font-bold text-navy">About APAARSetu</h2>
        <p className="mt-3 text-slate-600">AICTE receives student information from approved institutions through different mechanisms; most institutions report only aggregate enrolment. APAARSetu proposes APAAR ID as the unique academic identifier so that student-level records can be submitted securely, validated automatically, and monitored for duplicate enrolment and admissions beyond approved intake — with human review for every ambiguous finding.</p>
        <p className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">Hackathon prototype: all data is synthetic. Demo Verification — Not Connected to the Official APAAR Database.</p>
      </section>

      <section id="how" className="bg-white px-5 py-16">
        <div className="mx-auto max-w-5xl">
          <h2 className="text-2xl font-bold text-navy">How it works</h2>
          <div className="mt-6 grid gap-5 md:grid-cols-4">
            {STEPS.map((s, i) => (
              <div key={s.t} className="rounded-xl bg-surface p-5"><s.icon className="text-teal" /><div className="mt-2 font-semibold text-navy">{i + 1}. {s.t}</div><p className="mt-1 text-sm text-slate-600">{s.d}</p></div>))}
          </div>
        </div>
      </section>

      <section id="security" className="mx-auto max-w-5xl px-5 py-16">
        <h2 className="text-2xl font-bold text-navy">Security and privacy</h2>
        <div className="mt-6 grid gap-5 md:grid-cols-3">
          {[[Lock, "Least privilege", "Role-based access, server-side ownership checks, JWT sessions and bcrypt-hashed passwords."],
            [ShieldCheck, "Consent first", "No APAAR-linked processing without recorded, versioned, withdrawable consent."],
            [FileSearch, "Audit trail", "Every sensitive action is logged; APAAR IDs are masked by default in every dashboard."]].map(([I, t, d]: any) => (
            <div key={t} className="rounded-xl border border-slate-200 bg-white p-5"><I className="text-brand" /><div className="mt-2 font-semibold text-navy">{t}</div><p className="mt-1 text-sm text-slate-600">{d}</p></div>))}
        </div>
        <Link to="/privacy" className="mt-4 inline-block text-sm text-brand underline">Read the privacy notice</Link>
      </section>

      <section id="contact" className="bg-white px-5 py-14 text-center">
        <h2 className="text-2xl font-bold text-navy">Contact / Support</h2>
        <p className="mt-2 flex items-center justify-center gap-2 text-slate-600"><Mail size={16} /> support@apaarsetu.demo (demo address) · Team Visiion</p>
      </section>

      <footer className="bg-navy px-5 py-6 text-center text-sm text-blue-200">
        © 2026 APAARSetu · Smart India Hackathon 2026 · Problem Statement SIH26263 · Team Visiion (ID 199566)
      </footer>
    </div>
  );
}
