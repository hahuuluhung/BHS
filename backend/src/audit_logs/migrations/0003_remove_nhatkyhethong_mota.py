from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("audit_logs", "0002_remove_nhatkyhethong_matkbenhnhan_and_more"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="nhatkyhethong",
            name="MoTa",
        ),
    ]