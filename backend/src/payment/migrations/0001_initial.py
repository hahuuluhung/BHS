from django.db import migrations, models
import django.db.models.deletion


def copy_legacy_bills(apps, schema_editor):
    LegacyBill = apps.get_model("appointments", "HoaDonDienTu")
    Appointment = apps.get_model("appointments", "LichHen")
    ClinicalSession = apps.get_model("medical_records", "PhienKham")
    NewBill = apps.get_model("payment", "HoaDon")
    database = schema_editor.connection.alias

    pending = []
    migration_rows = []

    for legacy in LegacyBill.objects.using(database).all():
        session = ClinicalSession.objects.using(database).filter(
            MaLichHen=str(legacy.MaLichHen_id)
        ).first()

        if session is None:
            pending.append(str(legacy.MaLichHen_id))
            continue

        migration_rows.append((legacy, session))

    if pending:
        ids = ", ".join(sorted(set(pending)))
        raise RuntimeError(
            "Không thể chuyển các hóa đơn cũ sang payment vì chưa tìm thấy "
            "PhienKham tương ứng với MaLichHen: "
            f"{ids}. Hãy tạo/đối chiếu phiên khám trước khi chạy migration; "
            "dữ liệu hóa đơn cũ chưa bị xóa."
        )

    used_sessions = set()
    for legacy, session in migration_rows:
        if session.pk in used_sessions:
            raise RuntimeError(
                f"Nhiều hóa đơn cũ đang trỏ tới cùng phiên khám {session.pk}; "
                "cần xử lý trùng trước khi chuyển dữ liệu."
            )
        used_sessions.add(session.pk)

        status_value = (
            "CLOSED"
            if legacy.TrangThaiThanhToan == "PAID"
            else "PENDING"
        )
        NewBill.objects.using(database).create(
            MaHoaDon=legacy.MaHoaDon,
            MaPhienKham_id=session.pk,
            TongTien=legacy.TongTien,
            TrangThai=status_value,
        )


def restore_legacy_bills(apps, schema_editor):
    NewBill = apps.get_model("payment", "HoaDon")
    LegacyBill = apps.get_model("appointments", "HoaDonDienTu")
    Appointment = apps.get_model("appointments", "LichHen")
    database = schema_editor.connection.alias

    for bill in NewBill.objects.using(database).select_related("MaPhienKham").all():
        appointment_id = bill.MaPhienKham.MaLichHen
        appointment = Appointment.objects.using(database).filter(
            pk=appointment_id
        ).first()
        if appointment is None:
            continue

        LegacyBill.objects.using(database).create(
            MaHoaDon=bill.MaHoaDon,
            MaLichHen=appointment,
            TongTien=bill.TongTien,
            TrangThaiThanhToan=(
                "PAID" if bill.TrangThai == "CLOSED" else "UNPAID"
            ),
        )


class Migration(migrations.Migration):

    dependencies = [
        ("appointments", "0007_hoadon_dien_tu"),
        ("medical_records", "0002_alter_ketquakham_maphienkham_alter_phienkham_mabacsi_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="HoaDon",
            fields=[
                ("MaHoaDon", models.CharField(max_length=10, primary_key=True, serialize=False)),
                ("TongTien", models.DecimalField(blank=True, decimal_places=0, max_digits=12, null=True)),
                ("TrangThai", models.CharField(
                    choices=[("PENDING", "Cần thanh toán"), ("CLOSED", "Đã đóng")],
                    default="PENDING",
                    max_length=20,
                )),
                ("MaPhienKham", models.OneToOneField(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="HoaDon",
                    to="medical_records.phienkham",
                )),
            ],
        ),
        migrations.RunPython(copy_legacy_bills, restore_legacy_bills),
    ]
