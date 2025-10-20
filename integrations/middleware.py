"""
Security Middleware for Project Hermes
=====================================

Provides additional security layers:
1. Security Headers Middleware - Adds security headers
2. Input Validation Middleware - Validates and sanitizes inputs
3. Rate Limiting Middleware - Prevents abuse
"""

import re
import logging
from django.http import JsonResponse
from django.utils.deprecation import MiddlewareMixin
from django.conf import settings

logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(MiddlewareMixin):
    """
    Add additional security headers to all responses
    """
    
    def process_response(self, request, response):
        # Content Security Policy
        response['Content-Security-Policy'] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self'; "
            "connect-src 'self'; "
            "frame-ancestors 'none';"
        )
        
        # Additional security headers
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-Frame-Options'] = 'DENY'
        response['X-XSS-Protection'] = '1; mode=block'
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response['Permissions-Policy'] = (
            'geolocation=(), microphone=(), camera=(), '
            'payment=(), usb=(), magnetometer=(), gyroscope=(), '
            'accelerometer=(), ambient-light-sensor=()'
        )
        
        # Remove server header
        if 'Server' in response:
            del response['Server']
        
        return response


class InputValidationMiddleware(MiddlewareMixin):
    """
    Validate and sanitize user inputs to prevent XSS and injection attacks
    """
    
    # Malicious patterns to detect and block
    MALICIOUS_PATTERNS = [
        # XSS patterns
        r'<script[^>]*>.*?</script>',
        r'javascript:',
        r'vbscript:',
        r'on\w+\s*=',
        r'<iframe[^>]*>',
        r'<object[^>]*>',
        r'<embed[^>]*>',
        r'<link[^>]*>',
        r'<meta[^>]*>',
        
        # SQL injection patterns
        r'(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|UNION)\b)',
        r'(\b(OR|AND)\s+\d+\s*=\s*\d+)',
        r'(\b(OR|AND)\s+\'\s*=\s*\')',
        r'(;\s*(DROP|DELETE|INSERT|UPDATE))',
        
        # Path traversal
        r'\.\./',
        r'\.\.\\',
        r'%2e%2e%2f',
        r'%2e%2e%5c',
        
        # Command injection
        r'[;&|`$]',
        r'\b(cat|ls|pwd|whoami|id|uname|ps|netstat)\b',
        
        # LDAP injection
        r'[()=*!&|]',
        
        # NoSQL injection
        r'\$where',
        r'\$ne',
        r'\$gt',
        r'\$lt',
        r'\$regex',
    ]
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.compiled_patterns = [
            re.compile(pattern, re.IGNORECASE) for pattern in self.MALICIOUS_PATTERNS
        ]
        super().__init__(get_response)
    
    def process_request(self, request):
        """
        Validate request parameters and body for malicious content
        """
        # Skip validation for certain paths
        if self._should_skip_validation(request):
            return None
        
        # Check GET parameters
        for key, value in request.GET.items():
            if self._is_malicious(value):
                logger.warning(f"Malicious GET parameter detected: {key}={value[:100]}")
                return JsonResponse({
                    'error': 'Invalid request parameters',
                    'code': 'INVALID_INPUT'
                }, status=400)
        
        # Check POST data
        if request.method in ['POST', 'PUT', 'PATCH']:
            try:
                # Check form data
                for key, value in request.POST.items():
                    if self._is_malicious(value):
                        logger.warning(f"Malicious POST parameter detected: {key}={value[:100]}")
                        return JsonResponse({
                            'error': 'Invalid request data',
                            'code': 'INVALID_INPUT'
                        }, status=400)
                
                # Check JSON data
                if request.content_type == 'application/json':
                    import json
                    try:
                        data = json.loads(request.body.decode('utf-8'))
                        if self._validate_json_data(data):
                            logger.warning("Malicious JSON data detected")
                            return JsonResponse({
                                'error': 'Invalid request data',
                                'code': 'INVALID_INPUT'
                            }, status=400)
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        # Let Django handle malformed JSON
                        pass
                        
            except Exception as e:
                logger.error(f"Error validating request data: {e}")
                # Don't block the request on validation errors
        
        return None
    
    def _should_skip_validation(self, request):
        """
        Skip validation for certain paths that might legitimately contain special characters
        """
        skip_paths = [
            '/api/v1/integrations/healthz',
            '/api/v1/integrations/readyz',
            '/static/',
            '/media/',
        ]
        
        for path in skip_paths:
            if request.path.startswith(path):
                return True
        
        return False
    
    def _is_malicious(self, value):
        """
        Check if a string contains malicious patterns
        """
        if not isinstance(value, str):
            return False
        
        # Check for malicious patterns
        for pattern in self.compiled_patterns:
            if pattern.search(value):
                return True
        
        # Check for suspicious length (potential DoS)
        if len(value) > 10000:  # 10KB limit
            return True
        
        return False
    
    def _validate_json_data(self, data):
        """
        Recursively validate JSON data for malicious content
        """
        if isinstance(data, dict):
            for key, value in data.items():
                if self._is_malicious(str(key)) or self._validate_json_data(value):
                    return True
        elif isinstance(data, list):
            for item in data:
                if self._validate_json_data(item):
                    return True
        elif isinstance(data, str):
            return self._is_malicious(data)
        
        return False


class RateLimitMiddleware(MiddlewareMixin):
    """
    Simple rate limiting middleware
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.requests = {}  # In production, use Redis
        super().__init__(get_response)
    
    def process_request(self, request):
        """
        Check rate limits
        """
        # Skip rate limiting for health checks
        if request.path in ['/api/v1/integrations/healthz', '/api/v1/integrations/readyz']:
            return None
        
        # Get client IP
        client_ip = self._get_client_ip(request)
        
        # Simple rate limiting (in production, use Redis)
        import time
        current_time = time.time()
        
        if client_ip not in self.requests:
            self.requests[client_ip] = []
        
        # Clean old requests (older than 1 hour)
        self.requests[client_ip] = [
            req_time for req_time in self.requests[client_ip]
            if current_time - req_time < 3600
        ]
        
        # Check rate limit (100 requests per hour)
        if len(self.requests[client_ip]) >= 100:
            logger.warning(f"Rate limit exceeded for IP: {client_ip}")
            return JsonResponse({
                'error': 'Rate limit exceeded',
                'code': 'RATE_LIMIT_EXCEEDED'
            }, status=429)
        
        # Add current request
        self.requests[client_ip].append(current_time)
        
        return None
    
    def _get_client_ip(self, request):
        """
        Get client IP address
        """
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip







