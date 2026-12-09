import { useState } from 'react';
import { Activity, ArrowRight, Eye, EyeOff, LockKeyhole, UserRound, ShieldCheck, Stethoscope, ClipboardList, ClipboardPlus } from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { ApiError } from '../api/client';
import { useAuth } from '../AuthContext';
import { useLoginMutation } from '../api/queries';

const demoChoices = [
  { username: 'bs_nguyenminhtuan', label: 'Bác sĩ', detail: 'bs_nguyenminhtuan', icon: Stethoscope },
  { username: 'dd_nguyenthihoa', label: 'Điều dưỡng', detail: 'dd_nguyenthihoa', icon: ClipboardList },
  { username: 'tt_dinhvankhoa', label: 'Tiếp tân', detail: 'tt_dinhvankhoa', icon: ClipboardPlus },
];

const ROLE_ROUTES = {
  BS: '/staff/clinical',
  DD: '/staff/care',
  TT: '/staff/reception',
};

export default function StaffLogin() {
  const [username, setUsername] = useState('bs_nguyenminhtuan');
  const [password, setPassword] = useState('Pass@123');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();
  const { login } = useAuth();
  const loginMutation = useLoginMutation('staff');

  function signIn(event) {
    event.preventDefault();
    setError('');
    loginMutation.mutate(
      { username: username.trim(), password },
      {
        onSuccess: (data) => {
          const staff = data?.item;
          const roleCode = typeof staff?.MaVaiTro === 'object'
            ? staff.MaVaiTro?.MaVaiTro
            : staff?.MaVaiTro;
          const target = ROLE_ROUTES[String(roleCode || '').toUpperCase()];

          if (!staff || !target) {
            setError(`Vai trò "${roleCode || 'không xác định'}" chưa được hỗ trợ.`);
            return;
          }

          // Keep the backend response intact; the destination is selected from item.MaVaiTro.
          login(staff, 'staff');
          navigate(target, { replace: true });
        },
      },
    );
  }

  function chooseDemoAccount(account) {
    setUsername(account);
    setPassword('Pass@123');
    setError('');
    loginMutation.reset();
  }

  const errorMessage = loginMutation.isError
    ? (loginMutation.error instanceof ApiError ? loginMutation.error.message : 'Không kết nối được server')
    : '';

  return <div className="auth-shell staff-auth-shell">
    <section className="auth-visual staff-auth-visual">
      <div className="auth-brand"><span className="auth-brand-mark"><Activity size={23}/></span><span><b>BHS</b><small>BETTER HEALTH SOLUTION</small></span></div>
      <div className="auth-visual-copy">
        <span className="auth-kicker"><i/> KHÔNG GIAN DÀNH CHO NHÂN VIÊN Y TẾ</span>
        <h1>Tập trung vào<br/><em>chăm sóc người bệnh.</em></h1>
        <p>Mọi thông tin cần thiết cho một quy trình khám liền mạch — từ tiếp nhận, sinh hiệu đến kết luận lâm sàng.</p>
        <div className="auth-feature-list">
          <div><span><Stethoscope size={17}/></span><div><b>Không gian bác sĩ</b><small>Tra cứu hồ sơ, lịch sử và kết luận khám</small></div></div>
          <div><span><ClipboardList size={17}/></span><div><b>Không gian điều dưỡng</b><small>Rà soát phiếu tự khai và cập nhật sinh hiệu</small></div></div>
          <div><span><ClipboardPlus size={17}/></span><div><b>Không gian tiếp tân</b><small>Check-in lịch hẹn và tạo phiếu khám trực tiếp</small></div></div>
          <div><span><ShieldCheck size={17}/></span><div><b>Phân quyền theo vai trò</b><small>Đăng nhập chung, tự mở đúng workspace theo tài khoản</small></div></div>
        </div>
      </div>
      <div className="auth-visual-footer">BHS · Hệ thống hỗ trợ quy trình khám lâm sàng</div>
      <div className="auth-decoration auth-decoration-one"/><div className="auth-decoration auth-decoration-two"/>
    </section>
    <section className="auth-form-side">
      <div className="auth-form-wrap">
        <div className="auth-form-heading"><span className="auth-form-icon"><LockKeyhole size={21}/></span><span className="auth-kicker">CỔNG NHÂN SỰ Y TẾ</span><h2>Đăng nhập hệ thống</h2><p>Một cổng đăng nhập chung. BHS tự mở không gian làm việc theo vai trò của tài khoản.</p></div>
        <form onSubmit={signIn} className="auth-form">
          <label htmlFor="staff-username">Tên đăng nhập</label>
          <div className="auth-input">
            <UserRound size={17}/>
            <input
              id="staff-username"
              value={username}
              onChange={event => { setUsername(event.target.value); setError(''); }}
              placeholder="Ví dụ: bs_nguyenminhtuan"
              autoComplete="username"
            />
          </div>
          <label htmlFor="staff-password">Mật khẩu</label>
          <div className="auth-input">
            <LockKeyhole size={17}/>
            <input
              id="staff-password"
              type={showPassword ? 'text' : 'password'}
              value={password}
              onChange={event => { setPassword(event.target.value); setError(''); }}
              autoComplete="current-password"
            />
            <button type="button" onClick={() => setShowPassword(value => !value)} aria-label="Hiện hoặc ẩn mật khẩu">
              {showPassword ? <EyeOff size={17}/> : <Eye size={17}/>}
            </button>
          </div>
          <div className="auth-options"><span>Phiên làm việc kết thúc khi bạn đăng xuất.</span><a href="#support">Hỗ trợ đăng nhập</a></div>
          {(error || errorMessage) && <div className="auth-error">{error || errorMessage}</div>}
          <button className="auth-submit" type="submit" disabled={loginMutation.isPending}>
            {loginMutation.isPending ? 'Đang đăng nhập...' : 'Đăng nhập'} <ArrowRight size={17}/>
          </button>
        </form>
        <div className="auth-demo-box">
          <div className="auth-demo-heading"><b>Truy cập nhanh bản demo</b></div>
          <div className="auth-demo-choices">
            {demoChoices.map(({ username: account, label, detail, icon: Icon }) => (
              <button
                type="button"
                key={account}
                className={username === account ? 'active' : ''}
                onClick={() => chooseDemoAccount(account)}
                aria-pressed={username === account}
              >
                <Icon size={16}/>
                <span><b>{label}</b><small>{detail}</small></span>
              </button>
            ))}
          </div>
          <small className="auth-demo-note">Mật khẩu demo: <b>Pass@123</b>. Tài khoản mẫu tương ứng với các vai trò trong hệ thống.</small>
        </div>
        <div className="auth-switch">Bạn là bệnh nhân? <Link to="/patient/login">Đăng nhập cổng người bệnh <ArrowRight size={14}/></Link></div>
        <div className="auth-switch">Quản trị hệ thống? <Link to="/admin/login">Đăng nhập trang admin <ArrowRight size={14}/></Link></div>
      </div>
      <div className="auth-copyright">© 2026 BHS · Better Health Solution</div>
    </section>
  </div>;
}
