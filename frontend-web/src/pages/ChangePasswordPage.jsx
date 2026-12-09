import { Link } from 'react-router-dom';
import AccountSecurityForm from '../components/AccountSecurityForm';
import PageHeader from '../components/PageHeader';

export default function ChangePasswordPage({ profilePath }) {
  const isPatient = profilePath.startsWith('/portal/');

  return <div className="account-profile-page account-change-password-page">
    <PageHeader
      eyebrow={isPatient ? 'TÀI KHOẢN NGƯỜI BỆNH' : 'TÀI KHOẢN NHÂN SỰ'}
      title="Đổi mật khẩu"
      description="Nhập mật khẩu hiện tại để xác nhận thay đổi."
      action={<Link className="button button-secondary" to={profilePath}>Quay lại hồ sơ cá nhân</Link>}
    />
    <AccountSecurityForm />
  </div>;
}