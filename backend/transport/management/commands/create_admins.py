from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Commande retirée : les comptes administrateurs doivent être créés explicitement.'

    def handle(self, *args, **options):
        raise CommandError(
            'Commande désactivée : utilisez create_superuser.py avec les variables '
            'DJANGO_SUPERUSER_* et créez les administrateurs compagnie depuis '
            "l'administration EVEX. Aucun mot de passe par défaut n'est autorisé."
        )
