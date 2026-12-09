import { useEffect, useRef, useState } from 'react';
import { NavLink } from 'react-router-dom';
import { ChevronDown, KeyRound, UserRound } from 'lucide-react';

export default function StaffAccountMenu({ staff, basePath }) {
  const [open, setOpen] = useState(false);
  const menuRef = useRef(null);

  useEffect(() => {
    function closeOnOutsideClick(event) {
      if (!menuRef.current?.contains(event.target)) setOpen(false);
    }
    function closeOnEscape(event) {
      if (event.key === 'Escape') setOpen(false);
    }
    document.addEventListener('pointerdown', closeOnOutsideClick);
    document.addEventListener('keydown', closeOnEscape);
    return () => {
      document.removeEventListener('pointerdown', closeOnOutsideClick);
      document.removeEventListener('keydown', closeOnEscape);
    };
  }, []);

  return <div className="clinical-staff-profile-control" ref={menuRef}>
    <div className="clinical-top-profile">
      <span>{staff.initials || 'NV'}</span>
      <div>
        <b>{staff.name}</b>
        <small>{staff.accountRole}</small>
      </div>
    </div>
    <button
      className="clinical-staff-profile-toggle"
      type="button"
      aria-label="Mở menu tài khoản"
      aria-expanded={open}
      onClick={() => setOpen((current) => !current)}
    >
      <ChevronDown size={16} />
    </button>
    {open && <div className="clinical-staff-profile-dropdown" role="menu">
      <NavLink to={`${basePath}/profile`} role="menuitem" onClick={() => setOpen(false)}>
        <UserRound size={16} /> Hồ sơ cá nhân
      </NavLink>
      <NavLink to={`${basePath}/change-password`} role="menuitem" onClick={() => setOpen(false)}>
        <KeyRound size={16} /> Đổi mật khẩu
      </NavLink>
    </div>}
  </div>;
}