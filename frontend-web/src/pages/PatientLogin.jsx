import {useEffect, useState} from 'react';
import { Activity, ArrowRight, Eye, EyeOff, LockKeyhole, UserRound, HeartPulse } from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { ApiError } from '../api/client';
import { useLoginMutation } from '../api/queries';
import { useAuth } from '../AuthContext';

export default function PatientLogin() {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const navigate = useNavigate();
  const { login, user, isReady } = useAuth();
  const loginMutation = useLoginMutation();

  useEffect(() => {
    if (isReady && user?.userType === 'patient') navigate('/portal', { replace: true });
  }, [isReady, navigate, user]);

function signIn(event) {
  event.preventDefault();
  loginMutation.mutate(
    {username: username.trim(), password},
    {
      onSuccess: (data) => {
        login(data.item, 'patient');
        navigate('/portal',{replace: true});
      }
    }
  )
}

const errorMessage = loginMutation.isError
    ? (loginMutation.error instanceof ApiError ? loginMutation.error.message : 'Không kết nối được server')
    : '';

  return <div className="patient-auth-shell">
    <header className="patient-auth-header"><Link to="/portal" className="auth-brand patient-auth-brand"><span className="auth-brand-mark"><Activity size={22}/></span><span><b>BHS</b><small>BETTER HEALTH SOLUTION</small></span></Link><span className="patient-auth-help">Cần hỗ trợ? <b>Liên hệ quầy tiếp đón</b></span></header>
    <main className="patient-auth-main">
      <section className="patient-auth-intro"><div className="patient-auth-art"><div className="patient-auth-heart"><HeartPulse size={62}/></div><span className="patient-art-dot dot-one"/><span className="patient-art-dot dot-two"/><span className="patient-art-dot dot-three"/></div><span className="auth-kicker">ĐỒNG HÀNH CÙNG SỨC KHỎE CỦA BẠN</span><h1>Chủ động chăm sóc,<br/><em>an tâm mỗi ngày.</em></h1><p>Đặt lịch khám, theo dõi hồ sơ sức khỏe và xem lại kết quả khám tại một nơi.</p></section>
      <section className="patient-auth-card"><span className="auth-form-icon patient-auth-icon"><LockKeyhole size={21}/></span><span className="auth-kicker">CỔNG NGƯỜI BỆNH</span><h2>Chào mừng bạn trở lại</h2><p>Đăng nhập để tiếp tục sử dụng dịch vụ BHS.</p>

          <form onSubmit={signIn} className="auth-form">
          <label htmlFor="patient-username">Tên đăng nhập</label>
          <div className="auth-input"><UserRound size={17}/>
            <input
                id="patient-username"
                value={username}
                onChange={e=>setUsername(e.target.value)}
                autoComplete="username"
                placeholder="Tên đăng nhập"/>
          </div>
          <label htmlFor="patient-password">Mật khẩu</label>
          <div className="auth-input">
            <LockKeyhole size={17}/>
            <input
                id="patient-password"
                type={showPassword?'text':'password'}
                value={password}
                onChange={e=>setPassword(e.target.value)}
                autoComplete="current-password"/>
            <button
                type="button"
                onClick={()=>setShowPassword(v=>!v)}
                aria-label="Hiện hoặc ẩn mật khẩu">{showPassword?<EyeOff size={17}/>:<Eye size={17}/>}
            </button>
          </div>
          <div className="auth-options"><span>Phiên làm việc kết thúc khi bạn đăng xuất.</span></div>

            {errorMessage && <div className="auth-error">{errorMessage}</div>}

          <button
              type="submit"
              className="auth-submit patient-auth-submit"
              disabled={loginMutation.isPending}
          >
          {loginMutation.isPending ? 'Đang đăng nhập...' : 'Đăng nhập'} <ArrowRight size={17}/>
          </button>
        </form>
        <div className="patient-auth-demo"><b>Tài khoản mẫu cục bộ</b><span>bn_an / Bn@12345</span><small>Đăng nhập và dữ liệu được xác thực bởi Backend BHS.</small></div>
        <div className="patient-register-prompt">Chưa có tài khoản? <Link to="/patient/register">Đăng ký người bệnh</Link></div>
        {/*<div className="auth-switch">Bạn là nhân viên y tế? <Link to="/staff/login">Đăng nhập nhân sự <ArrowRight size={14}/></Link></div>*/}
      </section>
    </main>
    <footer className="patient-auth-footer">© 2026 BHS · Better Health Solution</footer>
  </div>;
}
