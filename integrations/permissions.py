# Project Hermes - Permissions with Cache Invalidation
# Integration Fix #4: Permission Model Alignment with Aegis

"""
Permission checking with cache invalidation via permissions_version

Per Aegis (Document 5):
=======================
- JWT contains permissions_version (e.g., 'v2025-01-12-1530')
- When tenant updates permissions, Aegis increments version
- New JWTs have new version → cache miss → fetch new permissions

Cache Strategy:
===============
- LRU cache with (user_id, tenant_id, feature, min_access, permissions_version)
- Max 10,000 entries
- TTL: Until permissions_version changes
- Manual clear: on permission update webhook
"""

from functools import lru_cache
from typing import Optional
import requests
import json
import logging
from django.conf import settings

from .ss_client import sign_request

logger = logging.getLogger(__name__)


def has_feature(user_id: str, tenant_id: str, feature: str, min_access: str, permissions_version: str = 'v1') -> bool:
    """
    Check if user has feature with minimum access level
    
    Args:
        user_id: User UUID
        tenant_id: Tenant UUID
        feature: Feature name (e.g., 'connector_management')
        min_access: Minimum access level ('READ', 'WRITE', 'ADMIN')
        permissions_version: Cache invalidation key from JWT
    
    Returns:
        True if allowed, False otherwise
    
    Example:
        if has_feature(request.user_id, request.tenant_id, 'connector_management', 'WRITE', request.permissions_version):
            # Allow connector creation
    """
    try:
        return _check_cached(user_id, tenant_id, feature, min_access, permissions_version)
    except Exception as e:
        logger.error(f'Permission check failed: {e}')
        return False


@lru_cache(maxsize=10000)
def _check_cached(user_id: str, tenant_id: str, feature: str, min_access: str, permissions_version: str) -> bool:
    """
    Cached permission check
    
    Cache key includes permissions_version from JWT
    
    When tenant updates permissions:
    1. Aegis increments permissions_version
    2. New JWTs have new version
    3. Cache misses, fetches new permissions
    4. Old cache entries expire naturally (LRU)
    
    Args:
        user_id: User UUID
        tenant_id: Tenant UUID
        feature: Feature name
        min_access: Minimum access level
        permissions_version: Version from JWT (e.g., 'v2025-01-12-1530')
    
    Returns:
        True if allowed, False otherwise
    """
    # Call Aegis API to check permissions
    payload = {
        'user_id': user_id,
        'tenant_id': tenant_id,
        'feature': feature,
        'min_access_level': min_access
    }
    
    body = json.dumps(payload, separators=(',', ':'))
    headers = sign_request(body, service_id='hermes')
    headers['Content-Type'] = 'application/json'
    
    try:
        response = requests.post(
            f'{settings.AEGIS_API_URL}/api/v1/permissions/check',
            data=body,
            headers=headers,
            timeout=2  # Fast timeout for critical path
        )
        
        if response.status_code == 200:
            result = response.json()
            allowed = result.get('allowed', False)
            
            logger.debug(
                f'Permission check: {feature}={allowed}',
                extra={
                    'user_id': user_id,
                    'tenant_id': tenant_id,
                    'feature': feature,
                    'permissions_version': permissions_version
                }
            )
            
            return allowed
        else:
            logger.warning(
                f'Permission check failed: {response.status_code}',
                extra={'user_id': user_id, 'feature': feature}
            )
            return False
    
    except requests.RequestException as e:
        logger.error(f'Failed to check permissions with Aegis: {e}')
        # Fail closed on network errors
        return False


def clear_permissions_cache():
    """
    Clear all cached permissions
    
    Call when:
    - Receiving permission update webhook from Aegis
    - Manual cache invalidation
    
    Note: In production, this is rarely needed because permissions_version
    handles invalidation automatically.
    """
    _check_cached.cache_clear()
    logger.info('Permissions cache cleared')


def get_cache_info():
    """Get cache statistics for monitoring"""
    return _check_cached.cache_info()
