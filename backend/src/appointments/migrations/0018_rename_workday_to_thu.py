from django.db import migrations, models


WEEKDAY_CODES = {
    "chủ nhật": 1,
    "thứ hai": 2,
    "thứ ba": 3,
    "thứ tư": 4,
    "thứ năm": 5,
    "thứ sáu": 6,
    "thứ bảy": 7,
}
WEEKDAY_LABELS = {value: key.title() for key, value in WEEKDAY_CODES.items()}


def migrate_weekday_values(apps, schema_editor):
    Schedule = apps.get_model("appointments", "LichLamViec")
    database = schema_editor.connection.alias

    for schedule in Schedule.objects.using(database).all().iterator():
        value = str(schedule.Thu).strip()
        weekday = WEEKDAY_CODES.get(value.casefold())
        if weekday is None and value.isdigit():
            weekday = int(value)
        if weekday not in WEEKDAY_LABELS:
            raise ValueError(f"Không thể chuyển ngày làm việc {value!r} thành mã thứ.")

        note = schedule.GhiChu or ""
        normalized_note = note.casefold()
        for label in WEEKDAY_CODES:
            if normalized_note.endswith(label):
                note = note[:-len(label)].rstrip()
                break

        Schedule.objects.using(database).filter(pk=schedule.pk).update(
            Thu=weekday,
            GhiChu=note,
        )


def reverse_weekday_values(apps, schema_editor):
    Schedule = apps.get_model("appointments", "LichLamViec")
    database = schema_editor.connection.alias

    for schedule in Schedule.objects.using(database).all().iterator():
        label = WEEKDAY_LABELS.get(int(schedule.Thu))
        if label is None:
            raise ValueError(f"Không thể chuyển mã thứ {schedule.Thu!r} về tên thứ.")
        Schedule.objects.using(database).filter(pk=schedule.pk).update(Thu=label)


class Migration(migrations.Migration):

    dependencies = [
        ("appointments", "0017_lichhen_gioketthuc_lichhen_mabacsi_and_more"),
    ]

    operations = [
        migrations.RenameField(
            model_name="lichlamviec",
            old_name="NgayLamViec",
            new_name="Thu",
        ),
        migrations.RunPython(migrate_weekday_values, reverse_weekday_values),
        migrations.AlterField(
            model_name="lichlamviec",
            name="Thu",
            field=models.PositiveSmallIntegerField(
                choices=[
                    (2, "Thứ Hai"),
                    (3, "Thứ Ba"),
                    (4, "Thứ Tư"),
                    (5, "Thứ Năm"),
                    (6, "Thứ Sáu"),
                    (7, "Thứ Bảy"),
                    (1, "Chủ Nhật"),
                ],
            ),
        ),
    ]