from datetime import date, datetime, time, timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from src.audit_logs.models import NhatKyHeThong
from src.accounts.models import TaiKhoanBenhNhan, TaiKhoanNhanSu
from src.appointments.booking_config import (
    WEEKDAY_LABELS,
    booking_window,
    cleanup_expired_slots,
    ensure_slots_for_range,
    make_slot_id,
    weekday_code_for_date,
)
from src.appointments.models import KhungGio, LichHen, LichLamViec
from src.medical_records.models import KetQuaKham, PhienKham, PhieuTuKhai, SinhHieu
from src.organization.models import (
    BacSi,
    DieuDuong,
    KhoaChuyenKhoa,
    TiepTan,
    VaiTro,
)
from src.payment.models import HoaDon
from src.patients.models import BenhNhan
from src.medical_records.workflow_api import _visit_detail


class ClinicalWorkflowApiTests(TestCase):
    def setUp(self):
        self.client = APIClient(enforce_csrf_checks=True)
        self.patient_account = TaiKhoanBenhNhan.objects.create(
            MaTaiKhoan="TKBN001",
            TenDangNhap="patient",
            MatKhau="patient-password",
            TrangThai=1,
        )
        self.patient = BenhNhan.objects.create(
            MaBenhNhan="BN001",
            MaTaiKhoan=self.patient_account,
            HoTen="Test Patient",
            NgaySinh="1990-01-01",
            GioiTinh=0,
            CCCD="012345678901",
            SoDienThoai="0900000000",
            DiaChi="Test address",
            Email="patient@example.test",
        )

        self.department = KhoaChuyenKhoa.objects.create(
            MaKhoa="K001",
            TenKhoa="Tim mạch",
            MoTa="Test department",
            TrangThai=1,
        )
        roles = {
            code: VaiTro.objects.create(MaVaiTro=code, TenVaiTro=name)
            for code, name in (("BS", "Bác sĩ"), ("DD", "Điều dưỡng"), ("TT", "Tiếp tân"))
        }
        doctor_account = self._staff_account("NS001", "doctor", roles["BS"])
        nurse_account = self._staff_account("NS002", "nurse", roles["DD"])
        self.reception_account = self._staff_account("NS003", "reception", roles["TT"])
        self.doctor = BacSi.objects.create(
            MaBacSi="BS001",
            MaTaiKhoan=doctor_account,
            MaKhoa=self.department,
            HoTen="Test Doctor",
            Email="doctor@example.test",
            SoDienThoai="0900000001",
            ChuyenMon="Tim mạch",
            HocVi="Bác sĩ",
            SoChungChi="TEST-001",
            Hinh="",
        )
        self.nurse = DieuDuong.objects.create(
            MaDieuDuong="DD001",
            MaTaiKhoan=nurse_account,
            MaKhoa=self.department,
            HoTen="Test Nurse",
            Email="nurse@example.test",
            SoDienThoai="0900000002",
        )
        self.receptionist = TiepTan.objects.create(
            MaTiepTan="TT001",
            MaTaiKhoan=self.reception_account,
            HoTen="Test Receptionist",
            Email="reception@example.test",
            SoDienThoai="0900000003",
        )

        self.visit_date = timezone.localdate() + timedelta(days=7)
        self.schedule = LichLamViec.objects.create(
            MaLichLamViec="LLV001",
            MaBacSi=self.doctor,
            Thu=weekday_code_for_date(self.visit_date),
            GioBatDau=time(8, 0),
            GioKetThuc=time(12, 0),
            GhiChu="Ca sáng",
            TrangThai=1,
        )
        self.slots = {}
        for index, (start_time, end_time) in enumerate((
            (time(8, 0), time(9, 0)),
            (time(9, 0), time(10, 0)),
            (time(10, 0), time(11, 0)),
            (time(11, 0), time(12, 0)),
        ), start=1):
            slot = KhungGio.objects.create(
                MaKhungGio=make_slot_id(self.doctor.pk, self.visit_date, start_time),
                MaBacSi=self.doctor,
                NgayKham=self.visit_date,
                GioBatDau=start_time,
                GioKetThuc=end_time,
                SoLuotToiDa=10,
            )
            self.slots[start_time] = slot

    def _staff_account(self, account_id, username, role):
        return TaiKhoanNhanSu.objects.create(
            MaTaiKhoan=account_id,
            TenDangNhap=username,
            MatKhau=f"{username}-password",
            MaVaiTro=role,
            TrangThai=1,
        )

    def _post_with_csrf(self, path, body):
        token = self.client.get("/api/auth/csrf/").data["csrfToken"]
        return self.client.post(path, body, format="json", HTTP_X_CSRFTOKEN=token)

    def _put_with_csrf(self, path, body):
        token = self.client.get("/api/auth/csrf/").data["csrfToken"]
        return self.client.put(path, body, format="json", HTTP_X_CSRFTOKEN=token)

    def _delete_with_csrf(self, path):
        token = self.client.get("/api/auth/csrf/").data["csrfToken"]
        return self.client.delete(path, HTTP_X_CSRFTOKEN=token)

    def _login_patient(self):
        return self._post_with_csrf(
            "/api/TaiKhoanBenhNhan/login/",
            {"TenDangNhap": "patient", "MatKhau": "patient-password"},
        )

    def _login_reception(self):
        return self._post_with_csrf(
            "/api/TaiKhoanNhanSu/login/",
            {"TenDangNhap": "reception", "MatKhau": "reception-password"},
        )

    def _login_nurse(self):
        return self._post_with_csrf(
            "/api/TaiKhoanNhanSu/login/",
            {"TenDangNhap": "nurse", "MatKhau": "nurse-password"},
        )

    def _login_doctor(self):
        return self._post_with_csrf(
            "/api/TaiKhoanNhanSu/login/",
            {"TenDangNhap": "doctor", "MatKhau": "doctor-password"},
        )

    def test_slot_generator_creates_date_slots_only_on_the_doctors_weekday(self):
        other_date = self.visit_date + timedelta(days=1)
        ensure_slots_for_range(self.visit_date, other_date)

        generated = KhungGio.objects.filter(MaBacSi=self.doctor).order_by("NgayKham", "GioBatDau")
        self.assertEqual(set(generated.values_list("NgayKham", flat=True)), {self.visit_date})
        self.assertEqual(
            list(generated.values_list("GioBatDau", flat=True)),
            [time(8, 0), time(9, 0), time(10, 0), time(11, 0)],
        )
        self.assertTrue(all(slot.SoLuotToiDa == 10 and slot.SoLuotDaDat == 0 for slot in generated))

    def test_booking_options_keep_saved_slots_when_weekly_schedule_changes(self):
        self._login_patient()
        self.schedule.Thu = weekday_code_for_date(self.visit_date + timedelta(days=1))
        self.schedule.save(update_fields=["Thu"])

        response = self.client.get("/api/mobile/patient/appointment-options/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        saved_date = next(
            date_row
            for schedule in response.data["schedules"]
            for date_row in schedule["availableDates"]
            if date_row["date"] == self.visit_date.isoformat()
        )
        self.assertEqual(len(saved_date["availableSlots"]), 4)
        self.assertEqual(
            KhungGio.objects.filter(MaBacSi=self.doctor, NgayKham=self.visit_date).count(),
            4,
        )
        self.assertEqual(KhungGio.objects.filter(MaBacSi=self.doctor).count(), 4)

    def test_booking_options_only_read_saved_slots(self):
        self._login_patient()
        slot_count = KhungGio.objects.count()

        response = self.client.get("/api/mobile/patient/appointment-options/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(KhungGio.objects.count(), slot_count)

    def test_patient_can_book_saved_slot_after_weekly_schedule_changes(self):
        self._login_patient()
        self.schedule.Thu = weekday_code_for_date(self.visit_date + timedelta(days=1))
        self.schedule.save(update_fields=["Thu"])

        response = self._post_with_csrf(
            "/api/mobile/patient/appointments/",
            {
                "slotId": self.slots[time(8, 0)].pk,
                "date": self.visit_date.isoformat(),
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.slots[time(8, 0)].refresh_from_db()
        self.assertEqual(self.slots[time(8, 0)].SoLuotDaDat, 1)

    def test_patient_appointment_history_includes_cancelled_bookings(self):
        self._login_patient()
        slot = self.slots[time(8, 0)]
        LichHen.objects.create(
            MaLichHen="LH001",
            MaBenhNhan=self.patient,
            MaKhungGio=slot,
            NgayKham=self.visit_date,
            TrangThai=0,
        )
        LichHen.objects.create(
            MaLichHen="LH002",
            MaBenhNhan=self.patient,
            MaKhungGio=slot,
            NgayKham=self.visit_date,
            TrangThai=2,
        )

        response = self.client.get("/api/mobile/patient/appointments/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        appointments_by_id = {item["id"]: item for item in response.data}
        self.assertIn("LH001", appointments_by_id)
        self.assertIn("LH002", appointments_by_id)
        self.assertEqual(appointments_by_id["LH002"]["status"], "Đã hủy")
        self.assertFalse(appointments_by_id["LH002"]["canCancel"])

    def test_expired_empty_slots_are_deleted_and_booked_slots_are_hidden_but_linked(self):
        empty_expired_slot = KhungGio.objects.create(
            MaKhungGio=make_slot_id(self.doctor.pk, self.visit_date - timedelta(days=2), time(8, 0)),
            MaBacSi=self.doctor,
            NgayKham=self.visit_date - timedelta(days=2),
            GioBatDau=time(8, 0),
            GioKetThuc=time(9, 0),
            SoLuotToiDa=10,
        )
        booked_expired_slot = KhungGio.objects.create(
            MaKhungGio=make_slot_id(self.doctor.pk, self.visit_date - timedelta(days=1), time(8, 0)),
            MaBacSi=self.doctor,
            NgayKham=self.visit_date - timedelta(days=1),
            GioBatDau=time(8, 0),
            GioKetThuc=time(9, 0),
            SoLuotToiDa=10,
            SoLuotDaDat=1,
        )
        future_slot = KhungGio.objects.create(
            MaKhungGio=make_slot_id(self.doctor.pk, self.visit_date + timedelta(days=1), time(8, 0)),
            MaBacSi=self.doctor,
            NgayKham=self.visit_date + timedelta(days=1),
            GioBatDau=time(8, 0),
            GioKetThuc=time(9, 0),
            SoLuotToiDa=10,
        )
        LichHen.objects.create(
            MaLichHen="LH999",
            MaBenhNhan=self.patient,
            MaKhungGio=booked_expired_slot,
            TrangThai=0,
        )
        booking = LichHen.objects.get(pk="LH999")

        cleanup_expired_slots(self.visit_date)

        self.assertFalse(KhungGio.objects.filter(pk=empty_expired_slot.pk).exists())
        self.assertTrue(KhungGio.objects.filter(pk=future_slot.pk, TrangThai=1).exists())
        self.assertTrue(KhungGio.objects.filter(pk=booked_expired_slot.pk, TrangThai=0).exists())
        booking.refresh_from_db()
        self.assertEqual(booking.MaKhungGio_id, booked_expired_slot.pk)

    def test_expired_empty_slot_linked_to_cancelled_appointment_is_kept_for_history(self):
        slot = self.slots[time(9, 0)]
        booking = LichHen.objects.create(
            MaLichHen="LH998",
            MaBenhNhan=self.patient,
            MaKhungGio=slot,
            TrangThai=2,
        )

        cleanup_expired_slots(self.visit_date + timedelta(days=1))

        booking.refresh_from_db()
        slot.refresh_from_db()
        self.assertEqual(booking.MaKhungGio_id, slot.pk)
        self.assertEqual(slot.TrangThai, 0)

    def test_slot_capacity_is_counted_per_date_and_other_slots_remain_open(self):
        self._login_patient()
        slot = self.slots[time(8, 0)]
        LichHen.objects.bulk_create([
            LichHen(
                MaLichHen=f"LH{index:03d}",
                MaBenhNhan=self.patient,
                MaKhungGio=slot,
                NgayKham=self.visit_date,
                ThoiGianKham=None,
                TrangThai=0,
            )
            for index in range(10)
        ])
        slot.SoLuotDaDat = 10
        slot.save(update_fields=["SoLuotDaDat"])

        options = self.client.get("/api/mobile/patient/appointment-options/")
        self.assertEqual(options.status_code, status.HTTP_200_OK)
        schedule_options = next(row for row in options.data["schedules"] if row["id"] == self.schedule.pk)
        self.assertEqual(schedule_options["servicePrice"], self.department.GiaDichVu)
        visit_day = next(row for row in schedule_options["availableDates"] if row["date"] == self.visit_date.isoformat())
        morning_slot = next(slot for slot in visit_day["availableSlots"] if slot["startTime"] == "08:00")
        next_slot = next(slot for slot in visit_day["availableSlots"] if slot["startTime"] == "09:00")
        self.assertEqual(schedule_options["note"], "Ca sáng")
        self.assertEqual(visit_day["remaining"], 30)
        self.assertFalse(morning_slot["available"])
        self.assertEqual(morning_slot["remaining"], 0)
        self.assertTrue(next_slot["available"])

        next_slot_response = self._post_with_csrf(
            "/api/mobile/patient/appointments/",
            {
                "slotId": self.slots[time(9, 0)].pk,
                "date": self.visit_date.isoformat(),
            },
        )
        self.assertEqual(next_slot_response.status_code, status.HTTP_201_CREATED)
        next_slot = self.slots[time(9, 0)]
        next_slot.refresh_from_db()
        self.assertEqual(next_slot.SoLuotDaDat, 1)

        full_slot_response = self._post_with_csrf(
            "/api/mobile/patient/appointments/",
            {
                "slotId": slot.pk,
                "date": self.visit_date.isoformat(),
            },
        )
        self.assertEqual(full_slot_response.status_code, status.HTTP_409_CONFLICT)

    def test_slots_are_loaded_from_models_without_a_shift_level_capacity(self):
        self._login_patient()
        afternoon_schedule = LichLamViec.objects.create(
            MaLichLamViec="LLV002",
            MaBacSi=self.doctor,
            Thu=self.schedule.Thu,
            GioBatDau=time(13, 30),
            GioKetThuc=time(16, 30),
            GhiChu="Ca chiều",
            TrangThai=1,
        )
        afternoon_slots = []
        for index, start_time in enumerate((time(13, 30), time(14, 30), time(15, 30)), start=1):
            afternoon_slots.append(KhungGio.objects.create(
                MaKhungGio=make_slot_id(self.doctor.pk, self.visit_date, start_time),
                MaBacSi=self.doctor,
                NgayKham=self.visit_date,
                GioBatDau=start_time,
                GioKetThuc=(datetime.combine(self.visit_date, start_time) + timedelta(hours=1)).time(),
                SoLuotToiDa=10,
            ))
        morning_slot_starts = (time(8, 0), time(9, 0), time(10, 0), time(11, 0))
        LichHen.objects.bulk_create([
            LichHen(
                MaLichHen=f"LH{slot_index}{patient_index:02d}",
                MaBenhNhan=self.patient,
                MaKhungGio=self.slots[slot_start],
                NgayKham=self.visit_date,
                ThoiGianKham=None,
                TrangThai=0,
            )
            for slot_index, slot_start in enumerate(morning_slot_starts)
            for patient_index in range(10)
        ])
        for slot_start in morning_slot_starts:
            slot = self.slots[slot_start]
            slot.SoLuotDaDat = 10
            slot.save(update_fields=["SoLuotDaDat"])

        options = self.client.get("/api/mobile/patient/appointment-options/")
        self.assertEqual(options.status_code, status.HTTP_200_OK)
        morning_options = next(row for row in options.data["schedules"] if row["id"] == self.schedule.pk)
        self.assertEqual(morning_options["weekday"], WEEKDAY_LABELS[self.schedule.Thu])
        morning_date = next(row for row in morning_options["availableDates"] if row["date"] == self.visit_date.isoformat())
        self.assertEqual(morning_date["remaining"], 0)
        self.assertFalse(morning_date["available"])
        self.assertTrue(all(not slot["available"] for slot in morning_date["availableSlots"]))

        afternoon_options = next(row for row in options.data["schedules"] if row["id"] == afternoon_schedule.pk)
        afternoon_date = next(row for row in afternoon_options["availableDates"] if row["date"] == self.visit_date.isoformat())
        self.assertEqual(
            [slot["startTime"] for slot in afternoon_date["availableSlots"]],
            ["13:30", "14:30", "15:30"],
        )
        self.assertEqual(afternoon_date["availableSlots"][-1]["endTime"], "16:30")
        self.assertEqual(
            [slot["id"] for slot in afternoon_date["availableSlots"]],
            [slot.MaKhungGio for slot in afternoon_slots],
        )

        response = self._post_with_csrf(
            "/api/mobile/patient/appointments/",
            {
                "slotId": self.slots[time(8, 0)].pk,
                "date": self.visit_date.isoformat(),
            },
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_inactive_slot_is_not_offered_or_bookable(self):
        self._login_patient()
        slot = self.slots[time(8, 0)]
        slot.TrangThai = 0
        slot.save(update_fields=["TrangThai"])

        options = self.client.get("/api/mobile/patient/appointment-options/")
        self.assertEqual(options.status_code, status.HTTP_200_OK)
        visit_days = [
            date_row
            for schedule_options in options.data["schedules"]
            for date_row in schedule_options["availableDates"]
            if date_row["date"] == self.visit_date.isoformat()
        ]
        listed_slots = [
            slot_row["id"]
            for visit_day in visit_days
            for slot_row in visit_day["availableSlots"]
        ]
        self.assertNotIn(slot.pk, listed_slots)

        response = self._post_with_csrf(
            "/api/mobile/patient/appointments/",
            {"slotId": slot.pk, "date": self.visit_date.isoformat()},
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_booking_uses_slot_model_capacity(self):
        self._login_patient()
        slot = self.slots[time(8, 0)]
        slot.SoLuotToiDa = 2
        slot.save(update_fields=["SoLuotToiDa"])
        LichHen.objects.bulk_create([
            LichHen(
                MaLichHen=f"LH{index:03d}",
                MaBenhNhan=self.patient,
                MaKhungGio=slot,
                NgayKham=self.visit_date,
                ThoiGianKham=None,
                TrangThai=0,
            )
            for index in range(2)
        ])
        slot.SoLuotDaDat = 2
        slot.save(update_fields=["SoLuotDaDat"])

        options = self.client.get("/api/mobile/patient/appointment-options/")
        schedule_options = next(row for row in options.data["schedules"] if row["id"] == self.schedule.pk)
        visit_day = next(row for row in schedule_options["availableDates"] if row["date"] == self.visit_date.isoformat())
        first_slot = next(row for row in visit_day["availableSlots"] if row["startTime"] == "08:00")
        self.assertFalse(first_slot["available"])
        self.assertEqual(first_slot["remaining"], 0)

        response = self._post_with_csrf(
            "/api/mobile/patient/appointments/",
            {
                "slotId": slot.pk,
                "date": self.visit_date.isoformat(),
            },
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_booking_options_and_creation_are_limited_to_three_months(self):
        self._login_patient()
        options = self.client.get("/api/mobile/patient/appointment-options/")
        self.assertEqual(options.status_code, status.HTTP_200_OK)
        schedule_options = next(row for row in options.data["schedules"] if row["id"] == self.schedule.pk)
        dates = [date.fromisoformat(row["date"]) for row in schedule_options["availableDates"]]
        today = timezone.localdate()
        window_start, cutoff = booking_window(today)
        self.assertEqual(dates, [self.visit_date])
        self.assertGreaterEqual(min(dates), today)
        self.assertLessEqual(max(dates), cutoff)
        generated_slots = KhungGio.objects.filter(
            MaBacSi=self.doctor,
            NgayKham__range=(window_start, cutoff),
        )
        self.assertEqual(generated_slots.count(), len(self.slots))
        for day in schedule_options["availableDates"]:
            self.assertTrue(all(
                KhungGio.objects.filter(
                    pk=slot["id"],
                    MaBacSi=self.doctor,
                    NgayKham=day["date"],
                ).exists()
                for slot in day["availableSlots"]
            ))

        response = self._post_with_csrf(
            "/api/mobile/patient/appointments/",
            {
                "slotId": self.slots[time(9, 0)].pk,
                "date": (cutoff + timedelta(days=1)).isoformat(),
            },
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_booking_creates_visit_and_patient_can_save_precheckin_intake(self):
        self._login_patient()
        response = self._post_with_csrf(
            "/api/mobile/patient/appointments/",
            {
                "slotId": self.slots[time(9, 0)].pk,
                "date": self.visit_date.isoformat(),
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        booking = LichHen.objects.get(pk=response.data["id"])
        self.assertEqual(booking.TrangThai, 0)
        self.assertEqual(booking.MaKhungGio, self.slots[time(9, 0)])
        self.assertIsNone(booking.ThoiGianKham)
        appointment_fields = {field.name for field in LichHen._meta.fields}
        self.assertNotIn("MaBacSi", appointment_fields)
        self.assertNotIn("GioKetThuc", appointment_fields)
        visit = PhienKham.objects.get(MaLichHen=booking.pk)
        self.assertEqual(response.data["sessionId"], visit.pk)
        self.assertEqual(visit.MaBenhNhan, self.patient)
        self.assertEqual(visit.MaBacSi, self.doctor)
        self.assertIsNone(visit.MaTiepTan)
        self.assertIsNone(visit.ThoiGianBatDau)
        self.assertIsNone(visit.ThoiGianKetThuc)
        appointment_fields = {field.name for field in LichHen._meta.fields}
        schedule_fields = {field.name for field in LichLamViec._meta.fields}
        slot_fields = {field.name for field in KhungGio._meta.fields}
        self.assertNotIn("MaLichLamViec", appointment_fields)
        self.assertNotIn("LyDoKham", appointment_fields)
        self.assertNotIn("BenhNen", appointment_fields)
        self.assertNotIn("SoLuotToiDa", schedule_fields)
        self.assertNotIn("MaLichLamViec", slot_fields)
        self.assertIn("MaBacSi", slot_fields)
        self.assertIn("NgayKham", slot_fields)
        self.assertIn("SoLuotDaDat", slot_fields)
        self.assertNotIn("reason", response.data)
        self.assertFalse(PhieuTuKhai.objects.filter(MaPhienKham=visit).exists())

        intake_response = self._put_with_csrf(
            f"/api/mobile/patient/sessions/{visit.pk}/intake/",
            {
                "TrieuChung": "Headache in the morning",
                "CanNang": "58",
                "ChieuCao": "162",
                "DiUng": "",
                "ThuocDangSuDung": "",
                "GhiChu": "Patient must not set the nurse note",
            },
        )

        self.assertEqual(intake_response.status_code, status.HTTP_200_OK)
        self.assertNotIn("note", intake_response.data["item"])
        intake = PhieuTuKhai.objects.get(MaPhienKham=visit)
        self.assertEqual(intake.TrangThaiXacNhan, 0)
        self.assertEqual(intake.TrieuChung, "Headache in the morning")
        self.assertEqual(intake_response.data["item"]["weight"], "58")
        self.assertEqual(intake_response.data["item"]["height"], "162")

        self._login_reception()
        reception_list = self.client.get(f"/api/staff/appointments/?date={self.visit_date.isoformat()}")
        self.assertEqual(reception_list.status_code, status.HTTP_200_OK)
        appointment_row = next(row for row in reception_list.data if row["id"] == response.data["id"])
        self.assertEqual(appointment_row["sessionId"], visit.pk)
        self.assertNotIn("reason", appointment_row)
        self.assertTrue(appointment_row["canCheckIn"])

        checkin = self._post_with_csrf(
            f"/api/staff/appointments/{response.data['id']}/check-in/",
            {},
        )
        self.assertEqual(checkin.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(checkin.data["session"]["checkedInAt"])
        visit.refresh_from_db()
        booking.refresh_from_db()
        self.assertEqual(booking.TrangThai, 1)
        self.assertIsNotNone(visit.ThoiGianBatDau)
        self.assertEqual(booking.ThoiGianKham, visit.ThoiGianBatDau)
        self.assertIsNone(visit.ThoiGianKetThuc)
        self._login_nurse()
        nurse_queue = self.client.get("/api/staff/sessions/")
        self.assertEqual(nurse_queue.status_code, status.HTTP_200_OK)
        self.assertTrue(any(row["session"]["id"] == visit.pk for row in nurse_queue.data))
        nurse_detail = self.client.get(f"/api/staff/sessions/{visit.pk}/")
        self.assertNotIn("note", nurse_detail.data["intake"])
        self._login_patient()
        locked_read = self.client.get(f"/api/mobile/patient/sessions/{visit.pk}/intake/")
        self.assertEqual(locked_read.status_code, status.HTTP_403_FORBIDDEN)
        locked_update = self._put_with_csrf(
            f"/api/mobile/patient/sessions/{visit.pk}/intake/",
            {"TrieuChung": "Changed after check-in"},
        )
        self.assertEqual(locked_update.status_code, status.HTTP_403_FORBIDDEN)
        intake.refresh_from_db()
        self.assertEqual(intake.TrieuChung, "Headache in the morning")

    def test_reception_walkin_creates_unlinked_patient_without_fake_appointment(self):
        self._login_reception()
        now = timezone.localtime()
        self.schedule.Thu = weekday_code_for_date(now.date())
        self.schedule.GioBatDau = time.min
        self.schedule.GioKetThuc = time.max
        self.schedule.save(update_fields=["Thu", "GioBatDau", "GioKetThuc"])
        response = self._post_with_csrf(
            "/api/staff/walk-ins/",
            {
                "patient": {
                    "HoTen": "Walk In Patient",
                    "NgaySinh": "1995-05-10",
                    "GioiTinh": 1,
                    "SoDienThoai": "0900000008",
                    "CCCD": "012345678902",
                    "DiaChi": "Walk-in address",
                },
                "doctorId": self.doctor.pk,
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data["queueTicket"].startswith("TN-"))
        patient = BenhNhan.objects.get(CCCD="012345678902")
        self.assertIsNone(patient.MaTaiKhoan)
        self.assertEqual(patient.SoDienThoai, "0900000008")
        self.assertNotIn("account", response.data)
        visit = PhienKham.objects.get(pk=response.data["sessionId"])
        self.assertIsNone(visit.MaLichHen)
        self.assertEqual(visit.MaTiepTan, self.receptionist)
        self.assertFalse(PhieuTuKhai.objects.filter(MaPhienKham=visit).exists())
        self.assertFalse(SinhHieu.objects.filter(MaPhienKham=visit).exists())
        self.assertTrue(
            NhatKyHeThong.objects.filter(HanhDong__startswith="STAFF:CREATE_WALK_IN_SESSION:").exists()
        )

    def test_reception_walkin_requires_phone_and_address_for_new_patient(self):
        self._login_reception()
        now = timezone.localtime()
        self.schedule.Thu = weekday_code_for_date(now.date())
        self.schedule.GioBatDau = time.min
        self.schedule.GioKetThuc = time.max
        self.schedule.save(update_fields=["Thu", "GioBatDau", "GioKetThuc"])

        for patient_data in (
            {
                "HoTen": "Walk In Patient",
                "NgaySinh": "1995-05-10",
                "GioiTinh": 1,
                "CCCD": "012345678903",
                "DiaChi": "Walk-in address",
            },
            {
                "HoTen": "Walk In Patient",
                "NgaySinh": "1995-05-10",
                "GioiTinh": 1,
                "SoDienThoai": "0900000009",
                "CCCD": "012345678903",
                "DiaChi": "   ",
            },
        ):
            response = self._post_with_csrf(
                "/api/staff/walk-ins/",
                {"patient": patient_data, "doctorId": self.doctor.pk},
            )

            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("Vui lòng nhập đầy đủ", response.data["detail"])
        self.assertFalse(BenhNhan.objects.filter(CCCD="012345678903").exists())

    def test_reception_doctor_directory_only_returns_doctors_currently_on_duty(self):
        self._login_reception()
        now = timezone.localtime()
        self.schedule.Thu = weekday_code_for_date(now.date())
        self.schedule.GioBatDau = time.min
        self.schedule.GioKetThuc = time.max
        self.schedule.save(update_fields=["Thu", "GioBatDau", "GioKetThuc"])

        doctor_role = VaiTro.objects.get(pk="BS")
        second_doctor_account = self._staff_account("NS004", "doctor2", doctor_role)
        BacSi.objects.create(
            MaBacSi="BS002",
            MaTaiKhoan=second_doctor_account,
            MaKhoa=self.department,
            HoTen="Doctor Without Current Shift",
            Email="doctor2@example.test",
            SoDienThoai="0900000004",
            ChuyenMon="Tim mạch",
            HocVi="Bác sĩ",
            SoChungChi="TEST-002",
            Hinh="",
        )

        response = self.client.get("/api/staff/doctors/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([doctor["id"] for doctor in response.data], [self.doctor.pk])

    def test_reception_cannot_create_walkin_with_doctor_outside_current_shift(self):
        self._login_reception()
        now = timezone.localtime()
        self.schedule.Thu = weekday_code_for_date(now.date() + timedelta(days=1))
        self.schedule.save(update_fields=["Thu"])

        response = self._post_with_csrf(
            "/api/staff/walk-ins/",
            {"patientId": self.patient.pk, "doctorId": self.doctor.pk},
        )

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("không có lịch làm việc", response.data["detail"])
        self.assertFalse(PhienKham.objects.filter(MaBenhNhan=self.patient).exists())

    def test_reception_can_create_patient_profile_without_account(self):
        self._login_reception()
        response = self._post_with_csrf(
            "/api/staff/patients/",
            {
                "patient": {
                    "HoTen": "Unlinked Patient",
                    "NgaySinh": "1992-03-04",
                    "GioiTinh": 1,
                    "CCCD": "112345678902",
                    "DiaChi": "Test address",
                    "Email": "",
                },
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        patient = BenhNhan.objects.get(CCCD="112345678902")
        self.assertIsNone(patient.MaTaiKhoan)
        self.assertEqual(patient.SoDienThoai, "")
        self.assertNotIn("account", response.data)

        second_response = self._post_with_csrf(
            "/api/staff/patients/",
            {
                "patient": {
                    "HoTen": "Second Patient",
                    "NgaySinh": "1993-03-04",
                    "GioiTinh": 1,
                    "CCCD": "212345678902",
                    "DiaChi": "Another address",
                    "Email": "",
                },
            },
        )

        self.assertEqual(second_response.status_code, status.HTTP_201_CREATED, second_response.data)
        self.assertEqual(BenhNhan.objects.get(CCCD="212345678902").SoDienThoai, "")

    def test_checkin_reuses_visit_and_nurse_saves_calculated_vitals(self):
        booking = LichHen.objects.create(
            MaLichHen="LH001",
            MaBenhNhan=self.patient,
            MaKhungGio=self.slots[time(9, 0)],
            NgayKham=self.visit_date,
            ThoiGianKham=None,
            TrangThai=0,
        )
        slot = self.slots[time(9, 0)]
        slot.SoLuotDaDat = 1
        slot.save(update_fields=["SoLuotDaDat"])
        visit = PhienKham.objects.create(
            MaPhienKham="PK001",
            MaBenhNhan=self.patient,
            MaBacSi=self.doctor,
            MaLichHen=booking.pk,
            TrangThai=0,
        )

        self._login_reception()
        checkin = self._post_with_csrf(
            f"/api/staff/appointments/{booking.pk}/check-in/",
            {},
        )
        self.assertEqual(checkin.status_code, status.HTTP_200_OK)
        self.assertTrue(checkin.data["queueTicket"].startswith("TN-"))
        self.assertEqual(PhienKham.objects.filter(MaLichHen=booking.pk).count(), 1)
        booking.refresh_from_db()
        self.assertEqual(booking.TrangThai, 1)
        visit.refresh_from_db()
        self.assertEqual(visit.MaTiepTan, self.receptionist)

        self._login_nurse()
        unconfirmed_vitals = self._put_with_csrf(
            f"/api/staff/sessions/{visit.pk}/vitals/",
            {},
        )
        self.assertEqual(unconfirmed_vitals.status_code, status.HTTP_409_CONFLICT)
        blank_intake = self._put_with_csrf(
            f"/api/staff/sessions/{visit.pk}/intake/",
            {
                "TrieuChung": None,
                "CanNang": "",
                "ChieuCao": None,
                "DiUng": "",
                "ThuocDangSuDung": None,
                "GhiChu": "Nurse-observed context belongs with vitals",
                "confirm": True,
            },
        )
        self.assertEqual(blank_intake.status_code, status.HTTP_200_OK)
        self.assertNotIn("note", blank_intake.data["item"])
        self.assertIsNone(blank_intake.data["item"]["symptoms"])
        self.assertEqual(blank_intake.data["item"]["weight"], "")
        self.assertIsNone(blank_intake.data["item"]["height"])
        self.assertTrue(blank_intake.data["item"]["confirmed"])
        intake = self._put_with_csrf(
            f"/api/staff/sessions/{visit.pk}/intake/",
            {
                "TrieuChung": "Patient reported symptoms",
                "CanNang": "70",
                "ChieuCao": "170",
                "DiUng": "Không ghi nhận",
                "ThuocDangSuDung": "Không sử dụng",
                "GhiChu": "",
                "confirm": True,
            },
        )
        self.assertEqual(intake.status_code, status.HTTP_200_OK)
        self.assertNotIn("note", intake.data["item"])
        self.assertEqual(intake.data["item"]["weight"], "70")
        self.assertEqual(intake.data["item"]["height"], "170")
        detail = self.client.get(f"/api/staff/sessions/{visit.pk}/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertTrue(detail.data["session"]["nurseCanEdit"])
        self.assertIsNotNone(detail.data["session"]["nurseEditDeadline"])
        self.assertEqual(detail.data["intake"]["weight"], "70")
        self.assertEqual(detail.data["intake"]["height"], "170")

        vitals = self._put_with_csrf(
            f"/api/staff/sessions/{visit.pk}/vitals/",
            {
                "HuyetApTamThu": "120",
                "HuyetApTamTruong": "80",
                "NhipTim": "72",
                "NhietDo": "36.8",
                "SpO2": "98",
                "CanNang": "72",
                "ChieuCao": "172",
                "GhiChu": "Pulse elevated; patient reports regular strength training.",
            },
        )

        self.assertEqual(vitals.status_code, status.HTTP_200_OK)
        self.assertEqual(vitals.data["item"]["note"], "Pulse elevated; patient reports regular strength training.")
        self.assertEqual(vitals.data["item"]["weight"], "72")
        self.assertEqual(vitals.data["item"]["height"], "172")
        self.assertNotIn("source", vitals.data["item"])
        record = SinhHieu.objects.get(MaPhienKham=visit)
        self.assertEqual(record.MaDieuDuong, self.nurse)
        self.assertEqual(record.CanNang, "72")
        self.assertEqual(record.ChieuCao, "172")
        self.assertEqual(record.BMI, "24.3")
        record.MaDieuDuong = None
        record.save(update_fields=["MaDieuDuong"])
        nurse_detail = self.client.get(f"/api/staff/sessions/{visit.pk}/")
        self.assertEqual(nurse_detail.data["vitals"]["note"], "Pulse elevated; patient reports regular strength training.")
        self.assertEqual(nurse_detail.data["vitals"]["nurseName"], self.nurse.HoTen)
        self._login_doctor()
        doctor_detail = self.client.get(f"/api/staff/sessions/{visit.pk}/")
        self.assertEqual(doctor_detail.status_code, status.HTTP_200_OK)
        self.assertEqual(doctor_detail.data["vitals"]["note"], "Pulse elevated; patient reports regular strength training.")
        self.assertEqual(doctor_detail.data["vitals"]["nurseName"], self.nurse.HoTen)

    def test_nurse_cannot_edit_intake_or_vitals_after_24_hours_from_checkin(self):
        visit = PhienKham.objects.create(
            MaPhienKham="PK024",
            MaBenhNhan=self.patient,
            MaBacSi=self.doctor,
            MaTiepTan=self.receptionist,
            ThoiGianBatDau=timezone.now() - timedelta(hours=25),
            TrangThai=1,
        )
        PhieuTuKhai.objects.create(
            MaPhieuTuKhai="PTK024",
            MaPhienKham=visit,
            TrieuChung="Original symptoms",
            TrangThaiXacNhan=1,
        )
        SinhHieu.objects.create(
            MaSinhHieu="SH024",
            MaPhienKham=visit,
            MaDieuDuong=self.nurse,
            HuyetApTamThu="120",
            HuyetApTamTruong="80",
            NhipTim="72",
            NhietDo="36.8",
            SpO2="98",
            CanNang="70",
            ChieuCao="170",
            BMI="24.2",
        )
        self._login_nurse()

        detail = self.client.get(f"/api/staff/sessions/{visit.pk}/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertFalse(detail.data["session"]["nurseCanEdit"])
        self.assertIn("24 giờ", detail.data["session"]["nurseEditLockReason"])

        intake = self._put_with_csrf(
            f"/api/staff/sessions/{visit.pk}/intake/",
            {"TrieuChung": "Changed symptoms", "confirm": True},
        )
        vitals = self._put_with_csrf(
            f"/api/staff/sessions/{visit.pk}/vitals/",
            {
                "HuyetApTamThu": "130",
                "HuyetApTamTruong": "85",
                "NhipTim": "80",
                "NhietDo": "37",
                "SpO2": "97",
                "CanNang": "72",
                "ChieuCao": "171",
                "GhiChu": "Changed note",
            },
        )

        self.assertEqual(intake.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(vitals.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(PhieuTuKhai.objects.get(MaPhienKham=visit).TrieuChung, "Original symptoms")
        self.assertEqual(SinhHieu.objects.get(MaPhienKham=visit).HuyetApTamThu, "120")

    def test_any_nurse_can_access_and_measure_a_checked_in_visit(self):
        booking = LichHen.objects.create(
            MaLichHen="LH010",
            MaBenhNhan=self.patient,
            MaKhungGio=self.slots[time(9, 0)],
            NgayKham=self.visit_date,
            ThoiGianKham=None,
            TrangThai=0,
        )
        visit = PhienKham.objects.create(
            MaPhienKham="PK010",
            MaBenhNhan=self.patient,
            MaBacSi=self.doctor,
            MaLichHen=booking.pk,
            TrangThai=0,
        )

        self._login_reception()
        checkin = self._post_with_csrf(f"/api/staff/appointments/{booking.pk}/check-in/", {})
        self.assertEqual(checkin.status_code, status.HTTP_200_OK)

        other_department = KhoaChuyenKhoa.objects.create(
            MaKhoa="K002",
            TenKhoa="Nội tổng quát",
            MoTa="Other test department",
            TrangThai=1,
        )
        other_nurse_account = self._staff_account(
            "NS004",
            "other-nurse",
            self.nurse.MaTaiKhoan.MaVaiTro,
        )
        other_nurse = DieuDuong.objects.create(
            MaDieuDuong="DD002",
            MaTaiKhoan=other_nurse_account,
            MaKhoa=other_department,
            HoTen="Other Department Nurse",
            Email="other-nurse@example.test",
            SoDienThoai="0900000004",
        )
        self._post_with_csrf(
            "/api/TaiKhoanNhanSu/login/",
            {"TenDangNhap": "other-nurse", "MatKhau": "other-nurse-password"},
        )

        queue = self.client.get("/api/staff/sessions/")
        self.assertEqual(queue.status_code, status.HTTP_200_OK)
        queued_visit = next(item for item in queue.data if item["session"]["id"] == visit.pk)
        self.assertEqual(queued_visit["session"]["patientId"], self.patient.pk)

        intake = self._put_with_csrf(
            f"/api/staff/sessions/{visit.pk}/intake/",
            {
                "TrieuChung": "Symptoms recorded by another-department nurse",
                "CanNang": "70",
                "ChieuCao": "170",
                "DiUng": "Không ghi nhận",
                "ThuocDangSuDung": "Không sử dụng",
                "GhiChu": "",
                "confirm": True,
            },
        )
        self.assertEqual(intake.status_code, status.HTTP_200_OK)
        vitals = self._put_with_csrf(
            f"/api/staff/sessions/{visit.pk}/vitals/",
            {
                "HuyetApTamThu": "120",
                "HuyetApTamTruong": "80",
                "NhipTim": "72",
                "NhietDo": "36.8",
                "SpO2": "98",
                "CanNang": "70",
                "ChieuCao": "170",
            },
        )
        self.assertEqual(vitals.status_code, status.HTTP_200_OK)
        self.assertEqual(vitals.data["item"]["nurseId"], other_nurse.pk)
        self.assertEqual(SinhHieu.objects.get(MaPhienKham=visit).MaDieuDuong, other_nurse)

    def test_nurse_handoff_and_doctor_conclusion_use_the_same_unverified_visit(self):
        self.department.GiaDichVu = 220000
        self.department.save(update_fields=["GiaDichVu"])
        booking = LichHen.objects.create(
            MaLichHen="LH002",
            MaBenhNhan=self.patient,
            MaKhungGio=self.slots[time(10, 0)],
            NgayKham=self.visit_date,
            ThoiGianKham=None,
            TrangThai=0,
        )
        visit = PhienKham.objects.create(
            MaPhienKham="PK002",
            MaBenhNhan=self.patient,
            MaBacSi=self.doctor,
            MaLichHen=booking.pk,
            TrangThai=0,
        )

        self._login_reception()
        checkin = self._post_with_csrf(f"/api/staff/appointments/{booking.pk}/check-in/", {})
        self.assertEqual(checkin.status_code, status.HTTP_200_OK)

        self._login_doctor()
        self.assertEqual(
            self.client.get(f"/api/staff/sessions/{visit.pk}/").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertTrue(NhatKyHeThong.objects.filter(HanhDong="ACCESS_DENIED").exists())
        self.assertEqual(
            self._put_with_csrf(f"/api/staff/sessions/{visit.pk}/vitals/", {}).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self._login_nurse()
        nurse_detail = self.client.get(f"/api/staff/sessions/{visit.pk}/")
        self.assertEqual(nurse_detail.status_code, status.HTTP_200_OK)
        self.assertNotIn("histories", nurse_detail.data["patient"])
        self.assertNotIn("medicalSummary", nurse_detail.data["patient"])
        self.assertEqual(nurse_detail.data["previousVisits"], [])
        intake = self._put_with_csrf(
            f"/api/staff/sessions/{visit.pk}/intake/",
            {
                "TrieuChung": "Đau đầu",
                "CanNang": "70",
                "ChieuCao": "170",
                "DiUng": "Không ghi nhận",
                "ThuocDangSuDung": "Không sử dụng",
                "GhiChu": "",
                "confirm": True,
            },
        )
        self.assertEqual(intake.status_code, status.HTTP_200_OK)
        self.assertTrue(intake.data["item"]["confirmed"])
        vitals = self._put_with_csrf(
            f"/api/staff/sessions/{visit.pk}/vitals/",
            {
                "HuyetApTamThu": "120",
                "HuyetApTamTruong": "80",
                "NhipTim": "72",
                "NhietDo": "36.8",
                "SpO2": "98",
                "CanNang": "70",
                "ChieuCao": "170",
            },
        )
        self.assertEqual(vitals.status_code, status.HTTP_200_OK)

        self._login_doctor()
        detail = self.client.get(f"/api/staff/sessions/{visit.pk}/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertTrue(detail.data["intake"]["confirmed"])
        self.assertTrue(detail.data["vitals"])
        conclusion = self._put_with_csrf(
            f"/api/staff/sessions/{visit.pk}/conclusion/",
            {
                "KetQuaKham": "Kết quả khám minh họa",
                "ChanDoan": "Chẩn đoán minh họa",
                "HuongDieuTri": None,
                "LoiDan": "",
                "complete": True,
            },
        )

        self.assertEqual(conclusion.status_code, status.HTTP_200_OK)
        self.assertIsNone(conclusion.data["item"]["treatment"])
        self.assertEqual(conclusion.data["item"]["advice"], "")
        saved_conclusion = KetQuaKham.objects.get(MaPhienKham=visit)
        self.assertIsNone(saved_conclusion.HuongDieuTri)
        self.assertEqual(saved_conclusion.LoiDan, "")
        self.assertTrue(conclusion.data["unverifiedDemoData"])
        visit.refresh_from_db()
        self.assertEqual(visit.TrangThai, 2)
        self.assertIsNotNone(visit.ThoiGianBatDau)
        self.assertIsNotNone(visit.ThoiGianKetThuc)
        self.assertGreaterEqual(visit.ThoiGianKetThuc, visit.ThoiGianBatDau)
        bill = HoaDon.objects.get(MaPhienKham=visit)
        self.assertEqual(bill.TrangThai, HoaDon.CAN_THANH_TOAN)
        self.assertEqual(bill.TongTien, 220000)

        original_created_at = saved_conclusion.NgayLap
        original_completed_at = visit.ThoiGianKetThuc
        detail = self.client.get(f"/api/staff/sessions/{visit.pk}/")
        self.assertTrue(detail.data["conclusion"]["canEdit"])
        self.assertNotIn("medicalSummary", detail.data["patient"])
        correction = self._put_with_csrf(
            f"/api/staff/sessions/{visit.pk}/conclusion/",
            {
                "KetQuaKham": "Kết quả khám đã chỉnh sửa",
                "ChanDoan": "Chẩn đoán đã chỉnh sửa",
                "HuongDieuTri": None,
                "LoiDan": "",
                "complete": False,
            },
        )
        self.assertEqual(correction.status_code, status.HTTP_200_OK)
        self.assertEqual(correction.data["sessionStatus"], 2)
        saved_conclusion.refresh_from_db()
        self.assertEqual(saved_conclusion.KetQuaKham, "Kết quả khám đã chỉnh sửa")
        self.assertEqual(saved_conclusion.NgayLap, original_created_at)
        visit.refresh_from_db()
        self.assertEqual(visit.TrangThai, 2)
        self.assertEqual(visit.ThoiGianKetThuc, original_completed_at)

        yesterday = timezone.make_aware(
            datetime.combine(timezone.localdate() - timedelta(days=1), time(12, 0))
        )
        KetQuaKham.objects.filter(pk=saved_conclusion.pk).update(NgayLap=yesterday)
        expired_detail = self.client.get(f"/api/staff/sessions/{visit.pk}/")
        self.assertFalse(expired_detail.data["conclusion"]["canEdit"])
        expired_edit = self._put_with_csrf(
            f"/api/staff/sessions/{visit.pk}/conclusion/",
            {
                "KetQuaKham": "Không được lưu thay đổi cũ",
                "ChanDoan": "Không được lưu thay đổi cũ",
                "complete": False,
            },
        )
        self.assertEqual(expired_edit.status_code, status.HTTP_409_CONFLICT)
        saved_conclusion.refresh_from_db()
        self.assertEqual(saved_conclusion.KetQuaKham, "Kết quả khám đã chỉnh sửa")

        self._login_patient()
        overview = self.client.get("/api/mobile/patient/overview/")
        self.assertEqual(overview.status_code, status.HTTP_200_OK)
        health_metrics = {
            metric["label"]: metric
            for metric in overview.data["healthMetrics"]
        }
        self.assertEqual(health_metrics["Nhiệt độ"]["value"], "36.8")
        self.assertEqual(health_metrics["Nhiệt độ"]["unit"], "°C")
        self.assertEqual(health_metrics["SpO₂"]["value"], "98")
        self.assertEqual(health_metrics["SpO₂"]["unit"], "%")
        patient_record = next(item for item in overview.data["medicalRecords"] if item["id"] == visit.pk)
        self.assertEqual(patient_record["exam"], "Kết quả khám đã chỉnh sửa")
        self.assertEqual(patient_record["diagnosis"], "Chẩn đoán đã chỉnh sửa")
        self.assertTrue(patient_record["unverifiedDemoData"])
        invoices = self.client.get("/api/mobile/patient/invoices/")
        self.assertEqual(invoices.status_code, status.HTTP_200_OK)
        self.assertEqual(invoices.data[0]["sessionId"], visit.pk)
        self.assertEqual(invoices.data[0]["status"], HoaDon.CAN_THANH_TOAN)

    def test_patient_appointment_list_uses_slot_for_schedule_and_visit_for_doctor(self):
        booking = LichHen.objects.create(
            MaLichHen="LH040",
            MaBenhNhan=self.patient,
            MaKhungGio=self.slots[time(9, 0)],
            TrangThai=0,
        )
        self.slots[time(9, 0)].SoLuotDaDat = 1
        self.slots[time(9, 0)].save(update_fields=["SoLuotDaDat"])
        PhienKham.objects.create(
            MaPhienKham="PK040",
            MaBenhNhan=self.patient,
            MaBacSi=self.doctor,
            MaLichHen=booking.pk,
            TrangThai=0,
        )

        self._login_patient()
        response = self.client.get("/api/mobile/patient/appointments/")
        appointment = next(
            item for item in response.data if item["id"] == booking.pk
        )

        self.assertEqual(appointment["date"], self.visit_date.strftime("%d/%m/%Y"))
        self.assertEqual(appointment["time"], "09:00")
        self.assertEqual(appointment["scheduleTime"], "09:00 - 10:00")
        self.assertEqual(appointment["doctor"], self.doctor.HoTen)
        self.assertEqual(appointment["slotId"], self.slots[time(9, 0)].pk)
        self.assertIsNone(appointment["checkedInAt"])
        self.assertTrue(appointment["bookedAt"])

        cleanup_expired_slots(self.visit_date + timedelta(days=1))
        response = self.client.get("/api/mobile/patient/appointments/")
        appointment = next(item for item in response.data if item["id"] == booking.pk)
        self.assertEqual(appointment["date"], self.visit_date.strftime("%d/%m/%Y"))
        self.assertEqual(appointment["time"], "09:00")
        self.assertEqual(appointment["scheduleTime"], "09:00 - 10:00")
        self.assertEqual(appointment["doctor"], self.doctor.HoTen)
        self.assertEqual(appointment["slotId"], self.slots[time(9, 0)].pk)

    def test_booking_window_covers_current_and_next_two_calendar_months(self):
        self.assertEqual(
            booking_window(date(2026, 12, 6)),
            (date(2026, 12, 6), date(2027, 2, 28)),
        )

    def test_doctor_detail_contains_only_three_most_recent_prior_visits(self):
        current_visit = PhienKham.objects.create(
            MaPhienKham="PK100",
            MaBenhNhan=self.patient,
            MaBacSi=self.doctor,
            TrangThai=0,
        )
        current_visit.refresh_from_db()
        earlier_visits = []
        for index in range(1, 5):
            visit = PhienKham.objects.create(
                MaPhienKham=f"PK20{index}",
                MaBenhNhan=self.patient,
                MaBacSi=self.doctor,
                ThoiGianKetThuc=timezone.now() - timedelta(days=5 - index),
                TrangThai=2,
            )
            KetQuaKham.objects.create(
                MaKetQua=f"KQ20{index}",
                MaPhienKham=visit,
                KetQuaKham=f"Exam {index}",
                ChanDoan=f"Diagnosis {index}",
                HuongDieuTri=f"Treatment {index}",
                LoiDan=f"Advice {index}",
            )
            earlier_visits.append(visit)

        details = _visit_detail(current_visit)

        self.assertEqual(len(details["previousVisits"]), 3)
        self.assertEqual(
            [visit["id"] for visit in details["previousVisits"]],
            [visit.pk for visit in reversed(earlier_visits[1:])],
        )

    def test_patient_cancels_then_books_a_new_appointment_and_visit(self):
        slot = self.slots[time(9, 0)]
        booking = LichHen.objects.create(
            MaLichHen="LH003",
            MaBenhNhan=self.patient,
            MaKhungGio=slot,
            TrangThai=0,
        )
        slot.SoLuotDaDat = 1
        slot.save(update_fields=["SoLuotDaDat"])
        visit = PhienKham.objects.create(
            MaPhienKham="PK003",
            MaBenhNhan=self.patient,
            MaBacSi=self.doctor,
            MaLichHen=booking.pk,
            TrangThai=0,
        )

        self._login_patient()
        legacy_reschedule = self._post_with_csrf(
            f"/api/mobile/patient/appointments/{booking.pk}/reschedule/",
            {"scheduleId": self.schedule.pk, "date": self.visit_date.isoformat(), "time": "10:00"},
        )
        self.assertEqual(legacy_reschedule.status_code, status.HTTP_404_NOT_FOUND)

        cancellation = self._delete_with_csrf(f"/api/mobile/patient/appointments/{booking.pk}/")
        self.assertEqual(cancellation.status_code, status.HTTP_200_OK)
        booking.refresh_from_db()
        visit.refresh_from_db()
        self.assertEqual(booking.TrangThai, 2)
        self.assertEqual(visit.TrangThai, 3)
        slot.refresh_from_db()
        self.assertEqual(slot.SoLuotDaDat, 0)
        self.assertTrue(
            NhatKyHeThong.objects.filter(HanhDong__startswith="PATIENT:CANCEL_APPOINTMENT:").exists()
        )

        replacement = self._post_with_csrf(
            "/api/mobile/patient/appointments/",
            {
                "slotId": self.slots[time(9, 0)].pk,
                "date": self.visit_date.isoformat(),
            },
        )

        self.assertEqual(replacement.status_code, status.HTTP_201_CREATED)
        new_booking = LichHen.objects.get(pk=replacement.data["id"])
        new_visit = PhienKham.objects.get(MaLichHen=new_booking.pk)
        self.assertNotEqual(new_booking.pk, booking.pk)
        self.assertNotEqual(new_visit.pk, visit.pk)
        self.assertEqual(new_booking.TrangThai, 0)
        self.assertEqual(new_booking.MaKhungGio, slot)
        self.assertIsNone(new_booking.ThoiGianKham)
        slot.refresh_from_db()
        self.assertEqual(slot.SoLuotDaDat, 1)
        self.assertEqual(PhienKham.objects.filter(MaLichHen=booking.pk).count(), 1)
        self.assertEqual(PhienKham.objects.filter(MaLichHen=new_booking.pk).count(), 1)