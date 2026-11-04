"""Small server-only Paystack Checkout client for the office LAN service."""
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.config import PAYSTACK_SECRET_KEY, PAYSTACK_TIMEOUT_SECONDS

_secret_key = PAYSTACK_SECRET_KEY


class PaystackError(Exception):
    """A safe provider error suitable for an API response or audit record."""

    def __init__(self, message, unavailable=False):
        super().__init__(message)
        self.unavailable = unavailable


def configure(secret_key=''):
    global _secret_key
    _secret_key=(secret_key or '').strip()

def configured():
    return bool(_secret_key)


def _request(path, payload=None):
    if not configured():
        raise PaystackError('Automated payment is not configured on this server.')
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    request = Request(
        'https://api.paystack.co' + path,
        data=data,
        headers={
            'Authorization': 'Bearer ' + _secret_key,
            'Accept': 'application/json',
            **({'Content-Type': 'application/json'} if data is not None else {}),
        },
        method='POST' if data is not None else 'GET',
    )
    try:
        with urlopen(request, timeout=PAYSTACK_TIMEOUT_SECONDS) as response:
            result = json.loads(response.read().decode('utf-8'))
    except HTTPError as exc:
        try:
            message = json.loads(exc.read().decode('utf-8')).get('message')
        except Exception:
            message = None
        raise PaystackError(message or 'Paystack could not process this payment request.')
    except (URLError, TimeoutError, OSError):
        raise PaystackError('Paystack is temporarily unavailable. Try again shortly.', unavailable=True)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise PaystackError('Paystack returned an invalid response.', unavailable=True)
    if not result.get('status'):
        raise PaystackError(str(result.get('message') or 'Paystack could not process this payment request.'))
    return result.get('data') or {}


def initialize(email, amount_kobo, reference, metadata):
    data = _request('/transaction/initialize', {
        'email': email,
        'amount': amount_kobo,
        'currency': 'NGN',
        'reference': reference,
        'metadata': metadata,
    })
    url = data.get('authorization_url')
    if not url:
        raise PaystackError('Paystack did not provide a checkout link.', unavailable=True)
    return {'authorization_url': url, 'access_code': str(data.get('access_code') or '')}


def verify(reference):
    return _request('/transaction/verify/' + reference)
