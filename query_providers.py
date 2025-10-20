#!/usr/bin/env python3
"""Query integration providers from Hermes database and return as JSON"""

import sqlite3
import json
import sys

def query_providers():
    """Query all integration providers from the database"""
    conn = sqlite3.connect('db.sqlite3')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT 
            id,
            type,
            name,
            slug,
            api_base_url,
            documentation_url,
            supported_auth_methods,
            field_mappings,
            default_sync_interval_minutes,
            validation_timeout_seconds,
            is_active
        FROM integrations_integrationprovider
        ORDER BY type, name
    ''')
    
    providers = []
    for row in cursor.fetchall():
        provider = dict(row)
        # Parse JSON fields
        provider['supported_auth_methods'] = json.loads(provider['supported_auth_methods'] or '[]')
        provider['field_mappings'] = json.loads(provider['field_mappings'] or '{}')
        provider['is_active'] = bool(provider['is_active'])
        providers.append(provider)
    
    conn.close()
    
    return {
        'count': len(providers),
        'results': providers
    }

if __name__ == '__main__':
    result = query_providers()
    print(json.dumps(result, indent=2))

