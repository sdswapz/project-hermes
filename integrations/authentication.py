# Project Hermes - Internal Token Authentication
# Integration Fix #1: Token Exchange Integration

"""
Validate internal context tokens from Kong Gateway

Per Cassini (Document 6):
==========================
- External JWT → Kong validates → Exchanges for internal token (≤5min)
- X-Internal-Context header → Services
- External tokens NEVER forwarded

Security:
=========
- Tokens signed with INTERNAL_CONTEXT_SIGNING_KEY (shared with Aegis)
- Max lifetime: 5 minutes
- HS256 algorithm
- Auto-refresh by Kong on each request
"""

import time
import jwt
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class InternalTokenAuthentication(BaseAuthentication):
    """
    Validate internal context tokens from Kong Gateway
    
    Replaces: JWKSAuthentication (which validated external JWTs - WRONG)
    
    Flow:
    =====
    1. Client sends external JWT to Kong
    2. Kong validates with Aegis JWKS
    3. Kong exchanges for internal token (5min TTL)
    4. Kong forwards X-Internal-Context to Hermes
    5. Hermes validates internal token (this class)
    """
    
    def authenticate(self, request):
        # Extract internal token from Kong
        internal_token = request.headers.get('X-Internal-Context')
        
        if not internal_token:
            # Allow for local development (fallback to Bearer token)
            if settings.DEBUG:
                logger.warning("No X-Internal-Context header, using DEBUG fallback")
                return self._authenticate_debug(request)
            
            raise AuthenticationFailed(
                'Missing X-Internal-Context header from Kong. '
                'External requests must go through Kong Gateway.'
            )
        
        try:
            # Validate with shared secret (same as Aegis)
            payload = jwt.decode(
                internal_token,
                settings.INTERNAL_CONTEXT_SIGNING_KEY,
                algorithms=['HS256'],
                options={'verify_exp': True}
            )
            
            # Validate freshness (max 5 minutes old per Cassini spec)
            current_time = time.time()
            token_age = current_time - payload.get('iat', 0)
            
            if token_age > 300:  # 5 minutes
                raise AuthenticationFailed(
                    f'Internal token too old ({token_age:.0f}s). Kong should refresh.'
                )
            
            # Build user context
            user = self._build_user_from_payload(payload)
            
            # Attach to request for easy access in views
            request.user_id = payload.get('user_id')
            request.tenant_id = payload.get('tenant_id')
            request.workspace_id = payload.get('workspace_id')
            request.project_id = payload.get('project_id')
            request.features = payload.get('features', [])
            request.permissions_version = payload.get('permissions_version', 'v1')
            
            return (user, payload)
        
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed('Internal token expired')
        except jwt.InvalidTokenError as e:
            logger.error(f'Invalid internal token: {e}')
            raise AuthenticationFailed(f'Invalid internal token: {e}')
    
    def _build_user_from_payload(self, payload):
        """
        Construct user object from internal token claims
        
        Claims from Kong token-exchange plugin:
        - user_id: UUID
        - tenant_id: UUID
        - workspace_id: UUID (optional)
        - project_id: UUID (optional)
        - features: List of enabled features
        - permissions_version: Cache invalidation key
        
        Also handles Aegis JWT format:
        - sub: user_id
        - tenant_id: from tenants array
        """
        # Handle Aegis JWT format
        user_id = payload.get('sub') or payload.get('user_id')
        tenant_id = payload.get('tenant_id')
        
        # Extract tenant_id from Aegis tenants array if needed
        if not tenant_id and 'tenants' in payload and payload['tenants']:
            tenant_id = payload['tenants'][0].get('id')
        
        return type('User', (), {
            'id': user_id,
            'pk': user_id,  # Django REST Framework expects pk attribute
            'email': payload.get('email', 'unknown@example.com'),
            'tenant_id': tenant_id,
            'workspace_id': payload.get('workspace_id'),
            'project_id': payload.get('project_id'),
            'features': payload.get('features', ['connector_management:write']),
            'permissions_version': payload.get('permissions_version', 'v1'),
            'is_authenticated': True,
            '__str__': lambda self: f"User({self.id})"
        })()
    
    def _authenticate_debug(self, request):
        """
        Debug fallback for local development (no Kong)
        
        WARNING: Only enabled in DEBUG mode
        
        Accepts Bearer tokens for local testing without Kong Gateway
        """
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            raise AuthenticationFailed("Missing bearer token (DEBUG mode)")
        
        token = auth_header[7:]
        
        try:
            # In debug mode, accept HS256 test tokens
            # Try with INTERNAL_CONTEXT_SIGNING_KEY first, then fallback to SECRET_KEY
            try:
                payload = jwt.decode(
                    token,
                    settings.INTERNAL_CONTEXT_SIGNING_KEY,
                    algorithms=['HS256'],
                    options={'verify_exp': False, 'verify_aud': False, 'verify_iss': False}  # Relaxed for dev
                )
            except jwt.InvalidTokenError:
                # Fallback: try with Aegis secret key (for Aegis tokens)
                # Skip audience/issuer validation for Aegis tokens in debug mode
                payload = jwt.decode(
                    token,
                    'change-me',  # Use Aegis secret key directly
                    algorithms=['HS256'],
                    options={'verify_exp': False, 'verify_aud': False, 'verify_iss': False}  # Relaxed for dev
                )
            
            user = self._build_user_from_payload(payload)
            
            # Attach to request - map Aegis claims to Hermes format
            request.user_id = payload.get('sub') or payload.get('user_id', 'test-user')
            request.tenant_id = payload.get('tenant_id', 'test-tenant')
            request.workspace_id = payload.get('workspace_id')
            request.project_id = payload.get('project_id')
            request.features = payload.get('features', ['connector_management:write'])
            request.permissions_version = payload.get('permissions_version', 'v1')
            
            logger.warning(
                f"Using DEBUG authentication fallback for user {request.user_id}"
            )
            return (user, payload)
        
        except jwt.InvalidTokenError as e:
            raise AuthenticationFailed(f"Invalid debug token: {e}")


# Backwards compatibility alias
JWKSAuthentication = InternalTokenAuthentication
