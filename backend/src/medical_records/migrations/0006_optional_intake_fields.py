from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("medical_records", "0005_support_walkin_and_clinical_workflow"),
    ]

    operations = [
        migrations.AlterField(
            model_name="phieutukhai",
            name="TrieuChung",
            field=models.CharField(blank=True, max_length=1000, null=True),
        ),
        migrations.AlterField(
            model_name="phieutukhai",
            name="CanNang",
            field=models.CharField(blank=True, max_length=200, null=True),
        ),
        migrations.AlterField(
            model_name="phieutukhai",
            name="ChieuCao",
            field=models.CharField(blank=True, max_length=200, null=True),
        ),
        migrations.AlterField(
            model_name="phieutukhai",
            name="DiUng",
            field=models.CharField(blank=True, max_length=1000, null=True),
        ),
        migrations.AlterField(
            model_name="phieutukhai",
            name="ThuocDangSuDung",
            field=models.CharField(blank=True, max_length=1000, null=True),
        ),
        migrations.AlterField(
            model_name="phieutukhai",
            name="GhiChu",
            field=models.CharField(blank=True, max_length=1000, null=True),
        ),
    ]