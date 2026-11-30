from django.contrib.auth.hashers import check_password
from django.db import migrations


def remove_predictable_default_pins(apps, schema_editor):
    UserProfile = apps.get_model('transport', 'UserProfile')
    for profile in UserProfile.objects.exclude(pin__isnull=True).iterator():
        if profile.pin and check_password('1234', profile.pin):
            profile.pin = None
            profile.save(update_fields=['pin'])


class Migration(migrations.Migration):
    dependencies = [
        ('transport', '0015_alter_reservation_statut_paiement'),
    ]

    operations = [
        migrations.RunPython(
            remove_predictable_default_pins,
            migrations.RunPython.noop,
        ),
    ]
