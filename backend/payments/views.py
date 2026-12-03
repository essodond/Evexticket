import requests
from django.core.exceptions import ImproperlyConfigured
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView
from togotrans_api.authentication import ExpiringTokenAuthentication

from .models import Transaction
from .webhook_security import secure_qos_webhook
from .serializers import TransactionStatusRequestSerializer
from .services import (
    check_transaction_status,
)


class QosWebhookRateThrottle(AnonRateThrottle):
    rate = '120/min'


class PaymentView(APIView):
    """Ancien endpoint désactivé : il ne pouvait pas émettre de billet."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        return Response(
            {
                'detail': (
                    'Cette version de l’application utilise un ancien paiement qui ne peut pas créer de billet. '
                    'Mettez l’application à jour puis recommencez.'
                ),
                'code': 'MISE_A_JOUR_APPLICATION_REQUISE',
            },
            status=status.HTTP_410_GONE,
        )


class TransactionStatusView(APIView):
    """Endpoint mobile pour verifier le statut d'une transaction."""

    permission_classes = [IsAuthenticated]
    authentication_classes = [ExpiringTokenAuthentication, SessionAuthentication]

    @staticmethod
    def _canonical_phone(value):
        digits = ''.join(character for character in str(value or '') if character.isdigit())
        if len(digits) == 8:
            return f'228{digits}'
        return digits

    def post(self, request):
        serializer = TransactionStatusRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        transref = serializer.validated_data['transref']

        transaction = Transaction.objects.filter(transref=transref).first()
        if transaction is None:
            return Response(
                {'detail': 'Transaction introuvable.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        profile = getattr(request.user, 'profile', None)
        owns_transaction = (
            profile
            and profile.phone
            and self._canonical_phone(profile.phone)
            == self._canonical_phone(transaction.phone)
        )
        if not request.user.is_staff and not owns_transaction:
            return Response(
                {'detail': 'Transaction introuvable.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            transaction, _ = check_transaction_status(transref)
        except Transaction.DoesNotExist:
            return Response(
                {'detail': 'Transaction introuvable.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        except requests.RequestException:
            return Response(
                {'detail': 'Impossible de vérifier le paiement pour le moment.'},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        except ImproperlyConfigured:
            return Response(
                {'detail': 'Impossible de vérifier le paiement pour le moment.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response({
            'transaction': {
                'transref': transaction.transref,
                'status': transaction.status,
                'updated_at': transaction.updated_at,
            },
        })


@method_decorator(csrf_exempt, name='dispatch')
class QosPayWebhookView(APIView):
    """Webhook public appele par QosPay apres un changement de statut."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [QosWebhookRateThrottle]

    @secure_qos_webhook
    def post(self, request):
        payload = request.data
        transref = (
            payload.get('transref')
            or payload.get('transRef')
            or payload.get('reference')
            or payload.get('transaction_reference')
        )
        if not transref:
            return Response(
                {'detail': 'transref manquant.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Le callback configuré sur les anciens déploiements pointe encore vers
        # /api/payments/webhook/. Les nouvelles réservations utilisent leur
        # référence EVEX comme transref : les traiter ici évite qu'un billet
        # confirmé reste invisible lorsque l'application est fermée.
        from transport.models import Reservation
        from transport.services import qos_service, reservation_service

        reservation = Reservation.objects.filter(reference_evex=transref).first()
        if reservation:
            if reservation.statut_paiement == Reservation.STATUT_PAYE:
                return Response({'received': True, 'confirmation': 'already_paid'})
            if reservation.statut_paiement == Reservation.STATUT_A_RAPPROCHER:
                return Response({'received': True, 'confirmation': 'manual_review'})
            if reservation.statut_paiement == Reservation.STATUT_REMBOURSE:
                return Response({'received': True, 'confirmation': 'already_refunded'})
            verification = qos_service.verifier_paiement(
                reservation.transaction_id_qos or reservation.reference_evex,
                reservation.operateur,
            )
            verified_status = verification.get('statut')
            if verified_status == Reservation.STATUT_PAYE:
                if not qos_service.payment_facts_match(
                    verification,
                    expected_reference=reservation.transaction_id_qos or reservation.reference_evex,
                    expected_amount=reservation.montant_total,
                ):
                    return Response(
                        {
                            'received': True,
                            'confirmation': 'manual_review',
                            'code': 'PAIEMENT_INCOHERENT',
                        },
                        status=status.HTTP_409_CONFLICT,
                    )
                try:
                    reservation_service.confirmer_paiement(
                        reservation.reference_evex,
                        reservation.transaction_id_qos or reservation.reference_evex,
                    )
                except reservation_service.PaymentReconciliationRequired:
                    return Response({'received': True, 'confirmation': 'manual_review'})
                except reservation_service.PaymentStateConflict:
                    return Response(
                        {'received': True, 'confirmation': 'manual_review'},
                    )
            elif verified_status in [Reservation.STATUT_ECHOUE, Reservation.STATUT_EXPIRE]:
                reservation_service.terminer_paiement(
                    reservation.reference_evex,
                    verified_status,
                )
            else:
                return Response(
                    {'received': True, 'confirmation': 'pending_verification'},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )
            return Response({'received': True, 'status': verified_status})

        try:
            transaction, _ = check_transaction_status(transref)
        except Transaction.DoesNotExist:
            return Response(
                {'detail': 'Transaction introuvable.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        except (requests.RequestException, ImproperlyConfigured):
            return Response(
                {'received': True, 'confirmation': 'pending_verification'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response({'received': True, 'status': transaction.status})
