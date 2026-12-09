from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("organization", "0003_vaitro_alter_bacsi_mataikhoan_dieuduong_tieptan_and_more"),
    ]

    operations = [
        migrations.AlterField(
            model_name="khoachuyenkhoa",
            name="TenKhoa",
            field=models.CharField(max_length=100),
        ),
        migrations.AddField(
            model_name="khoachuyenkhoa",
            name="GiaDichVu",
            field=models.PositiveBigIntegerField(default=150000),
        ),
    ]