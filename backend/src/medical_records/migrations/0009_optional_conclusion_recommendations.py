from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("medical_records", "0008_remove_phieutukhai_ghichu_sinhhieu_ghichu"),
    ]

    operations = [
        migrations.AlterField(
            model_name="ketquakham",
            name="HuongDieuTri",
            field=models.CharField(blank=True, max_length=1000, null=True),
        ),
        migrations.AlterField(
            model_name="ketquakham",
            name="LoiDan",
            field=models.CharField(blank=True, max_length=1000, null=True),
        ),
    ]