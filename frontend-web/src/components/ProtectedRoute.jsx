import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '../AuthContext';

export default function ProtectedRoute({ userType: expectedUserType }) {
  const { user, userType, isReady } = useAuth();
  const loginPath = expectedUserType === 'staff'
    ? '/staff/login'
    : expectedUserType === 'admin'
      ? '/admin/login'
      : '/patient/login';

  if (!isReady) return <div className="auth-loading">Đang kiểm tra phiên đăng nhập...</div>;
  if (!user || userType !== expectedUserType) {
    return <Navigate to={loginPath} replace />;
  }
  return <Outlet />;
}