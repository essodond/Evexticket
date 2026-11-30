import os
import sys

import psycopg2


def main():
    if os.environ.get('EVEX_ALLOW_TERMINATE_DB_SESSIONS') != '1':
        sys.exit(
            'Action refusée : définissez EVEX_ALLOW_TERMINATE_DB_SESSIONS=1 '
            'pour confirmer explicitement la terminaison des sessions.'
        )
    database_url = os.environ.get('DATABASE_URL')
    if not database_url:
        sys.exit('DATABASE_URL doit être défini; aucune connexion par défaut n’est utilisée.')

    with psycopg2.connect(database_url) as connection:
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.execute(
                'SELECT pid FROM pg_stat_activity '
                'WHERE datname = current_database() AND pid <> pg_backend_pid();'
            )
            pids = [row[0] for row in cursor.fetchall()]
            for pid in pids:
                cursor.execute('SELECT pg_terminate_backend(%s);', (pid,))
    print(f'{len(pids)} session(s) terminée(s).')


if __name__ == '__main__':
    main()
