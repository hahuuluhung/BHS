from django.db import migrations


def backfill_invoice_amounts(apps, schema_editor):
    HoaDon = apps.get_model("payment", "HoaDon")
    database = schema_editor.connection.alias

    for invoice in HoaDon.objects.using(database).filter(TongTien__isnull=True).select_related(
        "MaPhienKham__MaBacSi__MaKhoa"
    ).iterator():
        invoice.TongTien = invoice.MaPhienKham.MaBacSi.MaKhoa.GiaDichVu
        invoice.save(update_fields=["TongTien"])


class Migration(migrations.Migration):

    dependencies = [
        ("organization", "0004_khoachuyenkhoa_service_price"),
        ("payment", "0002_paid_status_and_completed_session_bills"),
    ]

    operations = [
        migrations.RunPython(backfill_invoice_amounts, migrations.RunPython.noop),
    ]