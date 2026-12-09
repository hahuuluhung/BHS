import { NavLink, Navigate, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { Activity, CalendarCheck, ClipboardPlus, LogOut, Menu, UserPlus, X, ChevronRight, Stethoscope } from 'lucide-react';
import { useMemo, useState } from 'react';
import { getStaffSession } from '../data/clinicalSession';
import { useAuth } from '../AuthContext';
import StaffAccountMenu from '../components/StaffAccountMenu';

export default function ReceptionWorkspaceLayout() {
  const staff = useMemo(() => getStaffSession(), []);
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const { logout: clearAuth } = useAuth();
  if (!staff || staff.role !== 'reception') return <Navigate to="/staff/login" replace />;

  const pageTitles = {
    '/staff/reception': 'Bàn tiếp nhận',
    '/staff/reception/patient-create': 'Tạo hồ sơ bệnh nhân',
    '/staff/reception/checkin': 'Check-in lịch hẹn',
    '/staff/reception/walk-in': 'Tạo phiên khám trực tiếp',
    '/staff/reception/profile': 'Hồ sơ cá nhân',
    '/staff/reception/change-password': 'Đổi mật khẩu',
  };
  const title = pageTitles[location.pathname] || 'Tiếp nhận người bệnh';
  const navItems = [
    { to: '/staff/reception', label: 'Bàn tiếp nhận', icon: Activity, end: true },
    { to: '/staff/reception/patient-create', label: 'Tạo hồ sơ bệnh nhân', icon: UserPlus },
    { to: '/staff/reception/checkin', label: 'Check-in lịch hẹn', icon: CalendarCheck },
    { to: '/staff/reception/walk-in', label: 'Tạo phiên khám trực tiếp', icon: ClipboardPlus },
  ];

  function logout() {
    clearAuth();
    navigate('/staff/login', { replace: true });
  }

  return <div className="clinical-shell reception-shell">
    {mobileOpen && <button className="clinical-scrim" onClick={() => setMobileOpen(false)} aria-label="Đóng menu" />}
    <aside className={`clinical-sidebar ${mobileOpen ? 'open' : ''}`}>
      <div className="clinical-brand"><span className="clinical-brand-mark"><Activity size={22} /></span><span><b>BHS</b><small>BETTER HEALTH SOLUTION</small></span><button className="clinical-close" onClick={() => setMobileOpen(false)} aria-label="Đóng menu"><X size={18} /></button></div>
      <NavLink to="/staff/reception" className="clinical-unit" onClick={() => setMobileOpen(false)} aria-label="Về bàn tiếp nhận"><span className="clinical-unit-mark"><Stethoscope size={17} /></span><span><b>Cơ sở y tế</b><small>Không gian làm việc</small></span><ChevronRight size={15} /></NavLink>
      <div className="clinical-user-card"><span className="clinical-user-avatar">{staff.initials || 'TN'}</span><span><b>{staff.name}</b><small>{staff.accountRole}</small></span><i className="clinical-online-dot" /></div>
      <nav className="clinical-nav"><div className="clinical-nav-group"><div className="clinical-nav-caption">TIẾP ĐÓN NGƯỜI BỆNH</div>{navItems.map(({ to, label, icon: Icon, end }) => <NavLink key={to} to={to} end={end} onClick={() => setMobileOpen(false)} className={({ isActive }) => `clinical-nav-link ${isActive ? 'active' : ''}`}><Icon size={18} /><span>{label}</span></NavLink>)}</div></nav>
      <div className="clinical-sidebar-bottom"><button className="clinical-logout" onClick={logout}><LogOut size={16} /> Đăng xuất</button><div className="clinical-version">BHS · Better Health Solution <span>Web</span></div></div>
    </aside>
    <div className="clinical-main">
      <header className="clinical-topbar"><button className="clinical-mobile-menu" onClick={() => setMobileOpen(true)} aria-label="Mở menu"><Menu size={21} /></button><div className="clinical-breadcrumb"><span>Tiếp đón</span><b>/</b><strong>{title}</strong></div><div className="clinical-top-actions"><StaffAccountMenu staff={staff} basePath="/staff/reception" /></div></header>
      <main className="clinical-content"><Outlet context={{ staff }} /></main>
      <footer className="clinical-footer"><span>© 2026 BHS · Better Health Solution</span><span>Quyền tiếp nhận không bao gồm chỉnh sửa kết luận lâm sàng</span></footer>
    </div>
  </div>;
}

