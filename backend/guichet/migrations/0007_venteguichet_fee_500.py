from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('guichet', '0006_alter_venteguichet_statut'),
    ]

    operations = [
        migrations.AlterField(
            model_name='venteguichet',
            name='frais_evex',
            field=models.IntegerField(default=500),
        ),
    ]
