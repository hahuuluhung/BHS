import { Navigate, Route, Routes } from 'react-router-dom';
import ClinicalWorkspaceLayout from './layouts/ClinicalWorkspaceLayout';
import CareTeamWorkspaceLayout from './layouts/CareTeamWorkspaceLayout';
import ReceptionWorkspaceLayout from './layouts/ReceptionWorkspaceLayout';
import PortalLayout from './layouts/PortalLayout';
import ClinicalHome from './pages/staff/ClinicalHome';
import CareTeamHome from './pages/staff/CareTeamHome';
import ReceptionHome from './pages/staff/ReceptionHome';
import ReceptionWalkIn from './pages/staff/ReceptionWalkIn';
import ReceptionPatientCreate from './pages/staff/ReceptionPatientCreate';
import ClinicalCheckin from './pages/staff/ClinicalCheckin';
import SessionWorkspace from './pages/staff/SessionWorkspace';
import StaffProfile from './pages/staff/StaffProfile';
import ChangePasswordPage from './pages/ChangePasswordPage';
import PatientHome from './pages/portal/PatientHome';
import PortalBooking from './pages/portal/PortalBooking';
import { PortalAppointments, PortalNotifications, PortalRecords, PortalProfile, PortalHealth, PortalInfo, PortalInvoices } from './pages/portal/PortalPages';
import PortalIntake from './pages/portal/PortalIntake';
import StaffLogin from './pages/StaffLogin';
import PatientLogin from './pages/PatientLogin';
import PatientRegister from './pages/PatientRegister';
import ProtectedRoute from './components/ProtectedRoute';
import AdminLogin from './pages/AdminLogin';
import AdminLayout from './layouts/AdminLayout';
import AdminConsole from './pages/admin/AdminConsole';
import AdminNotifications from './pages/admin/AdminNotifications';

export default function App(){
  return <Routes>
      <Route path="/login" element={<Navigate to="/patient/login" replace/>}/>
      <Route path="/staff/login" element={<StaffLogin/>}/>
      <Route path="/admin/login" element={<AdminLogin/>}/>
      <Route path="/patient/login" element={<PatientLogin/>}/>
      <Route path="/patient/register" element={<PatientRegister/>}/>
      <Route path="/portal/login" element={<Navigate to="/patient/login" replace/>}/>
      <Route element={<ProtectedRoute userType="staff"/>}>
        <Route path="/staff/clinical" element={<ClinicalWorkspaceLayout/>}>
          <Route index element={<ClinicalHome/>}/>
          <Route path="profile" element={<StaffProfile/>}/>
          <Route path="change-password" element={<ChangePasswordPage profilePath="/staff/clinical/profile"/>}/>
          <Route path="session/:sessionId" element={<SessionWorkspace/>}/>
          <Route path="patients" element={<Navigate to="/staff/clinical" replace/>}/>
          <Route path="visits" element={<Navigate to="/staff/clinical" replace/>}/>
          <Route path="conclusion" element={<Navigate to="/staff/clinical" replace/>}/>
          <Route path="checkin" element={<Navigate to="/staff/reception/checkin" replace/>}/>
          <Route path="intake" element={<Navigate to="/staff/care/intake" replace/>}/>
          <Route path="vitals" element={<Navigate to="/staff/care/vitals" replace/>}/>
        </Route>
        <Route path="/staff/care" element={<CareTeamWorkspaceLayout/>}>
          <Route index element={<CareTeamHome/>}/>
          <Route path="profile" element={<StaffProfile/>}/>
          <Route path="change-password" element={<ChangePasswordPage profilePath="/staff/care/profile"/>}/>
          <Route path="session/:sessionId" element={<SessionWorkspace/>}/>
          <Route path="intake" element={<Navigate to="/staff/care" replace/>}/>
          <Route path="vitals" element={<Navigate to="/staff/care" replace/>}/>
          <Route path="patients" element={<Navigate to="/staff/care" replace/>}/>
        </Route>
        <Route path="/staff/reception" element={<ReceptionWorkspaceLayout/>}>
          <Route index element={<ReceptionHome/>}/>
          <Route path="profile" element={<StaffProfile/>}/>
          <Route path="change-password" element={<ChangePasswordPage profilePath="/staff/reception/profile"/>}/>
          <Route path="patient-create" element={<ReceptionPatientCreate/>}/>
          <Route path="checkin" element={<ClinicalCheckin/>}/>
          <Route path="walk-in" element={<ReceptionWalkIn/>}/>
        </Route>
      </Route>
      <Route element={<ProtectedRoute userType="admin"/>}>
        <Route path="/admin" element={<AdminLayout/>}>
          <Route index element={<AdminConsole section="overview"/>}/>
          <Route path="staff" element={<AdminConsole section="staff"/>}/>
          <Route path="patients" element={<AdminConsole section="patients"/>}/>
          <Route path="hospital" element={<AdminConsole section="hospital"/>}/>
          <Route path="appointments" element={<AdminConsole section="appointments"/>}/>
          <Route path="notifications" element={<AdminNotifications/>}/>
          <Route path="audit" element={<AdminConsole section="auditLogs"/>}/>
        </Route>
      </Route>
      <Route element={<ProtectedRoute userType="patient"/>}>
        <Route path="/portal" element={<PortalLayout/>}>
          <Route index element={<PatientHome/>}/>
          <Route path="book" element={<PortalBooking/>}/>
          <Route path="appointments" element={<PortalAppointments/>}/>
          <Route path="notifications" element={<PortalNotifications/>}/>
          <Route path="intake/:sessionId" element={<PortalIntake/>}/>
          <Route path="records" element={<PortalRecords/>}/>
          <Route path="invoices" element={<PortalInvoices/>}/>
          <Route path="health" element={<PortalHealth/>}/>
          <Route path="profile" element={<PortalProfile/>}/>
          <Route path="change-password" element={<ChangePasswordPage profilePath="/portal/profile"/>}/>
          <Route path="support" element={<PortalInfo kind="support"/>}/>
        </Route>
      </Route>
      <Route path="/" element={<Navigate to="/staff/login" replace/>}/>
      <Route path="*" element={<Navigate to="/staff/login" replace/>}/>
  </Routes>;
}
