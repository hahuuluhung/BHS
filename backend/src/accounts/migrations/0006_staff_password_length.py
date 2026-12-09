from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0005_taikhoannhansu_mavaitro"),
    ]

    operations = [
        migrations.AlterField(
            model_name="taikhoannhansu",
            name="MatKhau",
            field=models.CharField(max_length=128, null=False),
        ),
    ]