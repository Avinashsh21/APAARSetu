import { useState } from "react";
import { Link, useNavigate, useParams, Navigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { GraduationCap, Building2, Landmark, ArrowLeft } from "lucide-react";
import api, { errMsg } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { Button, Card, Input, ErrorBox, Notice, useToast } from "../components/ui";
import { Role } from "../types";

const META: Record<Role, { title: string; icon: any; demo: string; idLabel: string }> = {
  student: { title: "Student Login", icon: GraduationCap, demo: "student@apaarsetu.demo", idLabel: "Registered email or mobile" },
  institution: { title: "Institution Login", icon: Building2, demo: "institution@apaarsetu.demo", idLabel: "Official institution email" },
  aicte: { title: "AICTE Administration Login", icon: Landmark, demo: "admin@apaarsetu.demo", idLabel: "AICTE official email" },
};
const pw = z.string().min(8, "At least 8 characters").regex(/[A-Za-z]/, "Include a letter").regex(/\d/, "Include a digit");
const loginSchema = z.object({ email: z.string().min(3, "Required"), password: z.string().min(1, "Password required") });
const regSchema = z.object({
  full_name: z.string().min(2, "Name required"), email: z.string().email("Enter a valid email"), mobile: z.string().regex(/^(\d{10})?$/, "10 digits").optional(), password: pw,
  institution_name: z.string().optional(), aicte_id: z.string().optional(), state: z.string().optional(), district: z.string().optional(), inst_type: z.string().optional(),
});

export default function Login() {
  const role = useParams().role as Role;
  const [mode, setMode] = useState<"login" | "register" | "forgot">("login");
  if (!META[role]) return <Navigate to="/" />;
  const M = META[role];
  return (
    <div className="flex min-h-screen items-center justify-center bg-navy p-4">
      <div className="w-full max-w-md">
        <Link to="/" className="mb-3 inline-flex items-center gap-1 text-sm text-blue-200 hover:text-white"><ArrowLeft size={14} /> Back to portals</Link>
        <Card>
          <div className="mb-4 flex items-center gap-3"><div className="rounded-full bg-blue-50 p-3 text-navy"><M.icon /></div>
            <div><h1 className="text-xl font-bold text-navy">{mode === "register" ? `${role === "student" ? "Student" : "Institution"} Registration` : mode === "forgot" ? "Reset password" : M.title}</h1><p className="text-xs text-slate-500">APAARSetu · SIH 2026</p></div></div>
          {mode === "login" && <LoginForm role={role} idLabel={M.idLabel} demo={M.demo} />}
          {mode === "register" && <RegisterForm role={role} done={() => setMode("login")} />}
          {mode === "forgot" && <ForgotForm done={() => setMode("login")} />}
          <div className="mt-4 flex justify-between text-sm">
            {mode !== "login" ? <button className="text-brand hover:underline" onClick={() => setMode("login")}>Back to login</button> : <button className="text-brand hover:underline" onClick={() => setMode("forgot")}>Forgot password?</button>}
            {role !== "aicte" && mode === "login" && <button className="text-brand hover:underline" onClick={() => setMode("register")}>Create account</button>}
          </div>
        </Card>
      </div>
    </div>
  );
}

function LoginForm({ role, idLabel, demo }: { role: Role; idLabel: string; demo: string }) {
  const { login } = useAuth(); const nav = useNavigate();
  const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const f = useForm({ resolver: zodResolver(loginSchema) });
  const submit = f.handleSubmit(async (v) => {
    setBusy(true); setErr("");
    try { await login(role, v.email, v.password); nav(`/${role}`); } catch (e) { setErr(errMsg(e)); } finally { setBusy(false); }
  });
  return (
    <form onSubmit={submit} className="space-y-3" noValidate>
      {err && <ErrorBox msg={err} />}
      <Input label={idLabel} autoComplete="username" {...f.register("email")} error={f.formState.errors.email?.message as string} />
      <Input label="Password" type="password" autoComplete="current-password" {...f.register("password")} error={f.formState.errors.password?.message as string} />
      <Button type="submit" busy={busy} className="w-full">Log in</Button>
      <Notice>Local demo only — <button type="button" className="font-semibold underline" onClick={() => { f.setValue("email", demo); f.setValue("password", "Demo@12345"); }}>fill demo credentials</button> ({demo})</Notice>
    </form>
  );
}

function RegisterForm({ role, done }: { role: Role; done: () => void }) {
  const toast = useToast(); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const f = useForm({ resolver: zodResolver(regSchema) }); const e = f.formState.errors as any;
  const submit = f.handleSubmit(async (v) => {
    if (role === "institution" && !(v.institution_name && v.aicte_id && v.state && v.district && v.inst_type)) { setErr("Please complete all institution details."); return; }
    setBusy(true); setErr("");
    try { const { data } = await api.post("/auth/register", { ...v, mobile: v.mobile || undefined, role }); toast(data.message); done(); }
    catch (x) { setErr(errMsg(x)); } finally { setBusy(false); }
  });
  return (
    <form onSubmit={submit} className="space-y-3" noValidate>
      {err && <ErrorBox msg={err} />}
      <Input label="Full name" {...f.register("full_name")} error={e.full_name?.message} />
      <Input label="Email" type="email" {...f.register("email")} error={e.email?.message} />
      <Input label="Mobile (optional)" inputMode="numeric" {...f.register("mobile")} error={e.mobile?.message} />
      {role === "institution" && <>
        <Input label="Institution name" {...f.register("institution_name")} />
        <Input label="AICTE Permanent ID" {...f.register("aicte_id")} />
        <div className="grid grid-cols-2 gap-2"><Input label="State" {...f.register("state")} /><Input label="District" {...f.register("district")} /></div>
        <Input label="Institution type" placeholder="Engineering / Management / Technology" {...f.register("inst_type")} />
        <Notice tone="amber">Institution accounts become active only after an AICTE administrator approves the registration.</Notice></>}
      <Input label="Password" type="password" {...f.register("password")} error={e.password?.message} />
      <Button type="submit" busy={busy} className="w-full">Register</Button>
    </form>
  );
}

function ForgotForm({ done }: { done: () => void }) {
  const toast = useToast(); const [email, setEmail] = useState(""); const [token, setToken] = useState(""); const [pass, setPass] = useState("");
  const [sent, setSent] = useState(false); const [err, setErr] = useState("");
  const send = async () => { setErr(""); try { const { data } = await api.post("/auth/forgot-password", { email }); setSent(true); if (data.demo_reset_token) setToken(data.demo_reset_token); } catch (x) { setErr(errMsg(x)); } };
  const reset = async () => { setErr(""); try { await api.post("/auth/reset-password", { token, password: pass }); toast("Password updated. Please log in."); done(); } catch (x) { setErr(errMsg(x)); } };
  return (
    <div className="space-y-3">
      {err && <ErrorBox msg={err} />}
      <Input label="Registered email" value={email} onChange={(e) => setEmail(e.target.value)} />
      {!sent ? <Button onClick={send} className="w-full">Send reset token</Button> : <>
        <Notice tone="amber">DEMO ONLY: no email server is connected, so the token is filled in for you. In production it would be emailed.</Notice>
        <Input label="Reset token" value={token} onChange={(e) => setToken(e.target.value)} />
        <Input label="New password" type="password" value={pass} onChange={(e) => setPass(e.target.value)} />
        <Button onClick={reset} className="w-full">Update password</Button></>}
    </div>
  );
}
