import { useEffect, useState } from 'react';
import { Activity, ArrowLeft, ArrowRight, Eye, EyeOff, LockKeyhole, UserRoundPlus } from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { ApiError, hospitalApi } from '../api/client';
import { useAuth } from '../AuthContext';
import { useToast } from '../components/ToastProvider';

const emptyForm = {
  username: '',
  password: '',
  confirmPassword: '',
  name: '',
  dob: '',
  gender: '0',
  cccd: '',
  phone: '',
  email: '',
  address: '',
};

export default function PatientRegister() {
  const [form, setForm] = useState(emptyForm);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const navigate = useNavigate();
  const notify = useToast();
  const { login, user, isReady } = useAuth();

  useEffect(() => {
    if (isReady && user?.userType === 'patient') navigate('/portal', { replace: true });
  }, [isReady, navigate, user]);

  function update(field, value) {
    setForm(current => ({ ...current, [field]: value }));
    setError('');
  }

  async function submit(event) {
    event.preventDefault();
    setError('');
    if (!form.username.trim() || !form.password || !form.name.trim() || !form.dob || !form.cccd || !form.email.trim() || !form.address.trim()) {
      setError('Vui lòng nhập tên đăng nhập, mật khẩu, thông tin hồ sơ, email và địa chỉ.');
      return;
    }
    if (form.username.trim().length > 20) {
      setError('Tên đăng nhập tối đa 20 ký tự.');
      return;
    }
    if (form.password.length < 8 || form.password.length > 20) {
      setError('Mật khẩu phải có từ 8 đến 20 ký tự.');
      return;
    }
    if (form.password !== form.confirmPassword) {
      setError('Mật khẩu xác nhận không khớp.');
      return;
    }
    if (!/^\d{12}$/.test(form.cccd) || (form.phone.trim() && !/^\d{10}$/.test(form.phone.trim()))) {
      setError('CCCD phải gồm 12 chữ số; nếu có số điện thoại, vui lòng nhập đủ 10 chữ số.');
      return;
    }

    setBusy(true);
    try {
      const result = await hospitalApi.registerPatient({
        username: form.username.trim(),
        password: form.password,
        patient: {
          HoTen: form.name.trim(),
          NgaySinh: form.dob,
          GioiTinh: Number(form.gender),
          CCCD: form.cccd,
          SoDienThoai: form.phone.trim(),
          Email: form.email.trim(),
          DiaChi: form.address.trim(),
        },
      });
      login(result.item, 'patient');
      notify(result.linkedExistingProfile ? 'Tài khoản đã được liên kết với hồ sơ có sẵn.' : 'Đã tạo tài khoản và hồ sơ người bệnh.');
      navigate('/portal', { replace: true });
    } catch (requestError) {
      setError(requestError instanceof ApiError ? requestError.message : 'Không thể đăng ký. Vui lòng kiểm tra kết nối và thử lại.');
    } finally {
      setBusy(false);
    }
  }

  return <div className="patient-auth-shell patient-register-shell">
    <header className="patient-auth-header">
      <Link to="/patient/login" className="auth-brand patient-auth-brand"><span className="auth-brand-mark"><Activity size={22}/></span><span><b>BHS</b><small>BETTER HEALTH SOLUTION</small></span></Link>
      <Link to="/patient/login" className="patient-register-back"><ArrowLeft size={15}/> Đăng nhập</Link>
    </header>
    <main className="patient-register-main">
      <section className="patient-auth-card patient-register-card">
        <span className="auth-form-icon patient-auth-icon"><UserRoundPlus size={21}/></span>
        <span className="auth-kicker">CỔNG NGƯỜI BỆNH</span>
        <h2>Tạo tài khoản BHS</h2>
        <p>Nhập CCCD để liên kết hồ sơ đã được tiếp tân tạo. Nếu chưa có hồ sơ, thông tin bên dưới sẽ tạo hồ sơ mới cho bạn.</p>
        <form className="auth-form patient-register-form" onSubmit={submit}>
          <small className="patient-register-required-hint"><span className="patient-register-required-mark">*</span> Thông tin bắt buộc</small>
          <label htmlFor="register-username">Tên đăng nhập <span className="patient-register-required-mark">*</span></label>
          <div className="auth-input"><UserRoundPlus size={17}/><input id="register-username" autoComplete="username" maxLength={20} required value={form.username} onChange={event => update('username', event.target.value)} placeholder="Tạo tên đăng nhập" /></div>
          <div className="patient-register-grid">
            <div className="patient-register-field">
              <label htmlFor="register-password">Mật khẩu <span className="patient-register-required-mark">*</span></label>
              <div className="auth-input"><LockKeyhole size={17}/><input id="register-password" type={showPassword ? 'text' : 'password'} autoComplete="new-password" minLength={8} maxLength={20} required value={form.password} onChange={event => update('password', event.target.value)} placeholder="8–20 ký tự" /><button type="button" onClick={() => setShowPassword(value => !value)} aria-label="Hiện hoặc ẩn mật khẩu" aria-pressed={showPassword}>{showPassword ? <EyeOff size={17}/> : <Eye size={17}/>}</button></div>
            </div>
            <div className="patient-register-field">
              <label htmlFor="register-confirm-password">Nhập lại mật khẩu <span className="patient-register-required-mark">*</span></label>
              <div className="auth-input"><LockKeyhole size={17}/><input id="register-confirm-password" type={showConfirmPassword ? 'text' : 'password'} autoComplete="new-password" minLength={8} maxLength={20} required value={form.confirmPassword} onChange={event => update('confirmPassword', event.target.value)} placeholder="Nhập lại mật khẩu" /><button type="button" onClick={() => setShowConfirmPassword(value => !value)} aria-label="Hiện hoặc ẩn mật khẩu xác nhận" aria-pressed={showConfirmPassword}>{showConfirmPassword ? <EyeOff size={17}/> : <Eye size={17}/>}</button></div>
            </div>
            <label><span>Họ và tên <span className="patient-register-required-mark">*</span></span><input maxLength={20} required value={form.name} onChange={event => update('name', event.target.value)} placeholder="Nhập họ và tên" /></label>
            <label><span>Ngày sinh <span className="patient-register-required-mark">*</span></span><input type="date" required value={form.dob} onChange={event => update('dob', event.target.value)} /></label>
            <label>Giới tính<select value={form.gender} onChange={event => update('gender', event.target.value)}><option value="0">Nam</option><option value="1">Nữ</option><option value="2">Khác</option></select></label>
            <label><span>CCCD <span className="patient-register-required-mark">*</span></span><input inputMode="numeric" maxLength={12} required value={form.cccd} onChange={event => update('cccd', event.target.value.replace(/\D/g, '').slice(0, 12))} placeholder="12 chữ số" /></label>
            <label>Số điện thoại<input inputMode="tel" maxLength={10} value={form.phone} onChange={event => update('phone', event.target.value.replace(/\D/g, '').slice(0, 10))} placeholder="10 chữ số nếu có" /></label>
            <label><span>Email <span className="patient-register-required-mark">*</span></span><input type="email" maxLength={50} required value={form.email} onChange={event => update('email', event.target.value)} placeholder="Nhập email" /></label>
            <label className="patient-register-wide"><span>Địa chỉ <span className="patient-register-required-mark">*</span></span><input maxLength={50} required value={form.address} onChange={event => update('address', event.target.value)} placeholder="Địa chỉ hiện tại" /></label>
          </div>
          {error && <div className="auth-error" role="alert">{error}</div>}
          <button type="submit" className="auth-submit patient-auth-submit" disabled={busy}>{busy ? 'Đang tạo tài khoản...' : 'Đăng ký và tiếp tục'} <ArrowRight size={17}/></button>
        </form>
        <div className="patient-register-prompt">Đã có tài khoản? <Link to="/patient/login">Đăng nhập</Link></div>
      </section>
    </main>
    <footer className="patient-auth-footer">© 2026 BHS · Better Health Solution</footer>
  </div>;
}