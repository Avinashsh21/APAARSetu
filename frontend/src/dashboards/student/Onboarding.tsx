import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { CheckCircle2, XCircle } from "lucide-react";
import api, { errMsg } from "../../services/api";
import { Badge, Button, Card, ErrorBox, Input, Notice, PageHeader } from "../../components/ui";
import { CONSENT_TEXT } from "../../pages/Privacy";

const schema = z.object({
  apaar_id: z.string().min(1, "APAAR ID is required").regex(/^\d*$/, "Digits only — no letters, spaces or symbols").length(12, "APAAR ID must be exactly 12 digits"),
});
const STEPS = ["Enter APAAR ID", "Consent", "Validation", "Profile"];

export default function Onboarding() {
  const nav = useNavigate();
  const [step, setStep] = useState(0);
  const [apaar, setApaar] = useState("");
  const [agree, setAgree] = useState(false);          // never pre-selected
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [result, setResult] = useState<any>(null);
  const [declined, setDeclined] = useState(false);
  const f = useForm({ resolver: zodResolver(schema), mode: "onChange" });

  const giveConsent = async () => {
    setBusy(true); setErr("");
    try {
      await api.post("/student/consent", { action: "grant" });
      setStep(2);
      try { setResult((await api.post("/student/apaar/onboard", { apaar_id: apaar })).data); }
      catch (e: any) { setResult(e.response?.data || { status: "failed", error: errMsg(e) }); }
    } catch (e) { setErr(errMsg(e)); } finally { setBusy(false); }
  };
  const decline = async () => { try { await api.post("/student/consent", { action: "decline" }); setDeclined(true); } catch (e) { setErr(errMsg(e)); } };

  if (declined) return (
    <div className="mx-auto max-w-xl space-y-3">
      <PageHeader title="Consent declined" />
      <Card className="space-y-3 text-sm">
        <p>Your choice has been recorded. Without consent your APAAR ID will <b>not</b> be linked or processed, so these features are unavailable: APAAR-linked academic records, verification history, record summary download and third-party verification.</p>
        <p>You can still use your account, read the privacy notice, manage consent, and receive notifications. You can change your mind at any time.</p>
        <Button onClick={() => nav("/student")}>Continue to limited dashboard</Button>
      </Card>
    </div>);

  return (
    <div className="mx-auto max-w-2xl">
      <PageHeader title="Link your APAAR ID" sub="First-time setup — takes about a minute" />
      <ol className="mb-5 flex gap-2 text-xs">{STEPS.map((s, i) => (
        <li key={s} className={`flex-1 rounded-full px-2 py-1 text-center font-semibold ${i === step ? "bg-brand text-white" : i < step ? "bg-teal/20 text-teal" : "bg-slate-200 text-slate-500"}`}>{i + 1}. {s}</li>))}
      </ol>
      {err && <ErrorBox msg={err} />}

      {step === 0 && (
        <Card>
          <form onSubmit={f.handleSubmit((v) => { setApaar(v.apaar_id); setStep(1); })} className="space-y-3" noValidate>
            <Input label="12-digit APAAR ID" inputMode="numeric" maxLength={14} autoComplete="off" placeholder="900000000001" {...f.register("apaar_id")} error={f.formState.errors.apaar_id?.message as string} />
            <Notice>Format check only. A correctly formatted number is <b>not</b> proof of identity. Demo ID for the demo student: <code>900000000001</code>.</Notice>
            <Button type="submit">Continue</Button>
          </form>
        </Card>)}

      {step === 1 && (
        <Card className="space-y-3">
          <h2 className="font-bold text-navy">APAAR Consent</h2>
          {CONSENT_TEXT.map(([t, d]) => <div key={t}><div className="text-sm font-semibold text-navy">{t}</div><p className="text-sm text-slate-600">{d}</p></div>)}
          <Link to="/privacy" target="_blank" className="text-sm text-brand underline">Open full privacy policy</Link>
          <label className="flex items-start gap-2 rounded-lg border border-slate-200 p-3 text-sm">
            <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} className="mt-1" />
            <span>I have read the notice above and consent to my APAAR ID <b>{apaar.replace(/^\d{8}/, "XXXXXXXX")}</b> being linked to my academic record for the stated purpose.</span>
          </label>
          <div className="flex gap-2">
            <Button disabled={!agree} busy={busy} onClick={giveConsent}>I Agree and Give Consent</Button>
            <Button variant="outline" onClick={decline}>Decline</Button>
            <Button variant="ghost" onClick={() => setStep(0)}>Back</Button>
          </div>
        </Card>)}

      {step === 2 && (
        <Card className="space-y-3">
          <h2 className="font-bold text-navy">Validation</h2>
          {!result ? <p className="text-sm text-slate-500">Checking…</p> : result.status === "failed" ? (
            <><div className="flex items-center gap-2 font-semibold text-red-700"><XCircle /> Verification Failed</div><ErrorBox msg={result.error || result.reason} />
              <Button variant="outline" onClick={() => { setResult(null); setStep(0); }}>Re-enter APAAR ID</Button></>
          ) : (
            <><div className="flex items-center gap-2 font-semibold text-emerald-700"><CheckCircle2 /> <Badge value={result.status} /> {result.status_label}</div>
              <p className="text-sm text-slate-600">{result.reason}</p><Button onClick={() => setStep(3)}>View my profile</Button></>)}
          <Notice tone="amber">{result?.notice || "Demo Verification — Not Connected to the Official APAAR Database."}</Notice>
        </Card>)}

      {step === 3 && <Card className="space-y-3"><h2 className="font-bold text-navy">All set</h2><p className="text-sm text-slate-600">Your APAAR ID is linked (demo). Your profile, academic record and verification history are on your dashboard.</p><Button onClick={() => nav("/student")}>Go to dashboard</Button></Card>}
    </div>
  );
}
