import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertCircle, CalendarDays, FileHeart, Plus, Search, HeartPulse, Headset, ReceiptText, X, Bell } from 'lucide-react';
import PageHeader from '../../components/PageHeader';
import StatusBadge from '../../components/StatusBadge';
import { useAccountProfileQuery, useCancelPatientAppointmentMutation, usePatientAppointmentsQuery, usePatientInvoicesQuery, usePatientNotificationsQuery, usePatientOverviewQuery, useUpdatePatientProfileMutation } from '../../api/queries';
import { useAuth } from '../../AuthContext.jsx';
import { useToast } from '../../components/ToastProvider';

function isCancelledNotice(item) {
  const type = String(item.type || '').toUpperCase();
  const content = `${item.title || ''} ${item.message || ''}`
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase();

  return type.startsWith('HUY_LICH') || (content.includes('huy') && (content.includes('lich') || content.includes('hen')));
}

export function PortalAppointments(){
  const { data: items = [] } = usePatientAppointmentsQuery();
  const navigate = useNavigate();
  const cancelAppointment = useCancelPatientAppointmentMutation();
  const notify = useToast();
  const [appointmentToCancel, setAppointmentToCancel] = useState(null);

  useEffect(() => {
    if (!appointmentToCancel || cancelAppointment.isPending) return undefined;
    function handleKeyDown(event) {
      if (event.key === 'Escape') setAppointmentToCancel(null);
    }
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [appointmentToCancel, cancelAppointment.isPending]);

  async function confirmCancel() {
    if (!appointmentToCancel || cancelAppointment.isPending) return;
    try {
      await cancelAppointment.mutateAsync(appointmentToCancel.id);
      setAppointmentToCancel(null);
      notify('Đã hủy lịch. Bạn có thể đặt một lịch khám mới.');
    } catch (error) {
      notify(error.message || 'Không thể hủy lịch. Vui lòng tải lại và thử lại.', 'error');
    }
  }

  return <>
    <PageHeader eyebrow="CỔNG NGƯỜI BỆNH" title="Lịch sử đặt khám" description="Muốn đổi thời gian khám, hãy hủy lịch đủ điều kiện rồi đặt một lịch mới." action={<button className="button button-primary" onClick={() => navigate('/portal/book')}><Plus size={16}/> Đặt khám</button>}/>
    <div className="portal-panel portal-appointments">
      <div className="portal-panel-head"><div><h3>Lịch hẹn của tôi</h3><p>Danh sách lịch khám trong tài khoản người bệnh</p></div><StatusBadge>{items.length} lịch hẹn</StatusBadge></div>
      {items.map((item, index) => <div className={`portal-appt-row${item.status === 'Đã hủy' ? ' cancelled' : ''}`} key={item.id || index}>
        <div className="appt-date-box"><b>{item.date?.slice(0, 2) || '—'}</b><span>{item.date?.slice(3, 5) ? `TH${item.date.slice(3, 5)}` : '—'}</span></div>
        <div className="portal-appt-info">
          <b>{item.department}</b><small>{item.doctor}</small>
          <span><CalendarDays size={13}/> {item.date || '—'} · {item.scheduleTime || item.time || 'Chưa xác định'}</span>
          {item.checkedInAt && <small>Tiếp tân check-in: {item.checkedInAt}</small>}
          {item.servicePrice != null && <small>Phí khám dự kiến: {Number(item.servicePrice).toLocaleString('vi-VN')} ₫</small>}
          {item.canEditIntake && <button className="appointment-action-button intake-action" onClick={() => navigate(`/portal/intake/${encodeURIComponent(item.sessionId)}`)}>Khai phiếu tự khai</button>}
          {item.canCancel && <button className="appointment-action-button cancel-action" onClick={() => setAppointmentToCancel(item)} disabled={cancelAppointment.isPending}><X size={15}/> Hủy lịch để đặt lại</button>}
          {!item.canCancel && item.cancelReason && <small>{item.cancelReason}</small>}
        </div>
        <StatusBadge>{item.status}</StatusBadge>
      </div>)}
    </div>
    {appointmentToCancel && <div className="bhs-confirm-backdrop" onMouseDown={(event) => {
      if (event.target === event.currentTarget && !cancelAppointment.isPending) setAppointmentToCancel(null);
    }}>
      <section className="bhs-confirm-dialog" role="dialog" aria-modal="true" aria-labelledby="cancel-appointment-title" aria-describedby="cancel-appointment-description">
        <span className="bhs-confirm-icon"><AlertCircle size={23} aria-hidden="true" /></span>
        <h2 id="cancel-appointment-title">Hủy lịch khám?</h2>
        <p id="cancel-appointment-description">Bạn có chắc chắn muốn hủy lịch đã chọn? Nếu muốn chọn giờ khác, hãy hủy lịch này rồi đặt lịch mới.</p>
        <div className="bhs-confirm-actions">
          <button type="button" className="bhs-confirm-keep" onClick={() => setAppointmentToCancel(null)} disabled={cancelAppointment.isPending}>Giữ lịch</button>
          <button type="button" className="bhs-confirm-cancel" onClick={confirmCancel} disabled={cancelAppointment.isPending}>
            {cancelAppointment.isPending ? 'Đang hủy...' : 'Xác nhận hủy'}
          </button>
        </div>
      </section>
    </div>}
  </>;
}

export function PortalNotifications(){
  const { data: items = [], isPending, isError, error } = usePatientNotificationsQuery();
  return <>
    <PageHeader eyebrow="CỔNG NGƯỜI BỆNH" title="Thông báo của tôi" description="Nhắc lịch hẹn và thông tin quan trọng dành riêng cho tài khoản của bạn." />
    <div className="portal-panel patient-notifications-panel">
      <div className="portal-panel-head"><div><h3>Thông báo cần lưu ý</h3><p>{items.length} thông báo</p></div><Bell size={20}/></div>
      {isPending ? <div className="clinical-empty">Đang tải thông báo...</div>
        : isError ? <div className="clinical-empty">Không tải được thông báo: {error?.message}</div>
          : items.length ? items.map((item) => {
            const isCancelled = isCancelledNotice(item);
            return <article className={`portal-notice-row${isCancelled ? ' patient-notice-cancelled' : ''}`} key={item.id}>
            <span className="record-icon"><Bell size={18}/></span>
            <div><b className={isCancelled ? 'cancelled-notice-title' : undefined}>{item.title}</b><small>{item.createdAt ? new Date(item.createdAt).toLocaleString('vi-VN') : '—'}</small><p>{item.message}</p></div>
          </article>;
          })
            : <div className="clinical-empty">Hiện chưa có thông báo mới.</div>}
    </div>
  </>;
}

export function PortalRecords(){
  const { data: p } = usePatientOverviewQuery(); const { data: invoices = [] } = usePatientInvoicesQuery(); const [q,setQ]=useState('');
  const records=(p?.records||[]).filter(r=>`${r.department} ${r.exam} ${r.diagnosis}`.toLowerCase().includes(q.toLowerCase()));
  return <><PageHeader eyebrow="HỒ SƠ SỨC KHỎE" title="Lịch sử khám bệnh" description="Tra cứu kết luận, chẩn đoán và hóa đơn của các phiên khám đã hoàn tất."/><div className="privacy-note"><FileHeart size={17}/><span>Thông tin sức khỏe cần được bảo vệ và chỉ hiển thị với người có quyền truy cập.</span></div><div className="portal-panel"><div className="portal-panel-head"><div><h3>Hồ sơ khám bệnh</h3><p>{records.length} hồ sơ được tìm thấy</p></div><label className="search-field"><Search size={17}/><input value={q} onChange={e=>setQ(e.target.value)} placeholder="Tìm chuyên khoa, chẩn đoán..."/></label></div>{records.map(r=>{const invoice=invoices.find(item=>item.sessionId===r.id);return <div className="record-line" key={r.id}><span className="record-icon"><FileHeart size={19}/></span><div><b>{r.department}</b><small>{r.date} · {r.doctor}</small><span className="record-diagnosis"><strong>Kết quả khám:</strong> {r.exam || 'Chưa ghi nhận'}</span><span className="record-diagnosis"><strong>Chẩn đoán:</strong> {r.diagnosis || 'Chưa ghi nhận'}</span>{r.treatment&&<span className="record-diagnosis"><strong>Hướng điều trị:</strong> {r.treatment}</span>}{r.advice&&<span className="record-diagnosis"><strong>Lời dặn:</strong> {r.advice}</span>}{invoice?<span className="record-diagnosis"><strong>Hóa đơn:</strong> {invoice.status==='PAID'?'Đã thanh toán':'Cần thanh toán'} · {invoice.amount==null?'Chưa cập nhật số tiền':`${Number(invoice.amount).toLocaleString('vi-VN')} ₫`}</span>:<span className="record-diagnosis">Hóa đơn chưa được tạo</span>}</div><StatusBadge>{r.status}</StatusBadge></div>})}</div></>;
}

export function PortalProfile(){
  const { user, updateUser } = useAuth();
  const { data: account, isPending, error } = useAccountProfileQuery();
  const updateProfile = useUpdatePatientProfileMutation();
  const notify = useToast();
  const patient = account?.benhnhan || user?.benhnhan || {};
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState({});
  const patientName = patient.HoTen || '';
  const initials = patientName.trim().split(/\s+/).slice(-2).map((part) => part[0]).join('').toUpperCase() || 'BN';

  useEffect(() => {
    setForm({
      HoTen: patient.HoTen || '',
      NgaySinh: patient.NgaySinh || '',
      GioiTinh: String(patient.GioiTinh ?? 0),
      CCCD: patient.CCCD || '',
      SoDienThoai: patient.SoDienThoai || '',
      Email: patient.Email || '',
      DiaChi: patient.DiaChi || '',
    });
  }, [account]);

  function updateField(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  function cancelProfileEdit() {
    setForm({
      HoTen: patient.HoTen || '',
      NgaySinh: patient.NgaySinh || '',
      GioiTinh: String(patient.GioiTinh ?? 0),
      CCCD: patient.CCCD || '',
      SoDienThoai: patient.SoDienThoai || '',
      Email: patient.Email || '',
      DiaChi: patient.DiaChi || '',
    });
    setEditing(false);
  }

  async function saveProfile(event) {
    event.preventDefault();
    try {
      const updatedAccount = await updateProfile.mutateAsync({
        ...form,
        GioiTinh: Number(form.GioiTinh),
      });
      updateUser(updatedAccount);
      setEditing(false);
      notify('Đã cập nhật thông tin cá nhân.');
    } catch (saveError) {
      notify(saveError.message || 'Không thể cập nhật hồ sơ. Vui lòng thử lại.', 'error');
    }
  }

  const profileRows = [
    ['Họ và tên', patient.HoTen],
    ['Ngày sinh', patient.NgaySinh ? new Date(`${patient.NgaySinh}T00:00:00`).toLocaleDateString('vi-VN') : '—'],
    ['Giới tính', patient.GioiTinh === 0 ? 'Nam' : patient.GioiTinh === 1 ? 'Nữ' : 'Khác'],
    ['CCCD', patient.CCCD],
    ['Số điện thoại', patient.SoDienThoai || 'Chưa cập nhật'],
    ['Email', patient.Email],
    ['Địa chỉ', patient.DiaChi],
  ];

  return <>
    <PageHeader
        eyebrow="TÀI KHOẢN NGƯỜI BỆNH"
        title="Thông tin của tôi"
        description="Quản lý thông tin hồ sơ cá nhân của bạn."
        action={!editing && <button className="button button-primary" onClick={() => setEditing(true)}>Chỉnh sửa thông tin</button>}/>
    <div className="portal-panel profile-summary">
      <div className="avatar avatar-blue avatar-xl">{initials}</div>
      <div>
        <h3>{patientName || 'Hồ sơ cá nhân'}</h3>
        <span>Hồ sơ cá nhân</span>
      </div>
    </div>
    {isPending ? <div className="portal-panel clinical-empty">Đang tải hồ sơ...</div>
      : error ? <div className="portal-panel clinical-empty">Không tải được hồ sơ: {error.message}</div>
        : editing ? <form className="portal-panel account-profile-form" onSubmit={saveProfile}>
          <div className="account-settings-heading"><h3>Chỉnh sửa thông tin cá nhân</h3><p>Email và địa chỉ là bắt buộc; số điện thoại có thể để trống.</p></div>
          <div className="account-profile-grid">
            <label>Họ và tên *<input name="HoTen" value={form.HoTen || ''} onChange={updateField} required maxLength={20}/></label>
            <label>Ngày sinh *<input name="NgaySinh" type="date" value={form.NgaySinh || ''} onChange={updateField} required/></label>
            <label>Giới tính *<select name="GioiTinh" value={form.GioiTinh ?? '0'} onChange={updateField} required><option value="0">Nam</option><option value="1">Nữ</option><option value="2">Khác</option></select></label>
            <label>CCCD *<input name="CCCD" inputMode="numeric" value={form.CCCD || ''} onChange={updateField} required minLength={12} maxLength={12}/></label>
            <label>Số điện thoại<input name="SoDienThoai" inputMode="numeric" value={form.SoDienThoai || ''} onChange={updateField} maxLength={10}/></label>
            <label>Email *<input name="Email" type="email" value={form.Email || ''} onChange={updateField} required maxLength={50}/></label>
            <label className="wide">Địa chỉ *<input name="DiaChi" value={form.DiaChi || ''} onChange={updateField} required maxLength={50}/></label>
          </div>
          <div className="account-profile-actions">
            <button type="button" className="button button-secondary" onClick={cancelProfileEdit}>Hủy</button>
            <button type="submit" className="button button-primary" disabled={updateProfile.isPending}>{updateProfile.isPending ? 'Đang lưu...' : 'Lưu thay đổi'}</button>
          </div>
        </form>
        : <div className="portal-panel profile-fields">
          {profileRows.map(([label, value]) => <div key={label}><small>{label}</small><b>{value || 'Chưa cập nhật'}</b></div>)}
        </div>}
  </>
}

export function PortalHealth(){
  const { data: p } = usePatientOverviewQuery();
  const metrics=p?.health||[];
  return <><PageHeader eyebrow="THEO DÕI SỨC KHỎE" title="Chỉ số sức khỏe" description="Các chỉ số được ghi nhận từ những lần khám gần nhất."/><div className="health-grid">{metrics.map((m,i)=><article className="health-card" key={m.label}><span className={`health-icon ${m.tone||'blue'}`}><HeartPulse size={19}/></span><span>{m.label}</span><div className="health-reading"><b>{m.value}</b><small>{m.unit}</small></div><p>{m.note}</p></article>)}</div><div className="umc-inline-note">Chỉ số minh họa. Không sử dụng dữ liệu này để tự chẩn đoán hoặc thay thế tư vấn của bác sĩ.</div></>;
}

export function PortalInvoices(){
  const { data: invoices = [], isPending, isError, error } = usePatientInvoicesQuery();
  return <><PageHeader eyebrow="DỊCH VỤ NGƯỜI BỆNH" title="Hóa đơn điện tử" description="Hóa đơn được tạo sau khi phiên khám được bệnh viện hoàn tất; chưa hỗ trợ thanh toán trực tuyến."/><div className="portal-panel"><div className="portal-panel-head"><div><h3>Hóa đơn của tôi</h3><p>{invoices.length} hóa đơn</p></div><ReceiptText size={20}/></div>{isPending ? <div className="clinical-empty">Đang tải hóa đơn...</div> : isError ? <div className="clinical-empty">Không tải được hóa đơn: {error?.message}</div> : invoices.length ? invoices.map((invoice)=><div className="record-line" key={invoice.id}><span className="record-icon"><ReceiptText size={19}/></span><div><b>Hóa đơn khám</b><span className="record-diagnosis">{invoice.amount == null ? 'Chưa cập nhật số tiền' : `${Number(invoice.amount).toLocaleString('vi-VN')} ₫`}</span></div><StatusBadge>{invoice.status === 'PAID' ? 'Đã thanh toán' : 'Cần thanh toán'}</StatusBadge></div>) : <div className="clinical-empty">Hóa đơn sẽ xuất hiện sau khi phiên khám được xác nhận hoàn tất.</div>}</div><div className="umc-inline-note">Đây là thông tin tham khảo từ hồ sơ bệnh viện, chưa tích hợp thanh toán trực tuyến.</div></>;
}

export function PortalInfo({kind='support'}){
  const navigate=useNavigate();
  const config={
    support:{icon:Headset,title:'Hỗ trợ người bệnh',desc:'Một số lưu ý trước khi đến khám và cách nhận hỗ trợ tại bệnh viện.',items:['Kiểm tra ngày, giờ và chuyên khoa trên lịch hẹn.','Chuẩn bị giấy tờ tùy thân và thẻ bảo hiểm y tế nếu có.','Mang theo đơn thuốc, kết quả xét nghiệm hoặc hồ sơ khám có liên quan.','Khi cần hỗ trợ, vui lòng liên hệ quầy tiếp đón hoặc bộ phận chăm sóc người bệnh.']},
  };
  const c=config[kind]||config.support; const Icon=c.icon;
  return <div className="umc-info-page"><div className="umc-info-hero"><span className="umc-shortcut-icon blue"><Icon size={25}/></span><div><span className="umc-eyebrow">CỔNG NGƯỜI BỆNH</span><h1>{c.title}</h1><p>{c.desc}</p></div></div><div className="umc-info-list">{c.items.map((item,i)=><div key={item}><b>{String(i+1).padStart(2,'0')}</b><span>{item}</span></div>)}</div><button className="button button-primary" onClick={()=>navigate('/portal')}>Về trang chủ</button></div>;
}
