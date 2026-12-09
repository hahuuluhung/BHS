const ROLE_CONFIG = {
  BS: {
    role: 'doctor',
    label: 'Bác sĩ',
    profileKey: 'bacsi',
    idKey: 'MaBacSi',
  },
  DD: {
    role: 'nurse',
    label: 'Điều dưỡng',
    profileKey: 'dieuduong',
    idKey: 'MaDieuDuong',
  },
  TT: {
    role: 'reception',
    label: 'Tiếp tân',
    profileKey: 'tieptan',
    idKey: 'MaTiepTan',
  },
};

const DEPARTMENTS = {
  K001: 'Tim mạch',
  K002: 'Nội tổng quát',
  K003: 'Nhi khoa',
  K004: 'Da liễu',
  K005: 'Tai Mũi Họng',
};

function getRoleCode(value) {
  if (typeof value === 'string') return value.toUpperCase();
  if (value && typeof value === 'object') {
    return String(value.MaVaiTro || value.maVaiTro || value.code || '').toUpperCase();
  }
  return '';
}

function getInitials(name) {
  const parts = String(name || '').trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return 'NV';
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

function getDepartment(profile, role) {
  const department = profile?.MaKhoa;
  if (department && typeof department === 'object') {
    return department.TenKhoa || department.tenKhoa || DEPARTMENTS[department.MaKhoa] || department.MaKhoa || 'Cơ sở TP. Hồ Chí Minh';
  }
  if (typeof department === 'string' && department.trim()) {
    return DEPARTMENTS[department] || department;
  }
  return role === 'reception' ? 'Tiếp nhận' : 'Cơ sở TP. Hồ Chí Minh';
}

/**
 * Adapt the backend login response's `item` to the small profile shape used by
 * the staff workspaces. Routing is always determined from item.MaVaiTro.
 */
export function normalizeStaffAccount(account) {
  if (!account || typeof account !== 'object') return null;
  const roleCode = getRoleCode(account.MaVaiTro);
  const config = ROLE_CONFIG[roleCode];
  if (!config) return null;

  const profile = account[config.profileKey] || {};
  const name = profile.HoTen || account.HoTen || account.TenDangNhap || 'Nhân viên y tế';
  const role = config.role;

  return {
    role,
    roleCode,
    accountRole: config.label,
    accountId: account.MaTaiKhoan || '',
    username: account.TenDangNhap || '',
    staffId: profile[config.idKey] || account.MaTaiKhoan || '',
    name,
    title: config.label,
    department: getDepartment(profile, role),
    departmentCode: typeof profile.MaKhoa === 'string' ? profile.MaKhoa : (profile.MaKhoa?.MaKhoa || ''),
    specialty: profile.ChuyenMon || '',
    degree: profile.HocVi || '',
    email: profile.Email || '',
    phone: profile.SoDienThoai || '',
    initials: getInitials(name),
    source: account,
  };
}

/** Read the authenticated staff account stored by AuthContext after login. */
export function getStaffSession() {
  try {
    const account = JSON.parse(sessionStorage.getItem('user') || 'null');
    if (account?.userType !== 'staff') return null;
    return normalizeStaffAccount(account);
  } catch {
    return null;
  }
}

export function getSessionStatus(status) {
  if (status === 2) return 'Hoàn thành';
  if (status === 1) return 'Đang khám';
  return 'Chờ khám';
}

export function calculateAge(dateString) {
  if (!dateString) return '—';
  const dob = new Date(`${dateString}T00:00:00`);
  if (Number.isNaN(dob.getTime())) return '—';
  const today = new Date();
  let age = today.getFullYear() - dob.getFullYear();
  const monthDelta = today.getMonth() - dob.getMonth();
  if (monthDelta < 0 || (monthDelta === 0 && today.getDate() < dob.getDate())) age -= 1;
  return `${age} tuổi`;
}
