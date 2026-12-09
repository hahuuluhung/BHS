from django.db import models

class KhoaChuyenKhoa(models.Model):
   MaKhoa = models.CharField(max_length=10, primary_key=True)
   TenKhoa = models.CharField(max_length=100, null=False)
   MoTa = models.CharField(max_length=200, null=False)
   GiaDichVu = models.PositiveBigIntegerField(default=150000)
   TrangThai = models.IntegerField(default=1)
   def __str__(self):
      return self.MaKhoa

class VaiTro(models.Model):
    MaVaiTro = models.CharField(max_length=10, primary_key=True)
    TenVaiTro = models.CharField(max_length=20, null=False)
    def __str__(self):
        return self.MaVaiTro

class BacSi(models.Model):
   MaBacSi = models.CharField(max_length=10, primary_key=True)
   MaTaiKhoan = models.OneToOneField("accounts.TaiKhoanNhanSu",on_delete=models.PROTECT,related_name="bacsi")
   MaKhoa = models.ForeignKey(KhoaChuyenKhoa, on_delete=models.PROTECT)
   HoTen = models.CharField(max_length=100)
   Email = models.CharField(max_length=100)
   SoDienThoai = models.CharField(max_length=10)
   ChuyenMon = models.CharField(max_length=100)
   HocVi = models.CharField(max_length=100)
   SoChungChi = models.CharField(max_length=20)
   NgayVaoLam = models.DateField(auto_now_add=True)
   Hinh = models.CharField(max_length=1000)
   def __str__(self):
      return self.MaBacSi

class DieuDuong(models.Model):
    MaDieuDuong = models.CharField(max_length=10, primary_key=True)
    MaTaiKhoan = models.OneToOneField("accounts.TaiKhoanNhanSu",on_delete=models.PROTECT,related_name="dieuduong")
    MaKhoa = models.ForeignKey(KhoaChuyenKhoa, on_delete=models.PROTECT, null=True)
    HoTen = models.CharField(max_length=100)
    Email = models.CharField(max_length=100)
    SoDienThoai = models.CharField(max_length=10)
    NgayVaoLam = models.DateField(auto_now_add=True)
    def __str__(self):
        return self.MaDieuDuong

class TiepTan(models.Model):
    MaTiepTan = models.CharField(max_length=10, primary_key=True)
    MaTaiKhoan = models.OneToOneField("accounts.TaiKhoanNhanSu",on_delete=models.PROTECT,related_name="tieptan")
    HoTen = models.CharField(max_length=100)
    Email = models.CharField(max_length=100)
    SoDienThoai = models.CharField(max_length=10)
    NgayVaoLam = models.DateField(auto_now_add=True)
    def __str__(self):
        return self.MaTiepTan