from datetime import date, time

from django.contrib.auth.hashers import check_password, make_password
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from src.accounts.models import TaiKhoanBenhNhan, TaiKhoanNhanSu, TaiKhoanQuanTri
from src.appointments.models import KhungGio, LichHen, LichLamViec
from src.audit_logs.models import NhatKyHeThong
from src.organization.models import BacSi, KhoaChuyenKhoa, TiepTan, VaiTro
from src.patients.models import BenhNhan


class AdminDashboardApiTests(TestCase):
    def setUp(self):
        self.client = APIClient(enforce_csrf_checks=True)
        self.admin = TaiKhoanQuanTri.objects.create(
            MaTaiKhoan="AD001",
            TenDangNhap="admin-test",
            MatKhau=make_password("admin-password"),
            HoTen="Quản trị thử nghiệm",
            Email="admin@example.test",
            SoDienThoai="0900000000",
            TrangThai=1,
        )
        self.doctor_role = VaiTro.objects.create(MaVaiTro="BS", TenVaiTro="Bác sĩ")
        self.nurse_role = VaiTro.objects.create(MaVaiTro="DD", TenVaiTro="Điều dưỡng")
        self.reception_role = VaiTro.objects.create(MaVaiTro="TT", TenVaiTro="Tiếp tân")
        self.department = KhoaChuyenKhoa.objects.create(
            MaKhoa="KH001",
            TenKhoa="Nội tổng quát",
            MoTa="",
            GiaDichVu=150000,
        )

    def post_with_csrf(self, path, body):
        token = self.client.get("/api/auth/csrf/").data["csrfToken"]
        return self.client.post(path, body, format="json", HTTP_X_CSRFTOKEN=token)

    def patch_with_csrf(self, path, body):
        token = self.client.get("/api/auth/csrf/").data["csrfToken"]
        return self.client.patch(path, body, format="json", HTTP_X_CSRFTOKEN=token)

    def login_admin(self):
        return self.post_with_csrf(
            "/api/TaiKhoanQuanTri/login/",
            {"TenDangNhap": "admin-test", "MatKhau": "admin-password"},
        )

    def make_doctor(self):
        account = TaiKhoanNhanSu.objects.create(
            MaTaiKhoan="NS001",
            TenDangNhap="doctor-test",
            MatKhau=make_password("doctor-password"),
            MaVaiTro=self.doctor_role,
        )
        return BacSi.objects.create(
            MaBacSi="BS001",
            MaTaiKhoan=account,
            MaKhoa=self.department,
            HoTen="Bác sĩ thử nghiệm",
            Email="doctor@example.test",
            SoDienThoai="0900000001",
            ChuyenMon="Nội khoa",
            HocVi="Bác sĩ",
            SoChungChi="CC001",
            Hinh="",
        )

    def test_admin_login_restores_session_and_reads_dashboard_counts(self):
        self.assertEqual(self.client.get("/api/admin/overview/").status_code, status.HTTP_403_FORBIDDEN)

        response = self.login_admin()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn("MatKhau", response.data["item"])
        session = self.client.get("/api/auth/session/")
        self.assertEqual(session.data["userType"], "admin")
        self.assertEqual(session.data["item"]["TenDangNhap"], "admin-test")
        login_log = NhatKyHeThong.objects.get(HanhDong="ADMIN_LOGIN")
        self.assertEqual(login_log.MaTaiKhoan, self.admin.MaTaiKhoan)
        self.assertEqual(self.client.get("/api/admin/overview/").status_code, status.HTTP_200_OK)

    def test_admin_can_create_staff_and_update_everything_except_password(self):
        self.login_admin()
        response = self.post_with_csrf("/api/admin/staff/", {
            "username": "doctor-new",
            "password": "P@ssw0rd123456789012",
            "roleCode": "BS",
            "name": "Bác sĩ mới",
            "email": "new-doctor@example.test",
            "phone": "0900000002",
            "departmentId": self.department.MaKhoa,
            "specialty": "Tim mạch",
            "degree": "Bác sĩ chuyên khoa",
            "license": "CC002",
            "active": True,
        })

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        account = TaiKhoanNhanSu.objects.get(TenDangNhap="doctor-new")
        self.assertTrue(check_password("P@ssw0rd123456789012", account.MatKhau))
        self.assertNotIn("MatKhau", response.data)
        self.assertNotIn("password", response.data)

        original_password = account.MatKhau
        denied_password_update = self.patch_with_csrf(
            f"/api/admin/staff/{account.MaTaiKhoan}/",
            {"password": "changed-password"},
        )
        self.assertEqual(denied_password_update.status_code, status.HTTP_400_BAD_REQUEST)
        denied_model_password_update = self.patch_with_csrf(
            f"/api/admin/staff/{account.MaTaiKhoan}/",
            {"MatKhau": "changed-password"},
        )
        self.assertEqual(denied_model_password_update.status_code, status.HTTP_400_BAD_REQUEST)
        account.refresh_from_db()
        self.assertEqual(account.MatKhau, original_password)

        update = self.patch_with_csrf(
            f"/api/admin/staff/{account.MaTaiKhoan}/",
            {
                "username": "doctor-updated",
                "name": "Bác sĩ đã cập nhật",
                "email": "updated@example.test",
                "specialty": "Nội tổng quát",
                "degree": "Thạc sĩ",
                "license": "CC999",
                "hireDate": "2024-04-04",
                "active": False,
            },
        )
        self.assertEqual(update.status_code, status.HTTP_200_OK, update.data)
        self.assertEqual(update.data["name"], "Bác sĩ đã cập nhật")
        self.assertEqual(update.data["username"], "doctor-updated")
        self.assertEqual(update.data["hireDate"], "2024-04-04")
        self.assertEqual(update.data["specialty"], "Nội tổng quát")
        self.assertFalse(update.data["active"])
        self.assertTrue(check_password("P@ssw0rd123456789012", TaiKhoanNhanSu.objects.get(pk=account.pk).MatKhau))

    def test_admin_staff_creation_rejects_passwords_outside_8_to_20_characters(self):
        self.login_admin()
        data = {
            "username": "invalid-password-staff",
            "roleCode": "TT",
            "name": "Nhân sự thử nghiệm",
            "email": "staff@example.test",
            "active": True,
        }
        for password in ("x" * 7, "x" * 21):
            response = self.post_with_csrf(
                "/api/admin/staff/",
                {**data, "password": password},
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(TaiKhoanNhanSu.objects.filter(TenDangNhap=data["username"]).exists())

    def test_admin_can_only_view_patient_profile_and_change_linked_account_status(self):
        account = TaiKhoanBenhNhan.objects.create(
            MaTaiKhoan="BN001",
            TenDangNhap="patient-test",
            MatKhau=make_password("patient-password"),
        )
        patient = BenhNhan.objects.create(
            MaBenhNhan="PT001",
            MaTaiKhoan=account,
            HoTen="Người bệnh",
            NgaySinh=date(1990, 1, 1),
            GioiTinh=0,
            CCCD="012345678901",
            SoDienThoai="",
            DiaChi="Địa chỉ",
            Email="patient@example.test",
        )
        self.login_admin()

        denied_profile_update = self.patch_with_csrf(
            f"/api/admin/patients/{patient.MaBenhNhan}/",
            {"name": "Tên mới", "accountActive": False},
        )
        self.assertEqual(denied_profile_update.status_code, status.HTTP_400_BAD_REQUEST)
        patient.refresh_from_db()
        account.refresh_from_db()
        self.assertEqual(patient.HoTen, "Người bệnh")
        self.assertEqual(account.TrangThai, 1)

        response = self.patch_with_csrf(
            f"/api/admin/patients/{patient.MaBenhNhan}/",
            {"accountActive": False},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["name"], "Người bệnh")
        self.assertFalse(response.data["accountActive"])
        self.assertTrue(check_password("patient-password", account.__class__.objects.get(pk=account.pk).MatKhau))
        self.assertNotIn("MatKhau", response.data)

        create_denied = self.post_with_csrf("/api/admin/patients/", {
            "name": "Không được tạo",
            "dob": "2000-01-01",
            "gender": 0,
            "cccd": "222345678901",
            "email": "new@example.test",
            "address": "Địa chỉ",
        })
        self.assertEqual(create_denied.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_admin_can_change_staff_role_when_profile_has_no_linked_records(self):
        doctor = self.make_doctor()
        self.login_admin()

        response = self.patch_with_csrf(
            f"/api/admin/staff/{doctor.MaTaiKhoan_id}/",
            {"roleCode": "DD", "departmentId": self.department.MaKhoa},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["roleCode"], "DD")
        self.assertEqual(response.data["name"], doctor.HoTen)
        self.assertFalse(BacSi.objects.filter(pk=doctor.pk).exists())
        self.assertEqual(TaiKhoanNhanSu.objects.get(pk=doctor.MaTaiKhoan_id).MaVaiTro_id, "DD")

    def test_admin_cannot_change_staff_role_when_profile_is_linked_to_schedule(self):
        doctor = self.make_doctor()
        schedule = LichLamViec.objects.create(
            MaLichLamViec="LLV001",
            MaBacSi=doctor,
            Thu=2,
            GioBatDau=time(8, 0),
            GioKetThuc=time(12, 0),
            GhiChu="Ca sáng",
            TrangThai=1,
        )
        self.login_admin()

        response = self.patch_with_csrf(
            f"/api/admin/staff/{doctor.MaTaiKhoan_id}/",
            {"roleCode": "DD"},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(TaiKhoanNhanSu.objects.get(pk=doctor.MaTaiKhoan_id).MaVaiTro_id, "BS")
        self.assertTrue(LichLamViec.objects.filter(pk=schedule.pk).exists())

    def test_slots_can_only_be_activated_or_deactivated(self):
        doctor = self.make_doctor()
        slot = KhungGio.objects.create(
            MaKhungGio="KG001",
            MaBacSi=doctor,
            NgayKham=date(2027, 1, 4),
            GioBatDau=time(8, 0),
            GioKetThuc=time(9, 0),
            SoLuotToiDa=10,
            SoLuotDaDat=2,
            TrangThai=1,
        )
        self.login_admin()

        denied_edit = self.patch_with_csrf(
            f"/api/admin/slots/{slot.MaKhungGio}/",
            {"active": False, "capacity": 20},
        )
        self.assertEqual(denied_edit.status_code, status.HTTP_400_BAD_REQUEST)

        update = self.patch_with_csrf(
            f"/api/admin/slots/{slot.MaKhungGio}/",
            {"active": False},
        )
        self.assertEqual(update.status_code, status.HTTP_200_OK, update.data)
        slot.refresh_from_db()
        self.assertEqual(slot.SoLuotToiDa, 10)
        self.assertEqual(slot.SoLuotDaDat, 2)
        self.assertEqual(slot.TrangThai, 0)

    def test_admin_can_filter_slots_by_date_and_shift_and_deactivate_a_day(self):
        doctor = self.make_doctor()
        morning_slot = KhungGio.objects.create(
            MaKhungGio="KG010",
            MaBacSi=doctor,
            NgayKham=date(2027, 1, 4),
            GioBatDau=time(8, 0),
            GioKetThuc=time(9, 0),
            SoLuotToiDa=10,
            SoLuotDaDat=1,
            TrangThai=1,
        )
        afternoon_slot = KhungGio.objects.create(
            MaKhungGio="KG011",
            MaBacSi=doctor,
            NgayKham=date(2027, 1, 4),
            GioBatDau=time(13, 30),
            GioKetThuc=time(14, 30),
            SoLuotToiDa=10,
            SoLuotDaDat=0,
            TrangThai=1,
        )
        patient = BenhNhan.objects.create(
            MaBenhNhan="PT010",
            HoTen="Người bệnh đặt lịch",
            NgaySinh=date(1990, 1, 1),
            GioiTinh=0,
            CCCD="012345678910",
            SoDienThoai="",
            DiaChi="",
            Email="",
        )
        appointment = LichHen.objects.create(
            MaLichHen="LH010",
            MaBenhNhan=patient,
            MaKhungGio=morning_slot,
            TrangThai=0,
        )
        self.login_admin()

        morning = self.client.get("/api/admin/slots/?date=2027-01-04&shift=morning")
        afternoon = self.client.get("/api/admin/slots/?date=2027-01-04&shift=afternoon")
        self.assertEqual([item["slotId"] for item in morning.data["items"]], [morning_slot.MaKhungGio])
        self.assertEqual([item["slotId"] for item in afternoon.data["items"]], [afternoon_slot.MaKhungGio])

        deactivated = self.patch_with_csrf(
            "/api/admin/slots/",
            {"date": "2027-01-04", "active": False},
        )
        self.assertEqual(deactivated.status_code, status.HTTP_200_OK, deactivated.data)
        self.assertEqual(deactivated.data["updated"], 2)
        morning_slot.refresh_from_db()
        afternoon_slot.refresh_from_db()
        appointment.refresh_from_db()
        self.assertEqual(morning_slot.TrangThai, 0)
        self.assertEqual(afternoon_slot.TrangThai, 0)
        self.assertEqual(morning_slot.SoLuotDaDat, 1)
        self.assertEqual(appointment.MaKhungGio_id, morning_slot.MaKhungGio)

    def test_admin_can_manage_weekly_schedule_and_department_price_and_read_appointments(self):
        doctor = self.make_doctor()
        slot = KhungGio.objects.create(
            MaKhungGio="KG002",
            MaBacSi=doctor,
            NgayKham=date(2027, 1, 4),
            GioBatDau=time(8, 0),
            GioKetThuc=time(9, 0),
            SoLuotToiDa=10,
            SoLuotDaDat=1,
            TrangThai=1,
        )
        patient = BenhNhan.objects.create(
            MaBenhNhan="PT002",
            HoTen="Người bệnh tra cứu",
            NgaySinh=date(1992, 2, 2),
            GioiTinh=1,
            CCCD="112345678901",
            SoDienThoai="",
            DiaChi="",
            Email="",
        )
        appointment = LichHen.objects.create(
            MaLichHen="LH001",
            MaBenhNhan=patient,
            MaKhungGio=slot,
            TrangThai=0,
        )
        self.login_admin()

        schedule = self.post_with_csrf("/api/admin/schedules/", {
            "doctorId": doctor.MaBacSi,
            "weekday": 2,
            "startTime": "08:00",
            "endTime": "12:00",
            "note": "Ca sáng",
            "active": True,
        })
        self.assertEqual(schedule.status_code, status.HTTP_201_CREATED, schedule.data)
        self.assertEqual(schedule.data["doctorId"], doctor.MaBacSi)

        schedule_update = self.patch_with_csrf(
            f"/api/admin/schedules/{schedule.data['scheduleId']}/",
            {"weekday": 4, "startTime": "09:00", "endTime": "13:00", "active": False},
        )
        self.assertEqual(schedule_update.status_code, status.HTTP_200_OK, schedule_update.data)
        self.assertEqual(schedule_update.data["weekday"], 4)
        self.assertEqual(schedule_update.data["startTime"], "09:00")
        self.assertEqual(schedule_update.data["endTime"], "13:00")
        self.assertFalse(schedule_update.data["active"])
        slot.refresh_from_db()
        self.assertEqual(slot.NgayKham, date(2027, 1, 4))
        self.assertEqual(slot.GioBatDau, time(8, 0))

        department = self.patch_with_csrf(
            f"/api/admin/departments/{self.department.MaKhoa}/",
            {"servicePrice": 220000},
        )
        self.assertEqual(department.status_code, status.HTTP_200_OK, department.data)
        self.assertEqual(department.data["servicePrice"], 220000)

        appointments = self.client.get("/api/admin/appointments/?status=0")
        self.assertEqual(appointments.status_code, status.HTTP_200_OK)
        self.assertEqual(appointments.data["items"][0]["patientName"], patient.HoTen)
        self.assertEqual(appointments.data["items"][0]["doctorName"], doctor.HoTen)
        self.assertNotIn("MaLichHen", appointments.data["items"][0])
        self.assertEqual(LichHen.objects.get(pk=appointment.pk).TrangThai, 0)

    def test_staff_session_cannot_access_admin_endpoints(self):
        account = TaiKhoanNhanSu.objects.create(
            MaTaiKhoan="NS002",
            TenDangNhap="reception-test",
            MatKhau=make_password("staff-password"),
            MaVaiTro=self.reception_role,
        )
        TiepTan.objects.create(
            MaTiepTan="TT001",
            MaTaiKhoan=account,
            HoTen="Tiếp tân thử nghiệm",
            Email="reception@example.test",
            SoDienThoai="0900000003",
        )
        self.post_with_csrf(
            "/api/TaiKhoanNhanSu/login/",
            {"TenDangNhap": "reception-test", "MatKhau": "staff-password"},
        )

        self.assertEqual(self.client.get("/api/admin/staff/").status_code, status.HTTP_403_FORBIDDEN)
        self.assertGreaterEqual(NhatKyHeThong.objects.filter(HanhDong="ACCESS_DENIED").count(), 1)