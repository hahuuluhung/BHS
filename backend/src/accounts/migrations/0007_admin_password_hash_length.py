from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0006_staff_password_length"),
    ]

    operations = [
        migrations.AlterField(
            model_name="taikhoanquantri",
            name="MatKhau",
            field=models.CharField(max_length=128, null=False),
        ),
    ]