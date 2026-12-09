import django.db.models.deletion
from django.db import migrations, models


def link_existing_notices_to_patients(apps, schema_editor):
    ThongBao = apps.get_model("notifications", "ThongBao")
    LichHen = apps.get_model("appointments", "LichHen")
    database = schema_editor.connection.alias
    notices = ThongBao.objects.using(database).filter(
        MaBenhNhan__isnull=True,
        MaLichHen__isnull=False,
    )
    for notice in notices.iterator():
        patient_id = (
            LichHen.objects.using(database)
            .filter(pk=notice.MaLichHen_id)
            .values_list("MaBenhNhan_id", flat=True)
            .first()
        )
        if patient_id:
            ThongBao.objects.using(database).filter(pk=notice.pk).update(MaBenhNhan_id=patient_id)


class Migration(migrations.Migration):
    dependencies = [
        ("appointments", "0018_rename_workday_to_thu"),
        ("notifications", "0001_initial"),
        ("patients", "0007_delete_tiensubenh"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="thongbao",
            name="DaXem",
        ),
        migrations.AddField(
            model_name="thongbao",
            name="MaBenhNhan",
            field=models.ForeignKey(
                blank=True,
                db_column="MaBenhNhan",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="ThongBao",
                to="patients.benhnhan",
            ),
        ),
        migrations.AlterField(
            model_name="thongbao",
            name="MaTaiKhoanQuanTri",
            field=models.ForeignKey(
                blank=True,
                db_column="MaTaiKhoanQuanTri",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="thong_bao",
                to="accounts.taikhoanquantri",
            ),
        ),
        migrations.AddField(
            model_name="thongbao",
            name="TrangThai",
            field=models.PositiveSmallIntegerField(
                choices=[(0, "Chờ bác sĩ bổ sung nội dung"), (1, "Đã gửi"), (2, "Đã thu hồi")],
                default=1,
            ),
        ),
        migrations.RunPython(link_existing_notices_to_patients, migrations.RunPython.noop),
    ]