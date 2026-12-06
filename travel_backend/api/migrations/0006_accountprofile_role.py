from django.conf import settings
from django.db import migrations, models


def convert_legacy_staff_to_managers(apps, schema_editor):
    AccountProfile = apps.get_model("api", "AccountProfile")
    app_label, model_name = settings.AUTH_USER_MODEL.split(".")
    User = apps.get_model(app_label, model_name)

    legacy_managers = User.objects.filter(is_staff=True, is_superuser=False)
    for user in legacy_managers.iterator():
        AccountProfile.objects.get_or_create(
            user_id=user.pk,
            defaults={"role": "manager"},
        )
    legacy_managers.update(is_staff=False)


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0005_accountprofile_emailchallenge"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="accountprofile",
            name="role",
            field=models.CharField(
                choices=[("traveler", "Traveler"), ("manager", "Manager")],
                default="traveler",
                max_length=20,
            ),
        ),
        migrations.RunPython(convert_legacy_staff_to_managers, migrations.RunPython.noop),
    ]
