import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Activity, CalendarCheck, CalendarDays, ClipboardList, FileClock, Hospital, Plus, RotateCcw, Search, ShieldCheck, Stethoscope, UsersRound, UserRound, X } from 'lucide-react';
import { hospitalApi } from '../../api/client';
import { useToast } from '../../components/ToastProvider';

const WEEKDAYS = [
  { value: 2, label: 'Thứ Hai' },
  { value: 3, label: 'Thứ Ba' },
  { value: 4, label: 'Thứ Tư' },
  { value: 5, label: 'Thứ Năm' },
  { value: 6, label: 'Thứ Sáu' },
  { value: 7, label: 'Thứ Bảy' },
  { value: 1, label: 'Chủ Nhật' },
];

const TITLES = {
  staff: 'Quản lý nhân sự',
  patients: 'Quản lý người bệnh',
  departments: 'Chuyên khoa',
  schedules: 'Lịch làm việc tuần',
  slots: 'Khung giờ khám',
  appointments: 'Lịch đặt khám',
  auditLogs: 'Nhật ký hoạt động',
};

const EMPTY_FORMS = {
  staff: { username: '', password: '', roleCode: 'BS', name: '', email: '', phone: '', departmentId: '', specialty: '', degree: '', license: '', photo: '', active: true },
  patients: { name: '', dob: '', gender: 0, cccd: '', phone: '', email: '', address: '' },
  departments: { name: '', description: '', servicePrice: 150000, active: true },
  schedules: { doctorId: '', weekday: 2, startTime: '08:00', endTime: '12:00', note: '', active: true },
};

const ID_FIELDS = {
  staff: 'accountId',
  patients: 'patientId',
  departments: 'departmentId',
  schedules: 'scheduleId',
  slots: 'slotId',
  appointments: 'appointmentId',
};

function displayDate(value) {
  if (!value) return '—';
  const parsed = new Date(`${value}T00:00:00`);
  return Number.isNaN(parsed.getTime()) ? value : parsed.toLocaleDateString('vi-VN');
}

function displayDateTime(value) {
  if (!value) return '—';
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? value : parsed.toLocaleString('vi-VN', { dateStyle: 'short', timeStyle: 'short' });
}

function formatCurrency(value) {
  return `${Number(value || 0).toLocaleString('vi-VN')} đ`;
}

function accountStatus(value) {
  if (value === null || value === undefined) return 'Chưa có tài khoản';
  return value ? 'Đang hoạt động' : 'Đã tạm khóa';
}

function getFields(resource, form, row, departments, doctors) {
  if (resource === 'staff') {
    const fields = [
      { key: 'username', label: 'Tên đăng nhập', required: true },
      ...(!row ? [{ key: 'password', label: 'Mật khẩu khởi tạo', type: 'password', required: true, minLength: 8, maxLength: 20 }] : []),
      { key: 'roleCode', label: 'Vai trò', type: 'select', required: true, options: [{ value: 'BS', label: 'Bác sĩ' }, { value: 'DD', label: 'Điều dưỡng' }, { value: 'TT', label: 'Tiếp tân' }] },
      { key: 'name', label: 'Họ và tên', required: true },
      { key: 'email', label: 'Email', type: 'email', required: true },
      { key: 'phone', label: 'Số điện thoại', maxLength: 10 },
    ];
    if (row) fields.push({ key: 'hireDate', label: 'Ngày vào làm', type: 'date', required: true });
    if (form.roleCode === 'BS' || form.roleCode === 'DD') {
      fields.push({ key: 'departmentId', label: 'Chuyên khoa', type: 'select', required: form.roleCode === 'BS', options: departments.map((item) => ({ value: item.departmentId, label: item.name })) });
    }
    if (form.roleCode === 'BS') {
      fields.push(
        { key: 'specialty', label: 'Chuyên môn' },
        { key: 'degree', label: 'Học vị' },
        { key: 'license', label: 'Số chứng chỉ', maxLength: 20 },
        { key: 'photo', label: 'Đường dẫn hình ảnh', wide: true },
      );
    }
    if (row) fields.push({ key: 'active', label: 'Tài khoản đang hoạt động', type: 'checkbox', wide: true });
    return fields;
  }
  if (resource === 'patients') return [];
  if (resource === 'departments') return [
    { key: 'name', label: 'Tên chuyên khoa', required: true },
    { key: 'servicePrice', label: 'Giá dịch vụ (VNĐ)', type: 'number', min: 0, required: true },
    { key: 'description', label: 'Mô tả', wide: true },
    ...(row ? [{ key: 'active', label: 'Chuyên khoa đang hoạt động', type: 'checkbox', wide: true }] : []),
  ];
  if (resource === 'schedules') return [
    { key: 'doctorId', label: 'Bác sĩ', type: 'select', required: true, options: doctors.filter((item) => item.active).map((item) => ({ value: item.profileId, label: item.name })) },
    { key: 'weekday', label: 'Thứ làm việc', type: 'select', required: true, options: WEEKDAYS },
    { key: 'startTime', label: 'Giờ bắt đầu', type: 'time', required: true },
    { key: 'endTime', label: 'Giờ kết thúc', type: 'time', required: true },
    { key: 'note', label: 'Ghi chú ca', wide: true },
    ...(row ? [{ key: 'active', label: 'Lịch làm việc đang hoạt động', type: 'checkbox', wide: true }] : []),
  ];
  return [];
}

function defaultForm(resource, row) {
  if (!row) return { ...EMPTY_FORMS[resource] };
  return { ...EMPTY_FORMS[resource], ...row, password: '' };
}

function getColumns(resource) {
  const commonStatus = (row) => <span className={`admin-status ${row.active ? 'on' : 'off'}`}>{row.active ? 'Đang hoạt động' : 'Đã tạm khóa'}</span>;
  if (resource === 'staff') return [
    ['username', 'Tài khoản'], ['name', 'Họ và tên'], ['roleName', 'Vai trò'], ['departmentName', 'Chuyên khoa'], ['active', 'Trạng thái', commonStatus],
  ];
  if (resource === 'patients') return [
    ['name', 'Họ và tên'], ['dob', 'Ngày sinh', (row) => displayDate(row.dob)], ['cccd', 'CCCD'], ['phone', 'Số điện thoại'], ['email', 'Email'], ['accountActive', 'Tài khoản', (row) => <span className={`admin-status ${row.accountActive ? 'on' : 'off'}`}>{accountStatus(row.accountActive)}</span>],
  ];
  if (resource === 'departments') return [
    ['name', 'Chuyên khoa'], ['description', 'Mô tả'], ['servicePrice', 'Giá dịch vụ', (row) => formatCurrency(row.servicePrice)], ['active', 'Trạng thái', commonStatus],
  ];
  if (resource === 'schedules') return [
    ['doctorName', 'Bác sĩ'], ['weekday', 'Thứ', (row) => WEEKDAYS.find((item) => item.value === row.weekday)?.label || row.weekday], ['startTime', 'Bắt đầu'], ['endTime', 'Kết thúc'], ['note', 'Ca làm'], ['active', 'Trạng thái', commonStatus],
  ];
  if (resource === 'slots') return [
    ['date', 'Ngày khám', (row) => displayDate(row.date)], ['doctorName', 'Bác sĩ'], ['time', 'Khung giờ', (row) => `${row.startTime} – ${row.endTime}`], ['bookings', 'Đã đặt / sức chứa', (row) => `${row.booked} / ${row.capacity}`], ['active', 'Trạng thái', commonStatus],
  ];
  if (resource === 'appointments') return [
    ['patientName', 'Người bệnh'], ['patientPhone', 'Số điện thoại'], ['doctorName', 'Bác sĩ'], ['departmentName', 'Chuyên khoa'], ['date', 'Ngày khám', (row) => displayDate(row.date)], ['time', 'Giờ khám', (row) => row.startTime ? `${row.startTime} – ${row.endTime}` : '—'], ['statusLabel', 'Trạng thái'], ['bookedAt', 'Thời gian đặt', (row) => displayDateTime(row.bookedAt)],
  ];
  if (resource === 'auditLogs') return [
    ['actor', 'Người thực hiện'], ['action', 'Thao tác', renderAuditAction], ['time', 'Thời gian', (row) => displayDateTime(row.time)],
  ];
  return [
    ['time', 'Thời gian', (row) => displayDateTime(row.time)], ['action', 'Thao tác'],
  ];
}

const AUDIT_ACTION_LABELS = {
  CREATE_APPOINTMENT: 'Đặt lịch khám',
  CANCEL_APPOINTMENT: 'Hủy lịch khám',
  CHECK_IN_APPOINTMENT: 'Tiếp nhận lịch khám',
  CREATE_WALK_IN_SESSION: 'Tạo phiên khám trực tiếp',
  CREATE_VITALS: 'Tạo sinh hiệu',
  UPDATE_VITALS: 'Cập nhật sinh hiệu',
  CREATE_INTAKE: 'Tạo phiếu tự khai',
  UPDATE_INTAKE: 'Cập nhật phiếu tự khai',
  CREATE_CONCLUSION: 'Lập kết luận khám',
  UPDATE_CONCLUSION: 'Cập nhật kết luận khám',
};

function formatAuditAction(value = '') {
  const parts = String(value).split(':');
  const action = parts.length > 1 ? parts[1] : parts[0];
  return AUDIT_ACTION_LABELS[action] || action.replaceAll('_', ' ').toLocaleLowerCase('vi-VN');
}

function renderAuditAction(row) {
  return <div className="admin-audit-action-details">
    <b>{formatAuditAction(row.action)}</b>
    {row.details?.title && <div><strong>{row.details.title}</strong><p>{row.details.message}</p></div>}
  </div>;
}

function PageHeading({ title, description, children }) {
  return <div className="admin-page-heading"><div><span className="admin-eyebrow">BHS · QUẢN TRỊ</span><h1>{title}</h1><p>{description}</p></div>{children}</div>;
}

function Overview({ query }) {
  const items = [
    ['Người bệnh', query.data?.patients, UserRound, 'Hồ sơ trong hệ thống'],
    ['Nhân sự', query.data?.staff, UsersRound, 'Tài khoản nhân viên'],
    ['Chuyên khoa', query.data?.departments, Hospital, 'Đang được quản lý'],
    ['Lịch đặt khám', query.data?.appointments, CalendarDays, `${query.data?.pendingAppointments || 0} chờ tiếp nhận`],
    ['Đã check-in', query.data?.checkedInAppointments, CalendarCheck, 'Lịch hẹn đã đến'],
    ['Phiên khám', query.data?.visits, Stethoscope, 'Hồ sơ khám đã tạo'],
    ['Khung giờ hoạt động', query.data?.activeSlots, Activity, 'Các ngày nhận đặt khám'],
    ['Nhật ký hoạt động', query.data?.auditEvents, FileClock, 'Lượt thao tác đã ghi nhận'],
  ];
  return <>
    <PageHeading title="Tổng quan hệ thống" description="Theo dõi dữ liệu vận hành và truy cập nhanh các khu vực quản trị." />
    {query.isPending ? <div className="admin-empty">Đang tải số liệu...</div> : query.isError ? <div className="admin-error">{query.error.message}</div> : <div className="admin-stats-grid">
      {items.map(([label, value, Icon, hint]) => <article className="admin-stat-card" key={label}><span className="admin-stat-icon"><Icon size={19}/></span><small>{label}</small><b>{Number(value || 0).toLocaleString('vi-VN')}</b><span>{hint}</span></article>)}
    </div>}
    <section className="admin-note-panel"><ShieldCheck size={19}/><div><b>Quyền quản trị được giới hạn theo nghiệp vụ</b><p>Mật khẩu chỉ được nhập khi tạo tài khoản nhân sự; admin không thể đổi mật khẩu. Hồ sơ người bệnh chỉ xem và đổi trạng thái tài khoản; lịch hẹn đang chờ có thể được hủy kèm lý do gửi cho người bệnh.</p></div></section>
  </>;
}

export default function AdminConsole({ section }) {
  const [setupTab, setSetupTab] = useState('departments');
  const [searchText, setSearchText] = useState('');
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [dateFilter, setDateFilter] = useState('');
  const [shiftFilter, setShiftFilter] = useState('');
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState(null);
  const [formOpen, setFormOpen] = useState(false);
  const [form, setForm] = useState({});
  const [formError, setFormError] = useState('');
  const [disableDayConfirm, setDisableDayConfirm] = useState(false);
  const [cancellingAppointment, setCancellingAppointment] = useState(null);
  const [cancellationReason, setCancellationReason] = useState('');
  const queryClient = useQueryClient();
  const notify = useToast();
  const resource = section === 'hospital' ? setupTab : section;
  const canEdit = ['staff', 'departments', 'schedules'].includes(resource);
  const readOnly = resource === 'auditLogs';
  const title = TITLES[resource] || TITLES[section];
  const statusKey = resource === 'appointments' ? 'status' : resource === 'slots' ? 'active' : '';
  const pageSize = resource === 'slots' ? 30 : 50;
  const filterKey = resource === 'staff' ? 'role' : statusKey;
  const filters = {
    page,
    pageSize,
    q: search,
    ...(filterKey && statusFilter !== '' ? { [filterKey]: statusFilter } : {}),
    ...(resource === 'slots' && dateFilter ? { date: dateFilter } : {}),
    ...(resource === 'slots' && shiftFilter ? { shift: shiftFilter } : {}),
  };

  useEffect(() => {
    setPage(1);
  }, [resource, search, statusFilter, dateFilter, shiftFilter]);

  const overviewQuery = useQuery({
    queryKey: ['admin', 'overview'],
    queryFn: ({ signal }) => hospitalApi.adminOverview({ signal }),
    enabled: section === 'overview',
    refetchInterval: 30000,
  });
  const listQuery = useQuery({
    queryKey: ['admin', resource, filters],
    queryFn: ({ signal }) => hospitalApi.adminCollection(resource, { ...filters, signal }),
    enabled: section !== 'overview',
  });
  const departmentsQuery = useQuery({
    queryKey: ['admin', 'department-options'],
    queryFn: ({ signal }) => hospitalApi.adminCollection('departments', { page: 1, pageSize: 100, signal }),
    enabled: section === 'staff' || (section === 'hospital' && resource === 'schedules'),
  });
  const doctorsQuery = useQuery({
    queryKey: ['admin', 'doctor-options'],
    queryFn: ({ signal }) => hospitalApi.adminCollection('staff', { page: 1, pageSize: 100, role: 'BS', signal }),
    enabled: section === 'hospital' && resource === 'schedules',
  });
  const saveMutation = useMutation({
    mutationFn: ({ row, values }) => row
      ? hospitalApi.adminUpdate(resource, row[ID_FIELDS[resource]], values)
      : hospitalApi.adminCreate(resource, values),
    onSuccess: async () => {
      setFormOpen(false);
      setEditing(null);
      setForm({});
      setFormError('');
      notify(editing ? 'Đã cập nhật dữ liệu.' : 'Đã tạo dữ liệu mới.');
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['admin', resource] }),
        queryClient.invalidateQueries({ queryKey: ['admin', 'overview'] }),
      ]);
    },
    onError: (error) => setFormError(error.message || 'Không thể lưu dữ liệu.'),
  });
  const statusMutation = useMutation({
    mutationFn: ({ row, active }) => hospitalApi.adminUpdate(resource, row[ID_FIELDS[resource]], resource === 'patients' ? { accountActive: active } : { active }),
    onSuccess: async () => {
      notify('Đã cập nhật trạng thái.');
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['admin', resource] }),
        queryClient.invalidateQueries({ queryKey: ['admin', 'overview'] }),
      ]);
    },
    onError: (error) => notify(error.message || 'Không thể cập nhật trạng thái.', 'error'),
  });
  const deactivateDayMutation = useMutation({
    mutationFn: () => hospitalApi.adminDeactivateSlotsForDate(dateFilter),
    onSuccess: async (result) => {
      setDisableDayConfirm(false);
      notify(`Đã tắt ${result.updated} khung giờ trong ngày ${displayDate(result.date)}.`);
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['admin', 'slots'] }),
        queryClient.invalidateQueries({ queryKey: ['admin', 'overview'] }),
      ]);
    },
    onError: (error) => notify(error.message || 'Không thể tắt khung giờ trong ngày.', 'error'),
  });
  const cancelAppointmentMutation = useMutation({
    mutationFn: ({ row, reason }) => hospitalApi.adminCancelAppointment(row.appointmentId, reason),
    onSuccess: async () => {
      setCancellingAppointment(null);
      setCancellationReason('');
      notify('Đã hủy lịch và gửi lý do cho người bệnh.');
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['admin', 'appointments'] }),
        queryClient.invalidateQueries({ queryKey: ['admin', 'overview'] }),
        queryClient.invalidateQueries({ queryKey: ['admin', 'notifications'] }),
      ]);
    },
    onError: (error) => notify(error.message || 'Không thể hủy lịch hẹn.', 'error'),
  });

  const departments = departmentsQuery.data?.items || [];
  const doctors = doctorsQuery.data?.items || [];
  const fields = getFields(resource, form, editing, departments, doctors);
  const rows = listQuery.data?.items || [];
  const maxPages = Math.max(1, Math.ceil((listQuery.data?.count || 0) / pageSize));

  function startCreate() {
    setEditing(null);
    setForm(defaultForm(resource));
    setFormError('');
    setFormOpen(true);
  }

  function startEdit(row) {
    setEditing(row);
    setForm(defaultForm(resource, row));
    setFormError('');
    setFormOpen(true);
  }

  function closeForm() {
    if (saveMutation.isPending) return;
    setFormOpen(false);
    setEditing(null);
    setForm({});
    setFormError('');
  }

  function submitForm(event) {
    event.preventDefault();
    setFormError('');
    const values = { ...form };
    if (!values.password) delete values.password;
    if (resource === 'patients' && values.accountActive === null) delete values.accountActive;
    saveMutation.mutate({ row: editing, values });
  }

  function updateStatus(row) {
    const active = resource === 'patients' ? !row.accountActive : !row.active;
    statusMutation.mutate({ row, active });
  }

  function applySearch(event) {
    event.preventDefault();
    setSearch(searchText.trim());
    setPage(1);
  }

  function resetFilters() {
    setSearchText('');
    setSearch('');
    setStatusFilter('');
    setDateFilter('');
    setShiftFilter('');
    setPage(1);
  }

  if (section === 'overview') return <div className="admin-page"><Overview query={overviewQuery} /></div>;

  const columns = getColumns(resource);
  const canCreate = canEdit;
  const roleFilter = resource === 'staff';
  const dataError = listQuery.isError ? listQuery.error.message : '';

  return <div className="admin-page">
    <PageHeading title={title} description={resource === 'slots'
      ? 'Tra cứu khung giờ đã tạo; chỉ trạng thái được phép thay đổi.'
      : resource === 'patients'
        ? 'Chỉ xem hồ sơ người bệnh; admin chỉ được thay đổi trạng thái tài khoản đã liên kết.'
      : resource === 'appointments'
        ? 'Tra cứu lịch đặt khám; admin có thể hủy lịch đang chờ khi bác sĩ nghỉ đột xuất.'
        : resource === 'auditLogs'
          ? 'Theo dõi thao tác quản trị và hoạt động được ghi nhận trong hệ thống.'
          : `Tra cứu, thêm và cập nhật ${title.toLowerCase()} theo quyền quản trị.`}>
      {canCreate && <button className="admin-primary-button" onClick={startCreate}><Plus size={17}/> Thêm mới</button>}
    </PageHeading>

    {section === 'hospital' && <div className="admin-tabs" role="tablist" aria-label="Cấu hình bệnh viện">
      {[['departments', 'Chuyên khoa'], ['schedules', 'Lịch tuần'], ['slots', 'Khung giờ']].map(([key, label]) => <button key={key} type="button" className={resource === key ? 'active' : ''} onClick={() => { setSetupTab(key); setPage(1); setStatusFilter(''); }} role="tab" aria-selected={resource === key}>{label}</button>)}
    </div>}
    {resource === 'schedules' && <div className="admin-info-banner"><CalendarDays size={17}/><span>Thay đổi lịch tuần không tự sửa các KhungGio đã tạo. Các khung giờ có sẵn giữ nguyên; đợt tạo tháng mới sẽ dùng lịch hiện hành.</span></div>}

    <section className="admin-table-panel">
      <div className="admin-table-toolbar">
        <form className="admin-search" onSubmit={applySearch}><Search size={16}/><input value={searchText} onChange={(event) => setSearchText(event.target.value)} placeholder="Tìm theo tên hoặc thông tin..."/><button type="submit">Tìm</button></form>
        {roleFilter && <select aria-label="Lọc vai trò" value={statusFilter} onChange={(event) => { setStatusFilter(event.target.value); setPage(1); }}><option value="">Tất cả vai trò</option><option value="BS">Bác sĩ</option><option value="DD">Điều dưỡng</option><option value="TT">Tiếp tân</option></select>}
        {resource === 'slots' && <>
          <label className="admin-filter-field"><span>Ngày khám</span><input aria-label="Lọc theo ngày khám" type="date" value={dateFilter} onChange={(event) => { setDateFilter(event.target.value); setPage(1); }}/></label>
          <select aria-label="Lọc theo ca" value={shiftFilter} onChange={(event) => { setShiftFilter(event.target.value); setPage(1); }}><option value="">Tất cả các ca</option><option value="morning">Ca sáng</option><option value="afternoon">Ca chiều</option></select>
        </>}
        {statusKey && !roleFilter && <select aria-label="Lọc trạng thái" value={statusFilter} onChange={(event) => { setStatusFilter(event.target.value); setPage(1); }}>
          <option value="">Tất cả trạng thái</option>
          {resource === 'appointments' ? <><option value="0">Chờ tiếp nhận</option><option value="1">Đã check-in</option><option value="2">Đã hủy</option></> : <><option value="1">Đang hoạt động</option><option value="0">Đã tạm khóa</option></>}
        </select>}
        <button type="button" className="admin-secondary-button" onClick={resetFilters}><RotateCcw size={15}/> Đặt lại</button>
        {resource === 'slots' && dateFilter && <button type="button" className="admin-secondary-button" onClick={() => setDisableDayConfirm(true)} disabled={deactivateDayMutation.isPending}>Tắt toàn bộ khung giờ ngày này</button>}
        <span className="admin-result-count">{listQuery.data?.count ?? 0} kết quả</span>
      </div>
      {resource === 'slots' && <p className="admin-subtle-note">Sức chứa và số lượt đã đặt được khóa theo dữ liệu slot, không thể chỉnh sửa từ trang này.</p>}
      {dataError && <div className="admin-error">{dataError}</div>}
      <div className="admin-table-scroll"><table className="admin-table"><thead><tr>{columns.map(([, label]) => <th key={label}>{label}</th>)}{!readOnly && <th>Thao tác</th>}</tr></thead><tbody>
        {rows.map((row, index) => <tr key={row[ID_FIELDS[resource]] || `${resource}-${index}`}>
          {columns.map(([key, label, render]) => <td key={label}>{render ? render(row) : (row[key] || '—')}</td>)}
          {!readOnly && <td><div className="admin-row-actions">
            {canEdit && <button type="button" onClick={() => startEdit(row)}>Chỉnh sửa</button>}
            {resource === 'appointments' && row.canAdminCancel && <button type="button" className="danger" onClick={() => { setCancellationReason(''); setCancellingAppointment(row); }} aria-label={`Hủy lịch của ${row.patientName}`}>Hủy lịch</button>}
            {((resource === 'patients' && row.accountActive !== null) || (resource !== 'patients' && 'active' in row)) && <button type="button" className={resource === 'patients' ? (row.accountActive ? 'danger' : 'positive') : (row.active ? 'danger' : 'positive')} disabled={statusMutation.isPending} onClick={() => updateStatus(row)}>{(resource === 'patients' ? row.accountActive : row.active) ? 'Tạm khóa' : 'Kích hoạt'}</button>}
          </div></td>}
        </tr>)}
        {!rows.length && <tr><td colSpan={columns.length + (readOnly ? 0 : 1)}><div className="admin-empty">{listQuery.isPending ? 'Đang tải dữ liệu...' : 'Không có dữ liệu phù hợp.'}</div></td></tr>}
      </tbody></table></div>
      <div className="admin-pagination"><span>Trang {listQuery.data?.page || page} / {maxPages}</span><div><button type="button" disabled={page <= 1} onClick={() => setPage((value) => Math.max(1, value - 1))}>Trước</button><button type="button" disabled={page >= maxPages} onClick={() => setPage((value) => Math.min(maxPages, value + 1))}>Tiếp</button></div></div>
    </section>

    {canEdit && formOpen && <div className="admin-modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) closeForm(); }}>
      <section className="admin-modal" role="dialog" aria-modal="true" aria-labelledby="admin-form-title">
        <header><div><span className="admin-eyebrow">QUẢN LÝ DỮ LIỆU</span><h2 id="admin-form-title">{editing ? 'Cập nhật' : 'Thêm mới'} · {title}</h2></div><button type="button" onClick={closeForm} aria-label="Đóng"><X size={19}/></button></header>
        <form onSubmit={submitForm}>
          <div className="admin-form-grid">{fields.map((field) => <label key={field.key} className={`${field.wide ? 'wide' : ''}${field.type === 'checkbox' ? ' checkbox-field' : ''}`}>
            {field.type === 'checkbox' ? <><input type="checkbox" checked={Boolean(form[field.key])} onChange={(event) => setForm((value) => ({ ...value, [field.key]: event.target.checked }))}/><span>{field.label}</span></> : <><span>{field.label}{field.required && <b className="required-mark"> *</b>}</span>
              {field.type === 'select' ? <select required={field.required} disabled={field.disabled} value={form[field.key] ?? ''} onChange={(event) => setForm((value) => {
                const nextValue = field.key === 'weekday' || field.key === 'gender' ? Number(event.target.value) : event.target.value;
                if (field.key === 'roleCode' && nextValue !== value.roleCode) {
                  return { ...value, roleCode: nextValue, departmentId: '', specialty: '', degree: '', license: '', photo: '' };
                }
                return { ...value, [field.key]: nextValue };
              })}><option value="">Chọn...</option>{(field.options || []).map((option) => <option value={option.value} key={option.value}>{option.label}</option>)}</select>
                : <input type={field.type || 'text'} required={field.required} min={field.min} minLength={field.minLength} maxLength={field.maxLength} value={form[field.key] ?? ''} onChange={(event) => setForm((value) => ({ ...value, [field.key]: field.type === 'number' ? event.target.value : event.target.value }))}/>}</>}
          </label>)}</div>
          {resource === 'staff' && !editing && <p className="admin-subtle-note">Mật khẩu khởi tạo gồm 8–20 ký tự và được lưu bằng Django hash; admin không thể đổi mật khẩu sau khi tạo.</p>}
          {resource === 'staff' && editing && <p className="admin-subtle-note">Không thể đổi vai trò nếu hồ sơ đã có lịch làm việc hoặc dữ liệu nghiệp vụ liên kết.</p>}
          {formError && <div className="admin-error">{formError}</div>}
          <footer><button type="button" className="admin-secondary-button" onClick={closeForm} disabled={saveMutation.isPending}>Hủy</button><button type="submit" className="admin-primary-button" disabled={saveMutation.isPending}>{saveMutation.isPending ? 'Đang lưu...' : 'Lưu thay đổi'}</button></footer>
        </form>
      </section>
    </div>}
    {disableDayConfirm && <div className="admin-modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget && !deactivateDayMutation.isPending) setDisableDayConfirm(false); }}>
      <section className="admin-modal admin-confirm-modal" role="dialog" aria-modal="true" aria-labelledby="admin-disable-day-title">
        <header><div><span className="admin-eyebrow">XÁC NHẬN THAO TÁC</span><h2 id="admin-disable-day-title">Tắt khung giờ trong ngày?</h2></div><button type="button" onClick={() => setDisableDayConfirm(false)} aria-label="Đóng" disabled={deactivateDayMutation.isPending}><X size={19}/></button></header>
        <p>Toàn bộ khung giờ đang hoạt động ngày {displayDate(dateFilter)} sẽ được ẩn khỏi đặt lịch mới. Lịch hẹn đã đặt vẫn được giữ nguyên.</p>
        <footer><button type="button" className="admin-secondary-button" onClick={() => setDisableDayConfirm(false)} disabled={deactivateDayMutation.isPending}>Hủy</button><button type="button" className="admin-primary-button" onClick={() => deactivateDayMutation.mutate()} disabled={deactivateDayMutation.isPending}>{deactivateDayMutation.isPending ? 'Đang cập nhật...' : 'Xác nhận tắt'}</button></footer>
      </section>
    </div>}
    {cancellingAppointment && <div className="admin-modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget && !cancelAppointmentMutation.isPending) { setCancellingAppointment(null); setCancellationReason(''); } }}>
      <section className="admin-modal admin-confirm-modal" role="dialog" aria-modal="true" aria-labelledby="admin-cancel-appointment-title">
        <header><div><span className="admin-eyebrow">XÁC NHẬN THAO TÁC</span><h2 id="admin-cancel-appointment-title">Hủy lịch hẹn này?</h2></div><button type="button" onClick={() => { setCancellingAppointment(null); setCancellationReason(''); }} aria-label="Đóng" disabled={cancelAppointmentMutation.isPending}><X size={19}/></button></header>
        <p>Lịch của {cancellingAppointment.patientName} ngày {displayDate(cancellingAppointment.date)} lúc {cancellingAppointment.startTime} sẽ bị hủy và trả chỗ. Lý do bên dưới sẽ được gửi ngay cho người bệnh.</p>
        <form className="admin-cancel-form" onSubmit={(event) => { event.preventDefault(); const reason = cancellationReason.trim(); if (reason) cancelAppointmentMutation.mutate({ row: cancellingAppointment, reason }); }}>
          <label htmlFor="admin-cancel-reason">Lý do hủy lịch <b className="required-mark">*</b></label>
          <textarea id="admin-cancel-reason" className="admin-cancel-reason" required maxLength={1000} value={cancellationReason} onChange={(event) => setCancellationReason(event.target.value)} placeholder="Ví dụ: Bác sĩ nghỉ đột xuất, vui lòng đặt một ngày khám khác." />
          <footer><button type="button" className="admin-secondary-button" onClick={() => { setCancellingAppointment(null); setCancellationReason(''); }} disabled={cancelAppointmentMutation.isPending}>Giữ lịch</button><button type="submit" className="admin-primary-button" disabled={cancelAppointmentMutation.isPending || !cancellationReason.trim()}>{cancelAppointmentMutation.isPending ? 'Đang hủy...' : 'Hủy lịch và gửi thông báo'}</button></footer>
        </form>
      </section>
    </div>}
  </div>;
}