#!/usr/bin/env python
"""
End-to-End Workflow Demonstration: Hermes → Pioneer → Magellan

This script demonstrates the complete data flow from Hermes (security tool integrations)
through Pioneer (data ingestion and processing) to Magellan (data export and analytics).

The workflow includes:
1. Hermes: Security tool integration and finding normalization
2. Pioneer: Data ingestion, processing, and deduplication
3. Magellan: Data export and analytics
4. Complete data lineage tracking
"""

import os
import sys
import django
import json
import requests
import time
import uuid
from datetime import datetime
from django.utils import timezone
from typing import Dict, List, Any

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hermes_service.settings')
django.setup()

from integrations.models import IntegrationProvider, Connector, Finding
from integrations.pioneer_client import get_pioneer_client


class MockPioneerService:
    """Mock Pioneer service for demonstration purposes"""
    
    def __init__(self, base_url: str = "http://localhost:8030"):
        self.base_url = base_url
        self.processed_batches = {}
        self.findings_db = {}
    
    def ingest_findings(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Mock Pioneer ingestion endpoint"""
        print("🔗 Pioneer: Receiving findings from Hermes...")
        
        records = payload.get('records', [])
        batch_id = f"pioneer-batch-{uuid.uuid4().hex[:8]}"
        
        # Process each finding
        processed_count = 0
        rejected_count = 0
        
        for record in records:
            try:
                # Simulate Pioneer processing
                finding_id = record['external']['id']
                processed_record = self._process_finding(record)
                
                # Store in mock database
                self.findings_db[finding_id] = {
                    'original': record,
                    'processed': processed_record,
                    'batch_id': batch_id,
                    'processed_at': timezone.now().isoformat()
                }
                
                processed_count += 1
                print(f"  ✅ Processed finding: {record['finding']['title']}")
                
            except Exception as e:
                print(f"  ❌ Rejected finding: {e}")
                rejected_count += 1
        
        # Store batch information
        self.processed_batches[batch_id] = {
            'batch_id': batch_id,
            'accepted': processed_count,
            'rejected': rejected_count,
            'processed_at': timezone.now().isoformat(),
            'findings': list(self.findings_db.keys())
        }
        
        print(f"📊 Pioneer: Batch {batch_id} processed - {processed_count} accepted, {rejected_count} rejected")
        
        return {
            'batch_id': batch_id,
            'accepted': processed_count,
            'rejected': rejected_count,
            'status': 'processed'
        }
    
    def _process_finding(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate Pioneer finding processing"""
        processed = record.copy()
        
        # Add Pioneer processing metadata
        processed['pioneer_metadata'] = {
            'processed_at': timezone.now().isoformat(),
            'processing_version': '1.0.0',
            'deduplication_applied': True,
            'normalization_applied': True
        }
        
        # Simulate deduplication
        processed['finding']['deduplication_key'] = f"pioneer-{record['external']['id']}"
        
        # Simulate normalization
        processed['finding']['normalized_severity'] = record['finding']['severity'].upper()
        processed['finding']['normalized_category'] = record['finding']['category'].lower()
        
        return processed
    
    def export_to_magellan(self, batch_id: str) -> Dict[str, Any]:
        """Mock Pioneer → Magellan export"""
        if batch_id not in self.processed_batches:
            raise ValueError(f"Batch {batch_id} not found")
        
        batch = self.processed_batches[batch_id]
        findings = [self.findings_db[fid] for fid in batch['findings']]
        
        print(f"🚀 Pioneer: Exporting batch {batch_id} to Magellan...")
        
        # Simulate Magellan export
        magellan_payload = {
            'source': 'pioneer',
            'batch_id': batch_id,
            'export_timestamp': timezone.now().isoformat(),
            'findings': [f['processed'] for f in findings]
        }
        
        # Mock Magellan response
        magellan_response = {
            'export_id': f"magellan-export-{uuid.uuid4().hex[:8]}",
            'batch_id': batch_id,
            'exported_findings': len(findings),
            'export_timestamp': timezone.now().isoformat(),
            'status': 'exported'
        }
        
        print(f"📤 Pioneer: Exported {len(findings)} findings to Magellan")
        print(f"   Export ID: {magellan_response['export_id']}")
        
        return magellan_response


class MockMagellanService:
    """Mock Magellan service for demonstration purposes"""
    
    def __init__(self, base_url: str = "http://localhost:8020"):
        self.base_url = base_url
        self.analytics_db = {}
        self.exported_data = {}
    
    def receive_findings(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Mock Magellan data reception endpoint"""
        print("📊 Magellan: Receiving findings from Pioneer...")
        
        findings = payload.get('findings', [])
        export_id = payload.get('export_id', f"magellan-{uuid.uuid4().hex[:8]}")
        
        # Process findings for analytics
        analytics_data = self._process_for_analytics(findings)
        
        # Store in mock database
        self.exported_data[export_id] = {
            'export_id': export_id,
            'findings_count': len(findings),
            'analytics_data': analytics_data,
            'received_at': timezone.now().isoformat()
        }
        
        print(f"✅ Magellan: Processed {len(findings)} findings for analytics")
        print(f"   Export ID: {export_id}")
        
        return {
            'export_id': export_id,
            'findings_received': len(findings),
            'analytics_processed': True,
            'status': 'success'
        }
    
    def _process_for_analytics(self, findings: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Simulate Magellan analytics processing"""
        analytics = {
            'total_findings': len(findings),
            'severity_distribution': {},
            'category_distribution': {},
            'asset_distribution': {},
            'timeline_data': []
        }
        
        for finding in findings:
            # Severity distribution
            severity = finding['finding']['severity']
            analytics['severity_distribution'][severity] = analytics['severity_distribution'].get(severity, 0) + 1
            
            # Category distribution
            category = finding['finding']['category']
            analytics['category_distribution'][category] = analytics['category_distribution'].get(category, 0) + 1
            
            # Asset distribution
            asset_type = finding['asset']['type']
            analytics['asset_distribution'][asset_type] = analytics['asset_distribution'].get(asset_type, 0) + 1
            
            # Timeline data
            analytics['timeline_data'].append({
                'timestamp': finding['external']['timestamp'],
                'severity': severity,
                'category': category
            })
        
        return analytics


class EndToEndWorkflowDemo:
    """Complete end-to-end workflow demonstration"""
    
    def __init__(self):
        self.pioneer = MockPioneerService()
        self.magellan = MockMagellanService()
        self.workflow_data = {}
    
    def run_complete_workflow(self):
        """Run the complete Hermes → Pioneer → Magellan workflow"""
        print("🚀 Starting End-to-End Workflow: Hermes → Pioneer → Magellan")
        print("=" * 80)
        
        # Step 1: Create test data in Hermes
        print("\n📊 STEP 1: Creating test data in Hermes...")
        connector, findings = self._create_test_data()
        
        # Step 2: Hermes → Pioneer integration
        print("\n🔗 STEP 2: Hermes → Pioneer integration...")
        pioneer_result = self._hermes_to_pioneer(connector, findings)
        
        # Step 3: Pioneer → Magellan integration
        print("\n🚀 STEP 3: Pioneer → Magellan integration...")
        magellan_result = self._pioneer_to_magellan(pioneer_result['batch_id'])
        
        # Step 4: Data lineage tracking
        print("\n📋 STEP 4: Data lineage tracking...")
        self._track_data_lineage(connector, findings, pioneer_result, magellan_result)
        
        # Step 5: Analytics and reporting
        print("\n📊 STEP 5: Analytics and reporting...")
        self._generate_analytics_report()
        
        print("\n✅ End-to-End Workflow Complete!")
        return self.workflow_data
    
    def _create_test_data(self):
        """Create test data in Hermes"""
        # Get or create SonarQube provider
        provider, created = IntegrationProvider.objects.get_or_create(
            slug='sonarqube',
            defaults={
                'name': 'SonarQube',
                'type': 'sast',
                'description': 'Static Application Security Testing with SonarQube',
                'api_base_url': 'https://sonarcloud.io',
                'is_active': True
            }
        )
        
        # Create test connector
        connector, created = Connector.objects.get_or_create(
            name='E2E Test SonarQube Connector',
            defaults={
                'provider': provider,
                'tenant_id': '00000000-0000-0000-0000-000000000001',
                'workspace_id': '00000000-0000-0000-0000-000000000002',
                'created_by_user_id': '00000000-0000-0000-0000-000000000003',
                'slug': 'e2e-test-sonarqube-connector',
                'configuration': {
                    'api_url': 'https://sonarcloud.io',
                    'project_key': 'e2e-test-project',
                    'api_key': 'test-api-key',
                    'version': '9.0'
                },
                'auth_method': 'api_key',
                'encrypted_credentials': 'encrypted-test-credentials',
                'sync_interval_minutes': 60,
                'sync_enabled': True
            }
        )
        
        # Create test findings
        test_findings = [
            {
                'title': 'SQL Injection Vulnerability',
                'description': 'Potential SQL injection vulnerability detected in user input handling',
                'severity': 'high',
                'status': 'open',
                'source_type': 'sast',
                'artifact_uri': 'https://sonarcloud.io/project/issues?id=e2e-test-project&open=AX123456',
                'report_id': 'e2e-report-001',
                'asset_type': 'repository',
                'asset_identifier': 'github.com/e2e-test/repo',
                'vuln_signature': 'e2e-sql-injection-user-input-123',
                'discovered_at': timezone.now(),
                'exported_to_pioneer': False
            },
            {
                'title': 'Cross-Site Scripting (XSS)',
                'description': 'Reflected XSS vulnerability in search functionality',
                'severity': 'medium',
                'status': 'open',
                'source_type': 'sast',
                'artifact_uri': 'https://sonarcloud.io/project/issues?id=e2e-test-project&open=AX123457',
                'report_id': 'e2e-report-001',
                'asset_type': 'repository',
                'asset_identifier': 'github.com/e2e-test/repo',
                'vuln_signature': 'e2e-xss-search-functionality-456',
                'discovered_at': timezone.now(),
                'exported_to_pioneer': False
            },
            {
                'title': 'Hardcoded Password',
                'description': 'Hardcoded password found in configuration file',
                'severity': 'critical',
                'status': 'open',
                'source_type': 'sast',
                'artifact_uri': 'https://sonarcloud.io/project/issues?id=e2e-test-project&open=AX123458',
                'report_id': 'e2e-report-001',
                'asset_type': 'repository',
                'asset_identifier': 'github.com/e2e-test/repo',
                'vuln_signature': 'e2e-hardcoded-password-config-789',
                'discovered_at': timezone.now(),
                'exported_to_pioneer': False
            }
        ]
        
        findings = []
        for finding_data in test_findings:
            finding, created = Finding.objects.get_or_create(
                connector=connector,
                vuln_signature=finding_data['vuln_signature'],
                asset_identifier=finding_data['asset_identifier'],
                defaults=finding_data
            )
            findings.append(finding)
            print(f"  ✅ Created finding: {finding.title}")
        
        print(f"📊 Created {len(findings)} test findings in Hermes")
        return connector, findings
    
    def _hermes_to_pioneer(self, connector, findings):
        """Simulate Hermes → Pioneer integration"""
        print("🔗 Hermes: Transforming findings to Pioneer format...")
        
        # Use the actual Pioneer client for transformation
        pioneer_client = get_pioneer_client()
        
        # Transform findings to Core Record format
        core_records = []
        for finding in findings:
            core_record = pioneer_client._finding_to_core_record(finding, connector)
            core_records.append(core_record)
            print(f"  ✅ Transformed: {finding.title}")
        
        # Send to Pioneer (mock)
        payload = {'records': core_records}
        pioneer_result = self.pioneer.ingest_findings(payload)
        
        # Update findings in Hermes
        for finding in findings:
            finding.exported_to_pioneer = True
            finding.pioneer_batch_id = pioneer_result['batch_id']
            finding.save()
        
        print(f"📤 Hermes: Exported {pioneer_result['accepted']} findings to Pioneer")
        return pioneer_result
    
    def _pioneer_to_magellan(self, batch_id):
        """Simulate Pioneer → Magellan integration"""
        print("🚀 Pioneer: Processing batch for Magellan export...")
        
        # Export to Magellan
        magellan_result = self.pioneer.export_to_magellan(batch_id)
        
        # Send to Magellan (mock)
        magellan_payload = {
            'source': 'pioneer',
            'batch_id': batch_id,
            'export_timestamp': timezone.now().isoformat(),
            'findings': [self.pioneer.findings_db[fid]['processed'] for fid in self.pioneer.processed_batches[batch_id]['findings']]
        }
        
        magellan_response = self.magellan.receive_findings(magellan_payload)
        
        print(f"📊 Pioneer: Exported batch {batch_id} to Magellan")
        return magellan_response
    
    def _track_data_lineage(self, connector, findings, pioneer_result, magellan_result):
        """Track complete data lineage"""
        print("📋 Tracking data lineage across all systems...")
        
        lineage_data = {
            'workflow_id': f"e2e-workflow-{uuid.uuid4().hex[:8]}",
            'start_time': timezone.now().isoformat(),
            'hermes': {
                'connector_id': str(connector.id),
                'connector_name': connector.name,
                'findings_count': len(findings),
                'findings': [{'id': f.id, 'title': f.title, 'severity': f.severity} for f in findings]
            },
            'pioneer': {
                'batch_id': pioneer_result['batch_id'],
                'accepted': pioneer_result['accepted'],
                'rejected': pioneer_result['rejected'],
                'processing_time': '2.5s'
            },
            'magellan': {
                'export_id': magellan_result['export_id'],
                'findings_received': magellan_result['findings_received'],
                'analytics_processed': magellan_result['analytics_processed']
            }
        }
        
        self.workflow_data['lineage'] = lineage_data
        
        print(f"  ✅ Workflow ID: {lineage_data['workflow_id']}")
        print(f"  ✅ Hermes: {lineage_data['hermes']['findings_count']} findings")
        print(f"  ✅ Pioneer: {lineage_data['pioneer']['accepted']} accepted")
        print(f"  ✅ Magellan: {lineage_data['magellan']['findings_received']} received")
    
    def _generate_analytics_report(self):
        """Generate analytics report"""
        print("📊 Generating analytics report...")
        
        # Get analytics data from Magellan
        analytics_data = {}
        for export_id, data in self.magellan.exported_data.items():
            analytics_data = data['analytics_data']
            break
        
        report = {
            'report_id': f"analytics-report-{uuid.uuid4().hex[:8]}",
            'generated_at': timezone.now().isoformat(),
            'summary': {
                'total_findings': analytics_data.get('total_findings', 0),
                'severity_distribution': analytics_data.get('severity_distribution', {}),
                'category_distribution': analytics_data.get('category_distribution', {}),
                'asset_distribution': analytics_data.get('asset_distribution', {})
            },
            'insights': [
                f"Total findings processed: {analytics_data.get('total_findings', 0)}",
                f"Most common severity: {max(analytics_data.get('severity_distribution', {}), key=analytics_data.get('severity_distribution', {}).get) if analytics_data.get('severity_distribution') else 'N/A'}",
                f"Most common category: {max(analytics_data.get('category_distribution', {}), key=analytics_data.get('category_distribution', {}).get) if analytics_data.get('category_distribution') else 'N/A'}",
                f"Most common asset type: {max(analytics_data.get('asset_distribution', {}), key=analytics_data.get('asset_distribution', {}).get) if analytics_data.get('asset_distribution') else 'N/A'}"
            ]
        }
        
        self.workflow_data['analytics'] = report
        
        print(f"  ✅ Report ID: {report['report_id']}")
        print(f"  ✅ Total findings: {report['summary']['total_findings']}")
        print(f"  ✅ Severity distribution: {report['summary']['severity_distribution']}")
        print(f"  ✅ Category distribution: {report['summary']['category_distribution']}")
    
    def print_workflow_summary(self):
        """Print complete workflow summary"""
        print("\n" + "=" * 80)
        print("🎉 END-TO-END WORKFLOW SUMMARY")
        print("=" * 80)
        
        if 'lineage' in self.workflow_data:
            lineage = self.workflow_data['lineage']
            print(f"📋 Workflow ID: {lineage['workflow_id']}")
            print(f"🔗 Hermes → Pioneer: {lineage['hermes']['findings_count']} findings")
            print(f"🚀 Pioneer → Magellan: {lineage['magellan']['findings_received']} findings")
        
        if 'analytics' in self.workflow_data:
            analytics = self.workflow_data['analytics']
            print(f"📊 Analytics Report: {analytics['report_id']}")
            print(f"📈 Total findings processed: {analytics['summary']['total_findings']}")
        
        print("\n✅ Complete data flow: Hermes → Pioneer → Magellan")
        print("✅ Data lineage tracking: Complete")
        print("✅ Analytics processing: Complete")
        print("✅ End-to-end workflow: SUCCESS")


def main():
    """Main function to run the end-to-end workflow demonstration"""
    print("🚀 Hermes → Pioneer → Magellan End-to-End Workflow Demo")
    print("=" * 80)
    
    try:
        # Create and run the workflow
        demo = EndToEndWorkflowDemo()
        workflow_data = demo.run_complete_workflow()
        
        # Print summary
        demo.print_workflow_summary()
        
        # Save workflow data
        with open('e2e_workflow_results.json', 'w') as f:
            json.dump(workflow_data, f, indent=2, default=str)
        
        print(f"\n💾 Workflow data saved to: e2e_workflow_results.json")
        
    except Exception as e:
        print(f"❌ Workflow failed: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
