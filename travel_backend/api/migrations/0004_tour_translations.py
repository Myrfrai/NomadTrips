from copy import deepcopy

from django.db import migrations, models

from api.tour_content import DEMO_TOUR_TRANSLATIONS_V1


def add_demo_translations(apps, schema_editor):
    Tour = apps.get_model("api", "Tour")
    for slug, translations in DEMO_TOUR_TRANSLATIONS_V1.items():
        Tour.objects.filter(slug=slug, translations={}).update(translations=deepcopy(translations))


class Migration(migrations.Migration):
    dependencies = [("api", "0003_seed_initial_tours")]

    operations = [
        migrations.AddField(
            model_name="tour",
            name="translations",
            field=models.JSONField(blank=True, default=dict),
        ),
        migrations.RunPython(add_demo_translations, migrations.RunPython.noop),
    ]
