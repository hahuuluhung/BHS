import { useQuery } from '@tanstack/react-query';
import { Bell } from 'lucide-react';
import { hospitalApi } from '../../api/client';

const TYPE_LABELS = {
  NHAC_LICH: 'Nhắc lịch hẹn',
  HUY_LICH_CHO_BS: 'Thông báo hủy lịch cũ',
  HUY_LICH: 'Thông báo hủy lịch',
  CAP_NHAT: 'Cập nhật',
  SU_KIEN: 'Sự kiện',
  KHAN_CAP: 'Khẩn cấp',
};

function displayDateTime(value) {
  if (!value) return '—';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString('vi-VN');
}

export default function AdminNotifications() {
  const query = useQuery({
    queryKey: ['admin', 'notifications'],
    queryFn: ({ signal }) => hospitalApi.adminCollection('notifications', { pageSize: 100, signal }),
    refetchInterval: 30000,
  });

  const items = query.data?.items || [];

  return <div className="admin-page">
    <div className="admin-page-heading">
      <div><span className="admin-eyebrow">BHS · QUẢN TRỊ</span><h1>Thông báo bệnh viện</h1><p>Xem thông báo lịch hẹn và thông tin đã gửi đến từng người bệnh.</p></div>
    </div>

    <section className="admin-info-banner"><Bell size={17}/><span>Trang này chỉ cho phép tra cứu. Khi admin hủy lịch, lý do được gửi ngay cho người bệnh trong thông báo.</span></section>

    <section className="admin-table-panel">
      <div className="admin-table-toolbar"><strong>Danh sách thông báo</strong><span className="admin-result-count">{query.data?.count || 0} thông báo</span></div>
      {query.isPending ? <div className="admin-empty">Đang tải thông báo...</div>
        : query.isError ? <div className="admin-error">{query.error?.message || 'Không thể tải thông báo.'}</div>
          : items.length ? <div className="admin-table-scroll"><table className="admin-table">
            <thead><tr><th>Người bệnh</th><th>Lịch hẹn</th><th>Thông báo</th><th>Trạng thái</th><th>Thời gian tạo</th></tr></thead>
            <tbody>{items.map((item) => <tr key={item.id}>
              <td>{item.patientName || 'Toàn hệ thống'}</td>
              <td>{item.appointmentDate ? `${new Date(`${item.appointmentDate}T00:00:00`).toLocaleDateString('vi-VN')} · ${item.appointmentTime || ''}` : '—'}</td>
              <td className="admin-notice-content"><b>{item.title}</b><span>{item.message || 'Thông báo chưa có nội dung.'}</span><small>{TYPE_LABELS[item.type] || item.type}</small></td>
              <td><span className={`admin-status ${item.status === 0 || item.status === 2 ? 'off' : 'on'}`}>{item.status === 0 ? 'Chưa gửi' : item.status === 2 ? 'Đã thu hồi' : 'Đã gửi'}</span></td>
              <td>{displayDateTime(item.createdAt)}</td>
            </tr>)}</tbody>
          </table></div> : <div className="admin-empty">Chưa có thông báo nào.</div>}
    </section>
  </div>;
}