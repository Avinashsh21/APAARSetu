import { useEffect, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { Bell, LogOut, GraduationCap } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import api from "../services/api";
import { dt } from "../utils/format";

export interface NavItem { to: string; label: string; icon: any; end?: boolean }

export default function PortalLayout({ title, nav }: { title: string; nav: NavItem[] }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [notes, setNotes] = useState<any[]>([]);
  const [unread, setUnread] = useState(0);
  const [open, setOpen] = useState(false);
  const load = () => api.get("/notifications").then((r) => { setNotes(r.data.notifications); setUnread(r.data.unread); }).catch(() => {});
  useEffect(() => { load(); }, []);
  const toggle = async () => { setOpen(!open); if (!open && unread) { await api.post("/notifications/read"); setUnread(0); } };

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-30 flex items-center justify-between bg-navy px-4 py-3 text-white">
        <div className="flex items-center gap-2 font-bold"><GraduationCap /> APAARSetu <span className="hidden text-sm font-normal text-blue-200 sm:inline">· {title}</span></div>
        <div className="relative flex items-center gap-3">
          <button onClick={toggle} aria-label="Notifications" className="relative rounded p-2 hover:bg-white/10">
            <Bell size={18} />{unread > 0 && <span className="absolute right-0 top-0 rounded-full bg-red-500 px-1 text-[10px]">{unread}</span>}
          </button>
          {open && (
            <div className="absolute right-0 top-11 w-80 rounded-lg bg-white p-2 text-slate-800 shadow-xl">
              <div className="px-2 py-1 text-xs font-semibold text-slate-500">NOTIFICATIONS</div>
              {notes.length === 0 && <div className="p-3 text-sm text-slate-400">No notifications</div>}
              {notes.slice(0, 8).map((n) => (<div key={n.id} className="rounded p-2 text-sm hover:bg-slate-50"><div className="font-semibold">{n.title}</div><div className="text-xs text-slate-500">{n.body}</div><div className="text-[10px] text-slate-400">{dt(n.timestamp)}</div></div>))}
            </div>)}
          <span className="hidden text-sm sm:inline">{user?.name}</span>
          <button onClick={async () => { await logout(); navigate("/"); }} className="flex items-center gap-1 rounded bg-white/10 px-3 py-1.5 text-sm hover:bg-white/20"><LogOut size={14} /> Logout</button>
        </div>
      </header>
      <div className="mx-auto flex max-w-[1400px] flex-col md:flex-row">
        <nav aria-label="Portal navigation" className="flex gap-1 overflow-x-auto border-b border-slate-200 bg-white p-2 md:sticky md:top-[52px] md:h-[calc(100vh-52px)] md:w-56 md:flex-col md:border-b-0 md:border-r">
          {nav.map((n) => (
            <NavLink key={n.to} to={n.to} end={n.end} className={({ isActive }) => `flex items-center gap-2 whitespace-nowrap rounded-lg px-3 py-2 text-sm font-medium ${isActive ? "bg-blue-50 text-brand" : "text-slate-600 hover:bg-slate-50"}`}>
              <n.icon size={16} /> {n.label}
            </NavLink>))}
        </nav>
        <main className="min-w-0 flex-1 p-4 md:p-6"><Outlet /></main>
      </div>
    </div>
  );
}
