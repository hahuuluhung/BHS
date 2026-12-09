from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("patients", "0004_alter_benhnhan_mataikhoan"),
    ]

    operations = [
        migrations.AlterField(
            model_name="benhnhan",
            name="MaTaiKhoan",
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="benhnhan",
                to="accounts.taikhoanbenhnhan",
            ),
        ),
    ]