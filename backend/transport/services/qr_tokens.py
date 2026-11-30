import hashlib
import hmac

from django.conf import settings


QR_VERSION = 1


def _identifier(payload):
    type_ = payload.get('type')
    if type_ in ('guichet', 'mobile'):
        return type_, payload.get('reference')
    if type_ in ('EVEX_TICKET', 'booking'):
        return 'booking', payload.get('booking_id')
    return None, None


def generate_qr_token(source, identifier):
    message = f'evex-ticket-v{QR_VERSION}:{source}:{identifier}'.encode()
    return hmac.new(
        settings.SECRET_KEY.encode(),
        message,
        hashlib.sha256,
    ).hexdigest()


def build_qr_payload(source, identifier):
    if source == 'booking':
        payload = {'type': 'EVEX_TICKET', 'booking_id': identifier}
    else:
        payload = {'type': source, 'reference': str(identifier)}
    payload.update({
        'version': QR_VERSION,
        'token': generate_qr_token(source, identifier),
    })
    return payload


def validate_qr_payload(payload):
    if not isinstance(payload, dict) or payload.get('version') != QR_VERSION:
        return False
    source, identifier = _identifier(payload)
    token = payload.get('token')
    if source is None or identifier in (None, '') or not isinstance(token, str):
        return False
    return hmac.compare_digest(token, generate_qr_token(source, identifier))
