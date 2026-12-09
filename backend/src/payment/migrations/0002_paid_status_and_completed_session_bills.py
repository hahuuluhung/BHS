from uuid import uuid4

from django.db import migrations, models


def update_old_status_and_backfill_bills(apps, schema_editor):
    database = schema_editor.connection.alias
    HoaDon = apps.get_model("payment", "HoaDon")
    PhienKham = apps.get_model("medical_records", "PhienKham")

    # Translate the temporary "CLOSED" value from the first payment migration.
    HoaDon.objects.using(database).filter(TrangThai="CLOSED").update(
        TrangThai="PAID"
    )

    # Existing completed sessions should also have a bill after this migration.
    for session in PhienKham.objects.using(database).filter(TrangThai=2).iterator():
        HoaDon.objects.using(database).get_or_create(
            MaPhienKham_id=session.pk,
            defaults={
                "MaHoaDon": f"HD{uuid4().hex[:8].upper()}",
                "TongTien": None,
                "TrangThai": "PENDING",
            },
        )


def reverse_status_mapping(apps, schema_editor):
    database = schema_editor.connection.alias
    HoaDon = apps.get_model("payment", "HoaDon")
    HoaDon.objects.using(database).filter(TrangThai="PAID").update(
        TrangThai="CLOSED"
    )


class Migration(migrations.Migration):

    dependencies = [
        ("payment", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(
            update_old_status_and_backfill_bills,
            reverse_status_mapping,
        ),
        migrations.AlterField(
            model_name="hoadon",
            name="TrangThai",
            field=models.CharField(
                choices=[
                    ("PENDING", "Cần thanh toán"),
                    ("PAID", "Đã thanh toán"),
                ],
                default="PENDING",
                max_length=20,
            ),
        ),
    ]
