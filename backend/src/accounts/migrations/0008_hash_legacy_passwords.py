from django.contrib.auth.hashers import identify_hasher, make_password
from django.db import migrations


def hash_legacy_passwords(apps, schema_editor):
    database = schema_editor.connection.alias
    for model_name in ("TaiKhoanBenhNhan", "TaiKhoanNhanSu", "TaiKhoanQuanTri"):
        account_model = apps.get_model("accounts", model_name)
        accounts = account_model.objects.using(database).values_list("pk", "MatKhau")
        for account_id, stored_password in accounts.iterator(chunk_size=500):
            if not stored_password:
                continue
            try:
                identify_hasher(stored_password)
            except ValueError:
                account_model.objects.using(database).filter(pk=account_id).update(
                    MatKhau=make_password(stored_password)
                )


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0007_admin_password_hash_length"),
    ]

    operations = [
        migrations.RunPython(hash_legacy_passwords, migrations.RunPython.noop),
    ]