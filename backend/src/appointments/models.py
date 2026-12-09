from django.db import models
from django.db.models import F, Q

APPOINTMENT_PENDING = 0
APPOINTMENT_CHECKED_IN = 1
APPOINTMENT_CANCELLED = 2
ACTIVE_APPOINTMENT_STATUSES = (APPOINTMENT_PENDING, APPOINTMENT_CHECKED_IN)

WEEKDAY_CHOICES = (
    (2, "Thứ Hai"),
    (3, "Thứ Ba"),
    (4, "Thứ Tư"),
    (5, "Thứ Năm"),
    (6, "Thứ Sáu"),
    (7, "Thứ Bảy"),
    (1, "Chủ Nhật"),
)


class LichLamViec(models.Model):
   MaLichLamViec = models.CharField(max_length=10, primary_key=True)
   MaBacSi = models.ForeignKey("organization.BacSi", on_delete=models.PROTECT, null=True)
   Thu = models.PositiveSmallIntegerField(choices=WEEKDAY_CHOICES)
   GioBatDau = models.TimeField()
   GioKetThuc = models.TimeField()
   GhiChu = models.CharField(max_length=1000)
   TrangThai = models.IntegerField(default=1)

   def __str__(self):
      return self.MaLichLamViec


class KhungGio(models.Model):
    MaKhungGio = models.CharField(max_length=15, primary_key=True)
    MaBacSi = models.ForeignKey(
        "organization.BacSi",
        on_delete=models.PROTECT,
        related_name="KhungGio",
    )
    NgayKham = models.DateField()
    GioBatDau = models.TimeField()
    GioKetThuc = models.TimeField()
    SoLuotToiDa = models.PositiveIntegerField(default=10)
    SoLuotDaDat = models.PositiveIntegerField(default=0)
    TrangThai = models.IntegerField(default=1)

    class Meta:
        ordering = ("NgayKham", "GioBatDau")
        constraints = [
            models.UniqueConstraint(
                fields=("MaBacSi", "NgayKham", "GioBatDau"),
                name="unique_doctor_date_slot_start",
            ),
            models.CheckConstraint(
                condition=Q(GioKetThuc__gt=F("GioBatDau")),
                name="slot_end_after_start",
            ),
        ]

    def __str__(self):
        return f"{self.MaBacSi_id} {self.NgayKham} {self.GioBatDau:%H:%M}-{self.GioKetThuc:%H:%M}"


class LichHen(models.Model):
    MaLichHen = models.CharField(max_length=10, primary_key=True)
    MaBenhNhan = models.ForeignKey(
        "patients.BenhNhan",
        on_delete=models.PROTECT,
        related_name="LichHen",
    )
    MaKhungGio = models.ForeignKey(
        KhungGio,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="LichHen",
    )
    # Legacy date-only field retained for appointments without a linked slot.
    NgayKham = models.DateField(null=True, blank=True)
    # Timestamp when reception checks in the booked patient.
    ThoiGianKham = models.DateTimeField(null=True, blank=True)
    ThoiGianDat = models.DateTimeField(auto_now_add=True)
    TrangThai = models.IntegerField(default=APPOINTMENT_PENDING)

    def __str__(self):
        return self.MaLichHen
