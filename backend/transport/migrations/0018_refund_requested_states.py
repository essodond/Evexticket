from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('transport', '0017_service_fee_500'),
    ]

    operations = [
        migrations.AlterField(
            model_name='payment',
            name='status',
            field=models.CharField(
                choices=[
                    ('pending', 'En attente'),
                    ('completed', 'Complété'),
                    ('failed', 'Échoué'),
                    ('refund_pending', 'Remboursement demandé'),
                    ('refunded', 'Remboursé'),
                ],
                default='pending',
                max_length=20,
                verbose_name='Statut',
            ),
        ),
        migrations.AlterField(
            model_name='reservation',
            name='statut_paiement',
            field=models.CharField(
                choices=[
                    ('en_attente', 'En attente'),
                    ('paye', 'Paye'),
                    ('echoue', 'Echoue'),
                    ('expire', 'Expire'),
                    ('remboursement_requis', 'Remboursement demandé'),
                    ('rembourse', 'Rembourse'),
                    ('a_rapprocher', 'Paiement à rapprocher'),
                ],
                default='en_attente',
                max_length=20,
            ),
        ),
    ]
