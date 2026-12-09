import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("accounts", "0008_hash_legacy_passwords"),
        ("appointments", "0018_rename_workday_to_thu"),
    ]

    operations = [
        migrations.CreateModel(
            name="ThongBao",
            fields=[
                ("MaThongBao", models.CharField(max_length=10, primary_key=True, serialize=False)),
                ("TieuDe", models.CharField(max_length=150)),
                ("NoiDung", models.TextField()),
                ("LoaiThongBao", models.CharField(default="CAP_NHAT", max_length=30)),
                ("ThoiGianTao", models.DateTimeField(auto_now_add=True)),
                ("DaXem", models.IntegerField(default=0)),
                (
                    "MaLichHen",
                    models.ForeignKey(
                        blank=True,
                        db_column="MaLichHen",
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="thong_bao",
                        to="appointments.lichhen",
                    ),
                ),
                (
                    "MaTaiKhoanQuanTri",
                    models.ForeignKey(
                        db_column="MaTaiKhoanQuanTri",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="thong_bao",
                        to="accounts.taikhoanquantri",
                    ),
                ),
            ],
            options={"ordering": ["-ThoiGianTao"]},
        ),
    ]