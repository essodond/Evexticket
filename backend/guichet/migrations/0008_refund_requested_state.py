from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('guichet', '0007_venteguichet_fee_500'),
    ]

    operations = [
        migrations.AlterField(
            model_name='venteguichet',
            name='statut',
            field=models.CharField(
                choices=[
                    ('valide', 'Valide'),
                    ('annule', 'Annule'),
                    ('remboursement_requis', 'Remboursement demandé'),
                    ('rembourse', 'Rembourse'),
                    ('utilise', 'Utilise'),
                ],
                default='valide',
                max_length=20,
            ),
        ),
    ]
