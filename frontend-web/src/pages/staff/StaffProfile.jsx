import PageHeader from '../../components/PageHeader';
import { useAccountProfileQuery } from '../../api/queries';

const ROLE_LABELS = { BS: 'Bác sĩ', DD: 'Điều dưỡng', TT: 'Tiếp tân' };
const PROFILE_KEYS = { BS: 'bacsi', DD: 'dieuduong', TT: 'tieptan' };

export default function StaffProfile() {
  const { data: account, isPending, error } = useAccountProfileQuery();
  const role = account?.MaVaiTro || '';
  const profile = account?.[PROFILE_KEYS[role]];
  const rows = [
    ['Họ và tên', profile?.HoTen],
    ['Vai trò', ROLE_LABELS[role]],
    ['Tên đăng nhập', account?.TenDangNhap],
    ['Số điện thoại', profile?.SoDienThoai],
    ['Email', profile?.Email],
    ['Khoa', profile?.MaKhoa?.TenKhoa],
    ['Chuyên môn', profile?.ChuyenMon],
    ['Học vị', profile?.HocVi],
    ['Ngày vào làm', profile?.NgayVaoLam ? new Date(`${profile.NgayVaoLam}T00:00:00`).toLocaleDateString('vi-VN') : null],
  ].filter(([, value]) => value);

  return <div className="account-profile-page">
    <PageHeader eyebrow="TÀI KHOẢN NHÂN SỰ" title="Hồ sơ cá nhân" description="Thông tin nhân sự được liên kết với tài khoản đang đăng nhập." />
    {isPending ? <div className="clinical-panel clinical-empty">Đang tải hồ sơ...</div>
      : error ? <div className="clinical-panel clinical-empty">Không tải được hồ sơ: {error.message}</div>
        : <section className="clinical-panel account-profile-panel">
          <div className="account-profile-heading">
            <span className="account-profile-avatar">{profile?.HoTen?.trim()?.slice(0, 1)?.toUpperCase() || 'N'}</span>
            <div><h2>{profile?.HoTen || 'Nhân sự'}</h2><p>{ROLE_LABELS[role] || 'Nhân sự BHS'}</p></div>
          </div>
          <div className="account-profile-readonly-grid">
            {rows.map(([label, value]) => <div key={label}><small>{label}</small><b>{value}</b></div>)}
          </div>
        </section>}
  </div>;
}