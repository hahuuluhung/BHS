from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("appointments", "0006_lichhen_benhnen"),
    ]

    operations = [
        migrations.CreateModel(
            name="HoaDonDienTu",
            fields=[
                ("MaHoaDon", models.CharField(max_length=10, primary_key=True, serialize=False)),
                ("TongTien", models.DecimalField(blank=True, decimal_places=0, max_digits=12, null=True)),
                ("TrangThaiThanhToan", models.CharField(
                    choices=[("UNPAID", "Chưa thanh toán"), ("PAID", "Đã thanh toán")],
                    default="UNPAID",
                    max_length=20,
                )),
                ("NgayPhatHanh", models.DateTimeField(auto_now_add=True)),
                ("NgayThanhToan", models.DateTimeField(blank=True, null=True)),
                ("MaLichHen", models.OneToOneField(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="HoaDonDienTu",
                    to="appointments.lichhen",
                )),
            ],
        ),
    ]
