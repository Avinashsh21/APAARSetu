import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { CheckCircle2, XCircle } from "lucide-react";
import api, { errMsg } from "../services/api";
import { Button, Card, Input, Notice, ErrorBox } from "../components/ui";

/** Public QR target. Shows ONLY validity, institution and issue date — never personal data. */
export default function Verify() {
  const { reference } = useParams();
  const [ref, setRef] = useState(reference || ""); const [res, setRes] = useState<any>(null); const [err, setErr] = useState("");
  const check = async () => {
    setErr(""); setRes(null);
    try { setRes((await api.get(`/verification/${encodeURIComponent(ref.trim())}`)).data); }
    catch (e: any) { if (e.response?.status === 404) setRes({ valid: false }); else setErr(errMsg(e)); }
  };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { if (reference) check(); }, []);
  return (
    <div className="flex min-h-screen items-center justify-center bg-navy p-4">
      <Card className="w-full max-w-md space-y-3">
        <h1 className="text-xl font-bold text-navy">Verify a record reference</h1>
        <Input label="Record reference (e.g. APS-1A2B3C4D5E6F)" value={ref} onChange={(e) => setRef(e.target.value)} />
        <Button onClick={check} className="w-full">Verify</Button>
        {err && <ErrorBox msg={err} />}
        {res && (res.valid ? (
          <div className="space-y-1 rounded-lg bg-emerald-50 p-4 text-sm"><div className="flex items-center gap-2 font-semibold text-emerald-700"><CheckCircle2 /> Reference is valid</div>
            <div>Institution: <b>{res.institution}</b></div><div>Issued: {res.issue_date}</div><div>Status: {res.status}</div>
            <p className="pt-2 text-xs text-slate-500">{res.notice}</p></div>
        ) : <div className="flex items-center gap-2 rounded-lg bg-red-50 p-4 font-semibold text-red-700"><XCircle /> Reference not found</div>)}
        <Notice>Personal details are never shown here. Authorised institutions, AICTE and consented stakeholders can sign in for more.</Notice>
        <Link to="/" className="block text-center text-sm text-brand underline">Home</Link>
      </Card>
    </div>
  );
}
