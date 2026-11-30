from django.db import migrations, models
from django.db.models import Count


def deduplicate_valid_controls(apps, schema_editor):
    control = apps.get_model('guichet', 'ControlePassager')
    for field in ('vente', 'reservation', 'booking'):
        duplicates = (
            control.objects.filter(resultat='valide', **{f'{field}__isnull': False})
            .values(f'{field}_id')
            .annotate(total=Count('id'))
            .filter(total__gt=1)
        )
        for duplicate in duplicates.iterator():
            controls = control.objects.filter(
                resultat='valide',
                **{f'{field}_id': duplicate[f'{field}_id']},
            ).order_by('created_at', 'id')
            first = controls.first()
            controls.exclude(pk=first.pk).update(
                resultat='deja_utilise',
                message='Billet déjà utilisé',
            )


class Migration(migrations.Migration):
    dependencies = [
        ('guichet', '0008_refund_requested_state'),
    ]

    operations = [
        migrations.RunPython(deduplicate_valid_controls, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name='controlepassager',
            constraint=models.UniqueConstraint(
                fields=('vente',),
                condition=models.Q(resultat='valide', vente__isnull=False),
                name='unique_valid_control_vente',
            ),
        ),
        migrations.AddConstraint(
            model_name='controlepassager',
            constraint=models.UniqueConstraint(
                fields=('reservation',),
                condition=models.Q(reservation__isnull=False, resultat='valide'),
                name='unique_valid_control_reservation',
            ),
        ),
        migrations.AddConstraint(
            model_name='controlepassager',
            constraint=models.UniqueConstraint(
                fields=('booking',),
                condition=models.Q(booking__isnull=False, resultat='valide'),
                name='unique_valid_control_booking',
            ),
        ),
    ]
