from django.db import models

class PhienKham(models.Model):
   MaPhienKham = models.CharField(max_length=10, primary_key=True)
   MaBenhNhan = models.ForeignKey("patients.BenhNhan",on_delete=models.PROTECT)
   MaBacSi = models.ForeignKey("organization.BacSi", on_delete=models.PROTECT)
   MaTiepTan = models.ForeignKey("organization.TiepTan", on_delete=models.PROTECT, null=True)
   MaLichHen = models.CharField(max_length=10, null=True, blank=True)
   ThoiGianBatDau = models.DateTimeField(null=True, blank=True)
   ThoiGianKetThuc = models.DateTimeField(null=True, blank=True)
   TrangThai = models.IntegerField(default=0)
   def __str__(self):
      return self.MaPhienKham

class PhieuTuKhai(models.Model):
    MaPhieuTuKhai = models.CharField(max_length=10, primary_key=True)
    MaPhienKham = models.ForeignKey(PhienKham,on_delete=models.PROTECT)
    TrieuChung = models.CharField(max_length=1000, null=True, blank=True)
    CanNang = models.CharField(max_length=200, null=True, blank=True)
    ChieuCao = models.CharField(max_length=200, null=True, blank=True)
    DiUng = models.CharField(max_length=1000, null=True, blank=True)
    ThuocDangSuDung = models.CharField(max_length=1000, null=True, blank=True)
    ThoiGianKhai = models.DateTimeField(auto_now=True)
    TrangThaiXacNhan = models.IntegerField(default=0)
    def __str__(self):
        return self.MaPhieuTuKhai

class SinhHieu(models.Model):
    MaSinhHieu = models.CharField(max_length=10, primary_key=True)
    MaPhienKham = models.ForeignKey(PhienKham,on_delete=models.PROTECT)
    MaDieuDuong =models.ForeignKey("organization.DieuDuong",on_delete=models.PROTECT, null=True)
    HuyetApTamThu = models.CharField(max_length=200, null=False)
    HuyetApTamTruong = models.CharField(max_length=200, null=False)
    NhipTim = models.CharField(max_length=200, null=False)
    NhietDo = models.CharField(max_length=200, null=False)
    SpO2 = models.CharField(max_length=200, null=False)
    CanNang = models.CharField(max_length=200, null=False)
    ChieuCao = models.CharField(max_length=200, null=False)
    BMI = models.CharField(max_length=200, null=False)
    GhiChu = models.CharField(max_length=1000, null=True, blank=True)
    ThoiGianDo = models.DateTimeField(auto_now=True)
    def __str__(self):
        return self.MaSinhHieu

class KetQuaKham(models.Model):
    MaKetQua = models.CharField(max_length=10, primary_key=True)
    MaPhienKham = models.ForeignKey(PhienKham,on_delete=models.PROTECT)
    KetQuaKham = models.CharField(max_length=1000, null=False)
    ChanDoan = models.CharField(max_length=1000, null=False)
    HuongDieuTri = models.CharField(max_length=1000, null=True, blank=True)
    LoiDan = models.CharField(max_length=1000, null=True, blank=True)
    NgayLap=models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return self.MaKetQua