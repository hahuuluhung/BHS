from datetime import date, time, timedelta
from django.test import SimpleTestCase, TestCase
from django.urls import resolve

from .booking_config import (
    booking_window,
    cleanup_expired_slots,
    iter_slot_ranges,
    sync_next_slot_month,
    weekday_code_for_date,
    weekday_index,
)
from .models import KhungGio, LichHen, LichLamViec
from src.accounts.models import TaiKhoanNhanSu
from src.organization.models import BacSi, KhoaChuyenKhoa, VaiTro
from src.patients.models import BenhNhan


class BookingConfigTests(SimpleTestCase):
    def test_weekday_codes_follow_the_requested_vietnamese_numbering(self):
        self.assertEqual(weekday_code_for_date(date(2026, 12, 7)), 2)
        self.assertEqual(weekday_index(2), 0)
        self.assertEqual(weekday_index(1), 6)

    def test_booking_window_starts_today_and_covers_current_plus_next_two_months(self):
        self.assertEqual(
            booking_window(date(2026, 12, 6)),
            (date(2026, 12, 6), date(2027, 2, 28)),
        )

    def test_slot_ranges_follow_weekly_schedule(self):
        self.assertEqual(
            list(iter_slot_ranges(4, time(8, 0), time(12, 0), date(2026, 12, 6), date(2026, 12, 16))),
            [
                (date(2026, 12, 9), time(8, 0), time(9, 0)),
                (date(2026, 12, 9), time(9, 0), time(10, 0)),
                (date(2026, 12, 9), time(10, 0), time(11, 0)),
                (date(2026, 12, 9), time(11, 0), time(12, 0)),
                (date(2026, 12, 16), time(8, 0), time(9, 0)),
                (date(2026, 12, 16), time(9, 0), time(10, 0)),
                (date(2026, 12, 16), time(10, 0), time(11, 0)),
                (date(2026, 12, 16), time(11, 0), time(12, 0)),
            ],
        )

    def test_partial_hour_at_end_creates_slot_until_schedule_end(self):
        self.assertEqual(
            list(iter_slot_ranges(4, time(13, 30), time(17, 0), date(2026, 12, 9), date(2026, 12, 9))),
            [
                (date(2026, 12, 9), time(13, 30), time(14, 30)),
                (date(2026, 12, 9), time(14, 30), time(15, 30)),
                (date(2026, 12, 9), time(15, 30), time(16, 30)),
                (date(2026, 12, 9), time(16, 30), time(17, 0)),
            ],
        )


class MobileAppointmentRouteTests(SimpleTestCase):
    def test_mobile_routes_remain_resolvable_after_app_route_split(self):
        routes = {
            "/api/mobile/patient/appointment-options/": "mobile-patient-appointment-options",
            "/api/mobile/patient/appointments/": "mobile-patient-appointments",
            "/api/mobile/patient/appointments/LH001/": "mobile-patient-cancel-appointment",
            "/api/mobile/patient/sessions/PK001/intake/": "mobile-patient-session-intake",
            "/api/mobile/patient/invoices/": "mobile-patient-invoices",
            "/api/admin/overview/": "admin-overview",
            "/api/admin/patients/": "admin-patients",
            "/api/admin/departments/": "admin-departments",
            "/api/admin/schedules/": "admin-schedules",
            "/api/admin/audit-logs/": "admin-audit-logs",
            "/accounts/admin/staff/": "admin-staff",
        }

        for path, expected_name in routes.items():
            with self.subTest(path=path):
                self.assertEqual(resolve(path).url_name, expected_name)


class ExpiredSlotCleanupTests(TestCase):
    def setUp(self):
        department = KhoaChuyenKhoa.objects.create(
            MaKhoa="K001",
            TenKhoa="Khoa thử nghiệm",
            MoTa="",
        )
        role = VaiTro.objects.create(MaVaiTro="BS", TenVaiTro="Bác sĩ")
        staff_account = TaiKhoanNhanSu.objects.create(
            MaTaiKhoan="NS001",
            TenDangNhap="doctor-test",
            MatKhau="hashed-password",
            MaVaiTro=role,
        )
        self.doctor = BacSi.objects.create(
            MaBacSi="BS001",
            MaTaiKhoan=staff_account,
            MaKhoa=department,
            HoTen="Bác sĩ thử nghiệm",
            Email="doctor@example.test",
            SoDienThoai="0900000000",
            ChuyenMon="Nội khoa",
            HocVi="Bác sĩ",
            SoChungChi="CC001",
            Hinh="",
        )
        self.patient = BenhNhan.objects.create(
            MaBenhNhan="BN001",
            HoTen="Bệnh nhân",
            NgaySinh=date(1990, 1, 1),
            CCCD="123456789012",
            DiaChi="Địa chỉ",
            Email="patient@example.test",
        )

    def make_slot(self, slot_id, visit_date, booked_count):
        return KhungGio.objects.create(
            MaKhungGio=slot_id,
            MaBacSi=self.doctor,
            NgayKham=visit_date,
            GioBatDau=time(8, 0),
            GioKetThuc=time(9, 0),
            SoLuotToiDa=10,
            SoLuotDaDat=booked_count,
            TrangThai=1,
        )

    def test_expired_unbooked_slots_are_deleted_and_booked_slots_are_hidden_but_linked(self):
        expired_unbooked = self.make_slot("KG001", date(2026, 11, 29), 0)
        expired_booked = self.make_slot("KG002", date(2026, 11, 30), 1)
        current_slot = self.make_slot("KG003", date(2026, 12, 6), 0)
        expired_cancelled_booking_slot = self.make_slot("KG004", date(2026, 11, 28), 0)
        appointment = LichHen.objects.create(
            MaLichHen="LH001",
            MaBenhNhan=self.patient,
            MaKhungGio=expired_booked,
            NgayKham=expired_booked.NgayKham,
            TrangThai=1,
        )
        cancelled_appointment = LichHen.objects.create(
            MaLichHen="LH002",
            MaBenhNhan=self.patient,
            MaKhungGio=expired_cancelled_booking_slot,
            NgayKham=expired_cancelled_booking_slot.NgayKham,
            TrangThai=2,
        )

        cleanup_expired_slots(date(2026, 12, 6))

        self.assertFalse(KhungGio.objects.filter(pk=expired_unbooked.pk).exists())
        expired_booked.refresh_from_db()
        expired_cancelled_booking_slot.refresh_from_db()
        current_slot.refresh_from_db()
        appointment.refresh_from_db()
        cancelled_appointment.refresh_from_db()
        self.assertEqual(expired_booked.TrangThai, 0)
        self.assertEqual(expired_booked.LichHen.get(), appointment)
        self.assertEqual(appointment.MaKhungGio_id, expired_booked.pk)
        self.assertEqual(expired_cancelled_booking_slot.TrangThai, 0)
        self.assertEqual(cancelled_appointment.MaKhungGio_id, expired_cancelled_booking_slot.pk)
        self.assertEqual(current_slot.TrangThai, 1)

    def test_monthly_sync_uses_current_weekly_schedule_for_new_third_month_only(self):
        schedule = LichLamViec.objects.create(
            MaLichLamViec="LLV001",
            MaBacSi=self.doctor,
            Thu=2,
            GioBatDau=time(8, 0),
            GioKetThuc=time(10, 0),
            GhiChu="Ca sáng",
            TrangThai=1,
        )

        month, created_count, generated = sync_next_slot_month(date(2026, 12, 6))

        self.assertEqual(month, date(2027, 2, 1))
        self.assertTrue(generated)
        self.assertEqual(created_count, 8)
        february_slots = list(KhungGio.objects.filter(NgayKham__month=2, NgayKham__year=2027))
        self.assertEqual(len(february_slots), 8)
        self.assertTrue(all(weekday_code_for_date(slot.NgayKham) == 2 for slot in february_slots))
        february_snapshot = list(
            KhungGio.objects.filter(NgayKham__month=2, NgayKham__year=2027)
            .values_list(
                "MaKhungGio",
                "NgayKham",
                "GioBatDau",
                "GioKetThuc",
                "SoLuotToiDa",
                "SoLuotDaDat",
                "TrangThai",
            )
        )

        schedule.Thu = 3
        schedule.save(update_fields=["Thu"])
        same_month, repeated_count, repeated = sync_next_slot_month(date(2026, 12, 20))

        self.assertEqual(same_month, month)
        self.assertEqual(repeated_count, 0)
        self.assertFalse(repeated)
        self.assertEqual(
            list(
                KhungGio.objects.filter(NgayKham__month=2, NgayKham__year=2027)
                .values_list(
                    "MaKhungGio",
                    "NgayKham",
                    "GioBatDau",
                    "GioKetThuc",
                    "SoLuotToiDa",
                    "SoLuotDaDat",
                    "TrangThai",
                )
            ),
            february_snapshot,
        )

        next_month, next_count, next_generated = sync_next_slot_month(date(2027, 1, 1))

        self.assertEqual(next_month, date(2027, 3, 1))
        self.assertEqual(next_count, 10)
        self.assertTrue(next_generated)
        march_slots = KhungGio.objects.filter(NgayKham__month=3, NgayKham__year=2027)
        self.assertEqual(march_slots.count(), 10)
        self.assertTrue(all(
            weekday_code_for_date(slot.NgayKham) == 3
            for slot in march_slots
        ))

    def test_monthly_sync_can_retry_when_no_schedule_was_available(self):
        month, created_count, attempted = sync_next_slot_month(date(2026, 12, 6))

        self.assertEqual(month, date(2027, 2, 1))
        self.assertTrue(attempted)
        self.assertEqual(created_count, 0)

        LichLamViec.objects.create(
            MaLichLamViec="LLV001",
            MaBacSi=self.doctor,
            Thu=2,
            GioBatDau=time(8, 0),
            GioKetThuc=time(9, 0),
            GhiChu="Ca sáng",
            TrangThai=1,
        )
        month, created_count, attempted = sync_next_slot_month(date(2026, 12, 6))

        self.assertEqual(month, date(2027, 2, 1))
        self.assertTrue(attempted)
        self.assertEqual(created_count, 4)
        self.assertEqual(
            KhungGio.objects.filter(NgayKham__month=2, NgayKham__year=2027).count(),
            4,
        )

    def test_seed_does_not_overwrite_an_existing_slot(self):
        visit_date = date.today() + timedelta(days=7)
        slot = self.make_slot("KG005", visit_date, 2)

        import seed_data

        created = seed_data.seed_slot_rows(KhungGio, [{
            "MaKhungGio": slot.pk,
            "MaBacSi": self.doctor.pk,
            "NgayKham": visit_date,
            "GioBatDau": time(9, 0),
            "GioKetThuc": time(10, 0),
            "SoLuotToiDa": 20,
            "SoLuotDaDat": 0,
            "TrangThai": 0,
        }])

        slot.refresh_from_db()
        self.assertEqual(created, 0)
        self.assertEqual(slot.GioBatDau, time(8, 0))
        self.assertEqual(slot.GioKetThuc, time(9, 0))
        self.assertEqual(slot.SoLuotToiDa, 10)
        self.assertEqual(slot.SoLuotDaDat, 2)
        self.assertEqual(slot.TrangThai, 1)

