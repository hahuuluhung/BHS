from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("audit_logs", "0003_remove_nhatkyhethong_mota"),
    ]

    operations = [
        migrations.AlterField(
            model_name="nhatkyhethong",
            name="HanhDong",
            field=models.TextField(),
        ),
    ]