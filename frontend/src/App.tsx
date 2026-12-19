import { Routes, Route, Navigate } from "react-router-dom";
import { LayoutDashboard, Users, Upload, ShieldAlert, Send, MessageSquareWarning, Target, Building2, ListChecks, Copy, Radar, FileDown, ScrollText, UserCircle } from "lucide-react";
import ProtectedRoute from "./routes/ProtectedRoute";
import PortalLayout from "./layouts/PortalLayout";
import Landing from "./pages/Landing";
import Login from "./pages/Login";
import Verify from "./pages/Verify";
import Privacy from "./pages/Privacy";
import StudentHome from "./dashboards/student/StudentHome";
import Onboarding from "./dashboards/student/Onboarding";
import InstOverview from "./dashboards/institution/Overview";
import InstStudents from "./dashboards/institution/Students";
import BulkUpload from "./dashboards/institution/BulkUpload";
import { Validation, Submissions, Corrections, Intake } from "./dashboards/institution/Others";
import AicteOverview from "./dashboards/aicte/Overview";
import { Institutions, Monitoring, Queue, Duplicates, Anomalies, Reports, AuditLogs } from "./dashboards/aicte/Pages";

const instNav = [
  { to: "/institution", label: "Dashboard", icon: LayoutDashboard, end: true }, { to: "/institution/students", label: "Students", icon: Users },
  { to: "/institution/upload", label: "Bulk Upload", icon: Upload }, { to: "/institution/validation", label: "Validation", icon: ShieldAlert },
  { to: "/institution/intake", label: "Approved Intake", icon: Target }, { to: "/institution/submissions", label: "Submissions", icon: Send },
  { to: "/institution/corrections", label: "Corrections", icon: MessageSquareWarning },
];
const aicteNav = [
  { to: "/aicte", label: "Dashboard", icon: LayoutDashboard, end: true }, { to: "/aicte/institutions", label: "Institutions", icon: Building2 },
  { to: "/aicte/students", label: "Student Records", icon: Users }, { to: "/aicte/queue", label: "Verification Queue", icon: ListChecks },
  { to: "/aicte/duplicates", label: "Duplicates", icon: Copy }, { to: "/aicte/anomalies", label: "Anomalies", icon: Radar },
  { to: "/aicte/reports", label: "Reports", icon: FileDown }, { to: "/aicte/audit", label: "Audit Logs", icon: ScrollText },
];
const studentNav = [{ to: "/student", label: "My Dashboard", icon: UserCircle, end: true }];

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login/:role" element={<Login />} />
      <Route path="/verify" element={<Verify />} />
      <Route path="/verify/:reference" element={<Verify />} />
      <Route path="/privacy" element={<Privacy />} />
      <Route path="/student" element={<ProtectedRoute role="student"><PortalLayout title="Student Portal" nav={studentNav} /></ProtectedRoute>}>
        <Route index element={<StudentHome />} /><Route path="onboarding" element={<Onboarding />} />
      </Route>
      <Route path="/institution" element={<ProtectedRoute role="institution"><PortalLayout title="Institution Portal" nav={instNav} /></ProtectedRoute>}>
        <Route index element={<InstOverview />} /><Route path="students" element={<InstStudents />} /><Route path="upload" element={<BulkUpload />} />
        <Route path="validation" element={<Validation />} /><Route path="intake" element={<Intake />} /><Route path="submissions" element={<Submissions />} /><Route path="corrections" element={<Corrections />} />
      </Route>
      <Route path="/aicte" element={<ProtectedRoute role="aicte"><PortalLayout title="AICTE Administration" nav={aicteNav} /></ProtectedRoute>}>
        <Route index element={<AicteOverview />} /><Route path="institutions" element={<Institutions />} /><Route path="students" element={<Monitoring />} />
        <Route path="queue" element={<Queue />} /><Route path="duplicates" element={<Duplicates />} /><Route path="anomalies" element={<Anomalies />} />
        <Route path="reports" element={<Reports />} /><Route path="audit" element={<AuditLogs />} />
      </Route>
      <Route path="*" element={<Navigate to="/" />} />
    </Routes>
  );
}
