from decimal import Decimal

from django.test import TestCase

from src.accounts.models import TaiKhoanBenhNhan, TaiKhoanNhanSu
from src.medical_records.models import PhienKham
from src.organization.models import BacSi, KhoaChuyenKhoa, VaiTro
from src.patients.models import BenhNhan

from .models import HoaDon


class CompletedVisitInvoiceTests(TestCase):
    def test_completed_vaccination_visit_creates_zero_amount_invoice(self):
        department = KhoaChuyenKhoa.objects.create(
            MaKhoa="K014",
            TenKhoa="Tiêm chủng",
            MoTa="",
            GiaDichVu=0,
        )
        doctor_role = VaiTro.objects.create(MaVaiTro="BS", TenVaiTro="Bác sĩ")
        doctor_account = TaiKhoanNhanSu.objects.create(
            MaTaiKhoan="NS001",
            TenDangNhap="doctor-vaccination-test",
            MatKhau="hashed-password",
            MaVaiTro=doctor_role,
        )
        doctor = BacSi.objects.create(
            MaBacSi="BS001",
            MaTaiKhoan=doctor_account,
            MaKhoa=department,
            HoTen="Bác sĩ tiêm chủng",
            Email="doctor@example.test",
            SoDienThoai="0900000000",
            ChuyenMon="Tiêm chủng",
            HocVi="Bác sĩ",
            SoChungChi="CC001",
            Hinh="",
        )
        patient_account = TaiKhoanBenhNhan.objects.create(
            MaTaiKhoan="TKBN001",
            TenDangNhap="patient-vaccination-test",
            MatKhau="hashed-password",
        )
        patient = BenhNhan.objects.create(
            MaBenhNhan="BN001",
            MaTaiKhoan=patient_account,
            HoTen="Người bệnh thử",
            NgaySinh="1990-01-01",
            GioiTinh=0,
            CCCD="012345678901",
            SoDienThoai="0900000001",
            DiaChi="Địa chỉ thử",
            Email="patient@example.test",
        )

        visit = PhienKham.objects.create(
            MaPhienKham="PK001",
            MaBenhNhan=patient,
            MaBacSi=doctor,
            TrangThai=2,
        )

        invoice = HoaDon.objects.get(MaPhienKham=visit)

        self.assertEqual(invoice.TongTien, Decimal("0"))
        self.assertEqual(HoaDon.objects.filter(MaPhienKham=visit).count(), 1)