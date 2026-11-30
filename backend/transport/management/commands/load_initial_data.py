from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Commande de démonstration retirée pour protéger les données existantes.'

    def handle(self, *args, **options):
        raise CommandError(
            'Commande désactivée : elle créait des comptes prévisibles et supprimait '
            'des réservations existantes. Utilisez create_togo_cities pour les villes '
            'et les interfaces EVEX pour les autres données.'
        )
