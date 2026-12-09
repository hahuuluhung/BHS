from datetime import date, datetime, time, timedelta

from django.contrib.auth.hashers import make_password
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from src.accounts.models import TaiKhoanBenhNhan, TaiKhoanNhanSu, TaiKhoanQuanTri
from src.appointments.models import APPOINTMENT_CANCELLED, APPOINTMENT_PENDING, KhungGio, LichHen
from src.audit_logs.context import AuditActor, current_audit_actor
from src.audit_logs.models import NhatKyHeThong
from src.audit_logs.services import cleanup_old_audit_logs
from src.medical_records.models import PhienKham
from src.organization.models import BacSi, KhoaChuyenKhoa, VaiTro
from src.patients.models import BenhNhan
from .models import ThongBao


class AnnouncementApiTests(TestCase):
    def setUp(self):
        self.admin = TaiKhoanQuanTri.objects.create(
            MaTaiKhoan="AD001",
            TenDangNhap="admin-notice-test",
            MatKhau=make_password("admin-password"),
            HoTen="Quản trị thông báo",
            Email="admin-notice@example.test",
            SoDienThoai="0900000000",
            TrangThai=1,
        )
        self.patient_account = TaiKhoanBenhNhan.objects.create(
            MaTaiKhoan="TKBN001",
            TenDangNhap="patient-notice-test",
            MatKhau=make_password("patient-password"),
            TrangThai=1,
        )
        doctor_role = VaiTro.objects.create(MaVaiTro="BS", TenVaiTro="Bác sĩ")
        nurse_role = VaiTro.objects.create(MaVaiTro="DD", TenVaiTro="Điều dưỡng")
        self.doctor_account = TaiKhoanNhanSu.objects.create(
            MaTaiKhoan="NS002",
            TenDangNhap="doctor-notice-test",
            MatKhau=make_password("doctor-password"),
            MaVaiTro=doctor_role,
            TrangThai=1,
        )
        self.staff_account = TaiKhoanNhanSu.objects.create(
            MaTaiKhoan="NS001",
            TenDangNhap="staff-notice-test",
            MatKhau=make_password("staff-password"),
            MaVaiTro=nurse_role,
            TrangThai=1,
        )
        department = KhoaChuyenKhoa.objects.create(MaKhoa="KH001", TenKhoa="Khoa thử nghiệm", MoTa="")
        self.doctor = BacSi.objects.create(
            MaBacSi="BS001",
            MaTaiKhoan=self.doctor_account,
            MaKhoa=department,
            HoTen="Bác sĩ thử nghiệm",
            Email="doctor@example.test",
            SoDienThoai="0900000002",
            ChuyenMon="Nội khoa",
            HocVi="Bác sĩ",
            SoChungChi="CC001",
            Hinh="",
        )
        BenhNhan.objects.create(
            MaBenhNhan="BN001",
            MaTaiKhoan=self.patient_account,
            HoTen="Người bệnh thử",
            NgaySinh=date(1990, 5, 10),
            GioiTinh=1,
            CCCD="012345678901",
            SoDienThoai="0900000001",
            DiaChi="Địa chỉ thử",
            Email="patient-notice@example.test",
        )
        self.admin_client = APIClient(enforce_csrf_checks=True)
        self.patient_client = APIClient(enforce_csrf_checks=True)
        self.staff_client = APIClient(enforce_csrf_checks=True)
        self.doctor_client = APIClient(enforce_csrf_checks=True)
        self._set_session(self.admin_client, "admin", self.admin.MaTaiKhoan)
        self._set_session(self.patient_client, "patient", self.patient_account.MaTaiKhoan)
        self._set_session(self.staff_client, "staff", self.staff_account.MaTaiKhoan)
        self._set_session(self.doctor_client, "staff", self.doctor_account.MaTaiKhoan)

    @staticmethod
    def _set_session(client, account_type, account_id):
        session = client.session
        session["bhs_account_type"] = account_type
        session["bhs_account_id"] = account_id
        session.save()

    @staticmethod
    def _csrf(client):
        return client.get("/api/auth/csrf/").data["csrfToken"]

    def test_booking_creates_private_patient_notice_and_admin_can_only_read(self):
        visit_date = timezone.localdate() + timedelta(days=2)
        slot = KhungGio.objects.create(
            MaKhungGio="KG001",
            MaBacSi=self.doctor,
            NgayKham=visit_date,
            GioBatDau=time(9, 0),
            GioKetThuc=time(10, 0),
            SoLuotToiDa=10,
            TrangThai=1,
        )
        booking_response = self.patient_client.post(
            "/api/mobile/patient/appointments/",
            {"slotId": slot.MaKhungGio, "date": visit_date.isoformat()},
            format="json",
            HTTP_X_CSRFTOKEN=self._csrf(self.patient_client),
        )

        self.assertEqual(booking_response.status_code, status.HTTP_201_CREATED, booking_response.data)
        notice = ThongBao.objects.get(MaBenhNhan__MaTaiKhoan=self.patient_account)
        self.assertEqual(notice.MaLichHen_id, booking_response.data["id"])
        self.assertEqual(notice.LoaiThongBao, "NHAC_LICH")
        self.assertEqual(notice.TrangThai, ThongBao.STATUS_PUBLISHED)
        self.assertIn("Bác sĩ thử nghiệm", notice.NoiDung)
        self.assertIn(visit_date.strftime("%d/%m/%Y"), notice.NoiDung)
        self.assertNotIn("DaXem", {field.name for field in ThongBao._meta.fields})

        patient_notices = self.patient_client.get("/api/mobile/patient/notifications/")
        self.assertEqual(patient_notices.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in patient_notices.data], [notice.MaThongBao])

        other_account = TaiKhoanBenhNhan.objects.create(
            MaTaiKhoan="TKBN002",
            TenDangNhap="other-patient-notice-test",
            MatKhau=make_password("patient-password"),
            TrangThai=1,
        )
        other_client = APIClient()
        self._set_session(other_client, "patient", other_account.MaTaiKhoan)
        other_notices = other_client.get("/api/mobile/patient/notifications/")
        self.assertEqual(other_notices.status_code, status.HTTP_200_OK)
        self.assertEqual(other_notices.data, [])

        admin_notices = self.admin_client.get("/api/admin/notifications/")
        self.assertEqual(admin_notices.status_code, status.HTTP_200_OK)
        self.assertEqual(admin_notices.data["items"][0]["patientName"], "Người bệnh thử")
        admin_csrf = self._csrf(self.admin_client)
        self.assertEqual(
            self.admin_client.post(
                "/api/admin/notifications/",
                {},
                format="json",
                HTTP_X_CSRFTOKEN=admin_csrf,
            ).status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
        notice_url = f"/api/admin/notifications/{notice.MaThongBao}/"
        self.assertEqual(
            self.admin_client.get(notice_url).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.admin_client.patch(
                notice_url,
                {"title": "Sửa"},
                format="json",
                HTTP_X_CSRFTOKEN=admin_csrf,
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.admin_client.delete(notice_url, HTTP_X_CSRFTOKEN=admin_csrf).status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_admin_cancellation_requires_reason_and_immediately_notifies_patient(self):
        visit_date = timezone.localdate() + timedelta(days=2)
        slot = KhungGio.objects.create(
            MaKhungGio="KG002",
            MaBacSi=self.doctor,
            NgayKham=visit_date,
            GioBatDau=time(10, 0),
            GioKetThuc=time(11, 0),
            SoLuotToiDa=10,
            SoLuotDaDat=1,
            TrangThai=1,
        )
        appointment = LichHen.objects.create(
            MaLichHen="LH001",
            MaBenhNhan=BenhNhan.objects.get(pk="BN001"),
            MaKhungGio=slot,
            TrangThai=APPOINTMENT_PENDING,
        )
        reminder = ThongBao.objects.create(
            MaThongBao="TBREM001",
            MaBenhNhan=appointment.MaBenhNhan,
            MaLichHen=appointment,
            TieuDe="Bạn có lịch hẹn khám mới",
            NoiDung="Lịch hẹn ban đầu.",
            LoaiThongBao="NHAC_LICH",
            TrangThai=ThongBao.STATUS_PUBLISHED,
        )
        PhienKham.objects.create(
            MaPhienKham="PK001",
            MaBenhNhan=appointment.MaBenhNhan,
            MaBacSi=self.doctor,
            MaLichHen=appointment.MaLichHen,
            TrangThai=0,
        )

        cancel_url = f"/api/admin/appointments/{appointment.MaLichHen}/cancel/"
        csrf = self._csrf(self.admin_client)
        missing_reason = self.admin_client.post(
            cancel_url,
            {},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(missing_reason.status_code, status.HTTP_400_BAD_REQUEST)
        blank_reason = self.admin_client.post(
            cancel_url,
            {"reason": "   "},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(blank_reason.status_code, status.HTTP_400_BAD_REQUEST)
        long_reason = self.admin_client.post(
            cancel_url,
            {"reason": "x" * 1001},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(long_reason.status_code, status.HTTP_400_BAD_REQUEST)
        appointment.refresh_from_db()
        slot.refresh_from_db()
        self.assertEqual(appointment.TrangThai, APPOINTMENT_PENDING)
        self.assertEqual(slot.SoLuotDaDat, 1)

        reason = "Bác sĩ nghỉ đột xuất, vui lòng đặt ngày khác."
        cancelled = self.admin_client.post(
            cancel_url,
            {"reason": reason},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(cancelled.status_code, status.HTTP_200_OK, cancelled.data)
        appointment.refresh_from_db()
        slot.refresh_from_db()
        self.assertEqual(appointment.TrangThai, APPOINTMENT_CANCELLED)
        self.assertEqual(slot.SoLuotDaDat, 0)
        reminder.refresh_from_db()
        self.assertEqual(reminder.TrangThai, ThongBao.STATUS_WITHDRAWN)
        notice = ThongBao.objects.get(MaLichHen=appointment, LoaiThongBao="HUY_LICH")
        self.assertEqual(notice.MaBenhNhan_id, appointment.MaBenhNhan_id)
        self.assertEqual(notice.TrangThai, ThongBao.STATUS_PUBLISHED)
        self.assertIn(reason, notice.NoiDung)
        self.assertTrue(NhatKyHeThong.objects.filter(HanhDong__contains=reason).exists())

        patient_notices = self.patient_client.get("/api/mobile/patient/notifications/")
        self.assertEqual([item["id"] for item in patient_notices.data], [notice.MaThongBao])
        doctor_notices = self.doctor_client.get("/api/staff/notifications/")
        self.assertEqual(doctor_notices.status_code, status.HTTP_404_NOT_FOUND)

    def test_audit_cleanup_keeps_exactly_the_latest_three_calendar_months(self):
        old_entry = NhatKyHeThong.objects.create(MaNhatKy="NKOLD1", HanhDong="OLD_EVENT")
        retained_entry = NhatKyHeThong.objects.create(MaNhatKy="NKNEW1", HanhDong="RECENT_EVENT")
        NhatKyHeThong.objects.filter(pk=old_entry.pk).update(
            ThoiGian=timezone.make_aware(datetime(2026, 8, 31, 23, 59))
        )
        NhatKyHeThong.objects.filter(pk=retained_entry.pk).update(
            ThoiGian=timezone.make_aware(datetime(2026, 9, 1, 0, 0))
        )

        deleted = cleanup_old_audit_logs(date(2026, 12, 1))

        self.assertEqual(deleted, 1)
        self.assertFalse(NhatKyHeThong.objects.filter(pk=old_entry.pk).exists())
        self.assertTrue(NhatKyHeThong.objects.filter(pk=retained_entry.pk).exists())

    def test_patient_and_staff_model_create_update_delete_are_audited(self):
        token = current_audit_actor.set(AuditActor(self.admin.MaTaiKhoan, "admin"))
        try:
            patient = BenhNhan.objects.create(
                MaBenhNhan="BNLOG1",
                HoTen="Hồ sơ kiểm tra audit",
                NgaySinh=date(1991, 1, 1),
                GioiTinh=1,
                CCCD="012345678902",
                SoDienThoai="0900000002",
                DiaChi="Địa chỉ audit",
                Email="audit-patient@example.test",
            )
            patient.HoTen = "Hồ sơ đã sửa"
            patient.save(update_fields=["HoTen"])
            patient.delete()

            self.staff_account.TrangThai = 0
            self.staff_account.save(update_fields=["TrangThai"])
            self.staff_account.delete()
        finally:
            current_audit_actor.reset(token)

        actions = set(NhatKyHeThong.objects.filter(MaTaiKhoan=self.admin.MaTaiKhoan).values_list("HanhDong", flat=True))
        self.assertIn("ADMIN:CREATE_PATIENT_PROFILE:BNLOG1", actions)
        self.assertIn("ADMIN:UPDATE_PATIENT_PROFILE:BNLOG1", actions)
        self.assertIn("ADMIN:DELETE_PATIENT_PROFILE:BNLOG1", actions)
        self.assertIn("ADMIN:UPDATE_STAFF_ACCOUNT:NS001", actions)
        self.assertIn("ADMIN:DELETE_STAFF_ACCOUNT:NS001", actions)