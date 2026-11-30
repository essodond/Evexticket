from django.db import migrations, models


def update_default_service_fee(apps, schema_editor):
    PlatformConfiguration = apps.get_model('transport', 'PlatformConfiguration')
    PlatformConfiguration.objects.filter(service_fee=300).update(service_fee=500)


class Migration(migrations.Migration):
    dependencies = [
        ('transport', '0016_remove_predictable_default_pins'),
    ]

    operations = [
        migrations.AlterField(
            model_name='platformconfiguration',
            name='service_fee',
            field=models.PositiveIntegerField(
                default=500,
                verbose_name='Frais de service (FCFA)',
            ),
        ),
        migrations.AlterField(
            model_name='reservation',
            name='frais_evex',
            field=models.IntegerField(default=500, verbose_name='Frais EVEX'),
        ),
        migrations.RunPython(
            update_default_service_fee,
            migrations.RunPython.noop,
        ),
    ]
