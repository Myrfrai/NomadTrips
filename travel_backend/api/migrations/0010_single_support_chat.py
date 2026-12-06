import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def merge_duplicate_support_chats(apps, schema_editor):
    SupportConversation = apps.get_model("api", "SupportConversation")
    SupportMessage = apps.get_model("api", "SupportMessage")

    user_ids = SupportConversation.objects.order_by().values_list("user_id", flat=True).distinct()
    for user_id in user_ids.iterator():
        chats = list(SupportConversation.objects.filter(user_id=user_id).order_by("created_at", "id"))
        if len(chats) < 2:
            continue

        primary = chats[0]
        duplicate_ids = [chat.pk for chat in chats[1:]]
        latest_updated_at = max(chat.updated_at for chat in chats)
        SupportMessage.objects.filter(conversation_id__in=duplicate_ids).update(conversation_id=primary.pk)
        SupportConversation.objects.filter(pk__in=duplicate_ids).delete()
        primary.updated_at = latest_updated_at
        primary.save(update_fields=["updated_at"])


class Migration(migrations.Migration):

    dependencies = [
        ("api", "0009_support_chat"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(merge_duplicate_support_chats, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="supportconversation",
            name="user",
            field=models.OneToOneField(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="support_conversations",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]
