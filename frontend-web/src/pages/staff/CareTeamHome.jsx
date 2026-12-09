import { useMemo } from 'react';
import { useLocation, useNavigate, useOutletContext } from 'react-router-dom';
import { ArrowRight, CheckCircle2, Clock3, HeartPulse, ClipboardCheck, UsersRound } from 'lucide-react';
import { getSessionStatus } from '../../data/clinicalSession';
import { useStaffSessionsQuery } from '../../api/queries';

function sortTime(row) {
  const values = [row.vital?.updatedAt, row.vital?.measuredAt, row.form?.updatedAt, row.form?.confirmedAt, row.form?.declaredAt, row.session.updatedAt, row.session.startAt];
  const timestamps = values.map((value) => Date.parse(value || '')).filter(Number.isFinite);
  if (timestamps.length) return Math.max(...timestamps);
  const time = row.appointment?.time || row.session.start || '00:00';
  const [hours, minutes] = time.split(':').map(Number);
  return (Number(hours) || 0) * 60 + (Number(minutes) || 0);
}

function latestLabel(row) {
  const values = [row.vital?.updatedAt, row.vital?.measuredAt, row.form?.updatedAt, row.form?.confirmedAt, row.form?.declaredAt, row.session.updatedAt, row.session.startAt];
  const timestamps = values.map((value) => Date.parse(value || '')).filter(Number.isFinite);
  const parsed = timestamps.length ? new Date(Math.max(...timestamps)) : null;
  if (parsed && !Number.isNaN(parsed.getTime())) {
    return parsed.toLocaleString('vi-VN', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
  }
  return row.appointment?.scheduleTime || row.appointment?.time || row.session.start || '—';
}

function SessionTable({ rows, onOpen, reviewed = false }) {
  return <div className={`clinical-table-wrap${reviewed ? ' clinical-recent-scroll' : ''}`}><table className="clinical-table"><thead><tr>
    <th>{reviewed ? 'Cập nhật gần nhất' : 'Giờ tiếp nhận'}</th><th>Người bệnh</th>
    {reviewed ? <><th>Phiếu tự khai</th><th>Sinh hiệu</th></> : <><th>Phiếu tự khai</th><th>Sinh hiệu</th><th>Trạng thái</th></>}
    <th />
  </tr></thead><tbody>
    {rows.map((row) => <tr key={row.id}>
      <td><b>{reviewed ? latestLabel(row) : (row.appointment?.scheduleTime || row.appointment?.time || row.session.start || '—')}</b></td>
      <td><b>{row.patient?.name || 'Chưa cập nhật tên'}</b></td>
      <td><span className={`clinical-status ${row.form?.confirmed ? 'complete' : 'waiting'}`}>{row.form ? (row.form.confirmed ? 'Đã xác nhận' : 'Chờ xác nhận') : 'Chưa có phiếu'}</span></td>
      <td><span className={`clinical-status ${row.vital ? 'complete' : 'waiting'}`}>{row.vital ? 'Đã đo' : 'Chưa đo'}</span></td>
      {!reviewed && <td><span className={`clinical-status ${row.session.status === 2 ? 'complete' : row.session.status === 1 ? 'progress' : 'waiting'}`}>{getSessionStatus(row.session.status)}</span></td>}
      <td><button className="clinical-text-button" onClick={() => onOpen(row.id)}>Mở hồ sơ <ArrowRight size={14} /></button></td>
    </tr>)}
    {!rows.length && <tr><td colSpan={reviewed ? 5 : 6}><div className="clinical-empty">{reviewed ? 'Chưa có hồ sơ nào xác nhận đủ phiếu tự khai và sinh hiệu.' : 'Hiện không có bệnh nhân cần tiếp nhận.'}</div></td></tr>}
  </tbody></table></div>;
}

export default function CareTeamHome() {
  const { staff } = useOutletContext();
  const navigate = useNavigate();
  const location = useLocation();
  const query = new URLSearchParams(location.search).get('q') || '';
  const { data: sessionDetails = [], isPending, error } = useStaffSessionsQuery();

  const rows = useMemo(() => sessionDetails.map((detail) => ({
    id: detail.session.id,
    session: detail.session,
    patientId: detail.session.patientId,
    patient: detail.patient,
    doctor: { id: detail.session.doctorId, name: detail.session.doctor, department: detail.session.department },
    appointment: { id: detail.session.appointmentId, time: detail.session.time, scheduleTime: detail.session.scheduleTime },
    form: detail.intake,
    vital: detail.vitals,
  })).filter((row) => `${row.patient?.name || ''} ${row.patient?.phone || ''}`.toLowerCase().includes(query.toLowerCase())), [sessionDetails, query]);

  const waitingRows = rows.filter((row) => row.session.status !== 2 && !(row.form?.confirmed && row.vital))
    .sort((a, b) => sortTime(a) - sortTime(b));
  const reviewedRows = rows.filter((row) => row.form?.confirmed && row.vital)
    .sort((a, b) => sortTime(b) - sortTime(a));
  const recentReviewedRows = reviewedRows.slice(0, 20);

  function openSession(id) { navigate(`/staff/care/session/${id}`); }

  return <div className="clinical-page">
    {error && <div className="clinical-intake-warning">Không tải được dữ liệu phiên khám: {error.message}</div>}
    <div className="clinical-role-banner medical-banner">
      <div>
        <span><i /> BÀN LÀM VIỆC ĐIỀU DƯỠNG</span>
        <h2>Chào {staff.name}</h2>
        <p>Tiếp nhận và hoàn thiện thông tin chăm sóc cho từng phiên khám. Mỗi lần mở hồ sơ chỉ làm việc với một người bệnh.</p>
      </div>
      <div className="clinical-banner-art"><HeartPulse size={54} /><span>Care workflow</span></div>
    </div>

    <div className="session-queue-stats">
      <div><span><UsersRound size={18} /></span><small>Chờ điều dưỡng xử lý</small><b>{waitingRows.length}</b></div>
      <div><span><ClipboardCheck size={18} /></span><small>Đã xác nhận phiếu tự khai</small><b>{reviewedRows.length}</b></div>
      <div><span><CheckCircle2 size={18} /></span><small>Đã có sinh hiệu</small><b>{rows.filter((row) => Boolean(row.vital)).length}</b></div>
    </div>

    <section className="clinical-panel clinical-dashboard-list">
      <div className="clinical-panel-head"><div><h3>Danh sách bệnh nhân chuẩn bị tiếp đón</h3><p>Các phiên khám đang chờ rà soát phiếu tự khai hoặc đo sinh hiệu.</p></div><span className="clinical-count-pill">{waitingRows.length} bệnh nhân</span></div>
      {isPending ? <div className="clinical-empty">Đang tải danh sách phiên khám...</div> : <SessionTable rows={waitingRows} onOpen={openSession} />}
    </section>

    <section className="clinical-panel clinical-dashboard-list">
      <div className="clinical-panel-head"><div><h3>Hồ sơ đã xác nhận phiếu tự khai và đo sinh hiệu</h3><p>Sắp xếp theo thời điểm cập nhật gần nhất từ mới đến cũ. Có thể mở lại để rà soát và sửa thông tin.</p></div><span className="clinical-count-pill"><Clock3 size={14} /> {recentReviewedRows.length} hồ sơ gần nhất</span></div>
      {!isPending && <SessionTable rows={recentReviewedRows} onOpen={openSession} reviewed />}
    </section>

    <div className="clinical-human-note"><HeartPulse size={16} /><span>Chọn “Mở hồ sơ” để chỉ hiển thị thông tin, phiếu tự khai và sinh hiệu của đúng phiên khám đó. Không chỉnh sửa đồng thời nhiều người bệnh trên cùng một màn hình.</span></div>
  </div>;
}
