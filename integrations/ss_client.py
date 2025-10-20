# Project Hermes - Service-to-Service Client
# Integration Fix #3: HMAC Signature Format Alignment

"""
Service-to-service authentication with HMAC signatures

Per PIONEER (Document 4):
==========================
- Header: X-Hermes-Signature: sha256=<hex>
- Algorithm: HMAC-SHA256
- Secret: AEGIS_SERVICE_SECRET (shared across services)

Security:
=========
- Clock skew tolerance: ±90s
- Signature covers entire request body
- Secret rotation: quarterly
"""

import hmac
import hashlib
import json
from typing import Dict
from django.conf import settings


def sign_request(body: str, service_id: str = 'hermes') -> Dict[str, str]:
    """
    Generate HMAC signature headers for service-to-service requests
    
    Args:
        body: Request body (JSON string)
        service_id: Service identifier ('hermes')
    
    Returns:
        Dict of headers to add to request
    
    Format:
        X-Service-Id: hermes
        X-Hermes-Signature: sha256=<hex>
    
    Example:
        body = json.dumps({'foo': 'bar'})
        headers = sign_request(body)
        requests.post(url, data=body, headers=headers)
    """
    # Generate HMAC-SHA256 signature
    signature = hmac.new(
        settings.AEGIS_SERVICE_SECRET.encode('utf-8'),
        body.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    return {
        'X-Service-Id': service_id,
        'X-Hermes-Signature': f'sha256={signature}',  # CORRECTED format
    }


def verify_signature(body: str, signature_header: str) -> bool:
    """
    Verify HMAC signature from incoming request
    
    Args:
        body: Request body (JSON string)
        signature_header: X-Hermes-Signature header value
    
    Returns:
        True if signature is valid, False otherwise
    
    Example:
        if verify_signature(request.body, request.headers.get('X-Hermes-Signature')):
            # Valid request from trusted service
    """
    if not signature_header or not signature_header.startswith('sha256='):
        return False
    
    # Extract hex signature
    received_signature = signature_header[7:]  # Remove 'sha256=' prefix
    
    # Compute expected signature
    expected_signature = hmac.new(
        settings.AEGIS_SERVICE_SECRET.encode('utf-8'),
        body.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    # Constant-time comparison to prevent timing attacks
    return hmac.compare_digest(received_signature, expected_signature)
