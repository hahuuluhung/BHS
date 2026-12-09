import { useState } from 'react';
import { Activity, ArrowRight, Eye, EyeOff, LockKeyhole, ShieldCheck, UserRound } from 'lucide-react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { ApiError } from '../api/client';
import { useAuth } from '../AuthContext';
import { useLoginMutation } from '../api/queries';

export default function AdminLogin() {
  const [username, setUsername] = useState('admin01');
  const [password, setPassword] = useState('Admin@123');
  const [showPassword, setShowPassword] = useState(false);
  const navigate = useNavigate();
  const { user, userType, isReady, login } = useAuth();
  const loginMutation = useLoginMutation('admin');

  if (isReady && user && userType === 'admin') return <Navigate to="/admin" replace />;

  function signIn(event) {
    event.preventDefault();
    loginMutation.mutate(
      { username: username.trim(), password },
      {
        onSuccess: (data) => {
          if (!data?.item) return;
          login(data.item, 'admin');
          navigate('/admin', { replace: true });
        },
      },
    );
  }

  const errorMessage = loginMutation.isError
    ? (loginMutation.error instanceof ApiError ? loginMutation.error.message : 'Không kết nối được máy chủ.')
    : '';

  return <div className="admin-login-shell">
    <header className="admin-login-brand"><span><Activity size={21}/></span><b>BHS</b><small>BETTER HEALTH SOLUTION</small></header>
    <main className="admin-login-card">
      <div className="admin-login-icon"><ShieldCheck size={24}/></div>
      <span className="admin-eyebrow">CỔNG QUẢN TRỊ</span>
      <h1>Đăng nhập admin</h1>
      <p>Đăng nhập bằng tài khoản quản trị để quản lý cấu hình và dữ liệu hệ thống.</p>
      <form onSubmit={signIn} className="admin-login-form">
        <label htmlFor="admin-username">Tên đăng nhập</label>
        <div className="admin-login-input"><UserRound size={17}/><input id="admin-username" value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="username" required /></div>
        <label htmlFor="admin-password">Mật khẩu</label>
        <div className="admin-login-input"><LockKeyhole size={17}/><input id="admin-password" type={showPassword ? 'text' : 'password'} value={password} onChange={(event) => setPassword(event.target.value)} autoComplete="current-password" required /><button type="button" onClick={() => setShowPassword((value) => !value)} aria-label="Hiện hoặc ẩn mật khẩu">{showPassword ? <EyeOff size={17}/> : <Eye size={17}/>}</button></div>
        {errorMessage && <div className="auth-error">{errorMessage}</div>}
        <button className="admin-login-submit" type="submit" disabled={loginMutation.isPending}>{loginMutation.isPending ? 'Đang đăng nhập...' : 'Đăng nhập'} <ArrowRight size={17}/></button>
      </form>
      <div className="admin-login-demo"><b>Tài khoản demo</b><span>admin01 · Admin@123</span><small>Có thể đăng nhập bằng các tài khoản admin đã được tạo trong seed dữ liệu.</small></div>
      <Link className="admin-login-back" to="/staff/login">Quay lại cổng nhân viên</Link>
    </main>
    <footer>© 2026 BHS · Better Health Solution</footer>
  </div>;
}