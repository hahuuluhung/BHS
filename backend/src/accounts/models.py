from django.db import models

class TaiKhoanQuanTri(models.Model):
   MaTaiKhoan = models.CharField(max_length=10, primary_key=True)
   TenDangNhap = models.CharField(max_length=20, null=False, unique=True)
   MatKhau = models.CharField(max_length=128, null=False)
   HoTen = models.CharField(max_length=100)
   Email = models.CharField(max_length=100)
   SoDienThoai = models.CharField(max_length=10)
   TrangThai = models.IntegerField(default=1)
   def __str__(self):
      return self.MaTaiKhoan

class TaiKhoanNhanSu(models.Model):
   MaTaiKhoan = models.CharField(max_length=10, primary_key=True)
   TenDangNhap = models.CharField(max_length=20, null=False, unique=True)
   MatKhau = models.CharField(max_length=128, null=False)
   MaVaiTro = models.ForeignKey("organization.VaiTro",on_delete=models.PROTECT, null=True)
   TrangThai = models.IntegerField(default=1)
   def __str__(self):
      return self.MaTaiKhoan

class TaiKhoanBenhNhan(models.Model):
    MaTaiKhoan = models.CharField(max_length=10, primary_key=True)
    TenDangNhap = models.CharField(max_length=20, null=False,unique=True)
    MatKhau = models.CharField(max_length=128, null=False)
    TrangThai = models.IntegerField(default=1)
    NgayTao=models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return self.MaTaiKhoan