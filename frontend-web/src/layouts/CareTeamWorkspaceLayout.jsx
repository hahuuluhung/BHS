import { NavLink, Navigate, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { Activity, ClipboardList, HeartPulse, LogOut, Menu, Stethoscope, UserRound, X, ChevronRight } from 'lucide-react';
import { useMemo, useState } from 'react';
import { getStaffSession } from '../data/clinicalSession';
import { useAuth } from '../AuthContext';
import StaffAccountMenu from '../components/StaffAccountMenu';

export default function CareTeamWorkspaceLayout() {
  const staff = useMemo(() => getStaffSession(), []);
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const { logout: clearAuth } = useAuth();
  if (!staff || staff.role !== 'nurse') return <Navigate to="/staff/login" replace />;
  const sessionMatch = location.pathname.match(/^\/staff\/care\/session\/([^/]+)/);
  const sessionId = sessionMatch?.[1] || '';
  const sessionPath = sessionMatch ? `/staff/care/session/${sessionId}` : '';
  const activeTab = new URLSearchParams(location.search).get('tab') || 'patient';
  const sessionTabs = [
    { key: 'patient', label: 'Thông tin bệnh nhân', icon: UserRound },
    { key: 'intake', label: 'Phiếu tự khai', icon: ClipboardList },
    { key: 'vitals', label: 'Đo sinh hiệu', icon: HeartPulse },
  ];
  const activeSessionTab = sessionTabs.find((tab) => tab.key === activeTab) || sessionTabs[0];
  const navItems = [
    { to: '/staff/care', label: 'Bàn làm việc', icon: Activity, end: true },
  ];
  const pageTitles = {
    '/staff/care': 'Bàn làm việc',
    '/staff/care/intake': 'Phiếu tự khai',
    '/staff/care/vitals': 'Đo sinh hiệu',
    '/staff/care/patients': 'Tra cứu bệnh nhân',
    '/staff/care/profile': 'Hồ sơ cá nhân',
    '/staff/care/change-password': 'Đổi mật khẩu',
  };
  const title = sessionMatch ? activeSessionTab.label : (pageTitles[location.pathname] || 'Quy trình chăm sóc');

  function logout() {
    clearAuth();
    navigate('/staff/login', { replace: true });
  }

  return <div className="clinical-shell">
    {mobileOpen && <button className="clinical-scrim" onClick={() => setMobileOpen(false)} aria-label="Đóng menu" />}
    <aside className={`clinical-sidebar ${mobileOpen ? 'open' : ''}`}>
      <div className="clinical-brand"><span className="clinical-brand-mark"><Activity size={22} /></span><span><b>BHS</b><small>BETTER HEALTH SOLUTION</small></span><button className="clinical-close" onClick={() => setMobileOpen(false)} aria-label="Đóng menu"><X size={18} /></button></div>
      <NavLink to="/staff/care" className="clinical-unit" onClick={() => setMobileOpen(false)} aria-label="Về bàn làm việc điều dưỡng"><span className="clinical-unit-mark"><Stethoscope size={17} /></span><span><b>Cơ sở y tế</b><small>Không gian làm việc</small></span><ChevronRight size={15} /></NavLink>
      <div className="clinical-user-card"><span className="clinical-user-avatar">{staff.initials || 'NV'}</span><span><b>{staff.name}</b><small>{staff.accountRole}</small></span><i className="clinical-online-dot" /></div>
      <nav className="clinical-nav">{sessionMatch ? <div className="clinical-nav-group">
        <div className="clinical-nav-caption">HỒ SƠ ĐANG MỞ</div>
        {sessionTabs.map(({ key, label, icon: Icon }) => <NavLink key={key} to={`${sessionPath}?tab=${key}`} onClick={() => setMobileOpen(false)} className={() => `clinical-nav-link ${activeSessionTab.key === key ? 'active' : ''}`}><Icon size={18}/><span>{label}</span></NavLink>)}
        <div className="clinical-nav-session-back"><NavLink to="/staff/care" onClick={() => setMobileOpen(false)}><Activity size={16}/> Về bàn làm việc</NavLink></div>
      </div> : <div className="clinical-nav-group"><div className="clinical-nav-caption">QUY TRÌNH CHĂM SÓC</div>{navItems.map(({ to, label, icon: Icon, end }) => <NavLink key={to} to={to} end={end} onClick={() => setMobileOpen(false)} className={({ isActive }) => `clinical-nav-link ${isActive ? 'active' : ''}`}><Icon size={18} /><span>{label}</span></NavLink>)}</div>}
      </nav>
      <div className="clinical-sidebar-bottom"><button className="clinical-logout" onClick={logout}><LogOut size={16} /> Đăng xuất</button><div className="clinical-version">BHS · Better Health Solution <span>Web</span></div></div>
    </aside>
    <div className="clinical-main">
      <header className="clinical-topbar"><button className="clinical-mobile-menu" onClick={() => setMobileOpen(true)} aria-label="Mở menu"><Menu size={21} /></button><div className="clinical-breadcrumb"><span>Không gian chăm sóc</span><b>/</b><strong>{title}</strong></div><div className="clinical-top-actions"><StaffAccountMenu staff={staff} basePath="/staff/care" /></div></header>
      <main className="clinical-content"><Outlet context={{ staff }} /></main>
      <footer className="clinical-footer"><span>© 2026 BHS · Better Health Solution</span><span>Thông tin hiển thị theo vai trò được cấp quyền</span></footer>
    </div>
  </div>;
}

