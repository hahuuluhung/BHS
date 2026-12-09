from django.db import models


class HoaDon(models.Model):
    CAN_THANH_TOAN = "PENDING"
    DA_THANH_TOAN = "PAID"

    TRANG_THAI_CHOICES = [
        (CAN_THANH_TOAN, "Cần thanh toán"),
        (DA_THANH_TOAN, "Đã thanh toán"),
    ]

    MaHoaDon = models.CharField(max_length=10, primary_key=True)
    MaPhienKham = models.OneToOneField(
        "medical_records.PhienKham",
        on_delete=models.PROTECT,
        related_name="HoaDon",
    )
    TongTien = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        null=True,
        blank=True,
    )
    TrangThai = models.CharField(
        max_length=20,
        choices=TRANG_THAI_CHOICES,
        default=CAN_THANH_TOAN,
    )

    def __str__(self):
        return self.MaHoaDon
