import { Link } from "react-router-dom";
import { Card } from "../components/ui";

export const CONSENT_TEXT = [
  ["Why we collect your APAAR ID", "To link your academic records held by your institution with your APAAR academic identity so AICTE-approved institutions can submit, and authorised parties can verify, accurate student records."],
  ["What is processed", "Your APAAR ID, name, date of birth, institution, course, branch, academic year, admission category and verification status."],
  ["Who may access it", "Your institution, AICTE administrators, and — only with your active consent — other authorised verifiers such as employers. Each access is recorded and visible to you."],
  ["How it is protected", "Role-based access, encrypted passwords, masked identifiers, audit logs and minimum-necessary disclosure. This is a demonstration environment with synthetic data."],
  ["Withdrawing consent", "You can withdraw at any time from your dashboard. Withdrawal stops new sharing and downloads; records already submitted by your institution may be retained where law or regulation requires."],
];

export default function Privacy() {
  return (
    <div className="min-h-screen bg-surface p-6">
      <Card className="mx-auto max-w-3xl space-y-3">
        <h1 className="text-2xl font-bold text-navy">Privacy Notice (Demo)</h1>
        {CONSENT_TEXT.map(([t, d]) => <div key={t}><h2 className="font-semibold text-navy">{t}</h2><p className="text-sm text-slate-600">{d}</p></div>)}
        <p className="text-sm text-slate-600">You may request corrections to institution-held data through the correction-request workflow; students cannot edit institution-controlled admission data directly.</p>
        <p className="text-xs text-slate-400">Prototype notice for SIH 2026. Not legal advice; a production deployment needs review against applicable data-protection law.</p>
        <Link to="/" className="text-sm text-brand underline">← Back</Link>
      </Card>
    </div>
  );
}
