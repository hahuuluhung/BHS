import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../AuthContext';
import {
  CalendarPlus, ClipboardList, ReceiptText, UserRound,
  Building2, ArrowRight
} from 'lucide-react';


const shortcuts = [
  { label: 'Đặt khám', desc: 'Chọn chuyên khoa, bác sĩ', icon: CalendarPlus, tone: 'blue', path: '/portal/book' },
  { label: 'Kết quả khám bệnh', desc: 'Xem chỉ số sức khỏe và kết quả khám', icon: ClipboardList, tone: 'teal', path: '/portal/records' },
  { label: 'Hóa đơn điện tử', desc: 'Xem hóa đơn sau khi hoàn tất phiên khám', icon: ReceiptText, tone: 'green', path: '/portal/invoices' },
  { label: 'Hồ sơ cá nhân', desc: 'Xem và cập nhật thông tin của bạn', icon: UserRound, tone: 'blue', path: '/portal/profile' },
];

export default function PatientHome() {
  const { user } = useAuth();
  const navigate = useNavigate();
  return (
    <div className="umc-home">
    <div className="umc-home-heading">
      <div>
        <span className="umc-eyebrow">CỔNG THÔNG TIN NGƯỜI BỆNH</span>
        <h1>Chào mừng đến với <span>BHS</span></h1>
        <p>Xin chào {user?.benhnhan?.HoTen}. Bạn cần hỗ trợ gì hôm nay?</p>
      </div>
    </div>

    <section className="umc-shortcut-grid" aria-label="Dịch vụ tiện ích">
      {shortcuts.map(({ label, desc, icon: Icon, tone, path }) => (
        <button
            className="umc-shortcut"
            key={label}
            onClick={() => navigate(path)}>
          <span className={`umc-shortcut-icon ${tone}`}><Icon size={22}/></span>
          <span className="umc-shortcut-copy"><b>{label}</b><small>{desc}</small></span>
        </button>
      ))}
    </section>

    <section className="umc-hospital-banner">
      <div
          className="umc-building-art"
          aria-hidden="true"><Building2
          size={76}/>
          <span/>
          <span/>
          <span/>
      </div>
      <div className="umc-banner-copy">
        <span>CHĂM SÓC SỨC KHỎE TOÀN DIỆN</span>
        <h2>Đồng hành cùng bạn<br/>trên hành trình khỏe mạnh</h2>
        <p>Đặt khám trực tuyến và theo dõi thông tin sức khỏe ngay trên một nền tảng.</p>
        <button
            onClick={() => navigate('/portal/book')}>
            Đặt khám ngay
            <ArrowRight size={15}/>
        </button>
      </div>
    </section>


  </div>
  );
}

