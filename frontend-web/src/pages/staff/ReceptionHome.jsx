import { useMemo, useState } from 'react';
import { useNavigate, useOutletContext } from 'react-router-dom';
import { Activity, ArrowRight, CalendarCheck, CheckCircle2, ClipboardPlus, Search, UserPlus } from 'lucide-react';
import { hospitalApi } from '../../api/client';
import {
  hospitalQueryKeys,
  useStaffAppointmentsQuery,
  useStaffMutation,
  useStaffReceptionSummaryQuery,
} from '../../api/queries';
import { useToast } from '../../components/ToastProvider';

export default function ReceptionHome() {
  const navigate = useNavigate();
  const { staff } = useOutletContext();
  const notify = useToast();
  const [query, setQuery] = useState('');
  const [visitDate, setVisitDate] = useState(() => {
    const today = new Date();
    return `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`;
  });
  const [checkinSaved, setCheckinSaved] = useState(false);
  const [queueTicket, setQueueTicket] = useState('');
  const [actionError, setActionError] = useState('');
  const { data: appointments = [], isPending, error } = useStaffAppointmentsQuery(visitDate);
  const { data: summary } = useStaffReceptionSummaryQuery();
  const checkInMutation = useStaffMutation(hospitalApi.checkInAppointment, [
    hospitalQueryKeys.staffAppointments,
    hospitalQueryKeys.staffReceptionSummary,
    hospitalQueryKeys.staffSessions,
  ]);
  const rows = useMemo(() => appointments.map(appointment => ({
    ...appointment,
    doctor: { name: appointment.doctor, department: appointment.department },
  })).filter(appointment => `${appointment.patient?.name || ''} ${appointment.patient?.phone || ''} ${appointment.patient?.cccd || ''}`.toLowerCase().includes(query.toLowerCase())), [appointments, query]);
  const visibleRows = rows.slice(0, 20);
  const checked = appointments.filter(appointment => appointment.checkin === 'Đã tiếp nhận').length;
  const walkIns = summary?.walkIns ?? 0;

  async function checkIn(appointmentId) {
    setActionError('');
    setCheckinSaved(false);
    setQueueTicket('');
    try {
      const result = await checkInMutation.mutateAsync(appointmentId);
      setCheckinSaved(true);
      setQueueTicket(result.queueTicket || '');
      notify(`Đã check-in thành công.${result.queueTicket ? ` Số thứ tự: ${result.queueTicket}.` : ''}`);
    } catch (mutationError) {
      setActionError(mutationError.message || 'Không thể check-in lịch hẹn. Vui lòng tải lại danh sách.');
      notify(mutationError.message || 'Không thể check-in lịch hẹn.', 'error');
    }
  }

  return <div className="clinical-page">
    {(error || actionError) && <div className="auth-error">{actionError || `Không tải được lịch hẹn: ${error.message}`}</div>}
    <div className="clinical-role-banner reception-banner">
      <div>
        <span><i /> BÀN LÀM VIỆC TIẾP NHẬN</span>
        <h2>Chào {staff.name}</h2>
        <p>Tiếp nhận người bệnh có lịch hẹn hoặc đến trực tiếp, kiểm tra thông tin và tạo phiên khám phù hợp.</p>
      </div>
      <div className="clinical-banner-art"><Activity size={54} /><span>Front desk</span></div>
    </div>

    <section className="reception-quick-actions">
      <div className="clinical-panel-head"><div><h3>Thao tác nhanh</h3><p>Chọn nghiệp vụ cần thực hiện tại quầy tiếp nhận</p></div></div>
      <div className="reception-action-grid">
        <button className="reception-action-card" onClick={() => navigate('/staff/reception/patient-create')}>
          <span className="reception-action-icon"><UserPlus size={21} /></span>
          <span><b>Tạo hồ sơ bệnh nhân</b><small>Đăng ký thông tin định danh cho người bệnh mới</small><em>Mở chức năng <ArrowRight size={13} /></em></span>
        </button>
        <button className="reception-action-card" onClick={() => navigate('/staff/reception/checkin')}>
          <span className="reception-action-icon"><CalendarCheck size={21} /></span>
          <span><b>Check-in lịch hẹn</b><small>Đối chiếu lịch đã đặt và xác nhận người bệnh đã đến</small><em>{Math.max(appointments.length - checked, 0)} lượt chờ <ArrowRight size={13} /></em></span>
        </button>
        <button className="reception-action-card" onClick={() => navigate('/staff/reception/walk-in')}>
          <span className="reception-action-icon"><ClipboardPlus size={21} /></span>
          <span><b>Tạo phiên khám trực tiếp</b><small>Dành cho người bệnh chưa đăng ký lịch hẹn trước</small><em>{walkIns} lượt tiếp nhận trực tiếp <ArrowRight size={13} /></em></span>
        </button>
      </div>
    </section>

    <section className="clinical-panel reception-queue-panel">
      <div className="clinical-panel-head"><div><h3>Lịch hẹn theo ngày</h3><p>Đối chiếu và xác nhận người bệnh đến khám tại quầy</p></div><span className="clinical-count-pill">{Math.min(rows.length, 20)} / {rows.length} lịch</span></div>
      <label className="clinical-date-filter">Ngày khám<input type="date" value={visitDate} onChange={event => setVisitDate(event.target.value)} /></label>
      <div className="clinical-search-field"><Search size={16} /><input value={query} onChange={event => setQuery(event.target.value)} placeholder="Tìm theo tên, số điện thoại hoặc CCCD..." /></div>
      <div className="clinical-table-wrap clinical-recent-scroll"><table className="clinical-table"><thead><tr><th>Ngày / giờ khám</th><th>Người bệnh</th><th>Bác sĩ / chuyên khoa</th><th>Trạng thái</th><th /></tr></thead><tbody>
        {visibleRows.map(row => <tr key={row.id}>
          <td><b>{row.scheduleTime || row.time}</b><small>{row.date?.split('-').reverse().join('/')}</small></td>
          <td><b>{row.patient?.name || 'Chưa có hồ sơ'}</b>{row.patient?.phone && <small>{row.patient.phone}</small>}</td>
          <td>{row.doctor?.name || 'Chưa phân công'}<small>{row.doctor?.department}</small></td>
          <td><span className={`clinical-status ${row.checkin === 'Đã tiếp nhận' ? 'complete' : 'waiting'}`}>{row.checkin}</span></td>
          <td>{row.checkin === 'Đã tiếp nhận'
            ? <span className="reception-done-label"><CheckCircle2 size={15} /> Đã xong</span>
            : row.canCheckIn
              ? <button className="clinical-primary-btn compact" disabled={checkInMutation.isPending || isPending} onClick={() => checkIn(row.id)}>Check-in</button>
              : <span className="clinical-help-text">Phiên khám đã kết thúc</span>}</td>
        </tr>)}
        {!visibleRows.length && <tr><td colSpan="5"><div className="clinical-empty">{isPending ? 'Đang tải lịch hẹn...' : 'Không tìm thấy lịch hẹn phù hợp.'}</div></td></tr>}
      </tbody></table></div>
      {checkinSaved && <div className="clinical-saved-note"><CheckCircle2 size={16} /> Đã check-in thành công.{queueTicket && <> Số thứ tự: <b>{queueTicket}</b> (không lưu thành dữ liệu bệnh án).</>}</div>}
    </section>
    <div className="clinical-human-note"><Activity size={16} /><span>Tiếp tân xác nhận danh tính và tạo phiên khám; điều dưỡng tiếp tục rà soát phiếu tự khai, đo sinh hiệu trong hồ sơ riêng của người bệnh.</span></div>
  </div>;
}
