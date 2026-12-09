const map = {
  'Đã xác nhận': 'success', 'Đã hoàn tất': 'success', 'Hoàn tất': 'success', 'Hoạt động': 'success',
  'Chờ xác nhận': 'warning', 'Đang tiếp nhận': 'info', 'Đang khám': 'info', 'Đang theo dõi': 'info', 'Đã tiếp nhận': 'info', 'Tái khám': 'violet',
  'Nghỉ phép': 'muted', 'Đã hủy': 'cancelled',
};
export default function StatusBadge({ children }) {
  return <span className={`status-badge ${map[children] || 'muted'}`}><span className="status-dot" />{children}</span>;
}
