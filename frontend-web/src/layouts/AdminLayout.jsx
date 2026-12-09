import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { Activity, Bell, CalendarDays, ClipboardList, FileClock, LayoutDashboard, LogOut, Menu, Settings2, ShieldCheck, UsersRound, UserRound, X } from 'lucide-react';
import { useState } from 'react';
import { useAuth } from '../AuthContext';

const NAV_ITEMS = [
  { to: '/admin', label: 'Tổng quan', icon: LayoutDashboard, end: true },
  { to: '/admin/staff', label: 'Nhân sự', icon: UsersRound },
  { to: '/admin/patients', label: 'Người bệnh', icon: UserRound },
  { to: '/admin/hospital', label: 'Cấu hình bệnh viện', icon: Settings2 },
  { to: '/admin/appointments', label: 'Lịch đặt khám', icon: CalendarDays },
  { to: '/admin/notifications', label: 'Thông báo', icon: Bell },
  { to: '/admin/audit', label: 'Nhật ký hoạt động', icon: FileClock },
];

const TITLES = {
  '/admin': 'Tổng quan',
  '/admin/staff': 'Quản lý nhân sự',
  '/admin/patients': 'Quản lý người bệnh',
  '/admin/hospital': 'Cấu hình bệnh viện',
  '/admin/appointments': 'Lịch đặt khám',
  '/admin/notifications': 'Thông báo bệnh viện',
  '/admin/audit': 'Nhật ký hoạt động',
};

export default function AdminLayout() {
  const { user, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const title = TITLES[location.pathname] || 'Quản trị hệ thống';

  async function signOut() {
    await logout();
    navigate('/admin/login', { replace: true });
  }

  return <div className="admin-shell">
    {mobileOpen && <button className="admin-scrim" onClick={() => setMobileOpen(false)} aria-label="Đóng menu" />}
    <aside className={`admin-sidebar${mobileOpen ? ' open' : ''}`}>
      <div className="admin-brand"><span><Activity size={21}/></span><div><b>BHS</b><small>TRANG QUẢN TRỊ</small></div><button onClick={() => setMobileOpen(false)} aria-label="Đóng menu"><X size={18}/></button></div>
      <div className="admin-sidebar-user"><span><ShieldCheck size={18}/></span><div><b>{user?.HoTen || 'Quản trị viên'}</b><small>Quản trị hệ thống</small></div></div>
      <nav className="admin-nav">{NAV_ITEMS.map(({ to, label, icon: Icon, end }) => <NavLink key={to} to={to} end={end} onClick={() => setMobileOpen(false)} className={({ isActive }) => `admin-nav-link${isActive ? ' active' : ''}`}><Icon size={18}/><span>{label}</span></NavLink>)}</nav>
      <div className="admin-sidebar-bottom"><div className="admin-sidebar-note"><ClipboardList size={16}/><span>Thao tác quản trị được ghi nhận trong nhật ký hệ thống.</span></div><button className="admin-logout" onClick={signOut}><LogOut size={16}/> Đăng xuất</button><small>BHS · Better Health Solution</small></div>
    </aside>
    <div className="admin-main">
      <header className="admin-topbar"><button className="admin-mobile-menu" onClick={() => setMobileOpen(true)} aria-label="Mở menu"><Menu size={21}/></button><div className="admin-breadcrumb"><span>Quản trị</span><b>/</b><strong>{title}</strong></div><div className="admin-top-user"><span><ShieldCheck size={16}/></span><div><b>{user?.HoTen || 'Quản trị viên'}</b><small>Admin</small></div></div></header>
      <main className="admin-content"><Outlet /></main>
      <footer className="admin-footer"><span>© 2026 BHS · Better Health Solution</span><span>Quản lý hệ thống và dữ liệu vận hành</span></footer>
    </div>
  </div>;
}