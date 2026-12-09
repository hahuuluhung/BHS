from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("medical_records", "0004_phienkham_matieptan_sinhhieu_madieuduong_and_more"),
    ]

    operations = [
        migrations.AlterField(
            model_name="phienkham",
            name="MaLichHen",
            field=models.CharField(blank=True, max_length=10, null=True),
        ),
        migrations.AlterField(
            model_name="phienkham",
            name="ThoiGianBatDau",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name="phienkham",
            name="ThoiGianKetThuc",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name="sinhhieu",
            name="ThoiGianDo",
            field=models.DateTimeField(auto_now=True),
        ),
        migrations.AlterField(
            model_name="ketquakham",
            name="KetQuaKhamLamSang",
            field=models.CharField(max_length=1000),
        ),
        migrations.AlterField(
            model_name="ketquakham",
            name="ChanDoan",
            field=models.CharField(max_length=1000),
        ),
        migrations.AlterField(
            model_name="ketquakham",
            name="HuongDieuTri",
            field=models.CharField(max_length=1000),
        ),
        migrations.AlterField(
            model_name="ketquakham",
            name="LoiDan",
            field=models.CharField(max_length=1000),
        ),
    ]