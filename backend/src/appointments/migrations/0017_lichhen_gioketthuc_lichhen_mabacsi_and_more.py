import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('appointments', '0016_date_specific_doctor_slots'),
    ]

    operations = [
        migrations.AlterField(
            model_name='lichhen',
            name='MaKhungGio',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='LichHen', to='appointments.khunggio'),
        ),
    ]
