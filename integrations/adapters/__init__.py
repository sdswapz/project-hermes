# Project Hermes - Adapter Registry
# Integration Fix #8: Provider Adapters

"""
Adapter registry for security tool integrations

Adapters transform tool-specific findings to Hermes format
"""

from .base import BaseAdapter
from .sonarqube import SonarQubeAdapter
from .plextrac import PlextracAdapter

# Adapter registry
ADAPTERS = {
    'sonarqube': SonarQubeAdapter,
    'sonarcloud': SonarQubeAdapter,
    'plextrac': PlextracAdapter,
    # TODO: Add more adapters
    # 'snyk': SnykAdapter,
    # 'checkmarx': CheckmarxAdapter,
    # 'veracode': VeracodeAdapter,
    # 'burpsuite': BurpSuiteAdapter,
    # 'zap': ZAPAdapter,
}


def get_adapter(connector) -> BaseAdapter:
    """
    Get adapter instance for connector
    
    Args:
        connector: Connector model instance
    
    Returns:
        BaseAdapter subclass instance
    
    Raises:
        ValueError: If no adapter found for provider
    
    Example:
        adapter = get_adapter(connector)
        findings = adapter.fetch_findings()
    """
    provider_slug = connector.provider.slug.lower()
    
    adapter_class = ADAPTERS.get(provider_slug)
    
    if not adapter_class:
        raise ValueError(
            f"No adapter found for provider '{provider_slug}'. "
            f"Available: {list(ADAPTERS.keys())}"
        )
    
    return adapter_class(connector)


__all__ = [
    'BaseAdapter',
    'SonarQubeAdapter',
    'PlextracAdapter',
    'get_adapter',
    'ADAPTERS'
]

