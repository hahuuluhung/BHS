from django.db import models

# Create your models here.
class NhatKyHeThong(models.Model):
    MaNhatKy = models.CharField(max_length=10, primary_key=True)
    MaTaiKhoan = models.CharField(max_length=10, null=True)
    HanhDong = models.TextField(null=False)
    ThoiGian = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.MaNhatKy