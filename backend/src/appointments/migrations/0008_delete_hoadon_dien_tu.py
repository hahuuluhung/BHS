from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("appointments", "0007_hoadon_dien_tu"),
        ("payment", "0001_initial"),
    ]

    operations = [
        migrations.DeleteModel(
            name="HoaDonDienTu",
        ),
    ]
