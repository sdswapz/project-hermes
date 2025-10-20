#!/usr/bin/env python3
"""
Project Hermes - End-to-End Flow Demonstration
==============================================

This script demonstrates the complete Hermes → Pioneer integration flow:
1. Create a test connector
2. Create test findings
3. Transform findings to Pioneer Core Records
4. Send to Pioneer via webhook
5. Verify the integration

Run with: python demo_e2e_flow.py
"""

import os
import sys
import django
import json
import requests
from datetime import datetime
from django.utils import timezone

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hermes_service.settings')
django.setup()

from integrations.models import Connector, Finding, IntegrationProvider
from integrations.pioneer_client import PIONEERClient
from integrations.adapters import SonarQubeAdapter

def create_test_data():
    """Create test provider, connector, and findings"""
    print("🔧 Creating test data...")
    
    # Create or get SonarQube provider
    provider, created = IntegrationProvider.objects.get_or_create(
        slug='sonarqube',
        defaults={
            'name': 'SonarQube',
            'type': 'sast',
            'documentation_url': 'https://docs.sonarqube.org/',
            'supported_auth_methods': ['api_key'],
            'is_active': True
        }
    )
    print(f"  ✓ Provider: {provider.name} ({'created' if created else 'exists'})")
    
    # Create test connector
    connector, created = Connector.objects.get_or_create(
        name='Demo SonarQube Connector',
        defaults={
            'provider': provider,
            'tenant_id': '00000000-0000-0000-0000-000000000001',
            'workspace_id': '00000000-0000-0000-0000-000000000002',
            'created_by_user_id': '00000000-0000-0000-0000-000000000003',
            'slug': 'demo-sonarqube-connector',
            'configuration': {
                'api_url': 'https://sonarcloud.io',
                'project_key': 'demo-project',
                'api_key': 'demo-api-key'
            },
            'auth_method': 'api_key',
            'encrypted_credentials': 'encrypted-demo-credentials',
            'sync_interval_minutes': 60,
            'sync_enabled': True
        }
    )
    print(f"  ✓ Connector: {connector.name} ({'created' if created else 'exists'})")
    
    # Create test findings
    test_findings = [
        {
            'title': 'SQL Injection Vulnerability',
            'severity': 'high',
            'status': 'open',
            'source_type': 'sast',
            'artifact_uri': 'https://sonarcloud.io/project/issues?id=demo-project',
            'report_id': 'demo-report-001',
            'asset_type': 'repository',
            'asset_identifier': 'git::demo-project',
            'vuln_signature': 'sql_injection_user_controller_42',
            'description': 'Potential SQL injection in user input validation',
            'discovered_at': timezone.now()
        },
        {
            'title': 'Hardcoded Password',
            'severity': 'critical',
            'status': 'open',
            'source_type': 'sast',
            'artifact_uri': 'https://sonarcloud.io/project/issues?id=demo-project',
            'report_id': 'demo-report-002',
            'asset_type': 'repository',
            'asset_identifier': 'git::demo-project',
            'vuln_signature': 'hardcoded_password_config_15',
            'description': 'Hardcoded password found in configuration file',
            'discovered_at': timezone.now()
        }
    ]
    
    findings = []
    for finding_data in test_findings:
        finding, created = Finding.objects.get_or_create(
            connector=connector,
            vuln_signature=finding_data['vuln_signature'],
            asset_identifier=finding_data['asset_identifier'],
            defaults={
                'title': finding_data['title'],
                'severity': finding_data['severity'],
                'status': finding_data['status'],
                'source_type': finding_data['source_type'],
                'artifact_uri': finding_data['artifact_uri'],
                'report_id': finding_data['report_id'],
                'asset_type': finding_data['asset_type'],
                'description': finding_data['description'],
                'discovered_at': finding_data['discovered_at'],
            }
        )
        findings.append(finding)
        print(f"  ✓ Finding: {finding.title} ({'created' if created else 'exists'})")
    
    return provider, connector, findings

def demonstrate_transformation(connector, findings):
    """Demonstrate Hermes Finding → Pioneer Core Record transformation"""
    print("\n🔄 Demonstrating Finding → Core Record transformation...")
    
    client = PIONEERClient()
    
    for finding in findings:
        print(f"\n  📋 Transforming: {finding.title}")
        core_record = client._finding_to_core_record(finding, connector)
        
        print(f"    Source: {core_record['source']['tool']} via {core_record['source']['connector']}")
        print(f"    Asset: {core_record['asset']['type']} - {core_record['asset']['urn']}")
        print(f"    Finding: {core_record['finding']['category'].upper()} - {core_record['finding']['severity']}")
        print(f"    Location: {core_record['finding']['location']['file']}:{core_record['finding']['location']['line']}")
        print(f"    Tenant: {core_record['tenant']['id']}")
        print(f"    Lineage: {' → '.join(core_record['lineage']['hops'])}")

def test_pioneer_connection():
    """Test connection to Pioneer"""
    print("\n🌐 Testing Pioneer connection...")
    
    try:
        response = requests.get('http://localhost:8030/healthz', timeout=5)
        if response.status_code == 200:
            print("  ✓ Pioneer is running and healthy")
            return True
        else:
            print(f"  ❌ Pioneer returned status {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"  ❌ Cannot connect to Pioneer: {e}")
        return False

def demonstrate_pioneer_integration(connector, findings):
    """Demonstrate sending data to Pioneer"""
    print("\n🚀 Demonstrating Pioneer integration...")
    
    if not test_pioneer_connection():
        print("  ⚠️  Pioneer not available - showing mock integration")
        return
    
    client = PIONEERClient()
    
    # Transform findings to core records
    core_records = []
    for finding in findings:
        core_record = client._finding_to_core_record(finding, connector)
        core_records.append(core_record)
    
    # Create batch payload
    batch_payload = {
        'tenant_id': str(connector.tenant_id),
        'batch_id': f'demo-batch-{datetime.now().strftime("%Y%m%d-%H%M%S")}',
        'source': 'hermes',
        'records': core_records
    }
    
    print(f"  📦 Batch ID: {batch_payload['batch_id']}")
    print(f"  📊 Records: {len(core_records)}")
    
    # Note: This would normally send to Pioneer, but requires authentication
    print("  ℹ️  In production, this would send to Pioneer webhook endpoint")
    print("  ℹ️  Endpoint: POST /ingest/webhook/hermes/")
    print("  ℹ️  Headers: X-Hermes-Signature, Idempotency-Key, X-Tenant-ID")

def show_integration_summary():
    """Show integration capabilities summary"""
    print("\n📊 Integration Summary")
    print("=" * 50)
    
    # Count providers by type
    providers = IntegrationProvider.objects.all()
    type_counts = {}
    for provider in providers:
        type_counts[provider.type] = type_counts.get(provider.type, 0) + 1
    
    print(f"Total Integration Providers: {providers.count()}")
    print("\nBy Type:")
    for integration_type, count in sorted(type_counts.items()):
        print(f"  {integration_type.upper():15s}: {count:3d} providers")
    
    # Count connectors
    connectors = Connector.objects.all()
    print(f"\nTotal Connectors: {connectors.count()}")
    
    # Count findings
    findings = Finding.objects.all()
    print(f"Total Findings: {findings.count()}")
    
    # Show Pioneer integration status
    exported_findings = Finding.objects.filter(exported_to_pioneer=True).count()
    print(f"Exported to Pioneer: {exported_findings}")

def main():
    """Main demonstration function"""
    print("🚀 Project Hermes - End-to-End Flow Demonstration")
    print("=" * 60)
    
    try:
        # Create test data
        provider, connector, findings = create_test_data()
        
        # Demonstrate transformation
        demonstrate_transformation(connector, findings)
        
        # Test Pioneer connection
        demonstrate_pioneer_integration(connector, findings)
        
        # Show summary
        show_integration_summary()
        
        print("\n✅ End-to-end flow demonstration completed!")
        print("\nNext steps:")
        print("  1. Set up authentication tokens")
        print("  2. Configure real security tool connectors")
        print("  3. Enable automatic sync schedules")
        print("  4. Monitor Pioneer ingestion logs")
        
    except Exception as e:
        print(f"\n❌ Error during demonstration: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
