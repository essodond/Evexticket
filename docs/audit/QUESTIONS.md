# Questions et décisions requises

Date : 27/11/2026 (Africa/Lome)

## Points ouverts v2.1 - aucune décision prise par l'audit

1. **O1 - récupération après reversement.** Quelle règle appliquer lorsqu'un voyageur doit être remboursé après que le montant a déjà été reversé à la compagnie ? Tant que la décision n'est pas prise, les reversements externes réels doivent rester désactivés par configuration.
2. **O2 - partenaire indisponible.** Faut-il refuser la réservation ou utiliser la dernière disponibilité connue ? L'implémentation future gardera une politique configurable, sans valeur active par défaut et sans activation production avant décision.
3. **O3 - double paiement.** Les 500 XOF du second paiement sont-ils remboursés ? La règle devra être isolée dans une seule fonction et rester inactive jusqu'à validation.
4. **O4 - transitions d'états.** Validez-vous les transitions proposées pour voyage, intégration et ticket d'assistance ? L'audit les documente mais ne les impose pas.

## Questions techniques et de données

5. `Booking`, `Reservation` et `VenteGuichet` contiennent-ils tous des données réelles à conserver, ou certains ne sont-ils que des flux historiques/de démonstration ? Une consolidation exige un inventaire de données avant migration.
6. CockroachDB est-il réellement utilisé dans un environnement déployé ? La référence impose PostgreSQL ; une migration de moteur devra être planifiée si CockroachDB contient des données.
7. `backend/requirements-payments.txt` est-il encore utilisé par un environnement distinct ? Il demande Django >= 5.2 alors que le déploiement principal épingle Django 5.1.4.
8. L'URL de production configurée par défaut dans l'application mobile est-elle actuellement distribuée aux utilisateurs ? Cette information détermine l'urgence opérationnelle du mode billet sans paiement.
9. Quelles données de sauvegarde existent avant la migration `0006_phone_unique` et dans les environnements où elle a été appliquée ? Elle a pu remplacer des téléphones par `NULL` sans retour automatique possible.
10. Quelle preuve rend un avis éligible : voyage passé, billet `USED`, voyage `ARRIVED`, ou combinaison ? La référence exige une éligibilité mais ne fixe pas ce détail.
11. Pour les pièces jointes de support, quels formats supplémentaires, taille maximale et moteur antivirus sont validés ?
12. Quels environnements disposent aujourd'hui d'un PostgreSQL, Redis et fournisseur de paiement sandbox utilisables pour les validations P1 ?

## Questions de produit et conformité

13. Les noms des auteurs d'avis doivent-ils être remplacés par une initiale/pseudonyme ? L'API publique expose actuellement le nom complet issu de la réservation ; l'audit recommande de supprimer cette donnée de l'API publique indépendamment du choix d'affichage.
14. Quels textes CGU, CGV et politique de confidentialité ont reçu une validation juridique au Togo ? Les boutons présents dans le client ne correspondent pas à un dispositif complet observé.
15. Quelle politique de conservation/anonymisation doit s'appliquer aux comptes supprimés tout en conservant les écritures financières et d'audit ?

## Propositions des documents complémentaires du 27/11/2026

16. Validez-vous le contrat d'erreur API global proposé (`success`, `error.code`, `error.message`, `error.details`, `trace_id`) et sa compatibilité avec les clients existants ? Il n'est pas imposé globalement tant que ce contrat n'est pas validé.
17. La 2FA doit-elle devenir obligatoire pour les comptes sensibles, et selon quels facteurs, seuils et mécanismes de récupération ? Le cahier la cite comme acquise puis la classe lui-même parmi les décisions absentes de la référence v2.1.
18. Quelle politique de mot de passe retenir : composition et 12 caractères, ou recommandation NIST sans composition et au moins 15 caractères lorsque le mot de passe est le seul facteur ?
19. Confirmez-vous la rotation des jetons de renouvellement, leur durée d'inactivité et la durée/canal des OTP de réinitialisation ?
20. Les codes en double et les messages révélant l'existence d'un compte doivent-ils être harmonisés selon les propositions de l'annexe du catalogue ?

Ces documents sont des références complémentaires v1.0 marquées « proposition à valider ». Ils ne remplacent pas l'addendum v2.1 et ne permettent pas de trancher O1 à O4.

## Validation demandée après phase 1

Après lecture du rapport, validez ou réordonnez les lots du `PLAN_CORRECTION.md`. Aucun lot de correction ne doit commencer avant cette validation.
