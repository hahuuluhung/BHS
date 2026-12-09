import { useMemo, useState } from 'react';
import { Check, Clock3, Search, CheckCircle2 } from 'lucide-react';
import { hospitalApi } from '../../api/client';
import { hospitalQueryKeys, useStaffAppointmentsQuery, useStaffMutation } from '../../api/queries';
import { useToast } from '../../components/ToastProvider';

export default function ClinicalCheckin() {
  const notify = useToast();
  const [visitDate, setVisitDate] = useState(() => {
    const today = new Date();
    return `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`;
  });
  const { data: items = [], isPending, error } = useStaffAppointmentsQuery(visitDate);
  const [query, setQuery] = useState('');
  const [selected, setSelected] = useState('');
  const [actionError, setActionError] = useState('');
  const [queueTicket, setQueueTicket] = useState('');
  const checkInMutation = useStaffMutation(hospitalApi.checkInAppointment, [
    hospitalQueryKeys.staffAppointments,
    hospitalQueryKeys.staffReceptionSummary,
    hospitalQueryKeys.staffSessions,
  ]);
  const rows = useMemo(() => items
    .map((appointment) => ({
      ...appointment,
      doctorProfile: { name: appointment.doctor, department: appointment.department },
    }))
    .filter((appointment) => `${appointment.patient?.name || ''} ${appointment.patient?.phone || ''} ${appointment.patient?.cccd || ''}`.toLowerCase().includes(query.toLowerCase())), [items, query]);
  const current = rows.find((row) => row.id === selected) || rows[0];
  const checked = items.filter((appointment) => appointment.checkin === 'Đã tiếp nhận').length;

  async function checkin(id) {
    setActionError('');
    try {
      const result = await checkInMutation.mutateAsync(id);
      setSelected(id);
      setQueueTicket(result.queueTicket || '');
      notify(`Đã check-in thành công.${result.queueTicket ? ` Số thứ tự: ${result.queueTicket}.` : ''}`);
    } catch (mutationError) {
      setActionError(mutationError.message || 'Không thể xác nhận check-in. Vui lòng tải lại danh sách.');
      notify(mutationError.message || 'Không thể xác nhận check-in.', 'error');
    }
  }

  return <div className="clinical-page">
    {(error || actionError) && <div className="auth-error">{actionError || `Không tải được lịch hẹn: ${error.message}`}</div>}
    <div className="clinical-page-heading"><div><span className="clinical-eyebrow">TIẾP ĐÓN NGƯỜI BỆNH</span><h1>Check-in lịch hẹn</h1><p>Xác nhận người bệnh đã đến và chuyển thông tin cho bộ phận chăm sóc.</p></div><span className="clinical-count-pill">{checked}/{items.length} đã tiếp nhận</span></div>
    <div className="clinical-process-strip reception-checkin-process"><div className="done"><span>1</span><b>Đặt lịch</b></div><i/><div className="current"><span>2</span><b>Check-in tại quầy</b></div></div>
    <div className="clinical-checkin-layout"><section className="clinical-panel"><div className="clinical-panel-head"><div><h3>Danh sách lịch hẹn</h3><p>Đối chiếu thông tin người bệnh và thời gian khám</p></div><span className="clinical-status info">{rows.length} lượt</span></div><label className="clinical-date-filter">Ngày khám<input type="date" value={visitDate} onChange={(event) => setVisitDate(event.target.value)} /></label><div className="clinical-search-field"><Search size={16}/><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Tìm tên, số điện thoại hoặc CCCD..."/></div><div className="clinical-checkin-list">{rows.map((appointment) => <button key={appointment.id} onClick={() => setSelected(appointment.id)} className={`clinical-checkin-row ${current?.id === appointment.id ? 'selected' : ''}`}><div className="clinical-checkin-time">{appointment.scheduleTime || appointment.time}<small>{appointment.date?.split('-').reverse().join('/')}</small></div><span className="clinical-patient-avatar">{appointment.patient?.name?.split(' ').slice(-2).map((part) => part[0]).join('')}</span><span className="clinical-checkin-person"><b>{appointment.patient?.name || 'Chưa cập nhật tên'}</b>{appointment.patient?.phone && <small>{appointment.patient.phone}</small>}</span><span className={`clinical-status ${appointment.checkin === 'Đã tiếp nhận' ? 'complete' : 'waiting'}`}>{appointment.checkin}</span></button>)}{!rows.length && <div className="clinical-empty">{isPending ? 'Đang tải lịch hẹn...' : 'Không có lịch hẹn khớp.'}</div>}</div></section>
      <aside className="clinical-panel clinical-checkin-detail">{current ? <><div className="clinical-panel-head"><div><h3>Thông tin tiếp nhận</h3><p>{current.patient?.phone || 'Thông tin lịch hẹn'}</p></div><span className="clinical-status info">{current.checkin}</span></div><div className="clinical-checkin-person-card"><span className="clinical-large-avatar">{current.patient?.name?.split(' ').slice(-2).map((part) => part[0]).join('')}</span><h2>{current.patient?.name}</h2><p>{current.patient?.gender} · {current.patient?.dob?.split('-').reverse().join('/')}</p></div><div className="clinical-detail-pairs"><div><small>Bác sĩ phụ trách</small><b>{current.doctorProfile.name}</b></div><div><small>Chuyên khoa</small><b>{current.doctorProfile.department}</b></div><div><small>Ngày, giờ khám</small><b>{current.date?.split('-').reverse().join('/')} · {current.scheduleTime || current.time || '—'}</b></div><div><small>Phiên khám</small><b>{current.sessionId ? 'Đã tạo' : 'Sẽ được tạo khi check-in'}</b></div></div>{current.checkin === 'Đã tiếp nhận' ? <div className="clinical-success-state"><Check size={17}/> Người bệnh đã được tiếp nhận{queueTicket && <> · Số thứ tự <b>{queueTicket}</b></>}</div> : current.canCheckIn ? <button className="clinical-primary-btn full" disabled={checkInMutation.isPending} onClick={() => checkin(current.id)}><CheckCircle2 size={17}/> {checkInMutation.isPending ? 'Đang xác nhận...' : 'Xác nhận bệnh nhân đã đến'}</button> : <div className="clinical-help-text">Phiên khám đã kết thúc.</div>}<p className="clinical-help-text"><Clock3 size={14}/> Sau khi check-in, tiếp tục rà soát phiếu tự khai và đo sinh hiệu trước khi chuyển người bệnh vào khám.</p></> : <div className="clinical-empty">{isPending ? 'Đang tải lịch hẹn...' : 'Chọn một lịch hẹn để tiếp nhận.'}</div>}</aside></div>
  </div>;
}
