from django.db import models

class BenhNhan(models.Model):
   MaBenhNhan = models.CharField(max_length=10, primary_key=True)
   MaTaiKhoan = models.OneToOneField("accounts.TaiKhoanBenhNhan", on_delete=models.PROTECT, related_name="benhnhan", null=True, blank=True)
   HoTen = models.CharField(max_length=20, null=False)
   NgaySinh = models.DateField(null=False)
   GioiTinh = models.IntegerField(default=0)
   CCCD = models.CharField(max_length=12, null=False)
   SoDienThoai = models.CharField(max_length=10, blank=True)
   DiaChi = models.CharField(max_length=50)
   Email = models.CharField(max_length=50)
   NgayTao = models.DateTimeField(auto_now_add=True, null=False)
   def __str__(self):
      return self.MaBenhNhan

