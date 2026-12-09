"""
Tạo dữ liệu mẫu cho toàn bộ hệ thống (20 khoa, 40 bác sĩ, 20 bệnh nhân và lịch khám mẫu).

Đặt file này cạnh manage.py (hoặc trong thư mục con của backend, vd: backend/scripts/).

Chạy (từ thư mục backend, đã bật .venv):
    python seed_data.py                  -> kiểm tra rồi tạo / cập nhật toàn bộ dữ liệu mẫu
    python seed_data.py --schedules-only -> tạo / cập nhật lịch tuần; chỉ tạo KhungGio còn thiếu
    python seed_data.py --clear          -> xoá đúng những bản ghi mẫu được khai báo trong DATA

- Chạy nhiều lần không bị trùng; KhungGio đã tạo không bị ghi đè.
- Khoá ngoại cứ ghi theo "tên field + mã", vd MaKhoa="K001". Script tự đổi thành MaKhoa_id,
  nên không còn lỗi 'must be a ... instance'.
- Trước khi ghi, script đối chiếu TOÀN BỘ dữ liệu với models thật và báo một lượt mọi chỗ lệch
  (sai kiểu, mã khoá ngoại không có thật, quá max_length...). Có lỗi thì không ghi gì cả.
  Field có trong dữ liệu mẫu mà model không có sẽ được báo "CẢNH BÁO" rồi bỏ qua.
- Nếu sau này có field ManyToMany, ghi bằng mã hoặc danh sách mã; script tự gọi .set() sau khi tạo bản ghi.
  (Hiện TaiKhoanNhanSu.MaVaiTro và LichLamViec.MaBacSi đã là khoá ngoại thường, 1 mã/dòng.)
- Field auto_now / auto_now_add (NgayTao, ThoiGianDat...) bị Django ghi đè bằng giờ hiện tại
  khi save(), nên script ghi lại giá trị mẫu bằng queryset.update() -> lần chạy nào cũng ra đúng dữ liệu mẫu.
"""
import argparse
import difflib
import os
import sys
import unicodedata
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from pathlib import Path

# ---------- Khởi động Django (vì file này không chạy qua manage.py) ----------
HERE = Path(__file__).resolve()
try:
    BASE_DIR = next(p for p in HERE.parents if (p / "manage.py").exists())
except StopIteration:
    sys.exit("Không tìm thấy manage.py ở các thư mục cha. Hãy đặt file trong thư mục backend.")

sys.path.insert(0, str(BASE_DIR))
if (BASE_DIR / "src").is_dir():
    sys.path.insert(0, str(BASE_DIR / "src"))

# Nếu dòng DJANGO_SETTINGS_MODULE trong manage.py của bạn khác, sửa lại cho giống
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from django.apps import apps  # noqa: E402
from django.contrib.auth.hashers import check_password, identify_hasher, make_password  # noqa: E402
from django.conf import settings  # noqa: E402
from django.core.exceptions import FieldDoesNotExist, ValidationError  # noqa: E402
from django.db import models, transaction  # noqa: E402
from django.db.models import Count, Q  # noqa: E402
from django.utils import timezone  # noqa: E402

from src.appointments.booking_config import (  # noqa: E402
    SLOT_CAPACITY,
    SLOT_DURATION,
    WEEKDAY_LABELS,
    add_months,
    booking_window,
    cleanup_expired_slots,
    iter_slot_ranges,
    make_slot_id,
    weekday_index,
)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # tránh lỗi hiển thị tiếng Việt trên Windows


# ============================== hàm hỗ trợ tạo dữ liệu ==============================
def ago(days):
    """Thời điểm cách hôm nay `days` ngày."""
    return timezone.now() - timedelta(days=days)


def at(d, t):
    """Ghép ngày + giờ thành datetime, tự theo USE_TZ của project."""
    dt = datetime.combine(d, t)
    return timezone.make_aware(dt) if settings.USE_TZ else dt



def bmi(kg, cm):
    return round(kg / (cm / 100) ** 2, 1)


# D1-D5 là tuần làm việc đầu tiên của tháng 12 năm trước, dùng cho hồ sơ khám mẫu cũ.
_today = date.today()
_history_december = date(_today.year - 1, 12, 1)
_history_monday = _history_december + timedelta(days=(-_history_december.weekday()) % 7)
D1, D2, D3, D4, D5 = tuple(_history_monday + timedelta(days=i) for i in range(5))

# Thời điểm tạo tài khoản bệnh nhân (hồ sơ bệnh nhân được tạo cùng lúc nên dùng chung giá trị)
N1, N2, N3, N4, N5 = ago(820), ago(640), ago(520), ago(300), ago(150)

# Các phiên hoàn tất cũ để bác sĩ có dữ liệu xem lại trong hồ sơ mẫu.
# Nội dung là dữ liệu minh họa, không phải hồ sơ hoặc hướng dẫn y tế có thật.
HISTORICAL_CASES = [
    ("BN001", "BS001", "TT001", "DD001", D1, [
        (180, "Đau đầu thoáng qua buổi sáng; đôi lúc choáng nhẹ khi đứng dậy.", 68, 170, "Không ghi nhận", "Amlodipine 5 mg", (138, 88, 82, 36.7, 98, 67.8, 170, "Huyết áp đo lại sau khi nghỉ 5 phút."), "Huyết áp 138/88 mmHg; nhịp tim đều, người bệnh tỉnh táo.", "Theo dõi huyết áp chưa ổn định", "Tiếp tục theo dõi huyết áp và tái khám theo hẹn.", "Ghi chỉ số huyết áp tại nhà, mang theo khi tái khám."),
        (90, "Thỉnh thoảng đau đầu nhẹ, không ghi nhận choáng hoặc khó thở.", 68, 170, "Không ghi nhận", "Amlodipine 5 mg", (132, 84, 78, 36.6, 98, 68, 170, "Người bệnh nghỉ ngơi trước khi đo."), "Huyết áp 132/84 mmHg; nhịp tim đều, không ghi nhận phù ngoại biên.", "Tăng huyết áp đang theo dõi", "Tiếp tục theo dõi theo kế hoạch đã lập.", "Duy trì ghi nhận huyết áp và lịch tái khám."),
        (30, "Gần đây ít đau đầu hơn; không ghi nhận triệu chứng mới.", 68, 170, "Không ghi nhận", "Amlodipine 5 mg", (126, 80, 76, 36.7, 99, 68.2, 170, "Các chỉ số ổn định tại thời điểm đo."), "Huyết áp 126/80 mmHg; nhịp tim đều, phổi thông khí tốt.", "Tăng huyết áp, chỉ số ổn định tại lần khám", "Tiếp tục theo dõi và dùng thuốc theo đơn đang có.", "Tái khám theo lịch; liên hệ cơ sở y tế nếu xuất hiện triệu chứng bất thường."),
    ]),
    ("BN002", "BS002", "TT001", "DD002", D2, [
        (180, "Nghẹt mũi, chảy dịch mũi và nặng vùng trán khi thời tiết thay đổi.", 60, 165, "Không ghi nhận", "Nước muối sinh lý khi cần", (116, 74, 74, 36.8, 99, 60.2, 165, "Người bệnh tỉnh, hợp tác khi đo."), "Niêm mạc mũi phù nhẹ, họng không ghi nhận tổn thương rõ.", "Viêm mũi xoang cấp", "Chăm sóc triệu chứng và theo dõi đáp ứng.", "Tránh khói bụi; tái khám nếu triệu chứng kéo dài hoặc nặng hơn."),
        (90, "Còn nghẹt mũi nhẹ vào buổi sáng; dịch mũi giảm so với lần trước.", 60, 165, "Không ghi nhận", "Không dùng thuốc thường xuyên", (118, 76, 72, 36.7, 99, 60, 165, "Sinh hiệu trong giới hạn ổn định tại thời điểm đo."), "Niêm mạc mũi còn phù nhẹ, không sốt.", "Viêm mũi xoang, triệu chứng cải thiện", "Tiếp tục chăm sóc mũi theo hướng dẫn trước đó.", "Theo dõi triệu chứng và tái khám khi cần."),
        (30, "Thỉnh thoảng hắt hơi, không còn đau vùng trán.", 60, 165, "Không ghi nhận", "Không dùng thuốc thường xuyên", (117, 75, 70, 36.6, 99, 60.4, 165, "Không ghi nhận bất thường trong lúc đo."), "Hô hấp ổn định; triệu chứng nghẹt mũi giảm.", "Viêm mũi dị ứng theo mùa, đang cải thiện", "Tiếp tục theo dõi triệu chứng.", "Hạn chế tiếp xúc yếu tố gây kích ứng đã biết."),
    ]),
    ("BN003", "BS003", "TT002", "DD002", D3, [
        (180, "Đau âm ỉ vùng thượng vị sau ăn; đôi lúc ợ hơi.", 75, 175, "Dị ứng penicillin", "Không dùng thuốc thường xuyên", (122, 78, 80, 36.8, 98, 75.2, 175, "Người bệnh không sốt, tỉnh táo."), "Bụng mềm, ấn tức nhẹ vùng thượng vị; không ghi nhận dấu hiệu cấp tính.", "Khó tiêu, đau vùng thượng vị", "Theo dõi triệu chứng và trao đổi với bác sĩ về xét nghiệm nếu kéo dài.", "Ăn đúng bữa; thông báo dị ứng penicillin khi khám hoặc dùng thuốc."),
        (90, "Đau bụng giảm, còn ợ hơi sau bữa ăn nhiều dầu mỡ.", 75, 175, "Dị ứng penicillin", "Không dùng thuốc thường xuyên", (120, 76, 78, 36.7, 99, 75, 175, "Sinh hiệu ổn định; không ghi nhận sốt."), "Bụng mềm, không chướng; ấn tức nhẹ vùng thượng vị.", "Khó tiêu chức năng, triệu chứng giảm", "Tiếp tục theo dõi chế độ ăn và triệu chứng.", "Tránh tự ý dùng thuốc; tái khám nếu đau tăng hoặc kéo dài."),
        (30, "Hiếm khi đau thượng vị; không buồn nôn hoặc nôn.", 75, 175, "Dị ứng penicillin", "Không dùng thuốc thường xuyên", (118, 76, 76, 36.6, 99, 75.4, 175, "Người bệnh cảm thấy ổn tại thời điểm đo."), "Bụng mềm, không ghi nhận điểm đau khu trú rõ.", "Triệu chứng khó tiêu đã cải thiện", "Tiếp tục theo dõi; đánh giá lại nếu triệu chứng tái phát.", "Duy trì thói quen ăn uống phù hợp và lưu ý tiền sử dị ứng."),
    ]),
    ("BN004", "BS004", "TT002", "DD003", D4, [
        (180, "Ngứa và nổi mẩn ở cẳng tay sau khi ăn hải sản.", 55, 160, "Hải sản", "Loratadine 10 mg khi có triệu chứng", (112, 72, 76, 36.8, 99, 55.1, 160, "Không ghi nhận khó thở hoặc phù mặt khi tiếp nhận."), "Mảng đỏ rải rác ở cẳng tay; không ghi nhận phù môi hoặc khó thở.", "Phản ứng da nghi liên quan thức ăn", "Theo dõi diễn tiến và tránh tác nhân nghi ngờ.", "Đến cơ sở y tế ngay nếu xuất hiện khó thở hoặc sưng vùng mặt."),
        (90, "Ngứa nhẹ vùng tay, không ghi nhận phát ban mới.", 55, 160, "Hải sản", "Loratadine 10 mg khi có triệu chứng", (110, 70, 74, 36.7, 99, 55, 160, "Da không có tổn thương mới nhìn thấy tại thời điểm đo."), "Tổn thương da cũ mờ dần; không có dấu hiệu lan rộng.", "Viêm da kích ứng, đang cải thiện", "Tiếp tục tránh yếu tố kích ứng đã biết.", "Theo dõi da và tái khám nếu phát ban tái diễn."),
        (30, "Không còn ngứa; đến kiểm tra lại vùng da từng nổi mẩn.", 55, 160, "Hải sản", "Không dùng thuốc thường xuyên", (111, 71, 72, 36.6, 99, 55.3, 160, "Sinh hiệu ổn định."), "Không ghi nhận ban đỏ mới tại vùng được kiểm tra.", "Tổn thương da đã cải thiện", "Tiếp tục tránh tác nhân gây dị ứng đã biết.", "Lưu ý khai báo dị ứng hải sản trong những lần khám sau."),
    ]),
    ("BN005", "BS005", "TT001", "DD003", D5, [
        (180, "Mẹ khai bé ho khan và sổ mũi nhẹ trong 2 ngày; vẫn uống nước được.", 21, 118, "Chưa ghi nhận", "Không dùng thuốc thường xuyên", (98, 62, 96, 37.2, 98, 20.8, 118, "Đo cùng người giám hộ; trẻ hợp tác sau khi được trấn an."), "Trẻ tỉnh, họng hơi đỏ; nhịp thở đều, không ghi nhận co kéo.", "Triệu chứng viêm đường hô hấp trên nhẹ", "Theo dõi triệu chứng và chăm sóc hỗ trợ phù hợp.", "Người giám hộ theo dõi nhiệt độ, cho trẻ uống đủ nước và tái khám nếu nặng hơn."),
        (90, "Mẹ khai bé ho ít hơn, không sốt; ăn uống gần như bình thường.", 21, 118, "Chưa ghi nhận", "Không dùng thuốc thường xuyên", (96, 60, 92, 36.8, 99, 21, 118, "Trẻ ổn định, đo sinh hiệu có người giám hộ bên cạnh."), "Họng bớt đỏ; phổi thông khí đều, không ghi nhận tiếng thở bất thường.", "Viêm đường hô hấp trên, triệu chứng cải thiện", "Tiếp tục theo dõi tại nhà.", "Người giám hộ đưa trẻ tái khám nếu sốt kéo dài hoặc khó thở."),
        (30, "Mẹ khai bé thỉnh thoảng ho khi thức dậy, sinh hoạt bình thường.", 22, 120, "Chưa ghi nhận", "Không dùng thuốc thường xuyên", (98, 62, 90, 36.7, 99, 21.8, 120, "Đo cùng người giám hộ; trẻ không sốt."), "Trẻ tỉnh, họng không đỏ rõ, phổi thông khí tốt.", "Ho nhẹ sau nhiễm siêu vi, đang cải thiện", "Theo dõi thêm diễn tiến triệu chứng.", "Người giám hộ tiếp tục theo dõi; tái khám nếu xuất hiện dấu hiệu bất thường."),
    ]),
]
HISTORICAL_VISITS = []
HISTORICAL_INTAKES = []
HISTORICAL_VITALS = []
HISTORICAL_CONCLUSIONS = []
HISTORICAL_APPOINTMENT_ROWS = []
HISTORICAL_SLOT_DETAILS = []
HISTORICAL_DOCTOR_SHIFTS = {
    "BS001": ((0, time(8, 0)), (2, time(8, 0)), (4, time(13, 30))),
    "BS002": ((1, time(8, 0)), (3, time(13, 30)), (5, time(8, 0))),
    "BS003": ((2, time(13, 30)), (0, time(13, 30)), (4, time(8, 0))),
    "BS004": ((3, time(8, 0)), (1, time(8, 0)), (5, time(8, 0))),
    "BS005": ((4, time(13, 30)), (0, time(13, 30)), (2, time(13, 30))),
}
for patient_index, (patient_id, doctor_id, receptionist_id, nurse_id, reference_date, history) in enumerate(HISTORICAL_CASES):
    for visit_index, (days_before, symptoms, reported_weight, reported_height, allergy, medication, vital_values, exam, diagnosis, treatment, advice) in enumerate(history):
        visit_id = f"PK{101 + patient_index * 3 + visit_index:03d}"
        appointment_id = f"LH{101 + patient_index * 3 + visit_index:03d}"
        intake_id = f"PTK{101 + patient_index * 3 + visit_index:03d}"
        vitals_id = f"SH{101 + patient_index * 3 + visit_index:03d}"
        conclusion_id = f"KQ{101 + patient_index * 3 + visit_index:03d}"
        target_date = reference_date - timedelta(days=days_before)
        days_since_shift = min(
            (target_date.weekday() - weekday) % 7
            for weekday, _ in HISTORICAL_DOCTOR_SHIFTS[doctor_id]
        )
        visit_date = target_date - timedelta(days=days_since_shift)
        slot_start = next(
            start_time
            for weekday, start_time in HISTORICAL_DOCTOR_SHIFTS[doctor_id]
            if weekday == visit_date.weekday()
        )
        slot_start_at = datetime.combine(visit_date, slot_start)
        started_at = at(visit_date, slot_start)
        intake_at = (slot_start_at + timedelta(minutes=5)).time()
        vitals_at = (slot_start_at + timedelta(minutes=10)).time()
        completed_at = at(visit_date, (slot_start_at + timedelta(minutes=30)).time())
        systolic, diastolic, pulse, temperature, spo2, measured_weight, measured_height, nurse_note = vital_values
        HISTORICAL_SLOT_DETAILS.append((doctor_id, visit_date, slot_start))
        HISTORICAL_APPOINTMENT_ROWS.append(dict(
            MaLichHen=appointment_id,
            MaBenhNhan=patient_id,
            MaKhungGio=make_slot_id(doctor_id, visit_date, slot_start),
            NgayKham=visit_date,
            ThoiGianDat=at(visit_date - timedelta(days=3), time(20, 15)),
            ThoiGianKham=started_at,
            TrangThai=1,
        ))
        HISTORICAL_VISITS.append(dict(
            MaPhienKham=visit_id,
            MaBenhNhan=patient_id,
            MaBacSi=doctor_id,
            MaTiepTan=receptionist_id,
            MaLichHen=appointment_id,
            ThoiGianBatDau=started_at,
            ThoiGianKetThuc=completed_at,
            TrangThai=2,
        ))
        HISTORICAL_INTAKES.append(dict(
            MaPhieuTuKhai=intake_id,
            MaPhienKham=visit_id,
            TrieuChung=symptoms,
            CanNang=reported_weight,
            ChieuCao=reported_height,
            DiUng=allergy,
            ThuocDangSuDung=medication,
            ThoiGianKhai=at(visit_date, intake_at),
            TrangThaiXacNhan=1,
        ))
        HISTORICAL_VITALS.append(dict(
            MaSinhHieu=vitals_id,
            MaPhienKham=visit_id,
            MaDieuDuong=nurse_id,
            HuyetApTamThu=systolic,
            HuyetApTamTruong=diastolic,
            NhipTim=pulse,
            NhietDo=temperature,
            SpO2=spo2,
            CanNang=measured_weight,
            ChieuCao=measured_height,
            BMI=bmi(measured_weight, measured_height),
            GhiChu=nurse_note,
            ThoiGianDo=at(visit_date, vitals_at),
        ))
        HISTORICAL_CONCLUSIONS.append(dict(
            MaKetQua=conclusion_id,
            MaPhienKham=visit_id,
            KetQuaKham=exam,
            ChanDoan=diagnosis,
            HuongDieuTri=treatment,
            LoiDan=advice,
            NgayLap=completed_at,
        ))


# ============================== dữ liệu mẫu ==============================
# Thứ tự bên dưới đã xếp theo phụ thuộc khoá ngoại (bảng cha trước, bảng con sau).
# Khoá ngoại ghi dạng  TenTruong="MA"  (vd: MaKhoa="K001", MaVaiTro="VT001").
DATA = [
    # ======================= tài khoản =======================
    ("TaiKhoanQuanTri", [
        dict(MaTaiKhoan="AD001", TenDangNhap="admin01", MatKhau="Admin@123", HoTen="Đặng Văn Hùng", Email="hung.dang@bvdemo.vn", SoDienThoai="0901000001", TrangThai=1),
        dict(MaTaiKhoan="AD002", TenDangNhap="admin02", MatKhau="Admin@123", HoTen="Bùi Thị Mai", Email="mai.bui@bvdemo.vn", SoDienThoai="0901000002", TrangThai=1),
        dict(MaTaiKhoan="AD003", TenDangNhap="admin03", MatKhau="Admin@123", HoTen="Ngô Quang Vinh", Email="vinh.ngo@bvdemo.vn", SoDienThoai="0901000003", TrangThai=1),
        dict(MaTaiKhoan="AD004", TenDangNhap="admin04", MatKhau="Admin@123", HoTen="Đỗ Thanh Tâm", Email="tam.do@bvdemo.vn", SoDienThoai="0901000004", TrangThai=1),
        dict(MaTaiKhoan="AD005", TenDangNhap="admin05", MatKhau="Admin@123", HoTen="Lý Gia Huy", Email="huy.ly@bvdemo.vn", SoDienThoai="0901000005", TrangThai=1),
    ]),
    # Danh mục vai trò nhân sự (bảng cha, phải có trước TaiKhoanNhanSu)
    ("VaiTro", [
        dict(MaVaiTro="BS", TenVaiTro="Bác sĩ"),
        dict(MaVaiTro="DD", TenVaiTro="Điều dưỡng"),
        dict(MaVaiTro="TT", TenVaiTro="Tiếp tân"),
    ]),
    # NS001-NS005, NS011, NS013, NS015, NS017, NS019: bác sĩ | NS006-NS008: điều dưỡng | NS009-NS010: tiếp tân
    ("TaiKhoanNhanSu", [
        dict(MaTaiKhoan="NS001", TenDangNhap="bs_nguyenminhtuan", MatKhau="Pass@123", MaVaiTro="BS", TrangThai=1),
        dict(MaTaiKhoan="NS002", TenDangNhap="bs_tranthilananh", MatKhau="Pass@123", MaVaiTro="BS", TrangThai=1),
        dict(MaTaiKhoan="NS003", TenDangNhap="bs_lequocbao", MatKhau="Pass@123", MaVaiTro="BS", TrangThai=1),
        dict(MaTaiKhoan="NS004", TenDangNhap="bs_phamthuhuong", MatKhau="Pass@123", MaVaiTro="BS", TrangThai=1),
        dict(MaTaiKhoan="NS005", TenDangNhap="bs_hoangducthinh", MatKhau="Pass@123", MaVaiTro="BS", TrangThai=1),
        dict(MaTaiKhoan="NS006", TenDangNhap="dd_nguyenthihoa", MatKhau="Pass@123", MaVaiTro="DD", TrangThai=1),
        dict(MaTaiKhoan="NS007", TenDangNhap="dd_truongthimai", MatKhau="Pass@123", MaVaiTro="DD", TrangThai=1),
        dict(MaTaiKhoan="NS008", TenDangNhap="dd_vokhanhlinh", MatKhau="Pass@123", MaVaiTro="DD", TrangThai=1),
        dict(MaTaiKhoan="NS009", TenDangNhap="tt_dinhvankhoa", MatKhau="Pass@123", MaVaiTro="TT", TrangThai=1),
        dict(MaTaiKhoan="NS010", TenDangNhap="tt_lamthitrang", MatKhau="Pass@123", MaVaiTro="TT", TrangThai=1),
        dict(MaTaiKhoan="NS011", TenDangNhap="bs_nguyenhoangphuc", MatKhau="Pass@123", MaVaiTro="BS", TrangThai=1),
        dict(MaTaiKhoan="NS013", TenDangNhap="bs_tranduchuy", MatKhau="Pass@123", MaVaiTro="BS", TrangThai=1),
        dict(MaTaiKhoan="NS015", TenDangNhap="bs_lethanhtruc", MatKhau="Pass@123", MaVaiTro="BS", TrangThai=1),
        dict(MaTaiKhoan="NS017", TenDangNhap="bs_nguyenthaovy", MatKhau="Pass@123", MaVaiTro="BS", TrangThai=1),
        dict(MaTaiKhoan="NS019", TenDangNhap="bs_buiminhkhang", MatKhau="Pass@123", MaVaiTro="BS", TrangThai=1),
    ]),
    ("TaiKhoanBenhNhan", [
        dict(MaTaiKhoan="TKBN001", TenDangNhap="bn_an", MatKhau="Bn@12345", TrangThai=1, NgayTao=N1),
        dict(MaTaiKhoan="TKBN002", TenDangNhap="bn_ngoc", MatKhau="Bn@12345", TrangThai=1, NgayTao=N2),
        dict(MaTaiKhoan="TKBN003", TenDangNhap="bn_nam", MatKhau="Bn@12345", TrangThai=1, NgayTao=N3),
        dict(MaTaiKhoan="TKBN004", TenDangNhap="bn_chau", MatKhau="Bn@12345", TrangThai=1, NgayTao=N4),
        dict(MaTaiKhoan="TKBN005", TenDangNhap="bn_ha", MatKhau="Bn@12345", TrangThai=1, NgayTao=N5),
        dict(MaTaiKhoan="TKBN006", TenDangNhap="bn_bao", MatKhau="Bn@12345", TrangThai=1, NgayTao=ago(40)),
        dict(MaTaiKhoan="TKBN007", TenDangNhap="bn_mai", MatKhau="Bn@12345", TrangThai=1, NgayTao=ago(38)),
        dict(MaTaiKhoan="TKBN008", TenDangNhap="bn_hieu", MatKhau="Bn@12345", TrangThai=1, NgayTao=ago(36)),
        dict(MaTaiKhoan="TKBN009", TenDangNhap="bn_linh", MatKhau="Bn@12345", TrangThai=1, NgayTao=ago(34)),
        dict(MaTaiKhoan="TKBN010", TenDangNhap="bn_khanh", MatKhau="Bn@12345", TrangThai=1, NgayTao=ago(32)),
        dict(MaTaiKhoan="TKBN011", TenDangNhap="bn_thao", MatKhau="Bn@12345", TrangThai=1, NgayTao=ago(30)),
        dict(MaTaiKhoan="TKBN012", TenDangNhap="bn_duy", MatKhau="Bn@12345", TrangThai=1, NgayTao=ago(28)),
        dict(MaTaiKhoan="TKBN013", TenDangNhap="bn_hanh", MatKhau="Bn@12345", TrangThai=1, NgayTao=ago(26)),
        dict(MaTaiKhoan="TKBN014", TenDangNhap="bn_kiet", MatKhau="Bn@12345", TrangThai=1, NgayTao=ago(24)),
        dict(MaTaiKhoan="TKBN015", TenDangNhap="bn_thy", MatKhau="Bn@12345", TrangThai=1, NgayTao=ago(22)),
    ]),

    # ======================= tổ chức =======================
    ("KhoaChuyenKhoa", [
        dict(MaKhoa="K001", TenKhoa="Tim mạch", MoTa="Khám và điều trị các bệnh lý tim mạch, huyết áp", GiaDichVu=150000, TrangThai=1),
        dict(MaKhoa="K002", TenKhoa="Nội tổng quát", MoTa="Khám sức khoẻ tổng quát và các bệnh nội khoa thường gặp", GiaDichVu=150000, TrangThai=1),
        dict(MaKhoa="K003", TenKhoa="Nhi khoa", MoTa="Chăm sóc sức khoẻ trẻ em từ sơ sinh đến 15 tuổi", GiaDichVu=150000, TrangThai=1),
        dict(MaKhoa="K004", TenKhoa="Da liễu", MoTa="Điều trị các bệnh về da, dị ứng, thẩm mỹ da", GiaDichVu=150000, TrangThai=1),
        dict(MaKhoa="K005", TenKhoa="Tai Mũi Họng", MoTa="Khám và điều trị bệnh lý tai, mũi, họng", GiaDichVu=150000, TrangThai=1),
    ]),
    # Mỗi bác sĩ thuộc một khoa, chuyên môn khớp với khoa.
    ("BacSi", [
        dict(MaBacSi="BS001", MaTaiKhoan="NS001", MaKhoa="K001", HoTen="Nguyễn Minh Tuấn", Email="tuan.nguyen@bvdemo.vn", SoDienThoai="0912345601", ChuyenMon="Tim mạch can thiệp", HocVi="Tiến sĩ", SoChungChi="001234/HCM-CCHN", NgayVaoLam=date(2012, 9, 1), Hinh="doctors/bs001.jpg"),
        dict(MaBacSi="BS002", MaTaiKhoan="NS002", MaKhoa="K005", HoTen="Trần Thị Lan Anh", Email="lananh.tran@bvdemo.vn", SoDienThoai="0912345602", ChuyenMon="Viêm xoang, viêm họng", HocVi="Thạc sĩ", SoChungChi="001235/HCM-CCHN", NgayVaoLam=date(2016, 3, 15), Hinh="doctors/bs002.jpg"),
        dict(MaBacSi="BS003", MaTaiKhoan="NS003", MaKhoa="K002", HoTen="Lê Quốc Bảo", Email="bao.le@bvdemo.vn", SoDienThoai="0912345603", ChuyenMon="Tiêu hoá - Gan mật", HocVi="Bác sĩ CKI", SoChungChi="001236/HCM-CCHN", NgayVaoLam=date(2018, 7, 1), Hinh="doctors/bs003.jpg"),
        dict(MaBacSi="BS004", MaTaiKhoan="NS004", MaKhoa="K004", HoTen="Phạm Thu Hương", Email="huong.pham@bvdemo.vn", SoDienThoai="0912345604", ChuyenMon="Dị ứng - Miễn dịch", HocVi="Bác sĩ CKII", SoChungChi="001237/HCM-CCHN", NgayVaoLam=date(2014, 11, 10), Hinh="doctors/bs004.jpg"),
        dict(MaBacSi="BS005", MaTaiKhoan="NS005", MaKhoa="K003", HoTen="Hoàng Đức Thịnh", Email="thinh.hoang@bvdemo.vn", SoDienThoai="0912345605", ChuyenMon="Hô hấp nhi", HocVi="Thạc sĩ", SoChungChi="001238/HCM-CCHN", NgayVaoLam=date(2019, 5, 20), Hinh="doctors/bs005.jpg"),
        dict(MaBacSi="BS006", MaTaiKhoan="NS011", MaKhoa="K001", HoTen="Nguyễn Hoàng Phúc", Email="phuc.nguyen@bvdemo.vn", SoDienThoai="0912345611", ChuyenMon="Tim mạch tổng quát", HocVi="Thạc sĩ", SoChungChi="001239/HCM-CCHN", NgayVaoLam=date(2020, 4, 12), Hinh="doctors/bs006.jpg"),
        dict(MaBacSi="BS008", MaTaiKhoan="NS013", MaKhoa="K002", HoTen="Trần Đức Huy", Email="huy.tran@bvdemo.vn", SoDienThoai="0912345613", ChuyenMon="Nội khoa tổng quát", HocVi="Thạc sĩ", SoChungChi="001241/HCM-CCHN", NgayVaoLam=date(2020, 6, 15), Hinh="doctors/bs008.jpg"),
        dict(MaBacSi="BS010", MaTaiKhoan="NS015", MaKhoa="K003", HoTen="Lê Thanh Trúc", Email="truc.le@bvdemo.vn", SoDienThoai="0912345615", ChuyenMon="Nhi tổng quát", HocVi="Thạc sĩ", SoChungChi="001243/HCM-CCHN", NgayVaoLam=date(2021, 3, 8), Hinh="doctors/bs010.jpg"),
        dict(MaBacSi="BS012", MaTaiKhoan="NS017", MaKhoa="K004", HoTen="Nguyễn Thảo Vy", Email="vy.nguyen@bvdemo.vn", SoDienThoai="0912345617", ChuyenMon="Da liễu tổng quát", HocVi="Thạc sĩ", SoChungChi="001245/HCM-CCHN", NgayVaoLam=date(2020, 9, 14), Hinh="doctors/bs012.jpg"),
        dict(MaBacSi="BS014", MaTaiKhoan="NS019", MaKhoa="K005", HoTen="Bùi Minh Khang", Email="khang.bui@bvdemo.vn", SoDienThoai="0912345619", ChuyenMon="Tai Mũi Họng tổng quát", HocVi="Thạc sĩ", SoChungChi="001247/HCM-CCHN", NgayVaoLam=date(2021, 11, 22), Hinh="doctors/bs014.jpg"),
    ]),
    # Nhân sự đã tách thành hai model riêng:
    # - DieuDuong: NS006-NS008, được phân công theo khoa và thực hiện đo sinh hiệu.
    # - TiepTan: NS009-NS010, không bắt buộc gắn với một khoa (MaKhoa cho phép NULL).
    ("DieuDuong", [
        dict(MaDieuDuong="DD001", MaTaiKhoan="NS006", MaKhoa="K001", HoTen="Nguyễn Thị Hoa", Email="hoa.nguyen@bvdemo.vn", SoDienThoai="0923456701", NgayVaoLam=date(2018, 2, 1)),
        dict(MaDieuDuong="DD002", MaTaiKhoan="NS007", MaKhoa="K002", HoTen="Trương Thị Mai", Email="mai.truong@bvdemo.vn", SoDienThoai="0923456702", NgayVaoLam=date(2015, 8, 15)),
        dict(MaDieuDuong="DD003", MaTaiKhoan="NS008", MaKhoa="K003", HoTen="Võ Khánh Linh", Email="linh.vo@bvdemo.vn", SoDienThoai="0923456703", NgayVaoLam=date(2020, 6, 1)),
    ]),
    ("TiepTan", [
        dict(MaTiepTan="TT001", MaTaiKhoan="NS009", HoTen="Đinh Văn Khoa", Email="khoa.dinh@bvdemo.vn", SoDienThoai="0923456704", NgayVaoLam=date(2019, 10, 1)),
        dict(MaTiepTan="TT002", MaTaiKhoan="NS010", HoTen="Lâm Thị Trang", Email="trang.lam@bvdemo.vn", SoDienThoai="0923456705", NgayVaoLam=date(2022, 1, 10)),
    ]),

    # ======================= bệnh nhân =======================
    # CCCD theo cấu trúc thật: 3 số mã tỉnh (079 = TP.HCM) + 1 số giới tính/thế kỷ
    # (0 nam, 1 nữ thế kỷ 20; 2 nam, 3 nữ thế kỷ 21) + 2 số cuối năm sinh + 6 số ngẫu nhiên.
    ("BenhNhan", [
        dict(MaBenhNhan="BN001", MaTaiKhoan="TKBN001", HoTen="Nguyễn Văn An", NgaySinh=date(1985, 3, 12), GioiTinh=0, CCCD="079085000001", SoDienThoai="0987000001", DiaChi="12 Lê Lợi, Q.1, TP.HCM", Email="an.nguyen@gmail.com", NgayTao=N1),
        dict(MaBenhNhan="BN002", MaTaiKhoan="TKBN002", HoTen="Trần Thị Bích Ngọc", NgaySinh=date(1992, 7, 25), GioiTinh=1, CCCD="079192000002", SoDienThoai="0987000002", DiaChi="45 Nguyễn Huệ, Q.1, TP.HCM", Email="ngoc.tran@gmail.com", NgayTao=N2),
        dict(MaBenhNhan="BN003", MaTaiKhoan="TKBN003", HoTen="Lê Hoàng Nam", NgaySinh=date(1988, 11, 3), GioiTinh=0, CCCD="079088000003", SoDienThoai="0987000003", DiaChi="78 Trần Hưng Đạo, Q.5, TP.HCM", Email="nam.le@gmail.com", NgayTao=N3),
        dict(MaBenhNhan="BN004", MaTaiKhoan="TKBN004", HoTen="Phạm Minh Châu", NgaySinh=date(1995, 1, 19), GioiTinh=1, CCCD="079195000004", SoDienThoai="0987000004", DiaChi="23 Cách Mạng Tháng 8, Q.3, TP.HCM", Email="chau.pham@gmail.com", NgayTao=N4),
        dict(MaBenhNhan="BN005", MaTaiKhoan="TKBN005", HoTen="Võ Thu Hà", NgaySinh=date(2019, 6, 15), GioiTinh=1, CCCD="079319000005", SoDienThoai="0987000005", DiaChi="90 Võ Văn Tần, Q.3, TP.HCM", Email="ha.vo@gmail.com", NgayTao=N5),
        dict(MaBenhNhan="BN006", MaTaiKhoan="TKBN006", HoTen="Đỗ Gia Bảo", NgaySinh=date(1990, 2, 14), GioiTinh=0, CCCD="079090000006", SoDienThoai="0987000006", DiaChi="16 Nguyễn Trãi, Q.5, TP.HCM", Email="bao.do@gmail.com", NgayTao=ago(40)),
        dict(MaBenhNhan="BN007", MaTaiKhoan="TKBN007", HoTen="Lê Thị Mai", NgaySinh=date(1994, 5, 21), GioiTinh=1, CCCD="079194000007", SoDienThoai="0987000007", DiaChi="28 Lý Thường Kiệt, Q.10, TP.HCM", Email="mai.le@gmail.com", NgayTao=ago(38)),
        dict(MaBenhNhan="BN008", MaTaiKhoan="TKBN008", HoTen="Phạm Quốc Hiếu", NgaySinh=date(1987, 8, 9), GioiTinh=0, CCCD="079087000008", SoDienThoai="0987000008", DiaChi="51 Điện Biên Phủ, Q.3, TP.HCM", Email="hieu.pham@gmail.com", NgayTao=ago(36)),
        dict(MaBenhNhan="BN009", MaTaiKhoan="TKBN009", HoTen="Nguyễn Thùy Linh", NgaySinh=date(1998, 10, 2), GioiTinh=1, CCCD="079198000009", SoDienThoai="0987000009", DiaChi="7 Nguyễn Văn Cừ, Q.5, TP.HCM", Email="linh.nguyen@gmail.com", NgayTao=ago(34)),
        dict(MaBenhNhan="BN010", MaTaiKhoan="TKBN010", HoTen="Trần Minh Khánh", NgaySinh=date(1989, 12, 17), GioiTinh=0, CCCD="079089000010", SoDienThoai="0987000010", DiaChi="33 Cộng Hòa, Tân Bình, TP.HCM", Email="khanh.tran@gmail.com", NgayTao=ago(32)),
        dict(MaBenhNhan="BN011", MaTaiKhoan="TKBN011", HoTen="Võ Thanh Thảo", NgaySinh=date(1996, 4, 28), GioiTinh=1, CCCD="079196000011", SoDienThoai="0987000011", DiaChi="19 Phan Xích Long, Phú Nhuận, TP.HCM", Email="thao.vo@gmail.com", NgayTao=ago(30)),
        dict(MaBenhNhan="BN012", MaTaiKhoan="TKBN012", HoTen="Đặng Hoàng Duy", NgaySinh=date(1991, 7, 6), GioiTinh=0, CCCD="079091000012", SoDienThoai="0987000012", DiaChi="42 Nguyễn Oanh, Gò Vấp, TP.HCM", Email="duy.dang@gmail.com", NgayTao=ago(28)),
        dict(MaBenhNhan="BN013", MaTaiKhoan="TKBN013", HoTen="Phạm Ngọc Hạnh", NgaySinh=date(1993, 9, 13), GioiTinh=1, CCCD="079193000013", SoDienThoai="0987000013", DiaChi="8 Hoàng Văn Thụ, Tân Bình, TP.HCM", Email="hanh.pham@gmail.com", NgayTao=ago(26)),
        dict(MaBenhNhan="BN014", MaTaiKhoan="TKBN014", HoTen="Lý Minh Kiệt", NgaySinh=date(1986, 1, 30), GioiTinh=0, CCCD="079086000014", SoDienThoai="0987000014", DiaChi="22 Võ Thị Sáu, Q.3, TP.HCM", Email="kiet.ly@gmail.com", NgayTao=ago(24)),
        dict(MaBenhNhan="BN015", MaTaiKhoan="TKBN015", HoTen="Nguyễn Bảo Thy", NgaySinh=date(1999, 11, 11), GioiTinh=1, CCCD="079199000015", SoDienThoai="0987000015", DiaChi="65 Tô Hiến Thành, Q.10, TP.HCM", Email="thy.nguyen@gmail.com", NgayTao=ago(22)),
    ]),
    # ======================= lịch làm việc & lịch hẹn =======================
    # Lịch làm việc lặp theo thứ trong tuần; thời gian đặt khám được giới hạn trong ba tháng tới.
    # Lịch tuần phủ thứ Hai đến sáng thứ Bảy; các khung giờ được chia thành slot 60 phút.
    ("LichLamViec", [
        # BS001 - Tim mạch
        dict(MaLichLamViec="LLV001", MaBacSi="BS001", Thu=2, GioBatDau=time(8, 0), GioKetThuc=time(12, 0), GhiChu="Ca sáng", TrangThai=1),
        dict(MaLichLamViec="LLV006", MaBacSi="BS001", Thu=4, GioBatDau=time(8, 0), GioKetThuc=time(12, 0), GhiChu="Ca sáng", TrangThai=1),
        dict(MaLichLamViec="LLV007", MaBacSi="BS001", Thu=6, GioBatDau=time(13, 30), GioKetThuc=time(16, 30), GhiChu="Ca chiều", TrangThai=1),

        # BS002 - Tai Mũi Họng
        dict(MaLichLamViec="LLV002", MaBacSi="BS002", Thu=3, GioBatDau=time(8, 0), GioKetThuc=time(12, 0), GhiChu="Ca sáng", TrangThai=1),
        dict(MaLichLamViec="LLV008", MaBacSi="BS002", Thu=5, GioBatDau=time(13, 30), GioKetThuc=time(16, 30), GhiChu="Ca chiều", TrangThai=1),
        dict(MaLichLamViec="LLV009", MaBacSi="BS002", Thu=7, GioBatDau=time(8, 0), GioKetThuc=time(12, 0), GhiChu="Ca sáng", TrangThai=1),

        # BS003 - Nội tổng quát
        dict(MaLichLamViec="LLV003", MaBacSi="BS003", Thu=4, GioBatDau=time(13, 30), GioKetThuc=time(16, 30), GhiChu="Ca chiều", TrangThai=1),
        dict(MaLichLamViec="LLV010", MaBacSi="BS003", Thu=2, GioBatDau=time(13, 30), GioKetThuc=time(16, 30), GhiChu="Ca chiều", TrangThai=1),
        dict(MaLichLamViec="LLV011", MaBacSi="BS003", Thu=6, GioBatDau=time(8, 0), GioKetThuc=time(12, 0), GhiChu="Ca sáng", TrangThai=1),

        # BS004 - Da liễu
        dict(MaLichLamViec="LLV004", MaBacSi="BS004", Thu=5, GioBatDau=time(8, 0), GioKetThuc=time(12, 0), GhiChu="Ca sáng", TrangThai=1),
        dict(MaLichLamViec="LLV012", MaBacSi="BS004", Thu=3, GioBatDau=time(8, 0), GioKetThuc=time(12, 0), GhiChu="Ca sáng", TrangThai=1),
        dict(MaLichLamViec="LLV013", MaBacSi="BS004", Thu=7, GioBatDau=time(8, 0), GioKetThuc=time(12, 0), GhiChu="Ca sáng", TrangThai=1),

        # BS005 - Nhi khoa
        dict(MaLichLamViec="LLV005", MaBacSi="BS005", Thu=6, GioBatDau=time(13, 30), GioKetThuc=time(16, 30), GhiChu="Ca chiều", TrangThai=1),
        dict(MaLichLamViec="LLV014", MaBacSi="BS005", Thu=2, GioBatDau=time(13, 30), GioKetThuc=time(16, 30), GhiChu="Ca chiều", TrangThai=1),
        dict(MaLichLamViec="LLV015", MaBacSi="BS005", Thu=4, GioBatDau=time(13, 30), GioKetThuc=time(16, 30), GhiChu="Ca chiều", TrangThai=1),

        # BS006: Tim mạch
        dict(MaLichLamViec="LLV016", MaBacSi="BS006", Thu=3, GioBatDau=time(8, 0), GioKetThuc=time(12, 0), GhiChu="Ca sáng", TrangThai=1),
        dict(MaLichLamViec="LLV017", MaBacSi="BS006", Thu=5, GioBatDau=time(8, 0), GioKetThuc=time(12, 0), GhiChu="Ca sáng", TrangThai=1),
        dict(MaLichLamViec="LLV018", MaBacSi="BS006", Thu=7, GioBatDau=time(8, 0), GioKetThuc=time(12, 0), GhiChu="Ca sáng", TrangThai=1),

        # BS008: Nội tổng quát
        dict(MaLichLamViec="LLV022", MaBacSi="BS008", Thu=2, GioBatDau=time(8, 0), GioKetThuc=time(12, 0), GhiChu="Ca sáng", TrangThai=1),
        dict(MaLichLamViec="LLV023", MaBacSi="BS008", Thu=4, GioBatDau=time(8, 0), GioKetThuc=time(12, 0), GhiChu="Ca sáng", TrangThai=1),
        dict(MaLichLamViec="LLV024", MaBacSi="BS008", Thu=6, GioBatDau=time(13, 30), GioKetThuc=time(16, 30), GhiChu="Ca chiều", TrangThai=1),

        # BS010: Nhi khoa
        dict(MaLichLamViec="LLV028", MaBacSi="BS010", Thu=2, GioBatDau=time(8, 0), GioKetThuc=time(12, 0), GhiChu="Ca sáng", TrangThai=1),
        dict(MaLichLamViec="LLV029", MaBacSi="BS010", Thu=4, GioBatDau=time(13, 30), GioKetThuc=time(16, 30), GhiChu="Ca chiều", TrangThai=1),
        dict(MaLichLamViec="LLV030", MaBacSi="BS010", Thu=6, GioBatDau=time(8, 0), GioKetThuc=time(12, 0), GhiChu="Ca sáng", TrangThai=1),

        # BS012: Da liễu
        dict(MaLichLamViec="LLV034", MaBacSi="BS012", Thu=2, GioBatDau=time(13, 30), GioKetThuc=time(16, 30), GhiChu="Ca chiều", TrangThai=1),
        dict(MaLichLamViec="LLV035", MaBacSi="BS012", Thu=4, GioBatDau=time(8, 0), GioKetThuc=time(12, 0), GhiChu="Ca sáng", TrangThai=1),
        dict(MaLichLamViec="LLV036", MaBacSi="BS012", Thu=6, GioBatDau=time(13, 30), GioKetThuc=time(16, 30), GhiChu="Ca chiều", TrangThai=1),

        # BS014: Tai Mũi Họng
        dict(MaLichLamViec="LLV040", MaBacSi="BS014", Thu=2, GioBatDau=time(8, 0), GioKetThuc=time(12, 0), GhiChu="Ca sáng", TrangThai=1),
        dict(MaLichLamViec="LLV041", MaBacSi="BS014", Thu=4, GioBatDau=time(8, 0), GioKetThuc=time(12, 0), GhiChu="Ca sáng", TrangThai=1),
        dict(MaLichLamViec="LLV042", MaBacSi="BS014", Thu=6, GioBatDau=time(13, 30), GioKetThuc=time(16, 30), GhiChu="Ca chiều", TrangThai=1),
    ]),
    # ThoiGianDat = lúc bệnh nhân đặt; ThoiGianKham = lúc tiếp tân check-in.
    ("LichHen", [
        dict(MaLichHen="LH001", MaBenhNhan="BN001", MaKhungGio=make_slot_id("BS001", D1, time(8, 0)), ThoiGianDat=at(D1 - timedelta(days=3), time(20, 15)), ThoiGianKham=at(D1, time(8, 40)), TrangThai=1),
        dict(MaLichHen="LH002", MaBenhNhan="BN002", MaKhungGio=make_slot_id("BS002", D2, time(9, 0)), ThoiGianDat=at(D2 - timedelta(days=2), time(21, 5)), ThoiGianKham=at(D2, time(9, 10)), TrangThai=1),
        dict(MaLichHen="LH003", MaBenhNhan="BN003", MaKhungGio=make_slot_id("BS003", D3, time(13, 30)), ThoiGianDat=at(D3 - timedelta(days=1), time(11, 40)), ThoiGianKham=at(D3, time(14, 5)), TrangThai=1),
        dict(MaLichHen="LH004", MaBenhNhan="BN004", MaKhungGio=make_slot_id("BS004", D4, time(9, 0)), ThoiGianDat=at(D4 - timedelta(days=2), time(19, 30)), ThoiGianKham=at(D4, time(9, 20)), TrangThai=1),
        dict(MaLichHen="LH005", MaBenhNhan="BN005", MaKhungGio=make_slot_id("BS005", D5, time(14, 30)), ThoiGianDat=at(D5 - timedelta(days=1), time(21, 10)), ThoiGianKham=at(D5, time(14, 35)), TrangThai=1),
    ]),

    # ======================= phiên khám =======================
    # Phiên khám dùng các trạng thái 0/1/2 theo dữ liệu của Hùng.
    # TrangThai: 0 = chờ khám, 1 = đang khám, 2 = hoàn thành (theo dữ liệu của Hùng).
    ("PhienKham", [
        dict(MaPhienKham="PK001", MaBenhNhan="BN001", MaBacSi="BS001", MaTiepTan="TT001", MaLichHen="LH001",
             ThoiGianBatDau=at(D1, time(8, 40)), ThoiGianKetThuc=at(D1, time(9, 5)), TrangThai=2),
        dict(MaPhienKham="PK002", MaBenhNhan="BN002", MaBacSi="BS002", MaTiepTan="TT001", MaLichHen="LH002",
             ThoiGianBatDau=at(D2, time(9, 10)), ThoiGianKetThuc=at(D2, time(9, 35)), TrangThai=2),
        dict(MaPhienKham="PK003", MaBenhNhan="BN003", MaBacSi="BS003", MaTiepTan="TT002", MaLichHen="LH003",
             ThoiGianBatDau=at(D3, time(14, 5)), ThoiGianKetThuc=at(D3, time(14, 30)), TrangThai=1),
        dict(MaPhienKham="PK004", MaBenhNhan="BN004", MaBacSi="BS004", MaTiepTan="TT002", MaLichHen="LH004",
             ThoiGianBatDau=at(D4, time(9, 20)), ThoiGianKetThuc=at(D4, time(9, 45)), TrangThai=1),
        dict(MaPhienKham="PK005", MaBenhNhan="BN005", MaBacSi="BS005", MaTiepTan="TT002", MaLichHen="LH005",
             ThoiGianBatDau=at(D5, time(14, 35)), ThoiGianKetThuc=at(D5, time(15, 0)), TrangThai=0),
        *HISTORICAL_VISITS,
    ]),
    # CanNang (kg) / ChieuCao (cm) trong model là chuỗi (Django tự đổi số -> chữ).
    ("PhieuTuKhai", [
        dict(MaPhieuTuKhai="PTK001", MaPhienKham="PK001", TrieuChung="Chóng mặt nhẹ, đau đầu buổi sáng", CanNang=68, ChieuCao=170, DiUng="Không", ThuocDangSuDung="Amlodipine 5mg", ThoiGianKhai=at(D1, time(8, 15)), TrangThaiXacNhan=1),
        dict(MaPhieuTuKhai="PTK002", MaPhienKham="PK002", TrieuChung="Nghẹt mũi, chảy dịch mũi đặc, đau vùng trán; nặng hơn về đêm", CanNang=60, ChieuCao=165, DiUng="Không", ThuocDangSuDung="Không", ThoiGianKhai=at(D2, time(8, 45)), TrangThaiXacNhan=1),
        dict(MaPhieuTuKhai="PTK003", MaPhienKham="PK003", TrieuChung="Đau âm ỉ thượng vị, ợ hơi", CanNang=75, ChieuCao=175, DiUng="Penicillin", ThuocDangSuDung="Không", ThoiGianKhai=at(D3, time(13, 50)), TrangThaiXacNhan=1),
        dict(MaPhieuTuKhai="PTK004", MaPhienKham="PK004", TrieuChung="Nổi mẩn đỏ, ngứa nhiều ở tay và lưng sau bữa ăn tối", CanNang=55, ChieuCao=160, DiUng="Hải sản", ThuocDangSuDung="Loratadine 10mg", ThoiGianKhai=at(D4, time(9, 0)), TrangThaiXacNhan=1),
        dict(MaPhieuTuKhai="PTK005", MaPhienKham="PK005", TrieuChung="Ho khan, sốt 37.8 độ, biếng ăn 2 ngày; mẹ (Nguyễn Thị Lan) khai thay cho bé", CanNang=22, ChieuCao=120, DiUng="Không", ThuocDangSuDung="Paracetamol 250mg", ThoiGianKhai=at(D5, time(14, 15)), TrangThaiXacNhan=1),
        *HISTORICAL_INTAKES,
    ]),
    # Chỉ điều dưỡng (NV001-NV003, mã MaDieuDuong) đo sinh hiệu. NV002 là điều dưỡng trưởng nên nhận các ca không
    # thuộc Tim mạch / Nhi. BMI tính từ cân nặng và chiều cao đo được nên luôn khớp.
    ("SinhHieu", [
        dict(MaSinhHieu="SH001", MaPhienKham="PK001", MaDieuDuong="DD001", HuyetApTamThu=135, HuyetApTamTruong=88, NhipTim=78, NhietDo=36.8, SpO2=98, CanNang=67.5, ChieuCao=170, BMI=bmi(67.5, 170), ThoiGianDo=at(D1, time(8, 30))),
        dict(MaSinhHieu="SH002", MaPhienKham="PK002", MaDieuDuong="DD002", HuyetApTamThu=118, HuyetApTamTruong=76, NhipTim=72, NhietDo=37.3, SpO2=99, CanNang=59.5, ChieuCao=165, BMI=bmi(59.5, 165), ThoiGianDo=at(D2, time(9, 0))),
        dict(MaSinhHieu="SH003", MaPhienKham="PK003", MaDieuDuong="DD002", HuyetApTamThu=125, HuyetApTamTruong=80, NhipTim=80, NhietDo=36.7, SpO2=98, CanNang=75, ChieuCao=175, BMI=bmi(75, 175), ThoiGianDo=at(D3, time(14, 0))),
        dict(MaSinhHieu="SH004", MaPhienKham="PK004", MaDieuDuong="DD002", HuyetApTamThu=110, HuyetApTamTruong=70, NhipTim=75, NhietDo=36.9, SpO2=99, CanNang=55, ChieuCao=160, BMI=bmi(55, 160), ThoiGianDo=at(D4, time(9, 10))),
        dict(MaSinhHieu="SH005", MaPhienKham="PK005", MaDieuDuong="DD003", HuyetApTamThu=95, HuyetApTamTruong=60, NhipTim=104, NhietDo=37.8, SpO2=97, CanNang=21.8, ChieuCao=120, BMI=bmi(21.8, 120), ThoiGianDo=at(D5, time(14, 25))),
        *HISTORICAL_VITALS,
    ]),
    ("KetQuaKham", [
        dict(MaKetQua="KQ001", MaPhienKham="PK001", KetQuaKham="Huyết áp chưa đạt mục tiêu (135/88), tim đều, phổi trong", ChanDoan="Tăng huyết áp độ 1, đang điều trị", HuongDieuTri="Duy trì thuốc hạ áp, giảm muối", LoiDan="Đo huyết áp tại nhà mỗi sáng, tái khám sau 1 tháng", NgayLap=at(D1, time(9, 5))),
        dict(MaKetQua="KQ002", MaPhienKham="PK002", KetQuaKham="Niêm mạc mũi phù nề, có dịch mủ khe giữa", ChanDoan="Viêm xoang cấp trên nền mạn", HuongDieuTri="Kháng sinh 7 ngày, xịt mũi corticoid", LoiDan="Rửa mũi nước muối sinh lý, tránh khói bụi; tái khám nếu không đỡ sau 7 ngày", NgayLap=at(D2, time(9, 35))),
        dict(MaKetQua="KQ003", MaPhienKham="PK003", KetQuaKham="Ấn đau nhẹ vùng thượng vị, bụng mềm", ChanDoan="Viêm dạ dày", HuongDieuTri="Thuốc giảm tiết acid, bảo vệ niêm mạc; xét nghiệm lại HP nếu triệu chứng kéo dài", LoiDan="Ăn đúng giờ, tránh rượu bia và đồ cay; báo bác sĩ về dị ứng penicillin khi dùng kháng sinh; hẹn tái khám sau 2 tuần", NgayLap=at(D3, time(14, 30))),
        dict(MaKetQua="KQ004", MaPhienKham="PK004", KetQuaKham="Dát đỏ nổi gờ, phân bố rải rác thân mình", ChanDoan="Mề đay cấp", HuongDieuTri="Kháng histamin 7 ngày", LoiDan="Tránh hải sản, tái khám nếu khó thở hoặc sưng môi", NgayLap=at(D4, time(9, 45))),
        dict(MaKetQua="KQ005", MaPhienKham="PK005", KetQuaKham="Họng đỏ, amidan sưng nhẹ, phổi thông khí tốt", ChanDoan="Viêm họng cấp", HuongDieuTri="Hạ sốt, súc họng, theo dõi tại nhà", LoiDan="Cho bé uống nhiều nước, tái khám nếu sốt trên 38.5 độ", NgayLap=at(D5, time(15, 0))),
        *HISTORICAL_CONCLUSIONS,
    ]),

    # ======================= nhật ký hệ thống =======================
    # MaTaiKhoan là mã tài khoản của quản trị viên, nhân sự hoặc bệnh nhân.
    # Mã tài khoản được kiểm tra tồn tại ở một trong ba bảng tài khoản.
    ("NhatKyHeThong", [
        dict(MaNhatKy="NK001", MaTaiKhoan="AD001", HanhDong="ADMIN:LOGIN", ThoiGian=ago(1)),
        dict(MaNhatKy="NK002", MaTaiKhoan="AD002", HanhDong="ADMIN:CREATE_STAFF_ACCOUNT", ThoiGian=ago(90)),
        dict(MaNhatKy="NK003", MaTaiKhoan="NS001", HanhDong="STAFF:UPDATE_WORK_SCHEDULE", ThoiGian=at(D1 - timedelta(days=5), time(16, 20))),
        dict(MaNhatKy="NK004", MaTaiKhoan="NS006", HanhDong="STAFF:CREATE_VITALS:PK001", ThoiGian=at(D1, time(8, 30))),
        dict(MaNhatKy="NK005", MaTaiKhoan="TKBN001", HanhDong="PATIENT:CREATE_APPOINTMENT:LH001", ThoiGian=at(D1 - timedelta(days=3), time(20, 15))),
    ]),
]


ADDITIONAL_DEPARTMENTS = [
    ("K006", "Tiết niệu", "Khám và tư vấn bệnh lý đường tiết niệu.", 150000),
    ("K007", "Tiêu hóa - Gan mật", "Khám, tư vấn bệnh lý tiêu hóa, gan và mật.", 150000),
    ("K008", "Tiểu phẫu", "Khám và thực hiện các thủ thuật tiểu phẫu.", 150000),
    ("K009", "Tư vấn tâm lý", "Tham vấn và tư vấn sức khỏe tâm lý.", 500000),
    ("K010", "Thần kinh", "Khám, tư vấn và điều trị bệnh lý thần kinh.", 150000),
    ("K011", "Thần kinh chuyên sâu", "Khám nhóm bệnh thần kinh chuyên sâu.", 300000),
    ("K012", "Thần kinh nhi", "Khám và tư vấn bệnh lý thần kinh trẻ em.", 250000),
    ("K013", "Thận nhân tạo - lọc màng bụng", "Khám và tư vấn chăm sóc người bệnh thận.", 150000),
    ("K014", "Tiêm chủng", "Khám tư vấn và dịch vụ tiêm chủng.", 0),
    ("K015", "Sản khoa - chẩn đoán trước sinh", "Khám thai và tư vấn chẩn đoán trước sinh.", 150000),
    ("K016", "Sơ sinh", "Khám và theo dõi chăm sóc trẻ sơ sinh.", 150000),
    ("K017", "Tâm thần kinh", "Khám, tham vấn và điều trị sức khỏe tâm thần kinh.", 220000),
    ("K018", "Phổi", "Khám và tư vấn các bệnh lý hô hấp, phổi.", 150000),
    ("K019", "Phục hồi chức năng", "Khám và tư vấn phục hồi chức năng.", 150000),
    ("K020", "PK chuyên gia (tổng quát)", "Khám tổng quát với bác sĩ chuyên gia.", 500000),
]

ADDITIONAL_DOCTOR_GROUPS = [
    ("tietnieu", "Tiết niệu", ("Nguyễn Hoàng Long", "Phạm Quốc Khánh")),
    ("tieuhoganmat", "Tiêu hóa - Gan mật", ("Trần Minh Phương", "Lê Hoàng Nam")),
    ("tieuphau", "Tiểu phẫu", ("Lê Quốc Đạt", "Trần Công Danh")),
    ("tamly", "Tư vấn tâm lý", ("Phạm Thu Trang", "Nguyễn Ngọc Trâm")),
    ("thankinh", "Thần kinh", ("Võ Minh Khang", "Trần Quốc Bảo")),
    ("thankinh_sau", "Thần kinh chuyên sâu", ("Đặng Thị Hồng", "Bùi Minh Đức")),
    ("thankinh_nhi", "Thần kinh nhi", ("Nguyễn Thảo Nhi", "Phạm Thị Hạnh")),
    ("than_nhan_tao", "Thận nhân tạo - lọc màng bụng", ("Bùi Văn Thành", "Trần Minh Tài")),
    ("tiemchung", "Tiêm chủng", ("Phan Ngọc Mai", "Lâm Hoàng Phúc")),
    ("sankhoa", "Sản khoa - chẩn đoán trước sinh", ("Lâm Thị Thanh", "Nguyễn Bảo Châu")),
    ("sosinh", "Sơ sinh", ("Trương Bảo Ngọc", "Đặng Minh Quân")),
    ("tamthankinh", "Tâm thần kinh", ("Đỗ Hoàng Vân", "Phạm Anh Tuấn")),
    ("phoi", "Phổi", ("Nguyễn Đức Hiệp", "Trần Văn Huy")),
    ("phuchoi", "Phục hồi chức năng", ("Hoàng Minh Tâm", "Võ Thị Ngân")),
    ("chuyengia", "PK chuyên gia tổng quát", ("Vũ Quang Huy", "Trần Anh Dũng")),
]
ADDITIONAL_DOCTORS = [
    (16 + group_index * 3 + doctor_index - 1, name, f"{username}{doctor_index}", specialty, ("Bác sĩ CKI", "Thạc sĩ")[doctor_index - 1])
    for group_index, (username, specialty, names) in enumerate(ADDITIONAL_DOCTOR_GROUPS)
    for doctor_index, name in enumerate(names, start=1)
]

next(rows for name, rows in DATA if name == "KhoaChuyenKhoa").extend(
    dict(
        MaKhoa=department_id,
        TenKhoa=name,
        MoTa=description,
        GiaDichVu=price,
        TrangThai=1,
    )
    for department_id, name, description, price in ADDITIONAL_DEPARTMENTS
)
next(rows for name, rows in DATA if name == "TaiKhoanNhanSu").extend(
    dict(
        MaTaiKhoan=f"NS{doctor_number + 5:03d}",
        TenDangNhap=f"bs_{username}",
        MatKhau="Pass@123",
        MaVaiTro="BS",
        TrangThai=1,
    )
    for doctor_number, _, username, _, _ in ADDITIONAL_DOCTORS
)
next(rows for name, rows in DATA if name == "BacSi").extend(
    dict(
        MaBacSi=f"BS{doctor_number:03d}",
        MaTaiKhoan=f"NS{doctor_number + 5:03d}",
        MaKhoa=ADDITIONAL_DEPARTMENTS[(doctor_number - 16) // 3][0],
        HoTen=name,
        Email=f"{username}@bvdemo.vn",
        SoDienThoai=f"09345678{doctor_number + 4:02d}",
        ChuyenMon=specialty,
        HocVi=degree,
        SoChungChi=f"001{doctor_number + 284:03d}/HCM-CCHN",
        NgayVaoLam=date(2020 + (doctor_number - 15) % 5, 1 + (doctor_number - 15) % 12, 1 + (doctor_number - 15) % 27),
        Hinh=f"doctors/bs{doctor_number:03d}.jpg",
    )
    for doctor_number, name, username, specialty, degree in ADDITIONAL_DOCTORS
)


def username_name_parts(full_name):
    normalized_name = unicodedata.normalize(
        "NFKD", full_name.replace("Đ", "D").replace("đ", "d")
    )
    ascii_name = "".join(
        character.lower()
        for character in normalized_name
        if not unicodedata.combining(character)
    )
    return ["".join(character for character in part if character.isalnum()) for part in ascii_name.split()]


def assign_staff_usernames():
    doctor_rows = next(rows for name, rows in DATA if name == "BacSi")
    nurse_rows = next(rows for name, rows in DATA if name == "DieuDuong")
    receptionist_rows = next(rows for name, rows in DATA if name == "TiepTan")
    staff_rows = next(rows for name, rows in DATA if name == "TaiKhoanNhanSu")
    staff_by_id = {row["MaTaiKhoan"]: row for row in staff_rows}
    profiles = {
        row["MaTaiKhoan"]: ("bs", row["HoTen"])
        for row in doctor_rows
    }
    profiles.update({
        row["MaTaiKhoan"]: ("dd", row["HoTen"])
        for row in nurse_rows
    })
    profiles.update({
        row["MaTaiKhoan"]: ("tt", row["HoTen"])
        for row in receptionist_rows
    })
    used_usernames = {
        row["TenDangNhap"].casefold()
        for row in staff_rows
        if row["MaTaiKhoan"] not in profiles
    }

    for account_id, (prefix, full_name) in profiles.items():
        name = "".join(username_name_parts(full_name))
        username = f"{prefix}_{name}"
        if len(username) > 20 or username.casefold() in used_usernames:
            account_suffix = f"_{account_id.lower()}"
            name_limit = 20 - len(prefix) - 1 - len(account_suffix)
            username = f"{prefix}_{name[:name_limit]}{account_suffix}"
        suffix = 2
        while username.casefold() in used_usernames:
            numeric_suffix = f"_{suffix}"
            name_limit = 20 - len(prefix) - 1 - len(numeric_suffix)
            username = f"{prefix}_{name[:name_limit]}{numeric_suffix}"
            suffix += 1
        staff_by_id[account_id]["TenDangNhap"] = username
        used_usernames.add(username.casefold())


assign_staff_usernames()

ADDITIONAL_PATIENTS = [
    ("TKBN016", "bn_phuong", "Nguyễn Thị Phương", date(1990, 5, 17), 1, "079190000016", "0987000016"),
    ("TKBN017", "bn_khoa", "Trần Đăng Khoa", date(1987, 8, 24), 0, "079087000017", "0987000017"),
    ("TKBN018", "bn_huong", "Phạm Thu Hương", date(1995, 2, 11), 1, "079195000018", "0987000018"),
    ("TKBN019", "bn_tuan", "Lê Minh Tuấn", date(1992, 9, 3), 0, "079092000019", "0987000019"),
    ("TKBN020", "bn_bhs_linh", "Võ Ngọc Linh", date(2001, 12, 6), 1, "079301000020", "0987000020"),
]
next(rows for name, rows in DATA if name == "TaiKhoanBenhNhan").extend(
    dict(MaTaiKhoan=account_id, TenDangNhap=username, MatKhau="Bn@12345", TrangThai=1, NgayTao=ago(18 - index))
    for index, (account_id, username, *_rest) in enumerate(ADDITIONAL_PATIENTS)
)
next(rows for name, rows in DATA if name == "BenhNhan").extend(
    dict(
        MaBenhNhan=f"BN{patient_number + 15:03d}",
        MaTaiKhoan=account_id,
        HoTen=name,
        NgaySinh=birth_date,
        GioiTinh=gender,
        CCCD=cccd,
        SoDienThoai=phone,
        DiaChi=f"{patient_number + 10} Nguyễn Văn Cừ, TP.HCM",
        Email=f"{username}@gmail.com",
        NgayTao=ago(18 - patient_number),
    )
    for patient_number, (account_id, username, name, birth_date, gender, cccd, phone) in enumerate(ADDITIONAL_PATIENTS, start=1)
)

RETIRED_DOCTOR_IDS = {
    *(f"BS{number:03d}" for number in (7, 9, 11, 13, 15)),
    *(f"BS{number:03d}" for number in range(18, 61, 3)),
}

additional_schedules = next(rows for name, rows in DATA if name == "LichLamViec")
schedule_weekdays = (2, 3, 4, 5, 6, 7)
for additional_doctor_index, (doctor_number, *_doctor_data) in enumerate(ADDITIONAL_DOCTORS):
    for shift_index in range(3):
        is_morning = (additional_doctor_index + shift_index) % 2 == 0
        additional_schedules.append(dict(
            MaLichLamViec=f"LLV{46 + (doctor_number - 16) * 3 + shift_index:03d}",
            MaBacSi=f"BS{doctor_number:03d}",
            Thu=schedule_weekdays[(additional_doctor_index + shift_index * 2) % len(schedule_weekdays)],
            GioBatDau=time(8, 0) if is_morning else time(13, 30),
            GioKetThuc=time(12, 0) if is_morning else time(16, 30),
            GhiChu="Ca sáng" if is_morning else "Ca chiều",
            TrangThai=1,
        ))

active_doctor_ids = sorted(
    row["MaBacSi"]
    for row in next(rows for name, rows in DATA if name == "BacSi")
    if row["MaBacSi"] not in RETIRED_DOCTOR_IDS
)
schedules_by_doctor = defaultdict(list)
for schedule in additional_schedules:
    if schedule["MaBacSi"] in active_doctor_ids:
        schedules_by_doctor[schedule["MaBacSi"]].append(schedule)

weekday_assignments = defaultdict(list)
saturday_doctors = []
for doctor_index, doctor_id in enumerate(active_doctor_ids):
    works_saturday = doctor_index % 4 == 0
    weekday_shift_count = 2 if works_saturday else 3
    for shift_index in range(weekday_shift_count):
        weekday = 2 + ((doctor_index + shift_index * 2) % 5)
        weekday_assignments[weekday].append((doctor_index, doctor_id))
    if works_saturday:
        saturday_doctors.append(doctor_id)

weekly_assignments = defaultdict(list)
for weekday, doctors_for_day in weekday_assignments.items():
    for assignment_index, (_, doctor_id) in enumerate(sorted(doctors_for_day)):
        weekly_assignments[doctor_id].append((weekday, assignment_index % 2 == 0))
for doctor_id in saturday_doctors:
    weekly_assignments[doctor_id].append((7, True))

for doctor_id in active_doctor_ids:
    doctor_schedules = sorted(
        schedules_by_doctor[doctor_id], key=lambda row: row["MaLichLamViec"]
    )
    assignments = sorted(weekly_assignments[doctor_id])
    for schedule, (weekday, is_morning) in zip(doctor_schedules, assignments):
        schedule.update(
            Thu=weekday,
            GioBatDau=time(8, 0) if is_morning else time(13, 30),
            GioKetThuc=time(12, 0) if is_morning else time(16, 30),
            GhiChu="Ca sáng" if is_morning else "Ca chiều",
        )

SLOT_SEED_ROWS = []
schedule_rows = next(rows for name, rows in DATA if name == "LichLamViec")
seed_start, seed_end = booking_window(_today)
for schedule in schedule_rows:
    for visit_date, slot_start, slot_end in iter_slot_ranges(
        schedule["Thu"],
        schedule["GioBatDau"],
        schedule["GioKetThuc"],
        seed_start,
        seed_end,
    ):
        SLOT_SEED_ROWS.append(dict(
            MaKhungGio=make_slot_id(schedule["MaBacSi"], visit_date, slot_start),
            MaBacSi=schedule["MaBacSi"],
            NgayKham=visit_date,
            GioBatDau=slot_start,
            GioKetThuc=slot_end,
            SoLuotToiDa=SLOT_CAPACITY,
            SoLuotDaDat=0,
            TrangThai=1,
        ))

HISTORICAL_SAMPLE_SLOT_ROWS = []
historical_slot_details = [
    ("BS001", D1, time(8, 0)),
    ("BS002", D2, time(9, 0)),
    ("BS003", D3, time(13, 30)),
    ("BS004", D4, time(9, 0)),
    ("BS005", D5, time(14, 30)),
]
historical_slot_details.extend(HISTORICAL_SLOT_DETAILS)
for doctor_id, visit_date, slot_start in historical_slot_details:
    if seed_start <= visit_date <= seed_end:
        continue
    HISTORICAL_SAMPLE_SLOT_ROWS.append(dict(
        MaKhungGio=make_slot_id(doctor_id, visit_date, slot_start),
        MaBacSi=doctor_id,
        NgayKham=visit_date,
        GioBatDau=slot_start,
        GioKetThuc=(datetime.combine(visit_date, slot_start) + SLOT_DURATION).time(),
        SoLuotToiDa=SLOT_CAPACITY,
        SoLuotDaDat=1,
        TrangThai=0,
    ))

DATA.insert(
    next(index for index, (name, _) in enumerate(DATA) if name == "LichHen"),
    ("KhungGio", SLOT_SEED_ROWS + HISTORICAL_SAMPLE_SLOT_ROWS),
)

schedule_by_doctor = {}
for schedule in schedule_rows:
    schedule_by_doctor.setdefault(schedule["MaBacSi"], schedule)

PENDING_APPOINTMENT_ROWS = []
today = date.today()
patient_ids = [row["MaBenhNhan"] for row in next(rows for name, rows in DATA if name == "BenhNhan")]
for doctor_id, schedule in sorted(schedule_by_doctor.items()):
    doctor_number = int(doctor_id[2:])
    days_ahead = (weekday_index(schedule["Thu"]) - today.weekday()) % 7 or 7
    visit_date = today + timedelta(days=days_ahead)
    slot = next(
        row for row in SLOT_SEED_ROWS
        if row["MaBacSi"] == doctor_id
        and row["NgayKham"] == visit_date
        and schedule["GioBatDau"] <= row["GioBatDau"]
        and row["GioKetThuc"] <= schedule["GioKetThuc"]
    )
    PENDING_APPOINTMENT_ROWS.append(dict(
        MaLichHen=(
            f"LH{doctor_number + 5:03d}" if doctor_number <= 15 else f"LHNEW{doctor_number:03d}"
        ),
        MaBenhNhan=patient_ids[(doctor_number - 1) % len(patient_ids)],
        MaKhungGio=slot["MaKhungGio"],
        ThoiGianDat=at(today - timedelta(days=1 + doctor_number % 5), time(18, 0)),
        ThoiGianKham=None,
        TrangThai=0,
    ))

next(rows for name, rows in DATA if name == "LichHen").extend(PENDING_APPOINTMENT_ROWS)
next(rows for name, rows in DATA if name == "LichHen").extend(HISTORICAL_APPOINTMENT_ROWS)

appointment_rows = next(rows for name, rows in DATA if name == "LichHen")
bookings_per_slot = {}
for booking in appointment_rows:
    if booking["TrangThai"] in (0, 1) and booking.get("MaKhungGio"):
        bookings_per_slot[booking["MaKhungGio"]] = bookings_per_slot.get(booking["MaKhungGio"], 0) + 1
for slot in SLOT_SEED_ROWS + HISTORICAL_SAMPLE_SLOT_ROWS:
    slot["SoLuotDaDat"] = bookings_per_slot.get(slot["MaKhungGio"], 0)


# ============================== đối chiếu với models thật ==============================
def get_model(name):
    return next((m for m in apps.get_models() if m.__name__ == name), None)


def seed_slot_rows(slot_model, rows):
    current_month = timezone.localdate().replace(day=1)
    grouped_by_month = defaultdict(list)
    created_count = 0
    for row in rows:
        values = dict(row)
        slot_id = values.pop("MaKhungGio")
        if "MaBacSi" in values:
            values["MaBacSi_id"] = values.pop("MaBacSi")
        if values["NgayKham"] < current_month:
            _, created = slot_model.objects.get_or_create(
                MaKhungGio=slot_id,
                defaults=values,
            )
            created_count += int(created)
        else:
            month_start = values["NgayKham"].replace(day=1)
            grouped_by_month[month_start].append((slot_id, values))

    for month_start, month_rows in grouped_by_month.items():
        month_end = add_months(month_start, 1) - timedelta(days=1)
        if slot_model.objects.filter(NgayKham__range=(month_start, month_end)).exists():
            continue

        for slot_id, values in month_rows:
            _, created = slot_model.objects.get_or_create(
                MaKhungGio=slot_id,
                defaults=values,
            )
            created_count += int(created)

    return created_count


def find_field(model, key):
    """Tìm field theo tên (chấp nhận cả dạng 'TenField_id' của khoá ngoại; có cả ManyToMany)."""
    for name in (key, key[:-3] if key.endswith("_id") else None):
        if not name:
            continue
        try:
            field = model._meta.get_field(name)
        except FieldDoesNotExist:
            continue
        if field.concrete or isinstance(field, models.ManyToManyField):
            return field
    return None


def code_exists(target, code, codes):
    return code in codes.get(target, ()) or target._default_manager.filter(pk=code).exists()


def check_value(field, val, codes):
    """Trả về mô tả lỗi nếu giá trị không hợp lệ với field, ngược lại trả về None."""
    if val is None:
        return None if field.null else "giá trị rỗng (None) nhưng field không cho phép null"
    if isinstance(field, models.ManyToManyField):
        target = field.related_model
        bad = [c for c in as_list(val) if not code_exists(target, c, codes)]
        if bad:
            return f"mã {bad} không có trong {target.__name__} (sai mã, hoặc bảng cha chưa có dữ liệu)"
        return None
    if field.is_relation:
        target = field.related_model
        if code_exists(target, val, codes):
            return None
        return f"mã '{val}' không có trong {target.__name__} (sai mã, hoặc bảng cha chưa có dữ liệu)"
    try:
        field.to_python(val)
    except (ValidationError, ValueError, TypeError):
        return f"giá trị {val!r} không hợp lệ với kiểu {field.__class__.__name__}"
    if isinstance(val, str) and field.max_length and len(val) > field.max_length:
        return f"dài {len(val)} ký tự, vượt max_length={field.max_length}"
    return None


def as_list(val):
    return [val] if isinstance(val, str) else list(val)


# Chỉ khai báo các cột lưu mã dạng CharField, không phải khoá ngoại thật.
# MaTaiKhoan ở BacSi/DieuDuong/TiepTan hiện là OneToOneField nên được Django kiểm tra trực tiếp.
SOFT_REFS = {
    ("PhienKham", "MaLichHen"): "LichHen",
}
MULTI_SOFT_REFS = {
    ("NhatKyHeThong", "MaTaiKhoan"): ("TaiKhoanQuanTri", "TaiKhoanNhanSu", "TaiKhoanBenhNhan"),
}


def build_plan():
    """Đối chiếu DATA với model thật. Trả về (plan, errors, warns) để báo hết một lượt."""
    errors, warns, plan = [], {}, []
    found = {name: get_model(name) for name, _ in DATA}

    # Các mã có trong DATA của từng model, để kiểm tra khoá ngoại trước khi ghi.
    codes = {m: {r.get(m._meta.pk.name) for r in rows} for name, rows in DATA if (m := found[name])}

    for name, rows in DATA:
        model = found[name]
        if model is None:
            errors.append(f"{name}: không tìm thấy model (app đã có trong INSTALLED_APPS và đã migrate chưa?)")
            continue
        pk = model._meta.pk.name
        all_names = [f.name for f in model._meta.concrete_fields] + [f.name for f in model._meta.many_to_many]
        items = []
        for row in rows:
            if pk not in row:
                errors.append(f"{name}: có dòng thiếu khoá chính '{pk}'")
                continue
            label = f"{name} {row[pk]}"
            values, auto, m2m = {}, {}, {}
            for key, val in row.items():
                field = find_field(model, key)
                if field is None:
                    close = difflib.get_close_matches(key, all_names, n=1)
                    hint = f" (có phải '{close[0]}'?)" if close else ""
                    warns[(name, key)] = f"{name}: model không có field '{key}'{hint} -> bỏ qua field này"
                    continue
                problem = check_value(field, val, codes)
                if problem:
                    errors.append(f"{label}.{field.name}: {problem}")
                soft = SOFT_REFS.get((name, field.name))
                if soft and val not in codes.get(found.get(soft), ()):
                    errors.append(f"{label}.{field.name}: mã '{val}' không có trong {soft} (cột này không phải khoá ngoại thật)")
                soft_targets = MULTI_SOFT_REFS.get((name, field.name), ())
                if soft_targets and not any(val in codes.get(found.get(target), ()) for target in soft_targets):
                    errors.append(
                        f"{label}.{field.name}: mã tài khoản '{val}' không tồn tại trong "
                        f"TaiKhoanQuanTri, TaiKhoanNhanSu hoặc TaiKhoanBenhNhan"
                    )
                if isinstance(field, models.ManyToManyField):
                    m2m[field.name] = as_list(val)  # ghi sau khi bản ghi đã tồn tại
                    continue
                if field.primary_key:
                    continue
                values[field.attname] = val  # khoá ngoại -> TenField_id
                if getattr(field, "auto_now", False) or getattr(field, "auto_now_add", False):
                    auto[field.attname] = val  # sẽ bị Django ghi đè khi save() -> ghi lại bằng update()
            items.append((row[pk], values, auto, m2m))
        plan.append((name, model, pk, items))

    doctor_rows = next(rows for name, rows in DATA if name == "BacSi")
    schedule_rows = next(rows for name, rows in DATA if name == "LichLamViec")
    active_doctors = {
        row["MaBacSi"] for row in doctor_rows
        if row["MaBacSi"] not in RETIRED_DOCTOR_IDS
    }
    active_schedules = [
        row for row in schedule_rows
        if row.get("TrangThai", 1) == 1 and row["MaBacSi"] in active_doctors
    ]
    scheduled_doctors = {row["MaBacSi"] for row in active_schedules}
    for doctor_id in sorted(active_doctors - scheduled_doctors):
        errors.append(f"LichLamViec: bác sĩ đang hoạt động {doctor_id} chưa có lịch làm việc")
    for doctor_id in sorted(active_doctors):
        doctor_schedules = [row for row in active_schedules if row["MaBacSi"] == doctor_id]
        if len(doctor_schedules) != 3:
            errors.append(f"LichLamViec: bác sĩ {doctor_id} cần có đúng 3 lịch tuần")
        if len({row["Thu"] for row in doctor_schedules}) != len(doctor_schedules):
            errors.append(f"LichLamViec: bác sĩ {doctor_id} có nhiều ca trùng ngày")

    coverage = {
        (row["Thu"], "sáng" if row["GioBatDau"] < time(12, 0) else "chiều")
        for row in active_schedules
    }
    required_shifts = {
        (weekday, shift)
        for weekday in range(2, 7)
        for shift in ("sáng", "chiều")
    } | {(7, "sáng")}
    for weekday, shift in sorted(required_shifts):
        if (weekday, shift) not in coverage:
            errors.append(f"LichLamViec: không có bác sĩ cho {WEEKDAY_LABELS[weekday]}, ca {shift}")
    for row in active_schedules:
        shift = "sáng" if row["GioBatDau"] < time(12, 0) else "chiều"
        if row["Thu"] == 1 or (row["Thu"] == 7 and shift == "chiều"):
            errors.append(f"LichLamViec: lịch {row['MaLichLamViec']} nằm ngoài phạm vi thứ Hai đến sáng thứ Bảy")

    return plan, errors, warns


# ============================== ghi / xoá ==============================
def seed():
    plan, errors, warns = build_plan()
    for msg in warns.values():
        print(f"CẢNH BÁO  {msg}")
    if errors:
        print(f"\nDỪNG: có {len(errors)} chỗ dữ liệu mẫu không khớp với models (chưa ghi gì vào DB):")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)

    with transaction.atomic():
        for name, model, pk, items in plan:
            if name == "KhungGio":
                slot_rows = [{pk: pk_value, **values} for pk_value, values, _, _ in items]
                created = seed_slot_rows(model, slot_rows)
                print(f"OK  {name:<18} {created} khung giờ mới; khung giờ đã có được giữ nguyên")
                continue

            for pk_value, values, auto, m2m in items:
                if "MatKhau" in values:
                    raw_password = values["MatKhau"]
                    try:
                        identify_hasher(raw_password)
                    except ValueError:
                        existing = model.objects.filter(pk=pk_value).only("MatKhau").first()
                        if existing and check_password(raw_password, existing.MatKhau):
                            values["MatKhau"] = existing.MatKhau
                        else:
                            values["MatKhau"] = make_password(raw_password)
                obj, _ = model.objects.update_or_create(**{pk: pk_value}, defaults=values)
                if auto:
                    model.objects.filter(pk=pk_value).update(**auto)
                for field_name, ids in m2m.items():
                    getattr(obj, field_name).set(ids)
            print(f"OK  {name:<18} {len(items)} bản ghi")
        refresh_slot_booking_counts()
    print("Tạo dữ liệu mẫu xong.")


def refresh_slot_booking_counts():
    doctor_model = get_model("BacSi")
    retired_account_ids = doctor_model.objects.filter(
        pk__in=RETIRED_DOCTOR_IDS
    ).values_list("MaTaiKhoan_id", flat=True)
    get_model("TaiKhoanNhanSu").objects.filter(pk__in=retired_account_ids).update(TrangThai=0)
    get_model("LichLamViec").objects.filter(MaBacSi_id__in=RETIRED_DOCTOR_IDS).update(TrangThai=0)
    get_model("KhungGio").objects.filter(MaBacSi_id__in=RETIRED_DOCTOR_IDS).update(TrangThai=0)
    get_model("LichHen").objects.filter(
        MaKhungGio__MaBacSi_id__in=RETIRED_DOCTOR_IDS,
        TrangThai=0,
    ).update(TrangThai=2)

    slot_model = get_model("KhungGio")
    slots = list(slot_model.objects.annotate(
        booking_count=Count("LichHen", filter=Q(LichHen__TrangThai__in=(0, 1)))
    ))
    for slot in slots:
        slot.SoLuotDaDat = slot.booking_count
    slot_model.objects.bulk_update(slots, ("SoLuotDaDat",), batch_size=1000)
    window_start, _ = booking_window(timezone.localdate())
    cleanup_expired_slots(window_start)


def seed_schedules():
    """Tạo/cập nhật khoa, bác sĩ, lịch và chỉ tạo KhungGio còn thiếu."""
    schedule_model = get_model("LichLamViec")
    doctor_model = get_model("BacSi")
    slot_model = get_model("KhungGio")
    department_model = get_model("KhoaChuyenKhoa")
    staff_model = get_model("TaiKhoanNhanSu")
    role_model = get_model("VaiTro")
    if any(model is None for model in (schedule_model, doctor_model, slot_model, department_model, staff_model, role_model)):
        sys.exit("Không tìm thấy model lịch, khung giờ hoặc tài khoản bác sĩ. Hãy kiểm tra migrations và INSTALLED_APPS.")

    schedule_rows = next(rows for name, rows in DATA if name == "LichLamViec")
    doctors_by_id = {row["MaBacSi"]: row for row in next(rows for name, rows in DATA if name == "BacSi")}
    staff_by_id = {row["MaTaiKhoan"]: row for row in next(rows for name, rows in DATA if name == "TaiKhoanNhanSu")}
    department_rows = next(rows for name, rows in DATA if name == "KhoaChuyenKhoa")

    with transaction.atomic():
        for row in department_rows:
            department_model.objects.get_or_create(
                MaKhoa=row["MaKhoa"],
                defaults={
                    "TenKhoa": row["TenKhoa"],
                    "MoTa": row["MoTa"],
                    "GiaDichVu": row["GiaDichVu"],
                    "TrangThai": row["TrangThai"],
                },
            )

        for doctor_id in sorted({row["MaBacSi"] for row in schedule_rows}):
            doctor = doctors_by_id[doctor_id]
            staff = staff_by_id[doctor["MaTaiKhoan"]]
            if not role_model.objects.filter(pk="BS").exists():
                sys.exit("Chưa có vai trò bác sĩ BS. Hãy chạy 'python seed_data.py' để tạo dữ liệu nền trước.")
            account, _ = staff_model.objects.get_or_create(
                MaTaiKhoan=doctor["MaTaiKhoan"],
                defaults={
                    "TenDangNhap": staff["TenDangNhap"],
                    "MatKhau": make_password(staff["MatKhau"]),
                    "MaVaiTro_id": "BS",
                    "TrangThai": staff["TrangThai"],
                },
            )
            if account.MaVaiTro_id != "BS":
                sys.exit(f"Tài khoản {account.pk} đã tồn tại nhưng không có vai trò bác sĩ.")
            if account.TenDangNhap != staff["TenDangNhap"]:
                account.TenDangNhap = staff["TenDangNhap"]
                account.save(update_fields=["TenDangNhap"])
            if doctor_model.objects.filter(pk=doctor_id).exists():
                continue
            doctor_model.objects.create(
                MaBacSi=doctor_id,
                MaTaiKhoan_id=account.pk,
                MaKhoa_id=doctor["MaKhoa"],
                HoTen=doctor["HoTen"],
                Email=doctor["Email"],
                SoDienThoai=doctor["SoDienThoai"],
                ChuyenMon=doctor["ChuyenMon"],
                HocVi=doctor["HocVi"],
                SoChungChi=doctor["SoChungChi"],
                Hinh=doctor["Hinh"],
            )

        missing_doctors = sorted({
            row["MaBacSi"]
            for row in schedule_rows
            if not doctor_model.objects.filter(pk=row["MaBacSi"]).exists()
        })
        if missing_doctors:
            sys.exit("Chưa tìm thấy bác sĩ " + ", ".join(missing_doctors) + ".")

        for row in schedule_rows:
            schedule_id = row["MaLichLamViec"]
            defaults = {
                "MaBacSi_id": row["MaBacSi"],
                "Thu": row["Thu"],
                "GioBatDau": row["GioBatDau"],
                "GioKetThuc": row["GioKetThuc"],
                "GhiChu": row["GhiChu"],
                "TrangThai": row["TrangThai"],
            }
            schedule_model.objects.update_or_create(
                MaLichLamViec=schedule_id,
                defaults=defaults,
            )
            print(f"OK  LichLamViec       {schedule_id} · {row['MaBacSi']} · {WEEKDAY_LABELS[row['Thu']]}")

        created_slots = seed_slot_rows(slot_model, SLOT_SEED_ROWS)
        refresh_slot_booking_counts()
    print(f"Đã tạo/cập nhật {len(schedule_rows)} ca và tạo mới {created_slots} khung giờ mẫu.")


@transaction.atomic
def clear():
    # Xoá theo thứ tự ngược lại vì các khoá ngoại dùng on_delete=PROTECT
    for name, rows in reversed(DATA):
        model = get_model(name)
        if model is None:
            print(f"Bỏ qua {name}: không tìm thấy model")
            continue
        pk = model._meta.pk.name
        deleted, _ = model.objects.filter(**{f"{pk}__in": [r[pk] for r in rows]}).delete()
        print(f"Đã xoá {deleted:>2} bản ghi  {name}")
    print("Xoá dữ liệu mẫu xong.")


def main(argv=None):
    """Run the cross-app seed workflow with command-line options."""
    parser = argparse.ArgumentParser(description="Tạo dữ liệu mẫu hoặc chỉ tạo lịch bác sĩ.")
    parser.add_argument("--clear", action="store_true", help="Xoá các bản ghi mẫu đã tạo")
    parser.add_argument(
        "--schedules-only",
        action="store_true",
        help="Tạo/cập nhật khoa, bác sĩ, lịch và tạo KhungGio còn thiếu; giữ nguyên bệnh nhân",
    )
    args = parser.parse_args(argv)

    if args.schedules_only and args.clear:
        parser.error("Không dùng --clear cùng --schedules-only.")
    if args.schedules_only:
        seed_schedules()
    elif args.clear:
        clear()
    else:
        seed()


if __name__ == "__main__":
    main()