import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { Activity, Bell, ChevronDown, Home, KeyRound, UserRound, Menu, ClipboardList, LogOut, CircleHelp, ReceiptText } from 'lucide-react';
import { useState } from 'react';
import {useAuth} from "../AuthContext.jsx";

export default function PortalLayout() {
  const { user, logout } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const navigate = useNavigate();
  const patientName = user?.benhnhan?.HoTen || '';
  const patientInitials = patientName.trim().split(/\s+/).slice(-2).map((part) => part[0]).join('').toUpperCase() || 'BN';
  return <div className="portal-shell umc-portal-shell">
    <header className="portal-header umc-portal-header">
      <div className="portal-header-inner">
        <button className="brand-lockup portal-brand umc-brand" onClick={() => navigate('/portal')}>
          <div className="brand-mark"><Activity size={22}/></div>
          <div><b>BHS</b><small>BETTER HEALTH SOLUTION</small></div>
        </button>
        <nav className="portal-nav">
          <NavLink to="/portal" end>Trang chủ</NavLink>
          <NavLink to="/portal/notifications">Thông báo</NavLink>
          <NavLink to="/portal/appointments">Lịch sử đặt khám</NavLink>
          <NavLink to="/portal/records">Hồ sơ sức khỏe</NavLink>
          <NavLink to="/portal/health">Chỉ số sức khỏe</NavLink>
        </nav>
        <div className="portal-user">
          <span className="avatar avatar-blue avatar-md">{patientInitials}</span>
          <span><b>{user?.benhnhan?.HoTen}</b></span>
          <div className="portal-profile-control">
            <button
              className="portal-profile-toggle"
              type="button"
              aria-label="Mở hồ sơ cá nhân"
              aria-expanded={profileOpen}
              onClick={() => setProfileOpen((open) => !open)}>
              <ChevronDown size={15}/>
            </button>
            {profileOpen && <div className="portal-profile-dropdown" role="menu">
              <NavLink to="/portal/profile" role="menuitem" onClick={() => setProfileOpen(false)}><UserRound size={15}/> Hồ sơ cá nhân</NavLink>
              <NavLink to="/portal/change-password" role="menuitem" onClick={() => setProfileOpen(false)}><KeyRound size={15}/> Đổi mật khẩu</NavLink>
            </div>}
          </div>
          <button className="portal-logout" onClick={async () => { await logout(); navigate('/patient/login', { replace: true }); }}><LogOut size={15}/> Đăng xuất</button>
          <button className="portal-mobile-menu" onClick={() => setMenuOpen(!menuOpen)} aria-label="Mở menu"><Menu size={20}/></button>
        </div>
      </div>
      {menuOpen && <div className="portal-mobile-links">
        <NavLink to="/portal" end onClick={() => setMenuOpen(false)}><Home size={15}/> Trang chủ</NavLink>
        <NavLink to="/portal/notifications" onClick={() => setMenuOpen(false)}><Bell size={15}/> Thông báo</NavLink>
        <NavLink to="/portal/appointments" onClick={() => setMenuOpen(false)}><ClipboardList size={15}/> Lịch sử đặt khám</NavLink>
        <NavLink to="/portal/records" onClick={() => setMenuOpen(false)}><Activity size={15}/> Hồ sơ sức khỏe</NavLink>
        <NavLink to="/portal/health" onClick={() => setMenuOpen(false)}><Activity size={15}/> Chỉ số sức khỏe</NavLink>
        <NavLink to="/portal/profile" onClick={() => setMenuOpen(false)}><UserRound size={15}/> Hồ sơ cá nhân</NavLink>
        <NavLink to="/portal/change-password" onClick={() => setMenuOpen(false)}><KeyRound size={15}/> Đổi mật khẩu</NavLink>
        <button onClick={async () => { setMenuOpen(false); await logout(); navigate('/patient/login', { replace: true }); }}><LogOut size={15}/> Đăng xuất</button>
      </div>}
    </header>
    <main className="portal-content umc-portal-content"><Outlet /></main>
    <footer className="portal-footer"><div className="portal-footer-inner"><span>© 2026 BHS · Better Health Solution</span><span>Liên hệ quầy tiếp đón để được hỗ trợ</span></div></footer>
    <nav className="portal-bottom-nav umc-bottom-nav">
      <NavLink to="/portal" end><Home size={19}/><span>Trang chủ</span></NavLink>
      <NavLink to="/portal/appointments"><ClipboardList size={19}/><span>Đặt khám</span></NavLink>
      <NavLink to="/portal/invoices"><ReceiptText size={19}/><span>Hóa đơn</span></NavLink>
      <NavLink to="/portal/support"><CircleHelp size={19}/><span>Hỗ trợ</span></NavLink>
      <NavLink to="/portal/profile"><UserRound size={19}/><span>Cá nhân</span></NavLink>
    </nav>
  </div>;
}
