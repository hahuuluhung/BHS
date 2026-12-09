from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_taikhoanquantri_delete_admin"),
    ]

    operations = [
        migrations.AlterField(
            model_name="taikhoanbenhnhan",
            name="MatKhau",
            field=models.CharField(max_length=128, null=False),
        ),
    ]
