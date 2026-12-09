import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("appointments", "0003_alter_lichhen_malichlamviec"),
    ]

    operations = [
        migrations.AlterField(
            model_name="lichhen",
            name="MaBenhNhan",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="LichHen",
                to="patients.benhnhan",
            ),
        ),
        migrations.AlterField(
            model_name="lichlamviec",
            name="MaBacSi",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="LichLamViec",
                to="organization.bacsi",
            ),
        ),
        migrations.AlterField(
            model_name="lichlamviec",
            name="GioBatDau",
            field=models.TimeField(),
        ),
        migrations.AlterField(
            model_name="lichlamviec",
            name="GioKetThuc",
            field=models.TimeField(),
        ),
        migrations.AddField(
            model_name="lichhen",
            name="NgayKham",
            field=models.DateField(blank=True, null=True),
        ),
    ]
