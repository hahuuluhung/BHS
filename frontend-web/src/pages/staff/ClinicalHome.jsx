import { useMemo } from 'react';
import { useLocation, useNavigate, useOutletContext } from 'react-router-dom';
import { ArrowRight, CheckCircle2, Clock3, Stethoscope } from 'lucide-react';
import { getSessionStatus } from '../../data/clinicalSession';
import { useStaffSessionsQuery } from '../../api/queries';

export default function ClinicalHome() {
  const { staff } = useOutletContext();
  const navigate = useNavigate();
  const location = useLocation();
  const query = new URLSearchParams(location.search).get('q') || '';
  const { data: sessionDetails = [], isPending, error } = useStaffSessionsQuery();

  const rows = useMemo(() => sessionDetails
    .map((detail) => ({
      ...detail.session,
      patient: detail.patient,
      appointment: {
        id: detail.session.appointmentId,
        time: detail.session.time,
        scheduleTime: detail.session.scheduleTime,
      },
      intake: detail.intake,
      vital: detail.vitals,
    }))
    .filter((row) => `${row.patient?.name || ''} ${row.patient?.phone || ''}`.toLowerCase().includes(query.toLowerCase()))
    .sort((a, b) => {
      const aTime = a.startAt ? Date.parse(a.startAt) : Date.parse(`1970-01-01T${a.appointment?.time || a.start || '00:00'}:00`);
      const bTime = b.startAt ? Date.parse(b.startAt) : Date.parse(`1970-01-01T${b.appointment?.time || b.start || '00:00'}:00`);
      return aTime - bTime;
    }), [sessionDetails, query]);

  // Self-declaration is optional; the nurse's saved vital-sign record hands the session to the doctor.
  const activeRows = rows.filter((row) => row.status !== 2 && row.vital);
  const completedRows = rows.filter((row) => row.status === 2).sort((a, b) => String(b.endAt || b.end || b.start).localeCompare(String(a.endAt || a.end || a.start)));
  const openSession = (id) => navigate(`/staff/clinical/session/${id}`);

  function SessionTable({ data, completed = false }) {
    return <div className={`clinical-table-wrap${completed ? ' clinical-recent-scroll' : ''}`}><table className="clinical-table"><thead><tr><th>Giờ khám</th><th>Người bệnh</th><th>Trạng thái</th><th /></tr></thead><tbody>
      {data.map((row) => <tr key={row.id}>
        <td><b>{row.appointment?.scheduleTime || row.appointment?.time || row.start || '—'}</b></td>
        <td><b>{row.patient?.name || 'Chưa cập nhật tên'}</b></td>
        <td><span className={`clinical-status ${row.status === 2 ? 'complete' : row.status === 1 ? 'progress' : 'waiting'}`}>{getSessionStatus(row.status)}</span></td>
        <td><button className="clinical-text-button" onClick={() => openSession(row.id)}>{completed ? 'Xem hồ sơ' : 'Mở hồ sơ'} <ArrowRight size={14} /></button></td>
      </tr>)}
      {!data.length && <tr><td colSpan="4"><div className="clinical-empty">{completed ? 'Chưa có phiên khám nào hoàn tất.' : 'Chưa có phiên khám đủ điều kiện bàn giao từ điều dưỡng.'}</div></td></tr>}
    </tbody></table></div>;
  }

  return <div className="clinical-page">
    {error && <div className="clinical-intake-warning">Không tải được dữ liệu phiên khám: {error.message}</div>}
    <div className="clinical-role-banner doctor-banner">
      <div>
        <span><i /> BÀN LÀM VIỆC BÁC SĨ</span>
        <h2>Chào bác sĩ {staff.name}</h2>
        <p>Chọn “Mở hồ sơ” để xem dữ liệu của một người bệnh và lập kết luận cho đúng phiên khám.</p>
      </div>
      <div className="clinical-banner-art"><Stethoscope size={54} /><span>Clinical care</span></div>
    </div>

    <div className="session-queue-stats doctor-queue-stats">
      <div><span><Clock3 size={18} /></span><small>Phiên khám chờ / đang khám</small><b>{activeRows.length}</b></div>
      <div><span><CheckCircle2 size={18} /></span><small>Phiên khám hoàn tất</small><b>{completedRows.length}</b></div>
    </div>

    <section className="clinical-panel clinical-dashboard-list">
      <div className="clinical-panel-head"><div><h3>Danh sách bệnh nhân chờ khám</h3><p>Chỉ hiển thị các phiên được phân công cho bác sĩ {staff.name} sau khi điều dưỡng ghi nhận sinh hiệu. Phiếu tự khai được xem khi có dữ liệu.</p></div><span className="clinical-count-pill">{activeRows.length} phiên khám</span></div>
      {isPending ? <div className="clinical-empty">Đang tải phiên khám...</div> : <SessionTable data={activeRows} />}
    </section>

    <section className="clinical-panel clinical-dashboard-list">
      <div className="clinical-panel-head"><div><h3>Phiên khám đã hoàn tất</h3><p>Chỉ xem lại thông tin và kết luận đã lưu.</p></div><span className="clinical-count-pill">{Math.min(completedRows.length, 20)} hồ sơ gần nhất</span></div>
      {!isPending && <SessionTable data={completedRows.slice(0, 20)} completed />}
    </section>
  </div>;
}
