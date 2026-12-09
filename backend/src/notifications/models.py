from django.db import models


NOTICE_DOCTOR_ACTION_REQUIRED = 0
NOTICE_PUBLISHED = 1
NOTICE_WITHDRAWN = 2
NOTICE_DOCTOR_ACTION_TYPE = "HUY_LICH_CHO_BS"
NOTICE_STATUS_CHOICES = (
    (NOTICE_DOCTOR_ACTION_REQUIRED, "Chờ bác sĩ bổ sung nội dung"),
    (NOTICE_PUBLISHED, "Đã gửi"),
    (NOTICE_WITHDRAWN, "Đã thu hồi"),
)


class ThongBao(models.Model):
    STATUS_DOCTOR_ACTION_REQUIRED = NOTICE_DOCTOR_ACTION_REQUIRED
    STATUS_PUBLISHED = NOTICE_PUBLISHED
    STATUS_WITHDRAWN = NOTICE_WITHDRAWN
    MaThongBao = models.CharField(max_length=10, primary_key=True)
    MaTaiKhoanQuanTri = models.ForeignKey(
        "accounts.TaiKhoanQuanTri",
        db_column="MaTaiKhoanQuanTri",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="thong_bao",
    )
    MaBenhNhan = models.ForeignKey(
        "patients.BenhNhan",
        db_column="MaBenhNhan",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="ThongBao",
    )
    MaLichHen = models.ForeignKey(
        "appointments.LichHen",
        db_column="MaLichHen",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="thong_bao",
    )
    TieuDe = models.CharField(max_length=150)
    NoiDung = models.TextField()
    LoaiThongBao = models.CharField(max_length=30, default="CAP_NHAT")
    ThoiGianTao = models.DateTimeField(auto_now_add=True)
    TrangThai = models.PositiveSmallIntegerField(choices=NOTICE_STATUS_CHOICES, default=NOTICE_PUBLISHED)

    class Meta:
        ordering = ["-ThoiGianTao"]

    def __str__(self):
        return self.TieuDe